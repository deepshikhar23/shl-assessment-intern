import json
import time
import logging
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

BASE_URL = "https://www.shl.com/solutions/products/product-catalog/"
OUTPUT_FILE = "shl_assessments.json"

def clean_text(text):
    if not text: return ""
    return " ".join(text.strip().split())

def scrape_shl_catalog():
    print("\n--- STARTING PAGINATION SCRAPER ---")
    print("A Chrome window will open. DO NOT CLOSE IT.")
    print("The script will click 'Next' automatically to go through pages.\n")

    options = webdriver.ChromeOptions()
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    wait = WebDriverWait(driver, 10)

    assessments = {}
    target_count = 380 
    max_pages = 50 
    current_page = 1

    try:
        logger.info(f"Navigating to {BASE_URL}...")
        driver.get(BASE_URL)
        time.sleep(5)

        # 1. Try to close Cookie Banner (It often blocks the Next button)
        try:
            cookie_btn = driver.find_element(By.ID, "onetrust-accept-btn-handler")
            cookie_btn.click()
            logger.info("Accepted cookies.")
            time.sleep(2)
        except:
            logger.info("No cookie banner found or already accepted.")

        # 2. Pagination Loop
        while len(assessments) < target_count and current_page <= max_pages:
            logger.info(f"Processing Page {current_page}...")
            
            # Get page content
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            
            # Find all product links (Robust search)
            all_links = soup.find_all('a', href=True)
            page_new_items = 0
            
            for link in all_links:
                href = link['href']
                # Filter for product links
                if '/product-catalog/view/' in href or '/solutions/products/product-catalog/view/' in href:
                    
                    # Normalize URL
                    if not href.startswith('http'):
                        full_url = "https://www.shl.com" + href
                    else:
                        full_url = href
                    
                    if full_url in assessments: continue

                    # Extract Title
                    title = clean_text(link.get_text())
                    if not title:
                        # Try nested tags
                        header = link.find(['h3', 'h4', 'h5', 'span'])
                        if header: title = clean_text(header.get_text())
                    
                    if not title or len(title) < 3: continue

                    # Filter "Pre-packaged"
                    if "Pre-packaged" in title: continue
                    
                    # Extract Description (Look at parent container)
                    description = "SHL Assessment"
                    try:
                        # Go up to the card container
                        card = link.find_parent('div', class_=re.compile(r'card|item|product'))
                        if card:
                            desc_tag = card.find('p')
                            if desc_tag: description = clean_text(desc_tag.get_text())
                    except: pass

                    # Determine Metadata
                    duration = 30
                    test_types = []
                    full_text = (title + " " + description).lower()

                    # Duration extraction
                    dur_match = re.search(r'(\d+)\s*min', full_text)
                    if dur_match:
                        duration = int(dur_match.group(1))

                    # Type deduction
                    if any(x in full_text for x in ['personality', 'behavior', 'culture']):
                        test_types.append("Personality & Behavior")
                    if any(x in full_text for x in ['java', 'python', 'code', 'numerical', 'reasoning', 'excel']):
                        test_types.append("Knowledge & Skills")
                    if not test_types:
                        test_types.append("General Ability")

                    assessments[full_url] = {
                        "name": title,
                        "url": full_url,
                        "description": description,
                        "duration": duration,
                        "adaptive_support": "No",
                        "remote_support": "Yes",
                        "test_type": test_types,
                        "category": "Individual Solution"
                    }
                    page_new_items += 1

            logger.info(f"Found {page_new_items} new items on this page. Total: {len(assessments)}")

            # 3. Click Next Button
            try:
                # Try different selectors for the "Next" button
                next_btn = None
                
                # Selector 1: Aria Label
                try: next_btn = driver.find_element(By.CSS_SELECTOR, "a[aria-label='Next']")
                except: pass
                
                # Selector 2: Text content "Next" or ">"
                if not next_btn:
                    try: next_btn = driver.find_element(By.XPATH, "//a[contains(text(), 'Next')]")
                    except: pass
                
                # Selector 3: Class based
                if not next_btn:
                    try: next_btn = driver.find_element(By.CSS_SELECTOR, ".pagination .next a")
                    except: pass

                if next_btn:
                    driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                    time.sleep(1) # Wait for scroll
                    driver.execute_script("arguments[0].click();", next_btn) # Force click
                    time.sleep(5) # Wait for next page load
                    current_page += 1
                else:
                    logger.warning("No 'Next' button found. Reached end of catalog?")
                    break
            except Exception as e:
                logger.error(f"Error clicking next: {e}")
                break

    except Exception as e:
        logger.error(f"Critical Error: {e}")
    
    finally:
        driver.quit()
        
        final_list = list(assessments.values())
        logger.info(f"\nScraping finished. Total collected: {len(final_list)}")
        
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(final_list, f, indent=4)
        logger.info(f"Data saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    scrape_shl_catalog()