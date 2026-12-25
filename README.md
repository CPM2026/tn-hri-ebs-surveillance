# 🌡️ Tamil Nadu Heat-Related Illness (HRI) Event-Based Surveillance & Climate–Air Quality Early-Warning System

[![Open In Colab](https://google.com)](https://google.com)
[![Programmatic Alignment](https://shields.io)]()
[![License: MIT](https://shields.io)]()

## 📋 Project Overview
An open-source, zero-licensing-cost **Event-Based Surveillance (EBS)** and **Compound Environmental Early-Warning System** covering all **38 Local Government Directory (LGD)-indexed districts of Tamil Nadu, India**. 

Designed in programmatic alignment with the **National Programme on Climate Change and Human Health (NPCCHH)** and **Integrated Health Information Platform (IHIP–IDSP)**, this doctoral research platform integrates:
1. **Health Data Science & Digital Health:** Bilingual (Tamil + English) Open-Source Intelligence (OSINT) news ingestion, Jaccard deduplication, and NLP clinical severity classification.
2. **Environmental Epidemiology & Disease Modelling:** Differential IMD Coastal (≥37.0°C) vs. Interior (≥40.0°C) heatwave thresholds, Stull Wet-Bulb Temperature (\(T_w\)), and compound \(\text{Heat Index} \times (\text{PM}_{2.5} / \text{O}_3)\) exposure modeling.
3. **Surveillance Evaluation & Health Equity:** Cross-validation against official IHIP P-Form/L-Form records to detect **"Silent Reporting Gaps"** stratified by district Multidimensional Poverty Index (MPI) and outdoor/MNREGA labor share.
4. **Health Economics:** Activity-based micro-costing, Cost per Verified Early-Warning Signal, and Incremental Cost-Effectiveness Ratio (ICER) modeling.

---

## 📁 Repository Structure
```text
tn-hri-ebs-surveillance/
├── README.md                                  # Project overview & quickstart
├── requirements.txt                           # Python dependencies
├── app/
│   ├── prototype_demo.py                      # 5-minute proof-of-concept demo app
│   └── production_dashboard.py                # Full 38-district LGD + SQLite + IHIP gap app
├── notebooks/
│   ├── 01_Live_Prototype_Colab.ipynb          # Launch Streamlit demo directly inside Google Colab
│   ├── 02_Fetch_Historical_Weather_AQ.ipynb   # Pull 2023–2026 Open-Meteo weather & air quality
│   ├── 03_Scrape_Tamil_English_OSINT.ipynb    # Deduplicate & classify Tamil/English news corpus
│   └── 04_DLNM_Equity_HealthEcon_Analysis.ipynb # Statistical, equity & ICER modeling
├── data/
│   ├── tn_38_districts_lgd.csv                # Master lookup for all 38 TN districts
│   └── sample_ihip_template.csv               # De-identified IHIP comparator template
└── docs/
    ├── PhD_Synopsis_TN_HRI_Surveillance-v2.docx
    └── IHEC_CoverLetter_Confidentiality_Undertaking.docx
```

---

## 🚀 Quickstart (Run in Google Colab — Zero Local Setup)
1. Open [Google Colab](https://google.com) and create a new notebook.
2. Run the following commands in a cell:
```python
!git clone https://github.com
%cd tn-hri-ebs-surveillance
!pip install -q -r requirements.txt localtunnel

import subprocess, time, urllib.request
print("Tunnel Password (IP):", urllib.request.urlopen('https://icanhazip.com').read().decode('utf8').strip())
subprocess.Popen(["streamlit", "run", "app/prototype_demo.py", "--server.port", "8501", "--server.headless", "true"])
time.sleep(3)
!npx localtunnel --port 8501
```
