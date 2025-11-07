import os
import csv
import requests as req
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
from main import get_pl_teams_stats_page_year_base_url
import random
import time

# Get team links for a season
def get_pl_team_stat_page_link(start_year, end_year):
    with open("valid_proxies.txt", 'r') as f:
        proxies = [p.strip() for p in f if p.strip()]

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept-Language": "en-US,en;q=0.9",
    }

    stats_page_urls = get_pl_teams_stats_page_year_base_url(start_year, end_year)
    all_team_links = []

    for stats_url in stats_page_urls:
        for attempt in range(len(proxies)):
            proxy = random.choice(proxies)
            print(f"🌐 Trying proxy {proxy} for URL: {stats_url}")
            try:
                res = req.get(stats_url, proxies={"http": proxy, "https": proxy}, headers=headers, timeout=10, verify=False)
                if res.status_code != 200:
                    continue

                soup = BeautifulSoup(res.content, 'html.parser')
                year = stats_url.split('/')[6]
                st_year, ed_year = year.split('-')
                main_div_id = f'switcher_results{st_year}-{ed_year}91'

                main_div = soup.find('div', id=main_div_id)
                if not main_div:
                    break

                tbody = main_div.find('tbody')
                tr = tbody.find_all('tr')

                for row in tr:
                    td = row.find('td', attrs={'data-stat': 'team'})
                    a = td.find('a') if td else None
                    if a and a.get('href'):
                        all_team_links.append(a['href'])
                break
            except Exception as e:
                print(f"❌ Proxy failed: {e}")
                continue

    return all_team_links


def get_pl_teams_individual_stats_page_year_base_url(start_year, end_year):
    base_url = 'https://fbref.com'
    relative_urls = get_pl_team_stat_page_link(start_year, end_year)
    return [f"{base_url}{link}" for link in relative_urls]


def scrape_team_page(url, proxies, headers, ssn, max_retries=20):
    for attempt in range(max_retries):
        proxy = random.choice(proxies)
        try:
            print(f"🔄 Attempt {attempt+1}: Scraping {url} with proxy {proxy}")
            res = req.get(url, proxies={"http": proxy, "https": proxy}, headers=headers, timeout=10, verify=False)

            if res.status_code != 200:
                continue

            soup = BeautifulSoup(res.content, 'html.parser')
            table = soup.find('table', id='stats_standard_9')
            if not table:
                print(f"⚠️ No stats table found for {url}")
                return

            tbody = table.find('tbody')
            tr = tbody.find_all('tr')
            player_data = []

            for row in tr:
                try:
                    player_name = row.find('th', {'data-stat': 'player'})['csk']
                    position = row.find('td', {'data-stat': 'position'}).text
                    age = row.find('td', {'data-stat': 'age'}).text
                    matches_played = row.find('td', {'data-stat': 'games'}).text
                    matches_started = row.find('td', {'data-stat': 'games_starts'}).text
                    mins_played = row.find('td', {'data-stat': 'minutes'}).text
                    goals = row.find('td', {'data-stat': 'goals'}).text
                    assists = row.find('td', {'data-stat': 'assists'}).text
                    goals_assists = row.find('td', {'data-stat': 'goals_assists'}).text
                    non_penalty_goals = row.find('td', {'data-stat': 'goals_pens'}).text
                    pens_made = row.find('td', {'data-stat': 'pens_made'}).text
                    pens_att = row.find('td', {'data-stat': 'pens_att'}).text
                    goals_per90 = row.find('td', {'data-stat': 'goals_per90'}).text
                    assists_per90 = row.find('td', {'data-stat': 'assists_per90'}).text
                    goals_assists_per90 = row.find('td', {'data-stat': 'goals_assists_per90'}).text
                    np_goals_per90 = row.find('td', {'data-stat': 'goals_pens_per90'}).text
                    np_goals_assists_per90 = row.find('td', {'data-stat': 'goals_assists_pens_per90'}).text

                    player_data.append([
                        player_name, position, age, matches_played, matches_started,
                        mins_played, goals, assists, goals_assists, non_penalty_goals,
                        pens_made, pens_att, goals_per90, assists_per90,
                        goals_assists_per90, np_goals_per90, np_goals_assists_per90
                    ])
                except Exception:
                    continue

            team_name = url.rstrip('/').split('/')[-1]
            folder_path = os.path.join('data', ssn, team_name)
            os.makedirs(folder_path, exist_ok=True)

            csv_path = os.path.join(folder_path, 'players_data.csv')
            with open(csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'Player_Name', 'Position', 'Age', 'Matches_Played', 'Starts',
                    'Min_Played', 'Goals_Scored', 'Assists', 'Goals/Assists',
                    'NonPenalty_Goals', 'Penalty_Kicks_Made', 'Penalty_Kicks_Attempted',
                    'Goals_Per90', 'Assists_Per90', 'Goals/Assists_per90',
                    'NonPenaltyGoals_Per90', 'NonPenaltyGoals/Assists_Per90'
                ])
                writer.writerows(player_data)

            print(f"✅ Saved player stats for {team_name} - {ssn}")
            return

        except Exception as e:
            print(f"❌ Attempt {attempt+1} failed: {e}")
            continue

    print(f"🚫 Failed to fetch {url} after {max_retries} attempts")


def get_player_data_season(start_year, end_year):
    with open("valid_proxies.txt", 'r') as f:
        proxies = [p.strip() for p in f if p.strip()]

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept-Language": "en-US,en;q=0.9",
    }

    team_urls = get_pl_teams_individual_stats_page_year_base_url(start_year, end_year)
    ssn = f'{start_year}-{end_year}'

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = []
        for url in team_urls:
            futures.append(executor.submit(scrape_team_page, url, proxies, headers, ssn))

        for future in as_completed(futures):
            future.result()


def get_player_data_range(start_year, end_year):
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = []
        for yr in range(int(start_year), int(end_year)):
            futures.append(executor.submit(get_player_data_season, yr, yr + 1))

        for future in as_completed(futures):
            future.result()


# MAIN CALL
if __name__ == "__main__":
    get_player_data_range(start_year='2024', end_year='2025')

