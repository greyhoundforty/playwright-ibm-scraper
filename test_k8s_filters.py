"""
Test script to explore Kubernetes pricing filters and use cases.
Tests selecting different use cases like 'Additional Storage'.
"""

import asyncio
from playwright.async_api import async_playwright
import json


async def test_filters():
    """Test selecting different use case filters."""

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
        await page.screenshot(path="screenshots/k8s_filters_initial.png", full_page=True)
        print("Initial screenshot saved")

        # Explore the Filters section
        print("\n=== Exploring Filters Section ===")

        filters_info = await page.evaluate("""
            () => {
                const results = {
                    use_case_heading: null,
                    use_case_options: [],
                    filters_section: null
                };

                // Find "Use cases" heading
                const useCaseHeading = Array.from(document.querySelectorAll('h2, h3')).find(h =>
                    h.textContent.includes('Use cases') || h.textContent.includes('use cases')
                );

                if (useCaseHeading) {
                    results.use_case_heading = {
                        text: useCaseHeading.textContent.trim(),
                        tag: useCaseHeading.tagName,
                        classes: useCaseHeading.className
                    };

                    // Find parent container
                    let container = useCaseHeading.parentElement;

                    // Look for use case options (likely tiles or buttons)
                    const options = container.querySelectorAll('h3, button, [role="button"], .cds--tile');

                    results.use_case_options = Array.from(options).slice(0, 10).map(opt => ({
                        tag: opt.tagName,
                        text: opt.textContent.trim().substring(0, 100),
                        classes: opt.className,
                        clickable: opt.tagName === 'BUTTON' || opt.hasAttribute('role')
                    }));
                }

                // Find Filters heading
                const filtersHeading = Array.from(document.querySelectorAll('h2')).find(h =>
                    h.textContent.trim() === 'Filters'
                );

                if (filtersHeading) {
                    results.filters_section = {
                        text: filtersHeading.textContent.trim(),
                        next_sibling_tag: filtersHeading.nextElementSibling?.tagName,
                        next_sibling_classes: filtersHeading.nextElementSibling?.className
                    };
                }

                return results;
            }
        """)

        print("\n=== Use Cases Section ===")
        if filters_info['use_case_heading']:
            print(f"Found heading: {filters_info['use_case_heading']['text']}")
            print(f"\nUse case options found:")
            for opt in filters_info['use_case_options']:
                print(f"  - {opt['text'][:50]}")
                print(f"    Tag: {opt['tag']}, Clickable: {opt['clickable']}")

        print("\n=== Filters Section ===")
        if filters_info['filters_section']:
            print(f"Found: {filters_info['filters_section']}")

        # Try to find and click "Additional storage" option
        print("\n=== Attempting to select 'Additional storage' ===")

        try:
            # Strategy 1: Look for H3 with "Additional storage" text
            additional_storage_selector = 'h3:has-text("Additional storage")'

            # Check if it exists
            additional_storage = await page.query_selector(additional_storage_selector)

            if additional_storage:
                print("Found 'Additional storage' heading")

                # Check if it's clickable or if we need to click a parent/sibling
                is_clickable = await additional_storage.evaluate('el => el.tagName === "BUTTON" || el.hasAttribute("onclick") || el.parentElement?.tagName === "BUTTON"')

                if is_clickable:
                    print("Element or parent is clickable, clicking...")
                    await additional_storage.click()
                else:
                    # Try clicking the parent tile/card using locator
                    print("Trying to click parent tile...")
                    try:
                        # Try to find and click the parent tile
                        parent_tile = page.locator('h3:has-text("Additional storage")').locator('..')
                        await parent_tile.click()
                        print("Clicked parent tile")
                    except Exception as e:
                        print(f"Could not click parent: {e}")
                        # Just try clicking the h3 directly
                        try:
                            await additional_storage.click()
                            print("Clicked h3 directly")
                        except Exception as e2:
                            print(f"Could not click h3: {e2}")

                # Wait for content to update
                await asyncio.sleep(3)

                # Take screenshot after selection
                await page.screenshot(path="screenshots/k8s_filters_additional_storage.png", full_page=True)
                print("Screenshot after selection saved")

                # Extract worker nodes after filter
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

                for node in worker_nodes.get('results', [])[:10]:
                    print(f"\n{node['flavor']}")
                    print(f"  vCPU: {node['vcpu']}, RAM: {node['memory']}")
                    print(f"  Primary: {node['primary_storage']}, Secondary: {node['secondary_storage']}")
                    print(f"  Network: {node['network_speed']}, GPU: {node['gpu']}")
                    print(f"  Cost: {node['hourly_cost']}")

                # Save results
                with open('k8s_additional_storage_nodes.json', 'w') as f:
                    json.dump(worker_nodes, f, indent=2)
                print("\nResults saved to k8s_additional_storage_nodes.json")

            else:
                print("'Additional storage' option not found")

                # Try to list all available options
                print("\n=== Available use case options ===")
                all_options = await page.evaluate("""
                    () => {
                        const options = [];
                        const headings = document.querySelectorAll('h3');

                        headings.forEach(h => {
                            const text = h.textContent.trim();
                            if (text && text.length < 50) {
                                options.push({
                                    text: text,
                                    classes: h.className,
                                    parent_classes: h.parentElement?.className
                                });
                            }
                        });

                        return options;
                    }
                """)

                for opt in all_options[:15]:
                    print(f"  - {opt['text']}")

        except Exception as e:
            print(f"Error: {e}")
            await page.screenshot(path="screenshots/k8s_filters_error.png", full_page=True)

        print("\nBrowser will stay open for 30 seconds for inspection...")
        await asyncio.sleep(30)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(test_filters())
