"""
Storage utility for Vercel Blob and KV
"""
import os
import json
import base64

# Simple in-memory storage for now (can upgrade to Vercel KV later)
_storage = {}

def save_scraped_items(city, items):
    """Save scraped items to storage"""
    _storage[city] = items
    return True

def get_scraped_items(city):
    """Get scraped items from storage"""
    return _storage.get(city, [])

def save_image_base64(image_url, image_data):
    """Convert image to base64 for inline display (no external storage needed)"""
    return f"data:image/jpeg;base64,{base64.b64encode(image_data).decode()}"
