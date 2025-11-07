# # import threading
# # import queue
# # import requests

# # q = queue.Queue()
# # valid_proxies = []

# # with open("proxy_list.txt", 'r') as f:
# #     proxies = f.read().split('\n')
# #     for p in proxies:
# #         q.put(p)

# # def check_proxies():
# #     global q
# #     while not q.empty():
# #         proxy = q.get()
# #         try:
# #             res = requests.get("http://ipinfo.io/json", proxies={
# #                 "http": proxy,
# #                 "https": proxy
# #             })
# #         except: 
# #             continue

# #         if res.status_code == 200:
# #             with open("valid_proxies.txt", 'a+') as f:
# #                 f.write(proxy+ '\n')


# # for _ in range(10):
# #     threading.Thread(target=check_proxies).start()


# import threading
# import queue
# import requests

# q = queue.Queue()

# with open("proxy_list.txt", 'r') as f:
#     proxies = f.read().splitlines()  # safer than split('\n')
#     for p in proxies:
#         if p.strip():
#             q.put(p.strip())

# def check_proxies():
#     global q
#     while not q.empty():
#         proxy = q.get()
#         try:
#             res = requests.get(
#                 "http://ipinfo.io/json",
#                 proxies={"http": proxy, "https": proxy},
#                 timeout=5   # prevent hanging
#             )
#             if res.status_code == 200:
#                 with open("valid_proxies.txt", 'a+') as f:
#                     f.write(proxy + '\n')
#         except Exception:
#             pass
#         finally:
#             q.task_done()

# # Create 10 threads
# threads = []
# for _ in range(10):
#     t = threading.Thread(target=check_proxies)
#     t.start()
#     threads.append(t)

# # Wait for all threads to finish
# for t in threads:
#     t.join()

# print("Proxy checking finished ✅")





import os
import asyncio
import aiohttp
from aiohttp import ClientTimeout, ClientConnectorError, ServerDisconnectedError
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
MAX_RETRIES = 8
LOCK = threading.Lock()  # thread-safe file operations

# --- Load proxies ---
def load_proxies():
    if os.path.exists(VALID_PROXIES_FILE):
        with open(VALID_PROXIES_FILE, 'r') as f:
            return [p.strip() for p in f if p.strip()]
    return []

# --- Format proxy for aiohttp ---
def format_proxy(proxy):
    ip, port = proxy.split(":")
    port = int(port)
    # If the proxy port is 443 or 8443, treat as HTTPS; otherwise HTTP
    if port in [443, 8443]:
        return f"https://{proxy}"
    else:
        return f"http://{proxy}"

# --- Validate a proxy ---
async def validate_proxy(session, proxy):
    try:
        proxy_url = format_proxy(proxy)
        async with session.get("https://httpbin.org/ip", proxy=proxy_url, timeout=10) as res:
            if res.status == 200:
                print(f"✅ Proxy {proxy} works")
                return proxy
    except Exception:
        pass
    print(f"❌ Proxy {proxy} is dead")
    return None

async def filter_proxies(proxies):
    async with aiohttp.ClientSession() as session:
        tasks = [validate_proxy(session, p) for p in proxies]
        results = await asyncio.gather(*tasks)
    return [p for p in results if p]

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

# --- Mark URL as visited ---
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

# --- Scrape a single match ---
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
                if res.status == 200:
                    content = await res.text()
                else:
                    # Don't retry on server-side errors
                    print(f"🚫 {url} returned status {res.status} (proxy={proxy}), skipping.")
                    return False

            # --- parse HTML ---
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
            print(f"✅ Successfully scraped {url} (proxy={proxy})")
            return True

        except (asyncio.TimeoutError, ClientConnectorError, ServerDisconnectedError) as e:
            print(f"❌ Attempt {attempt+1} failed for {url} with proxy {proxy}: {e}")
            # remove bad proxy
            if proxy in proxies:
                proxies.remove(proxy)
                print(f"🚫 Removed bad proxy {proxy}, {len(proxies)} left")
            await asyncio.sleep(1)
            continue

        except Exception as e:
            print(f"🚨 Unexpected error {e} for {url}, not retrying.")
            return False

    print(f"❌ Exhausted retries for {url}")
    return False

# --- Scrape all matches ---
async def scrape_all_matches(match_links):
    proxies = load_proxies()
    print(f"🔎 Validating {len(proxies)} proxies...")
    proxies = await filter_proxies(proxies)
    print(f"✅ {len(proxies)} working proxies")

    async with aiohttp.ClientSession() as session:
        tasks = [scrape_match_stats(session, url, proxies) for url in match_links]
        await asyncio.gather(*tasks)

# --- Main ---
if __name__ == "__main__":
    if os.path.exists("match_links_sorted.txt"):
        with open("match_links_sorted.txt", "r", encoding="utf-8") as f:
            links = [line.strip() for line in f if line.strip()]
        print(f"Starting scraping for {len(links)} matches...")
        asyncio.run(scrape_all_matches(links))
        print("✅ Scraping completed.")

