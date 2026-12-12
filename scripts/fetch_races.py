<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>公営競技 統合発走・出走表モニター</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%;
    background-color: #0b0c10; color: #ffffff;
    font-family: "Hiragino Kaku Gothic ProN", "Noto Sans JP", "Meiryo", sans-serif;
    overflow: hidden; user-select: none;
  }
  #app {
    display: flex; flex-direction: column;
    width: 100vw; height: 100vh; padding: 8px 12px;
  }
  header {
    display: flex; justify-content: space-between; align-items: center;
    background-color: #161822; border-bottom: 2px solid #2c3142;
    padding: 6px 12px; border-radius: 7px; margin-bottom: 8px; flex-shrink: 0; gap: 8px;
  }
  .header-left { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; }
  .header-title { font-size: 1.05rem; font-weight: bold; color: #38bdf8; cursor: pointer; }
  .sport-bar { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
  .sp-btn {
    background: #232838; color: #cbd5e1; border: 1px solid #3d445c;
    padding: 4px 8px; border-radius: 5px; font-size: 0.78rem; font-weight: bold; cursor: pointer;
  }
  .sp-btn.active[data-sp="JRA"] { background: #15803d; border-color: #4ade80; color: #fff; }
  .sp-btn.active[data-sp="NAR"] { background: #b45309; border-color: #fbbf24; color: #fff; }
  .sp-btn.active[data-sp="KEIRIN"] { background: #be123c; border-color: #fb7185; color: #fff; }
  .sp-btn.active[data-sp="AUTO"] { background: #6d28d9; border-color: #c084fc; color: #fff; }
  .sp-btn.active[data-sp="BOAT"] { background: #0284c7; border-color: #38bdf8; color: #fff; }
  .sp-btn.active[data-sp="MIX"] { background: #0f766e; border-color: #2dd4bf; color: #fff; }
  .sp-btn.auto-on { background: #059669; border-color: #34d399; color: #fff; }
  .api-badge {
    font-size: 0.7rem; padding: 2px 6px; border-radius: 4px;
    background: #1e3a5f; color: #7dd3fc; border: 1px solid #0284c7;
  }
  .api-badge.fallback { background: #422006; color: #fdba74; border-color: #d97706; }
  .clock-area { text-align: right; cursor: pointer; flex-shrink: 0; }
  #clock-time { font-size: 1.35rem; font-weight: bold; color: #00e5ff; line-height: 1.1; }
  #clock-date { font-size: 0.72rem; color: #a0a8c0; }
  #control-panel {
    position: fixed; top: 58px; right: 14px; z-index: 100;
    background: rgba(22, 24, 34, 0.97); border: 1px solid #4a5268;
    border-radius: 8px; padding: 10px 12px; display: none;
    flex-direction: column; gap: 8px; max-width: 95vw;
  }
  #control-panel.visible { display: flex; }
  .ctrl-row { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }
  .ctrl-label { font-size: 0.78rem; color: #a0a8c0; min-width: 68px; }
  button, .file-btn {
    background: #252a3a; color: #fff; border: 1px solid #3d445c;
    padding: 5px 9px; border-radius: 5px; font-size: 0.78rem; cursor: pointer;
  }
  button.active { background: #007acc; border-color: #33aaff; font-weight: bold; }
  .main-grid {
    display: grid; grid-template-columns: 1.02fr 1.28fr;
    gap: 10px; flex: 1; min-height: 0;
  }
  .panel-left, .panel-right {
    background: #161822; border-radius: 7px; padding: 8px 10px;
    display: flex; flex-direction: column; min-height: 0;
  }
  .section-bar {
    display: flex; justify-content: space-between; align-items: center;
    padding-bottom: 5px; margin-bottom: 5px; border-bottom: 1px solid #2c3142;
    font-size: 0.84rem; color: #a0a8c0; flex-shrink: 0; gap: 6px;
  }
  .venue-tabs { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
  .v-tab {
    background: #232838; color: #cbd5e1; border: 1px solid #3d445c;
    padding: 2px 7px; border-radius: 4px; font-size: 0.74rem; font-weight: bold; cursor: pointer;
  }
  .v-tab.active { background: #0284c7; border-color: #38bdf8; color: #fff; }
  #race-list {
    display: flex; flex-direction: column; gap: 3px;
    flex: 1; min-height: 0; overflow-y: auto; scroll-behavior: smooth;
  }
  #race-list::-webkit-scrollbar { width: 5px; }
  #race-list::-webkit-scrollbar-thumb { background: #3d445c; border-radius: 3px; }
  .race-row {
    display: grid; grid-template-columns: 74px 44px 1fr 60px 70px;
    align-items: center; gap: 6px; background: #1e2130;
    border-radius: 5px; padding: 0 8px; border-left: 4px solid #3d445c;
    min-height: 36px; flex-shrink: 0; cursor: pointer;
  }
  .race-row.next-race {
    background: #272415; border-left-color: #ffd700;
    box-shadow: inset 0 0 0 1px rgba(255, 215, 0, 0.35);
  }
  .race-row.selected-race { outline: 1px solid #38bdf8; background: #1c2c44; }
  .venue-badge {
    font-size: 0.76rem; font-weight: bold; text-align: center;
    padding: 2px 4px; border-radius: 4px; background: #0284c7; color: #fff;
  }
  .venue-badge.JRA { background: #15803d; }
  .venue-badge.NAR { background: #b45309; }
  .venue-badge.KEIRIN { background: #be123c; }
  .venue-badge.AUTO { background: #6d28d9; }
  .r-num { font-size: 0.9rem; font-weight: bold; color: #e2e8f0; text-align: center; }
  .r-title-wrap { overflow: hidden; white-space: nowrap; }
  .r-title { display: inline-block; font-size: 0.86rem; font-weight: bold; }
  .race-row.next-race .r-title { color: #ffd700; }
  .r-time { font-size: 0.92rem; font-weight: bold; text-align: right; color: #38bdf8; }
  .race-row.next-race .r-time { color: #ffd700; }
  .r-status {
    font-size: 0.74rem; font-weight: bold; text-align: center;
    padding: 2px 4px; border-radius: 4px; background: #2d3348; color: #cbd5e1;
  }
  .r-status.hot { background: #b91c1c; color: #fff; }
  #lineup-container {
    display: grid; grid-template-columns: 1fr 1fr;
    gap: 8px; flex: 1; min-height: 0;
  }
  #lineup-container.single-mode { grid-template-columns: 1fr; }
  .race-card {
    background: #1b1f2e; border: 1px solid #2c3142; border-radius: 6px;
    padding: 6px 8px; display: flex; flex-direction: column; min-height: 0;
  }
  .card-head {
    display: flex; justify-content: space-between; align-items: center;
    padding-bottom: 4px; margin-bottom: 4px; border-bottom: 1px solid #2c3142;
    font-size: 0.82rem; font-weight: bold; flex-shrink: 0;
  }
  .boat-list {
    display: flex; flex-direction: column; gap: 2px;
    flex: 1; min-height: 0; overflow: hidden;
  }
  .boat-list.two-col {
    display: grid; grid-template-columns: 1fr 1fr; grid-auto-flow: row; gap: 3px;
  }
  .boat-row {
    display: grid; grid-template-columns: 22px 22px 1fr 48px 46px;
    align-items: center; gap: 3px; background: #131622;
    border-radius: 3px; padding: 0 4px; flex: 1; min-height: 0; font-size: 0.76rem;
  }
  .waku {
    width: 19px; height: 19px; line-height: 19px;
    text-align: center; font-weight: bold; border-radius: 3px; font-size: 0.76rem;
  }
  .waku-1 { background: #ffffff; color: #000000; border: 1px solid #999; }
  .waku-2 { background: #18181b; color: #ffffff; border: 1px solid #52525b; }
  .waku-3 { background: #dc2626; color: #ffffff; }
  .waku-4 { background: #2563eb; color: #ffffff; }
  .waku-5 { background: #eab308; color: #000000; }
  .waku-6 { background: #16a34a; color: #ffffff; }
  .waku-7 { background: #ea580c; color: #ffffff; }
  .waku-8 { background: #ec4899; color: #ffffff; }
  .waku-9 { background: #7e22ce; color: #ffffff; }
  .num-sub { font-size: 0.72rem; color: #94a3b8; text-align: center; font-weight: bold; }
  .racer-name { font-weight: bold; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .racer-class { font-size: 0.68rem; color: #94a3b8; text-align: center; white-space: nowrap; overflow: hidden; }
  .ex-time { font-weight: bold; color: #38bdf8; text-align: right; font-size: 0.72rem; }
  .ticker-wrap {
    margin-top: 8px; background: #161822; border-top: 2px solid #2c3142;
    border-radius: 6px; height: 28px; line-height: 28px;
    overflow: hidden; white-space: nowrap; flex-shrink: 0;
  }
  #ticker-text {
    display: inline-block; padding-left: 100%; font-size: 0.84rem; color: #e2e8f0;
    animation: tickerMove 22s linear 1;
  }
  @keyframes tickerMove {
    0% { transform: translateX(0); }
    100% { transform: translateX(-100%); }
  }
</style>
</head>
<body>
<div id="app">
  <header id="main-header">
    <div class="header-left">
      <span class="header-title" onclick="toggleControlPanel()">公営競技モニター</span>
      <div class="sport-bar">
        <button class="sp-btn active" data-sp="JRA" onclick="manualSelectSport('JRA')">JRA競馬</button>
        <button class="sp-btn" data-sp="NAR" onclick="manualSelectSport('NAR')">NAR地方</button>
        <button class="sp-btn" data-sp="KEIRIN" onclick="manualSelectSport('KEIRIN')">競輪</button>
        <button class="sp-btn" data-sp="AUTO" onclick="manualSelectSport('AUTO')">オート</button>
        <button class="sp-btn" data-sp="BOAT" onclick="manualSelectSport('BOAT')">BOAT</button>
        <button class="sp-btn" data-sp="MIX" onclick="manualSelectSport('MIX')">全競技MIX</button>
        <button class="sp-btn" id="btn-sport-auto" onclick="toggleSportAuto()">AUTO切替: OFF</button>
      </div>
      <span class="api-badge" id="api-status">準備中</span>
    </div>
    <div class="clock-area" onclick="toggleControlPanel()">
      <div id="clock-time">--:--:--</div>
      <div id="clock-date">----/--/--</div>
    </div>
  </header>

  <div id="control-panel">
    <div class="ctrl-row">
      <span class="ctrl-label">JSON読込</span>
      <label class="file-btn">ローカルJSON選択<input type="file" id="json-file-input" accept=".json" style="display:none" onchange="handleLocalJsonFile(this)"></label>
      <button onclick="reloadCurrentSport()">再読込</button>
      <span class="ctrl-label" style="margin-left:6px;">表示・巡回</span>
      <button onclick="setCardCount(1)">1R</button>
      <button onclick="setCardCount(2)">2R並置</button>
      <button id="btn-page-auto" class="active" onclick="togglePageAuto()">後半巡回: ON</button>
    </div>
    <div class="ctrl-row">
      <span class="ctrl-label">言語・音</span>
      <button onclick="setLangMode('AUTO')">AUTO</button>
      <button onclick="setLangMode('JP')">JP</button>
      <button onclick="setLangMode('EN')">EN</button>
      <button onclick="setLangMode('ZH')">ZH</button>
      <button onclick="setLangMode('KO')">KO</button>
      <button id="btn-voice" onclick="toggleVoice()">音声: OFF</button>
      <button id="btn-chime" onclick="toggleChime()">チャイム: ON</button>
    </div>
    <div class="ctrl-row">
      <span class="ctrl-label">時刻検証</span>
      <button onclick="shiftSimTime(-30)">-30分</button>
      <button onclick="shiftSimTime(30)">+30分</button>
      <button onclick="resetSimTime()">現在時刻</button>
    </div>
  </div>

  <div class="main-grid">
    <div class="panel-left">
      <div class="section-bar">
        <div class="venue-tabs" id="venue-tabs"></div>
        <span id="left-count">全R表示</span>
      </div>
      <div id="race-list"></div>
    </div>
    <div class="panel-right">
      <div class="section-bar">
        <span id="right-header">出走表・直前情報（枠・番・選手/馬名・級/騎手・タイム）</span>
        <span id="right-hint">行タップで切替</span>
      </div>
      <div id="lineup-container"></div>
    </div>
  </div>

  <div class="ticker-wrap">
    <div id="ticker-text">公営競技 統合発走モニター稼働中 ／ 上部ボタンで競技切替・会場タブで絞り込み・後半メイン自動巡回</div>
  </div>
</div>
<body>
<div id="app">
  <header id="main-header">
    <div class="header-left">
      <span class="header-title" onclick="toggleControlPanel()">公営競技モニター</span>
      <div class="sport-bar">
        <button class="sp-btn active" data-sp="JRA" onclick="manualSelectSport('JRA')">JRA競馬</button>
        <button class="sp-btn" data-sp="NAR" onclick="manualSelectSport('NAR')">NAR地方</button>
        <button class="sp-btn" data-sp="KEIRIN" onclick="manualSelectSport('KEIRIN')">競輪</button>
        <button class="sp-btn" data-sp="AUTO" onclick="manualSelectSport('AUTO')">オート</button>
        <button class="sp-btn" data-sp="BOAT" onclick="manualSelectSport('BOAT')">BOAT</button>
        <button class="sp-btn" data-sp="MIX" onclick="manualSelectSport('MIX')">全競技MIX</button>
        <button class="sp-btn" id="btn-sport-auto" onclick="toggleSportAuto()">AUTO切替: OFF</button>
      </div>
      <span class="api-badge" id="api-status">準備中</span>
    </div>
    <div class="clock-area" onclick="toggleControlPanel()">
      <div id="clock-time">--:--:--</div>
      <div id="clock-date">----/--/--</div>
    </div>
  </header>

  <div id="control-panel">
    <div class="ctrl-row">
      <span class="ctrl-label">JSON読込</span>
      <label class="file-btn">ローカルJSON選択<input type="file" id="json-file-input" accept=".json" style="display:none" onchange="handleLocalJsonFile(this)"></label>
      <button onclick="reloadCurrentSport()">再読込</button>
      <span class="ctrl-label" style="margin-left:6px;">表示・巡回</span>
      <button onclick="setCardCount(1)">1R</button>
      <button onclick="setCardCount(2)">2R並置</button>
      <button id="btn-page-auto" class="active" onclick="togglePageAuto()">後半巡回: ON</button>
    </div>
    <div class="ctrl-row">
      <span class="ctrl-label">言語・音</span>
      <button onclick="setLangMode('AUTO')">AUTO</button>
      <button onclick="setLangMode('JP')">JP</button>
      <button onclick="setLangMode('EN')">EN</button>
      <button onclick="setLangMode('ZH')">ZH</button>
      <button onclick="setLangMode('KO')">KO</button>
      <button id="btn-voice" onclick="toggleVoice()">音声: OFF</button>
      <button id="btn-chime" onclick="toggleChime()">チャイム: ON</button>
    </div>
    <div class="ctrl-row">
      <span class="ctrl-label">時刻検証</span>
      <button onclick="shiftSimTime(-30)">-30分</button>
      <button onclick="shiftSimTime(30)">+30分</button>
      <button onclick="resetSimTime()">現在時刻</button>
    </div>
  </div>

  <div class="main-grid">
    <div class="panel-left">
      <div class="section-bar">
        <div class="venue-tabs" id="venue-tabs"></div>
        <span id="left-count">全R表示</span>
      </div>
      <div id="race-list"></div>
    </div>
    <div class="panel-right">
      <div class="section-bar">
        <span id="right-header">出走表・直前情報（枠・番・選手/馬名・級/騎手・タイム）</span>
        <span id="right-hint">行タップで切替</span>
      </div>
      <div id="lineup-container"></div>
    </div>
  </div>

  <div class="ticker-wrap">
    <div id="ticker-text">公営競技 統合発走モニター稼働中 ／ 上部ボタンで競技切替・会場タブで絞り込み・後半メイン自動巡回</div>
  </div>
</div>
<script>
  var ADMIN_PASS = "1234";
  var isAdminUnlocked = false;

  var state = {
    sport: "JRA",
    sportAuto: false,
    pageAuto: true,
    pageStep: 0,
    selectedVenue: "ALL",
    cardCount: 2,
    langMode: "AUTO",
    curLang: "JP",
    voiceOn: false,
    chimeOn: true,
    simOffsetMin: 0,
    selectedIdx: 0,
    races: new Array()
  };

  var SPORT_META = {
    JRA:    { label: "JRA 中央競馬", file: "jra.json",    count: 16, subLabel: "馬体重" },
    NAR:    { label: "NAR 地方競馬", file: "nar.json",    count: 12, subLabel: "馬体重" },
    KEIRIN: { label: "KEIRIN 競輪",  file: "keirin.json", count: 9,  subLabel: "競走得点" },
    AUTO:   { label: "AUTO オート",  file: "auto.json",   count: 8,  subLabel: "試走" },
    BOAT:   { label: "BOAT RACE",    file: "boat.json",   count: 6,  subLabel: "展示" },
    MIX:    { label: "全競技 MIX",   file: "mix.json",    count: 8,  subLabel: "直前値" }
  };

  var JCD_MAP = {
    "01": "桐生", "02": "戸田", "03": "江戸川", "04": "平和島", "05": "多摩川", "06": "浜名湖",
    "07": "蒲郡", "08": "常滑", "09": "津", "10": "三国", "11": "びわこ", "12": "住之江",
    "13": "尼崎", "14": "鳴門", "15": "丸亀", "16": "児島", "17": "宮島", "18": "徳山",
    "19": "下関", "20": "若松", "21": "芦屋", "22": "福岡", "23": "唐津", "24": "大村"
  };

  function pad2(n) { return (n < 10 ? "0" : "") + n; }
  function getNowDate() {
    var d = new Date();
    d.setMinutes(d.getMinutes() + state.simOffsetMin);
    return d;
  }

  function calcHorseWaku(num, total) {
    if (total <= 8) return num;
    var base = Math.floor(total / 8);
    var rem = total % 8;
    var cur = 0;
    for (var w = 1; w <= 8; w++) {
      var cap = base + (w > (8 - rem) ? 1 : 0);
      cur += cap;
      if (num <= cur) return w;
    }
    return 8;
  }

  function buildSportFallback(spKey) {
    var list = new Array();
    var now = getNowDate();
    var baseMin = now.getHours() * 60 + Math.floor(now.getMinutes() / 10) * 10;
    var samples = {
      JRA:    { venues: "中山,阪神,中京", titles: "3歳未勝利,特別戦,メイン重賞,最終レース", names: "ドウデュース,イクイノックス,リバティアイランド,ジャスティンパレス,タイトルホルダー,スターズオンアース", info: "502kg" },
      NAR:    { venues: "大井,川崎,船橋,浦和", titles: "C2選抜,B3特別,メイン重賞,ファイナル", names: "ミックファイア,イグナイター,ウシュバテソーロ,デルマソトガケ,キングズソード,メイショウハリオ", info: "488kg" },
      KEIRIN: { venues: "立川,京王閣,川崎,平塚,小倉", titles: "A級予選,S級予選,S級特選,決勝戦", names: "古性 優作,脇本 雄太,松浦 悠士,郡司 浩平,清水 裕友,深谷 知広,新山 響平,佐藤 慎太郎,眞杉 匠", info: "115.4" },
      AUTO:   { venues: "川口,伊勢崎,浜松,飯塚,山陽", titles: "予選,準々決勝,準決勝戦,優勝戦", names: "青山 周平,鈴木 圭一郎,高橋 貢,中村 雅人,荒尾 聡,永井 大介,金子 大輔,早川 清太郎", info: "3.28" },
      BOAT:   { venues: "平和島,住之江,大村,戸田,蒲郡,丸亀", titles: "予選特賞,準優勝戦,優勝戦,特選,一般戦,ドリーム", names: "峰 竜太,毒島 誠,桐生 順平,馬場 貴也,池田 浩二,茅原 悠紀", info: "A1" }
    };

    for (var i = 0; i < 12; i++) {
      var curSp = (spKey === "MIX") ? ("JRA,NAR,KEIRIN,AUTO,BOAT".split(",").at(i % 5)) : spKey;
      var cfg = Reflect.get(samples, curSp);
      var meta = Reflect.get(SPORT_META, curSp);
      var vArr = cfg.venues.split(",");
      var tArr = cfg.titles.split(",");
      var nArr = cfg.names.split(",");
      var tMin = baseMin + (i * 10) + 5;
      if (curSp === "JRA") tMin = (9 * 60 + 50) + (i * 15);
      var hh = Math.floor((tMin / 60) % 24);
      var mm = tMin % 60;
      var entries = new Array();
      var cnt = meta.count;
      for (var k = 1; k <= cnt; k++) {
        var waku = (curSp === "JRA" || curSp === "NAR") ? calcHorseWaku(k, cnt) : k;
        var valStr = cfg.info;
        if (curSp === "BOAT") valStr = (6.68 + ((i + k) % 8) * 0.02).toFixed(2);
        if (curSp === "AUTO") valStr = (3.26 + ((i + k) % 7) * 0.01).toFixed(2);
        if (curSp === "KEIRIN") valStr = (108.5 + ((i + k) % 9) * 1.1).toFixed(1);
        entries.push({
          waku: waku, num: k,
          name: nArr.at((i + k) % nArr.length),
          sub: (curSp === "JRA" || curSp === "NAR") ? "騎手" + k : meta.subLabel,
          val: valStr
        });
      }
      list.push({
        sport: curSp, venue: vArr.at(i % vArr.length),
        rno: (Math.floor(i / 2) + 1) + "R", title: tArr.at(i % tArr.length),
        time: pad2(hh) + ":" + pad2(mm), minVal: hh * 60 + mm, entries: entries
      });
    }
    return list;
  }

  function reloadCurrentSport() {
    var badge = document.getElementById("api-status");
    var meta = Reflect.get(SPORT_META, state.sport);
    badge.textContent = "読込中...";
    badge.className = "api-badge";

    if (state.sport === "BOAT") {
      var base = "https:" + "//boatraceopenapi.github.io";
      Promise.all([
        fetch(base + "/programs/v2/today.json").then(function(r) { return r.json(); }),
        fetch(base + "/previews/v2/today.json").then(function(r) { return r.json(); }).catch(function() { return null; })
      ]).then(function(res) {
        var parsed = parseBoatApi(res.at(0), res.at(1));
        if (parsed.length > 0) {
          state.races = parsed;
          badge.textContent = "BOAT LIVE API";
        } else {
          state.races = buildSportFallback("BOAT");
          badge.textContent = "BOAT デモ表示";
          badge.className = "api-badge fallback";
        }
        renderAll();
      }).catch(function() {
        state.races = buildSportFallback("BOAT");
        badge.textContent = "BOAT デモ表示";
        badge.className = "api-badge fallback";
        renderAll();
      });
    } else {
      fetch("./" + meta.file + "?v=" + Date.now()).then(function(r) {
        if (!r.ok) throw new Error("no local file");
        return r.json();
      }).then(function(json) {
        state.races = normalizeUniversalJson(json, state.sport);
        badge.textContent = meta.file + " 読込済";
        renderAll();
      }).catch(function() {
        state.races = buildSportFallback(state.sport);
        badge.textContent = meta.label + " デモ表示";
        badge.className = "api-badge fallback";
        renderAll();
      });
    }
  }

  function handleLocalJsonFile(input) {
    var file = input.files && input.files.item(0);
    if (!file) return;
    var reader = new FileReader();
    reader.onload = function(e) {
      try {
        var json = JSON.parse(e.target.result);
        state.races = normalizeUniversalJson(json, state.sport);
        state.selectedIdx = 0;
        var badge = document.getElementById("api-status");
        badge.textContent = "手動JSON: " + file.name;
        badge.className = "api-badge";
        renderAll();
      } catch (err) {
        alert("JSON形式の解析に失敗しました");
      }
    };
    reader.readAsText(file);
  }

  function normalizeUniversalJson(json, defaultSport) {
    var arr = Array.isArray(json) ? json : (json.races || new Array());
    var out = new Array();
    for (var i = 0; i < arr.length; i++) {
      var item = arr.at(i);
      var sp = item.sport || defaultSport;
      var dl = String(item.time || "12:00").slice(-5);
      var pt = dl.split(":");
      var minVal = Number(pt.at(0)) * 60 + Number(pt.at(1));
      var src = item.entries || item.boats || new Array();
      var entries = new Array();
      for (var k = 0; k < src.length; k++) {
        var en = src.at(k);
        var num = Number(en.num || en.waku || (k + 1));
        var waku = Number(en.waku || ((sp === "JRA" || sp === "NAR") ? calcHorseWaku(num, src.length) : num));
        entries.push({
          waku: waku, num: num,
          name: en.name || ("選手/馬" + num),
          sub: en.sub || en.cls || "",
          val: en.val || en.ex || "-"
        });
      }
      out.push({
        sport: sp, venue: item.venue || "会場",
        rno: item.rno || ((i + 1) + "R"),
        title: item.title || "一般戦",
        time: dl, minVal: minVal, entries: entries
      });
    }
    out.sort(function(a, b) { return a.minVal - b.minVal; });
    return out.length > 0 ? out : buildSportFallback(defaultSport);
  }

  function parseBoatApi(progData, prevData) {
    var out = new Array();
    if (!progData || !progData.programs) return out;
    var pList = progData.programs;
    var vList = (prevData && prevData.previews) ? prevData.previews : new Array();
    for (var i = 0; i < pList.length; i++) {
      var p = pList.at(i);
      var jcd = pad2(Number(p.race_stadium_number || 1));
      var vName = Reflect.get(JCD_MAP, jcd) || ("場" + jcd);
      var dl = String(p.race_closed_at || "12:00").slice(-5);
      var pt = dl.split(":");
      var minVal = Number(pt.at(0)) * 60 + Number(pt.at(1));
      var prevMatch = null;
      for (var k = 0; k < vList.length; k++) {
        var pv = vList.at(k);
        if (Number(pv.race_stadium_number) === Number(p.race_stadium_number) && Number(pv.race_number) === Number(p.race_number)) {
          prevMatch = pv; break;
        }
      }
      var entries = new Array();
      var bSrc = p.boats || new Array();
      for (var b = 0; b < 6; b++) {
        var bd = bSrc.at(b) || {};
        var exVal = "--.--";
        if (prevMatch && prevMatch.boats && prevMatch.boats.at(b) && prevMatch.boats.at(b).racer_exhibition_time) {
          exVal = Number(prevMatch.boats.at(b).racer_exhibition_time).toFixed(2);
        }
        entries.push({
          waku: b + 1, num: b + 1,
          name: bd.racer_name || ("選手" + (b + 1)),
          sub: bd.racer_class_number || "A1",
          val: exVal
        });
      }
      out.push({
        sport: "BOAT", venue: vName, rno: (p.race_number || 1) + "R",
        title: p.race_title || "一般戦", time: dl, minVal: minVal, entries: entries
      });
    }
    out.sort(function(a, b) { return a.minVal - b.minVal; });
    return out;
  }
  function renderVenueTabs() {
    var wrap = document.getElementById("venue-tabs");
    if (!wrap) return;
    var venues = new Array("ALL");
    for (var i = 0; i < state.races.length; i++) {
      var v = state.races.at(i).venue;
      if (v && venues.indexOf(v) === -1) {
        venues.push(v);
      }
    }
    if (venues.indexOf(state.selectedVenue) === -1) {
      state.selectedVenue = "ALL";
    }
    wrap.innerHTML = "";
    for (var k = 0; k < venues.length; k++) {
      var vName = venues.at(k);
      var btn = document.createElement("button");
      btn.className = "v-tab" + (vName === state.selectedVenue ? " active" : "");
      btn.textContent = (vName === "ALL") ? "全場" : vName;
      btn.setAttribute("data-venue", vName);
      btn.onclick = function() {
        state.selectedVenue = this.getAttribute("data-venue");
        state.selectedIdx = 0;
        state.pageStep = 0;
        renderAll();
      };
      wrap.appendChild(btn);
    }
  }

  function getOrderedRaces() {
    var now = getNowDate();
    var nowMin = now.getHours() * 60 + now.getMinutes();
    var upcoming = new Array();
    var finished = new Array();
    for (var i = 0; i < state.races.length; i++) {
      var r = state.races.at(i);
      if (state.selectedVenue !== "ALL" && r.venue !== state.selectedVenue) {
        continue;
      }
      if (r.minVal >= nowMin) {
        upcoming.push(r);
      } else {
        finished.push(r);
      }
    }
    return upcoming.concat(finished);
  }

  function renderAll() {
    renderVenueTabs();
    var now = getNowDate();
    var nowMin = now.getHours() * 60 + now.getMinutes();
    var ordered = getOrderedRaces();
    var listEl = document.getElementById("race-list");
    listEl.innerHTML = "";
    document.getElementById("left-count").textContent = ordered.length + "R";

    var firstUpcoming = -1;
    for (var i = 0; i < ordered.length; i++) {
      var r = ordered.at(i);
      if (firstUpcoming === -1 && r.minVal >= nowMin) firstUpcoming = i;
      var row = document.createElement("div");
      row.className = "race-row";
      if (i === firstUpcoming) row.className += " next-race";
      if (i === state.selectedIdx) row.className += " selected-race";
      row.setAttribute("data-idx", String(i));
      row.onclick = function() {
        state.pageAuto = false;
        var pBtn = document.getElementById("btn-page-auto");
        if (pBtn) { pBtn.textContent = "後半巡回: OFF"; pBtn.classList.remove("active"); }
        state.selectedIdx = Number(this.getAttribute("data-idx"));
        renderAll();
      };
      var diff = r.minVal - nowMin;
      var stText = diff < 0 ? "締切" : (diff <= 5 ? "まもなく" : diff + "分前");
      var stCls = (diff >= 0 && diff <= 5) ? "r-status hot" : "r-status";
      row.innerHTML =
        "<span class='venue-badge " + r.sport + "'>" + r.venue + "</span>" +
        "<span class='r-num'>" + r.rno + "</span>" +
        "<div class='r-title-wrap'><span class='r-title'>" + r.title + "</span></div>" +
        "<span class='r-time'>" + r.time + "</span>" +
        "<span class='" + stCls + "'>" + stText + "</span>";
      listEl.appendChild(row);
    }
    renderLineup(ordered);
  }

  function renderLineup(ordered) {
    var box = document.getElementById("lineup-container");
    box.innerHTML = "";
    box.className = state.cardCount === 1 ? "single-mode" : "";
    for (var c = 0; c < state.cardCount; c++) {
      var idx = (state.selectedIdx + c) % Math.max(1, ordered.length);
      var r = ordered.at(idx);
      if (!r) continue;
      var card = document.createElement("div");
      card.className = "race-card";
      var head = "<div class='card-head'><span>" + r.venue + " " + r.rno + " " + r.title + "</span><span style='color:#ffd700;'>締切 " + r.time + "</span></div>";
      var listCls = r.entries.length >= 11 ? "boat-list two-col" : "boat-list";
      var rowsHtml = "<div class='" + listCls + "'>";
      for (var b = 0; b < r.entries.length; b++) {
        var bt = r.entries.at(b);
        rowsHtml +=
          "<div class='boat-row'>" +
          "<span class='waku waku-" + bt.waku + "'>" + bt.waku + "</span>" +
          "<span class='num-sub'>" + bt.num + "</span>" +
          "<span class='racer-name'>" + bt.name + "</span>" +
          "<span class='racer-class'>" + bt.sub + "</span>" +
          "<span class='ex-time'>" + bt.val + "</span>" +
          "</div>";
      }
      rowsHtml += "</div>";
      card.innerHTML = head + rowsHtml;
      box.appendChild(card);
    }
  }

  function togglePageAuto() {
    state.pageAuto = !state.pageAuto;
    var btn = document.getElementById("btn-page-auto");
    btn.textContent = "後半巡回: " + (state.pageAuto ? "ON" : "OFF");
    btn.classList.toggle("active", state.pageAuto);
  }

  function rotateRaceWindow() {
    if (!state.pageAuto) return;
    var ordered = getOrderedRaces();
    if (ordered.length <= 6) return;
    var mainIdx = Math.max(0, ordered.length - 6);
    for (var i = 0; i < ordered.length; i++) {
      if (ordered.at(i).rno === "10R" || ordered.at(i).rno === "11R") {
        mainIdx = i;
        break;
      }
    }
    state.pageStep = (state.pageStep + 1) % 2;
    state.selectedIdx = (state.pageStep === 0) ? 0 : mainIdx;
    renderAll();
    var listEl = document.getElementById("race-list");
    var targetRow = listEl.children.item(state.selectedIdx);
    if (targetRow) {
      listEl.scrollTop = targetRow.offsetTop - listEl.offsetTop;
    }
  }

  function applySportChange(sp) {
    state.sport = sp;
    state.selectedVenue = "ALL";
    state.selectedIdx = 0;
    state.pageStep = 0;
    var btns = document.querySelectorAll(".sport-bar .sp-btn");
    for (var i = 0; i < btns.length; i++) {
      var b = btns.item(i);
      if (b.hasAttribute("data-sp")) {
        b.classList.toggle("active", b.getAttribute("data-sp") === sp);
      }
    }
    reloadCurrentSport();
  }

  function manualSelectSport(sp) {
    state.sportAuto = false;
    var autoBtn = document.getElementById("btn-sport-auto");
    autoBtn.textContent = "AUTO切替: OFF";
    autoBtn.classList.remove("auto-on");
    applySportChange(sp);
  }

  function toggleSportAuto() {
    state.sportAuto = !state.sportAuto;
    var autoBtn = document.getElementById("btn-sport-auto");
    autoBtn.textContent = "AUTO切替: " + (state.sportAuto ? "ON" : "OFF");
    autoBtn.classList.toggle("auto-on", state.sportAuto);
  }

  function rotateSportAuto() {
    if (!state.sportAuto) return;
    var order = "JRA,NAR,KEIRIN,AUTO,BOAT".split(",");
    var nextIdx = (order.indexOf(state.sport) + 1) % order.length;
    applySportChange(order.at(nextIdx));
  }

  function setCardCount(n) { state.cardCount = n; renderAll(); }
  function setLangMode(m) { state.langMode = m; updateTicker(); }
  function toggleVoice() {
    state.voiceOn = !state.voiceOn;
    document.getElementById("btn-voice").textContent = "音声: " + (state.voiceOn ? "ON" : "OFF");
  }
  function toggleChime() {
    state.chimeOn = !state.chimeOn;
    document.getElementById("btn-chime").textContent = "チャイム: " + (state.chimeOn ? "ON" : "OFF");
  }
  function shiftSimTime(m) { state.simOffsetMin += m; updateClock(); renderAll(); }
  function resetSimTime() { state.simOffsetMin = 0; updateClock(); renderAll(); }

  function updateTicker() {
    var tEl = document.getElementById("ticker-text");
    var msgs = {
      JP: "公営競技 統合モニター稼働中（JRA・NAR・競輪・オート・BOAT 上部ボタンで即切替／会場タブ絞り込み／後半メイン巡回）",
      EN: "Multi-Race Monitor Active (Instant Sport Switch / Venue Filter Tabs / Main Race Auto-Rotation)",
      ZH: "公营竞技综合看板运行中（顶部按钮即时切换／场馆标签筛选／主赛自动轮播）",
      KO: "공영 경기 통합 모니터 가동 중 (상단 버튼 즉시 전환 / 경기장 탭 필터 / 메인 경주 자동 순환)"
    };
    tEl.textContent = Reflect.get(msgs, state.curLang) || msgs.JP;
  }

  function updateClock() {
    var d = getNowDate();
    document.getElementById("clock-time").textContent = pad2(d.getHours()) + ":" + pad2(d.getMinutes()) + ":" + pad2(d.getSeconds());
    document.getElementById("clock-date").textContent = d.getFullYear() + "/" + pad2(d.getMonth() + 1) + "/" + pad2(d.getDate());
  }

  var hideTimer = null;
  function toggleControlPanel() {
    var cp = document.getElementById("control-panel");
    if (!isAdminUnlocked) {
      var input = prompt("管理者パスワードを入力してください");
      if (input !== ADMIN_PASS) {
        if (input !== null) alert("パスワードが違います");
        return;
      }
      isAdminUnlocked = true;
    }
    cp.classList.toggle("visible");
    clearTimeout(hideTimer);
    if (cp.classList.contains("visible")) {
      hideTimer = setTimeout(function() { cp.classList.remove("visible"); }, 8000);
    }
  }

  document.addEventListener("contextmenu", function(e) { e.preventDefault(); });
  document.addEventListener("keydown", function(e) {
    if (e.key === "F12" || (e.ctrlKey && e.shiftKey && e.key === "I") || (e.ctrlKey && e.key === "u")) {
      e.preventDefault();
    }
  });

  document.getElementById("ticker-text").addEventListener("animationend", function() {
    if (state.langMode === "AUTO") {
      var order = "JP,EN,ZH,KO".split(",");
      state.curLang = order.at((order.indexOf(state.curLang) + 1) % order.length);
    } else {
      state.curLang = state.langMode;
    }
    updateTicker();
    this.style.animation = "none";
    void this.offsetWidth;
    this.style.animation = "tickerMove 22s linear 1";
  });

  setInterval(updateClock, 1000);
  setInterval(rotateRaceWindow, 15000);
  setInterval(rotateSportAuto, 25000);
  setInterval(reloadCurrentSport, 1800000);
  updateClock();
  reloadCurrentSport();
</script>
</body>
</html>
