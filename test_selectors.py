from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("https://newyork.craigslist.org/search/fua")
    
    # Look for the main gallery/results container
    print("=== Checking for listing containers ===")
    
    # Try different possible selectors
    selectors_to_try = [
        'li.cl-search-result',
        'li.result-row',
        '.gallery .result',
        'li[class*="result"]',
        'li.cl-static-search-result',
        '[class*="search-result"]'
    ]
    
    for selector in selectors_to_try:
        count = page.locator(selector).count()
        print(f"{selector}: {count} items")
        if count > 0:
            print(f"  ✓ Found! Trying to extract details from first item...")
            first_item = page.locator(selector).first
            
            # Try to get title
            try:
                title_elem = first_item.locator('.label, .title, a').first
                title = title_elem.inner_text()
                print(f"  Title: {title[:50]}...")
            except:
                print(f"  Could not extract title")
            
            # Try to get price
            try:
                price_elem = first_item.locator('.price, [class*="price"]').first
                price = price_elem.inner_text()
                print(f"  Price: {price}")
            except:
                print(f"  Could not extract price")
            
            # Try to get link
            try:
                link = first_item.locator('a').first.get_attribute('href')
                print(f"  Link: {link[:60]}...")
            except:
                print(f"  Could not extract link")
            
            print()
    
    browser.close()
