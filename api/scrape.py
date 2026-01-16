from http.server import BaseHTTPRequestHandler
import json
import requests
from bs4 import BeautifulSoup
import sys
import os

# Add lib to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from lib.storage import save_scraped_items, save_image_base64

# Load cities
CITIES_DB = [
    {"city": "New York, NY", "lat": 40.7128, "lon": -74.0060, "cl_url": "https://newyork.craigslist.org/search/fua"},
    {"city": "Los Angeles, CA", "lat": 34.0522, "lon": -118.2437, "cl_url": "https://losangeles.craigslist.org/search/fua"},
    {"city": "Chicago, IL", "lat": 41.8781, "lon": -87.6298, "cl_url": "https://chicago.craigslist.org/search/fua"},
    {"city": "Houston, TX", "lat": 29.7604, "lon": -95.3698, "cl_url": "https://houston.craigslist.org/search/fua"},
    {"city": "Phoenix, AZ", "lat": 33.4484, "lon": -112.0740, "cl_url": "https://phoenix.craigslist.org/search/fua"},
    {"city": "Miami, FL", "lat": 25.7617, "lon": -80.1918, "cl_url": "https://miami.craigslist.org/search/fua"},
    {"city": "Atlanta, GA", "lat": 33.7490, "lon": -84.3880, "cl_url": "https://atlanta.craigslist.org/search/fua"}
]

MARKUP_PERCENTAGE = 1.40

def get_city_data(city_name):
    for c in CITIES_DB:
        if city_name.lower() in c['city'].lower():
            return c
    return None

def rewrite_description(desc):
    introduction = "Selling this item for a client. "
    clean_desc = desc.replace("QR Code Link to This Post", "").strip()
    return f"{introduction}\n\n{clean_desc}\n\nDM for availability. Pickup only."

def scrape_craigslist(city_data):
    """Scrape Craigslist using requests + BeautifulSoup (lightweight)"""
    scraped_items = []
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Get search page
        response = requests.get(city_data['cl_url'], headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find listings (Craigslist structure)
        listings = soup.select('.cl-static-search-result')[:3]
        
        for i, item in enumerate(listings):
            try:
                # Extract title and price
                title_elem = item.select_one('.title')
                price_elem = item.select_one('.price')
                
                if not title_elem or not price_elem:
                    continue
                
                title = title_elem.get_text(strip=True)
                price_text = price_elem.get_text(strip=True).replace('$', '').replace(',', '')
                
                try:
                    price = float(price_text)
                except:
                    continue
                
                if price < 20 or price > 500:
                    continue
                
                # Get item link
                link_elem = item.select_one('a')
                if not link_elem:
                    continue
                    
                link = link_elem.get('href', '')
                if not link.startswith('http'):
                    continue
                
                # Get item details page
                item_response = requests.get(link, headers=headers, timeout=10)
                item_soup = BeautifulSoup(item_response.text, 'html.parser')
                
                # Get image
                img_elem = item_soup.select_one('img')
                img_src = img_elem.get('src', '') if img_elem else ''
                
                # Get description
                desc_elem = item_soup.select_one('#postingbody')
                desc = desc_elem.get_text(strip=True) if desc_elem else "No description available"
                
                # Download image and convert to base64
                image_data_url = ""
                if img_src:
                    try:
                        img_response = requests.get(img_src, headers=headers, timeout=10)
                        if img_response.status_code == 200:
                            image_data_url = save_image_base64(img_src, img_response.content)
                    except:
                        pass
                
                scraped_items.append({
                    "city": city_data['city'],
                    "title": title,
                    "original_price": price,
                    "listing_price": int(price * MARKUP_PERCENTAGE),
                    "description": rewrite_description(desc),
                    "image_url": image_data_url,
                    "lat": city_data['lat'],
                    "lon": city_data['lon']
                })
                
            except Exception as e:
                print(f"Error scraping item: {e}")
                continue
                
    except Exception as e:
        print(f"Error scraping city: {e}")
    
    return scraped_items

class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode())
            
            city_name = data.get('city')
            city_data = get_city_data(city_name)
            
            if not city_data:
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"error": "City not found"}).encode())
                return
            
            print(f"Scraping {city_data['city']}...")
            scraped_items = scrape_craigslist(city_data)
            
            # Save to storage
            save_scraped_items(city_name, scraped_items)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "status": "Scrape Complete",
                "items": scraped_items
            }
            
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
