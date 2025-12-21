"""
IBM Cloud VPC Bare Metal Server Pricing Scraper

This scraper extracts bare metal server pricing from IBM Cloud for all geographies and regions.

Usage:
    python bare_metal_scraper.py
    HEADLESS=true python bare_metal_scraper.py
    python bare_metal_scraper.py --headless
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from playwright.async_api import async_playwright, Page, Browser
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

from bare_metal_config import (
    SCRAPER_CONFIG,
    EXCEL_CONFIG,
    LOGGING_CONFIG,
    GEOGRAPHIES,
)

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOGGING_CONFIG['level']),
    format=LOGGING_CONFIG['format']
)
logger = logging.getLogger(__name__)


class BareMetalPricingScraper:
    """Scraper for IBM Cloud VPC Bare Metal Server pricing."""

    def __init__(self, url: str, headless: bool = True):
        """
        Initialize the scraper.

        Args:
            url: The provisioning page URL
            headless: Whether to run browser in headless mode
        """
        self.url = url
        self.headless = headless
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

    async def scrape_all_geographies(self) -> List[Dict[str, Any]]:
        """
        Scrape pricing for all geographies and regions.

        Returns:
            List of dictionaries containing bare metal server pricing data
        """
        async with async_playwright() as p:
            logger.info("Launching browser...")
            self.browser = await p.chromium.launch(headless=self.headless)
            self.page = await self.browser.new_page()

            try:
                all_servers = []

                # Navigate to page once at the start
                await self._navigate_to_page()

                # Loop through all geographies
                for geo_code, geo_name in GEOGRAPHIES.items():
                    logger.info(f"\n{'='*60}")
                    logger.info(f"Processing Geography: {geo_name} ({geo_code})")
                    logger.info(f"{'='*60}")

                    # Select geography
                    await self._select_geography(geo_code)

                    # Get regions for this geography
                    regions = await self._get_regions()
                    logger.info(f"Found {len(regions)} regions in {geo_name}")

                    # Loop through regions
                    for region in regions:
                        logger.info(f"\nProcessing Region: {region['text']} ({region['value']})")

                        # Select region
                        await self._select_region(region['value'])

                        # Set generation to "All generations"
                        await self._select_generation("all")

                        # Set family to "All profiles"
                        await self._select_family("all")

                        # Click Pricing tab
                        await self._click_pricing_tab()

                        # Extract server data
                        servers = await self._extract_server_data()

                        # Add metadata
                        for server in servers:
                            server['geography'] = geo_name
                            server['geography_code'] = geo_code
                            server['region'] = region['text']
                            server['region_code'] = region['value']

                        logger.info(f"Extracted {len(servers)} servers for {region['text']}")
                        all_servers.extend(servers)

                        # Take screenshot
                        screenshot_path = f"screenshots/bare_metal_{geo_code}_{region['value']}.png"
                        await self.page.screenshot(path=screenshot_path, full_page=True)
                        logger.info(f"Screenshot saved: {screenshot_path}")

                logger.info(f"\n{'='*60}")
                logger.info(f"Total servers extracted: {len(all_servers)}")
                logger.info(f"{'='*60}")

                return all_servers

            except Exception as e:
                logger.error(f"Error during scraping: {e}")
                assert self.page is not None
                await self.page.screenshot(path="screenshots/bare_metal_error.png", full_page=True)
                logger.info("Error screenshot saved: screenshots/bare_metal_error.png")
                raise

            finally:
                if self.browser:
                    await self.browser.close()
                    logger.info("Browser closed")

    async def _dismiss_modals(self):
        """Dismiss any modals, overlays, or dialogs blocking the page."""
        assert self.page is not None

        logger.info("Checking for modals/overlays to dismiss...")

        # Strategy 1: Look for close buttons in modals
        close_button_selectors = [
            'button[aria-label*="Close"]',
            'button[aria-label*="close"]',
            'button.cds--modal-close',
            'button.modal-close',
            '[data-modal-close]',
            'button:has-text("Close")',
            'button:has-text("Dismiss")',
            'button:has-text("×")',
            '.cds--modal button[title="Close"]',
        ]

        for selector in close_button_selectors:
            try:
                close_buttons = self.page.locator(selector)
                count = await close_buttons.count()

                if count > 0:
                    logger.info(f"Found {count} close button(s) with selector: {selector}")

                    # Click all close buttons found
                    for i in range(count):
                        try:
                            button = close_buttons.nth(i)
                            if await button.is_visible():
                                await button.click()
                                logger.info(f"  Clicked close button {i+1}")
                                await asyncio.sleep(1)
                        except Exception as e:
                            logger.debug(f"  Could not click close button {i+1}: {e}")
                            continue
            except Exception as e:
                logger.debug(f"Could not process selector {selector}: {e}")
                continue

        # Strategy 2: Press Escape key to dismiss modals
        try:
            logger.info("Pressing Escape key to dismiss modals...")
            await self.page.keyboard.press('Escape')
            await asyncio.sleep(1)
            await self.page.keyboard.press('Escape')  # Press twice to be sure
            await asyncio.sleep(1)
        except Exception as e:
            logger.debug(f"Error pressing Escape: {e}")

        # Strategy 3: Look for modal backdrop/overlay and click it
        backdrop_selectors = [
            '.cds--modal-container',
            '[data-floating-menu-container]',
            '.modal-backdrop',
            '[class*="overlay"]',
        ]

        for selector in backdrop_selectors:
            try:
                backdrop = self.page.locator(selector).first
                if await backdrop.count() > 0 and await backdrop.is_visible():
                    logger.info(f"Found modal backdrop: {selector}")
                    # Click outside the modal (top-left corner)
                    try:
                        await backdrop.click(position={'x': 10, 'y': 10}, timeout=2000)
                        logger.info("  Clicked backdrop to dismiss")
                        await asyncio.sleep(1)
                    except Exception as e:
                        logger.debug(f"  Could not click backdrop: {e}")
            except Exception as e:
                logger.debug(f"Could not process backdrop {selector}: {e}")
                continue

        # Strategy 4: Wait for geography select to become visible
        logger.info("Waiting for geography select to become visible...")
        try:
            geography_select = self.page.locator('select[id*="geography"]').first
            await geography_select.wait_for(state='visible', timeout=10000)
            logger.info("Geography select is now visible!")
        except Exception as e:
            logger.warning(f"Geography select still not visible after modal dismissal: {e}")

            # Take a diagnostic screenshot
            await self.page.screenshot(path="screenshots/after_modal_dismissal.png", full_page=True)
            logger.info("Screenshot saved: screenshots/after_modal_dismissal.png")

    async def _navigate_to_page(self):
        """Navigate to the bare metal provisioning page."""
        assert self.page is not None

        logger.info(f"Navigating to {self.url}...")
        await self.page.goto(
            self.url,
            wait_until="domcontentloaded",
            timeout=SCRAPER_CONFIG['timeout']
        )

        # Wait for dynamic content to render
        logger.info(f"Waiting {SCRAPER_CONFIG['page_wait']} seconds for page to render...")
        await asyncio.sleep(SCRAPER_CONFIG['page_wait'])

        # Dismiss any modals or overlays
        await self._dismiss_modals()

    async def _select_geography(self, geography: str):
        """
        Select geography from dropdown.

        Args:
            geography: Geography code (ap, na, eu, sa)
        """
        assert self.page is not None

        logger.info(f"Selecting geography: {geography}")

        geography_select = self.page.locator('select[id*="geography"]').first

        try:
            # Try to scroll into view if needed
            await geography_select.scroll_into_view_if_needed(timeout=5000)
            await asyncio.sleep(1)
        except Exception as e:
            logger.debug(f"Could not scroll geography select into view: {e}")

        # Select the option (with force if element is still hidden)
        try:
            await geography_select.select_option(value=geography, timeout=5000)
        except Exception as e:
            logger.warning(f"Normal select failed, trying with force: {e}")
            # Use JavaScript to force the selection
            await self.page.evaluate(f"""
                () => {{
                    const select = document.querySelector('select[id*="geography"]');
                    if (select) {{
                        select.value = '{geography}';
                        select.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    }}
                }}
            """)

        await asyncio.sleep(3)  # Wait for regions to update

    async def _get_regions(self) -> List[Dict[str, str]]:
        """
        Get list of regions for current geography.

        Returns:
            List of dictionaries with region value and text
        """
        assert self.page is not None

        regions = await self.page.evaluate("""
            () => {
                const select = document.querySelector('select[id*="region"]');
                if (!select) return [];
                return Array.from(select.options).map(opt => ({
                    value: opt.value,
                    text: opt.text
                }));
            }
        """)

        return regions

    async def _select_region(self, region: str):
        """
        Select region from dropdown.

        Args:
            region: Region code (e.g., us-south, eu-de)
        """
        assert self.page is not None

        logger.info(f"  Selecting region: {region}")

        # Use JavaScript to force selection (element may be hidden)
        await self.page.evaluate(f"""
            () => {{
                const select = document.querySelector('select[id*="region"]');
                if (select) {{
                    select.value = '{region}';
                    select.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            }}
        """)
        await asyncio.sleep(3)  # Wait for pricing to update

    async def _select_generation(self, generation: str):
        """
        Select generation from dropdown.

        Args:
            generation: Generation value (all, gen2, gen3)
        """
        assert self.page is not None

        logger.info(f"  Setting generation: {generation}")

        # Use JavaScript to force selection (element may be hidden)
        await self.page.evaluate(f"""
            () => {{
                const select = document.querySelector('select[id*="generation"]');
                if (select) {{
                    select.value = '{generation}';
                    select.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            }}
        """)
        await asyncio.sleep(2)

    async def _select_family(self, family: str):
        """
        Select family from dropdown.

        Args:
            family: Family value (all, balanced, compute, memory, etc.)
        """
        assert self.page is not None

        logger.info(f"  Setting family: {family}")

        # Use JavaScript to force selection (element may be hidden)
        await self.page.evaluate(f"""
            () => {{
                const select = document.querySelector('select[id*="family"]');
                if (select) {{
                    select.value = '{family}';
                    select.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            }}
        """)
        await asyncio.sleep(2)

    async def _click_pricing_tab(self):
        """Click the Pricing tab if it exists."""
        assert self.page is not None

        try:
            pricing_tab = self.page.locator('button:has-text("Pricing")').first

            if await pricing_tab.count() > 0:
                logger.info("  Clicking Pricing tab...")
                await pricing_tab.click()
                await asyncio.sleep(3)
        except Exception as e:
            logger.warning(f"  Pricing tab not found or already selected: {e}")

    async def _extract_server_data(self) -> List[Dict[str, Any]]:
        """
        Extract bare metal server pricing data from the page.

        Returns:
            List of dictionaries with server data
        """
        assert self.page is not None

        logger.info("  Extracting server data...")

        servers = await self.page.evaluate("""
            () => {
                const results = [];

                // Find the pricing table (Table #1 based on exploration)
                const tables = document.querySelectorAll('table');

                // Look for the table with server pricing headers
                let pricingTable = null;
                for (const table of tables) {
                    const headers = Array.from(table.querySelectorAll('th')).map(th => th.textContent.trim());
                    if (headers.some(h => h.includes('Profile name') || h.includes('vCPUs'))) {
                        pricingTable = table;
                        break;
                    }
                }

                if (!pricingTable) {
                    console.log('Pricing table not found');
                    return [];
                }

                const rows = pricingTable.querySelectorAll('tbody tr');

                rows.forEach((row, idx) => {
                    const cells = row.querySelectorAll('td');

                    if (cells.length >= 8) {
                        const cellTexts = Array.from(cells).map(cell => cell.textContent.trim());

                        // Expected columns: Profile name, Family, vCPUs, Cores, RAM, Local disk, Bandwidth, Cost

                        // Clean profile name - extract just the profile identifier
                        let profileName = cellTexts[0];
                        const profileMatch = profileName.match(/^([a-z0-9]+-metal-[0-9x]+)/i);
                        if (profileMatch) {
                            profileName = profileMatch[1];
                        }

                        const item = {
                            profile_name: profileName,
                            family: cellTexts[1],
                            vcpus: cellTexts[2],
                            cores: cellTexts[3],
                            ram: cellTexts[4],
                            local_disk: cellTexts[5],
                            bandwidth: cellTexts[6],
                            hourly_cost: cellTexts[7],
                        };

                        // Only add if we have a valid profile name and cost
                        if (item.profile_name && item.hourly_cost && item.hourly_cost.match(/\\$\\d+\\.\\d+/)) {
                            results.push(item);
                        }
                    }
                });

                return results;
            }
        """)

        return servers


def save_to_excel(data: List[Dict[str, Any]], output_file: Optional[str] = None):
    """
    Save bare metal server data to Excel with formatting.

    Args:
        data: List of dictionaries containing server data
        output_file: Path to output Excel file
    """
    if output_file is None:
        output_file = EXCEL_CONFIG['output_file']

    logger.info(f"\nSaving {len(data)} bare metal servers to {output_file}...")

    # Add last_updated timestamp
    for item in data:
        item['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Create DataFrame
    df = pd.DataFrame(data)

    # Reorder columns
    column_order = ['profile_name', 'family', 'vcpus', 'cores', 'ram', 'local_disk',
                    'bandwidth', 'hourly_cost', 'region', 'region_code', 'geography',
                    'geography_code', 'last_updated']

    # Only include columns that exist in the data
    column_order = [col for col in column_order if col in df.columns]
    df = df[column_order]

    # Sort by geography, region, family, profile
    df = df.sort_values(['geography', 'region', 'family', 'profile_name'])

    # Save to Excel
    df.to_excel(output_file, sheet_name=EXCEL_CONFIG['sheet_name'], index=False, engine='openpyxl')

    # Apply formatting
    wb = load_workbook(output_file)
    ws = wb[EXCEL_CONFIG['sheet_name']]

    # Format header row
    header_fill = PatternFill(start_color=EXCEL_CONFIG['header_color'],
                             end_color=EXCEL_CONFIG['header_color'],
                             fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')

    # Freeze header row
    if EXCEL_CONFIG['freeze_panes']:
        ws.freeze_panes = 'A2'

    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter

        for cell in column:
            try:
                cell_length = len(str(cell.value))
                if cell_length > max_length:
                    max_length = cell_length
            except:
                pass

        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    wb.save(output_file)
    logger.info(f"Excel file saved successfully: {output_file}")


async def main(output_file: Optional[str] = None, headless: bool = False):
    """
    Main function to run the scraper.

    Args:
        output_file: Path to output Excel file
        headless: Whether to run browser in headless mode
    """
    logger.info("Starting IBM Cloud Bare Metal Server pricing scraper...")

    # Initialize scraper
    scraper = BareMetalPricingScraper(
        url=SCRAPER_CONFIG['url'],
        headless=headless
    )

    # Scrape all geographies and regions
    servers = await scraper.scrape_all_geographies()

    if not servers:
        logger.warning("No servers extracted!")
        return

    # Save to Excel
    save_to_excel(servers, output_file)

    logger.info(f"\nScraping completed successfully! Found {len(servers)} bare metal servers across all regions.")


if __name__ == "__main__":
    import sys
    import os

    # Parse command-line arguments
    output_file = None
    headless = None

    # Parse positional and optional arguments
    positional_args = []
    for arg in sys.argv[1:]:
        if arg in ['--headless', '--no-headless']:
            headless = (arg == '--headless')
        else:
            positional_args.append(arg)

    if len(positional_args) > 0:
        output_file = positional_args[0]

    # Determine headless mode (priority: CLI flag > env var > config)
    if headless is None:
        env_headless = os.getenv('HEADLESS', '').lower()
        if env_headless in ['true', '1', 'yes']:
            headless = True
        elif env_headless in ['false', '0', 'no']:
            headless = False
        else:
            headless = SCRAPER_CONFIG['headless']

    asyncio.run(main(output_file=output_file, headless=headless))
