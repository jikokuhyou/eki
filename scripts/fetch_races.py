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
    time.sleep(1.5)
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.encoding = resp.apparent_encoding
    return BeautifulSoup(resp.text, "html.parser")

def collect_horse_races(sport_code):
    # sport_code: "JRA" または "NAR"
    now = get_jst_now()
    ymd = now.strftime("%Y%m%d")
    domain = "race" if sport_code == "JRA" else "nar"
    base_host = "https:" + f"//{domain}.netkeiba.com"
    top_url = f"{base_host}/top/race_list_sub.html?kaisai_date={ymd}"

    races = list()
    try:
        soup = fetch_soup(top_url)
        links = soup.select("a[href*='shutuba.html']")
        seen_ids = set()

        for a_tag in links:
            href = a_tag.get("href", "")
            m = re.search(r"race_id=(\d+)", href)
            if not m:
                continue
            race_id = m.group(1)
            if race_id in seen_ids:
                continue
            seen_ids.add(race_id)

            # 最大12レース分まで取得（負荷軽減・モニター表示上限）
            if len(races) >= 12:
                break

            detail_url = f"{base_host}/race/shutuba.html?race_id={race_id}"
            d_soup = fetch_soup(detail_url)

            title_el = d_soup.select_one(".RaceName")
            data01_el = d_soup.select_one(".RaceData01")
            data02_el = d_soup.select_one(".RaceData02")

            title = title_el.get_text(strip=True) if title_el else "一般戦"
            time_match = re.search(r"(\d{2}:\d{2})", data01_el.get_text() if data01_el else "")
            rtime = time_match.group(1) if time_match else "12:00"

            venue = "会場"
            if data02_el:
                spans = data02_el.find_all("span")
                if len(spans) >= 2:
                    venue = spans[1].get_text(strip=True)

            rno_el = d_soup.select_one(".RaceNum")
            rno = rno_el.get_text(strip=True) if rno_el else f"{len(races)+1}R"

            entries = list()
            rows = d_soup.select("tr.HorseList")
            for tr in rows:
                waku_td = tr.select_one("td[class^='Waku']")
                umaban_td = tr.select_one("td[class^='Umaban']")
                horse_a = tr.select_one(".HorseName a")
                jockey_a = tr.select_one(".Jockey a")
                weight_td = tr.select_one(".Weight")

                if not horse_a:
                    continue
                num_str = umaban_td.get_text(strip=True) if umaban_td else str(len(entries) + 1)
                waku_str = waku_td.get_text(strip=True) if waku_td else "1"
                w_text = weight_td.get_text(strip=True).split("(")[0] if weight_td else "---"

                entries.append({
                    "waku": int(waku_str) if waku_str.isdigit() else 1,
                    "num": int(num_str) if num_str.isdigit() else (len(entries) + 1),
                    "name": horse_a.get_text(strip=True),
                    "sub": jockey_a.get_text(strip=True) if jockey_a else "",
                    "val": f"{w_text}kg" if w_text.isdigit() else "---"
                })

            if len(entries) > 0:
                races.append({
                    "sport": sport_code,
                    "venue": venue,
                    "rno": rno,
                    "title": title,
                    "time": rtime,
                    "entries": entries
                })
    except Exception as e:
        print(f"Error collecting {sport_code}: {e}")

    races.sort(key=lambda x: x["time"])
    return races
def collect_keirin_races():
    now = get_jst_now()
    ymd_path = now.strftime("%Y/%m/%d")
    base_host = "https:" + "https://kdreams.jp"
    top_url = f"{base_host}/racecard/{ymd_path}/"

    races = list()
    try:
        soup = fetch_soup(top_url)
        links = soup.select("a[href*='/racecard/']")
        seen_urls = set()

        for a_tag in links:
            href = a_tag.get("href", "")
            if not re.search(r"/racecard/\d{4}/\d{2}/\d{2}/\d{2}/\d{4}/", href):
                continue
            full_url = href if href.startswith("http") else (base_host + href)
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            if len(races) >= 12:
                break

            d_soup = fetch_soup(full_url)
            v_el = d_soup.select_one(".velodrome_name, .jyo_name, h1")
            venue = v_el.get_text(strip=True)[:4] if v_el else "競輪場"

            rno_m = re.search(r"(\d{1,2}R)", d_soup.get_text())
            rno = rno_m.group(1) if rno_m else f"{len(races)+1}R"

            time_m = re.search(r"発走予定[^\d]*(\d{2}:\d{2})", d_soup.get_text())
            rtime = time_m.group(1) if time_m else "14:00"

            title_el = d_soup.select_one(".race_title, .grade_title")
            title = title_el.get_text(strip=True) if title_el else "競輪戦"

            entries = list()
            rows = d_soup.select("table.racecard_table tbody tr, tr[class*='car_']")
            for tr in rows:
                tds = tr.find_all("td")
                if len(tds) < 4:
                    continue
                num_txt = re.sub(r"\D", "", tds[1].get_text(strip=True))
                if not num_txt:
                    continue
                num = int(num_txt)
                if num < 1 or num > 9:
                    continue
                name_txt = tds[2].get_text(strip=True).split()[0] if tds[2].get_text(strip=True) else f"選手{num}"
                cls_m = re.search(r"(SS|S1|S2|A1|A2|A3|L1)", tr.get_text())
                cls_txt = cls_m.group(1) if cls_m else "S1"
                pt_m = re.search(r"(\d{2,3}\.\d{2})", tr.get_text())
                pt_txt = pt_m.group(1) if pt_m else "-"

                entries.append({
                    "waku": num,
                    "num": num,
                    "name": name_txt,
                    "sub": cls_txt,
                    "val": pt_txt
                })

            if len(entries) >= 5:
                races.append({
                    "sport": "KEIRIN",
                    "venue": venue,
                    "rno": rno,
                    "title": title[:14],
                    "time": rtime,
                    "entries": entries
                })
    except Exception as e:
        print(f"Error collecting KEIRIN: {e}")

    races.sort(key=lambda x: x["time"])
    return races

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
