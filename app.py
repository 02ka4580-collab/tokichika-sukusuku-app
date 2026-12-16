import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="ときちか日誌",
    page_icon="🧸",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        #MainMenu, footer, header { visibility: hidden; height: 0; }
        .stApp { background-color: #FFFBF4; }
        .block-container {
            padding: 0.3rem 0 0 0 !important;
            max-width: 100% !important;
        }
        iframe {
            border: none !important;
            width: 100% !important;
            display: block !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

GAS_WEB_APP_URL = "https://script.google.com/macros/s/AKfycbzuQEtnG4ekYMZXzC8fQy5E3G3k5b94C9_SBaLwWhehqSh9-kx3eq3bhFki2u6BK0ozu/exec"


def fetch_cloud_payload(url: str) -> dict:
  sep = "&" if "?" in url else "?"
  target = f"{url}{sep}t=1"
  req = Request(target, headers={"User-Agent": "Mozilla/5.0"})
  with urlopen(req, timeout=15) as resp:
    raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def push_cloud_payload(url: str, payload_obj: dict) -> dict:
  body_bytes = json.dumps({"payload": payload_obj}, ensure_ascii=False).encode(
      "utf-8"
  )
  req = Request(
      url,
      data=body_bytes,
      headers={
          "Content-Type": "text/plain;charset=utf-8",
          "User-Agent": "Mozilla/5.0",
      },
      method="POST",
  )
  with urlopen(req, timeout=15) as resp:
    raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


# クエリパラメータ経由でPython側からGAS通信を実行するブリッジ
q_action = st.query_params.get("sync_action", "")
q_data = st.query_params.get("sync_payload", "")

if q_action in ("pull", "push"):
  try:
    if q_action == "pull":
      res = fetch_cloud_payload(GAS_WEB_APP_URL)
      result_json = json.dumps(res, ensure_ascii=False)
    else:
      parsed_payload = json.loads(q_data) if q_data else {}
      res = push_cloud_payload(GAS_WEB_APP_URL, parsed_payload)
      result_json = json.dumps(res, ensure_ascii=False)
  except Exception as e:
    result_json = json.dumps(
        {"ok": False, "error": str(e)}, ensure_ascii=False
    )

  st.markdown(
      f'<textarea id="py-sync-result" style="display:none;">{result_json}</textarea>',
      unsafe_allow_html=True,
  )


APP_HTML = r"""
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<link href="https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #FFFBF4;
    --card: #FFFFFF;
    --ink: #3E2F26;
    --muted: #8C7A6B;
    --line: #F0E4D4;
    --accent: #FF964F;
    --accent-dark: #E87A30;
    --shadow: 0 6px 18px rgba(120, 82, 45, 0.08);
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html, body {
    margin: 0; padding: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: 'M PLUS Rounded 1c', -apple-system, BlinkMacSystemFont, sans-serif;
    font-size: 14px;
    overflow-x: hidden;
  }

  .app-shell {
    max-width: 540px;
    margin: 0 auto;
    padding: 12px 12px 64px 12px;
  }

  .top-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: linear-gradient(135deg, #FFE484 0%, #FFB76B 100%);
    border-radius: 18px;
    padding: 10px 12px;
    margin-bottom: 0;
    box-shadow: 0 4px 12px rgba(255, 160, 80, 0.22);
    position: relative;
    z-index: 15;
    gap: 6px;
  }
  .header-left { display: flex; align-items: center; gap: 6px; min-width: 0; }
  .header-title {
    font-size: 17px; font-weight: 800; color: #4A2D16;
    letter-spacing: 0.02em; margin: 0; white-space: nowrap;
  }
  .header-right { display: flex; align-items: center; gap: 5px; flex-shrink: 0; }
  .age-pill {
    background: rgba(255, 255, 255, 0.92);
    color: #C85A17; font-size: 10.5px; font-weight: 800;
    padding: 4px 9px; border-radius: 999px; white-space: nowrap;
  }
  .sync-pill-btn {
    border: none;
    background: rgba(255, 255, 255, 0.95);
    color: #3E2F26;
    font-family: inherit;
    font-size: 10.5px;
    font-weight: 800;
    padding: 4px 9px;
    border-radius: 999px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    box-shadow: 0 2px 5px rgba(0,0,0,0.08);
  }
  .sync-dot {
    width: 7px; height: 7px; border-radius: 50%;
    background: #BBB; display: inline-block;
  }
  .sync-dot.ok { background: #2ECC71; }
  .sync-dot.busy { background: #F39C12; }
  .sync-dot.err { background: #E74C3C; }

  .storybook-nav-wrap {
    position: relative;
    padding: 0 6px 12px 6px;
    margin-top: -2px;
    margin-bottom: 4px;
  }
  .top-sticky-nav {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 6px;
    align-items: start;
    position: relative;
    z-index: 10;
  }
  .top-tab {
    border: none;
    cursor: pointer;
    padding: 8px 4px 10px 4px;
    border-radius: 0 0 15px 15px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;
    font-family: inherit;
    font-size: 10px;
    font-weight: 800;
    color: var(--ink);
    min-height: 52px;
    box-shadow: 0 4px 8px rgba(90, 60, 30, 0.12);
    transition: min-height 0.26s cubic-bezier(0.22, 1.25, 0.36, 1), padding-top 0.22s, box-shadow 0.2s;
    position: relative;
    touch-action: pan-x;
  }
  .top-tab::after {
    content: "";
    width: 18px;
    height: 3px;
    border-radius: 999px;
    background: rgba(62, 47, 38, 0.18);
    margin-top: 2px;
  }
  .top-tab svg { width: 20px; height: 20px; }
  .top-tab.active {
    min-height: 68px;
    padding-top: 14px;
    box-shadow: 0 8px 16px rgba(90, 60, 30, 0.18);
  }
  .top-tab[data-tab="cal"]    { background: #FFE28A; }
  .top-tab[data-tab="meal"]   { background: #FFB997; }
  .top-tab[data-tab="sched"]  { background: #A8E6CF; }
  .top-tab[data-tab="growth"] { background: #A9D6FF; }
  .top-tab[data-tab="photo"]  { background: #FBC2D9; }

  .card {
    background: var(--card);
    border-radius: 18px;
    padding: 14px;
    margin-bottom: 12px;
    box-shadow: var(--shadow);
    border: 1px solid var(--line);
  }
  .section-title {
    display: flex; align-items: center; gap: 6px;
    font-size: 14px; font-weight: 800; color: var(--ink);
    margin: 0 0 10px 0;
  }
  .btn-primary {
    width: 100%; border: none;
    background: linear-gradient(180deg, #FFA559 0%, #F27D32 100%);
    color: #fff; font-family: inherit; font-weight: 800; font-size: 14px;
    padding: 11px 14px; border-radius: 14px; cursor: pointer;
    box-shadow: 0 4px 10px rgba(242, 125, 50, 0.25);
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  }
  .btn-primary:active { transform: translateY(1px); }
  .btn-soft {
    border: 1.5px solid var(--line); background: #FFF9F0; color: var(--ink);
    font-family: inherit; font-weight: 700; font-size: 12px;
    padding: 7px 11px; border-radius: 12px; cursor: pointer;
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
  }
  .seg-group {
    display: flex; background: #F6EFE6; border-radius: 12px;
    padding: 3px; gap: 3px; margin-bottom: 10px;
  }
  .seg-btn {
    flex: 1; border: none; background: transparent; color: var(--muted);
    font-family: inherit; font-weight: 800; font-size: 12px;
    padding: 7px 4px; border-radius: 9px; cursor: pointer; transition: all 0.15s;
  }
  .seg-btn.active {
    background: #fff; color: var(--accent-dark);
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
  }
  .field-label {
    display: block; font-size: 11px; font-weight: 800;
    color: var(--muted); margin-bottom: 4px;
  }
  .text-input, .select-only, .diary-textarea {
    width: 100%; border: 1.5px solid #EADBC8; border-radius: 11px;
    padding: 0 10px; font-family: inherit; font-size: 13px; font-weight: 700;
    color: var(--ink); background: #FFFEFC; outline: none;
  }
  .text-input::placeholder { color: #BFAEA0; font-weight: 500; }
  .text-input, .select-only { height: 40px; }
  .diary-textarea { padding: 10px; min-height: 76px; resize: vertical; line-height: 1.6; }
  .text-input:focus, .select-only:focus, .diary-textarea:focus { border-color: var(--accent); }
  .select-only {
    appearance: none; -webkit-appearance: none;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%238C7A6B' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'%3E%3C/polyline%3E%3C/svg%3E");
    background-repeat: no-repeat; background-position: right 8px center; padding-right: 24px;
  }

  .page { display: none; }
  .page.active { display: block; animation: fadeIn 0.2s ease; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

  .cal-nav {
    display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;
  }
  .cal-month-label { font-size: 15px; font-weight: 800; }
  .cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 3px; }
  .cal-dow { text-align: center; font-size: 10px; font-weight: 800; padding: 4px 0; color: var(--muted); }
  .cal-dow.sun { color: #E56B6F; }
  .cal-dow.sat { color: #5B9BD5; }
  .cal-cell {
    min-height: 64px; background: #FFFDF9; border: 1px solid #F2E7D8;
    border-radius: 10px; padding: 3px; cursor: pointer;
    display: flex; flex-direction: column; gap: 2px; overflow: hidden;
  }
  .cal-cell.other { opacity: 0.35; }
  .cal-cell.today { border: 1.5px solid var(--accent); background: #FFF5EA; }
  .cal-cell.selected { border: 2px solid #E87A30; box-shadow: 0 0 0 2px rgba(255,150,79,0.18); }
  .cal-day-num { font-size: 11px; font-weight: 800; line-height: 1.1; padding-left: 2px; }
  .cal-day-num.sun { color: #E56B6F; }
  .cal-day-num.sat { color: #5B9BD5; }
  .tt-pill {
    font-size: 9px; font-weight: 800; padding: 1px 4px; border-radius: 4px;
    color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .tt-pill.ev { background: #FF8C69; }
  .tt-pill.meal { background: #74C69D; }
  .tt-pill.pic { background: #F08CAE; }

  .week-row {
    display: flex; align-items: center; gap: 10px; padding: 10px;
    border-radius: 12px; background: #FFFDF9; border: 1px solid var(--line);
    margin-bottom: 6px; cursor: pointer;
  }
  .week-row.selected { border: 2px solid var(--accent); background: #FFF6EC; }
  .week-date-box { width: 46px; text-align: center; font-weight: 800; font-size: 12px; flex-shrink: 0; }

  .diary-sheet {
    background: #FFFEFA;
    border: 2px solid #F5E1C8;
    border-radius: 20px;
    padding: 14px;
    background-image: radial-gradient(#F3E5D2 1px, transparent 1px);
    background-size: 16px 16px;
  }
  .diary-header-bar {
    display: flex; align-items: center; justify-content: space-between;
    background: #FFF4E2; border-radius: 14px; padding: 8px 10px; margin-bottom: 12px;
  }
  .diary-date-big { font-size: 15px; font-weight: 800; color: #5A3820; }
  .photo-grid {
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-bottom: 8px;
  }
  .polaroid {
    background: #fff; padding: 6px 6px 12px 6px; border-radius: 10px;
    box-shadow: 0 4px 10px rgba(90, 60, 30, 0.12); position: relative;
  }
  .polaroid img {
    width: 100%; height: 120px; object-fit: cover; border-radius: 6px; display: block;
  }
  .polaroid-del {
    position: absolute; top: 8px; right: 8px; border: none;
    background: rgba(62,47,38,0.72); color: #fff; font-size: 10px; font-weight: 800;
    border-radius: 999px; padding: 2px 7px; cursor: pointer;
  }
  .diary-block {
    background: rgba(255,255,255,0.92); border: 1px solid #F0E1CE;
    border-radius: 14px; padding: 10px 12px; margin-bottom: 10px;
  }
  .diary-block-title {
    font-size: 12px; font-weight: 800; color: #C85A17;
    margin-bottom: 6px; display: flex; align-items: center; gap: 5px;
  }
  .mini-tl-row {
    display: flex; align-items: center; gap: 8px; font-size: 12px;
    padding: 4px 0; border-bottom: 1px dashed #F1E5D6;
  }
  .mini-tl-row:last-child { border-bottom: none; }

  .meal-cat-group { margin-bottom: 10px; }
  .meal-row {
    display: grid;
    grid-template-columns: 1fr 82px 40px;
    gap: 6px;
    align-items: end;
    margin-bottom: 6px;
  }
  .row-action-btn {
    height: 40px; width: 40px; border-radius: 11px;
    border: 1.5px solid #F2C9A0; background: #FFF3E0; color: #E66A1F;
    font-family: inherit; font-size: 20px; font-weight: 800; line-height: 1;
    cursor: pointer; display: flex; align-items: center; justify-content: center;
  }
  .row-action-btn:active { transform: scale(0.94); background: #FFE2BD; }
  .row-action-btn.del {
    border-color: #F0D2D2; background: #FFF5F5; color: #D64545; font-size: 16px;
  }
  .slot-status {
    font-size: 11px; font-weight: 800; padding: 4px 10px;
    border-radius: 999px; display: inline-block; margin-bottom: 8px;
  }
  .slot-status.saved { background: #E6F8EE; color: #268955; }
  .slot-status.empty { background: #F6EFE6; color: var(--muted); }

  .chip-wrap { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
  .food-chip {
    border: 1px solid #ECD9C4; background: #FFF8EE; color: var(--ink);
    font-family: inherit; font-size: 11px; font-weight: 700;
    padding: 5px 10px; border-radius: 999px; cursor: pointer;
  }
  .copy-card {
    background: #FFFDF2; border: 1.5px dashed #FFB463; border-radius: 14px;
    padding: 12px; margin: 10px 0;
  }
  .copy-preview-lines { font-size: 12px; line-height: 1.7; margin-bottom: 8px; }
  .copy-result-bar {
    background: #FFFFFF; border: 1px solid #F0DFC8; border-radius: 10px;
    padding: 8px 10px; font-size: 13px; font-weight: 800; color: #C85A17;
    margin-bottom: 8px; word-break: break-all;
  }

  .piyo-summary { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .sum-badge {
    display: inline-flex; align-items: center; gap: 4px;
    background: #FFF9F0; border: 1px solid var(--line);
    border-radius: 999px; padding: 4px 9px; font-size: 11px; font-weight: 800;
  }
  .piyo-board {
    display: grid; grid-template-columns: 56px 1fr; gap: 8px;
    background: #FFFFFF; border: 1px solid var(--line);
    border-radius: 16px; padding: 10px 8px; box-shadow: var(--shadow);
  }
  .hour-rail { position: relative; border-right: 1px solid #EFE4D6; padding-right: 4px; }
  .hour-slot {
    height: 22px; font-size: 10px; font-weight: 700; color: var(--muted);
    display: flex; align-items: center; gap: 3px; position: relative;
  }
  .sleep-bar {
    position: absolute; left: 0; width: 16px;
    background: rgba(164, 152, 245, 0.35); border-radius: 4px; pointer-events: none;
  }
  .rail-dots { display: flex; gap: 2px; margin-left: auto; }
  .rail-dot { width: 6px; height: 6px; border-radius: 50%; }
  .timeline-list { display: flex; flex-direction: column; gap: 6px; max-height: 528px; overflow-y: auto; padding-right: 2px; }
  .tl-item {
    display: flex; align-items: center; gap: 8px; padding: 8px 10px;
    border-radius: 12px; background: #FFFDF9; border: 1px solid #F3E8D8; cursor: pointer;
  }
  .tl-item:active { background: #FFF2E0; }
  .tl-time { font-size: 13px; font-weight: 800; color: #5A4636; width: 42px; flex-shrink: 0; }
  .tl-icon {
    width: 30px; height: 30px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  }
  .tl-body { flex: 1; min-width: 0; }
  .tl-title { font-size: 13px; font-weight: 800; }
  .tl-sub { font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .quick-bar { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; margin-top: 10px; }
  .quick-btn {
    border: 1px solid var(--line); background: #fff; border-radius: 14px;
    padding: 8px 4px; display: flex; flex-direction: column; align-items: center; gap: 4px;
    cursor: pointer; box-shadow: 0 3px 10px rgba(100, 70, 40, 0.08);
    font-family: inherit; font-size: 10px; font-weight: 800; color: var(--ink);
  }
  .quick-btn:active { transform: scale(0.95); }

  .modal-backdrop {
    position: fixed; inset: 0; background: rgba(50, 35, 25, 0.44);
    z-index: 90; display: none; align-items: center; justify-content: center; padding: 16px;
  }
  .modal-backdrop.open { display: flex; }
  .modal-box {
    background: #fff; width: 100%; max-width: 360px; border-radius: 20px;
    padding: 18px; box-shadow: 0 14px 36px rgba(0,0,0,0.22);
  }
  .modal-actions { display: flex; gap: 8px; margin-top: 14px; }

  .toast {
    position: fixed; bottom: 18px; left: 50%; transform: translateX(-50%) translateY(20px);
    background: #3E2F26; color: #fff; padding: 10px 18px; border-radius: 999px;
    font-size: 12px; font-weight: 800; opacity: 0; pointer-events: none; transition: all 0.25s; z-index: 100;
  }
  .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
</style>
</head>
<body>
<div class="app-shell">

  <header class="top-header">
    <div class="header-left">
      <span class="ico" data-svg="bear"></span>
      <h1 class="header-title">ときちか日誌</h1>
    </div>
    <div class="header-right">
      <div class="age-pill" id="ageBadge"></div>
      <button class="sync-pill-btn" onclick="openSyncModal()" title="夫婦同期">
        <span class="sync-dot" id="syncDot"></span>
        <span id="syncText">同期</span>
      </button>
    </div>
  </header>

  <div class="storybook-nav-wrap">
    <nav class="top-sticky-nav" id="topStickyNav">
      <button class="top-tab active" data-tab="cal" onclick="switchTab('cal')">
        <span class="ico" data-svg="cal"></span><span>カレンダー</span>
      </button>
      <button class="top-tab" data-tab="meal" onclick="switchTab('meal')">
        <span class="ico" data-svg="meal"></span><span>ごはん</span>
      </button>
      <button class="top-tab" data-tab="sched" onclick="switchTab('sched')">
        <span class="ico" data-svg="clock"></span><span>タイム</span>
      </button>
      <button class="top-tab" data-tab="growth" onclick="switchTab('growth')">
        <span class="ico" data-svg="growth"></span><span>成長</span>
      </button>
      <button class="top-tab" data-tab="photo" onclick="switchTab('photo')">
        <span class="ico" data-svg="photo"></span><span>アルバム</span>
      </button>
    </nav>
  </div>

  <section id="page-cal" class="page active">
    <div class="card">
      <div class="seg-group">
        <button class="seg-btn active" id="btnViewMonth" onclick="setCalMode('month')">月表示</button>
        <button class="seg-btn" id="btnViewWeek" onclick="setCalMode('week')">週表示</button>
        <button class="seg-btn" id="btnViewDay" onclick="setCalMode('day')">日表示（日記）</button>
      </div>
      <div class="cal-nav" id="calNavBar">
        <button class="btn-soft" onclick="shiftCal(-1)">前へ</button>
        <div class="cal-month-label" id="calTitle"></div>
        <button class="btn-soft" onclick="shiftCal(1)">次へ</button>
      </div>
      <div id="calContainer"></div>
    </div>

    <div class="card" id="calQuickEventCard">
      <div class="section-title">
        <span class="ico" data-svg="star"></span>
        <span id="selectedDayLabel"></span> にイベントを追加
      </div>
      <div style="display:flex; gap:6px;">
        <input id="eventInput" class="text-input" placeholder="例：初めて歩いた！" />
        <button class="btn-primary" style="width:auto; padding:0 16px;" onclick="addEvent()">追加</button>
      </div>
    </div>
  </section>

  <section id="page-meal" class="page">
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <div class="section-title" style="margin:0;"><span class="ico" data-svg="meal"></span>ごはん記録</div>
        <input type="date" id="mealDate" class="text-input" style="width:142px; height:34px; font-size:12px;" onchange="onMealSlotChange()" />
      </div>
      <div class="seg-group">
        <button class="seg-btn active" data-mtype="朝ごはん" onclick="setMealType('朝ごはん')">朝</button>
        <button class="seg-btn" data-mtype="昼ごはん" onclick="setMealType('昼ごはん')">昼</button>
        <button class="seg-btn" data-mtype="夜ごはん" onclick="setMealType('夜ごはん')">夜</button>
        <button class="seg-btn" data-mtype="おやつ" onclick="setMealType('おやつ')">おやつ</button>
      </div>

      <div id="mealSlotStatus"></div>
      <div id="mealRowsContainer"></div>

      <div style="margin-top:8px;">
        <span class="field-label">直近で食べたもの（タップで入力）</span>
        <div class="chip-wrap" id="recentChips"></div>
      </div>

      <div class="copy-card">
        <div class="section-title" style="margin-bottom:6px;"><span class="ico" data-svg="copy"></span>連絡帳コピペ</div>
        <div class="copy-preview-lines" id="copyPreviewLines"></div>
        <div class="copy-result-bar" id="copyResultText"></div>
        <button class="btn-primary" onclick="copyMealText()">ワンタップでコピー</button>
      </div>

      <button class="btn-primary" id="saveMealBtn" style="background:linear-gradient(180deg,#6FCF97 0%,#49B675 100%); box-shadow:0 4px 10px rgba(73,182,117,0.28);" onclick="saveMeal()">
        このごはんを記録する
      </button>
    </div>

    <div class="card">
      <div class="section-title"><span class="ico" data-svg="milk"></span>ミルク（10ml刻み）</div>
      <div style="display:grid; grid-template-columns: 1fr 110px; gap:8px; align-items:end;">
        <div>
          <label class="field-label">ミルク量</label>
          <select id="selMilkMl" class="select-only"></select>
        </div>
        <button class="btn-primary" onclick="saveMilk()">記録</button>
      </div>
    </div>
  </section>

  <section id="page-sched" class="page">
    <div class="card" style="padding:12px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <div class="section-title" style="margin:0;"><span class="ico" data-svg="clock"></span>1日のタイムライン</div>
        <input type="date" id="schedDate" class="text-input" style="width:142px; height:34px; font-size:12px;" onchange="renderSchedule()" />
      </div>
      <div class="piyo-summary" id="piyoSummary"></div>
      <div class="piyo-board">
        <div class="hour-rail" id="hourRail"></div>
        <div class="timeline-list" id="timelineList"></div>
      </div>
      <div class="quick-bar">
        <button class="quick-btn" onclick="openQuickTimeModal('pee')"><span class="ico" data-svg="pee"></span>おしっこ</button>
        <button class="quick-btn" onclick="openQuickTimeModal('poop')"><span class="ico" data-svg="poop"></span>うんち</button>
        <button class="quick-btn" onclick="openQuickTimeModal('lotion')"><span class="ico" data-svg="lotion"></span>保湿</button>
        <button class="quick-btn" onclick="openQuickTimeModal('milk')"><span class="ico" data-svg="milk"></span>ミルク</button>
        <button class="quick-btn" onclick="openQuickTimeModal('custom')"><span class="ico" data-svg="plus"></span>追加</button>
      </div>
    </div>
  </section>

  <section id="page-growth" class="page">
    <div class="card">
      <div class="section-title"><span class="ico" data-svg="growth"></span>身長・体重を記録</div>
      <div style="display:grid; grid-template-columns: 1fr 1fr; gap:8px; margin-bottom:8px;">
        <div>
          <label class="field-label">測定日</label>
          <input type="date" id="growDate" class="text-input" />
        </div>
        <div>
          <label class="field-label">身長 (cm)</label>
          <input type="number" step="0.1" id="growH" class="text-input" value="76.5" />
        </div>
      </div>
      <div style="display:grid; grid-template-columns: 1fr 110px; gap:8px; align-items:end;">
        <div>
          <label class="field-label">体重 (kg)</label>
          <input type="number" step="0.05" id="growW" class="text-input" value="10.20" />
        </div>
        <button class="btn-primary" onclick="saveGrowth()">保存</button>
      </div>
    </div>
    <div class="card">
      <div class="section-title"><span class="ico" data-svg="growth"></span>男の子 成長曲線（0〜2歳）</div>
      <div id="growthSvgWrap"></div>
    </div>
  </section>

  <section id="page-photo" class="page">
    <div class="card">
      <div class="section-title"><span class="ico" data-svg="photo"></span>Googleフォト（ときちかアルバム）</div>
      <p style="font-size:12px; color:var(--muted); margin:0 0 12px 0; line-height:1.6;">
        Googleフォトのアルバムを開けます。カレンダーの「日表示（日記）」からその日のベストショットを日記帳に貼ることもできます。
      </p>
      <a href="https://photos.google.com/" target="_blank" rel="noopener" style="text-decoration:none;">
        <button class="btn-primary">Googleフォトを開く</button>
      </a>
    </div>
  </section>
</div>

<div class="modal-backdrop" id="schedModal">
  <div class="modal-box">
    <div class="section-title" id="modalTitle">時間を設定して追加</div>
    <label class="field-label">時刻（5分刻み）</label>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:10px;">
      <select id="modalHour" class="select-only"></select>
      <select id="modalMin" class="select-only"></select>
    </div>
    <div id="modalMilkWrap" style="display:none; margin-bottom:10px;">
      <label class="field-label">ミルク量（10ml刻み）</label>
      <select id="modalMilkMl" class="select-only"></select>
    </div>
    <label class="field-label">項目名</label>
    <input id="modalLabel" class="text-input" style="margin-bottom:8px;" />
    <label class="field-label">メモ（任意）</label>
    <input id="modalNote" class="text-input" placeholder="例：ご機嫌だった、量多め" />
    <div class="modal-actions">
      <button class="btn-soft" style="flex:1; color:#D64545;" id="modalDelBtn" onclick="deleteSchedItem()">削除</button>
      <button class="btn-soft" style="flex:1;" onclick="closeModal()">キャンセル</button>
      <button class="btn-primary" style="flex:1.4;" id="modalSaveBtn" onclick="confirmSchedModal()">貼り付ける</button>
    </div>
  </div>
</div>

<div class="modal-backdrop" id="syncModal">
  <div class="modal-box">
    <div class="section-title"><span class="ico" data-svg="sync"></span>夫婦同期</div>
    <p style="font-size:11.5px; color:var(--muted); margin:0 0 8px 0; line-height:1.5;">
      スプレッドシート経由でパパとママの記録を同期します。
    </p>
    <div id="syncLastInfo" style="font-size:11px; color:var(--muted); margin-bottom:8px;"></div>
    <div id="syncErrDetail" style="font-size:11px; color:#C0392B; margin-bottom:10px; word-break:break-all;"></div>
    <div class="modal-actions" style="margin-top:6px;">
      <button class="btn-soft" style="flex:1;" onclick="pullFromCloud(true)">最新を受信</button>
      <button class="btn-soft" style="flex:1;" onclick="pushToCloud(true)">今すぐ送信</button>
    </div>
    <div class="modal-actions">
      <button class="btn-primary" style="flex:1;" onclick="closeSyncModal()">閉じる</button>
    </div>
  </div>
</div>

<input type="file" id="diaryPhotoInput" accept="image/*" style="display:none;" onchange="handleDiaryPhotoUpload(event)" />
<div class="toast" id="toast"></div>

<script>
const GAS_WEB_APP_URL = "https://script.google.com/macros/s/AKfycbzuQEtnG4ekYMZXzC8fQy5E3G3k5b94C9_SBaLwWhehqSh9-kx3eq3bhFki2u6BK0ozu/exec";

const SVGS = {
  bear: `<svg viewBox="0 0 32 32" width="22" height="22"><circle cx="9" cy="9" r="4.5" fill="#C68642"/><circle cx="23" cy="9" r="4.5" fill="#C68642"/><circle cx="16" cy="17" r="10" fill="#D99B5E"/><ellipse cx="16" cy="20" rx="4.5" ry="3.5" fill="#FCE5CD"/><circle cx="12.5" cy="15" r="1.4" fill="#3E2F26"/><circle cx="19.5" cy="15" r="1.4" fill="#3E2F26"/><circle cx="16" cy="18.5" r="1.5" fill="#5A3A22"/></svg>`,
  cal: `<svg viewBox="0 0 24 24" fill="none"><rect x="3" y="4.5" width="18" height="16.5" rx="4" fill="#FFF" stroke="#C98A00" stroke-width="2"/><path d="M3 9.5h18" stroke="#C98A00" stroke-width="2"/><path d="M8 2.5v3.5M16 2.5v3.5" stroke="#C98A00" stroke-width="2.2" stroke-linecap="round"/><rect x="7" y="12.5" width="3.2" height="3.2" rx="0.8" fill="#FF964F"/><rect x="13.5" y="12.5" width="3.2" height="3.2" rx="0.8" fill="#7ED6A5"/></svg>`,
  meal: `<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9.5" fill="#FFF" stroke="#D96B27" stroke-width="2"/><path d="M9 7v10M7.2 7v3.5c0 1 .8 1.8 1.8 1.8s1.8-.8 1.8-1.8V7" stroke="#D96B27" stroke-width="1.8" stroke-linecap="round"/><path d="M15.2 7c1.4 0 2.2 1.2 2.2 2.8s-.8 2.8-2.2 2.8V17" stroke="#D96B27" stroke-width="1.8" stroke-linecap="round"/></svg>`,
  clock: `<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9.5" fill="#FFF" stroke="#2D9C6B" stroke-width="2"/><path d="M12 7v5.2l3.4 2" stroke="#2D9C6B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  growth: `<svg viewBox="0 0 24 24" fill="none"><rect x="3" y="3" width="18" height="18" rx="4" fill="#FFF" stroke="#2B82C9" stroke-width="2"/><path d="M6.5 16l3.5-4 3 2.5 4.5-6" stroke="#2B82C9" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  photo: `<svg viewBox="0 0 24 24" fill="none"><rect x="3" y="5" width="18" height="14" rx="4" fill="#FFF" stroke="#C94B80" stroke-width="2"/><circle cx="12" cy="12" r="3.2" fill="#FBC2D9" stroke="#C94B80" stroke-width="1.8"/><circle cx="17.2" cy="8.2" r="1" fill="#C94B80"/></svg>`,
  star: `<svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 2.5l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.3l-5.8 3.1 1.1-6.5-4.7-4.6 6.5-.9z" fill="#FFB830"/></svg>`,
  copy: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><rect x="8" y="8" width="12" height="13" rx="2.5" stroke="#D96B27" stroke-width="2" fill="#FFF"/><path d="M5 16H4.5A2.5 2.5 0 012 13.5v-9A2.5 2.5 0 014.5 2h9A2.5 2.5 0 0116 4.5V5" stroke="#D96B27" stroke-width="2"/></svg>`,
  milk: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none"><rect x="8" y="7" width="8" height="14" rx="3" fill="#FFF" stroke="#F08A24" stroke-width="1.8"/><path d="M9.5 7V5a2.5 2.5 0 015 0v2" stroke="#F08A24" stroke-width="1.8"/><path d="M10 12h4M10 15.5h4" stroke="#F08A24" stroke-width="1.6" stroke-linecap="round"/></svg>`,
  pee: `<svg viewBox="0 0 24 24" width="22" height="22"><path d="M12 3.5C12 3.5 6 10.5 6 14.8a6 6 0 0012 0C18 10.5 12 3.5 12 3.5z" fill="#7CE0C3" stroke="#269A7B" stroke-width="1.8"/><circle cx="10" cy="15" r="1.2" fill="#FFF"/></svg>`,
  poop: `<svg viewBox="0 0 24 24" width="22" height="22"><path d="M6 19.5h12c1.2 0 2-.9 2-2s-.8-2-2-2h-.6c.7-.6 1-1.3 1-2.1 0-1.3-1-2.4-2.4-2.4h-.4c.4-.6.6-1.2.6-1.8 0-1.5-1.3-2.7-3-2.7-.3 0-.6 0-.9.1.4-1-.1-2-1-2.6-.1 1.4-1.3 2.5-2.7 2.5-1.5 0-2.6 1.1-2.6 2.5 0 .7.3 1.4.8 1.9h-.4c-1.4 0-2.4 1.1-2.4 2.4 0 .8.4 1.5 1 2.1H6c-1.2 0-2 .9-2 2s.8 2 2 2z" fill="#D9A05B" stroke="#8C5A24" stroke-width="1.5"/></svg>`,
  lotion: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none"><rect x="7" y="8" width="10" height="12" rx="3" fill="#FFF3B0" stroke="#D99B00" stroke-width="1.8"/><path d="M12 8V4.5M9.5 4.5h5" stroke="#D99B00" stroke-width="2" stroke-linecap="round"/></svg>`,
  wake: `<svg viewBox="0 0 24 24" width="20" height="20"><circle cx="12" cy="12" r="5" fill="#FFD166"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M18.7 5.3l-1.8 1.8M7.1 16.9l-1.8 1.8" stroke="#F4A261" stroke-width="2" stroke-linecap="round"/></svg>`,
  sleep: `<svg viewBox="0 0 24 24" width="20" height="20"><path d="M17.5 14.5A6.5 6.5 0 019.5 6.5a6.5 6.5 0 108 8z" fill="#9D8DF1"/></svg>`,
  bath: `<svg viewBox="0 0 24 24" width="20" height="20" fill="none"><path d="M4 12h16v2.5a4.5 4.5 0 01-4.5 4.5h-7A4.5 4.5 0 014 14.5V12z" fill="#90E0EF" stroke="#0077B6" stroke-width="1.8"/><circle cx="9" cy="8.5" r="1.5" fill="#90E0EF"/><circle cx="13" cy="7" r="2" fill="#90E0EF"/></svg>`,
  school: `<svg viewBox="0 0 24 24" width="20" height="20" fill="none"><rect x="5" y="7" width="14" height="13" rx="3" fill="#FFADAD" stroke="#D64545" stroke-width="1.8"/><path d="M9 7V5.5a3 3 0 016 0V7" stroke="#D64545" stroke-width="1.8"/></svg>`,
  plus: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none"><circle cx="12" cy="12" r="9" fill="#FFF3E0" stroke="#F27D32" stroke-width="1.8"/><path d="M12 8v8M8 12h8" stroke="#F27D32" stroke-width="2.2" stroke-linecap="round"/></svg>`,
  book: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><path d="M4 5.5A2.5 2.5 0 016.5 3H20v17H6.5A2.5 2.5 0 014 17.5v-12z" fill="#FFF" stroke="#C85A17" stroke-width="2"/><path d="M8 7h8M8 11h6" stroke="#C85A17" stroke-width="1.8" stroke-linecap="round"/></svg>`,
  sync: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><path d="M4 11a8 8 0 0113.6-5.7L20 7.5M20 13a8 8 0 01-13.6 5.7L4 16.5" stroke="#2D9C6B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><path d="M20 3.5v4h-4M4 20.5v-4h4" stroke="#2D9C6B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>`
};

function hydrateIcons() {
  document.querySelectorAll('.ico[data-svg]').forEach(el => {
    const key = el.getAttribute('data-svg');
    if (SVGS[key]) el.innerHTML = SVGS[key];
  });
}

const BIRTH = new Date(2025, 9, 3);
const STORAGE_KEY = 'tokichika_nisshi_v2';

const DEFAULT_KEYWORDS = {
  main: ['ごはん','ご飯','おかゆ','軟飯','うどん','そうめん','パン','食パン','パスタ','おやき','おにぎり','米粉パン'],
  dessert: ['バナナ','りんご','いちご','みかん','ぶどう','ヨーグルト','ゼリー','プリン','ボーロ','せんべい','おやつ'],
  side: ['シチュー','鮭','しらす','カマス','豆腐','納豆','卵','ブロッコリー','にんじん','かぼちゃ','スープ','味噌汁','カレー','鶏','豚']
};

function setSyncIndicator(status, label, errMsg = '') {
  const dot = document.getElementById('syncDot');
  const txt = document.getElementById('syncText');
  const errEl = document.getElementById('syncErrDetail');
  if (dot && txt) {
    dot.className = 'sync-dot ' + (status || '');
    txt.textContent = label || '同期';
  }
  if (errEl) errEl.textContent = errMsg ? `詳細：${errMsg}` : '';
}

function loadState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY) || localStorage.getItem('tokichika_nisshi_v1');
    if (raw) {
      const parsed = JSON.parse(raw);
      if (!parsed.diaryNotes) parsed.diaryNotes = {};
      if (!parsed.diaryPhotos) parsed.diaryPhotos = {};
      if (parsed.schedules) {
        Object.values(parsed.schedules).forEach(arr => {
          arr.forEach(item => {
            if (item.note === '平日固定' || item.note === '休日固定') item.note = '';
          });
        });
      }
      return parsed;
    }
  } catch (e) {}
  return {
    events: {},
    meals: [],
    milks: [],
    recentFoods: ['ごはん','シチュー','バナナ','軟飯','鮭','ヨーグルト','うどん','みかん','ボーロ','せんべい'],
    schedules: {},
    diaryNotes: {},
    diaryPhotos: {},
    growth: [
      { date: '2025-10-03', h: 50.0, w: 3.15 },
      { date: '2026-04-03', h: 68.0, w: 7.80 },
      { date: '2026-10-03', h: 75.0, w: 9.80 },
      { date: '2026-12-16', h: 76.5, w: 10.20 }
    ]
  };
}
let state = loadState();
let lastCloudUpdated = '';

function saveLocalOnly() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch (e) {
    showToast('保存容量がいっぱいです。古い写真を少し消してください');
  }
}

function persist() {
  saveLocalOnly();
  pushToCloud(false);
}

// 親ウィンドウ（Streamlit）のURLクエリを更新してPython側でGAS通信させる
function triggerServerSync(action, payloadObj = null) {
  setSyncIndicator('busy', '同期中');
  try {
    const parentWin = window.parent || window;
    const url = new URL(parentWin.location.href);
    url.searchParams.set('sync_action', action);
    if (payloadObj) {
      url.searchParams.set('sync_payload', JSON.stringify(payloadObj));
    } else {
      url.searchParams.delete('sync_payload');
    }
    parentWin.location.href = url.toString();
  } catch (e) {
    setSyncIndicator('err', '失敗', e.message || String(e));
    showToast('同期リクエストに失敗しました');
  }
}

async function pushToCloud(manual) {
  const syncPayload = {
    events: state.events,
    meals: state.meals,
    milks: state.milks,
    recentFoods: state.recentFoods,
    schedules: state.schedules,
    diaryNotes: state.diaryNotes,
    growth: state.growth
  };
  // まず直接fetchを試み、ダメならサーバー側リレーへフォールバック
  setSyncIndicator('busy', '送信中');
  try {
    const res = await fetch(GAS_WEB_APP_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain;charset=utf-8' },
      body: JSON.stringify({ payload: syncPayload })
    });
    const data = await res.json();
    if (data && data.ok) {
      lastCloudUpdated = data.updated_at || '';
      setSyncIndicator('ok', '同期済', '');
      if (manual) showToast('同期しました');
      return;
    }
  } catch (e) {}
  triggerServerSync('push', syncPayload);
}

async function pullFromCloud(manual) {
  setSyncIndicator('busy', '受信中');
  try {
    const res = await fetch(GAS_WEB_APP_URL + (GAS_WEB_APP_URL.includes('?') ? '&' : '?') + 't=' + Date.now());
    const data = await res.json();
    if (data && data.ok) {
      lastCloudUpdated = data.updated_at || '';
      if (data.payload) {
        const remote = JSON.parse(data.payload);
        state.events = remote.events || state.events;
        state.meals = remote.meals || state.meals;
        state.milks = remote.milks || state.milks;
        state.recentFoods = remote.recentFoods || state.recentFoods;
        state.schedules = remote.schedules || state.schedules;
        state.diaryNotes = remote.diaryNotes || state.diaryNotes;
        state.growth = remote.growth || state.growth;
        saveLocalOnly();
        refreshAllViews();
      }
      setSyncIndicator('ok', '同期済', '');
      if (manual) showToast('最新データを受信しました');
      return;
    }
    throw new Error(data && data.error ? data.error : '応答が不正です');
  } catch (e) {
    setSyncIndicator('err', '失敗', e.message || String(e));
    if (manual) showToast('同期に失敗しました');
  }
}

function openSyncModal() {
  document.getElementById('syncLastInfo').textContent = lastCloudUpdated
    ? `最終同期：${lastCloudUpdated}`
    : 'まだ同期されていません';
  document.getElementById('syncModal').classList.add('open');
}
function closeSyncModal() { document.getElementById('syncModal').classList.remove('open'); }

function refreshAllViews() {
  renderCalendar();
  onMealSlotChange();
  renderSchedule();
  renderGrowthChart();
}

function fmtDate(d) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
const todayObj = new Date();
let calCursor = new Date(todayObj.getFullYear(), todayObj.getMonth(), 1);
let selectedDateStr = fmtDate(todayObj);
let calMode = 'month';
let currentMealType = '朝ごはん';
let editingSchedId = null;
let pendingQuickKind = 'custom';

function createEmptyMealForm() {
  return {
    main: [{ name: '', g: 'なし' }],
    side: [{ name: '', g: 'なし' }],
    dessert: [{ name: '', g: 'なし' }],
    snack: [{ name: '', g: 'なし' }]
  };
}
let mealForm = createEmptyMealForm();
let currentSlotHasSaved = false;

const G_OPTIONS = ['なし'];
for (let g = 10; g <= 200; g += 5) G_OPTIONS.push(`${g}g`);

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2100);
}

function updateAgeBadge() {
  const now = new Date();
  let months = (now.getFullYear() - BIRTH.getFullYear()) * 12 + (now.getMonth() - BIRTH.getMonth());
  if (now.getDate() < BIRTH.getDate()) months -= 1;
  const yrs = Math.floor(months / 12);
  const rem = months % 12;
  const days = Math.floor((now - BIRTH) / (1000 * 60 * 60 * 24));
  document.getElementById('ageBadge').textContent = `${yrs}歳${rem}ヶ月・${days}日目`;
}

function switchTab(tab) {
  document.querySelectorAll('.top-tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === `page-${tab}`));
  if (tab === 'cal') renderCalendar();
  if (tab === 'meal') onMealSlotChange();
  if (tab === 'sched') renderSchedule();
  if (tab === 'growth') renderGrowthChart();
}

function bindPullTabGesture() {
  document.querySelectorAll('.top-tab').forEach(tabBtn => {
    let startY = 0;
    tabBtn.addEventListener('touchstart', e => { startY = e.touches[0].clientY; }, { passive: true });
    tabBtn.addEventListener('touchend', e => {
      if (e.changedTouches[0].clientY - startY > 14) switchTab(tabBtn.dataset.tab);
    }, { passive: true });
  });
}

function setCalMode(m) {
  calMode = m;
  document.getElementById('btnViewMonth').classList.toggle('active', m === 'month');
  document.getElementById('btnViewWeek').classList.toggle('active', m === 'week');
  document.getElementById('btnViewDay').classList.toggle('active', m === 'day');
  document.getElementById('calQuickEventCard').style.display = (m === 'day') ? 'none' : 'block';
  renderCalendar();
}

function shiftCal(delta) {
  if (calMode === 'month') {
    calCursor = new Date(calCursor.getFullYear(), calCursor.getMonth() + delta, 1);
  } else if (calMode === 'week') {
    const d = new Date(selectedDateStr + 'T00:00:00');
    d.setDate(d.getDate() + delta * 7);
    selectedDateStr = fmtDate(d);
    calCursor = new Date(d.getFullYear(), d.getMonth(), 1);
  } else {
    const d = new Date(selectedDateStr + 'T00:00:00');
    d.setDate(d.getDate() + delta);
    selectedDateStr = fmtDate(d);
    calCursor = new Date(d.getFullYear(), d.getMonth(), 1);
  }
  renderCalendar();
}

function openDayFromCalendar(ds) {
  selectedDateStr = ds;
  const d = new Date(ds + 'T00:00:00');
  calCursor = new Date(d.getFullYear(), d.getMonth(), 1);
  setCalMode('day');
}

function formatMealEntryItems(m) {
  if (Array.isArray(m.items)) {
    return m.items.map(it => `${it.name}${it.g && it.g !== 'なし' ? '(' + it.g + ')' : ''}`).join('・');
  }
  return [
    m.main ? `${m.main}${m.mainG && m.mainG!=='なし' ? '('+m.mainG+')' : ''}` : '',
    m.side ? `${m.side}${m.sideG && m.sideG!=='なし' ? '('+m.sideG+')' : ''}` : '',
    m.dessert ? `${m.dessert}${m.dessertG && m.dessertG!=='なし' ? '('+m.dessertG+')' : ''}` : ''
  ].filter(Boolean).join('・');
}

function renderCalendar() {
  const wrap = document.getElementById('calContainer');
  const title = document.getElementById('calTitle');
  const todayStr = fmtDate(new Date());
  const dows = ['日','月','火','水','木','金','土'];
  document.getElementById('selectedDayLabel').textContent = selectedDateStr;

  if (calMode === 'month') {
    const y = calCursor.getFullYear(), m = calCursor.getMonth();
    title.textContent = `${y}年 ${m + 1}月`;
    const first = new Date(y, m, 1);
    const startDate = new Date(y, m, 1 - first.getDay());
    let html = '<div class="cal-grid">';
    dows.forEach((d, idx) => {
      html += `<div class="cal-dow ${idx===0?'sun':idx===6?'sat':''}">${d}</div>`;
    });
    for (let i = 0; i < 42; i++) {
      const cur = new Date(startDate);
      cur.setDate(startDate.getDate() + i);
      const ds = fmtDate(cur);
      const isOther = cur.getMonth() !== m;
      const dow = cur.getDay();
      const evs = state.events[ds] || [];
      const dayMeals = state.meals.filter(x => x.date === ds);
      const dayPics = state.diaryPhotos[ds] || [];
      let pills = '';
      evs.slice(0, 1).forEach(e => { pills += `<div class="tt-pill ev">${e.title}</div>`; });
      if (dayMeals.length) pills += `<div class="tt-pill meal">ごはん${dayMeals.length}</div>`;
      if (dayPics.length) pills += `<div class="tt-pill pic">写真${dayPics.length}</div>`;
      html += `<div class="cal-cell ${isOther?'other':''} ${ds===todayStr?'today':''} ${ds===selectedDateStr?'selected':''}" onclick="openDayFromCalendar('${ds}')">
        <div class="cal-day-num ${dow===0?'sun':dow===6?'sat':''}">${cur.getDate()}</div>
        ${pills}
      </div>`;
    }
    html += '</div>';
    wrap.innerHTML = html;
  } else if (calMode === 'week') {
    const base = new Date(selectedDateStr + 'T00:00:00');
    const start = new Date(base);
    start.setDate(base.getDate() - base.getDay());
    const end = new Date(start);
    end.setDate(start.getDate() + 6);
    title.textContent = `${start.getMonth()+1}/${start.getDate()} 〜 ${end.getMonth()+1}/${end.getDate()}`;
    let html = '';
    for (let i = 0; i < 7; i++) {
      const cur = new Date(start);
      cur.setDate(start.getDate() + i);
      const ds = fmtDate(cur);
      const evs = state.events[ds] || [];
      const mealCnt = state.meals.filter(x => x.date === ds).length;
      const picCnt = (state.diaryPhotos[ds] || []).length;
      const evTxt = evs.length ? evs.map(e => e.title).join(' / ') : 'イベントなし';
      html += `<div class="week-row ${ds===selectedDateStr?'selected':''}" onclick="openDayFromCalendar('${ds}')">
        <div class="week-date-box">${cur.getMonth()+1}/${cur.getDate()}<br>(${dows[cur.getDay()]})</div>
        <div style="flex:1; min-width:0;">
          <div style="font-weight:800; font-size:13px;">${evTxt}</div>
          <div style="font-size:11px; color:var(--muted);">ごはん ${mealCnt}回 ｜ 写真 ${picCnt}枚</div>
        </div>
      </div>`;
    }
    wrap.innerHTML = html;
  } else {
    const dObj = new Date(selectedDateStr + 'T00:00:00');
    title.textContent = `${dObj.getFullYear()}年${dObj.getMonth()+1}月${dObj.getDate()}日(${dows[dObj.getDay()]})`;
    ensureDaySchedule(selectedDateStr, false);
    const evs = state.events[selectedDateStr] || [];
    const meals = state.meals.filter(x => x.date === selectedDateStr);
    const scheds = [...(state.schedules[selectedDateStr] || [])].sort((a,b) => a.time.localeCompare(b.time));
    const pics = state.diaryPhotos[selectedDateStr] || [];
    const noteVal = state.diaryNotes[selectedDateStr] || '';

    const photosHtml = pics.length
      ? `<div class="photo-grid">${pics.map((src, i) => `
          <div class="polaroid">
            <img src="${src}" alt="ときちかの写真" />
            <button class="polaroid-del" onclick="deleteDiaryPhoto('${selectedDateStr}', ${i})">×</button>
          </div>`).join('')}</div>`
      : `<div style="font-size:12px; color:var(--muted); margin-bottom:8px;">まだ写真がありません。今日のベストショットを貼れます！</div>`;

    const evHtml = evs.length
      ? evs.map((e, idx) => `<div style="display:flex; justify-content:space-between; align-items:center; padding:4px 0; font-weight:800; font-size:12px;">
          <span>★ ${e.title}</span>
          <button class="btn-soft" style="padding:2px 8px; font-size:10px;" onclick="deleteEvent('${selectedDateStr}', ${idx})">削除</button>
        </div>`).join('')
      : `<div style="font-size:12px; color:var(--muted); margin-bottom:6px;">イベントなし</div>`;

    const mealHtml = meals.length
      ? meals.map(m => `<div class="mini-tl-row"><b style="width:52px; color:#C85A17;">${m.type}</b><span>${formatMealEntryItems(m)}</span></div>`).join('')
      : `<div style="font-size:12px; color:var(--muted);">この日のごはん記録はまだありません</div>`;

    const tlHtml = scheds.map(s => `
      <div class="mini-tl-row">
        <b style="width:42px; color:#5A4636;">${s.time}</b>
        <span style="font-weight:700;">${s.label}</span>
        ${s.note ? `<span style="color:var(--muted); font-size:11px;">（${s.note}）</span>` : ''}
      </div>`).join('');

    wrap.innerHTML = `
      <div class="diary-sheet">
        <div class="diary-header-bar">
          <div class="diary-date-big">${dObj.getMonth()+1}月${dObj.getDate()}日の日記帳</div>
          <button class="btn-soft" onclick="setCalMode('month')">月へ戻る</button>
        </div>

        <div class="diary-block">
          <div class="diary-block-title">${SVGS.photo.replace('viewBox','width="15" height="15" viewBox')} 今日のアルバム</div>
          ${photosHtml}
          <div style="display:flex; gap:6px;">
            <button class="btn-soft" style="flex:1;" onclick="document.getElementById('diaryPhotoInput').click()">＋ 写真を貼る</button>
            <a href="https://photos.google.com/" target="_blank" rel="noopener" style="flex:1; text-decoration:none;">
              <button class="btn-soft" style="width:100%;">Googleフォト</button>
            </a>
          </div>
        </div>

        <div class="diary-block">
          <div class="diary-block-title">${SVGS.star} できごと・記念日</div>
          ${evHtml}
          <div style="display:flex; gap:6px; margin-top:6px;">
            <input id="dayEventInput" class="text-input" style="height:36px;" placeholder="例：初めて歩いた！" />
            <button class="btn-primary" style="width:auto; padding:0 14px; height:36px; font-size:12px;" onclick="addDayEvent()">追加</button>
          </div>
        </div>

        <div class="diary-block">
          <div class="diary-block-title">${SVGS.meal.replace('viewBox','width="15" height="15" viewBox')} 今日のごはん</div>
          ${mealHtml}
        </div>

        <div class="diary-block">
          <div class="diary-block-title">${SVGS.clock.replace('viewBox','width="15" height="15" viewBox')} 1日のタイム記録</div>
          ${tlHtml}
        </div>

        <div class="diary-block" style="margin-bottom:0;">
          <div class="diary-block-title">${SVGS.book} 今日の育児日記メモ</div>
          <textarea id="diaryMemoArea" class="diary-textarea" placeholder="今日のときちかの様子やかわいかったことを残そう">${noteVal}</textarea>
          <button class="btn-primary" style="margin-top:8px; padding:9px;" onclick="saveDiaryNote()">日記メモを保存</button>
        </div>
      </div>
    `;
  }
}

function addEvent() {
  const inp = document.getElementById('eventInput');
  const v = inp.value.trim();
  if (!v) return;
  if (!state.events[selectedDateStr]) state.events[selectedDateStr] = [];
  state.events[selectedDateStr].push({ title: v });
  inp.value = '';
  persist();
  renderCalendar();
  showToast('イベントを追加しました');
}

function addDayEvent() {
  const inp = document.getElementById('dayEventInput');
  const v = inp.value.trim();
  if (!v) return;
  if (!state.events[selectedDateStr]) state.events[selectedDateStr] = [];
  state.events[selectedDateStr].push({ title: v });
  persist();
  renderCalendar();
  showToast('記念日を追加しました');
}

function deleteEvent(ds, idx) {
  state.events[ds].splice(idx, 1);
  persist();
  renderCalendar();
}

function saveDiaryNote() {
  state.diaryNotes[selectedDateStr] = document.getElementById('diaryMemoArea').value;
  persist();
  showToast('日記メモを保存しました');
}

function handleDiaryPhotoUpload(evt) {
  const file = evt.target.files && evt.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = e => {
    const img = new Image();
    img.onload = () => {
      const maxW = 480;
      const scale = Math.min(1, maxW / img.width);
      const canvas = document.createElement('canvas');
      canvas.width = img.width * scale;
      canvas.height = img.height * scale;
      canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
      const dataUrl = canvas.toDataURL('image/jpeg', 0.65);
      if (!state.diaryPhotos[selectedDateStr]) state.diaryPhotos[selectedDateStr] = [];
      state.diaryPhotos[selectedDateStr].push(dataUrl);
      saveLocalOnly();
      renderCalendar();
      showToast('写真をアルバムに貼りました');
    };
    img.src = e.target.result;
  };
  reader.readAsDataURL(file);
  evt.target.value = '';
}

function deleteDiaryPhoto(ds, idx) {
  state.diaryPhotos[ds].splice(idx, 1);
  saveLocalOnly();
  renderCalendar();
}

function initSelectOptions() {
  let mlHtml = '';
  for (let m = 10; m <= 300; m += 10) mlHtml += `<option value="${m}ml">${m}ml</option>`;
  document.getElementById('selMilkMl').innerHTML = mlHtml;
  document.getElementById('selMilkMl').value = '160ml';
  document.getElementById('modalMilkMl').innerHTML = mlHtml;
  document.getElementById('modalMilkMl').value = '160ml';

  let hh = '', mn = '';
  for (let h = 0; h < 24; h++) hh += `<option value="${String(h).padStart(2,'0')}">${String(h).padStart(2,'0')}時</option>`;
  for (let m = 0; m < 60; m += 5) mn += `<option value="${String(m).padStart(2,'0')}">${String(m).padStart(2,'0')}分</option>`;
  document.getElementById('modalHour').innerHTML = hh;
  document.getElementById('modalMin').innerHTML = mn;
}

function escapeHtml(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function loadMealFormForCurrentSlot() {
  const ds = document.getElementById('mealDate').value || fmtDate(new Date());
  const saved = [...state.meals].reverse().find(m => m.date === ds && m.type === currentMealType);
  mealForm = createEmptyMealForm();
  currentSlotHasSaved = false;

  if (saved) {
    currentSlotHasSaved = true;
    const grouped = { main: [], side: [], dessert: [], snack: [] };
    if (Array.isArray(saved.items)) {
      saved.items.forEach(it => {
        const k = (currentMealType === 'おやつ') ? 'snack' : (grouped[it.cat] ? it.cat : 'side');
        grouped[k].push({ name: it.name || '', g: it.g || 'なし' });
      });
    } else {
      if (saved.main) grouped.main.push({ name: saved.main, g: saved.mainG || 'なし' });
      if (saved.side) grouped.side.push({ name: saved.side, g: saved.sideG || 'なし' });
      if (saved.dessert) grouped.dessert.push({ name: saved.dessert, g: saved.dessertG || 'なし' });
    }
    ['main', 'side', 'dessert', 'snack'].forEach(k => {
      if (grouped[k].length > 0) mealForm[k] = grouped[k];
    });
  }
}

function onMealSlotChange() {
  loadMealFormForCurrentSlot();
  renderMealRows();
  renderMealHistory();
  updateCopyPreview();
}

function setMealType(t) {
  currentMealType = t;
  document.querySelectorAll('[data-mtype]').forEach(b => b.classList.toggle('active', b.dataset.mtype === t));
  onMealSlotChange();
}

function renderMealRows() {
  const statusEl = document.getElementById('mealSlotStatus');
  const ds = document.getElementById('mealDate').value || fmtDate(new Date());
  if (currentSlotHasSaved) {
    statusEl.innerHTML = `<span class="slot-status saved">✓ ${ds} の${currentMealType}は記録済み（編集・上書きできます）</span>`;
  } else {
    statusEl.innerHTML = `<span class="slot-status empty">${ds} の${currentMealType}（未記録）</span>`;
  }

  document.getElementById('saveMealBtn').textContent =
    currentMealType === 'おやつ' ? 'このおやつを記録する' : 'このごはんを記録する';

  const cats = (currentMealType === 'おやつ')
    ? [{ key: 'snack', label: 'おやつ', placeholder: '例：ボーロ、バナナ、せんべい' }]
    : [
        { key: 'main', label: '主食', placeholder: '例：ごはん、軟飯、うどん' },
        { key: 'side', label: 'おかず', placeholder: '例：シチュー、鮭、豆腐' },
        { key: 'dessert', label: 'デザート', placeholder: '例：バナナ、いちご、ヨーグルト' }
      ];

  const container = document.getElementById('mealRowsContainer');
  let html = '';

  cats.forEach(cat => {
    html += `<div class="meal-cat-group">`;
    mealForm[cat.key].forEach((row, idx) => {
      const opts = G_OPTIONS.map(v => `<option value="${v}" ${row.g === v ? 'selected' : ''}>${v}</option>`).join('');
      const isFirst = idx === 0;
      const actionBtn = isFirst
        ? `<button type="button" class="row-action-btn" title="${cat.label}を追加" onclick="addMealRow('${cat.key}')">＋</button>`
        : `<button type="button" class="row-action-btn del" title="この行を削除" onclick="removeMealRow('${cat.key}', ${idx})">×</button>`;

      html += `<div class="meal-row">
        <div>
          ${isFirst ? `<label class="field-label">${cat.label}</label>` : ''}
          <input class="text-input" value="${escapeHtml(row.name)}" placeholder="${cat.placeholder}"
            oninput="updateMealRowVal('${cat.key}', ${idx}, 'name', this.value)" />
        </div>
        <div>
          ${isFirst ? `<label class="field-label">量</label>` : ''}
          <select class="select-only" onchange="updateMealRowVal('${cat.key}', ${idx}, 'g', this.value)">${opts}</select>
        </div>
        <div>
          ${isFirst ? `<label class="field-label" style="visibility:hidden;">追加</label>` : ''}
          ${actionBtn}
        </div>
      </div>`;
    });
    html += `</div>`;
  });

  container.innerHTML = html;
}

function addMealRow(catKey) {
  mealForm[catKey].push({ name: '', g: 'なし' });
  renderMealRows();
  updateCopyPreview();
}

function removeMealRow(catKey, idx) {
  if (mealForm[catKey].length <= 1) return;
  mealForm[catKey].splice(idx, 1);
  renderMealRows();
  updateCopyPreview();
}

function updateMealRowVal(catKey, idx, field, val) {
  if (!mealForm[catKey][idx]) return;
  mealForm[catKey][idx][field] = val;
  updateCopyPreview();
}

function classifyFood(name) {
  for (const k of DEFAULT_KEYWORDS.main) if (name.includes(k)) return 'main';
  for (const k of DEFAULT_KEYWORDS.dessert) if (name.includes(k)) return 'dessert';
  return 'side';
}

function renderMealHistory() {
  const wrap = document.getElementById('recentChips');
  wrap.innerHTML = state.recentFoods.slice(0, 14).map(f =>
    `<button class="food-chip" onclick="pickRecentFood('${f.replace(/'/g, "\\'")}')">${f}</button>`
  ).join('');
}

function pickRecentFood(food) {
  const cat = (currentMealType === 'おやつ') ? 'snack' : classifyFood(food);
  const emptyRow = mealForm[cat].find(r => !r.name.trim());
  if (emptyRow) {
    emptyRow.name = food;
  } else {
    mealForm[cat].push({ name: food, g: 'なし' });
  }
  renderMealRows();
  updateCopyPreview();
  showToast(`「${food}」を追加しました`);
}

function updateCopyPreview() {
  const catMeta = (currentMealType === 'おやつ')
    ? [{ key: 'snack', label: 'おやつ' }]
    : [
        { key: 'main', label: '主食' },
        { key: 'side', label: 'おかず' },
        { key: 'dessert', label: 'デザート' }
      ];
  const lines = [];
  const namesForCopy = [];

  catMeta.forEach(c => {
    const valid = mealForm[c.key].filter(r => r.name.trim());
    if (valid.length) {
      const joined = valid.map(r => `${r.name.trim()}${r.g && r.g !== 'なし' ? '（' + r.g + '）' : ''}`).join('・');
      lines.push(`${c.label}：${joined}`);
      valid.forEach(r => namesForCopy.push(r.name.trim()));
    }
  });

  document.getElementById('copyPreviewLines').innerHTML = lines.join('<br>') || '未入力';
  document.getElementById('copyResultText').textContent = namesForCopy.join(' ') || '（コピー対象なし）';
}

function copyMealText() {
  const txt = document.getElementById('copyResultText').textContent;
  if (!txt || txt === '（コピー対象なし）') return;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(txt).then(() => showToast('コピーしました！')).catch(() => fallbackCopy(txt));
  } else {
    fallbackCopy(txt);
  }
}
function fallbackCopy(txt) {
  const ta = document.createElement('textarea');
  ta.value = txt; document.body.appendChild(ta); ta.select();
  document.execCommand('copy'); document.body.removeChild(ta);
  showToast('コピーしました！');
}

function saveMeal() {
  const ds = document.getElementById('mealDate').value || fmtDate(new Date());
  const targetCats = (currentMealType === 'おやつ') ? ['snack'] : ['main', 'side', 'dessert'];
  const items = [];
  targetCats.forEach(cat => {
    mealForm[cat].forEach(r => {
      const nm = r.name.trim();
      if (nm) items.push({ cat, name: nm, g: r.g });
    });
  });
  if (!items.length) return showToast('食べ物を入力してください');

  state.meals = state.meals.filter(m => !(m.date === ds && m.type === currentMealType));
  state.meals.push({ date: ds, type: currentMealType, items });

  items.forEach(it => {
    state.recentFoods = [it.name, ...state.recentFoods.filter(x => x !== it.name)];
  });
  currentSlotHasSaved = true;
  persist();
  renderMealRows();
  renderMealHistory();
  showToast(`${ds} の${currentMealType}（${items.length}品）を記録しました`);
}

function saveMilk() {
  const ds = document.getElementById('mealDate').value || fmtDate(new Date());
  const ml = document.getElementById('selMilkMl').value;
  const now = new Date();
  const hm = `${String(now.getHours()).padStart(2,'0')}:${String(Math.floor(now.getMinutes()/5)*5).padStart(2,'0')}`;
  state.milks.push({ date: ds, time: hm, ml });
  ensureDaySchedule(ds, false);
  state.schedules[ds].push({ id: 'mk_' + Date.now(), time: hm, kind: 'milk', label: `ミルク ${ml}`, note: '' });
  persist();
  showToast(`${hm} ミルク ${ml}を記録しました`);
}

function ensureDaySchedule(ds, shouldSync = false) {
  if (state.schedules[ds]) return;
  const d = new Date(ds + 'T00:00:00');
  const isWeekend = d.getDay() === 0 || d.getDay() === 6;
  const items = [
    { id: 's_wake', time: '06:30', kind: 'wake', label: '起きる', note: '' },
    { id: 's_bf',   time: '07:00', kind: 'meal', label: '朝食', note: '' }
  ];
  if (!isWeekend) {
    items.push({ id: 's_go', time: '08:00', kind: 'school', label: '登園', note: '' });
    items.push({ id: 's_back', time: '17:15', kind: 'school', label: '降園', note: '' });
  } else {
    items.push({ id: 's_lunch', time: '12:00', kind: 'meal', label: '昼食', note: '' });
  }
  items.push(
    { id: 's_bath', time: '18:00', kind: 'bath', label: 'お風呂＋保湿', note: '' },
    { id: 's_din',  time: '18:30', kind: 'meal', label: '夕食', note: '' },
    { id: 's_slp',  time: '20:00', kind: 'sleep', label: '就寝', note: '' }
  );
  state.schedules[ds] = items;
  if (shouldSync) persist(); else saveLocalOnly();
}

const KIND_STYLE = {
  wake:   { bg: '#FFF3CD', dot: '#FFB830', svg: 'wake' },
  sleep:  { bg: '#ECE8FF', dot: '#9D8DF1', svg: 'sleep' },
  meal:   { bg: '#FFE8D6', dot: '#FF964F', svg: 'meal' },
  school: { bg: '#FFE3E3', dot: '#FF6B6B', svg: 'school' },
  bath:   { bg: '#E0F7FA', dot: '#38B6FF', svg: 'bath' },
  pee:    { bg: '#E3FCEF', dot: '#48C78E', svg: 'pee' },
  poop:   { bg: '#F7ECDD', dot: '#C68B45', svg: 'poop' },
  lotion: { bg: '#FFF8D6', dot: '#F4C430', svg: 'lotion' },
  milk:   { bg: '#FFF0DC', dot: '#F08A24', svg: 'milk' }
};

function renderSchedule() {
  const ds = document.getElementById('schedDate').value || fmtDate(new Date());
  ensureDaySchedule(ds, false);
  const items = [...state.schedules[ds]].sort((a, b) => a.time.localeCompare(b.time));

  const cnt = { meal: 0, pee: 0, poop: 0, bath: 0, milk: 0 };
  items.forEach(it => { if (cnt[it.kind] !== undefined) cnt[it.kind]++; });
  document.getElementById('piyoSummary').innerHTML = `
    <span class="sum-badge">${SVGS.meal.replace('viewBox','width="14" height="14" viewBox')} ごはん ${cnt.meal}</span>
    <span class="sum-badge">${SVGS.pee.replace('width="22"','width="14"').replace('height="22"','height="14"')} おしっこ ${cnt.pee}</span>
    <span class="sum-badge">${SVGS.poop.replace('width="22"','width="14"').replace('height="22"','height="14"')} うんち ${cnt.poop}</span>
    <span class="sum-badge">${SVGS.milk.replace('width="22"','width="14"').replace('height="22"','height="14"')} ミルク ${cnt.milk}</span>
  `;

  const byHour = {};
  items.forEach(it => {
    const h = parseInt(it.time.split(':')[0], 10);
    if (!byHour[h]) byHour[h] = [];
    byHour[h].push(it.kind);
  });
  let railHtml = `<div class="sleep-bar" style="top:0px; height:${6.5*22}px;"></div>
                  <div class="sleep-bar" style="top:${20*22}px; height:${4*22}px;"></div>`;
  for (let h = 0; h < 24; h++) {
    const dots = (byHour[h] || []).slice(0, 3).map(k => `<span class="rail-dot" style="background:${(KIND_STYLE[k]||KIND_STYLE.meal).dot};"></span>`).join('');
    railHtml += `<div class="hour-slot"><span>${h}</span><div class="rail-dots">${dots}</div></div>`;
  }
  document.getElementById('hourRail').innerHTML = railHtml;

  document.getElementById('timelineList').innerHTML = items.map(it => {
    const st = KIND_STYLE[it.kind] || KIND_STYLE.meal;
    return `<div class="tl-item" onclick="openEditSched('${it.id}')">
      <div class="tl-time">${it.time}</div>
      <div class="tl-icon" style="background:${st.bg};">${SVGS[st.svg]}</div>
      <div class="tl-body">
        <div class="tl-title">${it.label}</div>
        ${it.note ? `<div class="tl-sub">${it.note}</div>` : ''}
      </div>
    </div>`;
  }).join('');
}

function openQuickTimeModal(kind) {
  editingSchedId = null;
  pendingQuickKind = (kind === 'custom') ? 'sleep' : kind;
  const now = new Date();
  const min5 = Math.round(now.getMinutes() / 5) * 5;
  const h = min5 === 60 ? (now.getHours() + 1) % 24 : now.getHours();
  const m = min5 === 60 ? 0 : min5;

  const presetLabels = {
    pee: 'おしっこ',
    poop: 'うんち',
    lotion: '保湿',
    milk: 'ミルク',
    custom: 'お昼寝'
  };
  document.getElementById('modalTitle').textContent = `${presetLabels[kind]}の時間を設定`;
  document.getElementById('modalHour').value = String(h).padStart(2, '0');
  document.getElementById('modalMin').value = String(m).padStart(2, '0');
  document.getElementById('modalLabel').value = presetLabels[kind];
  document.getElementById('modalNote').value = '';
  document.getElementById('modalMilkWrap').style.display = (kind === 'milk') ? 'block' : 'none';
  document.getElementById('modalDelBtn').style.display = 'none';
  document.getElementById('modalSaveBtn').textContent = '貼り付ける';
  document.getElementById('schedModal').classList.add('open');
}

function openEditSched(id) {
  const ds = document.getElementById('schedDate').value || fmtDate(new Date());
  const it = (state.schedules[ds] || []).find(x => x.id === id);
  if (!it) return;
  editingSchedId = id;
  pendingQuickKind = it.kind;
  const [hh, mm] = it.time.split(':');
  document.getElementById('modalTitle').textContent = 'スケジュールを編集';
  document.getElementById('modalHour').value = hh;
  document.getElementById('modalMin').value = String(Math.round(parseInt(mm,10)/5)*5 % 60).padStart(2,'0');
  document.getElementById('modalLabel').value = it.label;
  document.getElementById('modalNote').value = it.note || '';
  document.getElementById('modalMilkWrap').style.display = 'none';
  document.getElementById('modalDelBtn').style.display = 'inline-flex';
  document.getElementById('modalSaveBtn').textContent = '保存する';
  document.getElementById('schedModal').classList.add('open');
}

function closeModal() { document.getElementById('schedModal').classList.remove('open'); }

function confirmSchedModal() {
  const ds = document.getElementById('schedDate').value || fmtDate(new Date());
  ensureDaySchedule(ds, false);
  const time = `${document.getElementById('modalHour').value}:${document.getElementById('modalMin').value}`;
  let label = document.getElementById('modalLabel').value.trim() || '記録';
  const note = document.getElementById('modalNote').value.trim();

  if (!editingSchedId && pendingQuickKind === 'milk') {
    const ml = document.getElementById('modalMilkMl').value;
    if (!label.includes('ml')) label = `${label} ${ml}`;
  }

  if (editingSchedId) {
    const it = state.schedules[ds].find(x => x.id === editingSchedId);
    if (it) { it.time = time; it.label = label; it.note = note; }
    showToast(`${time} に更新しました`);
  } else {
    state.schedules[ds].push({ id: 't_' + Date.now(), time, kind: pendingQuickKind, label, note });
    showToast(`${time} に「${label}」を貼り付けました`);
  }
  persist();
  closeModal();
  renderSchedule();
}

function deleteSchedItem() {
  const ds = document.getElementById('schedDate').value || fmtDate(new Date());
  state.schedules[ds] = state.schedules[ds].filter(x => x.id !== editingSchedId);
  persist();
  closeModal();
  renderSchedule();
  showToast('削除しました');
}

function saveGrowth() {
  const d = document.getElementById('growDate').value || fmtDate(new Date());
  const h = parseFloat(document.getElementById('growH').value);
  const w = parseFloat(document.getElementById('growW').value);
  if (isNaN(h) || isNaN(w)) return;
  state.growth = state.growth.filter(x => x.date !== d);
  state.growth.push({ date: d, h, w });
  state.growth.sort((a, b) => a.date.localeCompare(b.date));
  persist();
  renderGrowthChart();
  showToast('身長・体重を記録しました');
}

function renderGrowthChart() {
  const stdM = [0,3,6,9,12,15,18,21,24];
  const hMin = [44,57.5,63.5,67.5,70.5,73.5,76.5,79.5,82];
  const hMax = [52.5,66.5,73,77.5,80.5,84,87.5,90.5,93.5];
  const wMin = [2.1,5.1,6.4,7.2,7.8,8.3,8.8,9.3,9.7];
  const wMax = [4.3,8.3,9.9,10.9,11.6,12.3,13.0,13.7,14.5];

  const W = 320, H = 150, padL = 32, padR = 12, padT = 14, padB = 22;
  const xMap = m => padL + (m / 24) * (W - padL - padR);
  const pts = state.growth.map(g => {
    const dt = new Date(g.date + 'T00:00:00');
    const m = Math.max(0, Math.min(24, (dt - BIRTH) / (1000*60*60*24*30.44)));
    return { m, h: g.h, w: g.w };
  });

  function buildChart(title, minY, maxY, bandMin, bandMax, vals, bandColor, lineColor, unit) {
    const yMap = v => H - padB - ((v - minY) / (maxY - minY)) * (H - padT - padB);
    const polyPts = [
      ...stdM.map((m, i) => `${xMap(m)},${yMap(bandMax[i])}`),
      ...stdM.slice().reverse().map((m, i) => `${xMap(m)},${yMap(bandMin[stdM.length - 1 - i])}`)
    ].join(' ');
    const linePts = vals.map(p => `${xMap(p.m)},${yMap(p.val)}`).join(' ');
    const dots = vals.map(p => `<circle cx="${xMap(p.m)}" cy="${yMap(p.val)}" r="3.5" fill="${lineColor}" stroke="#fff" stroke-width="1.5"/>`).join('');
    let grid = '';
    for (let m = 0; m <= 24; m += 6) {
      grid += `<line x1="${xMap(m)}" y1="${padT}" x2="${xMap(m)}" y2="${H-padB}" stroke="#EFE4D6" stroke-dasharray="2,2"/>
               <text x="${xMap(m)}" y="${H-6}" font-size="9" fill="#8C7A6B" text-anchor="middle">${m}m</text>`;
    }
    return `<div style="margin-bottom:10px;">
      <div style="font-size:12px; font-weight:800; margin-bottom:2px;">${title}（${unit}）</div>
      <svg viewBox="0 0 ${W} ${H}" width="100%" style="background:#FFFDF9; border:1px solid #F0E4D4; border-radius:12px;">
        ${grid}
        <polygon points="${polyPts}" fill="${bandColor}" opacity="0.28"/>
        <polyline points="${linePts}" fill="none" stroke="${lineColor}" stroke-width="2.4" stroke-linecap="round"/>
        ${dots}
        <text x="4" y="${padT+8}" font-size="9" fill="#8C7A6B">${maxY}</text>
        <text x="4" y="${H-padB}" font-size="9" fill="#8C7A6B">${minY}</text>
      </svg>
    </div>`;
  }

  document.getElementById('growthSvgWrap').innerHTML =
    buildChart('身長', 40, 100, hMin, hMax, pts.map(p => ({m:p.m, val:p.h})), '#FFB74D', '#F27D32', 'cm') +
    buildChart('体重', 2, 16, wMin, wMax, pts.map(p => ({m:p.m, val:p.w})), '#64B5F6', '#2B82C9', 'kg');
}

hydrateIcons();
updateAgeBadge();
initSelectOptions();
bindPullTabGesture();
document.getElementById('mealDate').value = selectedDateStr;
document.getElementById('schedDate').value = selectedDateStr;
document.getElementById('growDate').value = selectedDateStr;
refreshAllViews();
pullFromCloud(false);
</script>
</body>
</html>
"""

components.html(APP_HTML, height=900, scrolling=True)
