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
    time.sleep(0.6)
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.encoding = resp.apparent_encoding
    return BeautifulSoup(resp.text, "html.parser")

def fetch_horse_result_detail(base_host, race_id):
    payouts = []
    res_summary = ""
    try:
        r_soup = fetch_soup(f"{base_host}/race/result.html?race_id={race_id}")
        wanted = {"単勝": "-", "複勝": "/", "馬単": "-", "ワイド": "/", "3連複": "-", "3連単": "-"}
        found = {}
        for tr in r_soup.select("table.Payout_Detail_Table tr, table.Pay_Table_01 tr, table tr"):
            th = tr.select_one("th")
            res_td = tr.select_one("td.Result")
            pay_td = tr.select_one("td.Payout")
            if not th or not res_td or not pay_td:
                continue
            label = th.get_text(strip=True).replace("３", "3").replace("三", "3")
            if label not in wanted:
                continue
            sep = wanted[label]
            raw_nums = [x.strip() for x in res_td.stripped_strings if re.fullmatch(r"\d{1,2}", x.strip())]
            pay_text = pay_td.get_text(" ", strip=True)
            raw_pays = re.findall(r"[\d,]+円", pay_text)
            if not raw_nums or not raw_pays:
                continue
            if label in ("複勝", "ワイド"):
                comb_str = "/".join(raw_nums[:3])
                pay_str = "/".join(raw_pays[:3])
            else:
                comb_str = sep.join(raw_nums[:3])
                pay_str = raw_pays[0]
            found[label] = {"type": label, "comb": comb_str, "pay": pay_str}
            if label == "3連単":
                res_summary = f"{comb_str} {pay_str}"
        for k in ["単勝", "複勝", "馬単", "ワイド", "3連複", "3連単"]:
            if k in found:
                payouts.append(found[k])
    except Exception as e:
        print(f"Error result {race_id}: {e}")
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
def extract_boat_payouts(rv):
    payouts = []
    if not rv:
        return payouts
    p_src = rv.get("payouts") if isinstance(rv.get("payouts"), dict) else rv
    mapping = [
        (["race_win", "win", "tansho"], "単勝"),
        (["race_place_show", "place_show", "place", "fukusho"], "複勝"),
        (["race_exacta", "exacta", "nirentan"], "2連単"),
        (["race_trio", "trio", "sanrenpuku"], "3連複"),
        (["race_trifecta", "trifecta", "sanrentan"], "3連単"),
        (["race_quinella_place", "quinella_place", "wide"], "ワイド")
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

    boat_list = collect_boat_races()
    if len(boat_list) > 0:
        save_race_json("boat.json", boat_list)

    mix_list = (jra_list + nar_list + boat_list)
    mix_list.sort(key=lambda x: x["time"])
    if len(mix_list) > 0:
        save_race_json("mix.json", mix_list[:48])

if __name__ == "__main__":
    main()
