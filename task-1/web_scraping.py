import requests
from bs4 import BeautifulSoup
import csv
import time
from datetime import datetime
import re
import os

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
                  " Chrome/119.0.0.0 Safari/537.36",
    "Accept-Language": "en-IN,en;q=0.9"
}

SEARCH_URL = "https://www.amazon.in/s"
SEARCH_QUERY = "laptop"


def fetch_search_page(query, page=1):
    params = {
        "k": query,
        "page": page
    }
    resp = requests.get(SEARCH_URL, headers=HEADERS, params=params, timeout=15)
    resp.raise_for_status()
    return resp.text


def parse_price(item):

    try:
        whole = item.select_one("span.a-price-whole")
        frac = item.select_one("span.a-price-fraction")
        if whole:
            whole_text = ''.join(ch for ch in whole.get_text(strip=True) if ch.isdigit() or ch == ',')
            frac_text = frac.get_text(strip=True) if frac else ""
            price = (whole_text + frac_text).replace(',', '')
            return price if price else None
    
        price_alt = item.select_one("span.a-offscreen")
        if price_alt:
            return re.sub(r'[^\d.]', '', price_alt.get_text())
    except Exception:
        pass
    return None


def parse_rating(item):
    try:
    
        rating = item.select_one("span.a-icon-alt")
        if rating:
            return rating.get_text(strip=True)
    except Exception:
        pass
    return None


def is_sponsored(item):
    try:
       
        sp = item.select_one("span.s-sponsored-label-text") or item.select_one("span.s-label-popover-default") or item.select_one("span.a-color-secondary")
        text = item.get_text(" ", strip=True)
        if "Sponsored" in text or "Ad" in text or "Sponsored" in (sp.get_text(strip=True) if sp else ""):
            return "Ad"
    except Exception:
        pass
    return "Organic"


def extract_image(item):
    try:
        img = item.select_one("img.s-image")
        if img:
            return img.get("src") or img.get("data-src") or img.get("data-image-lazy-src")
    except Exception:
        pass
    return None


def extract_title_and_url(item):
    try:
        a = item.select_one("h2 a.a-link-normal")
        if a:
            title = a.get_text(strip=True)
            href = a.get("href")
        
            if href and href.startswith("/"):
                href = "https://www.amazon.in" + href
            return title, href
       
        a2 = item.select_one("a.a-text-normal")
        if a2:
            title = a2.get_text(strip=True)
            href = a2.get("href")
            if href and href.startswith("/"):
                href = "https://www.amazon.in" + href
            return title, href
    except Exception:
        pass
    return None, None


def extract_asin(item):
    try:
        asin = item.get("data-asin")
        if asin:
            return asin.strip()
        a = item.select_one("h2 a.a-link-normal, a.a-text-normal")
        if a and a.get("href"):
            m = re.search(r"/dp/([A-Z0-9]+)/|/gp/product/([A-Z0-9]+)/", a.get("href"))
            if m:
                return m.group(1) or m.group(2)
    except Exception:
        pass
    return None


def scrape_page(html):
    soup = BeautifulSoup(html, "lxml")
    results = []
 
    items = soup.select("div.s-result-item[data-asin]")
    for item in items:
        asin = extract_asin(item)
        if not asin:
            continue
        title, url = extract_title_and_url(item)
        image_url = extract_image(item)
        rating = parse_rating(item)
        price = parse_price(item)
        result_type = is_sponsored(item)
        results.append({
            "asin": asin,
            "title": title,
            "product_url": url,
            "image_url": image_url,
            "rating": rating,
            "price": price,
            "result_type": result_type
        })
    return results


def save_to_csv(rows, filename):
    fieldnames = ["timestamp", "asin", "title", "product_url", "image_url", "rating", "price", "result_type"]
    exists = os.path.exists(filename)
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            out = {"timestamp": datetime.utcnow().isoformat(), **r}
            writer.writerow(out)


def main(pages=2, query=SEARCH_QUERY):
    all_rows = []
    for page in range(1, pages + 1):
        print(f"Fetching page {page} for query '{query}'...")
        try:
            html = fetch_search_page(query, page=page)
            rows = scrape_page(html)
            print(f"  - Found {len(rows)} items on page {page}.")
            all_rows.extend(rows)
        except Exception as e:
            print(f"  ! Error fetching/parsing page {page}: {e}")
      
        time.sleep(2)
    if not all_rows:
        print("No results scraped. Exiting.")
        return
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"output/amazon_laptops_{ts}.csv"
    save_to_csv(all_rows, fname)
    print(f"Saved {len(all_rows)} rows to {fname}")


if __name__ == "__main__":
    main(pages=3)


