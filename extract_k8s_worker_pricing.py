"""
Script to extract worker node pricing data from IBM Cloud Kubernetes pricing page.
"""

import asyncio
from playwright.async_api import async_playwright
import json


async def extract_worker_node_pricing():
    """Extract worker node pricing data from the page."""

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

        # Extract worker node pricing data
        print("\n=== Extracting Worker Node Pricing ===")

        worker_nodes = await page.evaluate("""
            () => {
                const results = [];

                // Find the Worker nodes section
                const workerNodesHeading = Array.from(document.querySelectorAll('h2, h3')).find(h =>
                    h.textContent.trim() === 'Worker nodes' || h.textContent.trim() === 'Worker node flavors'
                );

                if (!workerNodesHeading) {
                    console.log('Worker nodes section not found');
                    return { error: 'Worker nodes section not found', results: [] };
                }

                console.log('Found Worker nodes heading:', workerNodesHeading.textContent);

                // Find the structured list or table
                let container = workerNodesHeading.parentElement;
                while (container && !container.querySelector('.cds--structured-list-tbody, table, [role="table"]')) {
                    container = container.parentElement;
                }

                if (!container) {
                    console.log('Container not found');
                    return { error: 'Container not found', results: [] };
                }

                console.log('Found container');

                // Try structured list first
                const structuredListRows = container.querySelectorAll('.cds--structured-list-row, [role="row"]');
                console.log('Found rows:', structuredListRows.length);

                structuredListRows.forEach((row, idx) => {
                    const cells = row.querySelectorAll('.cds--structured-list-td, [role="cell"], td');

                    if (cells.length === 0) return;

                    // Skip header rows
                    const firstCellText = cells[0]?.textContent?.trim() || '';
                    if (firstCellText === 'Name' || firstCellText === 'Flavor' || firstCellText === 'Profile') {
                        console.log('Skipping header row:', firstCellText);
                        return;
                    }

                    const cellTexts = Array.from(cells).map(cell => cell.textContent.trim());
                    console.log(`Row ${idx}:`, cellTexts);

                    // Extract data from cells
                    const item = {
                        name: '',
                        vcpu: '',
                        ram: '',
                        storage_type: '',
                        storage_amount: '',
                        vpc: '',
                        hourly_cost: '',
                        raw_data: cellTexts
                    };

                    // Parse each cell
                    cellTexts.forEach((text, cellIdx) => {
                        // Profile name (usually first cell)
                        if (cellIdx === 0 && text && !item.name && text.match(/[a-z0-9]+-\d+x\d+/i)) {
                            item.name = text;
                        }
                        // vCPU (number)
                        else if (text.match(/^\d+$/) && !item.vcpu) {
                            item.vcpu = text;
                        }
                        // RAM (GB)
                        else if (text.match(/^\d+GB$/i) && !item.ram) {
                            item.ram = text;
                        }
                        // Storage type (SAN, Local, NVMe)
                        else if (text.match(/^(SAN|Local|NVMe)$/i) && !item.storage_type) {
                            item.storage_type = text;
                        }
                        // Storage amount (GB/TB)
                        else if (text.match(/^\d+\s*(GB|TB)$/i) && !item.storage_amount) {
                            item.storage_amount = text;
                        }
                        // VPC/Classic
                        else if (text.match(/^(VPC|Classic)$/i) && !item.vpc) {
                            item.vpc = text;
                        }
                        // Hourly cost
                        else if (text.match(/^\$\d+\.\d+$/) && !item.hourly_cost) {
                            item.hourly_cost = text;
                        }
                    });

                    // Only add if we found a name and price
                    if (item.name && item.hourly_cost) {
                        results.push(item);
                        console.log('Added item:', item.name, item.hourly_cost);
                    }
                });

                return { results, total: results.length };
            }
        """)

        print(f"\n=== Found {len(worker_nodes.get('results', []))} worker node flavors ===")

        for node in worker_nodes.get('results', [])[:10]:
            print(f"\nProfile: {node['name']}")
            print(f"  vCPU: {node['vcpu']}")
            print(f"  RAM: {node['ram']}")
            print(f"  Storage: {node['storage_type']} {node['storage_amount']}")
            print(f"  VPC: {node['vpc']}")
            print(f"  Price: {node['hourly_cost']}")
            print(f"  Raw: {node['raw_data']}")

        # Save to JSON
        with open('k8s_worker_nodes.json', 'w') as f:
            json.dump(worker_nodes, f, indent=2)
        print("\n=== Saved to k8s_worker_nodes.json ===")

        # Take screenshot of worker nodes section
        await page.screenshot(path="screenshots/k8s_worker_nodes.png", full_page=True)
        print("Screenshot saved: screenshots/k8s_worker_nodes.png")

        print("\nBrowser will stay open for 30 seconds for manual inspection...")
        await asyncio.sleep(30)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(extract_worker_node_pricing())
