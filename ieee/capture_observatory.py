import asyncio
from playwright.async_api import async_playwright
import time

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1600, "height": 900})
        print("Navigating to dashboard...")
        await page.goto("http://localhost:5000")
        
        try:
            print("Clicking start...")
            await page.wait_for_selector("text=CLICK TO START", timeout=5000)
            await page.click("text=CLICK TO START")
            await page.wait_for_timeout(2000)
        except Exception as e:
            print(f"Start button not found or failed: {e}")

        print("Clicking AI Observatory tab...")
        try:
            await page.wait_for_selector("text=AI OBSERVATORY", timeout=5000)
            await page.click("text=AI OBSERVATORY")
            await page.wait_for_timeout(3000)
            
            print("Taking top screenshot...")
            await page.screenshot(path="screenshots_nyay/6_observatory_pipeline.png")
            
            print("Scrolling down...")
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(1000)
            
            print("Taking bottom screenshot...")
            await page.screenshot(path="screenshots_nyay/7_observatory_charts.png")
            
        except Exception as e:
            print(f"Failed to navigate or capture: {e}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
