from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from urllib.parse import urljoin
import time
import json

# -----------------------------
# Setup Chrome options
# -----------------------------
chrome_options = Options()

# Run without opening browser window
chrome_options.add_argument("--headless")

# Optional stability settings
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--no-sandbox")

# -----------------------------
# Start driver
# -----------------------------
driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=chrome_options
)

# -----------------------------
# Open website
# -----------------------------
url = "https://choosework.ssa.gov/library/success-stories"

driver.get(url)

# Wait for page to load
time.sleep(3)

# -----------------------------
# Extract text with pagination
# -----------------------------

# Crawl pagination and collect all story links
visited_pages = set()
pages_to_visit = [url]
all_story_urls = []

while pages_to_visit:
    page_url = pages_to_visit.pop(0)
    if page_url in visited_pages:
        continue
    print(f"Visiting list page: {page_url}")
    driver.get(page_url)
    time.sleep(2)

    # collect story links on this page
    link_elements = driver.find_elements(By.CSS_SELECTOR, "ul.perc-list-main li h2 a")
    for link in link_elements:
        href = link.get_attribute("href")
        if not href:
            continue
        full_url = urljoin(url, href)
        if full_url.endswith("#"):
            continue
        if full_url not in all_story_urls:
            all_story_urls.append(full_url)

    # find pagination links and queue them
    try:
        page_links = driver.find_elements(By.CSS_SELECTOR, "ul.perc-page-nav.perc-pagination-list li.perc-pagination-list-entry a")
        for pl in page_links:
            phref = pl.get_attribute("href")
            if not phref:
                continue
            pfull = urljoin(url, phref)
            if pfull not in visited_pages and pfull not in pages_to_visit:
                pages_to_visit.append(pfull)
    except Exception:
        pass

    visited_pages.add(page_url)

print(f"Found {len(all_story_urls)} story links")

# Visit each story and extract title + body
stories = []
for idx, story_url in enumerate(all_story_urls, start=1):
    print(f"Opening story {idx}: {story_url}")
    try:
        driver.get(story_url)
        time.sleep(2)

        # prefer the rxbodyfield for the main text
        body_el = driver.find_element(By.CSS_SELECTOR, "div.clearfix")
        body_text = body_el.text.strip()

        # try to get a sensible title: first heading on the page or first line of body
        try:
            title_el = driver.find_element(By.CSS_SELECTOR, "h1, h2")
            title = title_el.text.strip()
        except Exception:
            title = body_text.splitlines()[0] if body_text else ""

        stories.append({
            "url": story_url,
            "title": title,
            "body": body_text,
        })
    except Exception as exc:
        print(f"Failed to extract story {idx}: {exc}")

# -----------------------------
# Save to file (JSON)
# -----------------------------
out_path = "stories.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(stories, f, ensure_ascii=False, indent=2)

print(f"Saved {len(stories)} stories to {out_path}")


# -----------------------------
# Save to file
# -----------------------------
# with open("story.txt", "w", encoding="utf-8") as f:
#     f.write(final_text)

print("Scraping complete.")
# print(final_text[:500])

# -----------------------------
# Close browser
# -----------------------------
driver.quit()