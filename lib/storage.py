"""
Storage utility for Vercel Blob and KV (via REST)
"""
import os
import json
import base64
import requests

# Vercel KV Configuration (from .env)
KV_URL = os.environ.get("KV_REST_API_URL")
KV_TOKEN = os.environ.get("KV_REST_API_TOKEN")

def _kv_request(command, *args):
    """Make a request to Vercel KV REST API"""
    if not KV_URL or not KV_TOKEN:
        return None
    
    # Strip trailing slash from KV_URL if present
    base_url = KV_URL.rstrip('/')
    url = f"{base_url}/{command}/{'/'.join(args)}"
    headers = {"Authorization": f"Bearer {KV_TOKEN}"}
    try:
        response = requests.get(url, headers=headers, timeout=5)
        return response.json().get("result")
    except:
        return None

def save_scraped_items(city, items):
    """Save scraped items to Vercel KV"""
    if KV_URL and KV_TOKEN:
        base_url = KV_URL.rstrip('/')
        url = f"{base_url}/set/{city}"
        headers = {"Authorization": f"Bearer {KV_TOKEN}"}
        payload = json.dumps(items)
        requests.post(url, headers=headers, data=payload)
        return True
    return False

def get_scraped_items(city):
    """Get scraped items from Vercel KV"""
    result = _kv_request("get", city)
    if result:
        try:
            return json.loads(result)
        except:
            return []
    return []

def get_settings():
    """Get system settings from KV"""
    result = _kv_request("get", "settings")
    if result:
        try:
            return json.loads(result)
        except:
            pass
    return {"markup": 1.40, "auto_mode": False}

def save_settings(settings):
    """Save system settings to KV"""
    if KV_URL and KV_TOKEN:
        base_url = KV_URL.rstrip('/')
        url = f"{base_url}/set/settings"
        headers = {"Authorization": f"Bearer {KV_TOKEN}"}
        payload = json.dumps(settings)
        requests.post(url, headers=headers, data=payload)
        return True
    return False

def save_image_base64(image_url, image_data):
    """Convert image to base64 for inline display"""
    return f"data:image/jpeg;base64,{base64.b64encode(image_data).decode()}"

def add_to_post_queue(item):
    """Add an item to the global posting queue"""
    if KV_URL and KV_TOKEN:
        queue = get_post_queue()
        queue.append(item)
        
        base_url = KV_URL.rstrip('/')
        url = f"{base_url}/set/post_queue"
        headers = {"Authorization": f"Bearer {KV_TOKEN}"}
        payload = json.dumps(queue)
        requests.post(url, headers=headers, data=payload)
        return True
    return False

def get_post_queue():
    """Get the current posting queue"""
    result = _kv_request("get", "post_queue")
    if result:
        try:
            return json.loads(result)
        except:
            return []
    return []
