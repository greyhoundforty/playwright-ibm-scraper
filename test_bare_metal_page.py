"""Simple test to see page state after navigation."""

import asyncio
from playwright.async_api import async_playwright

async def test_page():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        print("Navigating...")
        await page.goto(
            "https://cloud.ibm.com/infrastructure/provision/bm",
            wait_until="domcontentloaded",
            timeout=90000
        )

        print("Waiting 5 seconds...")
        await asyncio.sleep(5)

        print("Taking screenshot...")
        await page.screenshot(path="screenshots/test_page_state.png", full_page=True)

        # Check for modals/overlays
        print("\nChecking for modals/overlays...")
        overlays = await page.evaluate("""
            () => {
                const modals = document.querySelectorAll('[role="dialog"], .modal, .overlay, .cds--modal');
                const overlays = document.querySelectorAll('[class*="overlay"]');
                return {
                    modalCount: modals.length,
                    overlayCount: overlays.length,
                    bodyClasses: document.body.className,
                    geographySelect: {
                        exists: !!document.querySelector('select[id*="geography"]'),
                        visible: document.querySelector('select[id*="geography"]')?.offsetParent !== null,
                        display: document.querySelector('select[id*="geography"]')?.style.display,
                        visibility: document.querySelector('select[id*="geography"]')?.style.visibility,
                        computedDisplay: window.getComputedStyle(document.querySelector('select[id*="geography"]') || document.body).display,
                    }
                };
            }
        """)

        print(f"Modals found: {overlays['modalCount']}")
        print(f"Overlays found: {overlays['overlayCount']}")
        print(f"Body classes: {overlays['bodyClasses']}")
        print(f"\nGeography select:")
        print(f"  Exists: {overlays['geographySelect']['exists']}")
        print(f"  Visible (offsetParent): {overlays['geographySelect']['visible']}")
        print(f"  display style: {overlays['geographySelect']['display']}")
        print(f"  visibility style: {overlays['geographySelect']['visibility']}")
        print(f"  computed display: {overlays['geographySelect']['computedDisplay']}")

        print("\nWaiting 30 seconds for manual inspection...")
        await asyncio.sleep(30)

        await browser.close()

asyncio.run(test_page())
