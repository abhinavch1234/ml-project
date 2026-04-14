import requests
from bs4 import BeautifulSoup
import pandas as pd
import time

BASE_URL = "https://www.lexaloffle.com/bbs/?cat=7&carts_tab=1&sub=2&mode=carts"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

def get_soup(url):
    try:
        
        session = requests.Session()
        response = session.get(url, headers=HEADERS, timeout=10)
        return BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"Error: {e}")
        return None
    

def parse_game_list(soup):
    games = []
    
    all_links = soup.find_all('a', href=True)
    
    
    seen_links = set()

    for link in all_links:
        href = link['href']
        if "tid=" in href and href not in seen_links:
            
            parent_div = link.find_parent('div')
            if parent_div:
                name = link.text.strip()
                if not name: continue # Skip empty links
                
                game_data = {
                    "name": name,
                    "details_url": "https://www.lexaloffle.com/bbs/" + href,
                    
                }
                games.append(game_data)
                seen_links.add(href)
                
                if len(games) >= 100: break

    print(f"DEBUG: Successfully found {len(games)} game links!")
    return games

def scrape_details(game_data):
    if not game_data['details_url']:
        return game_data

    soup = get_soup(game_data['details_url'])
    if not soup: return game_data

    
    author_tag = soup.find('a', class_='pauthor')
    game_data['author'] = author_tag.text.strip() if author_tag else "Unknown"

    
    like_tag = soup.find('span', id=lambda x: x and x.startswith('vstar_'))
    game_data['likes'] = like_tag.text.strip() if like_tag else "0"

    
    desc_div = soup.find('div', id='main_text')
    game_data['description'] = desc_div.text.strip()[:500] if desc_div else "N/A"

    
    comment_bodies = soup.find_all('div', class_='comment_body')
    game_data['top_5_comments'] = " | ".join([c.text.strip() for c in comment_bodies[:5]])

    
    game_data['license'] = "CC BY-NC-SA 4.0" 

    return game_data

if __name__ == "__main__":
    all_games = []
    start_index = 0  
    
    print("Starting data collection...")
    
    while len(all_games) < 100:
        
        url = f"https://www.lexaloffle.com/bbs/?cat=7&sub=2&mode=carts&s={start_index}"
        soup = get_soup(url)
        
        if not soup:
            break
            
        new_games = parse_game_list(soup)
        
        if not new_games:
            print("No more games found on this page.")
            break
            
        
        for game in new_games:
            if len(all_games) < 100:
                all_games.append(game)
        
        print(f"Collected {len(all_games)} game links so far...")
        
        
        start_index += 30
        time.sleep(1) 

    
    print("Starting deep scrape for details (this will take a minute)...")
    final_data = []
    for i, game in enumerate(all_games):
        print(f"Scraping game {i+1}/100: {game['name']}")
        detailed_info = scrape_details(game)
        final_data.append(detailed_info)
        time.sleep(0.5) 


    df = pd.DataFrame(final_data)
    df.to_csv('lexaloffle_dataset_100.csv', index=False, encoding='utf-8')
    print("Success! 'lexaloffle_dataset_100.csv' created with 100 entries.")