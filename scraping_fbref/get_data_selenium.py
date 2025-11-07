import os
import json
import threading
import queue
import random
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time

OUTPUT_DIR = "matches_data"
VISITED_FILE = "visited_links.txt"
NUM_THREADS = 3  # Number of parallel browsers
LOCK = threading.Lock()  # Thread-safe file operations

# --- Queue setup ---
q = queue.Queue()
visited_links = set()
if os.path.exists(VISITED_FILE):
    with open(VISITED_FILE, "r", encoding="utf-8") as f:
        visited_links = set([line.strip() for line in f if line.strip()])

if os.path.exists("match_links_sorted.txt"):
    with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
        for link in f:
            link = link.strip()
            if link and link not in visited_links:
                q.put(link)

# --- Save match JSON ---
def save_match_json(data, season, date, home_team, away_team):
    folder_path = os.path.join(OUTPUT_DIR, season, date)
    os.makedirs(folder_path, exist_ok=True)
    safe_home = home_team.replace("/", "_").replace(" ", "_")
    safe_away = away_team.replace("/", "_").replace(" ", "_")
    file_name = f"{safe_home}VS{safe_away}.json"
    file_path = os.path.join(folder_path, file_name)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)
    print(f"💾 Saved data to {file_path}")

# --- Mark visited ---
def mark_visited(url):
    with LOCK:
        with open(VISITED_FILE, "a+", encoding="utf-8") as f:
            f.write(url + "\n")

# --- Extract date and season ---
def extract_date_and_season_from_url(url):
    try:
        match = re.search(r'([A-Za-z]+)-(\d{1,2})-(\d{4})', url)
        if match:
            month, day, year = match.groups()
            date_obj = datetime.strptime(f"{day}-{month}-{year}", "%d-%B-%Y")
            date_str = date_obj.strftime("%d-%m-%Y")
            season_start = date_obj.year if date_obj.month >= 7 else date_obj.year - 1
            season_end = season_start + 1
            season = f"{season_start}-{season_end}"
            return date_str, season
        else:
            return "01-01-2000", "2000-2001"
    except:
        return "01-01-2000", "2000-2001"

# --- Extract lineup ---
def extract_lineup(div):
    rows = div.find_all('tr')
    starting_11, bench = [], []
    current_section = 'starting_11'
    for row in rows:
        th = row.find('th')
        if th:
            current_section = 'bench' if 'Bench' in th.text else 'starting_11'
            continue
        player_cell = row.find('a')
        if player_cell:
            player_name = player_cell.text.strip()
            if current_section == 'starting_11':
                starting_11.append(player_name)
            else:
                bench.append(player_name)
    return starting_11, bench

# --- Extract summary ---
def extract_summary(tbody):
    data = []
    rows = tbody.find_all('tr')
    for row in rows:
        player_info = {}
        player_info['player'] = row.find('th', {'data-stat': 'player'}).get('csk', 'N/A')
        for stat in row.find_all('td'):
            player_info[stat['data-stat']] = stat.text if stat else 'N/A'
        data.append(player_info)
    return data

# --- Worker function ---
def worker():
    while not q.empty():
        url = q.get()
        try:
            chrome_options = Options()
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            # Set headless = True to hide browser
            chrome_options.headless = True

            driver = webdriver.Chrome(options=chrome_options)
            driver.get(url)
            # Random sleep to mimic human browsing
            time.sleep(random.randint(3, 7))
            soup = BeautifulSoup(driver.page_source, "html.parser")
            driver.quit()

            lineup_a = soup.find('div', id='a', class_='lineup')
            lineup_b = soup.find('div', id='b', class_='lineup')

            if not lineup_a or not lineup_b:
                print(f"⚠️ Could not find lineup for {url}, possible captcha")
                q.put(url)  # retry later
                continue

            team1_text = lineup_a.find_all('th')[0].get_text(strip=True)
            team2_text = lineup_b.find_all('th')[0].get_text(strip=True)
            team1_name, team1_formation = [x.strip() for x in team1_text.rsplit("(", 1)]
            team2_name, team2_formation = [x.strip() for x in team2_text.rsplit("(", 1)]
            team1_formation = team1_formation.strip(")")
            team2_formation = team2_formation.strip(")")

            home_starting_11, home_bench = extract_lineup(lineup_a)
            away_starting_11, away_bench = extract_lineup(lineup_b)

            summary_table = soup.select("table[id$='_summary']")
            summary_data_team1, summary_data_team2 = [], []

            if len(summary_table) == 2:
                summary_data_team1 = extract_summary(summary_table[0].find('tbody'))
                summary_data_team2 = extract_summary(summary_table[1].find('tbody'))

            date, season = extract_date_and_season_from_url(url)
            match_data = {
                'home_team': {
                    'name': team1_name,
                    'formation': team1_formation,
                    'starting_xi': home_starting_11,
                    'bench': home_bench,
                    'summary': summary_data_team1
                },
                'away_team': {
                    'name': team2_name,
                    'formation': team2_formation,
                    'starting_xi': away_starting_11,
                    'bench': away_bench,
                    'summary': summary_data_team2
                },
                'url': url,
                'date': date,
                'season': season
            }

            save_match_json(match_data, season, date, team1_name, team2_name)
            mark_visited(url)
            print(f"✅ Successfully scraped {url}")

        except Exception as e:
            print(f"❌ Failed for {url}: {e}")
            q.put(url)  # retry later
        finally:
            q.task_done()

# --- Run multi-threaded scraping ---
if __name__ == "__main__":
    threads = []
    for _ in range(NUM_THREADS):
        t = threading.Thread(target=worker)
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    print("✅ All scraping completed.")
