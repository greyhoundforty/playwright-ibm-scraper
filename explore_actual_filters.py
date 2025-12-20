"""
Explore the actual Filters section to find filterable controls.
"""

import asyncio
from playwright.async_api import async_playwright
import json


async def explore_filters_section():
    """Explore the Filters section for actual filter controls."""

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

        # Explore the Filters section
        print("\n=== Exploring Filters Section Structure ===")

        filters_structure = await page.evaluate("""
            () => {
                const results = {
                    filters_heading: null,
                    filter_controls: [],
                    use_case_tiles: []
                };

                // Find Filters heading
                const filtersHeading = Array.from(document.querySelectorAll('h2')).find(h =>
                    h.textContent.trim() === 'Filters'
                );

                if (filtersHeading) {
                    results.filters_heading = {
                        text: filtersHeading.textContent.trim(),
                        parent_classes: filtersHeading.parentElement?.className
                    };

                    // Find the container after the Filters heading
                    let container = filtersHeading.parentElement;

                    // Look for filter controls (dropdowns, checkboxes, radio buttons, etc.)
                    const dropdowns = container.querySelectorAll('select, [role="combobox"], [role="listbox"]');
                    const checkboxes = container.querySelectorAll('input[type="checkbox"], [role="checkbox"]');
                    const radios = container.querySelectorAll('input[type="radio"], [role="radio"]');
                    const buttons = container.querySelectorAll('button, [role="button"]');

                    results.filter_controls.push({
                        type: 'dropdowns',
                        count: dropdowns.length,
                        items: Array.from(dropdowns).map(el => ({
                            tag: el.tagName,
                            name: el.name || el.getAttribute('aria-label'),
                            options: Array.from(el.querySelectorAll('option')).map(opt => opt.textContent.trim())
                        }))
                    });

                    results.filter_controls.push({
                        type: 'checkboxes',
                        count: checkboxes.length,
                        items: Array.from(checkboxes).slice(0, 10).map(el => ({
                            name: el.name || el.getAttribute('aria-label'),
                            checked: el.checked,
                            value: el.value
                        }))
                    });

                    results.filter_controls.push({
                        type: 'radios',
                        count: radios.length,
                        items: Array.from(radios).slice(0, 10).map(el => ({
                            name: el.name || el.getAttribute('aria-label'),
                            checked: el.checked,
                            value: el.value
                        }))
                    });

                    results.filter_controls.push({
                        type: 'buttons',
                        count: buttons.length,
                        items: Array.from(buttons).slice(0, 10).map(el => ({
                            text: el.textContent.trim().substring(0, 50),
                            classes: el.className
                        }))
                    });
                }

                // Also look for use case tiles to understand their structure
                const useCaseHeading = Array.from(document.querySelectorAll('h2, h3')).find(h =>
                    h.textContent.includes('Use cases')
                );

                if (useCaseHeading) {
                    const container = useCaseHeading.parentElement;
                    const tiles = container.querySelectorAll('.cds--tile, [class*="tile"]');

                    results.use_case_tiles = Array.from(tiles).slice(0, 10).map(tile => ({
                        text: tile.textContent.trim().substring(0, 100),
                        classes: tile.className,
                        clickable: tile.tagName === 'BUTTON' || tile.getAttribute('role') === 'button',
                        selected: tile.classList.contains('selected') || tile.getAttribute('aria-selected') === 'true'
                    }));
                }

                return results;
            }
        """)

        print("\n=== Filters Section ===")
        if filters_structure['filters_heading']:
            print(f"Found Filters heading: {filters_structure['filters_heading']}")

        print("\n=== Filter Controls ===")
        for control_group in filters_structure['filter_controls']:
            print(f"\n{control_group['type'].upper()}: {control_group['count']} found")
            if control_group['items']:
                for item in control_group['items'][:5]:
                    print(f"  {item}")

        print("\n=== Use Case Tiles ===")
        for tile in filters_structure['use_case_tiles']:
            print(f"\nTile: {tile['text'][:50]}")
            print(f"  Clickable: {tile['clickable']}, Selected: {tile['selected']}")
            print(f"  Classes: {tile['classes']}")

        # Save results
        with open('filters_structure.json', 'w') as f:
            json.dump(filters_structure, f, indent=2)
        print("\n=== Results saved to filters_structure.json ===")

        # Take screenshot
        await page.screenshot(path="screenshots/k8s_filters_structure.png", full_page=True)
        print("Screenshot saved")

        print("\nBrowser will stay open for 30 seconds for inspection...")
        await asyncio.sleep(30)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(explore_filters_section())
