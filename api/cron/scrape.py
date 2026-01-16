from http.server import BaseHTTPRequestHandler
import json
import sys
import os
import requests
from bs4 import BeautifulSoup

# Add lib to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from lib.storage import get_settings, add_to_post_queue, save_scraped_items, save_image_base64

CITIES_TO_SCAN = [
    {"city": "New York, NY", "cl_url": "https://newyork.craigslist.org/search/fua", "lat": 40.7128, "lon": -74.0060},
    {"city": "Los Angeles, CA", "cl_url": "https://losangeles.craigslist.org/search/fua", "lat": 34.0522, "lon": -118.2437},
    {"city": "Chicago, IL", "cl_url": "https://chicago.craigslist.org/search/fua", "lat": 41.8781, "lon": -87.6298},
    {"city": "Houston, TX", "cl_url": "https://houston.craigslist.org/search/fua", "lat": 29.7604, "lon": -95.3698},
    {"city": "Phoenix, AZ", "cl_url": "https://phoenix.craigslist.org/search/fua", "lat": 33.4484, "lon": -112.0740},
    {"city": "Miami, FL", "cl_url": "https://miami.craigslist.org/search/fua", "lat": 25.7617, "lon": -80.1918},
    {"city": "Atlanta, GA", "cl_url": "https://atlanta.craigslist.org/search/fua", "lat": 33.7490, "lon": -84.3880},
    {"city": "Dallas, TX", "cl_url": "https://dallas.craigslist.org/search/fua", "lat": 32.7767, "lon": -96.7970},
    {"city": "Austin, TX", "cl_url": "https://austin.craigslist.org/search/fua", "lat": 30.2672, "lon": -97.7431},
    {"city": "Philadelphia, PA", "cl_url": "https://philadelphia.craigslist.org/search/fua", "lat": 39.9526, "lon": -75.1652}
]

def rewrite_description(desc):
    introduction = "Selling this item for a client. "
    clean_desc = desc.replace("QR Code Link to This Post", "").strip()
    return f"{introduction}\n\n{clean_desc}\n\nDM for availability. Pickup only."

def scrape_city(city_data, markup):
    scraped_items = []
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    
    try:
        response = requests.get(city_data['cl_url'], headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        listings = soup.select('.cl-static-search-result')[:3]
        
        for item in listings:
            try:
                title = item.select_one('.title').get_text(strip=True)
                price_text = item.select_one('.price').get_text(strip=True).replace('$', '').replace(',', '')
                price = float(price_text)
                
                if price < 20 or price > 500: continue
                
                link = item.select_one('a').get('href', '')
                item_soup = BeautifulSoup(requests.get(link, headers=headers, timeout=10).text, 'html.parser')
                
                img_src = item_soup.select_one('img').get('src', '') if item_soup.select_one('img') else ''
                desc = item_soup.select_one('#postingbody').get_text(strip=True) if item_soup.select_one('#postingbody') else "No description"
                
                image_data_url = ""
                if img_src:
                    img_res = requests.get(img_src, headers=headers, timeout=10)
                    if img_res.status_code == 200:
                        image_data_url = save_image_base64(img_src, img_res.content)
                
                scraped_item = {
                    "city": city_data['city'],
                    "title": title,
                    "original_price": price,
                    "listing_price": int(price * markup),
                    "description": rewrite_description(desc),
                    "image_url": image_data_url,
                    "lat": city_data['lat'],
                    "lon": city_data['lon'],
                    "source_url": link
                }
                scraped_items.append(scraped_item)
                add_to_post_queue(scraped_item)
                
            except: continue
    except: pass
    return scraped_items

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        settings = get_settings()
        if not settings.get('auto_mode'):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"status": "Auto Mode OFF"}).encode())
            return

        all_new_items = []
        for city in CITIES_TO_SCAN:
            items = scrape_city(city, settings.get('markup', 1.40))
            all_new_items.extend(items)
            save_scraped_items(city['city'], items)

        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            "status": "Auto Scrape Complete",
            "count": len(all_new_items)
        }).encode())
