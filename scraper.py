#!/usr/bin/env python3
"""
IBM Cloud Virtual Server Pricing Scraper

This script navigates to IBM Cloud's virtual server provisioning page,
extracts pricing and specifications for all server profiles, and saves
the data to an Excel file.
"""

import asyncio
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeoutError
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IBMCloudPricingScraper:
    """Scraper for IBM Cloud virtual server pricing data."""

    def __init__(
        self,
        url: str = "https://cloud.ibm.com/infrastructure/provision/vs",
        geography: str = "na",
        region: str = "us-south",
        family: str = "all",
        headless: bool = True,
        screenshot_dir: str = "screenshots"
    ):
        """
        Initialize the scraper.

        Args:
            url: IBM Cloud provisioning page URL
            geography: Geography to select (default: "na" for North America)
            region: Region to select (default: "us-south" for Dallas)
            family: Server family to select (default: "all" for All profiles)
            headless: Whether to run browser in headless mode
            screenshot_dir: Directory to save screenshots
        """
        self.url = url
        self.geography = geography
        self.region = region
        self.family = family
        self.headless = headless
        self.screenshot_dir = Path(screenshot_dir)
        self.screenshot_dir.mkdir(exist_ok=True)

    async def scrape(self) -> List[Dict[str, Any]]:
        """
        Scrape pricing data from IBM Cloud.

        Returns:
            List of dictionaries containing profile data
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            page = await browser.new_page(viewport={'width': 1920, 'height': 1080})

            try:
                logger.info(f"Navigating to {self.url}")
                await page.goto(self.url, wait_until="load", timeout=60000)

                # Wait for page to be interactive
                await page.wait_for_load_state("domcontentloaded")
                logger.info("Page loaded, waiting for dynamic content...")
                await asyncio.sleep(5)  # Additional wait for dynamic content

                # Click on Pricing tab
                logger.info("Looking for Pricing tab")
                await self._click_pricing_tab(page)

                # Set geography
                logger.info(f"Selecting geography: {self.geography}")
                await self._select_geography(page, self.geography)

                # Set region
                logger.info(f"Selecting region: {self.region}")
                await self._select_region(page, self.region)

                # Select family (All Profiles by default)
                logger.info(f"Selecting family: {self.family}")
                await self._select_family(page, self.family)

                # Set items per page to 100
                logger.info("Setting items per page to 100")
                await self._set_items_per_page(page, 100)

                # Scrape all pages
                all_data = []
                page_num = 1

                while True:
                    logger.info(f"Scraping page {page_num}")

                    # Wait for data to load
                    await asyncio.sleep(2)

                    # Take screenshot
                    screenshot_path = self.screenshot_dir / f"page_{page_num}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                    await page.screenshot(path=str(screenshot_path), full_page=True)
                    logger.info(f"Screenshot saved: {screenshot_path}")

                    # Extract data from current page
                    page_data = await self._extract_page_data(page)
                    all_data.extend(page_data)
                    logger.info(f"Extracted {len(page_data)} profiles from page {page_num}")

                    # Check if there's a next page
                    has_next = await self._has_next_page(page)
                    if not has_next:
                        break

                    # Go to next page
                    await self._go_to_next_page(page)
                    page_num += 1
                    await asyncio.sleep(2)

                logger.info(f"Total profiles scraped: {len(all_data)}")
                return all_data

            except Exception as e:
                logger.error(f"Error during scraping: {e}", exc_info=True)
                # Take error screenshot
                error_screenshot = self.screenshot_dir / f"error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                await page.screenshot(path=str(error_screenshot), full_page=True)
                logger.info(f"Error screenshot saved: {error_screenshot}")
                raise
            finally:
                await browser.close()

    async def _click_pricing_tab(self, page: Page):
        """Click on the Pricing tab."""
        # Try multiple possible selectors for the Pricing tab
        selectors = [
            'button:has-text("Pricing")',
            'a:has-text("Pricing")',
            '[role="tab"]:has-text("Pricing")',
            'text=Pricing',
        ]

        for selector in selectors:
            try:
                await page.click(selector, timeout=10000)
                logger.info(f"Clicked Pricing tab using selector: {selector}")
                await asyncio.sleep(3)  # Wait for pricing content to load
                return
            except PlaywrightTimeoutError:
                continue

        raise Exception("Could not find Pricing tab")

    async def _select_geography(self, page: Page, geography: str):
        """
        Select geography (e.g., 'na' for North America).

        Args:
            geography: Geography code (na, eu, ap, etc.)
        """
        try:
            # Find the geography select dropdown
            await page.select_option('select:has(option[value="na"])', value=geography, timeout=10000)
            logger.info(f"Selected geography: {geography}")
            await asyncio.sleep(2)  # Wait for region dropdown to update
        except Exception as e:
            logger.error(f"Could not select geography '{geography}': {e}")
            raise

    async def _select_region(self, page: Page, region: str):
        """
        Select region (e.g., 'us-south' for Dallas).

        Args:
            region: Region code (us-south, ca-tor, us-east, etc.)
        """
        try:
            # Find the region select dropdown
            # The region dropdown should have options like us-south, ca-mon, etc.
            await page.select_option(f'select:has(option[value="{region}"])', value=region, timeout=10000)
            logger.info(f"Selected region: {region}")
            await asyncio.sleep(2)  # Wait for pricing data to load
        except Exception as e:
            logger.error(f"Could not select region '{region}': {e}")
            raise

    async def _select_family(self, page: Page, family: str):
        """
        Select server family (e.g., 'all' for All profiles).

        Args:
            family: Family code (all, balanced, compute, memory, etc.)
        """
        try:
            # Find the family select dropdown
            # Options: all, balanced, compute, gpu, memory, storage-optimized,
            # high-memory, very-high-memory, flex
            await page.select_option(f'select:has(option[value="{family}"])', value=family, timeout=10000)
            logger.info(f"Selected family: {family}")
            await asyncio.sleep(2)  # Wait for table to update
        except Exception as e:
            logger.error(f"Could not select family '{family}': {e}")
            raise

    async def _set_items_per_page(self, page: Page, count: int):
        """
        Set the number of items to display per page.

        Args:
            count: Number of items per page (10, 25, 50, or 100)
        """
        # Scroll to bottom where pagination controls are located
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(1)

        try:
            # Find the items per page dropdown by looking for one with the value options
            await page.select_option(f'select:has(option[value="{count}"])', value=str(count), timeout=10000)
            logger.info(f"Set items per page to {count}")
            await asyncio.sleep(2)  # Wait for table to reload with new count
        except Exception as e:
            logger.error(f"Could not set items per page to {count}: {e}")
            raise

    async def _extract_page_data(self, page: Page) -> List[Dict[str, Any]]:
        """
        Extract pricing and specification data from the current page.

        Returns:
            List of dictionaries with profile data
        """
        # Scroll to top to ensure we see all rows
        await page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(1)

        data = await page.evaluate("""
            () => {
                const profiles = [];
                const debugInfo = { tablesFound: 0, rowsPerTable: [], totalRowsProcessed: 0 };

                // Find the main table body with pricing data
                const tables = document.querySelectorAll('table, [role="table"]');
                debugInfo.tablesFound = tables.length;
                console.log(`Found ${tables.length} tables`);

                tables.forEach((table, tableIdx) => {
                    // Look for rows (tr or divs with role="row")
                    const rows = table.querySelectorAll('tbody tr, [role="rowgroup"] [role="row"]');
                    debugInfo.rowsPerTable.push(rows.length);
                    console.log(`Table ${tableIdx}: Found ${rows.length} rows`);

                    rows.forEach((row, rowIdx) => {
                        try {
                            debugInfo.totalRowsProcessed++;
                            // Get all cells in the row
                            const cells = row.querySelectorAll('td, [role="cell"]');

                            if (cells.length === 0) {
                                console.log(`Row ${rowIdx}: No cells found`);
                                return;
                            }

                            // Extract text from each cell
                            const cellTexts = Array.from(cells).map(cell => cell.textContent?.trim() || '');
                            console.log(`Row ${rowIdx}: Found ${cells.length} cells:`, cellTexts.slice(0, 3));

                            // Try to identify which cell contains what data
                            // Usually: [Profile Name, Family, vCPU, RAM, Storage, Price, ...]
                            const profile = {
                                name: '',
                                family: '',
                                vcpu: '',
                                ram: '',
                                storage: '',
                                hourly_cost: '',
                                raw_data: cellTexts
                            };

                            // Try to intelligently parse cells
                            cellTexts.forEach((text, idx) => {
                                // Profile name (usually first, contains text like "cx2-2x4" or "bx2-4x16")
                                if (idx === 0 && text && !profile.name) {
                                    profile.name = text;
                                }
                                // vCPU (contains just numbers or pattern like "2 vCPU" or "4")
                                else if (text.match(/^\d+\s*(vCPU)?$/i) && !profile.vcpu) {
                                    profile.vcpu = text;
                                }
                                // RAM (contains pattern like "4 GB" or "8 GB" or "16 GiB")
                                else if (text.match(/^\d+(\.\d+)?\s*(GB|GiB|GiB RAM|GB RAM)/i) && !profile.ram) {
                                    profile.ram = text;
                                }
                                // Storage (contains "GB" or "TB" with possible "SAN" or "Local")
                                else if ((text.match(/\d+\s*(GB|TB)/i) || text.match(/SAN|Local/i)) && !profile.storage) {
                                    profile.storage = text;
                                }
                                // Hourly cost (contains $ and decimal like "$0.053")
                                else if (text.match(/\\$\\d+\\.\\d+/) && !profile.hourly_cost) {
                                    profile.hourly_cost = text;
                                }
                                // Family (contains text like "Balanced", "Compute", "Memory", etc.)
                                else if (text.match(/Balanced|Compute|Memory|Storage|GPU/i) && !profile.family) {
                                    profile.family = text;
                                }
                            });

                            // Only add if we found at least a name and it's not a header row
                            // Skip rows where name is "Profile" or similar header text
                            if (profile.name &&
                                profile.name.length > 0 &&
                                !profile.name.match(/^(Profile|Name|Server)$/i)) {
                                profiles.push(profile);
                                console.log(`Added profile: ${profile.name}`);
                            } else {
                                console.log(`Skipped row - name: "${profile.name}"`);
                            }
                        } catch (e) {
                            console.error('Error extracting profile:', e);
                        }
                    });
                });

                console.log('Extraction complete:', {
                    profilesExtracted: profiles.length,
                    ...debugInfo
                });

                return { profiles, debugInfo };
            }
        """)

        profiles = data.get('profiles', [])
        debug_info = data.get('debugInfo', {})

        logger.info(f"Extraction debug info: {debug_info}")
        logger.info(f"Extracted {len(profiles)} profiles from page")

        if len(profiles) == 0:
            logger.warning("No profiles extracted! Check screenshots and debug info above.")

        return profiles

    async def _has_next_page(self, page: Page) -> bool:
        """Check if there's a next page available."""
        # Scroll to bottom where pagination controls are located
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(1)

        # Try to find the pagination info and check current/total items or pages
        try:
            # Look for text like "1-100 of 194 items" or "Page 1 of 2"
            pagination_text = await page.evaluate("""
                () => {
                    const elements = Array.from(document.querySelectorAll('*'));
                    for (let el of elements) {
                        const text = el.textContent || '';
                        // Look for "X-Y of Z items" or "X of Y pages" patterns
                        if (text.match(/\\d+[-–]\\d+\\s*of\\s*\\d+\\s*items?/i) ||
                            text.match(/page\\s*\\d+\\s*of\\s*\\d+/i)) {
                            return text.trim();
                        }
                    }
                    return null;
                }
            """)

            if pagination_text:
                logger.info(f"Pagination info: {pagination_text}")

                # Try to parse "1-100 of 194 items" format
                items_match = re.search(r'(\d+)[-–](\d+)\\s*of\\s*(\d+)\\s*items?', pagination_text, re.IGNORECASE)
                if items_match:
                    start_item = int(items_match.group(1))
                    end_item = int(items_match.group(2))
                    total_items = int(items_match.group(3))
                    has_next = end_item < total_items
                    logger.info(f"Items {start_item}-{end_item} of {total_items}, has_next={has_next}")
                    return has_next

                # Try to parse "Page 1 of 2" format
                page_match = re.search(r'page\\s*(\\d+)\\s*of\\s*(\\d+)', pagination_text, re.IGNORECASE)
                if page_match:
                    current_page = int(page_match.group(1))
                    total_pages = int(page_match.group(2))
                    has_next = current_page < total_pages
                    logger.info(f"Page {current_page} of {total_pages}, has_next={has_next}")
                    return has_next
        except Exception as e:
            logger.debug(f"Could not parse pagination text: {e}")

        # Fallback: Check for enabled next button
        # IBM Cloud uses: <button aria-label="Next page" class="cds--pagination__button cds--pagination__button--forward">
        try:
            next_button = await page.query_selector('button[aria-label="Next page"]')
            if next_button:
                is_disabled = await next_button.is_disabled()
                is_visible = await next_button.is_visible()
                if not is_disabled and is_visible:
                    logger.info("Found enabled Next page button")
                    return True
                else:
                    logger.info("Next page button is disabled or not visible - no more pages")
                    return False
        except Exception as e:
            logger.debug(f"Could not find Next page button: {e}")

        logger.info("No next page found")
        return False

    async def _go_to_next_page(self, page: Page):
        """
        Navigate to the next page.

        Clicks the "Next page" button to load the next set of results.
        """
        # Scroll to bottom where pagination controls are located
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(1)

        try:
            # IBM Cloud uses: <button aria-label="Next page" class="cds--pagination__button...">
            next_button = await page.query_selector('button[aria-label="Next page"]')

            if not next_button:
                raise Exception("Could not find Next page button")

            is_visible = await next_button.is_visible()
            is_disabled = await next_button.is_disabled()

            if not is_visible:
                raise Exception("Next page button is not visible")

            if is_disabled:
                raise Exception("Next page button is disabled - no more pages")

            # Click the button
            await next_button.click()
            logger.info("Clicked Next page button")
            await asyncio.sleep(3)  # Wait for next page to load

        except Exception as e:
            logger.error(f"Error clicking next page button: {e}")
            # Take a screenshot for debugging
            error_screenshot = self.screenshot_dir / f"next_button_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            await page.screenshot(path=str(error_screenshot), full_page=True)
            logger.info(f"Error screenshot saved: {error_screenshot}")
            raise


def save_to_excel(data: List[Dict[str, Any]], output_file: str = "ibm_cloud_pricing.xlsx"):
    """
    Save scraped data to an Excel file with formatting.

    Args:
        data: List of dictionaries containing profile data
        output_file: Output Excel file path
    """
    if not data:
        logger.warning("No data to save")
        return

    # Convert to DataFrame
    df = pd.DataFrame(data)

    # Add timestamp
    df['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Reorder columns
    column_order = ['name', 'family', 'vcpu', 'ram', 'storage', 'hourly_cost', 'last_updated']
    existing_columns = [col for col in column_order if col in df.columns]
    other_columns = [col for col in df.columns if col not in column_order]
    df = df[existing_columns + other_columns]

    # Save to Excel
    output_path = Path(output_file)
    df.to_excel(output_path, index=False, sheet_name='Pricing')

    # Apply formatting
    wb = load_workbook(output_path)
    ws = wb.active

    # Header formatting
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')

    # Adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    # Freeze header row
    ws.freeze_panes = 'A2'

    wb.save(output_path)
    logger.info(f"Data saved to {output_path}")
    logger.info(f"Total profiles: {len(df)}")


async def main(
    geography: str = "na",
    region: str = "us-south",
    family: str = "all",
    output_file: str = "ibm_cloud_pricing.xlsx",
    headless: bool = False
):
    """
    Main function to run the scraper.

    Args:
        geography: Geography code (default: "na" for North America)
        region: Region code (default: "us-south" for Dallas)
        family: Family code (default: "all" for All profiles)
        output_file: Output Excel file name
        headless: Whether to run browser in headless mode
    """
    scraper = IBMCloudPricingScraper(
        geography=geography,
        region=region,
        family=family,
        headless=headless,
        screenshot_dir="screenshots"
    )

    try:
        # Scrape data
        logger.info(f"Starting scrape for geography={geography}, region={region}, family={family}")
        data = await scraper.scrape()

        if not data:
            logger.warning("No data was extracted!")
            return 1

        # Save to Excel
        save_to_excel(data, output_file)

        logger.info(f"Scraping completed successfully! Extracted {len(data)} profiles.")

    except Exception as e:
        logger.error(f"Scraping failed: {e}", exc_info=True)
        return 1

    return 0


async def scrape_all_regions(
    geography: str = "na",
    regions: list = None,
    family: str = "all",
    headless: bool = True
):
    """
    Scrape pricing data for multiple regions.

    Args:
        geography: Geography code
        regions: List of region codes to scrape (if None, uses all NA regions)
        family: Family code
        headless: Whether to run browser in headless mode

    Returns:
        Dictionary mapping region codes to scraped data
    """
    if regions is None:
        # Default to all North America regions
        regions = ["us-south", "ca-mon", "ca-tor", "us-east"]

    results = {}

    for region in regions:
        logger.info(f"=" * 80)
        logger.info(f"Scraping region: {region}")
        logger.info(f"=" * 80)

        scraper = IBMCloudPricingScraper(
            geography=geography,
            region=region,
            family=family,
            headless=headless,
            screenshot_dir=f"screenshots/{region}"
        )

        try:
            data = await scraper.scrape()
            results[region] = data

            # Save to region-specific Excel file
            output_file = f"ibm_cloud_pricing_{region}.xlsx"
            save_to_excel(data, output_file)

            logger.info(f"Successfully scraped {len(data)} profiles for region {region}")

        except Exception as e:
            logger.error(f"Failed to scrape region {region}: {e}")
            results[region] = []

    return results


if __name__ == "__main__":
    import sys

    # Simple command line argument parsing
    # Usage: python scraper.py [region] [family]
    # Example: python scraper.py us-south all
    # Example: python scraper.py us-east balanced

    region = sys.argv[1] if len(sys.argv) > 1 else "us-south"
    family = sys.argv[2] if len(sys.argv) > 2 else "all"

    exit_code = asyncio.run(main(
        geography="na",
        region=region,
        family=family,
        headless=False  # Set to True for production runs
    ))
    exit(exit_code)
