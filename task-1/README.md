# Amazon.in Laptop Scraper - README

## Overview

This script scrapes laptop product listings from **Amazon.in** and stores the extracted information in a timestamped CSV file. It is intended for educational purposes and small-scale testing.

---

## Features

The scraper extracts the following details for each laptop:

* **Image URL**
* **Title**
* **Rating**
* **Price**
* **Ad / Organic Result Type**
* **Product URL**
* **ASIN**
* **Timestamp**

Results are saved in a file named:

```
amazon_laptops_YYYYMMDD_HHMMSS.csv
```

---

## Requirements

Install the necessary Python libraries:

```
pip install requests beautifulsoup4 lxml
```

---

## How to Run
1. Run it using:

```
python amazon_laptops_scraper.py
```

3. The script will fetch multiple pages (default: 3) of Amazon search results for "laptop".
4. A timestamped CSV file will be created in the same directory.

---

## Notes

* Amazon restricts automated scraping. Use responsibly.
* If scraping fails, Amazon may have changed its HTML structure.
* Increase delays or rotate headers if you plan frequent runs.

---

## Customization

* To change the number of pages scraped, modify:

```
main(pages=3)
```

* To change the search keyword, modify:

```
SEARCH_QUERY = "laptop"
```
