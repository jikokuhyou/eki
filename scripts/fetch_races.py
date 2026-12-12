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

JCD_MAP = {
    "01": "桐生", "02": "戸田", "03": "江戸川", "04": "平和島", "05": "多摩川", "06": "浜名湖",
    "07": "蒲郡", "08": "常滑", "09": "津", "10": "三国", "11": "びわこ", "12": "住之江",
    "13": "尼崎", "14": "鳴門", "15": "丸亀", "16": "児島", "17": "宮島", "18": "徳山",
    "19": "下関", "20": "若松", "21": "芦屋", "22": "福岡", "23": "唐津", "24": "大村"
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

def fetch_horse_result_detail(base_host, race_id):
    payouts = []
    res_summary = ""
    try:
        r_soup = fetch_soup(f"{base_host}/race/result.html?race_id={race_id}")
        targets = [
            ("Tansho", "単勝", "-"),
            ("Fukusho", "複勝", "/"),
            ("Umatan", "馬単", "-"),
            ("Wide", "ワイド", "/"),
            ("Sanrenpuku", "3連複", "-"),
            ("Sanrentan", "3連単", "-")
        ]
        for cls_name, label, sep in targets:
            tr = r_soup.select_one(f"tr.{cls_name}")
            if not tr:
                continue
            res_td = tr.select_one(".Result")
            pay_td = tr.select_one(".Payout")
            if not res_td or not pay_td:
                continue
            raw_nums = [x for x in res_td.stripped_strings if re.search(r"\d", x)]
            raw_pays = [x for x in pay_td.stripped_strings if "円" in x]
            if not raw_nums or not raw_pays:
                continue
            if label in ("複勝", "ワイド"):
                comb_str = "/".join(raw_nums[:3])
                pay_str = "/".join(raw_pays[:3])
            else:
                comb_str = sep.join(raw_nums[:3])
                pay_str = raw_pays[0]
            payouts.append({"type": label, "comb": comb_str, "pay": pay_str})
            if label == "3連単":
                res_summary = f"{comb_str} {pay_str}"
    except Exception:
        pass
    return res_summary, payouts

def collect_horse_races(sport_code):
    now = get_jst_now()
    ymd = now.strftime("%Y%m%d")
    year_str = now.strftime("%Y")
    now_hm = now.strftime("%H:%M")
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
                res_str, payouts = fetch_horse_result_detail(base_host, race_id) if rtime <= now_hm else ("", [])
                races.append({
                    "sport": sport_code, "venue": venue, "rno": rno,
                    "title": title, "time": rtime, "result": res_str,
                    "payouts": payouts, "entries": entries
                })
    except Exception as e:
        print(f"Error collecting {sport_code}: {e}")

    races.sort(key=lambda x: x["time"])
    return races

def fetch_oddspark_result_detail(sess, detail_url):
    payouts = []
    res_summary = ""
    try:
        res_url = detail_url.replace("Syussou", "Kekka").replace("RaceCard", "RaceResult")
        if res_url == detail_url:
            return "", []
        time.sleep(0.6)
        r = sess.get(res_url, timeout=12)
        if r.status_code != 200:
            return "", []
        r.encoding = r.apparent_encoding
        txt = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)

        m_tan = re.search(r"単勝[^\d]*([1-9])\s*([\d,]+円)", txt)
        if m_tan:
            payouts.append({"type": "単勝", "comb": m_tan.group(1), "pay": m_tan.group(2)})

        m_2t = re.search(r"(?:2車単|2連単)[^\d]*([1-9])\s*[-－=＝]\s*([1-9])\s*([\d,]+円)", txt)
        if m_2t:
            payouts.append({"type": "2連単", "comb": f"{m_2t.group(1)}-{m_2t.group(2)}", "pay": m_2t.group(3)})

        m_3f = re.search(r"3連複[^\d]*([1-9])\s*[-－=＝]\s*([1-9])\s*[-－=＝]\s*([1-9])\s*([\d,]+円)", txt)
        if m_3f:
            payouts.append({"type": "3連複", "comb": f"{m_3f.group(1)}-{m_3f.group(2)}-{m_3f.group(3)}", "pay": m_3f.group(4)})

        m_3t = re.search(r"3連単[^\d]*([1-9])\s*[-－=＝]\s*([1-9])\s*[-－=＝]\s*([1-9])\s*([\d,]+円)", txt)
        if m_3t:
            comb = f"{m_3t.group(1)}-{m_3t.group(2)}-{m_3t.group(3)}"
            payouts.append({"type": "3連単", "comb": comb, "pay": m_3t.group(4)})
            res_summary = f"{comb} {m_3t.group(4)}"
    except Exception:
        pass
    return res_summary, payouts

def collect_keirin_races():
    now = get_jst_now()
    ymd = now.strftime("%Y%m%d")
    now_hm = now.strftime("%H:%M")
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
                res_str, payouts = fetch_oddspark_result_detail(sess, full_url) if rtime <= now_hm else ("", [])
                races.append({
                    "sport": "KEIRIN", "venue": venue, "rno": rno,
                    "title": "競輪戦", "time": rtime, "result": res_str,
                    "payouts": payouts, "entries": entries
                })
    except Exception as e:
        print(f"Error collecting KEIRIN: {e}")

    races.sort(key=lambda x: x["time"])
    return races

def collect_auto_races():
    now = get_jst_now()
    ymd = now.strftime("%Y%m%d")
    now_hm = now.strftime("%H:%M")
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
                res_str, payouts = fetch_oddspark_result_detail(sess, full_url) if rtime <= now_hm else ("", [])
                races.append({
                    "sport": "AUTO", "venue": venue, "rno": rno,
                    "title": "オートレース", "time": rtime, "result": res_str,
                    "payouts": payouts, "entries": entries
                })
    except Exception as e:
        print(f"Error collecting AUTO: {e}")

    races.sort(key=lambda x: x["time"])
    return races

def extract_boat_payouts(rv):
    payouts = []
    if not rv:
        return payouts
    p_src = rv.get("payouts") if isinstance(rv.get("payouts"), dict) else rv
    mapping = [
        (["win", "tansho"], "単勝"),
        (["place_show", "place", "fukusho"], "複勝"),
        (["exacta", "nirentan"], "2連単"),
        (["trio", "sanrenpuku"], "3連複"),
        (["trifecta", "sanrentan"], "3連単"),
        (["quinella_place", "wide"], "ワイド")
    ]
    for keys, label in mapping:
        item = None
        for k in keys:
            if p_src.get(k):
                item = p_src.get(k)
                break
        if not item:
            continue
        arr = item if isinstance(item, list) else [item]
        combs = []
        pays = []
        for x in arr:
            if isinstance(x, dict):
                c = x.get("combination") or x.get("numbers") or x.get("kumiban")
                p_val = x.get("payout") or x.get("amount") or x.get("haraimodoshi")
                if c:
                    combs.append(str(c))
                    pays.append(f"{int(p_val):,}円" if p_val else "-")
        if combs:
            payouts.append({"type": label, "comb": "/".join(combs), "pay": "/".join(pays)})
    return payouts

def collect_boat_races():
    base = "https://github.io"
    races = list()
    try:
        prog = requests.get(f"{base}/programs/v2/today.json", timeout=15).json().get("programs", [])
        prev_raw = requests.get(f"{base}/previews/v2/today.json", timeout=15).json().get("previews", [])
        res_raw = requests.get(f"{base}/results/v2/today.json", timeout=15).json().get("results", [])

        prev_map = {(int(x["race_stadium_number"]), int(x["race_number"])): x for x in prev_raw}
        res_map = {(int(x["race_stadium_number"]), int(x["race_number"])): x for x in res_raw}

        for p in prog:
            st = int(p.get("race_stadium_number", 1))
            rc = int(p.get("race_number", 1))
            venue = JCD_MAP.get(f"{st:02d}", f"場{st:02d}")
            tm_m = re.search(r"(\d{1,2}):(\d{2})", str(p.get("race_closed_at", "")))
            rtime = f"{int(tm_m.group(1)):02d}:{int(tm_m.group(2)):02d}" if tm_m else "12:00"

            rv = res_map.get((st, rc))
            payouts = extract_boat_payouts(rv)
            res_str = ""
            for po in payouts:
                if po["type"] == "3連単":
                    res_str = f"{po['comb']} {po['pay']}"
                    break

            pv = prev_map.get((st, rc))
            pv_boats = pv.get("boats", []) if pv else []
            entries = list()
            for idx, b in enumerate(p.get("boats", [])[:6]):
                ex_val = "--.--"
                if idx < len(pv_boats) and pv_boats[idx].get("racer_exhibition_time"):
                    ex_val = f"{float(pv_boats[idx]['racer_exhibition_time']):.2f}"
                entries.append({
                    "waku": idx + 1, "num": idx + 1,
                    "name": b.get("racer_name") or f"選手{idx+1}",
                    "sub": b.get("racer_class_number") or "A1",
                    "val": ex_val
                })
            races.append({
                "sport": "BOAT", "venue": venue, "rno": f"{rc}R",
                "title": p.get("race_title") or "一般戦",
                "time": rtime, "result": res_str,
                "payouts": payouts, "entries": entries
            })
    except Exception as e:
        print(f"Error collecting BOAT: {e}")

    races.sort(key=lambda x: (x["time"], int(re.sub(r"\D", "", x["rno"]) or 0)))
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

    boat_list = collect_boat_races()
    if len(boat_list) > 0:
        save_race_json("boat.json", boat_list)

    mix_list = (jra_list + nar_list + keirin_list + auto_list + boat_list)
    mix_list.sort(key=lambda x: x["time"])
    if len(mix_list) > 0:
        save_race_json("mix.json", mix_list[:48])

if __name__ == "__main__":
    main()
