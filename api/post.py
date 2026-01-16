from http.server import BaseHTTPRequestHandler
import json
import sys
import os

# Add lib to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from lib.storage import get_scraped_items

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
            
            item = data.get('item')
            
            # For Vercel deployment, we provide instructions instead of automating
            # User will post manually from their phone
            
            instructions = {
                "status": "Ready to Post",
                "message": "Copy the details below and post manually to Facebook Marketplace",
                "posting_details": {
                    "title": item.get('title'),
                    "price": item.get('listing_price'),
                    "description": item.get('description'),
                    "location": item.get('city'),
                    "coordinates": {
                        "lat": item.get('lat'),
                        "lon": item.get('lon')
                    }
                },
                "instructions": [
                    "1. Open Facebook Marketplace on your phone",
                    "2. Tap 'Create New Listing'",
                    "3. Copy the title, price, and description above",
                    "4. Upload the item image",
                    "5. Set location (use coordinates for geo-spoofing if needed)",
                    "6. Publish!"
                ]
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            self.wfile.write(json.dumps(instructions).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
