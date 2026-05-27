import time
import pandas as pd

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.keys import Keys

from webdriver_manager.chrome import ChromeDriverManager


# ============================================
# CONFIG
# ============================================

SEARCH_QUERY = "restaurants near Kharagpur"

MAX_RESULTS = 100

OUTPUT_FILE = "google_maps_results.csv"

# ============================================
# DRIVER SETUP
# ============================================

options = webdriver.ChromeOptions()

options.add_argument("--start-maximized")

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

# ============================================
# OPEN GOOGLE MAPS
# ============================================

driver.get("https://www.google.com/maps")

time.sleep(5)

# ============================================
# SEARCH
# ============================================

search_box = driver.find_element(By.ID, "searchboxinput")
search_box.send_keys(SEARCH_QUERY)
search_box.send_keys(Keys.ENTER)

time.sleep(5)

# ============================================
# SCROLL RESULTS PANEL
# ============================================

scrollable_div = driver.find_element(
    By.XPATH,
    '//div[contains(@aria-label, "Results for")]'
)

collected = set()

last_height = 0

while len(collected) < MAX_RESULTS:

    results = driver.find_elements(
        By.XPATH,
        '//a[contains(@href, "/place/")]'
    )

    for r in results:
        link = r.get_attribute("href")

        if link:
            collected.add(link)

    driver.execute_script(
        'arguments[0].scrollTop = arguments[0].scrollHeight',
        scrollable_div
    )

    time.sleep(2)

    new_height = driver.execute_script(
        'return arguments[0].scrollHeight',
        scrollable_div
    )

    if new_height == last_height:
        break

    last_height = new_height

print(f"Collected {len(collected)} places")

# ============================================
# EXTRACT DETAILS
# ============================================

data = []

for idx, link in enumerate(collected):

    print(f"[{idx+1}/{len(collected)}] Scraping")

    driver.get(link)

    time.sleep(3)

    def safe_find(xpath):
        try:
            return driver.find_element(By.XPATH, xpath).text
        except:
            return ""

    try:
        name = safe_find('//h1')

        address = safe_find(
            '//button[contains(@data-item-id,"address")]'
        )

        phone = safe_find(
            '//button[contains(@data-item-id,"phone")]'
        )

        website = ""

        try:
            website = driver.find_element(
                By.XPATH,
                '//a[contains(@data-item-id,"authority")]'
            ).get_attribute("href")
        except:
            pass

        rating = safe_find(
            '//div[contains(@jsaction,"pane.reviewChart.moreReviews")]'
        )

        category = safe_find(
            '//button[contains(@class,"DkEaL")]'
        )

        current_url = driver.current_url

        # coordinates from URL
        lat = ""
        lng = ""

        if "/@" in current_url:
            coords = current_url.split("/@")[1].split(",")
            lat = coords[0]
            lng = coords[1]

        data.append({
            "name": name,
            "address": address,
            "phone": phone,
            "website": website,
            "rating": rating,
            "category": category,
            "latitude": lat,
            "longitude": lng,
            "google_maps_url": current_url
        })

    except Exception as e:
        print("Error:", e)

# ============================================
# EXPORT CSV
# ============================================

df = pd.DataFrame(data)

df.to_csv(OUTPUT_FILE, index=False)

print(f"\nSaved to {OUTPUT_FILE}")

driver.quit()