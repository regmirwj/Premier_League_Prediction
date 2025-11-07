import requests as req
import json
import re
import math
from bs4 import BeautifulSoup
import pandas as pd
import math
import time
import random
import queue
import os
import certifi



def base_url_pl_teams():
    base_url = 'https://fbref.com/en/comps/9/'
    return base_url


def generate_pl_seasons(start_year, end_year):
    seasons = []
    for year in range(int(start_year), int(end_year)):
        season = f"{year}-{str(year + 1)}"
        seasons.append(season)
    return seasons


def get_pl_teams_stats_page_year_base_url(start_year, end_year):
    base_url = base_url_pl_teams()
    # season = generate_pl_seasons(2024, 2025)
    season = generate_pl_seasons(start_year, end_year)

    pl_teams_by_year_base_url_arr = []
    for i in season:
        pl_teams_by_year_base_url = f'{base_url}{i}/{i}-Premier-League-Stats'
        pl_teams_by_year_base_url_arr.append(pl_teams_by_year_base_url)
    return pl_teams_by_year_base_url_arr



# def get_pl_teams():
#     with open("valid_proxies.txt", 'r') as f:
#         proxies = f.read().split('\n')

#         # for i in range(len(proxies)):
#         #     proxy_res = req.get("http://ipinfo.io/json", proxies={
#         #         "http": proxies[i],
#         #         "https": proxies[i]
#         #     })

#     # for i in range(len(proxies)):
#     # print(proxies)
#     start_year = '2024'
#     end_year = '2025'
#     headers = {
#         "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
#         "Accept-Language": "en-US,en;q=0.9",
#         "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
#     }
#     stats_page_url = get_pl_teams_stats_page_year_base_url(start_year, end_year)
#     for i in range(len(stats_page_url)):
#         getting_year = stats_page_url[i].split('/')[6]
#         st_year = getting_year.split('-')[0]
#         ed_year = getting_year.split('-')[1]
#         main_div_id = f'switcher_results{st_year}-{ed_year}91'
#         # try: 
#         print(f"using the proxy: {proxies[i]}")


#         print(f'scraping {stats_page_url[0]}')
#         res = req.get(stats_page_url[i], proxies={
#             "http":proxies[i],
#             "https":proxies[i]
#         }, headers=headers, verify=False)
#         soup = BeautifulSoup(res.content, 'html.parser')
        

#         main_div = soup.find('div', attrs={'id': main_div_id})
#         tbody = main_div.find('tbody')
#         tr = tbody.find_all('tr')


#         overall_team_stats = ''
#         overall_team_stats += 'Team,Games_played,Wins,Ties,Losses,Goals_scored,Goals_Conceded,Goal_Difference,Total_Points\n'

#         # overall team stats
#         for i in tr:
#             team_td = i.find_all('td', attrs={'data-stat':'team'})
#             for j in team_td:
#                 team_name = j.find('a').text
            
#             games_td = i.find('td', attrs={'data-stat':'games'}).text
#             games_won = i.find('td', attrs={'data-stat':'wins'}).text
#             games_ties = i.find('td', attrs={'data-stat':'ties'}).text
#             games_losses = i.find('td', attrs={'data-stat':'losses'}).text
#             goals_scored = i.find('td', attrs={'data-stat':'goals_for'}).text
#             goals_conceded = i.find('td', attrs={'data-stat':'goals_against'}).text
#             goals_diff = i.find('td', attrs={'data-stat':'goal_diff'}).text
#             ttl_points = i.find('td', attrs={'data-stat':'points'}).text






#             overall_team_stats += f'{team_name},{games_td},{games_won},{games_ties},{games_losses},{goals_scored},{goals_conceded},{goals_diff},{ttl_points}\n'
        
        
        
#         # pth = f'../overall_results_sbs/{st_year}-{ed_year}'
#         # with open(pth, 'a+') as f:
#         #     f.write(overall_team_stats)


#         folder_path = f'overall_results_sbs'
#         os.makedirs(folder_path, exist_ok=True)

#         file_path = os.path.join(folder_path, f'{st_year}-{ed_year}.csv')
#         with open(file_path, 'a+') as f:
#             f.write(overall_team_stats)
    
#     time.sleep(3)




def get_pl_teams():
    with open("valid_proxies.txt", 'r') as f:
        proxy_list = f.read().splitlines()

    start_year = '2024'
    end_year = '2025'
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
    }

    stats_page_urls = get_pl_teams_stats_page_year_base_url(start_year, end_year)

    for url in stats_page_urls:
        success = False
        print(f"\nScraping: {url}")
        for proxy in proxy_list:
            try:
                print(f"Trying proxy: {proxy}")
                res = req.get(url, proxies={"http": proxy, "https": proxy}, headers=headers, timeout=10, verify=False)
                if res.status_code == 200:
                    soup = BeautifulSoup(res.content, 'html.parser')

                    getting_year = url.split('/')[6]
                    st_year = getting_year.split('-')[0]
                    ed_year = getting_year.split('-')[1]
                    main_div_id = f'switcher_results{st_year}-{ed_year}91'

                    main_div = soup.find('div', attrs={'id': main_div_id})
                    tbody = main_div.find('tbody')
                    tr = tbody.find_all('tr')

                    overall_team_stats = 'Team,Games_played,Wins,Ties,Losses,Goals_scored,Goals_Conceded,Goal_Difference,Total_Points\n'

                    for row in tr:
                        team_td = row.find_all('td', attrs={'data-stat': 'team'})
                        for j in team_td:
                            team_name = j.find('a').text

                        games_td = row.find('td', attrs={'data-stat': 'games'}).text
                        games_won = row.find('td', attrs={'data-stat': 'wins'}).text
                        games_ties = row.find('td', attrs={'data-stat': 'ties'}).text
                        games_losses = row.find('td', attrs={'data-stat': 'losses'}).text
                        goals_scored = row.find('td', attrs={'data-stat': 'goals_for'}).text
                        goals_conceded = row.find('td', attrs={'data-stat': 'goals_against'}).text
                        goals_diff = row.find('td', attrs={'data-stat': 'goal_diff'}).text
                        ttl_points = row.find('td', attrs={'data-stat': 'points'}).text

                        overall_team_stats += f'{team_name},{games_td},{games_won},{games_ties},{games_losses},{goals_scored},{goals_conceded},{goals_diff},{ttl_points}\n'

                    folder_path = 'overall_results_sbs'
                    os.makedirs(folder_path, exist_ok=True)

                    file_path = os.path.join(folder_path, f'{st_year}-{ed_year}.csv')
                    with open(file_path, 'a+') as f:
                        f.write(overall_team_stats)

                    print(f"[✔] Successfully scraped and saved: {st_year}-{ed_year}")
                    success = True
                    break  # Move to the next URL
                else:
                    print(f"[✘] Status code {res.status_code} with proxy: {proxy}")
            except Exception as e:
                print(f"[!] Error with proxy {proxy}: {e}")
        
        if not success:
            print(f"[✘] Failed to scrape {url} using all proxies.")
        
        time.sleep(3)





get_pl_teams()

