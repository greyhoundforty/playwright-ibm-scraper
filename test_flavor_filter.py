"""
Test selecting different flavors from the Filters > Balanced dropdown.
"""

import asyncio
from playwright.async_api import async_playwright
import json


async def test_flavor_filter():
    """Test selecting 'Additional storage' from the flavor filter dropdown."""

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        print("Navigating to Kubernetes pricing page...")
        await page.goto(
            "https://cloud.ibm.com/containers/cluster-management/catalog/pricing",
            wait_until="load",
            timeout=90000
        )

        await asyncio.sleep(5)
        print("Page loaded")

        # Take initial screenshot
        await page.screenshot(path="screenshots/k8s_before_filter.png", full_page=True)
        print("Initial screenshot saved")

        # Find and click the "Balanced" dropdown
        print("\n=== Clicking Balanced dropdown ===")

        try:
            # Find the dropdown button that says "BalancedOpen menu"
            balanced_button = page.locator('button:has-text("Balanced")').filter(has_text="Open menu")

            if await balanced_button.count() > 0:
                print("Found Balanced dropdown button")
                await balanced_button.click()
                print("Clicked Balanced dropdown")

                # Wait for dropdown menu to open
                await asyncio.sleep(2)

                # Take screenshot of open dropdown
                await page.screenshot(path="screenshots/k8s_dropdown_open.png", full_page=True)
                print("Dropdown open screenshot saved")

                # Get dropdown options
                print("\n=== Exploring dropdown options ===")

                options = await page.evaluate("""
                    () => {
                        const results = [];

                        // Look for the opened dropdown menu
                        const dropdownMenus = document.querySelectorAll('.cds--list-box__menu, [role="listbox"]');

                        dropdownMenus.forEach(menu => {
                            if (menu.offsetParent !== null) { // visible
                                const items = menu.querySelectorAll('[role="option"], .cds--list-box__menu-item');

                                items.forEach(item => {
                                    results.push({
                                        text: item.textContent.trim(),
                                        selected: item.getAttribute('aria-selected') === 'true',
                                        classes: item.className
                                    });
                                });
                            }
                        });

                        return results;
                    }
                """)

                print("Dropdown options:")
                for opt in options:
                    selected_mark = " ✓" if opt['selected'] else ""
                    print(f"  - {opt['text']}{selected_mark}")

                # Try to click "Additional storage" option
                print("\n=== Selecting 'Additional storage' ===")

                # Look for the option containing "Additional storage"
                storage_option = page.locator('[role="option"]:has-text("Additional storage"), .cds--list-box__menu-item:has-text("Additional storage")')

                if await storage_option.count() > 0:
                    print("Found 'Additional storage' option")
                    await storage_option.click()
                    print("Clicked 'Additional storage'")

                    # Wait for table to update
                    await asyncio.sleep(3)

                    # Take screenshot after selection
                    await page.screenshot(path="screenshots/k8s_after_storage_filter.png", full_page=True)
                    print("After selection screenshot saved")

                    # Extract worker nodes
                    print("\n=== Extracting worker nodes with 'Additional storage' filter ===")

                    worker_nodes = await page.evaluate("""
                        () => {
                            const results = [];
                            const tbody = document.querySelector('.cds--structured-list-tbody');

                            if (!tbody) {
                                return { error: 'No tbody found', results: [] };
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

                            return { results, total: results.length };
                        }
                    """)

                    print(f"\nFound {len(worker_nodes.get('results', []))} worker nodes")

                    for node in worker_nodes.get('results', []):
                        print(f"\n{node['flavor']}")
                        print(f"  vCPU: {node['vcpu']}, RAM: {node['memory']}")
                        print(f"  Primary: {node['primary_storage']}, Secondary: {node['secondary_storage']}")
                        print(f"  Network: {node['network_speed']}, GPU: {node['gpu']}")
                        print(f"  Cost: {node['hourly_cost']}")

                    # Save results
                    with open('k8s_storage_flavors.json', 'w') as f:
                        json.dump(worker_nodes, f, indent=2)
                    print("\nResults saved to k8s_storage_flavors.json")

                else:
                    print("'Additional storage' option not found in dropdown")
                    print("Available options:", [opt['text'] for opt in options])

            else:
                print("Balanced dropdown button not found")

        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            await page.screenshot(path="screenshots/k8s_filter_error.png", full_page=True)

        print("\nBrowser will stay open for 30 seconds for inspection...")
        await asyncio.sleep(30)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(test_flavor_filter())
