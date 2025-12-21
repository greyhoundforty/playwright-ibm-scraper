"""
Explore IBM Cloud Bare Metal Server provisioning page structure.

This script navigates to the bare metal provisioning page and examines:
- Geography dropdown options
- Region dropdown options per geography
- Generation selector options
- Family selector options
- Pricing table structure
"""

import asyncio
from playwright.async_api import async_playwright

async def explore_bare_metal_page():
    """Explore the bare metal provisioning page structure."""

    async with async_playwright() as p:
        print("Launching browser...")
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        try:
            # Navigate to bare metal provisioning page
            url = "https://cloud.ibm.com/infrastructure/provision/bm"
            print(f"\nNavigating to {url}...")
            await page.goto(url, wait_until="load", timeout=90000)

            # Wait for page to render
            print("Waiting for page to render...")
            await asyncio.sleep(5)

            # Take initial screenshot
            await page.screenshot(path="screenshots/bare_metal_initial.png", full_page=True)
            print("Screenshot saved: screenshots/bare_metal_initial.png")

            # Explore Geography dropdown
            print("\n=== GEOGRAPHY DROPDOWN ===")
            geography_selectors = [
                'select[name*="geography"]',
                'select[id*="geography"]',
                'select:has(option[value*="na"])',
                'select:has(option:has-text("North America"))',
            ]

            geography_found = False
            for selector in geography_selectors:
                try:
                    geo_dropdown = page.locator(selector).first
                    if await geo_dropdown.count() > 0:
                        print(f"\nFound geography dropdown with selector: {selector}")

                        # Get all geography options
                        options = await page.evaluate(f"""
                            () => {{
                                const select = document.querySelector('{selector}');
                                if (!select) return [];
                                return Array.from(select.options).map(opt => ({{
                                    value: opt.value,
                                    text: opt.text
                                }}));
                            }}
                        """)

                        print(f"Geography options ({len(options)}):")
                        for opt in options:
                            print(f"  - {opt['text']} (value: {opt['value']})")

                        geography_found = True
                        break
                except Exception as e:
                    continue

            if not geography_found:
                print("Geography dropdown not found with standard selectors")
                print("Searching for all select elements...")

                all_selects = await page.evaluate("""
                    () => {
                        const selects = document.querySelectorAll('select');
                        return Array.from(selects).map((sel, idx) => ({
                            index: idx,
                            id: sel.id,
                            name: sel.name,
                            className: sel.className,
                            optionCount: sel.options.length,
                            firstOptions: Array.from(sel.options).slice(0, 3).map(o => o.text)
                        }));
                    }
                """)

                print(f"\nFound {len(all_selects)} select elements:")
                for sel in all_selects:
                    print(f"\nSelect #{sel['index']}:")
                    print(f"  ID: {sel['id']}")
                    print(f"  Name: {sel['name']}")
                    print(f"  Class: {sel['className']}")
                    print(f"  Options: {sel['optionCount']}")
                    print(f"  First 3 options: {sel['firstOptions']}")

            # Explore Region dropdown
            print("\n\n=== REGION DROPDOWN ===")
            region_selectors = [
                'select[name*="region"]',
                'select[id*="region"]',
                'select:has(option[value*="us-south"])',
                'select:has(option:has-text("Dallas"))',
            ]

            for selector in region_selectors:
                try:
                    region_dropdown = page.locator(selector).first
                    if await region_dropdown.count() > 0:
                        print(f"\nFound region dropdown with selector: {selector}")

                        options = await page.evaluate(f"""
                            () => {{
                                const select = document.querySelector('{selector}');
                                if (!select) return [];
                                return Array.from(select.options).map(opt => ({{
                                    value: opt.value,
                                    text: opt.text
                                }}));
                            }}
                        """)

                        print(f"Region options ({len(options)}):")
                        for opt in options:
                            print(f"  - {opt['text']} (value: {opt['value']})")

                        break
                except Exception as e:
                    continue

            # Explore Generation dropdown
            print("\n\n=== GENERATION DROPDOWN ===")
            generation_selectors = [
                'select[name*="generation"]',
                'select[id*="generation"]',
                'select:has(option:has-text("All generations"))',
            ]

            for selector in generation_selectors:
                try:
                    gen_dropdown = page.locator(selector).first
                    if await gen_dropdown.count() > 0:
                        print(f"\nFound generation dropdown with selector: {selector}")

                        options = await page.evaluate(f"""
                            () => {{
                                const select = document.querySelector('{selector}');
                                if (!select) return [];
                                return Array.from(select.options).map(opt => ({{
                                    value: opt.value,
                                    text: opt.text
                                }}));
                            }}
                        """)

                        print(f"Generation options ({len(options)}):")
                        for opt in options:
                            print(f"  - {opt['text']} (value: {opt['value']})")

                        break
                except Exception as e:
                    continue

            # Explore Family dropdown
            print("\n\n=== FAMILY DROPDOWN ===")
            family_selectors = [
                'select[name*="family"]',
                'select[id*="family"]',
                'select:has(option:has-text("All profiles"))',
                'select:has(option:has-text("Balanced"))',
            ]

            for selector in family_selectors:
                try:
                    family_dropdown = page.locator(selector).first
                    if await family_dropdown.count() > 0:
                        print(f"\nFound family dropdown with selector: {selector}")

                        options = await page.evaluate(f"""
                            () => {{
                                const select = document.querySelector('{selector}');
                                if (!select) return [];
                                return Array.from(select.options).map(opt => ({{
                                    value: opt.value,
                                    text: opt.text
                                }}));
                            }}
                        """)

                        print(f"Family options ({len(options)}):")
                        for opt in options:
                            print(f"  - {opt['text']} (value: {opt['value']})")

                        break
                except Exception as e:
                    continue

            # Explore pricing table structure
            print("\n\n=== PRICING TABLE STRUCTURE ===")

            # Check for Pricing tab
            pricing_tab_selectors = [
                'button:has-text("Pricing")',
                '[role="tab"]:has-text("Pricing")',
                'a:has-text("Pricing")',
            ]

            pricing_tab_found = False
            for selector in pricing_tab_selectors:
                try:
                    tab = page.locator(selector).first
                    if await tab.count() > 0:
                        print(f"\nFound Pricing tab with selector: {selector}")
                        print("Clicking Pricing tab...")
                        await tab.click()
                        await asyncio.sleep(3)
                        pricing_tab_found = True
                        break
                except Exception as e:
                    continue

            if not pricing_tab_found:
                print("Pricing tab not found - may already be on pricing view")

            # Take screenshot after potential tab click
            await page.screenshot(path="screenshots/bare_metal_pricing.png", full_page=True)
            print("Screenshot saved: screenshots/bare_metal_pricing.png")

            # Look for pricing table
            table_info = await page.evaluate("""
                () => {
                    // Look for various table structures
                    const tables = document.querySelectorAll('table');
                    const structuredLists = document.querySelectorAll('.cds--structured-list');

                    const result = {
                        tables: [],
                        structuredLists: [],
                        dataGrids: []
                    };

                    // Check regular tables
                    tables.forEach((table, idx) => {
                        const headers = Array.from(table.querySelectorAll('th')).map(th => th.textContent.trim());
                        const rowCount = table.querySelectorAll('tr').length;
                        result.tables.push({
                            index: idx,
                            headers: headers,
                            rowCount: rowCount
                        });
                    });

                    // Check structured lists (like K8s pricing)
                    structuredLists.forEach((list, idx) => {
                        const headers = Array.from(list.querySelectorAll('.cds--structured-list-th')).map(th => th.textContent.trim());
                        const rowCount = list.querySelectorAll('.cds--structured-list-row').length;
                        result.structuredLists.push({
                            index: idx,
                            headers: headers,
                            rowCount: rowCount
                        });
                    });

                    // Check for data grids
                    const grids = document.querySelectorAll('[role="grid"], [role="table"]');
                    grids.forEach((grid, idx) => {
                        const headers = Array.from(grid.querySelectorAll('[role="columnheader"]')).map(h => h.textContent.trim());
                        const rowCount = grid.querySelectorAll('[role="row"]').length;
                        result.dataGrids.push({
                            index: idx,
                            headers: headers,
                            rowCount: rowCount
                        });
                    });

                    return result;
                }
            """)

            print("\nTable structures found:")

            if table_info['tables']:
                print(f"\n  Regular Tables: {len(table_info['tables'])}")
                for table in table_info['tables']:
                    print(f"    Table #{table['index']}: {table['rowCount']} rows")
                    print(f"      Headers: {table['headers']}")

            if table_info['structuredLists']:
                print(f"\n  Structured Lists: {len(table_info['structuredLists'])}")
                for slist in table_info['structuredLists']:
                    print(f"    List #{slist['index']}: {slist['rowCount']} rows")
                    print(f"      Headers: {slist['headers']}")

            if table_info['dataGrids']:
                print(f"\n  Data Grids: {len(table_info['dataGrids'])}")
                for grid in table_info['dataGrids']:
                    print(f"    Grid #{grid['index']}: {grid['rowCount']} rows")
                    print(f"      Headers: {grid['headers']}")

            # Look for profile cards/tiles (alternative to table)
            print("\n\n=== LOOKING FOR PROFILE CARDS ===")

            card_info = await page.evaluate("""
                () => {
                    const cards = document.querySelectorAll('.bx--tile, .cds--tile, [class*="card"], [class*="profile"]');
                    return {
                        count: cards.length,
                        sampleHTML: cards[0] ? cards[0].outerHTML.substring(0, 500) : null
                    };
                }
            """)

            print(f"Found {card_info['count']} potential profile cards/tiles")
            if card_info['sampleHTML']:
                print("Sample HTML:")
                print(card_info['sampleHTML'])

            print("\n\n=== EXPLORATION COMPLETE ===")
            print("Check screenshots directory for visual reference")

        except KeyboardInterrupt:
            print("\n\nUser interrupted - closing browser")
        except Exception as e:
            print(f"\nError during exploration: {e}")
            await page.screenshot(path="screenshots/bare_metal_error.png", full_page=True)
            print("Error screenshot saved: screenshots/bare_metal_error.png")
            raise
        finally:
            await browser.close()
            print("Browser closed")

if __name__ == "__main__":
    asyncio.run(explore_bare_metal_page())
