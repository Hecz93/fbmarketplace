# Digital Arbitrage System: Zero to Hero Guide

This guide is designed for you to "Copy & Paste" your way to a fully functional system. Follow these steps exactly to build your automated flipping machine.

## Step 1: Create Your Workspace
Open your terminal and run these commands to set up the project folder:

```bash
mkdir -p ~/fbmarketplace/public
cd ~/fbmarketplace
```

## Step 2: Creates The Files (Copy & Paste)

### 1. `requirements.txt` (Dependencies)
Create a file named `requirements.txt` and paste this:
```text
flask
flask-cors
playwright
pandas
requests
```

### 2. `cities.json` (The Map)
Create a file named `cities.json` and paste this (Top 50 US Cities):
```json
[
  {"city": "New York, NY", "lat": 40.7128, "lon": -74.0060, "cl_url": "https://newyork.craigslist.org/search/fua"},
  {"city": "Los Angeles, CA", "lat": 34.0522, "lon": -118.2437, "cl_url": "https://losangeles.craigslist.org/search/fua"},
  {"city": "Chicago, IL", "lat": 41.8781, "lon": -87.6298, "cl_url": "https://chicago.craigslist.org/search/fua"},
  {"city": "Houston, TX", "lat": 29.7604, "lon": -95.3698, "cl_url": "https://houston.craigslist.org/search/fua"},
  {"city": "Phoenix, AZ", "lat": 33.4484, "lon": -112.0740, "cl_url": "https://phoenix.craigslist.org/search/fua"},
  {"city": "Philadelphia, PA", "lat": 39.9526, "lon": -75.1652, "cl_url": "https://philadelphia.craigslist.org/search/fua"},
  {"city": "San Antonio, TX", "lat": 29.4241, "lon": -98.4936, "cl_url": "https://sanantonio.craigslist.org/search/fua"},
  {"city": "San Diego, CA", "lat": 32.7157, "lon": -117.1611, "cl_url": "https://sandiego.craigslist.org/search/fua"},
  {"city": "Dallas, TX", "lat": 32.7767, "lon": -96.7970, "cl_url": "https://dallas.craigslist.org/search/fua"},
  {"city": "Austin, TX", "lat": 30.2672, "lon": -97.7431, "cl_url": "https://austin.craigslist.org/search/fua"},
  {"city": "Miami, FL", "lat": 25.7617, "lon": -80.1918, "cl_url": "https://miami.craigslist.org/search/fua"},
  {"city": "Atlanta, GA", "lat": 33.7490, "lon": -84.3880, "cl_url": "https://atlanta.craigslist.org/search/fua"}
]
```
*(Note: You can add more cities following this pattern)*

### 3. `agent.py` (The Engine)
Create a file named `agent.py` and paste this Python code:
```python
from flask import Flask, request, jsonify
from flask_cors import CORS
from playwright.sync_api import sync_playwright
import json
import os
import requests
import time

app = Flask(__name__)
CORS(app)

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(DATA_DIR, "downloaded_images")
CITIES_FILE = os.path.join(DATA_DIR, "cities.json")
MARKUP_PERCENTAGE = 1.40 

if not os.path.exists(IMAGES_DIR): os.makedirs(IMAGES_DIR)

def load_cities():
    try:
        with open(CITIES_FILE, 'r') as f: return json.load(f)
    except: return []

CITIES_DB = load_cities()

def get_city_data(city_name):
    for c in CITIES_DB:
        if city_name.lower() in c['city'].lower(): return c
    return None

def rewrite_description(desc):
    introduction = "Selling this item for a client. "
    clean_desc = desc.replace("QR Code Link to This Post", "").strip()
    return f"{introduction}\n\n{clean_desc}\n\nDM for availability. Pickup only."

@app.route('/status', methods=['GET'])
def status(): return jsonify({"status": "Agent Online"})

@app.route('/scrape', methods=['POST'])
def scrape_city():
    data = request.json
    city_data = get_city_data(data.get('city'))
    if not city_data: return jsonify({"error": "City not found"}), 404

    print(f"--- Scraping {city_data['city']} ---")
    scraped_items = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(city_data['cl_url'])
        listings = page.locator('.cl-static-search-result').all()[:3]
        
        for i, item in enumerate(listings):
            try:
                title = item.locator('.title').inner_text()
                price = float(item.locator('.price').inner_text().replace('$', '').replace(',', '') or 0)
                if price < 20 or price > 500: continue
                
                link = item.locator('a').first.get_attribute('href')
                item_page = browser.new_page()
                item_page.goto(link)
                
                try:
                    img_src = item_page.locator('img').first.get_attribute('src')
                    desc = item_page.locator('#postingbody').inner_text()
                except: continue

                img_name = f"{city_data['city'].replace(' ', '_')}_item_{i}.jpg"
                img_path = os.path.join(IMAGES_DIR, img_name)
                try:
                    with open(img_path, 'wb') as f: f.write(requests.get(img_src).content)
                except: pass

                scraped_items.append({
                    "city": city_data['city'],
                    "title": title,
                    "original_price": price,
                    "listing_price": int(price * MARKUP_PERCENTAGE),
                    "description": rewrite_description(desc),
                    "image_path": img_path,
                    "lat": city_data['lat'], "lon": city_data['lon']
                })
                item_page.close()
                print(f"Scraped: {title}")
            except: continue
        browser.close()
    return jsonify({"status": "Scrape Complete", "items": scraped_items})

@app.route('/post', methods=['POST'])
def post_item():
    item = request.json.get('item')
    print(f"Teleporting to {item['city']}...")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context(
                geolocation={"latitude": item['lat'], "longitude": item['lon']},
                permissions=["geolocation"], locale="en-US"
            )
            page = context.new_page()
            page.goto("https://www.facebook.com/marketplace/create/item")
            
            # Manual Login Wait
            if page.locator('input[name="email"]').count() > 0:
                print("Please log in manually now...")
                time.sleep(60)

            print("Filling form...")
            try: page.set_input_files('input[type="file"]', item['image_path'])
            except: print("Upload image manually")
            
            page.get_by_label("Title").fill(item['title'])
            page.get_by_label("Price").fill(str(item['listing_price']))
            page.get_by_label("Description").fill(item['description'])

            print("Review and click Publish! (Waiting 5 mins)")
            time.sleep(300)
            browser.close()
        return jsonify({"status": "Finished"})
    except Exception as e: return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
```

### 4. `public/index.html` (The Mobile App)
Create `public/index.html` and paste this:
```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Flip Commander</title>
<style>
    body { background: #0f172a; color: white; font-family: sans-serif; padding: 20px; }
    input { width: 100%; padding: 10px; margin-bottom: 20px; background: #1e293b; border: 1px solid #334; color: white; }
    .card { background: #1e293b; padding: 15px; margin-bottom: 10px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; }
    button { padding: 8px 16px; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; }
    .btn-scrape { background: #475569; color: white; margin-right: 10px; }
    .btn-post { background: #3b82f6; color: white; }
    .btn-post:disabled { opacity: 0.5; }
</style>
</head>
<body>
<h1>Flip Commander</h1>
<input type="text" id="tunnelUrl" placeholder="Paste your LocalTunnel URL here...">
<div id="cityList"></div>
<script>
    const cities = ["New York, NY", "Los Angeles, CA", "Chicago, IL", "Houston, TX", "Miami, FL"];
    let scrapedItems = {};

    cities.forEach(city => {
        document.getElementById('cityList').innerHTML += `
            <div class="card">
                <div><h3>${city}</h3><small id="status-${city.replace(/\s/g,'')}">Idle</small></div>
                <div>
                    <button class="btn-scrape" onclick="scrape('${city}')">Find</button>
                    <button class="btn-post" id="btn-${city.replace(/\s/g,'')}" onclick="post('${city}')" disabled>Sell</button>
                </div>
            </div>`;
    });

    async function req(endpoint, data) {
        const url = document.getElementById('tunnelUrl').value;
        if(!url) return alert("Enter Tunnel URL!");
        return await (await fetch(`${url}/${endpoint}`, {
            method: 'POST', body: JSON.stringify(data),
            headers: {'Content-Type': 'application/json', 'Bypass-Tunnel-Reminder': 'true'}
        })).json();
    }

    async function scrape(city) {
        document.getElementById(`status-${city.replace(/\s/g,'')}`).innerText = "Scanning...";
        const res = await req('scrape', {city});
        if(res.items && res.items.length) {
            scrapedItems[city] = res.items[0];
            document.getElementById(`status-${city.replace(/\s/g,'')}`).innerText = `Found: ${res.items[0].title}`;
            document.getElementById(`btn-${city.replace(/\s/g,'')}`).disabled = false;
        }
    }

    async function post(city) {
        if(confirm("Post this item to Facebook?")) {
            await req('post', {item: scrapedItems[city]});
            alert("Posting Complete!");
        }
    }
</script>
</body>
</html>
```

---

## Step 3: Installation (Run Once)
In your terminal, copy and run this block to verify everything is installed:

```bash
pip install Flask flask-cors playwright pandas requests
playwright install
npm install -g localtunnel
```

---

## Step 4: Daily Start-Up Routine
**Terminal 1 (The Engine):**
```bash
cd ~/fbmarketplace
pythonagent.py
```

**Terminal 2 (The Tunnel):**
```bash
lt --port 5000
```
*Copy the URL (e.g., https://great-dog-42.loca.lt)*

**The App:**
1. Open `public/index.html` in your browser (or deploy to Vercel).
2. Paste the URL.
3. Start flipping!
