from playwright.sync_api import sync_playwright
import time

def capture_ui():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_viewport_size({"width": 1920, "height": 1080})
        
        # Navigate to the Vue app
        page.goto("http://localhost:5173/omr-demo")
        page.wait_for_selector(".omr-studio-view")
        
        # Give it a second to render
        time.sleep(2)
        
        # Click the buttons to populate data
        print("Clicking Fill Answers...")
        page.click("button:has-text('تظليل إجابات الطالب')")
        time.sleep(1)
        
        print("Clicking Run OMR...")
        page.click("button:has-text('تشغيل محرك التصحيح')")
        time.sleep(1)
        
        # We want to screenshot the canvas paper specifically, not the whole UI (which has the sidebar)
        # Actually, the user might want the whole UI (with the score card!)
        # Let's take a screenshot of the entire page
        print("Taking screenshot...")
        page.screenshot(path="/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/full_ai_ui_demo.png", full_page=True)
        
        browser.close()
        print("Done!")

if __name__ == "__main__":
    capture_ui()
