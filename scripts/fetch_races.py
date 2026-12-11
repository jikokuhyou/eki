import os
import json
import datetime

OUTPUT_DIR = "race"

def save_race_json(filename, race_list):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, filename)
    jst = datetime.timezone(datetime.timedelta(hours=9))
    now_str = datetime.datetime.now(jst).strftime("%Y-%m-%d %H:%M:%S")
    payload = {
        "updated_at": now_str,
        "races": race_list
    }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

def generate_all():
    # JRAサンプル出力（実際にはここをスクレイピング処理に差し替えます）
    jra_races = [
        {
            "sport": "JRA",
            "venue": "中山",
            "rno": "11R",
            "title": "メイン重賞",
            "time": "15:25",
            "entries": [
                {"num": 1, "name": "サンプルホースA", "sub": "騎手A", "val": "486kg"},
                {"num": 2, "name": "サンプルホースB", "sub": "騎手B", "val": "502kg"}
            ]
        }
    ]
    save_race_json("jra.json", jra_races)

    # 競輪サンプル出力
    keirin_races = [
        {
            "sport": "KEIRIN",
            "venue": "立川",
            "rno": "11R",
            "title": "S級決勝",
            "time": "16:25",
            "entries": [
                {"num": 1, "name": "サンプル選手1", "sub": "S1", "val": "116.5"},
                {"num": 2, "name": "サンプル選手2", "sub": "S1", "val": "118.0"}
            ]
        }
    ]
    save_race_json("keirin.json", keirin_races)

if __name__ == "__main__":
    generate_all()
