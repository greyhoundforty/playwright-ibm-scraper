"""
Scrape all Kubernetes worker node use cases and deduplicate results.

This script scrapes worker nodes from all available use cases (Balanced, Additional storage,
GPU, RAM intensive, Data intensive) and combines them into a single deduplicated list.
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from playwright.async_api import async_playwright, Page, Browser
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

from k8s_config import EXCEL_CONFIG, LOGGING_CONFIG

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOGGING_CONFIG['level']),
    format=LOGGING_CONFIG['format']
)
logger = logging.getLogger(__name__)


# All available use cases
USE_CASES = [
    ("balanced", "Balanced"),
    ("additional-storage", "Additional storage"),
    ("gpu", "GPU"),
    ("ram-intensive", "RAM intensive"),
    ("data-intensive", "Data intensive"),
]


async def scrape_use_case(page: Page, use_case_key: str, use_case_display: str) -> List[Dict[str, Any]]:
    """
    Scrape worker nodes for a specific use case.

    Args:
        page: Playwright page object
        use_case_key: Use case key (e.g., 'additional-storage')
        use_case_display: Display name (e.g., 'Additional storage')

    Returns:
        List of worker node dictionaries
    """
    logger.info(f"Scraping use case: {use_case_display}")

    try:
        # Click the use case dropdown
        if use_case_key != "balanced":
            # Scroll to make filters visible
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            await asyncio.sleep(1)

            # Find the use case dropdown by looking for one containing known use case values
            # Try to find a dropdown that shows "Balanced", "Additional storage", "GPU", etc.
            use_case_keywords = ["Balanced", "Additional storage", "GPU", "RAM intensive", "Data intensive"]

            dropdown_found = False
            all_dropdowns = page.locator('button.cds--list-box__field')
            dropdown_count = await all_dropdowns.count()

            for i in range(dropdown_count):
                dropdown_text = await all_dropdowns.nth(i).text_content()

                # Check if this dropdown's text matches any use case keyword
                if dropdown_text and any(keyword in dropdown_text for keyword in use_case_keywords):
                    logger.info(f"Found use case dropdown at position {i}: {dropdown_text}")
                    await all_dropdowns.nth(i).click()
                    await asyncio.sleep(2)
                    dropdown_found = True
                    break

            if not dropdown_found:
                logger.warning("Could not find use case dropdown")
                return []

            # Click the use case option
            option = page.locator(f'[role="option"]:has-text("{use_case_display}")')

            if await option.count() > 0:
                await option.click()
                await asyncio.sleep(3)  # Wait for table to update
                logger.info(f"Selected '{use_case_display}' filter")
            else:
                logger.warning(f"'{use_case_display}' option not found in dropdown")
                # Close the dropdown
                await page.keyboard.press('Escape')
                await asyncio.sleep(1)
                return []

        # Extract worker nodes
        worker_nodes = await page.evaluate("""
            () => {
                const results = [];
                const tbody = document.querySelector('.cds--structured-list-tbody');

                if (!tbody) {
                    return [];
                }

                const rows = tbody.querySelectorAll('.cds--structured-list-row');

                rows.forEach(row => {
                    const cells = row.querySelectorAll('.cds--structured-list-td');
                    const cellTexts = Array.from(cells).map(cell => cell.textContent.trim());

                    if (cellTexts.length >= 8 && cellTexts[0] && cellTexts[7].match(/\\$\\d+\\.\\d+/)) {
                        results.push({
                            flavor: cellTexts[0],
                            vcpu: cellTexts[1],
                            memory: cellTexts[2],
                            primary_storage: cellTexts[3],
                            secondary_storage: cellTexts[4],
                            network_speed: cellTexts[5],
                            gpu: cellTexts[6],
                            hourly_cost: cellTexts[7]
                        });
                    }
                });

                return results;
            }
        """)

        # Add use_case to each node
        for node in worker_nodes:
            node['use_case'] = use_case_display

        logger.info(f"Found {len(worker_nodes)} worker nodes for '{use_case_display}'")
        return worker_nodes

    except Exception as e:
        logger.error(f"Error scraping '{use_case_display}': {e}")
        return []


async def scrape_all_use_cases(headless: bool = False) -> Dict[str, Any]:
    """
    Scrape all use cases and return combined results.

    Args:
        headless: Whether to run browser in headless mode

    Returns:
        Dictionary with all_nodes, deduplicated_nodes, and stats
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
                launch_kwargs = {"headless": headless}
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

                # Navigate to pricing page
                url = "https://cloud.ibm.com/containers/cluster-management/catalog/pricing"
                logger.info(f"Navigating to {url}...")
                await page.goto(url, wait_until="domcontentloaded", timeout=90000)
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
            await asyncio.sleep(5)

            # Scrape each use case
            all_nodes = []
            use_case_stats = {}

            for use_case_key, use_case_display in USE_CASES:
                nodes = await scrape_use_case(page, use_case_key, use_case_display)
                all_nodes.extend(nodes)
                use_case_stats[use_case_display] = len(nodes)

            # Take final screenshot
            await page.screenshot(path="screenshots/k8s_all_use_cases.png", full_page=True)
            logger.info("Screenshot saved: screenshots/k8s_all_use_cases.png")

            # Deduplicate by flavor name
            logger.info(f"\nTotal nodes before deduplication: {len(all_nodes)}")

            # Group by flavor to track which use cases each flavor appears in
            flavor_dict = {}
            for node in all_nodes:
                flavor = node['flavor']
                if flavor not in flavor_dict:
                    flavor_dict[flavor] = {
                        'flavor': node['flavor'],
                        'vcpu': node['vcpu'],
                        'memory': node['memory'],
                        'primary_storage': node['primary_storage'],
                        'secondary_storage': node['secondary_storage'],
                        'network_speed': node['network_speed'],
                        'gpu': node['gpu'],
                        'hourly_cost': node['hourly_cost'],
                        'use_cases': [node['use_case']]
                    }
                else:
                    # Add use case if not already present
                    if node['use_case'] not in flavor_dict[flavor]['use_cases']:
                        flavor_dict[flavor]['use_cases'].append(node['use_case'])

            deduplicated_nodes = list(flavor_dict.values())

            # Convert use_cases list to comma-separated string
            for node in deduplicated_nodes:
                node['use_cases'] = ', '.join(sorted(node['use_cases']))

            logger.info(f"Total unique flavors: {len(deduplicated_nodes)}")

            return {
                'all_nodes': all_nodes,
                'deduplicated_nodes': deduplicated_nodes,
                'use_case_stats': use_case_stats,
                'total_before': len(all_nodes),
                'total_after': len(deduplicated_nodes),
                'duplicates_removed': len(all_nodes) - len(deduplicated_nodes)
            }

        finally:
            try:
                if context:
                    await context.close()
            finally:
                if browser:
                    await browser.close()
            logger.info("Browser closed")


def detect_family(flavor: str) -> str:
    """
    Detect the worker node family from the flavor name.

    Args:
        flavor: The flavor name (e.g., 'bx2.4x16')

    Returns:
        The family name
    """
    from k8s_config import WORKER_NODE_FAMILIES

    # Extract prefix (e.g., 'bx2' from 'bx2.4x16')
    for prefix, family in WORKER_NODE_FAMILIES.items():
        if flavor.startswith(prefix):
            return family

    return 'Unknown'


def save_to_excel(data: List[Dict[str, Any]], output_file: Optional[str] = None):
    """
    Save deduplicated worker node data to Excel with formatting.

    Args:
        data: List of dictionaries containing worker node data
        output_file: Path to output Excel file
    """
    if output_file is None:
        output_file = "ibm_cloud_k8s_all_use_cases.xlsx"

    logger.info(f"Saving {len(data)} unique worker nodes to {output_file}...")

    # Detect family for each node
    for item in data:
        item['family'] = detect_family(item['flavor'])

    # Add last_updated timestamp
    for item in data:
        item['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Create DataFrame
    df = pd.DataFrame(data)

    # Reorder columns
    column_order = ['flavor', 'family', 'vcpu', 'memory', 'primary_storage',
                    'secondary_storage', 'network_speed', 'gpu', 'hourly_cost',
                    'use_cases', 'last_updated']

    # Only include columns that exist in the data
    column_order = [col for col in column_order if col in df.columns]
    df = df[column_order]

    # Sort by family and flavor
    df = df.sort_values(['family', 'flavor'])

    # Save to Excel
    df.to_excel(output_file, sheet_name='All Worker Nodes', index=False, engine='openpyxl')

    # Apply formatting
    wb = load_workbook(output_file)
    ws = wb['All Worker Nodes']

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

        adjusted_width = min(max_length + 2, 60)  # Wider for use_cases column
        ws.column_dimensions[column_letter].width = adjusted_width

    wb.save(output_file)
    logger.info(f"Excel file saved successfully: {output_file}")


async def main(output_file: Optional[str] = None, headless: bool = False):
    """
    Main function to scrape all use cases and deduplicate.

    Args:
        output_file: Path to output Excel file
        headless: Whether to run browser in headless mode
    """
    logger.info("Starting Kubernetes all use cases scraper...")

    # Scrape all use cases
    results = await scrape_all_use_cases(headless=headless)

    # Display statistics
    logger.info("\n" + "="*60)
    logger.info("SCRAPING STATISTICS")
    logger.info("="*60)

    logger.info("\nWorker nodes per use case:")
    for use_case, count in results['use_case_stats'].items():
        logger.info(f"  {use_case:25s}: {count:3d} flavors")

    logger.info(f"\nTotal nodes before deduplication: {results['total_before']}")
    logger.info(f"Total unique flavors:              {results['total_after']}")
    logger.info(f"Duplicates removed:                {results['duplicates_removed']}")

    # Save to Excel
    save_to_excel(results['deduplicated_nodes'], output_file)

    logger.info(f"\nScraping completed successfully!")
    logger.info(f"Output: {output_file or 'ibm_cloud_k8s_all_use_cases.xlsx'}")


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

    # Determine headless mode (priority: CLI flag > env var > default False)
    if headless is None:
        env_headless = os.getenv('HEADLESS', '').lower()
        if env_headless in ['true', '1', 'yes']:
            headless = True
        elif env_headless in ['false', '0', 'no']:
            headless = False
        else:
            headless = False  # Default for this script

    asyncio.run(main(output_file=output_file, headless=headless))
