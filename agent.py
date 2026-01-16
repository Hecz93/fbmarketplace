from flask import Flask, request, jsonify
from flask_cors import CORS
from playwright.sync_api import sync_playwright
import json
import os
import requests
import time

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests from the Vercel frontend

# --- CONFIGURATION ---
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(DATA_DIR, "downloaded_images")
CITIES_FILE = os.path.join(DATA_DIR, "cities.json")
MARKUP_PERCENTAGE = 1.40  # 40% Markup

if not os.path.exists(IMAGES_DIR):
    os.makedirs(IMAGES_DIR)

# Load Cities Data
def load_cities():
    try:
        with open(CITIES_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

CITIES_DB = load_cities()

def get_city_data(city_name):
    for c in CITIES_DB:
        if city_name.lower() in c['city'].lower():
            return c
    return None

def rewrite_description(desc):
    # In a production env, call Hugging Face API here.
    # For now, simple string manipulation to avoid API key dependency issues for the user immediately.
    introduction = "Selling this item for a client. "
    clean_desc = desc.replace("QR Code Link to This Post", "").strip()
    return f"{introduction}\n\n{clean_desc}\n\nDM for availability. Pickup only."

# --- FLASK ENDPOINTS ---

@app.route('/', methods=['GET'])
def index():
    return "<h1>Digital Arbitrage Engine is Online! 🟢</h1><p>You can connect your Dashboard now.</p>"

@app.route('/status', methods=['GET'])
def status():
    return jsonify({"status": "Agent Online", "location": "Home Base"})

@app.route('/scrape', methods=['POST'])
def scrape_city():
    data = request.json
    city_name = data.get('city')
    city_data = get_city_data(city_name)
    
    if not city_data:
        return jsonify({"error": "City not found"}), 404

    print(f"--- Scraping {city_data['city']} ---")
    scraped_items = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(city_data['cl_url'], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)  # Wait for dynamic content
        
        # Try multiple selectors for listings
        listings = []
        selectors = ['li.cl-search-result', 'li.cl-static-search-result', 'li[class*="result"]', '.gallery-card']
        
        for selector in selectors:
            listings = page.locator(selector).all()
            if len(listings) > 0:
                print(f"Found {len(listings)} items using selector: {selector}")
                break
        
        # Limit to top 5 items
        listings = listings[:5]
        
        for i, item in enumerate(listings):
            try:
                # Extract title - try multiple approaches
                title = None
                try:
                    title = item.locator('.title').first.inner_text(timeout=1000)
                except:
                    try:
                        title = item.locator('a').first.inner_text(timeout=1000)
                    except:
                        pass
                
                if not title or len(title) < 3:
                    continue
                
                # Extract price - try multiple approaches  
                price = 0
                try:
                    price_text = item.locator('.price').first.inner_text(timeout=1000)
                    price_text = price_text.replace('$', '').replace(',', '').strip()
                    price = float(price_text) if price_text else 0
                except:
                    # No price found, skip
                    continue
                
                # Filter logic
                if price < 20 or price > 500: 
                    continue
                
                # Get Link
                link = None
                try:
                    link = item.locator('a').first.get_attribute('href', timeout=1000)
                    if link and not link.startswith('http'):
                        link = f"https://newyork.craigslist.org{link}"
                except:
                    continue
                
                if not link:
                    continue

                # Visit item page
                item_page = browser.new_page()
                try:
                    item_page.goto(link, wait_until="domcontentloaded", timeout=10000)
                    item_page.wait_for_timeout(1000)
                    
                    # Extract image
                    img_src = None
                    try:
                        img_src = item_page.locator('.gallery img, .slide img, img').first.get_attribute('src', timeout=2000)
                    except:
                        pass
                    
                    # Extract description
                    desc = "Great item for sale!"
                    try:
                        desc = item_page.locator('#postingbody, .postingbody').first.inner_text(timeout=2000)
                    except:
                        pass

                    # Download Image if available
                    img_path = None
                    if img_src:
                        img_name = f"{city_data['city'].replace(' ', '_')}_item_{i}.jpg"
                        img_path = os.path.join(IMAGES_DIR, img_name)
                        try:
                            img_data = requests.get(img_src, timeout=5).content
                            with open(img_path, 'wb') as f:
                                f.write(img_data)
                        except:
                            img_path = None

                    item_info = {
                        "city": city_data['city'],
                        "title": title,
                        "original_price": price,
                        "listing_price": int(price * MARKUP_PERCENTAGE),
                        "description": rewrite_description(desc),
                        "image_path": img_path or "",
                        "lat": city_data['lat'],
                        "lon": city_data['lon']
                    }
                    scraped_items.append(item_info)
                    print(f"✓ Scraped: {title} - ${price}")

                except Exception as e:
                    print(f"Error visiting item page: {e}")
                finally:
                    item_page.close()

            except Exception as e:
                print(f"Error scraping item: {e}")
                continue
        
        browser.close()

    print(f"Total items scraped: {len(scraped_items)}")
    return jsonify({"status": "Scrape Complete", "items": scraped_items})


@app.route('/post', methods=['POST'])
def post_item():
    data = request.json
    # Expecting the item data to be passed back from the phone
    # or we could save it locally in a 'pending_posts.json'
    
    item = data.get('item')
    if not item:
        return jsonify({"error": "No item data provided"}), 400

    print(f"Teleporting to {item['city']} to post: {item['title']}")
    
    try:
        with sync_playwright() as p:
            # HEADLESS = FALSE so user can see/intervene
            browser = p.chromium.launch(headless=False)
            
            # GEO-SPOOFING CONTEXT
            context = browser.new_context(
                geolocation={"latitude": item['lat'], "longitude": item['lon']},
                permissions=["geolocation"],
                locale="en-US"
            )
            page = context.new_page()

            # 1. Open Facebook (User must be logged in or log in manually now)
            page.goto("https://www.facebook.com/marketplace/create/item")
            
            # Wait a bit for manual login if needed
            # We can detect if login is needed by checking for login fields
            if page.locator('input[name="email"]').count() > 0:
                print("Login Page Detected. Waiting 60s for manual login...")
                time.sleep(60)

            # 2. Fill Form
            print("Filling form...")
            
            # Upload Photo
            # Note: Selectors for FB are volatile. Using generic text/aria labels is safer.
            # Using 'span:text("Add Photos")' or file input interaction
            try:
                # Often there is a hidden file input
                page.set_input_files('input[type="file"]', item['image_path'])
            except:
                print("Could not auto-upload image. Please do it manually.")

            # Title
            page.get_by_label("Title").fill(item['title'])
            
            # Price
            page.get_by_label("Price").fill(str(item['listing_price']))
            
            # Category (Simplified - might need manual selection)
            # Facebook often auto-suggests category after title. 
            
            # Description
            page.get_by_label("Description").fill(item['description'])

            print("Form filled. Waiting for user to review and publish...")
            
            # Keep browser open for 5 minutes (300s) to allow manual review/publishing
            time.sleep(300)
            
            browser.close()
            
        return jsonify({"status": "Posting Session Finished"})

    except Exception as e:
        print(f"Error during posting: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Run on port 5000
    app.run(host='0.0.0.0', port=5000)
