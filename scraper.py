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
from typing import List, Dict, Any, Optional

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

    async def scrape(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Scrape pricing data from IBM Cloud.

        Returns:
            Dictionary with four keys:
            - 'profiles': Profile family pricing data
            - 'additional': Additional charges data
            - 'storage': Boot volume/storage data
            - 'operating_systems': Operating system pricing data
        """
        async with async_playwright() as p:
            # Try Chromium first, then fall back to Firefox if navigation fails
            browser = None
            context = None
            page = None
            last_error = None

            for engine_name, engine in [("chromium", p.chromium), ("firefox", p.firefox)]:
                try:
                    logger.info(f"Launching {engine_name}...")
                    launch_kwargs = {"headless": self.headless}
                    if engine_name == "chromium":
                        launch_kwargs["args"] = [
                            '--no-sandbox',
                            '--disable-dev-shm-usage',
                        ]
                    browser = await engine.launch(**launch_kwargs)
                    context = await browser.new_context(
                        ignore_https_errors=True,
                        user_agent=(
                            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                            'AppleWebKit/537.36 (KHTML, like Gecko) '
                            'Chrome/120.0.0.0 Safari/537.36'
                        ),
                        viewport={'width': 1920, 'height': 1080},
                    )
                    page = await context.new_page()

                    logger.info(f"Navigating to {self.url}")
                    await page.goto(self.url, wait_until="domcontentloaded", timeout=90000)
                    break
                except Exception as nav_err:
                    last_error = nav_err
                    logger.warning(f"{engine_name} navigation failed ({nav_err}); trying next engine...")
                    try:
                        if browser:
                            await browser.close()
                    except Exception:
                        pass
                    browser = None
                    context = None
                    page = None

            if page is None:
                raise last_error

            try:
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
                all_profiles = []
                all_additional = []
                all_storage = []
                all_operating_systems = []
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

                    # Always collect profiles (paginated)
                    all_profiles.extend(page_data.get('profiles', []))

                    # Only collect static sections on first page
                    # (Additional charges, Storage, and OS don't paginate - they appear on every page)
                    if page_num == 1:
                        all_additional.extend(page_data.get('additional', []))
                        all_storage.extend(page_data.get('storage', []))
                        all_operating_systems.extend(page_data.get('operating_systems', []))

                        logger.info(f"Page {page_num}: Extracted {len(page_data.get('profiles', []))} profiles, "
                                   f"{len(page_data.get('additional', []))} additional charges, "
                                   f"{len(page_data.get('storage', []))} storage items, "
                                   f"{len(page_data.get('operating_systems', []))} OS items")
                    else:
                        logger.info(f"Page {page_num}: Extracted {len(page_data.get('profiles', []))} profiles "
                                   f"(skipping static sections)")

                    # Check if there's a next page
                    has_next = await self._has_next_page(page)
                    if not has_next:
                        break

                    # Go to next page
                    await self._go_to_next_page(page)
                    page_num += 1
                    await asyncio.sleep(2)

                logger.info(f"Total scraped - Profiles: {len(all_profiles)}, "
                           f"Additional: {len(all_additional)}, Storage: {len(all_storage)}, "
                           f"OS: {len(all_operating_systems)}")

                return {
                    'profiles': all_profiles,
                    'additional': all_additional,
                    'storage': all_storage,
                    'operating_systems': all_operating_systems
                }

            except Exception as e:
                logger.error(f"Error during scraping: {e}", exc_info=True)
                # Take error screenshot
                error_screenshot = self.screenshot_dir / f"error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                await page.screenshot(path=str(error_screenshot), full_page=True)
                logger.info(f"Error screenshot saved: {error_screenshot}")
                raise
            finally:
                try:
                    if context:
                        await context.close()
                finally:
                    if browser:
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
            # Geography selection is optional - page structure may have changed
            # Region selection is what really matters
            logger.warning(f"Could not select geography '{geography}': {e}")
            logger.warning("Continuing without geography selection - region selection should be sufficient")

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
            # Region selection is optional - page structure may have changed
            # Will use whatever region is selected by default
            logger.warning(f"Could not select region '{region}': {e}")
            logger.warning("Continuing with default region - pricing data may be for different region")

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
            # Family selection is optional - page structure may have changed
            # Will use whatever family filter is selected by default
            logger.warning(f"Could not select family '{family}': {e}")
            logger.warning("Continuing with default family filter")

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

    async def _extract_page_data(self, page: Page) -> Dict[str, List[Dict[str, Any]]]:
        """
        Extract pricing and specification data from the current page.

        Returns:
            Dictionary with four lists:
            - 'profiles': Profile family pricing data
            - 'additional': Additional charges data
            - 'storage': Boot volume/storage data
            - 'operating_systems': Operating system pricing data
        """
        # Scroll to top to ensure we see all sections
        await page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(1)

        data = await page.evaluate(r"""
            () => {
                const profiles = [];
                const additional = [];
                const storage = [];
                const operating_systems = [];
                const debugInfo = { sectionsFound: [], tablesFound: 0, rowsPerTable: [], totalRowsProcessed: 0, filteredOut: 0 };

                // === PAGE STRUCTURE DEBUG LOGGING ===
                console.log('='.repeat(80));
                console.log('PAGE STRUCTURE DEBUG');
                console.log('='.repeat(80));

                // Log all headings
                const allHeadings = document.querySelectorAll('h1, h2, h3, h4, h5, h6, [role="heading"]');
                console.log(`\nFound ${allHeadings.length} headings:`);
                allHeadings.forEach((h, i) => {
                    const tag = h.tagName || h.getAttribute('role');
                    const text = h.textContent.trim().substring(0, 80);
                    console.log(`  ${i+1}. <${tag}> "${text}"`);
                });

                // Log all sections/divs with potential section indicators
                const allSections = document.querySelectorAll('[class*="section"], [class*="Section"], [id*="section"], [data-section]');
                console.log(`\nFound ${allSections.length} potential section containers:`);
                Array.from(allSections).slice(0, 20).forEach((s, i) => {
                    const text = s.textContent.substring(0, 100).replace(/\s+/g, ' ');
                    console.log(`  ${i+1}. class="${s.className.substring(0, 50)}" id="${s.id}" text="${text}"`);
                });

                // Log all tables
                const allTables = document.querySelectorAll('table, [role="table"]');
                console.log(`\nFound ${allTables.length} tables total`);

                console.log('='.repeat(80));

                // Helper function to detect and split tiered pricing
                function splitTieredPricing(item) {
                    const text = item.hourly_cost || '';

                    // Check if this looks like tiered pricing (multiple $ amounts)
                    const priceMatches = text.match(/\$\d+\.\d+/g);
                    if (!priceMatches || priceMatches.length <= 1) {
                        // Single price or no price - return as is
                        return [item];
                    }

                    // Multiple prices detected - try to split into tiers
                    // Pattern: "$0.017 per vCPU for profile with 1-8 vCPUs$0.011 per vCPU for profile with 9-127 vCPUs..."
                    const tierPattern = /(\$\d+\.\d+)\s*([^$]+?)(?=\$|$)/g;
                    const tiers = [];
                    let match;

                    while ((match = tierPattern.exec(text)) !== null) {
                        const cost = match[1]; // e.g., "$0.017"
                        const description = match[2].trim(); // e.g., "per vCPU for profile with 1-8 vCPUs"

                        // Try to extract vCPU range from description
                        let tierLabel = '';
                        let vcpuRange = '';

                        // Pattern 1: "with 1-8 vCPUs" or "with 9-127 vCPUs"
                        const rangeMatch = description.match(/with\s+(\d+-\d+)\s*vCPUs?/i);
                        if (rangeMatch) {
                            vcpuRange = rangeMatch[1] + ' vCPUs';
                            tierLabel = ` (${vcpuRange})`;
                        }
                        // Pattern 2: "with more than 127 vCPUs" or "with more than 4 vCPUs"
                        else {
                            const moreThanMatch = description.match(/more than\s+(\d+)\s*vCPUs?/i);
                            if (moreThanMatch) {
                                vcpuRange = moreThanMatch[1] + '+ vCPUs';
                                tierLabel = ` (${vcpuRange})`;
                            }
                        }

                        // Pattern 3: "with 1-2 vCPUs" or "with 3-4 vCPUs" (for SUSE instance-based)
                        if (!vcpuRange) {
                            const instanceMatch = description.match(/instance\s+with\s+(\d+-\d+|more than \d+)\s*vCPUs?/i);
                            if (instanceMatch) {
                                vcpuRange = instanceMatch[1].includes('more than') ?
                                    instanceMatch[1].match(/\d+/)[0] + '+ vCPUs' :
                                    instanceMatch[1] + ' vCPUs';
                                tierLabel = ` (${vcpuRange})`;
                            }
                        }

                        tiers.push({
                            ...item,
                            name: item.name + tierLabel,
                            hourly_cost: cost,
                            description: description,
                            vcpu_range: vcpuRange,
                            tier_description: description
                        });
                    }

                    return tiers.length > 0 ? tiers : [item];
                }

                // Find all sections/tables on the page
                const allElements = document.querySelectorAll('*');
                let currentSection = 'unknown';

                // First pass: identify section headers
                allElements.forEach(el => {
                    const text = el.textContent?.trim() || '';

                    // Look for section headers
                    if (el.tagName.match(/H[1-6]/i) || el.getAttribute('role') === 'heading') {
                        if (text.match(/Profile.*family/i)) {
                            currentSection = 'profiles';
                            debugInfo.sectionsFound.push('Profile family');
                            console.log('Found Profile family section');
                        } else if (text.match(/Additional.*charges/i)) {
                            currentSection = 'additional';
                            debugInfo.sectionsFound.push('Additional charges');
                            console.log('Found Additional charges section');
                        } else if (text.match(/Operating.*system|OS.*pricing/i)) {
                            currentSection = 'operating_systems';
                            debugInfo.sectionsFound.push('Operating systems');
                            console.log('Found Operating systems section');
                        } else if (text.match(/Boot.*volume|Storage/i)) {
                            currentSection = 'storage';
                            debugInfo.sectionsFound.push('Storage/Boot volume');
                            console.log('Found Storage/Boot volume section');
                        }
                    }
                });

                // Second pass: extract data from tables
                const tables = document.querySelectorAll('table, [role="table"]');
                debugInfo.tablesFound = tables.length;
                console.log(`Found ${tables.length} tables`);

                tables.forEach((table, tableIdx) => {
                    // Try to determine which section this table belongs to
                    // Look for nearby headers or section indicators
                    let tableSection = 'profiles'; // default to profiles

                    // Check previous siblings for section headers
                    let prevElement = table.previousElementSibling;
                    let checksRemaining = 10; // Check up to 10 previous siblings

                    while (prevElement && checksRemaining > 0) {
                        const text = prevElement.textContent?.trim() || '';
                        if (text.match(/Profile.*family/i)) {
                            tableSection = 'profiles';
                            break;
                        } else if (text.match(/Additional.*charges/i)) {
                            tableSection = 'additional';
                            break;
                        } else if (text.match(/Operating.*system|OS.*pricing/i)) {
                            tableSection = 'operating_systems';
                            break;
                        } else if (text.match(/Boot.*volume|Storage/i)) {
                            tableSection = 'storage';
                            break;
                        }
                        prevElement = prevElement.previousElementSibling;
                        checksRemaining--;
                    }

                    // Also check parent elements
                    let parent = table.parentElement;
                    checksRemaining = 5;
                    while (parent && checksRemaining > 0) {
                        const text = parent.textContent?.substring(0, 200) || '';
                        if (text.match(/Profile.*family/i) && !text.match(/Additional.*charges|Boot.*volume|Operating.*system/i)) {
                            tableSection = 'profiles';
                            break;
                        } else if (text.match(/Additional.*charges/i)) {
                            tableSection = 'additional';
                            break;
                        } else if (text.match(/Operating.*system|OS.*pricing/i)) {
                            tableSection = 'operating_systems';
                            break;
                        } else if (text.match(/Boot.*volume|Storage/i)) {
                            tableSection = 'storage';
                            break;
                        }
                        parent = parent.parentElement;
                        checksRemaining--;
                    }

                    console.log(`Table ${tableIdx}: Categorized as "${tableSection}"`);

                    // Look for rows (tr or divs with role="row")
                    const rows = table.querySelectorAll('tbody tr, [role="rowgroup"] [role="row"]');
                    debugInfo.rowsPerTable.push({ section: tableSection, rows: rows.length });
                    console.log(`Table ${tableIdx} (${tableSection}): Found ${rows.length} rows`);

                    rows.forEach((row, rowIdx) => {
                        try {
                            debugInfo.totalRowsProcessed++;
                            // Get all cells in the row
                            const cells = row.querySelectorAll('td, [role="cell"]');

                            if (cells.length === 0) {
                                return;
                            }

                            // Extract text from each cell
                            const cellTexts = Array.from(cells).map(cell => cell.textContent?.trim() || '');

                            // Try to identify which cell contains what data
                            const item = {
                                name: '',
                                family: '',
                                vcpu: '',
                                ram: '',
                                storage: '',
                                network: '',
                                gpu: '',
                                hourly_cost: '',
                                description: '',
                                raw_data: cellTexts
                            };

                            // Try to intelligently parse cells
                            cellTexts.forEach((text, idx) => {
                                // Name (usually first cell)
                                // Clean up names by removing metadata
                                if (idx === 0 && text && !item.name) {
                                    let cleanName = text;

                                    // For profile items: Extract just the profile name (e.g., bx2-4x16, cxf-2x4)
                                    // Pattern: starts with letters/numbers, has format like prefix-vCPUxRAM
                                    const profileMatch = cleanName.match(/^([a-z0-9]+-\\d+x\\d+)/i);
                                    if (profileMatch) {
                                        cleanName = profileMatch[1];
                                    } else {
                                        // Fallback: clean up OS names and other items
                                        // Remove "Charge unit name" and everything after it
                                        cleanName = cleanName.replace(/Charge unit name.*$/i, '').trim();
                                        // Remove "Plan ID..." text
                                        cleanName = cleanName.replace(/Plan ID.*$/i, '').trim();
                                        // Remove "Copy to clipboard" text
                                        cleanName = cleanName.replace(/Copy to clipboard/gi, '').trim();
                                        // Remove "Metric" text
                                        cleanName = cleanName.replace(/Metric/gi, '').trim();
                                    }

                                    item.name = cleanName;
                                }
                                // vCPU (contains just numbers or pattern like "2 vCPU" or "4")
                                else if (text.match(/^\d+\s*(vCPU)?$/i) && !item.vcpu) {
                                    item.vcpu = text;
                                }
                                // RAM (contains pattern like "4 GB" or "8 GB" or "16 GiB")
                                else if (text.match(/^\d+(\.\d+)?\s*(GB|GiB|GiB RAM|GB RAM)/i) && !item.ram) {
                                    item.ram = text;
                                }
                                // GPU info (contains GPU vendor/model names)
                                // Examples: "1 x NVIDIA A100 80 GB", "8 x NVIDIA H100 80 GB", "8 x Intel Gaudi3 128 GB"
                                else if (text.match(/NVIDIA|Tesla|Intel.*Gaudi|AMD.*Instinct/i) && text.match(/\d+\s*x/i) && !item.gpu) {
                                    item.gpu = text;
                                }
                                // Instance storage (contains "x" followed by GB/TB, but NOT GPU vendor names)
                                // Examples: "8 x 3200 GB", "8 x 7680 GB"
                                else if (text.match(/\d+\s*x\s*\d+\s*(GB|TB)/i) && !text.match(/NVIDIA|Tesla|Intel.*Gaudi|AMD.*Instinct/i) && !item.storage) {
                                    item.storage = text;
                                }
                                // Network bandwidth (contains "Gbps") - goes in network field, NOT storage
                                else if (text.match(/\d+\s*Gbps/i) && !item.network) {
                                    item.network = text;
                                }
                                // Regular storage (contains "GB" or "TB" with possible "SAN" or "Local")
                                else if ((text.match(/\d+\s*(GB|TB)/i) || text.match(/SAN|Local/i)) && !item.storage) {
                                    item.storage = text;
                                }
                                // Hourly cost - try multiple pricing formats
                                // Store full text that might contain tiered pricing
                                else if (!item.hourly_cost) {
                                    let pricingMatched = false;

                                    // Pattern 1: Standard "$0.053"
                                    if (text.match(/\$\d+\.\d+/)) {
                                        item.hourly_cost = text;
                                        pricingMatched = true;
                                        console.log(`[PRICING] Cell ${idx} matched $format: "${text.substring(0, 50)}"`);
                                    }
                                    // Pattern 2: "USD 0.053" or "0.053 USD"
                                    else if (text.match(/USD\s*\d+\.\d+|\d+\.\d+\s*USD/i)) {
                                        item.hourly_cost = text;
                                        pricingMatched = true;
                                        console.log(`[PRICING] Cell ${idx} matched USD format: "${text.substring(0, 50)}"`);
                                    }
                                    // Pattern 3: Just decimal number in later columns (likely cost)
                                    else if (idx >= 6 && text.match(/^\d+\.\d+$/)) {
                                        item.hourly_cost = '$' + text;
                                        pricingMatched = true;
                                        console.log(`[PRICING] Cell ${idx} matched decimal-only: "${text}" -> "$${text}"`);
                                    }

                                    // Also check element attributes for pricing data
                                    const priceAttr = cells[idx].getAttribute('data-cost') ||
                                                     cells[idx].getAttribute('aria-label') ||
                                                     cells[idx].getAttribute('data-price');
                                    if (!pricingMatched && priceAttr && priceAttr.match(/\$\d+\.\d+|\d+\.\d+/)) {
                                        item.hourly_cost = priceAttr;
                                        console.log(`[PRICING] Cell ${idx} found in attribute: "${priceAttr}"`);
                                    }
                                }
                                // Family (contains text like "Balanced", "Compute", "Memory", etc.)
                                else if (text.match(/Balanced|Compute|Memory|Storage|GPU/i) && !item.family) {
                                    item.family = text;
                                }
                                // Description (longer text fields, but only if not already categorized above)
                                else if (text.length > 10 && !item.description) {
                                    item.description = text;
                                }
                            });

                            // Filter out unwanted items
                            // Skip if: no name, header row, eth0Primary, or no hourly cost
                            if (!item.name || item.name.length === 0) {
                                return;
                            }

                            // Skip header rows
                            if (item.name.match(/^(Profile|Name|Server|Item|Description|Type)$/i)) {
                                console.log(`Skipped header row: ${item.name}`);
                                return;
                            }

                            // Skip eth0Primary items
                            if (item.name.match(/eth0Primary/i)) {
                                console.log(`Filtered out eth0Primary: ${item.name}`);
                                debugInfo.filteredOut++;
                                return;
                            }

                            // Skip items with no hourly cost (except for profiles which might have costs elsewhere)
                            if (!item.hourly_cost && tableSection !== 'profiles') {
                                console.log(`Filtered out item with no cost: ${item.name}`);
                                debugInfo.filteredOut++;
                                return;
                            }

                            // Add to appropriate category
                            // For operating_systems and additional charges, check for tiered pricing
                            if (tableSection === 'profiles') {
                                // Detect flex profiles: names ending with 'f-' followed by vCPUxRAM pattern
                                // Examples: nxf-2x1, cxf-2x4, bxf-2x8, mxf-4x16, etc.
                                if (item.name.match(/[a-z]+f-\d+x\d+$/i) && !item.family) {
                                    item.family = 'Flex';
                                    console.log(`Detected flex profile: ${item.name}`);
                                }

                                // Detect family from profile name prefix (if not already set)
                                // Patterns handle variants: bx2, bx2a, bx2d, bx3d, bx3dc, cx3dc, etc.
                                if (!item.family) {
                                    if (item.name.match(/^bx[23][adc]*-/i)) {
                                        item.family = 'Balanced';
                                    } else if (item.name.match(/^cx[23][adc]*-/i)) {
                                        item.family = 'Compute';
                                    } else if (item.name.match(/^mx[23][adc]*-/i)) {
                                        item.family = 'Memory';
                                    } else if (item.name.match(/^gx[23][adc]*-/i)) {
                                        item.family = 'GPU';
                                    } else if (item.name.match(/^ox[2][adc]*-/i)) {
                                        item.family = 'Storage Optimized';
                                    } else if (item.name.match(/^ux[23][adc]*-/i)) {
                                        item.family = 'Ultra High Memory';
                                    } else if (item.name.match(/^vx[23][adc]*-/i)) {
                                        item.family = 'Very High Memory';
                                    }
                                }

                                profiles.push(item);
                                console.log(`Added profile: ${item.name}`);
                            } else if (tableSection === 'additional') {
                                // Check for tiered pricing in additional charges
                                const items = splitTieredPricing(item);
                                items.forEach(i => {
                                    additional.push(i);
                                    console.log(`Added additional charge: ${i.name}`);
                                });
                            } else if (tableSection === 'operating_systems') {
                                // Check for tiered pricing in OS items (Red Hat, SUSE, etc.)
                                const items = splitTieredPricing(item);
                                items.forEach(i => {
                                    operating_systems.push(i);
                                    console.log(`Added OS item: ${i.name}`);
                                });
                            } else if (tableSection === 'storage') {
                                // Check for tiered pricing in storage items
                                const items = splitTieredPricing(item);
                                items.forEach(i => {
                                    storage.push(i);
                                    console.log(`Added storage item: ${i.name}`);
                                });
                            }
                        } catch (e) {
                            console.error('Error extracting item:', e);
                        }
                    });
                });

                console.log('Extraction complete:', {
                    profilesExtracted: profiles.length,
                    additionalExtracted: additional.length,
                    storageExtracted: storage.length,
                    osExtracted: operating_systems.length,
                    ...debugInfo
                });

                return { profiles, additional, storage, operating_systems, debugInfo };
            }
        """)

        profiles = data.get('profiles', [])
        additional = data.get('additional', [])
        storage = data.get('storage', [])
        operating_systems = data.get('operating_systems', [])
        debug_info = data.get('debugInfo', {})

        logger.info(f"Extraction debug info: {debug_info}")
        logger.info(f"Extracted {len(profiles)} profiles, {len(additional)} additional charges, "
                   f"{len(storage)} storage items, {len(operating_systems)} OS items")

        if len(profiles) == 0 and len(additional) == 0 and len(storage) == 0 and len(operating_systems) == 0:
            logger.warning("No data extracted! Check screenshots and debug info above.")

        return {
            'profiles': profiles,
            'additional': additional,
            'storage': storage,
            'operating_systems': operating_systems
        }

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


def save_to_excel(data: Dict[str, List[Dict[str, Any]]], output_file: str = "ibm_cloud_pricing.xlsx"):
    """
    Save scraped data to an Excel file with multiple sheets and formatting.

    Args:
        data: Dictionary with four keys: 'profiles', 'additional', 'storage', 'operating_systems'
        output_file: Output Excel file path
    """
    profiles = data.get('profiles', [])
    additional = data.get('additional', [])
    storage = data.get('storage', [])
    operating_systems = data.get('operating_systems', [])

    if not profiles and not additional and not storage and not operating_systems:
        logger.warning("No data to save")
        return

    output_path = Path(output_file)

    # Create Excel writer
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Sheet 1: Profile Family
        if profiles:
            df_profiles = pd.DataFrame(profiles)
            df_profiles['last_updated'] = timestamp

            # Reorder columns - include network and gpu columns
            column_order = ['name', 'family', 'vcpu', 'ram', 'storage', 'network', 'gpu', 'hourly_cost', 'last_updated']
            existing_columns = [col for col in column_order if col in df_profiles.columns]
            other_columns = [col for col in df_profiles.columns if col not in column_order and col != 'raw_data']
            df_profiles = df_profiles[existing_columns + other_columns]

            df_profiles.to_excel(writer, sheet_name='Profile Family', index=False)
            logger.info(f"Profile Family sheet: {len(df_profiles)} items")

        # Sheet 2: Additional Charges
        if additional:
            df_additional = pd.DataFrame(additional)
            df_additional['last_updated'] = timestamp

            # Reorder columns - include vcpu_range and tier_description for tiered pricing
            column_order = ['name', 'vcpu_range', 'hourly_cost', 'tier_description', 'description', 'last_updated']
            existing_columns = [col for col in column_order if col in df_additional.columns]
            other_columns = [col for col in df_additional.columns if col not in column_order and col != 'raw_data']
            df_additional = df_additional[existing_columns + other_columns]

            df_additional.to_excel(writer, sheet_name='Additional Charges', index=False)
            logger.info(f"Additional Charges sheet: {len(df_additional)} items")

        # Sheet 3: Storage
        if storage:
            df_storage = pd.DataFrame(storage)
            df_storage['last_updated'] = timestamp

            # Reorder columns - include vcpu_range and tier_description for tiered pricing
            column_order = ['name', 'storage', 'vcpu_range', 'hourly_cost', 'tier_description', 'description', 'last_updated']
            existing_columns = [col for col in column_order if col in df_storage.columns]
            other_columns = [col for col in df_storage.columns if col not in column_order and col != 'raw_data']
            df_storage = df_storage[existing_columns + other_columns]

            df_storage.to_excel(writer, sheet_name='Storage', index=False)
            logger.info(f"Storage sheet: {len(df_storage)} items")

        # Sheet 4: Operating Systems
        if operating_systems:
            df_os = pd.DataFrame(operating_systems)
            df_os['last_updated'] = timestamp

            # Reorder columns - include vcpu_range and tier_description for tiered pricing
            column_order = ['name', 'vcpu_range', 'hourly_cost', 'tier_description', 'description', 'last_updated']
            existing_columns = [col for col in column_order if col in df_os.columns]
            other_columns = [col for col in df_os.columns if col not in column_order and col != 'raw_data']
            df_os = df_os[existing_columns + other_columns]

            df_os.to_excel(writer, sheet_name='Operating Systems', index=False)
            logger.info(f"Operating Systems sheet: {len(df_os)} items")

    # Apply formatting to all sheets
    wb = load_workbook(output_path)

    # IBM Blue header formatting
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]

        # Header formatting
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
    logger.info(f"Total items - Profiles: {len(profiles)}, Additional: {len(additional)}, "
               f"Storage: {len(storage)}, OS: {len(operating_systems)}")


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

        total_items = (len(data.get('profiles', [])) + len(data.get('additional', [])) +
                      len(data.get('storage', [])) + len(data.get('operating_systems', [])))

        if total_items == 0:
            logger.warning("No data was extracted!")
            return 1

        # Save to Excel
        save_to_excel(data, output_file)

        logger.info(f"Scraping completed successfully! Total items: {total_items}")

    except Exception as e:
        logger.error(f"Scraping failed: {e}", exc_info=True)
        return 1

    return 0


async def scrape_all_regions(
    geography: str = "na",
    regions: Optional[List[str]] = None,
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

            total_items = (len(data.get('profiles', [])) + len(data.get('additional', [])) +
                          len(data.get('storage', [])) + len(data.get('operating_systems', [])))
            logger.info(f"Successfully scraped {total_items} total items for region {region}")

        except Exception as e:
            logger.error(f"Failed to scrape region {region}: {e}")
            results[region] = {'profiles': [], 'additional': [], 'storage': [], 'operating_systems': []}

    return results


if __name__ == "__main__":
    import sys
    import os

    # Simple command line argument parsing
    # Usage: python scraper.py [region] [family]
    # Example: python scraper.py us-south all
    # Example: python scraper.py us-east balanced

    region = sys.argv[1] if len(sys.argv) > 1 else "us-south"
    family = sys.argv[2] if len(sys.argv) > 2 else "all"
    output_file = sys.argv[3] if len(sys.argv) > 3 else "ibm_cloud_pricing.xlsx"
    
    # Check for headless mode from environment variable
    # Defaults to True for CI/CD environments
    env_headless = os.getenv('HEADLESS', 'true').lower()
    headless = env_headless in ['true', '1', 'yes']

    exit_code = asyncio.run(main(
        geography="na",
        region=region,
        family=family,
        output_file=output_file,
        headless=headless
    ))
    exit(exit_code)
