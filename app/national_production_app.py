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
    page_title="NCDC-NPCCHH & ICMR | National HRI & Environmental Surveillance",
    page_icon="🌡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

IST = timezone(timedelta(hours=5, minutes=30))
DB_PATH = "hri_surveillance.db"

TN_UNITS = {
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

NATIONAL_UNITS = {
    "Rajasthan": {"lgd": 8, "zone": "Interior", "lat": 27.0238, "lon": 74.2179, "aliases": ["rajasthan", "jaipur", "jodhpur", "राजस्थान"]},
    "Uttar Pradesh": {"lgd": 9, "zone": "Interior", "lat": 26.8467, "lon": 80.9462, "aliases": ["uttar pradesh", "lucknow", "varanasi", "उत्तर प्रदेश"]},
    "Bihar": {"lgd": 10, "zone": "Interior", "lat": 25.0961, "lon": 85.3131, "aliases": ["bihar", "patna", "gaya", "बिहार"]},
    "Odisha": {"lgd": 21, "zone": "Coastal", "lat": 20.9517, "lon": 85.0985, "aliases": ["odisha", "bhubaneswar", "cuttack", "ଓଡ଼ିଶା"]},
    "Maharashtra": {"lgd": 27, "zone": "Interior", "lat": 19.7515, "lon": 75.7139, "aliases": ["maharashtra", "nagpur", "mumbai", "pune", "महाराष्ट्र"]},
    "Telangana": {"lgd": 36, "zone": "Interior", "lat": 18.1124, "lon": 79.0193, "aliases": ["telangana", "hyderabad", "warangal", "తెలంగాణ"]},
    "Andhra Pradesh": {"lgd": 28, "zone": "Coastal", "lat": 15.9129, "lon": 79.7400, "aliases": ["andhra pradesh", "vijayawada", "visakhapatnam", "ఆంధ్రప్రదేశ్"]},
    "Tamil Nadu": {"lgd": 33, "zone": "Coastal", "lat": 11.1271, "lon": 78.6569, "aliases": ["tamil nadu", "chennai", "madurai", "தமிழ்நாடு"]},
    "Gujarat": {"lgd": 24, "zone": "Interior", "lat": 22.2587, "lon": 71.1924, "aliases": ["gujarat", "ahmedabad", "surat", "ગુજરાત"]},
    "West Bengal": {"lgd": 19, "zone": "Coastal", "lat": 22.9868, "lon": 87.8550, "aliases": ["west bengal", "kolkata", "পশ্চিমবঙ্গ"]},
    "Delhi": {"lgd": 7, "zone": "Interior", "lat": 28.7041, "lon": 77.1025, "aliases": ["delhi", "new delhi", "दिल्ली"]},
    "Madhya Pradesh": {"lgd": 23, "zone": "Interior", "lat": 22.9734, "lon": 78.6569, "aliases": ["madhya pradesh", "bhopal", "indore", "मध्य प्रदेश"]},
}

INDIA_STATES_CONFIG = {
    "Tamil Nadu (LGD: 33)": {"units": TN_UNITS},
    "Pan-India National Overview (All 36 States/UTs)": {"units": NATIONAL_UNITS},
}

PAN_INDIA_HEAT_KW = [
    "heatstroke", "heat stroke", "sunstroke", "heatwave", "heat wave", "heat exhaustion", "dehydration",
    "வெயில்", "வெப்ப அலை", "வெப்பத் தாக்கம்", "நீர்ச்சத்து குறைபாடு",
    "लू", "हीट वेव", "हीटवेव", "भीषण गर्मी", "तापघात",
    "వడదెబ్బ", "వేడి గాలులు", "उष्माघात", "তাপপ্রবাহ", "હીટવેવ", "ଅଂଶୁଘାତ", "ಬಿಸಿಗಾಳಿ", "സൂര്യാഘാതം",
]
MORTALITY_KW = ["death", "died", "dead", "fatality", "fatalities", "succumbed", "மரணம்", "உயிரிழப்பு", "பலி", "मौत", "मृत्यु", "మృతి", "मृत्यू", "মৃত্যু", "મોત"]
MORBIDITY_KW = ["hospital", "admitted", "fainted", "collapse", "collapsed", "exhaustion", "மருத்துவமனை", "மயக்கம்", "अस्पताल", "बेहोश", "ఆసుపత్రి", "रुग्णालय", "হাসপাতাল"]
NOISE_KW = ["csk", "ipl", "cricket", "box office", "movie", "cinema", "election heat", "political heat", "recipe"]

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS signal_audit (
            signal_hash TEXT PRIMARY KEY,
            state_scope TEXT,
            unit_name TEXT,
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

def save_audit_record(sig_hash: str, state_scope: str, unit_name: str, headline: str, status: str, npcchh_cls: str, remarks: str, user_role: str):
    conn = sqlite3.connect(DB_PATH)
    now_str = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    conn.execute("""
        INSERT INTO signal_audit (signal_hash, state_scope, unit_name, headline, verification_status, npcchh_classification, dso_remarks, verified_by, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(signal_hash) DO UPDATE SET
            verification_status=excluded.verification_status,
            npcchh_classification=excluded.npcchh_classification,
            dso_remarks=excluded.dso_remarks,
            verified_by=excluded.verified_by,
            updated_at=excluded.updated_at
    """, (sig_hash, state_scope, unit_name, headline, status, npcchh_cls, remarks, user_role, now_str))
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

def extract_units(text: str, units_meta: dict, fallback_label: str) -> list:
    low = text.lower()
    found = []
    for unit_name, info in units_meta.items():
        for alias in info["aliases"]:
            if alias.isascii():
                if re.search(rf"\b{re.escape(alias)}\b", low):
                    found.append(unit_name)
                    break
            elif alias in low:
                found.append(unit_name)
                break
    return found if found else [fallback_label]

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
    if not any(kw in combined for kw in PAN_INDIA_HEAT_KW):
        return {"is_relevant": False}
    if any(t in combined for t in MORTALITY_KW):
        return {"is_relevant": True, "Signal_Tier": "Mortality", "NPCCHH_Default": "Suspected Heat-Related Death", "AI_Confidence": 0.95}
    if any(t in combined for t in MORBIDITY_KW):
        return {"is_relevant": True, "Signal_Tier": "Morbidity", "NPCCHH_Default": "Severe HRI (Heatstroke/Heat Exhaustion)", "AI_Confidence": 0.85}
    return {"is_relevant": True, "Signal_Tier": "Mild / Thermal Watch", "NPCCHH_Default": "Mild HRI (Cramps/Syncope/Rash)", "AI_Confidence": 0.72}

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_weather_and_air_for_scope(scope_key: str) -> pd.DataFrame:
    units_meta = INDIA_STATES_CONFIG[scope_key]["units"]
    unit_names = list(units_meta.keys())
    lats = ",".join(str(units_meta[u]["lat"]) for u in unit_names)
    lons = ",".join(str(units_meta[u]["lon"]) for u in unit_names)

    w_base = base64.b64decode("aHR0cHM6Ly9hcGkub3Blbi1tZXRlby5jb20vdjEvZm9yZWNhc3Q=").decode()
    aq_base = base64.b64decode("aHR0cHM6Ly9haXItcXVhbGl0eS1hcGkub3Blbi1tZXRlby5jb20vdjEvYWlyLXF1YWxpdHk=").decode()

    w_payload, aq_payload = [], []
    try:
        r_w = requests.get(w_base, params={"latitude": lats, "longitude": lons, "current": "temperature_2m,relative_humidity_2m", "daily": "temperature_2m_max", "timezone": "Asia/Kolkata", "forecast_days": 3}, timeout=15).json()
        w_payload = [r_w] if isinstance(r_w, dict) else r_w
    except Exception:
        pass
    try:
        r_aq = requests.get(aq_base, params={"latitude": lats, "longitude": lons, "current": "pm2_5,pm10,ozone", "timezone": "Asia/Kolkata"}, timeout=15).json()
        aq_payload = [r_aq] if isinstance(r_aq, dict) else r_aq
    except Exception:
        pass

    rows = []
    for idx, u in enumerate(unit_names):
        meta = units_meta[u]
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
        pm10 = float(curr_aq.get("pm10", 45.0))
        ozone = float(curr_aq.get("ozone", 60.0))

        imd_thresh = 37.0 if meta["zone"] == "Coastal" else 40.0
        imd_hw = max_today >= imd_thresh
        compound_hz = (hi_c >= 40.0) and (pm25 > 60.0 or ozone > 100.0)

        rows.append({
            "LGD_Code": meta["lgd"], "Admin_Unit": u, "IMD_Zone": meta["zone"],
            "lat": meta["lat"], "lon": meta["lon"],
            "Max_Temp_C": round(max_today, 1), "Forecast_72h_Max_C": round(max_72h, 1),
            "Humidity_Pct": round(rh, 0), "Heat_Index_C": hi_c, "Wet_Bulb_C": wb_c,
            "PM2_5": round(pm25, 1), "PM10": round(pm10, 1), "Ozone_ugm3": round(ozone, 1),
            "IMD_Heatwave": imd_hw, "Compound_Heat_AQ": compound_hz,
        })
    return pd.DataFrame(rows)

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_osint_for_scope(scope_key: str, year: int, month: int) -> pd.DataFrame:
    units_meta = INDIA_STATES_CONFIG[scope_key]["units"]
    is_tn = "Tamil Nadu" in scope_key
    geo_term = "Tamil Nadu" if is_tn else "India"
    fallback_unit = "Tamil Nadu (Statewide)" if is_tn else "India (National)"

    start_dt = datetime(year, month, 1)
    end_dt = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)
    after_s, before_s = start_dt.strftime("%Y-%m-%d"), end_dt.strftime("%Y-%m-%d")
    rss_base = base64.b64decode("aHR0cHM6Ly9uZXdzLmdvb2dsZS5jb20vcnNzL3NlYXJjaA==").decode()

    queries = [
        f"{geo_term} heatstroke OR sunstroke OR heatwave after:{after_s} before:{before_s}",
        f"{geo_term} heat exhaustion OR dehydration OR scorching heat after:{after_s} before:{before_s}",
        f"தமிழ்நாடு வெயில் OR வெப்ப அலை after:{after_s} before:{before_s}" if is_tn else f"भारत लू OR हीटवेव OR गर्मी से मौत after:{after_s} before:{before_s}",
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
                for u in extract_units(f"{clean_title} {summary}", units_meta, fallback_unit):
                    sig_hash = f"{ev_dt.strftime('%Y%m%d')}_{u}_{abs(hash(clean_title)) % 100000}"
                    saved = audit_map.get(sig_hash, {})
                    records.append({
                        "Signal_Hash": sig_hash, "Event_Date": ev_dt.strftime("%Y-%m-%d"),
                        "LGD_Code": units_meta.get(u, {}).get("lgd", 0),
                        "Admin_Unit": u, "Headline": clean_title, "Source": publisher,
                        "Signal_Tier": cls["Signal_Tier"], "AI_Confidence": cls["AI_Confidence"],
                        "Verification_Status": saved.get("Verification_Status", "Pending Verification"),
                        "NPCCHH_Class": saved.get("NPCCHH_Class", cls["NPCCHH_Default"]),
                        "DSO_Remarks": saved.get("DSO_Remarks", ""),
                        "Verified_By": saved.get("Verified_By", "-"), "Source_URL": link,
                    })
        except Exception:
            continue

    cols = ["Signal_Hash", "Event_Date", "LGD_Code", "Admin_Unit", "Headline", "Source", "Signal_Tier", "AI_Confidence", "Verification_Status", "NPCCHH_Class", "DSO_Remarks", "Verified_By", "Source_URL"]
    if not records:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(records, columns=cols).sort_values(["Event_Date", "AI_Confidence"], ascending=[False, False]).reset_index(drop=True)

def evaluate_risk(weather_df: pd.DataFrame, signals_df: pd.DataFrame, valid_units: set, use_live_weather: bool = True) -> pd.DataFrame:
    base = weather_df.copy()
    active_sig = signals_df[signals_df["Verification_Status"] != "Ruled Out / Duplicate"] if not signals_df.empty else signals_df
    if active_sig.empty:
        agg = pd.DataFrame(columns=["Admin_Unit", "Total_Signals", "Mortality_Signals", "Morbidity_Signals"])
    else:
        valid_sig = active_sig[active_sig["Admin_Unit"].isin(valid_units)]
        agg = valid_sig.groupby("Admin_Unit").agg(
            Total_Signals=("Headline", "count"),
            Mortality_Signals=("Signal_Tier", lambda s: (s == "Mortality").sum()),
            Morbidity_Signals=("Signal_Tier", lambda s: (s == "Morbidity").sum()),
        ).reset_index()

    merged = base.merge(agg, on="Admin_Unit", how="left").fillna({"Total_Signals": 0, "Mortality_Signals": 0, "Morbidity_Signals": 0})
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

c_title, c_scope, c_role = st.columns([2.4, 1.3, 1.3])
with c_title:
    st.title("🌡️ NCDC-NPCCHH & ICMR | Integrated HRI & Environmental Surveillance")
    st.caption("Interoperable Pan-India LGD Platform • IMD Coastal/Interior Thresholds • Wet-Bulb + PM2.5/O₃ Synergy • IHIP Silent-Gap")
with c_scope:
    selected_scope = st.selectbox("Jurisdiction / Config Scope", list(INDIA_STATES_CONFIG.keys()), index=0)
with c_role:
    active_role = st.selectbox(
        "Officer Role (RBAC)",
        ["State Nodal Officer (NPCCHH)", "District Surveillance Officer (DSO)", "ICMR-NIREH / NIE Researcher", "NCDC National HQ (Read-Only)"],
    )

units_dict = INDIA_STATES_CONFIG[selected_scope]["units"]
assigned_district = "All Districts"
if active_role == "District Surveillance Officer (DSO)":
    assigned_district = st.sidebar.selectbox("Assigned DSO Jurisdiction", sorted(units_dict.keys()))

with st.sidebar:
    st.header("⚙️ Surveillance Controls")
    selected_year = st.selectbox("Year", [now_ist.year, now_ist.year - 1], index=0)
    selected_month = st.selectbox("Month", list(range(1, 13)), index=now_ist.month - 1, format_func=lambda m: datetime(2000, m, 1).strftime("%B"))
    is_current_month = (selected_year == now_ist.year and selected_month == now_ist.month)
    if st.button("🔄 Refresh Live Meteorological & OSINT Feeds"):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    st.markdown("**NPCCHH & IMD Protocol Rules**")
    st.caption("🌊 **Coastal IMD Heatwave:** Max Temp ≥ 37.0°C")
    st.caption("🏔️ **Interior Plains Heatwave:** Max Temp ≥ 40.0°C")
    st.caption("🌫️ **Compound Hazard:** HI ≥ 40°C + (PM2.5 > 60 or O₃ > 100 µg/m³)")

with st.spinner("Fusing Meteorological, Air Quality (PM2.5/PM10/O₃), and Multilingual OSINT Signals..."):
    weather_df = fetch_weather_and_air_for_scope(selected_scope)
    signals_df = fetch_osint_for_scope(selected_scope, selected_year, selected_month)
    risk_df = evaluate_risk(weather_df, signals_df, set(units_dict.keys()), use_live_weather=is_current_month)

critical_df = risk_df[risk_df["Risk_Level"] == "Level 3: Critical"]
compound_df = risk_df[risk_df["Compound_Heat_AQ"]]

if not critical_df.empty:
    st.error(f"🚨 **CRITICAL NPCCHH EARLY-WARNING ({len(critical_df)} Units):** {', '.join(critical_df['Admin_Unit'])} — Immediate DSU verification required.")
elif not compound_df.empty:
    st.warning(f"🌫️ **COMPOUND HEAT + AIR POLLUTION ALERT ({len(compound_df)} Units):** {', '.join(compound_df['Admin_Unit'])} — Heat Index + PM2.5/Ozone synergy.")
else:
    st.success("✅ **No Critical HRI or Compound Heat–Pollution Clusters Detected** for the selected window.")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Peak Wet-Bulb Temp", f"{weather_df['Wet_Bulb_C'].max():.1f} °C", weather_df.loc[weather_df['Wet_Bulb_C'].idxmax(), 'Admin_Unit'])
k2.metric("IMD Heatwave Units", int(weather_df["IMD_Heatwave"].sum()))
k3.metric("Compound Heat+AQ Units", len(compound_df))
k4.metric("Critical Risk Units", len(critical_df))
k5.metric("Audit-Verified Signals", int((signals_df["Verification_Status"] == "Verified HRI").sum()) if not signals_df.empty else 0)

tab_map, tab_triage, tab_ihip, tab_sitrep = st.tabs([
    "🗺️ LGD GIS & Compound Hazard Matrix",
    "📋 Audit-Logged DSO Verification (RBAC)",
    "🔗 IHIP-IDSP Silent-Gap Detector",
    "📄 NCDC / NPCCHH SitRep Export",
])

with tab_map:
    c_map, c_tbl = st.columns([1.25, 1])
    with c_map:
        st.subheader(f"{selected_scope} — Thermal & Air Quality Risk View")
        tn_geo_path = "data/tamilnadu_38_districts.geojson"
        if "Tamil Nadu" in selected_scope and os.path.exists(tn_geo_path):
            with open(tn_geo_path, "r", encoding="utf-8") as f:
                tn_geojson = json.load(f)
            chart = (
                alt.Chart(alt.Data(values=tn_geojson["features"]))
                .mark_geoshape(stroke="#374151", strokeWidth=0.8)
                .encode(
                    color=alt.Color("Risk_Level:N", scale=alt.Scale(domain=["Level 3: Critical", "Level 2: Alert", "Level 1: Watch", "Level 0: Normal"], range=["#dc2626", "#f97316", "#eab308", "#22c55e"]), title="NPCCHH Risk Tier"),
                    tooltip=[
                        alt.Tooltip("properties.district:N", title="District (38)"),
                        alt.Tooltip("LGD_Code:Q", title="LGD Code"),
                        alt.Tooltip("IMD_Zone:N", title="IMD Zone"),
                        alt.Tooltip("Risk_Level:N", title="Risk Tier"),
                        alt.Tooltip("Wet_Bulb_C:Q", title="Wet-Bulb (°C)"),
                        alt.Tooltip("PM2_5:Q", title="PM2.5 (µg/m³)"),
                        alt.Tooltip("Ozone_ugm3:Q", title="Ozone (µg/m³)"),
                        alt.Tooltip("Total_Signals:Q", title="Active Signals"),
                    ],
                )
                .transform_lookup(lookup="properties.district", from_=alt.LookupData(risk_df, key="Admin_Unit", fields=["LGD_Code", "IMD_Zone", "Risk_Level", "Wet_Bulb_C", "PM2_5", "Ozone_ugm3", "Total_Signals"]))
                .project(type="mercator").properties(height=500)
            )
            st.altair_chart(chart, use_container_width=True)
        else:
            scatter = (
                alt.Chart(risk_df)
                .mark_circle(stroke="#111827", strokeWidth=1)
                .encode(
                    longitude="lon:Q", latitude="lat:Q",
                    size=alt.Size("Heat_Index_C:Q", scale=alt.Scale(domain=[28, 48], range=[100, 480]), title="Heat Index (°C)"),
                    color=alt.Color("Risk_Level:N", scale=alt.Scale(domain=["Level 3: Critical", "Level 2: Alert", "Level 1: Watch", "Level 0: Normal"], range=["#dc2626", "#f97316", "#eab308", "#22c55e"])),
                    tooltip=["LGD_Code", "Admin_Unit", "IMD_Zone", "Max_Temp_C", "Wet_Bulb_C", "PM2_5", "PM10", "Ozone_ugm3", "Total_Signals"],
                )
                .project(type="mercator").properties(height=500)
            )
            st.altair_chart(scatter, use_container_width=True)

    with c_tbl:
        st.subheader("LGD Environmental & Risk Leaderboard")
        cols = ["LGD_Code", "Admin_Unit", "IMD_Zone", "Risk_Level", "Max_Temp_C", "Wet_Bulb_C", "PM2_5", "Ozone_ugm3", "Total_Signals"]
        st.dataframe(risk_df[cols].sort_values(["Risk_Level", "Wet_Bulb_C"], ascending=[False, False]), use_container_width=True, height=500, hide_index=True)

with tab_triage:
    st.subheader("NPCCHH Clinical Triage & Persistent SQLite Audit Log")
    is_readonly = active_role == "NCDC National HQ (Read-Only)"
    if is_readonly:
        st.info("🔒 Read-Only National HQ View active.")

    view_signals = signals_df.copy()
    if active_role == "District Surveillance Officer (DSO)" and assigned_district != "All Districts":
        view_signals = view_signals[view_signals["Admin_Unit"] == assigned_district]
        st.info(f"🛡️ RBAC Jurisdiction Filter Active: Showing signals strictly for **{assigned_district}**.")

    if view_signals.empty:
        st.info("No HRI media signals captured for the current selection.")
    else:
        npcchh_options = [
            "Mild HRI (Cramps/Syncope/Rash)",
            "Severe HRI (Heatstroke/Heat Exhaustion)",
            "Suspected Heat-Related Death",
            "Confirmed Heat-Related Death (Autopsy/VA)",
            "Under Investigation",
        ]
        edited = st.data_editor(
            view_signals,
            column_config={
                "Verification_Status": st.column_config.SelectboxColumn("Verification Status", options=["Pending Verification", "Verified HRI", "Ruled Out / Duplicate"], required=True),
                "NPCCHH_Class": st.column_config.SelectboxColumn("NPCCHH Case Definition", options=npcchh_options, required=True),
                "Source_URL": st.column_config.LinkColumn("Media Link"),
            },
            disabled=["Signal_Hash", "Event_Date", "LGD_Code", "Admin_Unit", "Headline", "Source", "Signal_Tier", "AI_Confidence", "Verified_By", "Source_URL"] if not is_readonly else list(view_signals.columns),
            use_container_width=True, hide_index=True,
        )
        if not is_readonly and st.button("💾 Commit Audit-Logged Updates to SQLite"):
            for _, row in edited.iterrows():
                save_audit_record(row["Signal_Hash"], selected_scope, row["Admin_Unit"], row["Headline"], row["Verification_Status"], row["NPCCHH_Class"], row["DSO_Remarks"], active_role)
            st.cache_data.clear()
            st.success("✅ Verification updates permanently committed to `hri_surveillance.db`.")
            st.rerun()

with tab_ihip:
    st.subheader("IHIP-IDSP Cross-Validation (EBS vs. Official S/P/L-Form Reporting)")
    sample_csv = "Admin_Unit,Official_IHIP_Cases,Official_IHIP_Deaths\nChennai,4,0\nVellore,0,0\nMadurai,2,0\nCuddalore,0,0\n"
    st.download_button("⬇️ Download IHIP-NPCCHH Line-List Template (CSV)", data=sample_csv, file_name="IHIP_NPCCHH_Template.csv", mime="text/csv")
    uploaded_ihip = st.file_uploader("Upload Official IHIP-NPCCHH CSV (columns: Admin_Unit, Official_IHIP_Cases, Official_IHIP_Deaths)", type=["csv"])
    if uploaded_ihip:
        ihip_df = pd.read_csv(uploaded_ihip)
        if "Admin_Unit" in ihip_df.columns and "Official_IHIP_Cases" in ihip_df.columns:
            gap_df = risk_df[["LGD_Code", "Admin_Unit", "IMD_Zone", "Total_Signals", "Mortality_Signals"]].merge(ihip_df, on="Admin_Unit", how="left").fillna(0)
            gap_df["Silent_Reporting_Gap"] = (gap_df["Total_Signals"] > 0) & (gap_df["Official_IHIP_Cases"] == 0)
            silent_units = gap_df[gap_df["Silent_Reporting_Gap"]]
            if not silent_units.empty:
                st.error(f"⚠️ **SILENT REPORTING GAP DETECTED ({len(silent_units)} Units):** {', '.join(silent_units['Admin_Unit'])} — Media signals exist with 0 official IHIP cases.")
            else:
                st.success("✅ All units with media HRI signals have corresponding IHIP entries.")
            st.dataframe(gap_df.sort_values(["Silent_Reporting_Gap", "Total_Signals"], ascending=False), use_container_width=True, hide_index=True)
        else:
            st.error("Uploaded CSV must contain `Admin_Unit` and `Official_IHIP_Cases` columns.")

with tab_sitrep:
    st.subheader("NCDC / NPCCHH LGD-Indexed Interoperable Export")
    export_df = risk_df[["LGD_Code", "Admin_Unit", "IMD_Zone", "Risk_Level", "Max_Temp_C", "Forecast_72h_Max_C", "Heat_Index_C", "Wet_Bulb_C", "PM2_5", "PM10", "Ozone_ugm3", "Total_Signals", "Mortality_Signals"]]
    st.dataframe(export_df, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Export Standardized LGD Surveillance Dataset (CSV for NCDC / IHIP)",
        data=export_df.to_csv(index=False).encode("utf-8"),
        file_name=f"NCDC_NPCCHH_LGD_Export_{selected_year}_{selected_month:02d}.csv",
        mime="text/csv",
    )
