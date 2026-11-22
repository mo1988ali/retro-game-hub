#!/usr/bin/env python3
"""Fetch LaunchBox media for known game IDs and write assets.json.

The scraper uses the exact database IDs in games.json (no title guessing). It
extracts only URLs associated with LaunchBox's media labels and only accepts
images hosted on images.launchbox-app.com. Previously verified values are
preserved if a request fails or a field cannot be confidently identified.
"""
from __future__ import annotations
import json, re, time
from pathlib import Path
from urllib.parse import urljoin, urlparse, parse_qs
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
GAMES = json.loads((ROOT / 'games.json').read_text(encoding='utf-8'))
OUT = ROOT / 'assets.json'
BASE = 'https://gamesdb.launchbox-app.com'
IMG_HOST = 'images.launchbox-app.com'
SESSION = requests.Session()
SESSION.headers.update({'User-Agent': 'Mozilla/5.0 (compatible; RetroGameHubAssets/1.0)'})

YOUTUBE_RE = re.compile(r'(?:youtube\.com/(?:watch\?(?:[^#\s]*?&)?v=|embed/)|youtu\.be/)([A-Za-z0-9_-]{6,})', re.I)

def image_url(raw: str | None) -> str | None:
    if not raw: return None
    raw = raw.strip().replace('&amp;', '&')
    if raw.startswith('//'): raw = 'https:' + raw
    elif raw.startswith('/'): raw = urljoin(BASE, raw)
    parsed = urlparse(raw)
    if parsed.scheme in ('http', 'https') and parsed.hostname == IMG_HOST and not any(x in raw.lower() for x in ('placeholder', 'no-image', 'default')):
        return raw
    return None

def youtube_url(raw: str | None) -> str | None:
    if not raw: return None
    raw = raw.strip().replace('&amp;', '&')
    m = YOUTUBE_RE.search(raw)
    if m: return 'https://www.youtube.com/watch?v=' + m.group(1)
    return None

def nearby_text(node) -> str:
    bits=[]; cur=node
    for _ in range(5):
        if cur is None: break
        bits.append(cur.get_text(' ', strip=True) if hasattr(cur, 'get_text') else str(cur))
        cur=cur.parent
    return ' '.join(bits).lower()

def labeled_media(soup: BeautifulSoup) -> dict:
    result={'boxArt':None,'titleScreen':None,'videoUrl':None}
    # For every explicit label, inspect its containing field/card for associated URL.
    labels={
      'boxArt': re.compile(r'box\s*(?:art|[-–]\s*front)|box\s*front', re.I),
      'titleScreen': re.compile(r'screenshot\s*[-–:]\s*game\s*title|game\s*title\s*screenshot|title\s*screen', re.I),
      'videoUrl': re.compile(r'video\s*url', re.I),
    }
    for field, pattern in labels.items():
        for label in soup.find_all(string=pattern):
            parent=label.parent
            for _ in range(4):
                if parent is None: break
                candidates=[]
                for el in parent.find_all(['a','img','source','video','iframe','input'], limit=100):
                    for attr in ('href','src','data-src','data-original','content','value'):
                        v=el.get(attr)
                        if v: candidates.append(v)
                # Also consider URL text in field content.
                candidates += re.findall(r'https?://[^\s"\'<>]+', parent.get_text(' ',strip=True))
                for candidate in candidates:
                    if field in ('boxArt','titleScreen'):
                        found=image_url(candidate)
                    else: found=youtube_url(candidate)
                    if found:
                        result[field]=found; break
                if result[field]: break
                parent=parent.parent
    # Data attributes/serialized state sometimes store the URL beside the field label.
    raw=str(soup)
    for field, patterns in {
      'boxArt':[r'(?is)(?:Box\s*-\s*Front|Box\s*Front).{0,700}?(https?://images\.launchbox-app\.com/[^"\'<>\s]+)', r'(?is)(https?://images\.launchbox-app\.com/[^"\'<>\s]+).{0,700}?(?:Box\s*-\s*Front|Box\s*Front)'],
      'titleScreen':[r'(?is)(?:Screenshot\s*-\s*Game\s*Title|Title\s*Screen).{0,700}?(https?://images\.launchbox-app\.com/[^"\'<>\s]+)', r'(?is)(https?://images\.launchbox-app\.com/[^"\'<>\s]+).{0,700}?(?:Screenshot\s*-\s*Game\s*Title|Title\s*Screen)'],
      'videoUrl':[r'(?is)Video\s*URL.{0,500}?(https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^"\'<>\s]+)']
    }.items():
        if result[field]: continue
        for pattern in patterns:
            m=re.search(pattern,raw)
            if m:
                result[field]=image_url(m.group(1)) if field!='videoUrl' else youtube_url(m.group(1))
                if result[field]: break
    return result

def main():
    previous=json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    result={}
    for n, game in enumerate(GAMES,1):
        key=game['id']; page=f"{BASE}/games/details/{game['dbId']}"
        # Start with known good URLs; newly scraped values only fill missing fields.
        record=dict(previous.get(key,{}))
        if game.get('boxArt'): record['boxArt']=game['boxArt']
        if game.get('titleScreen'): record['titleScreen']=game['titleScreen']
        if game.get('videoUrl'): record['videoUrl']=youtube_url(game['videoUrl']) or game['videoUrl']
        record.setdefault('gamePage',page)
        print(f'[{n}/{len(GAMES)}] {game["title"]} ({game["dbId"]})',flush=True)
        try:
            response=SESSION.get(page,timeout=30); response.raise_for_status()
            media=labeled_media(BeautifulSoup(response.text,'html.parser'))
            for field,value in media.items():
                if value and not record.get(field): record[field]=value
            record['gamePage']=page
            print('  '+', '.join(f'{k}: {"found" if record.get(k) else "missing"}' for k in ('boxArt','titleScreen','videoUrl')))
        except requests.RequestException as exc:
            print(f'  request failed; retaining cached data: {exc}')
        result[key]={k:v for k,v in record.items() if v}
        time.sleep(1.0)
    OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Wrote {OUT} ({len(result)} game records).')

if __name__=='__main__': main()
