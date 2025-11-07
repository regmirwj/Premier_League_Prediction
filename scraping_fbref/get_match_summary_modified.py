# import os
# import asyncio
# import aiohttp
# from aiohttp import ClientTimeout
# from bs4 import BeautifulSoup
# from datetime import datetime
# import json
# import random
# import re
# import threading
# import ssl
# import certifi

# BASE_URL = "https://fbref.com"
# OUTPUT_DIR = "matches_data"
# VALID_PROXIES_FILE = "valid_proxies.txt"
# VISITED_FILE = "visited_links.txt"
# MAX_RETRIES = 20
# LOCK = threading.Lock()  # thread-safe file operations

# # --- Load proxies ---
# def load_proxies():
#     if os.path.exists(VALID_PROXIES_FILE):
#         with open(VALID_PROXIES_FILE, 'r') as f:
#             proxies = [p.strip() for p in f if p.strip()]
#         # filter out SOCKS proxies for now (ports 1080, 16000, etc.)
#         # proxies = [p for p in proxies if int(p.split(":")[1]) not in (1080, 16000, 5031)]
#         return proxies
#     return []

# # --- Format proxy for aiohttp ---
# def format_proxy(proxy):
#     ip, port = proxy.split(":")
#     port = int(port)
#     # If the proxy port is 443 or 8443, treat as HTTPS; otherwise HTTP
#     if port in [443, 8443]:
#         return f"https://{proxy}"
#     else:
#         return f"http://{proxy}"

# # --- Extract date and season ---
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

# # --- Save JSON ---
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

# # --- Mark URL as visited ---
# def mark_visited(url):
#     with LOCK:
#         if os.path.exists("match_links_sorted.txt"):
#             with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
#                 remaining_links = [line.strip() for line in f if line.strip() and line.strip() != url]
#             with open("match_links_sorted.txt", "w", encoding="utf-8") as f:
#                 f.write("\n".join(remaining_links) + "\n")

#         with open(VISITED_FILE, "a+", encoding="utf-8") as f:
#             f.write(url + "\n")

# # --- Extract lineup ---
# def extract_lineup(div):
#     rows = div.find_all('tr')
#     starting_11, bench = [], []
#     current_section = 'starting_11'
#     for row in rows:
#         th = row.find('th')
#         if th:
#             current_section = 'bench' if 'Bench' in th.text else 'starting_11'
#             continue
#         player_cell = row.find('a')
#         if player_cell:
#             player_name = player_cell.text.strip()
#             if current_section == 'starting_11':
#                 starting_11.append(player_name)
#             else:
#                 bench.append(player_name)
#     return starting_11, bench

# # --- Extract summary ---
# def extract_summary(tbody):
#     data = []
#     rows = tbody.find_all('tr')
#     for row in rows:
#         player_info = {}
#         player_info['player'] = row.find('th', {'data-stat': 'player'}).get('csk', 'N/A')
#         for stat in row.find_all('td'):
#             player_info[stat['data-stat']] = stat.text if stat else 'N/A'
#         data.append(player_info)
#     return data

# # --- Scrape a single match ---
# async def scrape_match_stats(session, url, proxies):
#     date, season = extract_date_and_season_from_url(url)
#     for attempt in range(MAX_RETRIES):
#         proxy = random.choice(proxies) if proxies else None
#         proxy_url = format_proxy(proxy) if proxy else None
#         headers = {
#             "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:141.0) Gecko/20100101 Firefox/141.0",
#             "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
#             "Accept-Language": "en-US,en;q=0.9",
#             "Referer": "https://fbref.com/en/",
#             "Connection": "keep-alive",
#         }

#         try:
#             timeout = ClientTimeout(total=30)
#             ssl_context = ssl.create_default_context(cafile=certifi.where())
#             # async with session.get(url, headers=headers, proxy=proxy_url, ssl=ssl_context, timeout=timeout) as res:

#             async with session.get(url, headers=headers, proxy=proxy_url,  timeout=timeout) as res:
#                 if res.status != 200:
#                     print(f"⚠️ Bad status {res.status} for {url}, retrying...")
#                     continue
#                 content = await res.text()

#             soup = BeautifulSoup(content, "html.parser")

#             team1_text = soup.find('div', id='a', class_="lineup").find_all('th')[0].get_text(strip=True)
#             team2_text = soup.find('div', id='b', class_="lineup").find_all('th')[0].get_text(strip=True)
#             team1_name, team1_formation = [x.strip() for x in team1_text.rsplit("(", 1)]
#             team2_name, team2_formation = [x.strip() for x in team2_text.rsplit("(", 1)]
#             team1_formation = team1_formation.strip(")")
#             team2_formation = team2_formation.strip(")")

#             home_starting_11, home_bench = extract_lineup(soup.find('div', id='a', class_='lineup'))
#             away_starting_11, away_bench = extract_lineup(soup.find('div', id='b', class_='lineup'))

#             summary_table = soup.select("table[id$='_summary']")
#             summary_data_team1, summary_data_team2 = [], []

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
#             mark_visited(url)
#             print(f"✅ Successfully scraped {url}")
#             return True

#         except Exception as e:
#             print(f"❌ Attempt {attempt+1} failed for {url} with proxy {proxy}: {e}")
#             await asyncio.sleep(1)
#             continue

#     print(f"🚫 Failed to scrape {url} after {MAX_RETRIES} attempts")
#     return False

# # --- Scrape all matches ---
# async def scrape_all_matches(match_links):
#     proxies = load_proxies()
#     async with aiohttp.ClientSession() as session:
#         tasks = [scrape_match_stats(session, url, proxies) for url in match_links]
#         await asyncio.gather(*tasks)

# # --- Main ---
# if __name__ == "__main__":
#     if os.path.exists("match_links_sorted.txt"):
#         with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
#             links = [line.strip() for line in f if line.strip()]
#         print(f"Starting scraping for {len(links)} matches...")
#         asyncio.run(scrape_all_matches(links))
#         print("✅ Scraping completed.")





import os
import asyncio
import aiohttp
from aiohttp import ClientTimeout
from bs4 import BeautifulSoup
from datetime import datetime
import json
import random
import re
import threading
import ssl
import certifi

BASE_URL = "https://fbref.com"
OUTPUT_DIR = "matches_data"
VALID_PROXIES_FILE = "valid_proxies.txt"
VISITED_FILE = "visited_links.txt"
MAX_RETRIES = 5      # retries per URL
BATCH_SIZE = 50      # number of URLs per batch
WORKERS = 5          # concurrent requests per batch
LOCK = threading.Lock()

# --- Load valid proxies ---
def load_proxies():
    if os.path.exists(VALID_PROXIES_FILE):
        with open(VALID_PROXIES_FILE, 'r') as f:
            proxies = [p.strip() for p in f if p.strip()]
        return proxies
    return []

def format_proxy(proxy):
    ip, port = proxy.split(":")
    port = int(port)
    if port in [443, 8443]:
        return f"https://{proxy}"
    return f"http://{proxy}"

# --- Extract date & season ---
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

# --- Save JSON ---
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

# --- Mark URL visited ---
def mark_visited(url):
    with LOCK:
        if os.path.exists("match_links_sorted.txt"):
            with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
                remaining_links = [line.strip() for line in f if line.strip() and line.strip() != url]
            with open("match_links_sorted.txt", "w", encoding="utf-8") as f:
                f.write("\n".join(remaining_links) + "\n")
        with open(VISITED_FILE, "a+", encoding="utf-8") as f:
            f.write(url + "\n")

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

# --- Scrape single match ---
async def scrape_match_stats(session, url, proxies):
    date, season = extract_date_and_season_from_url(url)
    for attempt in range(MAX_RETRIES):
        proxy = random.choice(proxies) if proxies else None
        proxy_url = format_proxy(proxy) if proxy else None
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:141.0) Gecko/20100101 Firefox/141.0",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://fbref.com/en/",
            "Connection": "keep-alive",
        }

        try:
            timeout = ClientTimeout(total=30)
            ssl_context = ssl.create_default_context(cafile=certifi.where())
            async with session.get(url, headers=headers, proxy=proxy_url, ssl=ssl_context, timeout=timeout) as res:
                if res.status != 200:
                    print(f"⚠️ Bad status {res.status} for {url} (proxy {proxy})")
                    continue
                content = await res.text()

            soup = BeautifulSoup(content, "html.parser")
            team1_text = soup.find('div', id='a', class_="lineup").find_all('th')[0].get_text(strip=True)
            team2_text = soup.find('div', id='b', class_="lineup").find_all('th')[0].get_text(strip=True)
            team1_name, team1_formation = [x.strip() for x in team1_text.rsplit("(", 1)]
            team2_name, team2_formation = [x.strip() for x in team2_text.rsplit("(", 1)]
            team1_formation = team1_formation.strip(")")
            team2_formation = team2_formation.strip(")")

            home_starting_11, home_bench = extract_lineup(soup.find('div', id='a', class_='lineup'))
            away_starting_11, away_bench = extract_lineup(soup.find('div', id='b', class_='lineup'))

            summary_table = soup.select("table[id$='_summary']")
            summary_data_team1, summary_data_team2 = [], []
            if len(summary_table) == 2:
                summary_data_team1 = extract_summary(summary_table[0].find('tbody'))
                summary_data_team2 = extract_summary(summary_table[1].find('tbody'))

            match_data = {
                'home_team': {'name': team1_name, 'formation': team1_formation, 'starting_xi': home_starting_11, 'bench': home_bench, 'summary': summary_data_team1},
                'away_team': {'name': team2_name, 'formation': team2_formation, 'starting_xi': away_starting_11, 'bench': away_bench, 'summary': summary_data_team2},
                'url': url, 'date': date, 'season': season
            }

            save_match_json(match_data, season, date, team1_name, team2_name)
            mark_visited(url)
            print(f"✅ Successfully scraped {url}")
            return True

        except Exception as e:
            print(f"❌ Attempt {attempt+1} failed for {url} with proxy {proxy}: {e}")
            await asyncio.sleep(random.uniform(1, 3))
            continue

    print(f"🚫 Failed to scrape {url} after {MAX_RETRIES} attempts")
    return False

# --- Scrape a batch of URLs ---
async def scrape_batch(session, urls, proxies):
    tasks = [scrape_match_stats(session, url, proxies) for url in urls]
    await asyncio.gather(*tasks)

# --- Main ---
async def main():
    if not os.path.exists("match_links_sorted.txt"):
        print("❌ match_links_sorted.txt not found")
        return

    with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip()]

    proxies = load_proxies()
    if not proxies:
        print("❌ No valid proxies found in valid_proxies.txt")
        return

    async with aiohttp.ClientSession() as session:
        for i in range(0, len(urls), BATCH_SIZE):
            batch = urls[i:i+BATCH_SIZE]
            print(f"\n🚀 Starting batch {i//BATCH_SIZE + 1} ({len(batch)} URLs)...")
            await scrape_batch(session, batch, proxies)
            print(f"✅ Finished batch {i//BATCH_SIZE + 1}")
            await asyncio.sleep(random.uniform(3, 6))  # cooldown between batches

if __name__ == "__main__":
    asyncio.run(main())
