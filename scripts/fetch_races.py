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

def collect_horse_races(sport_code):
    now = get_jst_now()
    ymd = now.strftime("%Y%m%d")
    year_str = now.strftime("%Y")
    domain = "race" if sport_code == "JRA" else "nar"
    base_host = "https:" + f"//{domain}.netkeiba.com"

    races = list()
    seen_ids = list()

    try:
        # 1. 開催一覧ページから最初のrace_id群を取得
        for path in [f"/top/race_list_sub.html?kaisai_date={ymd}", f"/top/race_list.html?kaisai_date={ymd}"]:
            soup = fetch_soup(base_host + path)
            raw_ids = re.findall(r"race_id=(\d{12})", str(soup))
            for rid in raw_ids:
                if rid.startswith(year_str) and rid not in seen_ids:
                    seen_ids.append(rid)

        # 2. 最初に見つかったレースページを開き、ページ内の「他場リンク（中山・阪神・中京等）」から全場の10桁プレフィックスを収集
        prefixes = set()
        for rid in seen_ids:
            prefixes.add(rid[:10])

        if len(seen_ids) > 0:
            first_url = f"{base_host}/race/shutuba.html?race_id={seen_ids[0]}"
            first_soup = fetch_soup(first_url)
            tab_ids = re.findall(r"race_id=(\d{12})", str(first_soup))
            for tid in tab_ids:
                if tid.startswith(year_str):
                    prefixes.add(tid[:10])

        # 3. 見つかった全開催場（例: 2026060503, 2026070403, 2026090503）の1R〜12Rをすべて展開
        all_target_ids = list()
        for pref in sorted(prefixes):
            for r in range(1, 13):
                all_target_ids.append(f"{pref}{r:02d}")

        if len(all_target_ids) == 0:
            all_target_ids = seen_ids

        print(f"{sport_code} target prefixes: {sorted(prefixes)} -> total {len(all_target_ids)} races")

        for race_id in all_target_ids[:36]:
            detail_url = f"{base_host}/race/shutuba.html?race_id={race_id}"
            d_soup = fetch_soup(detail_url)

            title_el = d_soup.select_one(".RaceName")
            data01_el = d_soup.select_one(".RaceData01")
            data02_el = d_soup.select_one(".RaceData02")

            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            time_match = re.search(r"(\d{2}:\d{2})", data01_el.get_text() if data01_el else "")
            rtime = time_match.group(1) if time_match else "12:00"

            venue = "会場"
            if data02_el:
                spans = data02_el.find_all("span")
                if len(spans) >= 2:
                    venue = spans[1].get_text(strip=True)

            rno_el = d_soup.select_one(".RaceNum")
            rno = rno_el.get_text(strip=True) if rno_el else f"{int(race_id[-2:])}R"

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

def collect_keirin_races():
    now = get_jst_now()
    ymd_path = now.strftime("%Y/%m/%d")
    ymd_compact = now.strftime("%Y%m%d")
    base_host = "https:" + "https://kdreams.jp"
    top_url = f"{base_host}/racecard/{ymd_path}/"

    races = list()
    try:
        soup = fetch_soup(top_url)
        html_text = str(soup)
        raw_links = re.findall(r'href="([^"]*/racecard/[^"]+)"', html_text)
        detail_urls = list()

        for href in raw_links:
            full = href if href.startswith("http") else (base_host + href)
            if re.search(r"/\d{16}/?$", full) and ymd_compact in full:
                if full not in detail_urls:
                    detail_urls.append(full)

        if len(detail_urls) == 0:
            jyo_links = list()
            for href in raw_links:
                full = href if href.startswith("http") else (base_host + href)
                if re.search(r"/[a-z]+/racecard/\d{16}/?$", full) and full not in jyo_links:
                    jyo_links.append(full)
            for j_url in jyo_links[:4]:
                base_id = re.search(r"/(\d{14})\d{2}/?$", j_url)
                if base_id:
                    pref = base_id.group(1)
                    prefix_url = j_url.split(pref)[0]
                    for r in range(1, 13):
                        detail_urls.append(f"{prefix_url}{pref}{r:02d}/")

        print(f"KEIRIN target urls: {len(detail_urls)}")

        for full_url in detail_urls[:24]:
            d_soup = fetch_soup(full_url)
            txt = d_soup.get_text()
            v_m = re.search(r"(函館|青森|いわき平|弥彦|前橋|取手|宇都宮|大宮|西武園|京王閣|立川|松戸|千葉|川崎|平塚|小田原|伊東|静岡|名古屋|岐阜|大垣|豊橋|富山|松阪|四日市|福井|奈良|向日町|和歌山|岸和田|玉野|広島|防府|高松|小松島|高知|松山|小倉|久留米|武雄|佐世保|別府|熊本)", txt)
            venue = v_m.group(1) if v_m else "競輪"

            rno_m = re.search(r"(\d{1,2}R)", txt)
            rno = rno_m.group(1) if rno_m else f"{len(races)+1}R"

            time_m = re.search(r"発走予定[^\d]*(\d{2}:\d{2})", txt)
            rtime = time_m.group(1) if time_m else "14:00"

            entries = list()
            rows = d_soup.select("table.racecard_table tbody tr, tr[class*='car_']")
            for tr in rows:
                tds = tr.find_all("td")
                if len(tds) < 4:
                    continue
                row_txt = tr.get_text(" ", strip=True)
                car_m = re.search(r"\b([1-9])\b", tds[1].get_text(strip=True))
                if not car_m:
                    continue
                num = int(car_m.group(1))
                name_a = tr.select_one("a[href*='/player/']")
                name_txt = name_a.get_text(strip=True) if name_a else f"選手{num}"
                cls_m = re.search(r"\b(SS|S1|S2|A1|A2|L1)\b", row_txt)
                cls_txt = cls_m.group(1) if cls_m else "S1"
                pt_m = re.search(r"\b(\d{2,3}\.\d{2})\b", row_txt)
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
                    "title": "競輪戦",
                    "time": rtime,
                    "entries": entries
                })
    except Exception as e:
        print(f"Error collecting KEIRIN: {e}")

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
