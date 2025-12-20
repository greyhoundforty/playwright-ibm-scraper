"""
Detailed DOM exploration for worker nodes section.
"""

import asyncio
from playwright.async_api import async_playwright
import json


async def explore_worker_nodes_dom():
    """Explore the DOM structure of the worker nodes section."""

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        print("Navigating to IBM Cloud Kubernetes/OpenShift pricing page...")
        await page.goto(
            "https://cloud.ibm.com/containers/cluster-management/catalog/pricing",
            wait_until="load",
            timeout=90000
        )

        # Wait for page to render
        print("Waiting for page to render...")
        await asyncio.sleep(5)

        # Explore the DOM structure around the Worker nodes section
        print("\n=== Exploring Worker Nodes Section ===")

        structure = await page.evaluate("""
            () => {
                const results = {
                    worker_nodes_headings: [],
                    structured_lists: [],
                    tables: [],
                    divs_with_prices: []
                };

                // Find all headings that mention "Worker"
                const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6');
                headings.forEach(h => {
                    if (h.textContent.toLowerCase().includes('worker')) {
                        results.worker_nodes_headings.push({
                            tag: h.tagName,
                            text: h.textContent.trim(),
                            classes: h.className,
                            id: h.id,
                            next_sibling_tag: h.nextElementSibling?.tagName,
                            next_sibling_classes: h.nextElementSibling?.className,
                            parent_tag: h.parentElement?.tagName,
                            parent_classes: h.parentElement?.className
                        });
                    }
                });

                // Find all structured lists
                const structuredLists = document.querySelectorAll('.cds--structured-list, [class*="structured-list"]');
                structuredLists.forEach((list, idx) => {
                    const rows = list.querySelectorAll('.cds--structured-list-row, [role="row"]');
                    const firstRowCells = rows[0]?.querySelectorAll('.cds--structured-list-td, [role="cell"]');
                    const cellTexts = Array.from(firstRowCells || []).map(cell => cell.textContent.trim());

                    results.structured_lists.push({
                        index: idx,
                        classes: list.className,
                        id: list.id,
                        row_count: rows.length,
                        first_row_cells: cellTexts,
                        sample_text: list.textContent.trim().substring(0, 200)
                    });
                });

                // Find all tables
                const tables = document.querySelectorAll('table');
                tables.forEach((table, idx) => {
                    const headers = Array.from(table.querySelectorAll('th')).map(th => th.textContent.trim());
                    const rows = table.querySelectorAll('tr');

                    results.tables.push({
                        index: idx,
                        classes: table.className,
                        id: table.id,
                        row_count: rows.length,
                        headers: headers,
                        sample_text: table.textContent.trim().substring(0, 200)
                    });
                });

                // Find all divs containing prices
                const allElements = document.querySelectorAll('*');
                allElements.forEach(el => {
                    const text = el.textContent?.trim() || '';
                    if (text.match(/\\$\\d+\\.\\d+/) && el.children.length <= 3) {
                        // Get parent context
                        let context = el;
                        for (let i = 0; i < 3; i++) {
                            if (context.parentElement) context = context.parentElement;
                        }

                        results.divs_with_prices.push({
                            tag: el.tagName,
                            classes: el.className,
                            text: text.substring(0, 100),
                            parent_tag: el.parentElement?.tagName,
                            parent_classes: el.parentElement?.className,
                            context_text: context.textContent.trim().substring(0, 300)
                        });
                    }
                });

                // Limit divs_with_prices to 20 entries
                results.divs_with_prices = results.divs_with_prices.slice(0, 20);

                return results;
            }
        """)

        print("\n=== Worker Nodes Headings ===")
        for heading in structure['worker_nodes_headings']:
            print(f"{heading['tag']}: {heading['text']}")
            print(f"  Classes: {heading['classes']}")
            print(f"  Parent: {heading['parent_tag']} ({heading['parent_classes']})")
            print(f"  Next sibling: {heading['next_sibling_tag']} ({heading['next_sibling_classes']})")
            print()

        print("\n=== Structured Lists ===")
        for slist in structure['structured_lists']:
            print(f"List {slist['index']}: {slist['row_count']} rows")
            print(f"  Classes: {slist['classes']}")
            print(f"  First row cells: {slist['first_row_cells']}")
            print(f"  Sample: {slist['sample_text']}")
            print()

        print("\n=== Tables ===")
        for table in structure['tables']:
            print(f"Table {table['index']}: {table['row_count']} rows")
            print(f"  Classes: {table['classes']}")
            print(f"  Headers: {table['headers']}")
            print(f"  Sample: {table['sample_text']}")
            print()

        print("\n=== Divs with Prices (first 10) ===")
        for div in structure['divs_with_prices'][:10]:
            print(f"{div['tag']}: {div['text']}")
            print(f"  Classes: {div['classes']}")
            print(f"  Parent: {div['parent_tag']} ({div['parent_classes']})")
            print(f"  Context: {div['context_text']}")
            print()

        # Save to JSON
        with open('worker_nodes_dom_structure.json', 'w') as f:
            json.dump(structure, f, indent=2)
        print("\n=== Saved to worker_nodes_dom_structure.json ===")

        print("\nBrowser will stay open for 30 seconds for manual inspection...")
        await asyncio.sleep(30)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(explore_worker_nodes_dom())
