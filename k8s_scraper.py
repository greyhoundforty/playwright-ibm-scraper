"""
IBM Cloud Kubernetes/OpenShift (IKS/ROKS) Pricing Scraper

This scraper extracts worker node pricing from IBM Cloud Kubernetes Service
and Red Hat OpenShift on IBM Cloud pricing pages.

Usage:
    python k8s_scraper.py
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from playwright.async_api import async_playwright, Page, Browser
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

from k8s_config import (
    SCRAPER_CONFIG,
    EXCEL_CONFIG,
    LOGGING_CONFIG,
    EXTRACTION_CONFIG,
    WORKER_NODE_FAMILIES,
)

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOGGING_CONFIG['level']),
    format=LOGGING_CONFIG['format']
)
logger = logging.getLogger(__name__)


class K8sPricingScraper:
    """Scraper for IBM Cloud Kubernetes/OpenShift worker node pricing."""

    def __init__(self, url: str, use_case: str = "balanced", headless: bool = True):
        """
        Initialize the scraper.

        Args:
            url: The pricing page URL
            use_case: Use case filter (balanced, additional-storage, gpu, ram-intensive, data-intensive)
            headless: Whether to run browser in headless mode
        """
        self.url = url
        self.use_case = use_case
        self.headless = headless
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

    async def scrape(self) -> List[Dict[str, Any]]:
        """
        Main scraping method that orchestrates the entire process.

        Returns:
            List of dictionaries containing worker node pricing data
        """
        async with async_playwright() as p:
            logger.info("Launching browser...")
            self.browser = await p.chromium.launch(headless=self.headless)
            self.page = await self.browser.new_page()

            try:
                # Navigate to pricing page
                logger.info(f"Navigating to {self.url}...")
                await self.page.goto(
                    self.url,
                    wait_until="load",
                    timeout=SCRAPER_CONFIG['timeout']
                )

                # Wait for dynamic content to render
                logger.info(f"Waiting {SCRAPER_CONFIG['page_wait']} seconds for page to render...")
                await asyncio.sleep(SCRAPER_CONFIG['page_wait'])

                # Select use case filter if not balanced (default)
                if self.use_case.lower() != "balanced":
                    await self._select_use_case(self.use_case)

                # Take screenshot for verification
                await self.page.screenshot(
                    path="screenshots/k8s_pricing_page.png",
                    full_page=True
                )
                logger.info("Screenshot saved: screenshots/k8s_pricing_page.png")

                # Extract worker node data
                worker_nodes = await self._extract_worker_nodes()
                logger.info(f"Extracted {len(worker_nodes)} worker node flavors")

                return worker_nodes

            except Exception as e:
                logger.error(f"Error during scraping: {e}")
                # Take error screenshot
                await self.page.screenshot(path="screenshots/k8s_error.png", full_page=True)
                logger.info("Error screenshot saved: screenshots/k8s_error.png")
                raise

            finally:
                if self.browser:
                    await self.browser.close()
                    logger.info("Browser closed")

    async def _select_use_case(self, use_case: str):
        """
        Select a use case filter from the dropdown.

        Args:
            use_case: Use case to select (additional-storage, gpu, ram-intensive, data-intensive)
        """
        assert self.page is not None, "Page is not initialized"

        logger.info(f"Selecting use case filter: {use_case}")

        # Map use case parameter to display text
        use_case_map = {
            "additional-storage": "Additional storage",
            "gpu": "GPU",
            "ram-intensive": "RAM intensive",
            "data-intensive": "Data intensive",
            "compute-intensive": "Compute intensive",
        }

        display_text = use_case_map.get(use_case.lower(), use_case)

        try:
            # Find and click the "Balanced" dropdown button
            balanced_button = self.page.locator('button:has-text("Balanced")').filter(has_text="Open menu")

            if await balanced_button.count() > 0:
                logger.info("Found use case dropdown, clicking...")
                await balanced_button.click()
                await asyncio.sleep(2)

                # Click the desired use case option
                option = self.page.locator(f'[role="option"]:has-text("{display_text}")')

                if await option.count() > 0:
                    logger.info(f"Found '{display_text}' option, clicking...")
                    await option.click()
                    await asyncio.sleep(3)  # Wait for table to update
                    logger.info(f"Successfully selected '{display_text}' filter")
                else:
                    logger.warning(f"'{display_text}' option not found in dropdown")
            else:
                logger.warning("Use case dropdown button not found")

        except Exception as e:
            logger.error(f"Error selecting use case filter: {e}")
            raise

    async def _extract_worker_nodes(self) -> List[Dict[str, Any]]:
        """
        Extract worker node pricing data from the page.

        Returns:
            List of dictionaries with worker node data
        """
        assert self.page is not None, "Page is not initialized"

        logger.info("Extracting worker node data...")

        worker_nodes = await self.page.evaluate("""
            () => {
                const results = [];

                // Find the structured list tbody
                const tbody = document.querySelector('.cds--structured-list-tbody');

                if (!tbody) {
                    console.log('Worker nodes tbody not found');
                    return [];
                }

                console.log('Found worker nodes tbody');

                // Get all rows
                const rows = tbody.querySelectorAll('.cds--structured-list-row');
                console.log(`Found ${rows.length} rows`);

                rows.forEach((row, idx) => {
                    const cells = row.querySelectorAll('.cds--structured-list-td');

                    if (cells.length === 0) return;

                    const cellTexts = Array.from(cells).map(cell => cell.textContent.trim());
                    console.log(`Row ${idx}:`, cellTexts);

                    // Expected columns: Flavor, vCPU, Memory, Primary storage, Secondary storage, Network speed, GPU, Cost
                    if (cellTexts.length >= 8) {
                        const item = {
                            flavor: cellTexts[0],
                            vcpu: cellTexts[1],
                            memory: cellTexts[2],
                            primary_storage: cellTexts[3],
                            secondary_storage: cellTexts[4],
                            network_speed: cellTexts[5],
                            gpu: cellTexts[6],
                            hourly_cost: cellTexts[7],
                            raw_data: cellTexts
                        };

                        // Only add if we have a valid flavor and cost
                        if (item.flavor && item.hourly_cost && item.hourly_cost.match(/\\$\\d+\\.\\d+/)) {
                            results.push(item);
                            console.log(`Added: ${item.flavor} - ${item.hourly_cost}`);
                        }
                    }
                });

                console.log(`Total items extracted: ${results.length}`);
                return results;
            }
        """)

        # Post-process the data
        processed_nodes = []
        for node in worker_nodes:
            # Detect family from flavor name
            family = self._detect_family(node['flavor'])

            # Clean up data
            processed_node = {
                'flavor': node['flavor'],
                'family': family,
                'vcpu': node['vcpu'],
                'memory': node['memory'],
                'primary_storage': node['primary_storage'],
                'secondary_storage': node['secondary_storage'],
                'network_speed': node['network_speed'],
                'gpu': node['gpu'] if node['gpu'] != '--' else '',
                'hourly_cost': node['hourly_cost'],
            }
            processed_nodes.append(processed_node)

        return processed_nodes

    def _detect_family(self, flavor: str) -> str:
        """
        Detect the worker node family from the flavor name.

        Args:
            flavor: The flavor name (e.g., 'bx2.4x16')

        Returns:
            The family name
        """
        # Extract prefix (e.g., 'bx2' from 'bx2.4x16')
        for prefix, family in WORKER_NODE_FAMILIES.items():
            if flavor.startswith(prefix):
                return family

        return 'Unknown'


def save_to_excel(data: List[Dict[str, Any]], output_file: Optional[str] = None):
    """
    Save worker node data to Excel with formatting.

    Args:
        data: List of dictionaries containing worker node data
        output_file: Path to output Excel file
    """
    if output_file is None:
        output_file = EXCEL_CONFIG['output_file']

    logger.info(f"Saving {len(data)} worker nodes to {output_file}...")

    # Add last_updated timestamp
    for item in data:
        item['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Create DataFrame
    df = pd.DataFrame(data)

    # Reorder columns
    column_order = ['flavor', 'family', 'vcpu', 'memory', 'primary_storage',
                    'secondary_storage', 'network_speed', 'gpu', 'hourly_cost', 'last_updated']

    # Only include columns that exist in the data
    column_order = [col for col in column_order if col in df.columns]
    df = df[column_order]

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


async def main(use_case: str = "balanced", output_file: Optional[str] = None, headless: bool = False):
    """
    Main function to run the scraper.

    Args:
        use_case: Use case filter (balanced, additional-storage, gpu, ram-intensive, data-intensive)
        output_file: Path to output Excel file
        headless: Whether to run browser in headless mode
    """
    logger.info("Starting IBM Cloud Kubernetes/OpenShift pricing scraper...")
    logger.info(f"Use case: {use_case}")

    # Initialize scraper
    scraper = K8sPricingScraper(
        url=SCRAPER_CONFIG['url'],
        use_case=use_case,
        headless=headless
    )

    # Scrape worker node pricing
    worker_nodes = await scraper.scrape()

    if not worker_nodes:
        logger.warning("No worker nodes extracted!")
        return

    # Save to Excel
    save_to_excel(worker_nodes, output_file)

    logger.info(f"Scraping completed successfully! Found {len(worker_nodes)} worker node flavors.")


if __name__ == "__main__":
    import sys
    import os

    # Parse command-line arguments
    use_case = "balanced"  # default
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
        use_case = positional_args[0]
    if len(positional_args) > 1:
        output_file = positional_args[1]

    # Determine headless mode (priority: CLI flag > env var > config)
    if headless is None:
        env_headless = os.getenv('HEADLESS', '').lower()
        if env_headless in ['true', '1', 'yes']:
            headless = True
        elif env_headless in ['false', '0', 'no']:
            headless = False
        else:
            headless = SCRAPER_CONFIG['headless']

    asyncio.run(main(
        use_case=use_case,
        output_file=output_file,
        headless=headless
    ))
