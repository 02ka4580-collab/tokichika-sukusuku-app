import json
from datetime import date, datetime, time, timedelta
import gspread
from google.oauth2.service_account import Credentials
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="ときちかのすくすく日記 🎈",
    page_icon="🧸",
    layout="centered",
)

# ==========================================
# 🎨 ハッピー＆キッズ デザイン CSS
# ==========================================
st.markdown(
    """
<style>
    .stApp {
        background-color: #FFFDF5;
        font-family: "Hiragino Maru Gothic ProN", "Yu Gothic", sans-serif;
    }
    .happy-header {
        background: linear-gradient(135deg, #FFD54F 0%, #FFB74D 100%);
        padding: 18px;
        border-radius: 22px;
        text-align: center;
        color: #4E342E;
        box-shadow: 0 4px 12px rgba(255, 183, 77, 0.3);
        margin-bottom: 14px;
    }
    .happy-header h1 {
        margin: 0;
        font-size: 1.55rem;
        font-weight: 800;
    }
    .age-badge {
        display: inline-block;
        background-color: #FFFFFF;
        color: #E65100;
        padding: 4px 14px;
        border-radius: 20px;
        font-weight: bold;
        font-size: 0.9rem;
        margin-top: 8px;
    }
    .happy-card {
        background-color: #FFFFFF;
        border: 2px solid #FFE082;
        border-radius: 18px;
        padding: 14px 16px;
        margin-bottom: 12px;
        box-shadow: 0 3px 8px rgba(0,0,0,0.04);
    }
    .copy-box {
        background: #FFFDE7;
        border: 1.5px dashed #FFB74D;
        border-radius: 14px;
        padding: 12px;
        margin: 8px 0;
    }
    div.stButton > button {
        border-radius: 20px;
        font-weight: bold;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ==========================================
# 🔐 夫婦専用パスワード認証
# ==========================================
if "authenticated" not in st.session_state:
  st.session_state.authenticated = False

if not st.session_state.authenticated:
  st.markdown(
      """
    <div class="happy-header">
        <h1>🧸 ときちかのすくすく日記 🎈</h1>
        <p style="margin:6px 0 0 0;">パパ・ママ専用ルーム 👨‍👩‍👦</p>
    </div>
    """,
      unsafe_allow_html=True,
  )
  pwd = st.text_input("あいことば（パスワード）を入れてね", type="password")
  if st.button("入室する 🚪✨"):
    expected_pwd = st.secrets.get("APP_PASSWORD", "1003")
    if pwd == expected_pwd:
      st.session_state.authenticated = True
      st.rerun()
    else:
      st.error("あいことばが違うみたい！もう一回試してね 💦")
  st.stop()


# ==========================================
# 🎂 月齢計算（2025年10月3日生まれ）
# ==========================================
def get_age_text(target_date: date | None = None) -> str:
  birth = date(2025, 10, 3)
  ref = target_date or date.today()
  months = (ref.year - birth.year) * 12 + (ref.month - birth.month)
  if ref.day < birth.day:
    months -= 1
  if months < 0:
    return "👶 もうすぐお誕生"
  years = months // 12
  rem = months % 12
  if years > 0:
    return f"🎂 {years}歳{rem}ヶ月"
  return f"👶 生後{months}ヶ月"


# ==========================================
# 📊 Google Sheets 連携（未設定時はフォールバック）
# ==========================================
def has_sheets_config() -> bool:
  return "gcp_service_account" in st.secrets and "SPREADSHEET_ID" in st.secrets


@st.cache_resource
def get_gspread_client():
  scopes = [
      "https://www.googleapis.com/auth/spreadsheets",
      "https://www.googleapis.com/auth/drive",
  ]
  creds = Credentials.from_service_account_info(
      dict(st.secrets["gcp_service_account"]), scopes=scopes
  )
  return gspread.authorize(creds)


def load_sheet_df(sheet_name: str, cols: list[str]) -> pd.DataFrame:
  ss_key = f"ss_{sheet_name}"
  if ss_key not in st.session_state:
    st.session_state[ss_key] = pd.DataFrame(columns=cols)

  if not has_sheets_config():
    return st.session_state[ss_key]

  try:
    client = get_gspread_client()
    ws = client.open_by_key(st.secrets["SPREADSHEET_ID"]).worksheet(sheet_name)
    rows = ws.get_all_records()
    df = pd.DataFrame(rows) if rows else pd.DataFrame(columns=cols)
    for c in cols:
      if c not in df.columns:
        df[c] = ""
    st.session_state[ss_key] = df[cols]
    return st.session_state[ss_key]
  except Exception as e:
    st.caption(f"⚠️ {sheet_name} 読み込みフォールバック中: {e}")
    return st.session_state[ss_key]


def append_row(sheet_name: str, cols: list[str], values: list):
  ss_key = f"ss_{sheet_name}"
  cur = st.session_state.get(ss_key, pd.DataFrame(columns=cols))
  new_row = pd.DataFrame([dict(zip(cols, values))])
  st.session_state[ss_key] = pd.concat([cur, new_row], ignore_index=True)

  if has_sheets_config():
    try:
      client = get_gspread_client()
      ws = client.open_by_key(st.secrets["SPREADSHEET_ID"]).worksheet(sheet_name)
      ws.append_row(values, value_input_option="USER_ENTERED")
    except Exception as e:
      st.warning(f"シート書き込み時にエラーが出たよ（画面には反映済み）: {e}")


# ==========================================
# 🍽️ 食事カテゴリ自動振り分け
# ==========================================
DEFAULT_KEYWORDS = {
    "主食": [
        "ごはん",
        "ご飯",
        "おかゆ",
        "軟飯",
        "うどん",
        "そうめん",
        "パン",
        "食パン",
        "パスタ",
        "オートミール",
        "おやき",
        "おにぎり",
    ],
    "デザート": [
        "バナナ",
        "りんご",
        "いちご",
        "みかん",
        "ぶどう",
        "キウイ",
        "ヨーグルト",
        "ゼリー",
        "プリン",
        "ボーロ",
        "せんべい",
        "おやつ",
        "もも",
        "スイカ",
    ],
    "おかず": [
        "鶏",
        "豚",
        "牛",
        "魚",
        "鮭",
        "しらす",
        "カマス",
        "豆腐",
        "納豆",
        "卵",
        "たまご",
        "ブロッコリー",
        "にんじん",
        "かぼちゃ",
        "トマト",
        "ほうれん草",
        "スープ",
        "味噌汁",
        "シチュー",
        "カレー",
    ],
}


def classify_food(food_name: str, master_df: pd.DataFrame) -> str | None:
  name = (food_name or "").strip()
  if not name:
    return None
  if not master_df.empty and name in master_df["food_name"].astype(str).values:
    return str(
        master_df.loc[master_df["food_name"].astype(str) == name, "category"].iloc[
            -1
        ]
    )
  for cat, kws in DEFAULT_KEYWORDS.items():
    for kw in kws:
      if kw in name:
        return cat
  return None


# ==========================================
# 🏠 ヘッダー
# ==========================================
st.markdown(
    f"""
<div class="happy-header">
    <h1>🧸 ときちかのすくすく日記 🌈</h1>
    <div class="age-badge">{get_age_text()}（2025.10.3生）👨‍👩‍👦 夫婦で共有中</div>
</div>
""",
    unsafe_allow_html=True,
)

# データ読み込み
meal_cols = [
    "date",
    "meal_type",
    "category",
    "food_name",
    "amount_g",
    "memo",
    "created_at",
]
milk_cols = ["date", "time", "amount_ml", "created_at"]
master_cols = ["food_name", "category", "updated_at"]
event_cols = ["date", "event_title", "memo"]
sched_cols = ["date", "schedule_json", "quick_logs_json", "updated_at"]
growth_cols = ["date", "height_cm", "weight_kg"]

meal_df = load_sheet_df("meal_logs", meal_cols)
milk_df = load_sheet_df("milk_logs", milk_cols)
master_df = load_sheet_df("food_master", master_cols)
event_df = load_sheet_df("calendar_events", event_cols)
sched_df = load_sheet_df("schedule_logs", sched_cols)
growth_df = load_sheet_df("growth_logs", growth_cols)

g_options = ["なし"] + [f"{g}g" for g in range(10, 205, 5)]
ml_options = [f"{ml}ml" for ml in range(10, 310, 10)]

tab_cal, tab_meal, tab_sched, tab_growth, tab_photo = st.tabs([
    "📅 カレンダー",
    "🍽️ ごはん・ミルク",
    "🕒 スケジュール",
    "📈 成長記録",
    "📸 アルバム",
])

# ==========================================
# 📅 タブ1：カレンダー（月・週表示＋イベント）
# ==========================================
with tab_cal:
  st.subheader("📅 カレンダー＆イベント")
  view_mode = st.radio(
      "表示モード", ["月表示", "週表示"], horizontal=True, key="cal_view_mode"
  )
  selected_cal_date = st.date_input(
      "日付を選ぶ", value=date.today(), key="cal_selected_date"
  )
  sel_cal_str = selected_cal_date.strftime("%Y-%m-%d")

  # イベント登録
  st.markdown("##### 🌟 イベント・記念日を追加")
  ev_title = st.text_input(
      "できごと（例：初めて歩いた！🎉）", key="ev_title_input"
  )
  ev_memo = st.text_input("ひとことメモ（任意）", key="ev_memo_input")
  if st.button("イベントを保存する 📌", key="save_ev_btn"):
    if ev_title.strip():
      append_row(
          "calendar_events", event_cols, [sel_cal_str, ev_title.strip(), ev_memo]
      )
      st.success("イベントを保存したよ！🎉")
      st.rerun()
    else:
      st.warning("できごとを入力してね！")

  st.markdown("---")
  if view_mode == "月表示":
    st.markdown(f"#### 🗓️ {selected_cal_date.strftime('%Y年%m月')} のイベント一覧")
    ym_prefix = selected_cal_date.strftime("%Y-%m")
    month_evs = (
        event_df[event_df["date"].astype(str).str.startswith(ym_prefix)]
        if not event_df.empty
        else pd.DataFrame()
    )
    if month_evs.empty:
      st.info("この月のイベントはまだないよ。")
    else:
      for _, r in month_evs.iterrows():
        memo_val = str(r.get("memo", "")).strip()
        memo_html = f"（{memo_val}）" if memo_val else ""
        st.markdown(
            f'<div class="happy-card">🌟 <b>{r["date"]}</b>：{r["event_title"]}{memo_html}</div>',
            unsafe_allow_html=True,
        )
  else:
    start_week = selected_cal_date - timedelta(days=selected_cal_date.weekday())
    st.markdown(
        f"#### 📆 週表示（{start_week.strftime('%m/%d')} 〜"
        f" {(start_week + timedelta(days=6)).strftime('%m/%d')}）"
    )
    for i in range(7):
      d_cur = start_week + timedelta(days=i)
      d_str = d_cur.strftime("%Y-%m-%d")
      day_evs = (
          event_df[event_df["date"].astype(str) == d_str]
          if not event_df.empty
          else pd.DataFrame()
      )
      day_meals = (
          meal_df[meal_df["date"].astype(str) == d_str]
          if not meal_df.empty
          else pd.DataFrame()
      )
      ev_txt = (
          " / ".join(day_evs["event_title"].astype(str).tolist())
          if not day_evs.empty
          else "イベントなし"
      )
      st.markdown(
          f'<div class="happy-card"><b>{d_cur.strftime("%m/%d (%a)")}</b>'
          f'｜🍽️ {len(day_meals)}品｜🌟 {ev_txt}</div>',
          unsafe_allow_html=True,
      )

# ==========================================
# 🍽️ タブ2：ごはん・ミルク登録＆コピペ
# ==========================================
with tab_meal:
  st.subheader("🍽️ ごはん記録（朝・昼・夜・おやつ）")
  m_col1, m_col2 = st.columns(2)
  with m_col1:
    meal_date = st.date_input("日付", value=date.today(), key="meal_date_val")
  with m_col2:
    meal_type = st.selectbox(
        "時間帯",
        ["朝ごはん", "昼ごはん", "夜ごはん", "おやつ"],
        key="meal_type_val",
    )

  # 直近で食べた順に重複排除した履歴
  recent_foods = []
  if not meal_df.empty:
    for f in meal_df["food_name"].astype(str).iloc[::-1]:
      f_clean = f.strip()
      if f_clean and f_clean not in recent_foods:
        recent_foods.append(f_clean)

  picked_history = st.multiselect(
      "🕒 直近で食べたものから選ぶ",
      options=recent_foods,
      placeholder="タップして複数選択できるよ",
  )

  st.markdown("##### 主食・おかず・デザート入力（自動振り分け＋5g刻み）")
  c1, c2 = st.columns([3, 1])
  with c1:
    shushoku_name = st.text_input(
        "🍚 主食", value="ごはん", key="shushoku_name"
    )
  with c2:
    shushoku_amt = st.selectbox(
        "主食の量", g_options, index=15, key="shushoku_amt"
    )  # 80g

  c3, c4 = st.columns([3, 1])
  with c3:
    okazu_name = st.text_input("🥦 おかず", value="シチュー", key="okazu_name")
  with c4:
    okazu_amt = st.selectbox(
        "おかずの量", g_options, index=19, key="okazu_amt"
    )  # 100g

  c5, c6 = st.columns([3, 1])
  with c5:
    dessert_name = st.text_input(
        "🍓 デザート", value="バナナ", key="dessert_name"
    )
  with c6:
    dessert_amt = st.selectbox(
        "デザートの量", g_options, index=5, key="dessert_amt"
    )  # 30g

  extra_food = st.text_input(
      "➕ 追加の食べ物（あれば「、」区切り）", placeholder="例：かぼちゃ、納豆"
  )
  meal_memo = st.text_input(
      "📝 メモ（任意）", placeholder="例：完食！ご機嫌だった"
  )

  # 入力アイテムの自動分類チェック
  candidate_pairs = [
      (shushoku_name, shushoku_amt, "主食"),
      (okazu_name, okazu_amt, "おかず"),
      (dessert_name, dessert_amt, "デザート"),
  ]
  extra_list = [
      x.strip() for x in extra_food.replace(",", "、").split("、") if x.strip()
  ]
  for ex in extra_list:
    candidate_pairs.append((ex, "なし", None))

  final_items = []
  for fname, famt, hint_cat in candidate_pairs:
    clean_n = fname.strip()
    if not clean_n:
      continue
    auto_cat = classify_food(clean_n, master_df) or hint_cat
    if auto_cat is None:
      auto_cat = st.selectbox(
          f"「{clean_n}」のカテゴリを選んでね",
          ["主食", "おかず", "デザート"],
          key=f"auto_cat_{clean_n}",
      )
    final_items.append((auto_cat, clean_n, famt))

  for h_food in picked_history:
    h_cat = classify_food(h_food, master_df) or "おかず"
    final_items.append((h_cat, h_food, "なし"))

  # 表示＆コピペ用テキスト生成
  display_parts = [f"{cat} {name}" for cat, name, _ in final_items]
  copy_str = " ".join([name for _, name, _ in final_items])

  st.markdown('<div class="copy-box">', unsafe_allow_html=True)
  st.markdown("**📋 連絡帳コピペ用プレビュー**")
  for p in display_parts:
    st.write(f"・{p}")
  st.code(copy_str, language=None)
  st.components.v1.html(
      f"""
      <button onclick="navigator.clipboard.writeText({json.dumps(copy_str)}); this.innerText='✅ コピーしたよ！';"
      style="background:#FF8A65;color:white;border:none;padding:8px 14px;border-radius:16px;font-weight:bold;cursor:pointer;width:100%;">
      📋 ワンタップでコピー（{copy_str}）
      </button>
      """,
      height=44,
  )
  st.markdown("</div>", unsafe_allow_html=True)

  if st.button("🍽️ このごはんを記録する ✨", use_container_width=True):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    d_str = meal_date.strftime("%Y-%m-%d")
    for cat, name, amt in final_items:
      append_row(
          "meal_logs",
          meal_cols,
          [d_str, meal_type, cat, name, amt, meal_memo, now_str],
      )
      if master_df.empty or name not in master_df["food_name"].astype(str).values:
        append_row("food_master", master_cols, [name, cat, now_str])
    st.balloons()
    st.success("ごはんを記録したよ！🎉")
    st.rerun()

  # ミルク別枠（10ml刻み）
  st.markdown("---")
  st.markdown("##### 🍼 ミルク記録（別枠・10ml刻み）")
  mk1, mk2 = st.columns([2, 1])
  with mk1:
    milk_amt = st.selectbox("ミルク量", ml_options, index=15)  # 160ml
  with mk2:
    if st.button("🍼 ミルク保存", use_container_width=True):
      now_dt = datetime.now()
      append_row(
          "milk_logs",
          milk_cols,
          [
              now_dt.strftime("%Y-%m-%d"),
              now_dt.strftime("%H:%M"),
              milk_amt,
              now_dt.strftime("%Y-%m-%d %H:%M:%S"),
          ],
      )
      st.success(f"{now_dt.strftime('%H:%M')} に {milk_amt} を記録したよ！")
      st.rerun()

# ==========================================
# 🕒 タブ3：1日のタイムスケジュール（固定＋ドラッグ調整）
# ==========================================
with tab_sched:
  st.subheader("🕒 1日のタイムスケジュール")
  sched_date = st.date_input(
      "スケジュール日付", value=date.today(), key="sched_date_val"
  )
  is_weekend = sched_date.weekday() in [5, 6]
  day_label = "休日・祝日" if is_weekend else "平日"
  st.info(
      f"📅 {day_label}の初期スケジュールをセット中。スライダーをドラッグして時間を調整できるよ！"
  )

  # 固定初期値（平日/休日で切り替え）
  base_items: list[tuple[str, str, time]] = [
      ("🛌 起床", "wakeup", time(6, 30)),
      ("🍽️ 朝食", "breakfast", time(7, 0)),
  ]
  if not is_weekend:
    base_items.append(("🎒 登園", "drop_off", time(8, 0)))
  else:
    base_items.append(("🍱 昼食", "lunch", time(12, 0)))
  if not is_weekend:
    base_items.append(("👋 降園", "pick_up", time(17, 15)))
  base_items.extend([
      ("🛁 お風呂", "bath", time(18, 0)),
      ("🍽️ 夕食", "dinner", time(18, 30)),
      ("💤 就寝", "sleep", time(20, 0)),
  ])

  adjusted_times = {}
  for label, key_id, default_t in base_items:
    adjusted_times[label] = st.slider(
        label,
        min_value=time(5, 0),
        max_value=time(23, 0),
        value=default_t,
        step=timedelta(minutes=5),
        key=f"slider_{key_id}_{sched_date}",
    )

  # クイック記録（おしっこ・うんち・保湿）
  st.markdown("##### ⚡️ おしっこ・うんち・保湿クイック記録")
  q_key = f"quick_logs_{sched_date}"
  if q_key not in st.session_state:
    st.session_state[q_key] = []

  q1, q2, q3 = st.columns(3)
  now_hm = datetime.now().strftime("%H:%M")
  if q1.button(f"🚽 おしっこ ({now_hm})", use_container_width=True):
    st.session_state[q_key].append(f"{now_hm} 🚽 おしっこ")
  if q2.button(f"💩 うんち ({now_hm})", use_container_width=True):
    st.session_state[q_key].append(f"{now_hm} 💩 うんち")
  if q3.button(f"🧴 保湿 ({now_hm})", use_container_width=True):
    st.session_state[q_key].append(f"{now_hm} 🧴 保湿")

  if st.session_state[q_key]:
    st.markdown('<div class="happy-card">', unsafe_allow_html=True)
    for item in st.session_state[q_key]:
      st.write(f"・{item}")
    st.markdown("</div>", unsafe_allow_html=True)

  if st.button("💾 スケジュールを保存する", use_container_width=True):
    sched_payload = {k: v.strftime("%H:%M") for k, v in adjusted_times.items()}
    append_row(
        "schedule_logs",
        sched_cols,
        [
            sched_date.strftime("%Y-%m-%d"),
            json.dumps(sched_payload, ensure_ascii=False),
            json.dumps(st.session_state[q_key], ensure_ascii=False),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ],
    )
    st.success("タイムスケジュールを保存したよ！✨")

# ==========================================
# 📈 タブ4：身長・体重＆成長曲線グラフ
# ==========================================
with tab_growth:
  st.subheader("📈 身長・体重＆成長曲線（男の子 0〜2歳）")
  g_col1, g_col2, g_col3 = st.columns(3)
  with g_col1:
    g_date = st.date_input("測定日", value=date.today(), key="growth_date_val")
  with g_col2:
    g_height = st.number_input(
        "身長 (cm)",
        min_value=40.0,
        max_value=110.0,
        value=76.5,
        step=0.1,
        format="%.1f",
    )
  with g_col3:
    g_weight = st.number_input(
        "体重 (kg)",
        min_value=2.0,
        max_value=25.0,
        value=10.20,
        step=0.05,
        format="%.2f",
    )

  if st.button("📏 測定値を記録する", use_container_width=True):
    append_row(
        "growth_logs", growth_cols, [g_date.strftime("%Y-%m-%d"), g_height, g_weight]
    )
    st.success("身長・体重を記録したよ！🌱")
    st.rerun()

  # 厚生労働省 乳幼児身体発育調査（男の子 0〜24ヶ月 3〜97パーセンタイル目安）
  std_df = pd.DataFrame({
      "month": [0, 1, 2, 3, 6, 9, 12, 15, 18, 21, 24],
      "h_min": [
          44.0,
          50.0,
          54.0,
          57.5,
          63.5,
          67.5,
          70.5,
          73.5,
          76.5,
          79.5,
          82.0,
      ],
      "h_max": [
          52.5,
          58.5,
          63.0,
          66.5,
          73.0,
          77.5,
          80.5,
          84.0,
          87.5,
          90.5,
          93.5,
      ],
      "w_min": [2.1, 3.0, 4.4, 5.1, 6.4, 7.2, 7.8, 8.3, 8.8, 9.3, 9.7],
      "w_max": [4.3, 5.8, 7.3, 8.3, 9.9, 10.9, 11.6, 12.3, 13.0, 13.7, 14.5],
  })

  # 記録データを月齢に変換
  birth_d = date(2025, 10, 3)
  plot_rows = []
  if not growth_df.empty:
    for _, r in growth_df.iterrows():
      try:
        d_obj = datetime.strptime(str(r["date"])[:10], "%Y-%m-%d").date()
        m_val = (d_obj.year - birth_d.year) * 12 + (
            d_obj.month - birth_d.month
        ) - (1 if d_obj.day < birth_d.day else 0)
        plot_rows.append({
            "month": max(0, m_val),
            "height": float(r["height_cm"]),
            "weight": float(r["weight_kg"]),
        })
      except Exception:
        pass
  # 現在の入力値もプレビュー点として含める
  cur_m = (g_date.year - birth_d.year) * 12 + (g_date.month - birth_d.month) - (
      1 if g_date.day < birth_d.day else 0
  )
  plot_rows.append(
      {"month": max(0, cur_m), "height": g_height, "weight": g_weight}
  )
  my_plot_df = pd.DataFrame(plot_rows).sort_values("month")

  fig, (ax_h, ax_w) = plt.subplots(2, 1, figsize=(6.5, 6.5), dpi=130)
  fig.patch.set_facecolor("#FFFDF5")

  ax_h.fill_between(
      std_df["month"],
      std_df["h_min"],
      std_df["h_max"],
      color="#FFB74D",
      alpha=0.2,
      label="身長標準範囲 (3-97%)",
  )
  ax_h.plot(
      my_plot_df["month"],
      my_plot_df["height"],
      marker="o",
      color="#FF7043",
      linewidth=2,
      label="ときちか",
  )
  ax_h.set_title("身長 (cm)")
  ax_h.set_xlim(0, 24)
  ax_h.grid(True, linestyle=":", alpha=0.5)
  ax_h.legend(loc="upper left")

  ax_w.fill_between(
      std_df["month"],
      std_df["w_min"],
      std_df["w_max"],
      color="#64B5F6",
      alpha=0.2,
      label="体重標準範囲 (3-97%)",
  )
  ax_w.plot(
      my_plot_df["month"],
      my_plot_df["weight"],
      marker="s",
      color="#1E88E5",
      linewidth=2,
      label="ときちか",
  )
  ax_w.set_title("体重 (kg)")
  ax_w.set_xlabel("月齢（ヶ月）")
  ax_w.set_xlim(0, 24)
  ax_w.grid(True, linestyle=":", alpha=0.5)
  ax_w.legend(loc="upper left")

  plt.tight_layout()
  st.pyplot(fig)

# ==========================================
# 📸 タブ5：Googleフォト（ときちかアルバム）
# ==========================================
with tab_photo:
  st.subheader("📸 ときちかアルバム（Googleフォト連携）")
  st.markdown(
      """
    <div class="happy-card">
        <b>Googleフォトの「ときちか」アルバム連携エリア</b><br>
        まずはアルバムをワンタップで開ける導線を用意しています。API認証を設定すると、カレンダーの日付ごとの写真をここへ呼び出せるように拡張できます。
    </div>
    """,
      unsafe_allow_html=True,
  )
  album_link = st.secrets.get(
      "GOOGLE_PHOTO_ALBUM_URL", "https://photos.google.com/"
  )
  st.link_button("📱 Googleフォトのアルバムを開く", album_link)
