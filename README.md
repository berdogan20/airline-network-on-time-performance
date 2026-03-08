# Impact of Local Operational Improvements on Airline Network On-Time Performance (OTP)

**INDR 491 Engineering Design Project - Spring 2026**
**Koc University - College of Engineering**

## Team Members
| Name | ID | Email |
|------|-----|-------|
| Beyza Erdogan | 0076426 | berdogan20@ku.edu.tr |
| Arda Berke Buktel | 0079392 | abuktel21@ku.edu.tr |
| Fatmanur Akdeniz | 0080047 | fakdeniz21@ku.edu.tr |
| Ulvi Rajabov | 0082383 | urajabov22@ku.edu.tr |
| Beyza Zulal Goren | 0079781 | bgoren21@ku.edu.tr |

**Academic Supervisor:** Mehmet Gonen

---

## Project Overview

This project develops an **Interactive Decision Support System (DSS)** for SunExpress Airlines that simulates the network-wide impact of local operational improvements on On-Time Performance (OTP) and delay costs.

### Problem Statement
- Local operational improvements (e.g., 3-min reduction in cleaning time) are measured in isolation
- No tool exists to quantify how these savings affect network-wide OTP
- The "domino effect" of delay propagation through aircraft rotations is not visible
- Decision-makers cannot identify "high leverage" areas for investment

### Solution
A simulation-based DSS that:
1. Replays historical flight data with modified turnaround times
2. Quantifies network-wide OTP impact of local improvements
3. Calculates financial savings in EUR
4. Visualizes delay propagation patterns

---

## Project Structure

```
491/
├── README.md                          # This file
├── data/                              # Data files
│   ├── flights_2025.csv               # Main flight operations data (14,480 records)
│   ├── irregularity_list_2025.csv     # Delay irregularities with costs
│   ├── ground_processes_2025.csv      # Ground handling duration data
│   ├── delay_cost_reference.csv       # IATA delay code cost reference
│   └── airports_reference.csv         # Airport master data
├── src/                               # Source code
│   ├── generate_synthetic_data.py     # Data generation script
│   ├── data_preprocessing.py          # Data cleaning module (TBD)
│   ├── delay_propagation.py           # Delay propagation model (TBD)
│   ├── simulation_engine.py           # DES simulation engine (TBD)
│   └── cost_calculator.py             # Financial analysis module (TBD)
├── notebooks/                         # Jupyter notebooks for analysis
│   ├── 01_data_exploration.ipynb      # EDA notebook (TBD)
│   ├── 02_delay_analysis.ipynb        # Delay pattern analysis (TBD)
│   └── 03_simulation_results.ipynb    # Results visualization (TBD)
├── docs/                              # Documentation
│   └── INDR491_Proposal_Final.docx.pdf
└── app/                               # Streamlit DSS application (TBD)
    └── main.py
```

---

## Data Description

### 1. Flight Operations Data (`flights_2025.csv`)

| Column | Description |
|--------|-------------|
| FLT_DATE | Scheduled flight date (local time) |
| FLT_DATE_YMD | Flight date in YYYYMMDD format |
| AC_REG | Aircraft registration number |
| AC_OWNER | Aircraft owner/operator |
| FLT_LINE | D=Domestic, I=International |
| FLT_TYPE | J=Scheduled |
| FLT_SUB_TYPE | PAX=Passenger |
| FLT_CAR | Airline IATA code (XQ=SunExpress) |
| FLT_NO | Flight number |
| FLT_SFX | Flight suffix |
| CALL_SIGN | ATC call sign |
| ORIG | Origin airport IATA code |
| DEST | Destination airport IATA code |
| STD | Scheduled Time of Departure |
| STD_YMD | Scheduled departure date YYYYMMDD |
| STA | Scheduled Time of Arrival |
| STA_YMD | Scheduled arrival date YYYYMMDD |
| LEG_TYPE | C=Commercial Domestic, J=Commercial International |
| LEG_TYPE_DESC | Leg type description |
| LEG_STATE | ARR=Completed, CNL=Cancelled |
| OFFBLOCK | Actual off-block time |
| OFFBLOCK_YMD | Off-block date YYYYMMDD |
| AIRBORNE | Actual takeoff time |
| AIRBORNE_YMD | Takeoff date YYYYMMDD |
| LANDING | Actual landing time |
| LANDING_YMD | Landing date YYYYMMDD |
| ONBLOCK | Actual on-block time |
| ONBLOCK_YMD | On-block date YYYYMMDD |
| BLKTME | Total block time (minutes) |
| DELAY_CODE | IATA delay code |
| DELAY_MINUTES | Primary delay duration |
| DELAY_CATEGORY | Delay category |
| DEPARTURE_DELAY | Departure delay (minutes) |
| ARRIVAL_DELAY | Arrival delay (minutes) |

### 2. Irregularity List (`irregularity_list_2025.csv`)
Contains flights with >15 min delay, including cost estimates.

### 3. Ground Process Times (`ground_processes_2025.csv`)
Turnaround process durations: cleaning, catering, fueling, boarding, etc.

### 4. Data Summary Statistics

| Metric | Value |
|--------|-------|
| Total Flights | 14,480 |
| Date Range | Jan 1 - Jun 30, 2025 |
| Unique Aircraft | 25 |
| Unique Routes | 51 |
| International Flights | 10,106 (70%) |
| Domestic Flights | 4,374 (30%) |
| On-Time Performance (OTP) | 93.8% |
| Average Delay (delayed flights) | 12.3 min |
| Total Delay Cost | EUR 158,258 |

---

## Methodology

### Phase 1: Data Engineering
- Data cleaning and validation
- Aircraft rotation chain construction
- Feature engineering (TAT, slack time, delay connectivity)
- Stochastic distribution fitting (Log-Normal, Gamma)

### Phase 2: Delay Propagation Modeling
- Define aircraft rotations by tail number
- Implement reactionary delay logic:
  ```
  Slack Time = STD_next - (ATA_prev + minTAT)
  Propagated Delay = max(0, Arrival_Delay - Slack)
  ```
- Model domino effect across rotation chains

### Phase 3: Simulation Framework
- Discrete Event Simulation (DES) using SimPy
- Monte Carlo method (1000+ iterations per scenario)
- Three scenario types:
  1. **Single Flight**: Improve one specific flight
  2. **Station-Based**: Improve all flights at a station (e.g., AYT)
  3. **Process-Based**: Improve a process network-wide (e.g., cleaning)

### Phase 4: Financial Analysis
- Cost model based on Cook & Tanner (2015) reference values
- Per-minute delay cost: EUR 5.30
  - Tactical costs: EUR 1.60/min (fuel, maintenance, crew)
  - Strategic costs: EUR 3.70/min (passenger compensation, rebooking)

### Phase 5: DSS Development
- Interactive Streamlit dashboard
- What-If scenario simulator
- Impact heatmaps and visualizations

---

## Project Plan & Timeline

### Work Package 1: Research & Data Preparation
**Duration:** Feb 17 - Mar 10, 2026 (3 weeks)

| Task | Description | Deliverable |
|------|-------------|-------------|
| T1.1 | Literature review completion | Literature review chapter |
| T1.2 | Data cleaning with Python/Pandas | Cleaned dataset |
| T1.3 | Rotation chain construction | Aircraft linkage IDs |
| T1.4 | Distribution fitting | Fitted process time distributions |

**Milestone M1.1:** Data ready and team understands database structure

### Work Package 2: Simulation Model Development
**Duration:** Mar 11 - Apr 5, 2026 (3.5 weeks)

| Task | Description | Deliverable |
|------|-------------|-------------|
| T2.1 | Implement rotation logic | Core simulation code |
| T2.2 | Build delay propagation model | Domino effect module |
| T2.3 | Baseline validation | Validation report (error < 2%) |

**Milestone M2.1:** Model accurately replicates 2025 actual OTP

### Work Package 3: Scenario Analysis & Cost Modeling
**Duration:** Apr 6 - Apr 25, 2026 (3 weeks)

| Task | Description | Deliverable |
|------|-------------|-------------|
| T3.1 | Single flight scenarios | Impact analysis |
| T3.2 | Station-based scenarios | Station comparison report |
| T3.3 | Process-based scenarios | Process priority ranking |
| T3.4 | Financial integration | ROI calculations |

**Milestone M3.1:** All experimental data generated and analyzed

### Work Package 4: DSS Development
**Duration:** Apr 26 - May 10, 2026 (2 weeks)

| Task | Description | Deliverable |
|------|-------------|-------------|
| T4.1 | Dashboard UI development | Streamlit interface |
| T4.2 | What-If simulator integration | Interactive scenario tool |
| T4.3 | Visualization layer | Heatmaps and charts |
| T4.4 | User testing and bug fixes | Polished DSS tool |

**Milestone M4.1:** Functional Decision Support System delivered

### Work Package 5: Final Reporting
**Duration:** May 11 - May 22, 2026 (2 weeks)

| Task | Description | Deliverable |
|------|-------------|-------------|
| T5.1 | Final report writing | INDR 491 Project Report |
| T5.2 | Presentation preparation | Slide deck |
| T5.3 | Demo preparation | Working DSS demonstration |

**Milestone M5.1:** Project completed

---

## Gantt Chart

```
Task                      | Feb W3-W4 | Mar W1-W4 | Apr W1-W4 | May W1-W3 |
--------------------------|-----------|-----------|-----------|-----------|
WP1: Research & Data      | ████████  | ████      |           |           |
WP2: Simulation Model     |           | ████████  | ████      |           |
WP3: Scenarios & Cost     |           |           | ████████  |           |
WP4: DSS Development      |           |           |     ████  | ████      |
WP5: Final Report         |           |           |           | ████████  |
```

---

## Key Performance Indicators (KPIs)

| KPI | Target |
|-----|--------|
| Model Accuracy | Baseline OTP within ±2% of actual |
| Scenario Capability | Successfully simulate all 3 scenario types |
| Financial Quantification | Minutes-to-EUR conversion implemented |
| DSS Responsiveness | <5 seconds per scenario calculation |

---

## Technology Stack

| Category | Tools |
|----------|-------|
| Programming | Python 3.10+ |
| Data Processing | Pandas, NumPy |
| Simulation | SimPy |
| Machine Learning | Scikit-learn, XGBoost |
| Optimization | SciPy, PuLP |
| Visualization | Matplotlib, Seaborn, Plotly |
| Dashboard | Streamlit |
| Version Control | Git |

---

## Getting Started

### Prerequisites
```bash
pip install pandas numpy simpy scikit-learn matplotlib seaborn streamlit
```

### Generate Synthetic Data
```bash
cd /Users/beyzaerdogan/Desktop/491
python3 src/generate_synthetic_data.py
```

### Quick Data Exploration
```python
import pandas as pd

# Load flight data
flights = pd.read_csv('data/flights_2025.csv')
print(f"Total flights: {len(flights)}")
print(f"OTP: {100*(flights['DELAY_MINUTES'] <= 15).sum()/len(flights):.1f}%")

# View delay distribution by category
print(flights.groupby('DELAY_CATEGORY')['DELAY_MINUTES'].describe())
```

---

## Expected Outcomes

1. **Interactive DSS Tool**: Software allowing managers to test improvement scenarios
2. **Simulation Engine**: Python-based trace-driven simulation with Monte Carlo capability
3. **Strategic Report**: Identification of "high leverage" improvement areas
4. **Visualizations**: Delay propagation heatmaps and root cause analysis

---

## Assumptions & Limitations

### Assumptions
- Minimum Turnaround Time: 30 min (domestic), 50 min (international)
- Improvements are consistently applied across specified scope
- Historical patterns remain valid for future predictions

### Limitations
- Analysis based on 2025 historical data only
- External delays (ATC, weather) outside scope
- Slot restrictions may prevent early departures

---

## References

Key references from the literature:

1. Cook, A. & Tanner, G. (2015). European airline delay cost reference values
2. Kafle, N. & Zou, B. (2016). Modeling flight delay propagation
3. Evler, J. et al. (2022). Integration of turnaround and aircraft recovery
4. Erdem, F. & Bilgic, T. (2024). Airline delay propagation: Estimation and modeling

See `docs/INDR491_Proposal_Final.docx.pdf` for complete reference list.

---

## License

This project is developed for academic purposes as part of INDR 491 Engineering Design Project at Koc University.

---

*Last Updated: March 2026*
