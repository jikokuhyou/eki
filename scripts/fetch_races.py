import os
import re
import json
import time
import datetime
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "race"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36"
}

def get_jst_now():
    jst = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(jst)

def save_race_json(filename, race_list):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, filename)
    payload = {
        "updated_at": get_jst_now().strftime("%Y-%m-%d %H:%M:%S"),
        "races": race_list
    }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Saved {filename}: {len(race_list)} races")

def fetch_soup(url):
    time.sleep(0.8)
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.encoding = resp.apparent_encoding
    return BeautifulSoup(resp.text, "html.parser")

collect_horse_races

def collect_auto_races():
    now = get_jst_now()
    ymd = now.strftime("%Y-%m-%d")
    base_host = "https:" + "//autorace.jp"
    top_url = f"{base_host}/race_info/Program/{ymd}"

    races = list()
    try:
        soup = fetch_soup(top_url)
        links = soup.select("a[href*='/race_info/Program/']")
        seen_urls = set()

        for a_tag in links:
            href = a_tag.get("href", "")
            if not re.search(r"/Program/\d{4}-\d{2}-\d{2}/\d+/\d+", href):
                continue
            full_url = href if href.startswith("http") else (base_host + href)
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            if len(races) >= 12:
                break

            d_soup = fetch_soup(full_url)
            txt = d_soup.get_text()
            v_m = re.search(r"(川口|伊勢崎|浜松|飯塚|山陽)", txt)
            venue = v_m.group(1) if v_m else "オート"

            rno_m = re.search(r"(\d{1,2}R)", txt)
            rno = rno_m.group(1) if rno_m else f"{len(races)+1}R"

            time_m = re.search(r"発走予定[^\d]*(\d{2}:\d{2})", txt)
            rtime = time_m.group(1) if time_m else "15:00"

            entries = list()
            rows = d_soup.select("table tbody tr")
            for tr in rows:
                tds = tr.find_all("td")
                if len(tds) < 3:
                    continue
                num_txt = re.sub(r"\D", "", tds[0].get_text(strip=True))
                if not num_txt:
                    continue
                num = int(num_txt)
                if num < 1 or num > 8:
                    continue
                name_txt = tds[1].get_text(strip=True).split()[0] if tds[1].get_text(strip=True) else f"選手{num}"
                trial_m = re.search(r"(3\.\d{2})", tr.get_text())
                trial_txt = trial_m.group(1) if trial_m else "試走前"

                entries.append({
                    "waku": num,
                    "num": num,
                    "name": name_txt,
                    "sub": "ハンデ",
                    "val": trial_txt
                })

            if len(entries) >= 6:
                races.append({
                    "sport": "AUTO",
                    "venue": venue,
                    "rno": rno,
                    "title": "オートレース",
                    "time": rtime,
                    "entries": entries
                })
    except Exception as e:
        print(f"Error collecting AUTO: {e}")

    races.sort(key=lambda x: x["time"])
    return races

def main():
    jra_list = collect_horse_races("JRA")
    if len(jra_list) > 0:
        save_race_json("jra.json", jra_list)

    nar_list = collect_horse_races("NAR")
    if len(nar_list) > 0:
        save_race_json("nar.json", nar_list)

    keirin_list = collect_keirin_races()
    if len(keirin_list) > 0:
        save_race_json("keirin.json", keirin_list)

    auto_list = collect_auto_races()
    if len(auto_list) > 0:
        save_race_json("auto.json", auto_list)

    # 全競技MIX用の統合JSONも生成（発走時刻順）
    mix_list = (jra_list + nar_list + keirin_list + auto_list)
    mix_list.sort(key=lambda x: x["time"])
    if len(mix_list) > 0:
        save_race_json("mix.json", mix_list[:12])

if __name__ == "__main__":
    main()
