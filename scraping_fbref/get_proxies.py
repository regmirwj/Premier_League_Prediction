from bs4 import BeautifulSoup
import requests

def get_free_proxies():
    url = 'https://free-proxy-list.net/'
    soup = BeautifulSoup(requests.get(url).content, 'html.parser')
    proxies = []

    for row in soup.select('table tbody tr'):
        cols = row.find_all('td')
        ip = cols[0].text.strip()
        port = cols[1].text.strip()
        https = cols[6].text.strip()
        if https == 'yes':
            proxies.append(f"https://{ip}:{port}")
    return proxies


a = get_free_proxies()
print(a)