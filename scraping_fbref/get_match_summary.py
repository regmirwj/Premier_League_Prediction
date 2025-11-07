# # import os
# # import requests
# # from bs4 import BeautifulSoup
# # from concurrent.futures import ThreadPoolExecutor, as_completed
# # from datetime import datetime
# # import json
# # import random
# # import time
# # import re

# # BASE_URL = "https://fbref.com"
# # OUTPUT_DIR = "matches_data"
# # VALID_PROXIES_FILE = "valid_proxies.txt"
# # MAX_RETRIES = 20  # max retry attempts per URL

# # # Load proxies from file
# # def load_proxies():
# #     if os.path.exists(VALID_PROXIES_FILE):
# #         with open(VALID_PROXIES_FILE, 'r') as f:
# #             proxies = [p.strip() for p in f if p.strip()]
# #         return proxies
# #     return []

# # # Extract date and season from URL
# # def extract_date_and_season_from_url(url):
# #     try:
# #         match = re.search(r'([A-Za-z]+)-(\d{1,2})-(\d{4})', url)
# #         if match:
# #             month, day, year = match.groups()
# #             date_obj = datetime.strptime(f"{day}-{month}-{year}", "%d-%B-%Y")
# #             date_str = date_obj.strftime("%d-%m-%Y")

# #             # Determine season: if month >= July, season starts this year; else previous year
# #             if date_obj.month >= 7:
# #                 season_start = date_obj.year
# #             else:
# #                 season_start = date_obj.year - 1
# #             season_end = season_start + 1
# #             season = f"{season_start}-{season_end}"

# #             return date_str, season
# #         else:
# #             return "01-01-2000", "2000-2001"
# #     except Exception as e:
# #         print(f"⚠️ Failed to parse date from URL '{url}': {e}")
# #         return "01-01-2000", "2000-2001"

# # # Save scraped data to JSON (only HomeVSaway)
# # def save_match_json(data, season, date, home_team, away_team):
# #     folder_path = os.path.join(OUTPUT_DIR, season, date)
# #     os.makedirs(folder_path, exist_ok=True)

# #     # Sanitize team names for filenames
# #     safe_home = home_team.replace("/", "_").replace(" ", "_")
# #     safe_away = away_team.replace("/", "_").replace(" ", "_")
# #     file_name = f"{safe_home}VS{safe_away}.json"
# #     file_path = os.path.join(folder_path, file_name)

# #     with open(file_path, 'w', encoding='utf-8') as f:
# #         json.dump(data, f, indent=4)

# #     print(f"💾 Saved data to {file_path}")

# # # Scrape a single match with proxy rotation
# # def scrape_match_stats(url, proxies):
# #     date, season = extract_date_and_season_from_url(url)

# #     for attempt in range(MAX_RETRIES):
# #         proxy = random.choice(proxies) if proxies else None
# #         try:
# #             headers = {
# #                 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
# #                 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
# #                 "Accept-Language": "en-US,en;q=0.9",
# #                 "Accept-Encoding": "gzip, deflate, br",
# #                 "Referer": "https://fbref.com/",
# #                 "Connection": "keep-alive",
# #             }
# #             print(f"🔄 Attempt {attempt+1}: Scraping {url} with proxy {proxy}")
# #             res = requests.get(url, proxies={"http": proxy, "https": proxy} if proxy else None,
# #                                timeout=20, headers=headers, verify=False)
# #             if res.status_code != 200:
# #                 print(f"⚠️ Bad status {res.status_code}, retrying...")
# #                 continue

# #             soup = BeautifulSoup(res.content, "html.parser")

# #             # --- Teams and formations ---
# #             team1_text = soup.find('div', id='a', class_="lineup").find_all('th')[0].get_text(strip=True)
# #             team2_text = soup.find('div', id='b', class_="lineup").find_all('th')[0].get_text(strip=True)
# #             team1_name, team1_formation = [x.strip() for x in team1_text.rsplit("(", 1)]
# #             team2_name, team2_formation = [x.strip() for x in team2_text.rsplit("(", 1)]
# #             team1_formation = team1_formation.strip(")")
# #             team2_formation = team2_formation.strip(")")

# #             # --- Helper to extract starting XI and bench ---
# #             def extract_lineup(div_id):
# #                 div = soup.find('div', id=div_id, class_='lineup')
# #                 rows = div.find_all('tr')
# #                 starting_11, bench = [], []
# #                 current_section = 'starting_11'
# #                 for row in rows:
# #                     th = row.find('th')
# #                     if th:
# #                         current_section = 'bench' if 'Bench' in th.text else 'starting_11'
# #                         continue
# #                     player_cell = row.find('a')
# #                     if player_cell:
# #                         player_name = player_cell.text.strip()
# #                         if current_section == 'starting_11':
# #                             starting_11.append(player_name)
# #                         else:
# #                             bench.append(player_name)
# #                 return starting_11, bench

# #             home_starting_11, home_bench = extract_lineup('a')
# #             away_starting_11, away_bench = extract_lineup('b')

# #             # --- Summary table ---
# #             summary_table = soup.select("table[id$='_summary']")
# #             summary_data_team1, summary_data_team2 = [], []

# #             def extract_summary(tbody):
# #                 data = []
# #                 rows = tbody.find_all('tr')
# #                 for row in rows:
# #                     player_info = {}
# #                     player_info['player'] = row.find('th', {'data-stat': 'player'}).get('csk', 'N/A')
# #                     for stat in row.find_all('td'):
# #                         player_info[stat['data-stat']] = stat.text if stat else 'N/A'
# #                     data.append(player_info)
# #                 return data

# #             if len(summary_table) == 2:
# #                 summary_data_team1 = extract_summary(summary_table[0].find('tbody'))
# #                 summary_data_team2 = extract_summary(summary_table[1].find('tbody'))

# #             # --- Combine into JSON ---
# #             match_data = {
# #                 'home_team': {
# #                     'name': team1_name,
# #                     'formation': team1_formation,
# #                     'starting_xi': home_starting_11,
# #                     'bench': home_bench,
# #                     'summary': summary_data_team1
# #                 },
# #                 'away_team': {
# #                     'name': team2_name,
# #                     'formation': team2_formation,
# #                     'starting_xi': away_starting_11,
# #                     'bench': away_bench,
# #                     'summary': summary_data_team2
# #                 },
# #                 'url': url,
# #                 'date': date,
# #                 'season': season
# #             }

# #             save_match_json(match_data, season, date, team1_name, team2_name)
# #             print(f"✅ Successfully scraped {url}")
# #             return True

# #         except Exception as e:
# #             print(f"❌ Attempt {attempt+1} failed for {url} with proxy {proxy}: {e}")
# #             time.sleep(1)
# #             continue

# #     print(f"🚫 Failed to scrape {url} after {MAX_RETRIES} attempts")
# #     return False

# # # Scrape all matches with threading
# # def scrape_all_matches(match_links, max_workers=10):
# #     proxies = load_proxies()
# #     with ThreadPoolExecutor(max_workers=max_workers) as executor:
# #         futures = [executor.submit(scrape_match_stats, url, proxies) for url in match_links]
# #         for future in as_completed(futures):
# #             future.result()


# # if __name__ == "__main__":
# #     if os.path.exists("match_links_sorted.txt"):
# #         with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
# #             links = [line.strip() for line in f if line.strip()]
# #         print(f"Starting scraping for {len(links)} matches...")
# #         scrape_all_matches(links)
# #         print("✅ Scraping completed.")





# import os
# import requests
# from bs4 import BeautifulSoup
# from concurrent.futures import ThreadPoolExecutor, as_completed
# from datetime import datetime
# import json
# import random
# import time
# import re
# import threading

# BASE_URL = "https://fbref.com"
# OUTPUT_DIR = "matches_data"
# VALID_PROXIES_FILE = "valid_proxies.txt"
# MAX_RETRIES = 20  # max retry attempts per URL
# VISITED_FILE = "visited_links.txt"
# LOCK = threading.Lock()  # for thread-safe file operations

# # Load proxies from file
# def load_proxies():
#     if os.path.exists(VALID_PROXIES_FILE):
#         with open(VALID_PROXIES_FILE, 'r') as f:
#             proxies = [p.strip() for p in f if p.strip()]
#         return proxies
#     return []

# # Extract date and season from URL
# def extract_date_and_season_from_url(url):
#     try:
#         match = re.search(r'([A-Za-z]+)-(\d{1,2})-(\d{4})', url)
#         if match:
#             month, day, year = match.groups()
#             date_obj = datetime.strptime(f"{day}-{month}-{year}", "%d-%B-%Y")
#             date_str = date_obj.strftime("%d-%m-%Y")
#             season_start = date_obj.year if date_obj.month >= 7 else date_obj.year - 1
#             season_end = season_start + 1
#             season = f"{season_start}-{season_end}"
#             return date_str, season
#         else:
#             return "01-01-2000", "2000-2001"
#     except Exception as e:
#         print(f"⚠️ Failed to parse date from URL '{url}': {e}")
#         return "01-01-2000", "2000-2001"

# # Save scraped data to JSON
# def save_match_json(data, season, date, home_team, away_team):
#     folder_path = os.path.join(OUTPUT_DIR, season, date)
#     os.makedirs(folder_path, exist_ok=True)
#     safe_home = home_team.replace("/", "_").replace(" ", "_")
#     safe_away = away_team.replace("/", "_").replace(" ", "_")
#     file_name = f"{safe_home}VS{safe_away}.json"
#     file_path = os.path.join(folder_path, file_name)
#     with open(file_path, 'w', encoding='utf-8') as f:
#         json.dump(data, f, indent=4)
#     print(f"💾 Saved data to {file_path}")

# # Update files after successful scrape
# def mark_visited(url):
#     with LOCK:
#         # Remove from match_links_sorted.txt
#         if os.path.exists("match_links_sorted.txt"):
#             with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
#                 remaining_links = [line.strip() for line in f if line.strip() and line.strip() != url]
#             with open("match_links_sorted.txt", "w", encoding="utf-8") as f:
#                 f.write("\n".join(remaining_links) + "\n")

#         # Append to visited_links.txt
#         with open(VISITED_FILE, "a+", encoding="utf-8") as f:
#             f.write(url + "\n")

# # Scrape a single match
# def scrape_match_stats(url, proxies):
#     date, season = extract_date_and_season_from_url(url)
#     for attempt in range(MAX_RETRIES):
#         proxy = random.choice(proxies) if proxies else None
#         try:
#             headers = {
#                 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
#                 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
#                 "Accept-Language": "en-US,en;q=0.9",
#                 "Accept-Encoding": "gzip, deflate, br",
#                 "Referer": "https://fbref.com/",
#                 "Connection": "keep-alive",
#             }
#             print(f"🔄 Attempt {attempt+1}: Scraping {url} with proxy {proxy}")
#             res = requests.get(url, proxies={"http": proxy, "https": proxy} if proxy else None,
#                                timeout=20, headers=headers, verify=False)
#             if res.status_code != 200:
#                 print(f"⚠️ Bad status {res.status_code}, retrying...")
#                 continue

#             soup = BeautifulSoup(res.content, "html.parser")
#             team1_text = soup.find('div', id='a', class_="lineup").find_all('th')[0].get_text(strip=True)
#             team2_text = soup.find('div', id='b', class_="lineup").find_all('th')[0].get_text(strip=True)
#             team1_name, team1_formation = [x.strip() for x in team1_text.rsplit("(", 1)]
#             team2_name, team2_formation = [x.strip() for x in team2_text.rsplit("(", 1)]
#             team1_formation = team1_formation.strip(")")
#             team2_formation = team2_formation.strip(")")

#             def extract_lineup(div_id):
#                 div = soup.find('div', id=div_id, class_='lineup')
#                 rows = div.find_all('tr')
#                 starting_11, bench = [], []
#                 current_section = 'starting_11'
#                 for row in rows:
#                     th = row.find('th')
#                     if th:
#                         current_section = 'bench' if 'Bench' in th.text else 'starting_11'
#                         continue
#                     player_cell = row.find('a')
#                     if player_cell:
#                         player_name = player_cell.text.strip()
#                         if current_section == 'starting_11':
#                             starting_11.append(player_name)
#                         else:
#                             bench.append(player_name)
#                 return starting_11, bench

#             home_starting_11, home_bench = extract_lineup('a')
#             away_starting_11, away_bench = extract_lineup('b')

#             summary_table = soup.select("table[id$='_summary']")
#             summary_data_team1, summary_data_team2 = [], []

#             def extract_summary(tbody):
#                 data = []
#                 rows = tbody.find_all('tr')
#                 for row in rows:
#                     player_info = {}
#                     player_info['player'] = row.find('th', {'data-stat': 'player'}).get('csk', 'N/A')
#                     for stat in row.find_all('td'):
#                         player_info[stat['data-stat']] = stat.text if stat else 'N/A'
#                     data.append(player_info)
#                 return data

#             if len(summary_table) == 2:
#                 summary_data_team1 = extract_summary(summary_table[0].find('tbody'))
#                 summary_data_team2 = extract_summary(summary_table[1].find('tbody'))

#             match_data = {
#                 'home_team': {
#                     'name': team1_name,
#                     'formation': team1_formation,
#                     'starting_xi': home_starting_11,
#                     'bench': home_bench,
#                     'summary': summary_data_team1
#                 },
#                 'away_team': {
#                     'name': team2_name,
#                     'formation': team2_formation,
#                     'starting_xi': away_starting_11,
#                     'bench': away_bench,
#                     'summary': summary_data_team2
#                 },
#                 'url': url,
#                 'date': date,
#                 'season': season
#             }

#             save_match_json(match_data, season, date, team1_name, team2_name)
#             mark_visited(url)  # mark URL as visited
#             print(f"✅ Successfully scraped {url}")
#             return True

#         except Exception as e:
#             print(f"❌ Attempt {attempt+1} failed for {url} with proxy {proxy}: {e}")
#             time.sleep(1)
#             continue

#     print(f"🚫 Failed to scrape {url} after {MAX_RETRIES} attempts")
#     return False

# # Scrape all matches with threading
# def scrape_all_matches(match_links, max_workers=10):
#     proxies = load_proxies()
#     with ThreadPoolExecutor(max_workers=max_workers) as executor:
#         futures = [executor.submit(scrape_match_stats, url, proxies) for url in match_links]
#         for future in as_completed(futures):
#             future.result()


# if __name__ == "__main__":
#     if os.path.exists("match_links_sorted.txt"):
#         with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
#             links = [line.strip() for line in f if line.strip()]
#         print(f"Starting scraping for {len(links)} matches...")
#         scrape_all_matches(links)
#         print("✅ Scraping completed.")



import os
import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import json
import random
import time
import re
import threading
import warnings
from requests.packages.urllib3.exceptions import InsecureRequestWarning

# Suppress SSL warnings
warnings.simplefilter('ignore', InsecureRequestWarning)

BASE_URL = "https://fbref.com"
OUTPUT_DIR = "matches_data"
VALID_PROXIES_FILE = "valid_proxies.txt"
MAX_RETRIES = 20
VISITED_FILE = "visited_links.txt"
LOCK = threading.Lock()

# Load proxies
def load_proxies():
    if os.path.exists(VALID_PROXIES_FILE):
        with open(VALID_PROXIES_FILE, 'r') as f:
            proxies = [p.strip() for p in f if p.strip()]
        return proxies
    return []

# Extract date + season
def extract_date_and_season_from_url(url):
    try:
        match = re.search(r'([A-Za-z]+)-(\d{1,2})-(\d{4})', url)
        if match:
            month, day, year = match.groups()
            date_obj = datetime.strptime(f"{day}-{month}-{year}", "%d-%B-%Y")
            date_str = date_obj.strftime("%d-%m-%Y")
            season_start = date_obj.year if date_obj.month >= 7 else date_obj.year - 1
            season_end = season_start + 1
            return date_str, f"{season_start}-{season_end}"
    except Exception as e:
        print(f"⚠️ Failed to parse date from URL '{url}': {e}")
    return "01-01-2000", "2000-2001"

# Save JSON
def save_match_json(data, season, date, home_team, away_team):
    folder_path = os.path.join(OUTPUT_DIR, season, date)
    os.makedirs(folder_path, exist_ok=True)
    safe_home = home_team.replace("/", "_").replace(" ", "_")
    safe_away = away_team.replace("/", "_").replace(" ", "_")
    file_name = f"{safe_home}VS{safe_away}.json"
    file_path = os.path.join(folder_path, file_name)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    print(f"💾 Saved data to {file_path}")

# Mark visited
def mark_visited(url):
    with LOCK:
        # Remove from links file
        if os.path.exists("match_links_sorted.txt"):
            with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
                remaining = [line.strip() for line in f if line.strip() and line.strip() != url]
            with open("match_links_sorted.txt", "w", encoding="utf-8") as f:
                f.write("\n".join(remaining) + "\n")
        # Append to visited
        with open(VISITED_FILE, "a+", encoding="utf-8") as f:
            f.write(url + "\n")

# Scrape match
def scrape_match_stats(url, proxies):
    date, season = extract_date_and_season_from_url(url)
    for attempt in range(MAX_RETRIES):
        proxy = random.choice(proxies) if proxies else None
        # proxy = "scraperapi:d7d7efb72b8be9ab787251454207ee1b@proxy-server.scraperapi.com:8001"
        
        
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
            }
            print(f"🔄 Attempt {attempt+1}: Scraping {url} with proxy {proxy}")
            res = requests.get(
                url,
                proxies={"http": proxy, "https": proxy} if proxy else None,
                timeout=20,
                headers=headers,
                verify=False
            )
            if res.status_code != 200:
                print(f"⚠️ Bad status {res.status_code}, retrying...")
                continue

            soup = BeautifulSoup(res.content, "html.parser")

            # Teams & formations
            try:
                team1_text = soup.find('div', id='a', class_="lineup").find_all('th')[0].get_text(strip=True)
                team2_text = soup.find('div', id='b', class_="lineup").find_all('th')[0].get_text(strip=True)
                team1_name, team1_formation = [x.strip() for x in team1_text.rsplit("(", 1)]
                team2_name, team2_formation = [x.strip() for x in team2_text.rsplit("(", 1)]
                team1_formation = team1_formation.strip(")")
                team2_formation = team2_formation.strip(")")
            except Exception:
                print(f"⚠️ Could not parse teams for {url}")
                return False

            # Extract lineup
            def extract_lineup(div_id):
                div = soup.find('div', id=div_id, class_='lineup')
                if not div:
                    return [], []
                rows = div.find_all('tr')
                starting_11, bench, current = [], [], 'starting_11'
                for row in rows:
                    th = row.find('th')
                    if th:
                        current = 'bench' if 'Bench' in th.text else 'starting_11'
                        continue
                    a = row.find('a')
                    if a:
                        (starting_11 if current == 'starting_11' else bench).append(a.text.strip())
                return starting_11, bench

            home_starting_11, home_bench = extract_lineup('a')
            away_starting_11, away_bench = extract_lineup('b')

            # Player summary
            summary_data_team1, summary_data_team2 = [], []
            tables = soup.select("table[id$='_summary']")

            def extract_summary(tbl):
                data = []
                for row in tbl.find_all('tr'):
                    player_info = {}
                    try:
                        player_info['player'] = row.find('th', {'data-stat': 'player'}).get('csk', 'N/A')
                        for td in row.find_all('td'):
                            player_info[td['data-stat']] = td.text or 'N/A'
                        data.append(player_info)
                    except Exception:
                        continue
                return data

            if len(tables) == 2:
                summary_data_team1 = extract_summary(tables[0].find('tbody'))
                summary_data_team2 = extract_summary(tables[1].find('tbody'))

            # Final JSON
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
            return True

        except Exception as e:
            print(f"❌ Attempt {attempt+1} failed for {url} with proxy {proxy}: {e}")
            time.sleep(1)

    print(f"🚫 Failed to scrape {url} after {MAX_RETRIES} attempts")
    return False

# Run all matches
def scrape_all_matches(match_links, max_workers=10):
    proxies = load_proxies()
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(scrape_match_stats, url, proxies) for url in match_links]
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print(f"⚠️ Thread error: {e}")

if __name__ == "__main__":
    if os.path.exists("match_links_sorted.txt"):
        with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
            links = [line.strip() for line in f if line.strip()]
        print(f"🚀 Starting scraping for {len(links)} matches...")
        scrape_all_matches(links)
        print("✅ Scraping completed.")
