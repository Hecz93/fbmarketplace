"""
FB Flip Pro - Persistent Worker
Runs 24/7 on Render.com, Railway, or Home PC.
Polls the Vercel Post Queue and automates Facebook Marketplace.
"""
import requests
import time
import os
import json
from playwright.sync_api import sync_playwright

# Configuration from Environment
API_BASE = os.environ.get("API_BASE", "https://fb-flip-hecz-v1.vercel.app")
POLL_INTERVAL = 300  # 5 minutes

def get_queue():
    try:
        # We need a special endpoint to 'pop' from the queue or just get it all
        # For now, we'll just get the queue and post the first item
        res = requests.get(f"{API_BASE}/api/queue")
        return res.json().get("queue", [])
    except:
        return []

def clear_first_item():
    try:
        requests.post(f"{API_BASE}/api/queue/pop")
    except:
        pass

def post_to_fb(item):
    print(f"🚀 Starting automation for: {item['title']}")
    
    with sync_playwright() as p:
        # Use a persistent context to stay logged in
        user_data_dir = os.path.join(os.getcwd(), "fb_session")
        browser = p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False, # Set to False initially for manual login
            geolocation={"latitude": item['lat'], "longitude": item['lon']},
            permissions=["geolocation"],
            viewport={'width': 1280, 'height': 720}
        )
        
        page = browser.new_page()
        page.goto("https://www.facebook.com/marketplace/create/item")
        
        # Check login
        if "login" in page.url or page.locator('input[name="email"]').count() > 0:
            print("⚠️ ACTION REQUIRED: Please log in to Facebook in the browser window.")
            print("The worker will wait 2 minutes for you to complete login...")
            time.sleep(120)
            if "marketplace" not in page.url:
                print("❌ Login failed or timed out. Skipping.")
                browser.close()
                return False

        print("📝 Filling listing details...")
        try:
            # Handle Image (Base64 to Temp File)
            img_path = "temp_item.jpg"
            if item.get('image_url') and item['image_url'].startswith('data:image'):
                import base64
                header, data = item['image_url'].split(',', 1)
                with open(img_path, "wb") as f:
                    f.write(base64.b64decode(data))
                page.set_input_files('input[type="file"]', img_path)
            
            page.get_by_label("Title").fill(item['title'])
            page.get_by_label("Price").fill(str(item['listing_price']))
            page.get_by_label("Description").fill(item['description'])
            
            # Click Publish (Safety check: User might want to review first)
            print("✅ Form filled. Waiting 30s before moving to next...")
            print("Manual review: You can click Publish now if you are watching.")
            time.sleep(30)
            
            browser.close()
            if os.path.exists(img_path): os.remove(img_path)
            return True
            
        except Exception as e:
            print(f"❌ Error during posting: {e}")
            browser.close()
            return False

def main():
    print("🤖 Flip Pro Worker Started")
    print(f"Targeting: {API_BASE}")
    
    while True:
        queue = get_queue()
        if queue:
            print(f"📦 Found {len(queue)} items in queue")
            item = queue[0]
            if post_to_fb(item):
                print("✅ Successfully processed item. Removing from queue...")
                clear_first_item()
            else:
                print("⚠️ Retrying item in next cycle...")
        else:
            print("😴 Queue empty. Sleeping...")
        
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    main()
