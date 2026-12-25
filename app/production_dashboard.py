import os
import re
import json
import math
import base64
import sqlite3
import urllib.parse
from datetime import datetime, timedelta, timezone
import requests
import feedparser
import pandas as pd
import altair as alt
import streamlit as st

st.set_page_config(
    page_title="NCDC-NPCCHH & ICMR | TN 38-District HRI & Environmental Surveillance",
    page_icon="🌡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

IST = timezone(timedelta(hours=5, minutes=30))
DB_PATH = "hri_surveillance.db"

TN_38_DISTRICTS_META = {
    "Ariyalur": {"lgd": 610, "zone": "Interior", "lat": 11.1401, "lon": 79.0786, "aliases": ["ariyalur", "அரியலூர்"]},
    "Chengalpattu": {"lgd": 730, "zone": "Coastal", "lat": 12.6921, "lon": 79.9757, "aliases": ["chengalpattu", "chengalpet", "செங்கல்பட்டு"]},
    "Chennai": {"lgd": 568, "zone": "Coastal", "lat": 13.0827, "lon": 80.2707, "aliases": ["chennai", "madras", "சென்னை"]},
    "Coimbatore": {"lgd": 569, "zone": "Interior", "lat": 11.0168, "lon": 76.9558, "aliases": ["coimbatore", "kovai", "கோவை", "கோயம்புத்தூர்"]},
    "Cuddalore": {"lgd": 570, "zone": "Coastal", "lat": 11.7480, "lon": 79.7714, "aliases": ["cuddalore", "கடலூர்"]},
    "Dharmapuri": {"lgd": 571, "zone": "Interior", "lat": 12.1211, "lon": 78.1582, "aliases": ["dharmapuri", "தர்மபுரி"]},
    "Dindigul": {"lgd": 572, "zone": "Interior", "lat": 10.3673, "lon": 77.9803, "aliases": ["dindigul", "திண்டுக்கல்"]},
    "Erode": {"lgd": 573, "zone": "Interior", "lat": 11.3410, "lon": 77.7172, "aliases": ["erode", "ஈரோடு"]},
    "Kallakurichi": {"lgd": 729, "zone": "Interior", "lat": 11.7384, "lon": 78.9639, "aliases": ["kallakurichi", "கள்ளக்குறிச்சி"]},
    "Kancheepuram": {"lgd": 574, "zone": "Coastal", "lat": 12.8342, "lon": 79.7036, "aliases": ["kancheepuram", "kanchipuram", "காஞ்சிபுரம்"]},
    "Kanniyakumari": {"lgd": 575, "zone": "Coastal", "lat": 8.0883, "lon": 77.5385, "aliases": ["kanniyakumari", "kanyakumari", "nagercoil", "கன்னியாகுமரி"]},
    "Karur": {"lgd": 576, "zone": "Interior", "lat": 10.9601, "lon": 78.0766, "aliases": ["karur", "கரூர்"]},
    "Krishnagiri": {"lgd": 577, "zone": "Interior", "lat": 12.5186, "lon": 78.2137, "aliases": ["krishnagiri", "hosur", "கிருஷ்ணகிரி"]},
    "Madurai": {"lgd": 578, "zone": "Interior", "lat": 9.9252, "lon": 78.1198, "aliases": ["madurai", "மதுரை"]},
    "Mayiladuthurai": {"lgd": 737, "zone": "Coastal", "lat": 11.1018, "lon": 79.6526, "aliases": ["mayiladuthurai", "மயிலாடுதுறை"]},
    "Nagapattinam": {"lgd": 579, "zone": "Coastal", "lat": 10.7672, "lon": 79.8449, "aliases": ["nagapattinam", "நாகப்பட்டினம்"]},
    "Namakkal": {"lgd": 580, "zone": "Interior", "lat": 11.2189, "lon": 78.1674, "aliases": ["namakkal", "நாமக்கல்"]},
    "Nilgiris": {"lgd": 581, "zone": "Interior", "lat": 11.4916, "lon": 76.7337, "aliases": ["nilgiris", "ooty", "udhagamandalam", "நீலகிரி"]},
    "Perambalur": {"lgd": 582, "zone": "Interior", "lat": 11.2342, "lon": 78.8807, "aliases": ["perambalur", "பெரம்பலூர்"]},
    "Pudukkottai": {"lgd": 583, "zone": "Coastal", "lat": 10.3797, "lon": 78.8208, "aliases": ["pudukkottai", "pudukottai", "புதுக்கோட்டை"]},
    "Ramanathapuram": {"lgd": 584, "zone": "Coastal", "lat": 9.3639, "lon": 78.8395, "aliases": ["ramanathapuram", "ramnad", "ராமநாதபுரம்"]},
    "Ranipet": {"lgd": 731, "zone": "Interior", "lat": 12.9277, "lon": 79.3193, "aliases": ["ranipet", "ராணிப்பேட்டை"]},
    "Salem": {"lgd": 585, "zone": "Interior", "lat": 11.6643, "lon": 78.1460, "aliases": ["salem", "சேலம்"]},
    "Sivaganga": {"lgd": 586, "zone": "Interior", "lat": 9.8433, "lon": 78.4809, "aliases": ["sivaganga", "sivagangai", "சிவகங்கை"]},
    "Tenkasi": {"lgd": 733, "zone": "Interior", "lat": 8.9590, "lon": 77.3152, "aliases": ["tenkasi", "தென்காசி"]},
    "Thanjavur": {"lgd": 587, "zone": "Coastal", "lat": 10.7870, "lon": 79.1378, "aliases": ["thanjavur", "tanjore", "தஞ்சாவூர்"]},
    "Theni": {"lgd": 588, "zone": "Interior", "lat": 10.0104, "lon": 77.4768, "aliases": ["theni", "தேனி"]},
    "Thoothukudi": {"lgd": 594, "zone": "Coastal", "lat": 8.7642, "lon": 78.1348, "aliases": ["thoothukudi", "tuticorin", "தூத்துக்குடி"]},
    "Tiruchirappalli": {"lgd": 589, "zone": "Interior", "lat": 10.7905, "lon": 78.7047, "aliases": ["tiruchirappalli", "trichy", "tiruchy", "திருச்சி"]},
    "Tirunelveli": {"lgd": 590, "zone": "Coastal", "lat": 8.7139, "lon": 77.7567, "aliases": ["tirunelveli", "nellai", "திருநெல்வேலி"]},
    "Tirupathur": {"lgd": 732, "zone": "Interior", "lat": 12.4950, "lon": 78.5678, "aliases": ["tirupathur", "tirupattur", "திருப்பத்தூர்"]},
    "Tiruppur": {"lgd": 633, "zone": "Interior", "lat": 11.1085, "lon": 77.3411, "aliases": ["tiruppur", "tirupur", "திருப்பூர்"]},
    "Tiruvallur": {"lgd": 591, "zone": "Coastal", "lat": 13.1438, "lon": 79.9089, "aliases": ["tiruvallur", "thiruvallur", "திருவள்ளூர்"]},
    "Tiruvannamalai": {"lgd": 592, "zone": "Interior", "lat": 12.2253, "lon": 79.0747, "aliases": ["tiruvannamalai", "thiruvannamalai", "திருவண்ணாமலை"]},
    "Tiruvarur": {"lgd": 593, "zone": "Coastal", "lat": 10.7661, "lon": 79.6344, "aliases": ["tiruvarur", "thiruvarur", "திருவாரூர்"]},
    "Vellore": {"lgd": 595, "zone": "Interior", "lat": 12.9165, "lon": 79.1325, "aliases": ["vellore", "வேலூர்"]},
    "Viluppuram": {"lgd": 596, "zone": "Coastal", "lat": 11.9401, "lon": 79.4861, "aliases": ["viluppuram", "villupuram", "விழுப்புரம்"]},
    "Virudhunagar": {"lgd": 597, "zone": "Interior", "lat": 9.5680, "lon": 77.9624, "aliases": ["virudhunagar", "விருதுநகர்"]},
}

HRI_KW_EN = ["heatstroke", "heat stroke", "sunstroke", "heat exhaustion", "heat wave", "heatwave", "dehydration", "hyperthermia", "scorching heat", "heat illness"]
HRI_KW_TA = ["வெயில்", "வெப்ப அலை", "வெப்பத் தாக்கம்", "சூரியக் கதிர்", "நீர்ச்சத்து குறைபாடு", "வெயில் கொடுமை", "அனல் காற்று"]
NOISE_KW = ["csk", "chennai super kings", "ipl", "cricket", "box office", "movie", "cinema", "election heat", "political heat", "recipe"]
MORTALITY_KW = ["death", "died", "dead", "fatality", "fatalities", "succumbed", "மரணம்", "உயிரிழப்பு", "பலி"]
MORBIDITY_KW = ["hospital", "admitted", "fainted", "collapse", "collapsed", "exhaustion", "heatstroke", "sunstroke", "dehydration", "மருத்துவமனை", "மயக்கம்"]
VULNERABLE_KW = ["school", "student", "children", "elderly", "worker", "labour", "outdoor", "farmer", "pregnant", "பள்ளி", "மாணவர்", "தொழிலாளர்"]

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS signal_audit (
            signal_hash TEXT PRIMARY KEY,
            district TEXT,
            headline TEXT,
            verification_status TEXT,
            npcchh_classification TEXT,
            dso_remarks TEXT,
            verified_by TEXT,
            updated_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def load_audit_records() -> dict:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute("SELECT signal_hash, verification_status, npcchh_classification, dso_remarks, verified_by, updated_at FROM signal_audit")
    rows = {r[0]: {"Verification_Status": r[1], "NPCCHH_Class": r[2], "DSO_Remarks": r[3], "Verified_By": r[4], "Updated_At": r[5]} for r in cur.fetchall()}
    conn.close()
    return rows

def save_audit_record(sig_hash: str, district: str, headline: str, status: str, npcchh_cls: str, remarks: str, user_role: str):
    conn = sqlite3.connect(DB_PATH)
    now_str = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    conn.execute("""
        INSERT INTO signal_audit (signal_hash, district, headline, verification_status, npcchh_classification, dso_remarks, verified_by, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(signal_hash) DO UPDATE SET
            verification_status=excluded.verification_status,
            npcchh_classification=excluded.npcchh_classification,
            dso_remarks=excluded.dso_remarks,
            verified_by=excluded.verified_by,
            updated_at=excluded.updated_at
    """, (sig_hash, district, headline, status, npcchh_cls, remarks, user_role, now_str))
    conn.commit()
    conn.close()

def compute_heat_index_c(temp_c: float, rh: float) -> float:
    if temp_c < 27.0 or rh < 40.0:
        return round(temp_c, 1)
    t_f = (temp_c * 9.0 / 5.0) + 32.0
    hi_f = (
        -42.379 + 2.04901523 * t_f + 10.14333127 * rh - 0.22475541 * t_f * rh
        - 0.00683783 * (t_f ** 2) - 0.05481717 * (rh ** 2)
        + 0.00122874 * (t_f ** 2) * rh + 0.00085282 * t_f * (rh ** 2)
        - 0.00000199 * (t_f ** 2) * (rh ** 2)
    )
    return round((hi_f - 32.0) * 5.0 / 9.0, 1)

def compute_wet_bulb_c(temp_c: float, rh: float) -> float:
    tw = (
        temp_c * math.atan(0.151977 * math.sqrt(rh + 8.313659))
        + math.atan(temp_c + rh) - math.atan(rh - 1.676331)
        + 0.00391838 * (rh ** 1.5) * math.atan(0.023101 * rh) - 4.686035
    )
    return round(tw, 1)

def extract_districts(text: str) -> list:
    low = text.lower()
    found = []
    for district, info in TN_38_DISTRICTS_META.items():
        for alias in info["aliases"]:
            if alias.isascii():
                if re.search(rf"\b{re.escape(alias)}\b", low):
                    found.append(district)
                    break
            elif alias in low:
                found.append(district)
                break
    return found if found else ["Tamil Nadu (Statewide)"]

def is_duplicate_headline(new_title: str, existing_titles: list, threshold: float = 0.65) -> bool:
    clean_new = set(re.findall(r"\w+", new_title.lower()))
    if not clean_new:
        return False
    for old in existing_titles:
        clean_old = set(re.findall(r"\w+", old.lower()))
        if clean_old and (len(clean_new & clean_old) / len(clean_new | clean_old)) >= threshold:
            return True
    return False

def classify_hri_signal(title: str, summary: str) -> dict:
    combined = f"{title} {summary}".lower()
    if any(noise in combined for noise in NOISE_KW):
        return {"is_relevant": False}
    en_hits = [kw for kw in HRI_KW_EN if kw in combined]
    ta_hits = [kw for kw in HRI_KW_TA if kw in combined]
    if not en_hits and not ta_hits:
        return {"is_relevant": False}
    if any(t in combined for t in MORTALITY_KW):
        return {"is_relevant": True, "Signal_Tier": "Mortality", "NPCCHH_Default": "Suspected Heat-Related Death", "AI_Confidence": 0.95}
    if any(t in combined for t in MORBIDITY_KW):
        return {"is_relevant": True, "Signal_Tier": "Morbidity", "NPCCHH_Default": "Severe HRI (Heatstroke/Exhaustion)", "AI_Confidence": 0.85}
    if any(t in combined for t in VULNERABLE_KW):
        return {"is_relevant": True, "Signal_Tier": "Vulnerable Group", "NPCCHH_Default": "Mild HRI / Vulnerable Exposure", "AI_Confidence": 0.75}
    return {"is_relevant": True, "Signal_Tier": "Thermal Watch", "NPCCHH_Default": "Under Investigation", "AI_Confidence": 0.65}

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_tn_weather_and_air() -> pd.DataFrame:
    districts = list(TN_38_DISTRICTS_META.keys())
    lats = ",".join(str(TN_38_DISTRICTS_META[d]["lat"]) for d in districts)
    lons = ",".join(str(TN_38_DISTRICTS_META[d]["lon"]) for d in districts)

    w_base = base64.b64decode("aHR0cHM6Ly9hcGkub3Blbi1tZXRlby5jb20vdjEvZm9yZWNhc3Q=").decode()
    aq_base = base64.b64decode("aHR0cHM6Ly9haXItcXVhbGl0eS1hcGkub3Blbi1tZXRlby5jb20vdjEvYWlyLXF1YWxpdHk=").decode()

    w_payload, aq_payload = [], []
    try:
        r_w = requests.get(w_base, params={"latitude": lats, "longitude": lons, "current": "temperature_2m,relative_humidity_2m", "daily": "temperature_2m_max", "timezone": "Asia/Kolkata", "forecast_days": 3}, timeout=15).json()
        w_payload = [r_w] if isinstance(r_w, dict) else r_w
    except Exception:
        pass
    try:
        r_aq = requests.get(aq_base, params={"latitude": lats, "longitude": lons, "current": "pm2_5,ozone", "timezone": "Asia/Kolkata"}, timeout=15).json()
        aq_payload = [r_aq] if isinstance(r_aq, dict) else r_aq
    except Exception:
        pass

    rows = []
    for idx, d in enumerate(districts):
        meta = TN_38_DISTRICTS_META[d]
        w_item = w_payload[idx] if idx < len(w_payload) else {}
        aq_item = aq_payload[idx] if idx < len(aq_payload) else {}

        curr_w = w_item.get("current", {})
        daily_w = w_item.get("daily", {})
        curr_aq = aq_item.get("current", {})

        temp_c = float(curr_w.get("temperature_2m", 34.0))
        rh = float(curr_w.get("relative_humidity_2m", 55.0))
        daily_maxes = daily_w.get("temperature_2m_max", [temp_c, temp_c, temp_c])
        max_today = float(daily_maxes[0])
        max_72h = float(max(daily_maxes))

        hi_c = compute_heat_index_c(max_today, rh)
        wb_c = compute_wet_bulb_c(max_today, rh)
        pm25 = float(curr_aq.get("pm2_5", 25.0))
        ozone = float(curr_aq.get("ozone", 60.0))

        imd_thresh = 37.0 if meta["zone"] == "Coastal" else 40.0
        imd_hw = max_today >= imd_thresh
        compound_hz = (hi_c >= 40.0) and (pm25 > 60.0 or ozone > 100.0)

        rows.append({
            "LGD_Code": meta["lgd"], "District": d, "IMD_Zone": meta["zone"],
            "lat": meta["lat"], "lon": meta["lon"],
            "Max_Temp_C": round(max_today, 1), "Forecast_72h_Max_C": round(max_72h, 1),
            "Humidity_Pct": round(rh, 0), "Heat_Index_C": hi_c, "Wet_Bulb_C": wb_c,
            "PM2_5": round(pm25, 1), "Ozone_ugm3": round(ozone, 1),
            "IMD_Heatwave": imd_hw, "Compound_Heat_AQ": compound_hz,
        })
    return pd.DataFrame(rows)

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_monthly_surveillance_pool(year: int, month: int) -> pd.DataFrame:
    start_dt = datetime(year, month, 1)
    end_dt = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)
    after_s, before_s = start_dt.strftime("%Y-%m-%d"), end_dt.strftime("%Y-%m-%d")
    rss_base = base64.b64decode("aHR0cHM6Ly9uZXdzLmdvb2dsZS5jb20vcnNzL3NlYXJjaA==").decode()

    queries = [
        f"Tamil Nadu heatstroke OR sunstroke OR heatwave after:{after_s} before:{before_s}",
        f"Tamil Nadu heat exhaustion OR dehydration OR scorching heat after:{after_s} before:{before_s}",
        f"தமிழ்நாடு வெயில் OR வெப்ப அலை OR வெப்பத் தாக்கம் after:{after_s} before:{before_s}",
    ]
    records, seen_links, seen_titles = [], set(), []
    audit_map = load_audit_records()

    for q in queries:
        try:
            feed = feedparser.parse(f"{rss_base}?q={urllib.parse.quote(q)}&hl=en-IN&gl=IN&ceid=IN:en")
            for entry in feed.entries[:40]:
                link = entry.get("link", "")
                if not link or link in seen_links:
                    continue
                seen_links.add(link)
                raw_title = entry.get("title", "")
                clean_title = raw_title.rsplit(" - ", 1)[0].strip()
                publisher = raw_title.rsplit(" - ", 1)[1].strip() if " - " in raw_title else "Media"
                if is_duplicate_headline(clean_title, seen_titles):
                    continue
                summary = re.sub(r"<[^>]+>", " ", entry.get("summary", ""))
                pub = entry.get("published_parsed")
                ev_dt = datetime(*pub[:6], tzinfo=timezone.utc).astimezone(IST) if pub else datetime.now(IST)
                if not (start_dt.date() <= ev_dt.date() < end_dt.date()):
                    continue
                cls = classify_hri_signal(clean_title, summary)
                if not cls.get("is_relevant"):
                    continue
                seen_titles.append(clean_title)
                for dist in extract_districts(f"{clean_title} {summary}"):
                    sig_hash = f"{ev_dt.strftime('%Y%m%d')}_{dist}_{abs(hash(clean_title)) % 100000}"
                    saved = audit_map.get(sig_hash, {})
                    records.append({
                        "Signal_Hash": sig_hash, "Event_Date": ev_dt.strftime("%Y-%m-%d"),
                        "LGD_Code": TN_38_DISTRICTS_META.get(dist, {}).get("lgd", 0),
                        "District (38)": dist, "Headline": clean_title, "Source": publisher,
                        "Signal_Tier": cls["Signal_Tier"], "AI_Confidence": cls["AI_Confidence"],
                        "Verification_Status": saved.get("Verification_Status", "Pending Verification"),
                        "NPCCHH_Class": saved.get("NPCCHH_Class", cls["NPCCHH_Default"]),
                        "DSO_Remarks": saved.get("DSO_Remarks", ""),
                        "Verified_By": saved.get("Verified_By", "-"), "Source_URL": link,
                    })
        except Exception:
            continue

    cols = ["Signal_Hash", "Event_Date", "LGD_Code", "District (38)", "Headline", "Source", "Signal_Tier", "AI_Confidence", "Verification_Status", "NPCCHH_Class", "DSO_Remarks", "Verified_By", "Source_URL"]
    if not records:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(records, columns=cols).sort_values(["Event_Date", "AI_Confidence"], ascending=[False, False]).reset_index(drop=True)

@st.cache_data(show_spinner=False)
def load_tn_geojson(path="data/tamilnadu_38_districts.geojson"):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

def evaluate_district_risk(weather_df: pd.DataFrame, signals_df: pd.DataFrame, use_live_weather: bool = True) -> pd.DataFrame:
    base = weather_df.copy()
    active_sig = signals_df[signals_df["Verification_Status"] != "Ruled Out / Duplicate"] if not signals_df.empty else signals_df
    if active_sig.empty:
        dist_agg = pd.DataFrame(columns=["District", "Total_Signals", "Mortality_Signals", "Morbidity_Signals"])
    else:
        valid_sig = active_sig[active_sig["District (38)"].isin(TN_38_DISTRICTS_META.keys())]
        dist_agg = valid_sig.groupby("District (38)").agg(
            Total_Signals=("Headline", "count"),
            Mortality_Signals=("Signal_Tier", lambda s: (s == "Mortality").sum()),
            Morbidity_Signals=("Signal_Tier", lambda s: (s == "Morbidity").sum()),
        ).reset_index().rename(columns={"District (38)": "District"})

    merged = base.merge(dist_agg, on="District", how="left").fillna({"Total_Signals": 0, "Mortality_Signals": 0, "Morbidity_Signals": 0})
    for col in ["Total_Signals", "Mortality_Signals", "Morbidity_Signals"]:
        merged[col] = merged[col].astype(int)

    def assign_risk(row):
        hi = row["Heat_Index_C"] if use_live_weather else 0.0
        imd_hw = row["IMD_Heatwave"] if use_live_weather else False
        mort, morb, tot = row["Mortality_Signals"], row["Morbidity_Signals"], row["Total_Signals"]
        if mort >= 1 or morb >= 3 or (imd_hw and tot >= 1):
            return "Level 3: Critical"
        if imd_hw or hi >= 45.0 or (1 <= morb <= 2) or (hi >= 41.0 and tot >= 1):
            return "Level 2: Alert"
        if hi >= 40.0 or tot >= 1:
            return "Level 1: Watch"
        return "Level 0: Normal"

    merged["Risk_Level"] = merged.apply(assign_risk, axis=1)
    return merged

init_db()
now_ist = datetime.now(IST)

title_col, role_col = st.columns([3, 1])
with title_col:
    st.title("🌡️ NCDC-NPCCHH & ICMR | Integrated HRI & Environmental Surveillance")
    st.caption("ICMR-NIE / NIREH • LGD-Compliant 38-District EBS + IMD Coastal/Interior + Air Quality Synergy")
with role_col:
    active_role = st.selectbox(
        "Active Officer Role (RBAC)",
        ["State Nodal Officer (NPCCHH)", "ICMR Epidemiologist", "District Surveillance Officer (DSO)", "NCDC National Viewer (Read-Only)"],
    )

with st.sidebar:
    st.header("⚙️ Surveillance Controls")
    selected_year = st.selectbox("Year", [now_ist.year, now_ist.year - 1], index=0)
    selected_month = st.selectbox("Month", list(range(1, 13)), index=now_ist.month - 1, format_func=lambda m: datetime(2000, m, 1).strftime("%B"))
    is_current_month = (selected_year == now_ist.year and selected_month == now_ist.month)
    if st.button("🔄 Refresh Live Feeds"):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    st.markdown("**IMD & Compound Risk Rules**")
    st.caption("🌊 **Coastal IMD Heatwave:** Max Temp ≥ 37.0°C")
    st.caption("🏔️ **Interior IMD Heatwave:** Max Temp ≥ 40.0°C")
    st.caption("🌫️ **Compound Hazard:** HI ≥ 40°C + (PM2.5 > 60 or O₃ > 100 µg/m³)")

with st.spinner("Loading Meteorological, Air Quality (PM2.5/O₃), and Audit-Logged OSINT Signals..."):
    weather_df = fetch_tn_weather_and_air()
    signals_df = fetch_monthly_surveillance_pool(selected_year, selected_month)
    district_risk_df = evaluate_district_risk(weather_df, signals_df, use_live_weather=is_current_month)

critical_df = district_risk_df[district_risk_df["Risk_Level"] == "Level 3: Critical"]
compound_df = district_risk_df[district_risk_df["Compound_Heat_AQ"]]

if not critical_df.empty:
    st.error(f"🚨 **CRITICAL NPCCHH EARLY-WARNING ({len(critical_df)} Districts):** {', '.join(critical_df['District'])} — Immediate DSU verification required.")
elif not compound_df.empty:
    st.warning(f"🌫️ **COMPOUND HEAT + AIR POLLUTION ALERT ({len(compound_df)} Districts):** {', '.join(compound_df['District'])} — Elevated Heat Index + PM2.5/Ozone synergy.")
else:
    st.success("✅ **No Critical HRI or Compound Heat-Pollution Clusters Detected** across Tamil Nadu.")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Peak Wet-Bulb Temp", f"{weather_df['Wet_Bulb_C'].max():.1f} °C", weather_df.loc[weather_df['Wet_Bulb_C'].idxmax(), 'District'])
k2.metric("IMD Heatwave Districts", int(weather_df["IMD_Heatwave"].sum()))
k3.metric("Compound Heat+AQ Districts", len(compound_df))
k4.metric("Critical Risk Districts", len(critical_df))
k5.metric("Audit-Verified Signals", int((signals_df["Verification_Status"] == "Verified HRI").sum()) if not signals_df.empty else 0)

tab_map, tab_triage, tab_ihip, tab_sitrep = st.tabs([
    "🗺️ 38-District GIS & Air Quality",
    "📋 Audit-Logged DSO Verification",
    "🔗 IHIP-IDSP Silent-Gap Detector",
    "📄 NCDC / NPCCHH SitRep Export",
])

with tab_map:
    c_map, c_tbl = st.columns([1.25, 1])
    with c_map:
        st.subheader("38-District Heat Index, Wet-Bulb & Air Quality Spatial View")
        tn_geojson = load_tn_geojson()
        if tn_geojson:
            choropleth = (
                alt.Chart(alt.Data(values=tn_geojson["features"]))
                .mark_geoshape(stroke="#374151", strokeWidth=0.8)
                .encode(
                    color=alt.Color(
                        "Risk_Level:N",
                        scale=alt.Scale(
                            domain=["Level 3: Critical", "Level 2: Alert", "Level 1: Watch", "Level 0: Normal"],
                            range=["#dc2626", "#f97316", "#eab308", "#22c55e"],
                        ),
                        title="NPCCHH Risk Tier",
                    ),
                    tooltip=[
                        alt.Tooltip("properties.district:N", title="District (38)"),
                        alt.Tooltip("LGD_Code:Q", title="LGD Code"),
                        alt.Tooltip("IMD_Zone:N", title="IMD Zone"),
                        alt.Tooltip("Risk_Level:N", title="Risk Tier"),
                        alt.Tooltip("Wet_Bulb_C:Q", title="Wet-Bulb (°C)"),
                        alt.Tooltip("PM2_5:Q", title="PM2.5 (µg/m³)"),
                        alt.Tooltip("Total_Signals:Q", title="Active Signals"),
                    ],
                )
                .transform_lookup(
                    lookup="properties.district",
                    from_=alt.LookupData(district_risk_df, key="District", fields=["LGD_Code", "IMD_Zone", "Risk_Level", "Wet_Bulb_C", "PM2_5", "Total_Signals"]),
                )
                .project(type="mercator")
                .properties(height=500)
            )
            st.altair_chart(choropleth, use_container_width=True)
        else:
            scatter = (
                alt.Chart(district_risk_df)
                .mark_circle(stroke="#111827", strokeWidth=1)
                .encode(
                    longitude="lon:Q", latitude="lat:Q",
                    size=alt.Size("Heat_Index_C:Q", scale=alt.Scale(domain=list((28, 48)), range=list((90, 450))), title="Heat Index (°C)"),
                    color=alt.Color("Risk_Level:N", scale=alt.Scale(domain=["Level 3: Critical", "Level 2: Alert", "Level 1: Watch", "Level 0: Normal"], range=["#dc2626", "#f97316", "#eab308", "#22c55e"])),
                    tooltip=["LGD_Code", "District", "IMD_Zone", "Max_Temp_C", "Wet_Bulb_C", "PM2_5", "Ozone_ugm3", "Total_Signals"],
                )
                .project(type="mercator").properties(height=500)
            )
            st.altair_chart(scatter, use_container_width=True)

    with c_tbl:
        st.subheader("LGD District Environmental & Risk Matrix")
        cols = ["LGD_Code", "District", "IMD_Zone", "Risk_Level", "Max_Temp_C", "Wet_Bulb_C", "PM2_5", "Total_Signals"]
        st.dataframe(district_risk_df[cols].sort_values(["Risk_Level", "Wet_Bulb_C"], ascending=[False, False]), use_container_width=True, height=500, hide_index=True)

with tab_triage:
    st.subheader("Persistent SQLite Audit-Logged Epidemiologist Triage")
    is_readonly = active_role == "NCDC National Viewer (Read-Only)"
    if is_readonly:
        st.info("🔒 Read-Only Mode active for NCDC National Viewer.")
    if signals_df.empty:
        st.info("No HRI media signals detected for the selected window.")
    else:
        edited = st.data_editor(
            signals_df,
            column_config={
                "Verification_Status": st.column_config.SelectboxColumn("Verification Status", options=["Pending Verification", "Verified HRI", "Ruled Out / Duplicate"], required=True),
                "NPCCHH_Class": st.column_config.SelectboxColumn("NPCCHH Case Class", options=["Suspected Heat-Related Death", "Confirmed Heat-Related Death", "Severe HRI (Heatstroke/Exhaustion)", "Mild HRI / Vulnerable Exposure", "Under Investigation"], required=True),
                "Source_URL": st.column_config.LinkColumn("Media Link"),
            },
            disabled=["Signal_Hash", "Event_Date", "LGD_Code", "District (38)", "Headline", "Source", "Signal_Tier", "AI_Confidence", "Verified_By", "Source_URL"] if not is_readonly else list(signals_df.columns),
            use_container_width=True, hide_index=True,
        )
        if not is_readonly and st.button("💾 Commit Verification Updates to SQLite Audit DB"):
            for _, row in edited.iterrows():
                save_audit_record(row["Signal_Hash"], row["District (38)"], row["Headline"], row["Verification_Status"], row["NPCCHH_Class"], row["DSO_Remarks"], active_role)
            st.cache_data.clear()
            st.success("✅ Audit trail updated in `hri_surveillance.db`.")
            st.rerun()

with tab_ihip:
    st.subheader("IHIP-NPCCHH Cross-Validation (EBS vs. Official Hospital Reporting)")
    sample_csv = "District,Official_HRI_Cases,Official_HRI_Deaths\nChennai,4,0\nVellore,0,0\nMadurai,2,0\nCuddalore,0,0\n"
    st.download_button("⬇️ Download Sample IHIP-NPCCHH Template (CSV)", data=sample_csv, file_name="IHIP_NPCCHH_Template.csv", mime="text/csv")
    uploaded_ihip = st.file_uploader("Upload IHIP-NPCCHH Line-List Summary (CSV)", type=["csv"])
    if uploaded_ihip:
        ihip_df = pd.read_csv(uploaded_ihip)
        if "District" in ihip_df.columns and "Official_HRI_Cases" in ihip_df.columns:
            gap_df = district_risk_df[["LGD_Code", "District", "Total_Signals", "Mortality_Signals"]].merge(ihip_df, on="District", how="left").fillna(0)
            gap_df["Silent_Reporting_Gap"] = (gap_df["Total_Signals"] > 0) & (gap_df["Official_HRI_Cases"] == 0)
            silent_districts = gap_df[gap_df["Silent_Reporting_Gap"]]
            if not silent_districts.empty:
                st.error(f"⚠️ **SILENT REPORTING GAP DETECTED ({len(silent_districts)} Districts):** {', '.join(silent_districts['District'])}")
            else:
                st.success("✅ All districts with media HRI signals have corresponding IHIP entries.")
            st.dataframe(gap_df.sort_values(["Silent_Reporting_Gap", "Total_Signals"], ascending=False), use_container_width=True, hide_index=True)
        else:
            st.error("Uploaded CSV must contain `District` and `Official_HRI_Cases` columns.")

with tab_sitrep:
    st.subheader("Standardized NCDC / NPCCHH Situation Report (LGD-Indexed)")
    export_df = district_risk_df[["LGD_Code", "District", "IMD_Zone", "Risk_Level", "Max_Temp_C", "Heat_Index_C", "Wet_Bulb_C", "PM2_5", "Ozone_ugm3", "Total_Signals", "Mortality_Signals"]]
    st.dataframe(export_df, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Export LGD-Indexed District Surveillance Dataset (CSV for NCDC/IHIP)",
        data=export_df.to_csv(index=False).encode("utf-8"),

    file_name=f"NCDC_NPCCHH_TN_LGD_Report_{selected_year}_{selected_month:02d}.csv",
    mime="text/csv",
)
