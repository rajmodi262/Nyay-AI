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
            pass

        # Capture Adversarial Draft
        print("Clicking Adversarial Draft...")
        try:
            await page.click("#btnNegotiator")
            # Wait for output to generate - it takes some time, let's wait 20s
            await page.wait_for_timeout(20000)
            await page.screenshot(path="screenshots_nyay/7_adversarial_draft.png")
            print("Captured Adversarial Draft.")
        except Exception as e:
            print(e)
            
        # Go back to interaction tab to click another button
        try:
            await page.click("text=INTERACTION")
            await page.wait_for_timeout(1000)
        except: pass

        # Capture Legal Twin
        print("Clicking Legal Twin...")
        try:
            await page.click("#btnTwin")
            await page.wait_for_timeout(20000)
            await page.screenshot(path="screenshots_nyay/8_legal_twin.png")
            print("Captured Legal Twin.")
        except Exception as e:
            print(e)

        try:
            await page.click("text=INTERACTION")
            await page.wait_for_timeout(1000)
        except: pass

        # Capture Judgment Movie
        print("Clicking Judgment Movie...")
        try:
            await page.click("#btnMovie")
            await page.wait_for_timeout(20000)
            await page.screenshot(path="screenshots_nyay/9_judgment_movie.png")
            print("Captured Judgment Movie.")
        except Exception as e:
            print(e)

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
