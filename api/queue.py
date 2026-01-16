from http.server import BaseHTTPRequestHandler
import json
import sys
import os

# Add lib to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from lib.storage import get_post_queue, _kv_request, KV_URL, KV_TOKEN

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        queue = get_post_queue()
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({"queue": queue}).encode())
    
    def do_POST(self):
        # Handle 'pop' request from worker
        if "/api/queue/pop" in self.path:
            queue = get_post_queue()
            if queue:
                queue.pop(0)
                if KV_URL and KV_TOKEN:
                    import requests
                    payload = json.dumps(queue)
                    base_url = KV_URL.rstrip('/')
                    url = f"{base_url}/set/post_queue"
                    headers = {"Authorization": f"Bearer {KV_TOKEN}"}
                    requests.post(url, headers=headers, data=payload)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "Popped"}).encode())
            return
        
        self.send_response(404)
        self.end_headers()
