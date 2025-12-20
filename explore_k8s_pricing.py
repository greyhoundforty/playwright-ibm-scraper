"""
Exploration script for IBM Cloud Kubernetes/OpenShift pricing page.
This script navigates to the page and examines the DOM structure.
"""

import asyncio
from playwright.async_api import async_playwright
import json


async def explore_k8s_pricing_page():
    """Navigate to IKS/ROKS pricing page and explore the structure."""

    async with async_playwright() as p:
        # Launch browser in headed mode so we can see what's happening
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

        # Take a screenshot
        await page.screenshot(path="screenshots/k8s_pricing_initial.png", full_page=True)
        print("Screenshot saved: screenshots/k8s_pricing_initial.png")

        # Look for main sections
        print("\n=== Looking for main page sections ===")

        sections = await page.evaluate("""
            () => {
                const results = {
                    use_cases: [],
                    filters: [],
                    worker_nodes: [],
                    all_headings: [],
                    all_sections: []
                };

                // Find all headings
                const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6');
                headings.forEach(h => {
                    results.all_headings.push({
                        tag: h.tagName,
                        text: h.textContent.trim(),
                        classes: h.className
                    });
                });

                // Look for sections/divs that might contain our data
                const sections = document.querySelectorAll('section, div[class*="section"], div[role="region"]');
                sections.forEach((section, idx) => {
                    const text = section.textContent.trim().substring(0, 100);
                    results.all_sections.push({
                        index: idx,
                        tag: section.tagName,
                        classes: section.className,
                        id: section.id,
                        text_preview: text
                    });
                });

                // Look for "Use cases" text
                const useCasesElements = Array.from(document.querySelectorAll('*')).filter(el =>
                    el.textContent.includes('Use cases') || el.textContent.includes('use cases')
                );
                results.use_cases = useCasesElements.slice(0, 5).map(el => ({
                    tag: el.tagName,
                    text: el.textContent.trim().substring(0, 100),
                    classes: el.className,
                    id: el.id
                }));

                // Look for "Filters" text
                const filterElements = Array.from(document.querySelectorAll('*')).filter(el =>
                    el.textContent.includes('Filters') || el.textContent.includes('filters')
                );
                results.filters = filterElements.slice(0, 5).map(el => ({
                    tag: el.tagName,
                    text: el.textContent.trim().substring(0, 100),
                    classes: el.className,
                    id: el.id
                }));

                // Look for "Worker Nodes" text
                const workerNodesElements = Array.from(document.querySelectorAll('*')).filter(el =>
                    el.textContent.includes('Worker Nodes') || el.textContent.includes('Worker nodes')
                );
                results.worker_nodes = workerNodesElements.slice(0, 5).map(el => ({
                    tag: el.tagName,
                    text: el.textContent.trim().substring(0, 100),
                    classes: el.className,
                    id: el.id
                }));

                return results;
            }
        """)

        print("\n=== All Headings Found ===")
        for heading in sections['all_headings'][:10]:
            print(f"{heading['tag']}: {heading['text'][:80]}")

        print("\n=== Use Cases Section ===")
        for item in sections['use_cases']:
            print(f"{item['tag']}: {item['text'][:80]}")
            print(f"  Classes: {item['classes']}")

        print("\n=== Filters Section ===")
        for item in sections['filters']:
            print(f"{item['tag']}: {item['text'][:80]}")
            print(f"  Classes: {item['classes']}")

        print("\n=== Worker Nodes Section ===")
        for item in sections['worker_nodes']:
            print(f"{item['tag']}: {item['text'][:80]}")
            print(f"  Classes: {item['classes']}")

        # Look for pricing tables or cards
        print("\n=== Looking for pricing data structures ===")
        pricing_data = await page.evaluate("""
            () => {
                const results = {
                    tables: [],
                    cards: [],
                    price_elements: []
                };

                // Look for tables
                const tables = document.querySelectorAll('table');
                tables.forEach((table, idx) => {
                    const headers = Array.from(table.querySelectorAll('th')).map(th => th.textContent.trim());
                    const rowCount = table.querySelectorAll('tr').length;
                    results.tables.push({
                        index: idx,
                        headers: headers,
                        row_count: rowCount,
                        classes: table.className
                    });
                });

                // Look for card-like structures
                const cards = document.querySelectorAll('div[class*="card"], div[class*="tile"], article');
                results.cards = Array.from(cards).slice(0, 10).map((card, idx) => ({
                    index: idx,
                    classes: card.className,
                    text_preview: card.textContent.trim().substring(0, 150)
                }));

                // Look for dollar signs (prices)
                const priceElements = Array.from(document.querySelectorAll('*')).filter(el =>
                    el.textContent.match(/\$\d+\.\d+/) && el.children.length === 0
                );
                results.price_elements = priceElements.slice(0, 10).map(el => ({
                    tag: el.tagName,
                    text: el.textContent.trim(),
                    classes: el.className,
                    parent_tag: el.parentElement?.tagName,
                    parent_classes: el.parentElement?.className
                }));

                return results;
            }
        """)

        print("\n=== Tables Found ===")
        for table in pricing_data['tables']:
            print(f"Table {table['index']}: {table['row_count']} rows")
            print(f"  Headers: {table['headers']}")
            print(f"  Classes: {table['classes']}")

        print("\n=== Card/Tile Elements ===")
        for card in pricing_data['cards'][:5]:
            print(f"Card {card['index']}: {card['text_preview']}")
            print(f"  Classes: {card['classes']}")

        print("\n=== Price Elements Found ===")
        for price in pricing_data['price_elements']:
            print(f"{price['tag']}: {price['text']}")
            print(f"  Parent: {price['parent_tag']} ({price['parent_classes']})")

        # Save detailed results to JSON
        with open('k8s_pricing_structure.json', 'w') as f:
            json.dump({
                'sections': sections,
                'pricing_data': pricing_data
            }, f, indent=2)
        print("\n=== Full results saved to k8s_pricing_structure.json ===")

        print("\nBrowser will stay open for 30 seconds for manual inspection...")
        await asyncio.sleep(30)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(explore_k8s_pricing_page())
