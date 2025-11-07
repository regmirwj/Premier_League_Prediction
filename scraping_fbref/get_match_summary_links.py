import os
import requests
from bs4 import BeautifulSoup, Comment
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import json
import random
import time

BASE_URL = "https://fbref.com"
OUTPUT_DIR = "matches_data"
VALID_PROXIES_FILE = "valid_proxies.txt"
TABS = ["passes", "pass_types", "defense", "possession"]
MAX_RETRIES = 5  # retry each URL up to 5 times

# Load proxies from file
def load_proxies():
    if os.path.exists(VALID_PROXIES_FILE):
        with open(VALID_PROXIES_FILE, 'r') as f:
            return [p.strip() for p in f if p.strip()]
    return []

# Extract date and year from URL
def extract_date_and_year_from_url(url):
    try:
        parts = url.split('-')
        month, day, year = parts[-5], parts[-4], parts[-3]
        date_obj = datetime.strptime(f"{day}-{month}-{year}", "%d-%B-%Y")
        return date_obj.strftime("%d-%m-%y"), int(year)
    except:
        return "01-01-01", 2000

# Scrape a single match with proxy rotation
def scrape_match_stats(url, proxies, headers):
    for attempt in range(MAX_RETRIES):
        proxy = random.choice(proxies) if proxies else None
        try:
            proxy_dict = {"http": proxy, "https": proxy} if proxy else None
            # Print statement to show which proxy is being used
            if proxy:
                print(f"🌐 Attempt {attempt+1}: Scraping {url} using VALID proxy from list: {proxy}")
            else:
                print(f"🌐 Attempt {attempt+1}: Scraping {url} without proxy")

            res = requests.get(url, proxies=proxy_dict, headers=headers, timeout=10, verify=False)
            if res.status_code != 200:
                print(f"⚠️ Bad status {res.status_code}, retrying with new proxy...")
                continue

            soup = BeautifulSoup(res.content, "html.parser")

            # Uncomment tables inside HTML comments
            comments = soup.find_all(string=lambda text: isinstance(text, Comment))
            for comment in comments:
                if "table" in comment:
                    soup.append(BeautifulSoup(comment, "html.parser"))

            match_data = {}

            # Extract team names
            scorebox = soup.find("div", class_="scorebox")
            if scorebox:
                teams = [a.text.strip() for a in scorebox.find_all("a")][:2]
                team1, team2 = teams if len(teams) >= 2 else ("Team1", "Team2")
            else:
                team1, team2 = "Team1", "Team2"

            match_data["teams"] = [team1, team2]
            match_data["url"] = url

            # Extract tables if they exist
            for tab in TABS:
                table = soup.find("table", id=f"stats_{tab}")
                if table:
                    tab_data = {}
                    rows = table.find("tbody").find_all("tr")
                    for row in rows:
                        th = row.find("th")
                        if th:
                            team_name = th.text.strip()
                            stats = {td["data-stat"]: td.text.strip() for td in row.find_all("td")}
                            tab_data[team_name] = stats
                    match_data[tab] = tab_data
                else:
                    print(f"⚠️ No {tab} data for {team1} vs {team2}")

            # Save JSON
            date_str, year = extract_date_and_year_from_url(url)
            folder_path = os.path.join(OUTPUT_DIR, str(year), date_str, f"{team1}_vs_{team2}")
            os.makedirs(folder_path, exist_ok=True)

            file_path = os.path.join(folder_path, "match_summary.json")
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(match_data, f, indent=4)

            print(f"✅ Saved match: {team1} vs {team2} ({date_str})")
            return True

        except Exception as e:
            print(f"❌ Attempt {attempt+1} failed for {url} with proxy {proxy}: {e}")
            time.sleep(1)
            continue

    print(f"🚫 Failed to scrape {url} after {MAX_RETRIES} attempts.")
    return False

# Scrape all matches using threads
def scrape_all_matches(match_links, headers, max_workers=10):
    proxies = load_proxies()
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(scrape_match_stats, url, proxies, headers) for url in match_links]
        for future in as_completed(futures):
            future.result()

if __name__ == "__main__":
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept-Language": "en-US,en;q=0.9",
    }

    # For testing, read first 5 URLs from match_links_sorted.txt
    if os.path.exists("match_links_sorted.txt"):
        with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
            links = [line.strip() for line in f if line.strip()][:5]

        print(f"Starting scraping of {len(links)} matches (test) with proxy rotation...")
        scrape_all_matches(links, headers, max_workers=5)
        print("✅ Test scraping completed.")
