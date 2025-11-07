from datetime import datetime

with open("unique_match_links.txt", "r", encoding="utf-8") as f:
    links = [line.strip() for line in f if line.strip()]

def extract_date_from_url(url):
    try:
        parts = url.split('-')
        month = parts[-5]
        day = parts[-4]
        year = parts[-3]
        date_str = f"{month}-{day}-{year}"
        return datetime.strptime(date_str, "%B-%d-%Y")
    except Exception as e:
        print(f"❌ Error parsing date from {url}: {e}")
        return datetime.max  # place invalid dates at the end

sorted_links = sorted(links, key=extract_date_from_url)

with open("match_links_sorted.txt", "w", encoding="utf-8") as f:
    for link in sorted_links:
        f.write(link + "\n")

print("✅ Links sorted by date and saved to match_links_sorted.txt")
