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
    base_host = "https://" + domain + ".netkeiba." + "com"

    races = list()
    seen_ids = list()

    try:
        for path in [f"/top/race_list_sub.html?kaisai_date={ymd}", f"/top/race_list.html?kaisai_date={ymd}"]:
            soup = fetch_soup(base_host + path)
            for rid in re.findall(r"race_id=(\d{12})", str(soup)):
                if rid.startswith(year_str) and rid not in seen_ids:
                    seen_ids.append(rid)

        prefixes = set()
        for rid in seen_ids:
            prefixes.add(rid[:10])

        if len(seen_ids) > 0:
            first_soup = fetch_soup(f"{base_host}/race/shutuba.html?race_id={seen_ids[0]}")
            for tid in re.findall(r"race_id=(\d{12})", str(first_soup)):
                if tid.startswith(year_str):
                    prefixes.add(tid[:10])

        all_target_ids = list()
        for pref in sorted(prefixes):
            for r in range(1, 13):
                all_target_ids.append(f"{pref}{r:02d}")
        if len(all_target_ids) == 0:
            all_target_ids = seen_ids

        print(f"{sport_code} target prefixes: {sorted(prefixes)} -> total {len(all_target_ids)} races")

        for race_id in all_target_ids[:36]:
            d_soup = fetch_soup(f"{base_host}/race/shutuba.html?race_id={race_id}")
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
            for tr in d_soup.select("tr.HorseList"):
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
                    "sport": sport_code, "venue": venue, "rno": rno,
                    "title": title, "time": rtime, "entries": entries
                })
    except Exception as e:
        print(f"Error collecting {sport_code}: {e}")

    races.sort(key=lambda x: x["time"])
    return races
def collect_keirin_races():
    now = get_jst_now()
    ymd = now.strftime("%Y%m%d")
    base_host = "https://" + "www." + "oddspark." + "com"

    races = list()
    try:
        sess = requests.Session()
        sess.headers.update(HEADERS)
        top_r = sess.get(f"{base_host}/keirin/", timeout=15)
        top_r.encoding = top_r.apparent_encoding
        soup = BeautifulSoup(top_r.text, "html.parser")

        place_urls = list()
        for a in soup.find_all("a"):
            href = a.get("href", "")
            if "AllRaceList.do" in href and f"kaisaiBi={ymd}" in href:
                u = href if href.startswith("http") else (base_host + href)
                if u not in place_urls:
                    place_urls.append(u)

        detail_urls = list()
        for pu in place_urls[:6]:
            time.sleep(0.8)
            pr = sess.get(pu, timeout=15)
            pr.encoding = pr.apparent_encoding
            psoup = BeautifulSoup(pr.text, "html.parser")
            for sa in psoup.find_all("a"):
                shref = sa.get("href", "")
                if ("Syussou" in shref or "RaceCard" in shref or "raceNo=" in shref) and ymd in shref:
                    su = shref if shref.startswith("http") else (base_host + ("" if shref.startswith("/") else "/keirin/") + shref)
                    if su not in detail_urls:
                        detail_urls.append(su)

        print(f"KEIRIN place_urls: {len(place_urls)}, detail_urls: {len(detail_urls)}")

        venue_pattern = r"(函館|青森|いわき平|弥彦|前橋|取手|宇都宮|大宮|西武園|京王閣|立川|松戸|千葉|川崎|平塚|小田原|伊東|静岡|名古屋|岐阜|大垣|豊橋|富山|松阪|四日市|福井|奈良|向日町|和歌山|岸和田|玉野|広島|防府|高松|小松島|高知|松山|小倉|久留米|武雄|佐世保|別府|熊本)"
        for full_url in detail_urls[:24]:
            time.sleep(0.8)
            r = sess.get(full_url, timeout=15)
            r.encoding = r.apparent_encoding
            d_soup = BeautifulSoup(r.text, "html.parser")
            txt = d_soup.get_text()

            v_m = re.search(venue_pattern, txt)
            venue = v_m.group(1) if v_m else "競輪"
            rno_m = re.search(r"(\d{1,2}R)", txt)
            rno = rno_m.group(1) if rno_m else f"{len(races)+1}R"
            time_m = re.search(r"(?:発走時間|締切時間)[^\d]*(\d{2}:\d{2})", txt)
            rtime = time_m.group(1) if time_m else "14:00"

            entries = list()
            for tr in d_soup.select("table tr"):
                name_a = tr.select_one("a[href*='Player'], a[href*='player'], a")
                if not name_a:
                    continue
                name_txt = name_a.get_text(strip=True)
                if len(name_txt) < 2 or len(name_txt) > 12:
                    continue
                num = 0
                for td in tr.find_all("td")[:3]:
                    tc = td.get_text(strip=True)
                    if re.fullmatch(r"[1-9]", tc):
                        num = int(tc)
                        break
                if num == 0:
                    continue
                row_txt = tr.get_text(" ", strip=True)
                cls_m = re.search(r"\b(SS|S1|S2|A1|A2|L1)\b", row_txt)
                pt_m = re.search(r"\b(\d{2,3}\.\d{2})\b", row_txt)
                if not any(e["num"] == num for e in entries):
                    entries.append({
                        "waku": num, "num": num, "name": name_txt,
                        "sub": cls_m.group(1) if cls_m else "S1",
                        "val": pt_m.group(1) if pt_m else "-"
                    })

            if len(entries) >= 5:
                entries.sort(key=lambda x: x["num"])
                races.append({
                    "sport": "KEIRIN", "venue": venue, "rno": rno,
                    "title": "競輪戦", "time": rtime, "entries": entries
                })
    except Exception as e:
        print(f"Error collecting KEIRIN: {e}")

    races.sort(key=lambda x: x["time"])
    return races

def collect_auto_races():
    now = get_jst_now()
    ymd = now.strftime("%Y%m%d")
    base_host = "https://" + "www." + "oddspark." + "com"

    races = list()
    try:
        sess = requests.Session()
        sess.headers.update(HEADERS)
        sess.get(f"{base_host}/autorace/", timeout=15)
        time.sleep(0.8)
        list_resp = sess.get(f"{base_host}/autorace/KaisaiRaceList.do", timeout=15)
        list_resp.encoding = list_resp.apparent_encoding
        soup = BeautifulSoup(list_resp.text, "html.parser")

        place_urls = list()
        detail_urls = list()
        for a in soup.find_all("a"):
            href = a.get("href", "")
            if not href or ("placeCd=" not in href and "Syussouhyou" not in href):
                continue
            u = href if href.startswith("http") else (base_host + ("" if href.startswith("/") else "/autorace/") + href)
            if "Syussouhyou" in u or "raceNo=" in u:
                if u not in detail_urls:
                    detail_urls.append(u)
            elif u not in place_urls:
                place_urls.append(u)

        for pu in place_urls[:6]:
            time.sleep(0.8)
            p_resp = sess.get(pu, timeout=15)
            p_resp.encoding = p_resp.apparent_encoding
            p_soup = BeautifulSoup(p_resp.text, "html.parser")
            for sa in p_soup.find_all("a"):
                shref = sa.get("href", "")
                if "Syussouhyou" in shref or "raceNo=" in shref:
                    su = shref if shref.startswith("http") else (base_host + ("" if shref.startswith("/") else "/autorace/") + shref)
                    if su not in detail_urls:
                        detail_urls.append(su)

        today_urls = [u for u in detail_urls if ymd in u] or detail_urls
        print(f"AUTO place_urls: {len(place_urls)}, detail_urls: {len(today_urls)}")

        for full_url in today_urls[:24]:
            time.sleep(0.8)
            r = sess.get(full_url, timeout=15)
            r.encoding = r.apparent_encoding
            d_soup = BeautifulSoup(r.text, "html.parser")
            txt = d_soup.get_text()

            v_m = re.search(r"(川口|伊勢崎|浜松|飯塚|山陽)", txt)
            venue = v_m.group(1) if v_m else "オート"
            rno_m = re.search(r"(\d{1,2}R)", txt)
            rno = rno_m.group(1) if rno_m else f"{len(races)+1}R"
            time_m = re.search(r"(?:発走時間|締切時間)[^\d]*(\d{2}:\d{2})", txt)
            rtime = time_m.group(1) if time_m else "15:00"

            entries = list()
            for tr in d_soup.select("table tr"):
                name_a = tr.select_one("a")
                if not name_a:
                    continue
                name_txt = name_a.get_text(strip=True)
                if len(name_txt) < 2 or len(name_txt) > 12:
                    continue
                num = 0
                for td in tr.find_all("td")[:3]:
                    tc = td.get_text(strip=True)
                    if re.fullmatch(r"[1-8]", tc):
                        num = int(tc)
                        break
                if num == 0:
                    continue
                row_txt = tr.get_text(" ", strip=True)
                trial_m = re.search(r"\b(3\.\d{2})\b", row_txt)
                if not any(e["num"] == num for e in entries):
                    entries.append({
                        "waku": num, "num": num, "name": name_txt,
                        "sub": "ハンデ",
                        "val": trial_m.group(1) if trial_m else "試走前"
                    })

            if len(entries) >= 6:
                entries.sort(key=lambda x: x["num"])
                races.append({
                    "sport": "AUTO", "venue": venue, "rno": rno,
                    "title": "オートレース", "time": rtime, "entries": entries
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

    mix_list = (jra_list + nar_list + keirin_list + auto_list)
    mix_list.sort(key=lambda x: x["time"])
    if len(mix_list) > 0:
        save_race_json("mix.json", mix_list[:36])

if __name__ == "__main__":
    main()
