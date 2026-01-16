from http.server import BaseHTTPRequestHandler
import json
import requests
from bs4 import BeautifulSoup
import sys
import os

# Add lib to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from lib.storage import save_scraped_items, save_image_base64, get_settings, add_to_post_queue

# Local Focus Constants
SANTA_ANA_COORD = {"lat": 33.7455, "lon": -117.8677}
CL_URL = "https://orangecounty.craigslist.org/search/fua?nearbyArea=285&query=santa+ana"

def rewrite_description(desc):
    introduction = "Local Santa Ana Pickup. Selling for a client. "
    clean_desc = desc.replace("QR Code Link to This Post", "").strip()
    return f"{introduction}\n\n{clean_desc}\n\nDM for location. Fast pickup preferred!"

def scrape_craigslist(markup):
    scraped_items = []
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    
    try:
        response = requests.get(CL_URL, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        listings = soup.select('.cl-static-search-result')[:5]
        
        for item in listings:
            try:
                title = item.select_one('.title').get_text(strip=True)
                price_text = item.select_one('.price').get_text(strip=True).replace('$', '').replace(',', '')
                price = float(price_text)
                
                if price < 10 or price > 1000: continue
                
                link = item.select_one('a').get('href', '')
                item_soup = BeautifulSoup(requests.get(link, headers=headers, timeout=10).text, 'html.parser')
                
                img_src = item_soup.select_one('img').get('src', '') if item_soup.select_one('img') else ''
                desc = item_soup.select_one('#postingbody').get_text(strip=True) if item_soup.select_one('#postingbody') else "No description"
                
                image_data_url = ""
                if img_src:
                    img_res = requests.get(img_src, headers=headers, timeout=10)
                    if img_res.status_code == 200:
                        image_data_url = save_image_base64(img_src, img_res.content)
                
                item_obj = {
                    "source": "Craigslist",
                    "city": "Santa Ana, CA",
                    "title": title,
                    "original_price": price,
                    "listing_price": int(price * markup),
                    "description": rewrite_description(desc),
                    "image_url": image_data_url,
                    "lat": SANTA_ANA_COORD['lat'],
                    "lon": SANTA_ANA_COORD['lon'],
                    "source_url": link
                }
                scraped_items.append(item_obj)
                add_to_post_queue(item_obj)
                
            except: continue
    except: pass
    return scraped_items

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            # Simple GET /api/scrape?city=Santa%20Ana,%20CA or from path
            city = "Santa Ana, CA" # Default for this local version
            from lib.storage import get_scraped_items
            items = get_scraped_items(city)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"items": items}).encode())
        except Exception as e:
            self.send_response(500)
            self.wfile.write(json.dumps({"error": str(e)}).encode())

    def do_POST(self):
        try:
            settings = get_settings()
            markup = settings.get('markup', 1.40)
            
            # Focused scan for Santa Ana
            scraped_items = scrape_craigslist(markup)
            # We can expand to OfferUp/FB here if APIs are available or via the worker loop
            
            save_scraped_items("Santa Ana, CA", scraped_items)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "Local Scan Complete", "items": scraped_items}).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
