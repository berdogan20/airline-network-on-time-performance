# How the Synthetic Data is Created

This document explains step-by-step how the mock flight data is generated.

---

## Step 1: Define the Fleet and Network

We define the airline's assets before generating flights:

**Aircraft Fleet (25 planes):**
```
TC-SNR, TC-SNT, TC-SNU, ... TC-SOV
```

**Airports:**
- **Hub:** Antalya (AYT)
- **Turkish:** IST, SAW, ADB, ESB, ADA, GZT, DLM, BJV, TZX
- **European:** BER, DUS, FRA, MUC, HAM, STR, CGN, HAJ, NUE, VIE, ZRH, AMS, BRU, CDG, LHR, MAN

**Flight Durations (from AYT):**
```
Domestic:  30-90 minutes (e.g., AYT-DLM = 30 min)
European: 140-240 minutes (e.g., AYT-BER = 180 min)
```

---

## Step 2: Generate Daily Flight Schedule

For each day (Jan 1 - Jun 30, 2025), we create **80 flights**:

```
For each day:
    Create 40 flight pairs (outbound + return)

    For each pair:
        1. Pick a random aircraft
        2. Decide: 70% international, 30% domestic
        3. Set departure time (spread 05:00 - 23:00)
        4. Create outbound flight (AYT → destination)
        5. Create return flight (destination → AYT)
```

---

## Step 3: Create Flight Pairs (Aircraft Rotations)

Each aircraft flies out and returns:

```
Example for aircraft TC-SNR on Jan 1:

Flight 1 (Outbound):
    AYT → BER
    Departs: 08:00
    Duration: 180 min
    Arrives: 11:00

Flight 2 (Return):
    BER → AYT
    Turnaround: 50 min (international) + 20 min buffer = 70 min
    Departs: 12:10
    Duration: 180 min
    Arrives: 15:10
```

This creates the **rotation chain** needed for delay propagation analysis.

---

## Step 4: Calculate Scheduled Times

For each flight, we calculate:

```python
# Scheduled Departure
STD = base_hour + random_minutes

# Flight duration (based on route distance)
duration = FLIGHT_DURATIONS[destination]  # e.g., 180 min for BER

# Scheduled Arrival
STA = STD + duration
```

---

## Step 5: Generate Delays

Each flight has a chance of delay based on real-world probabilities:

| Delay Type | Probability | How Delay Duration is Generated |
|------------|-------------|--------------------------------|
| No delay | 70% | 0 minutes |
| Cleaning | 4% | Log-normal, mean ~10 min |
| Fueling | 2% | Log-normal, mean ~10 min |
| Catering | 3% | Log-normal, mean ~10 min |
| Late boarding | 4% | Log-normal, mean ~8 min |
| Late check-in | 3% | Log-normal, mean ~8 min |
| Technical | 2% | Log-normal, mean ~30 min |
| ATC restriction | 3% | Log-normal, mean ~15 min |
| Reactionary | 2% | Log-normal, mean ~12 min |

**Why Log-Normal?**
Real delays follow this pattern: most are short, few are very long.

```python
# Example: Generate a ground delay
delay_minutes = np.random.lognormal(mean=2.0, sigma=0.7)
# This gives values like: 5, 8, 12, 15, 25, 45... (right-skewed)
```

---

## Step 6: Calculate Actual Times

Once we have the delay, we calculate what actually happened:

```python
# Actual off-block (leaving gate)
OFFBLOCK = STD + delay_minutes

# Taxi out (random 8-15 min)
taxi_out = random.randint(8, 15)
AIRBORNE = OFFBLOCK + taxi_out

# Flight time varies slightly (+/- 10 min for wind, routing)
flight_variation = random.randint(-10, 10)
LANDING = AIRBORNE + duration + flight_variation

# Taxi in (random 5-12 min)
taxi_in = random.randint(5, 12)
ONBLOCK = LANDING + taxi_in

# Block time
BLKTME = ONBLOCK - OFFBLOCK
```

---

## Step 7: Generate Ground Process Times

For each flight, we generate turnaround sub-process durations:

```python
CLEANING_DURATION   = lognormal(mean=15 min)
CATERING_DURATION   = lognormal(mean=18 min)  # international only
FUELING_DURATION    = lognormal(mean=16 min)
BOARDING_DURATION   = lognormal(mean=20 min)
DEBOARDING_DURATION = lognormal(mean=15 min)
CARGO_LOAD_DURATION = lognormal(mean=12 min)
```

---

## Step 8: Calculate Delay Costs

For flights delayed >15 min, we calculate cost:

```python
COST_PER_MINUTE = 5.30  # EUR (based on Cook & Tanner 2015)

# Breakdown:
# - Tactical (fuel, crew, maintenance): EUR 1.60/min
# - Strategic (passenger compensation): EUR 3.70/min

ESTIMATED_COST = delay_minutes * COST_PER_MINUTE
```

---

## Final Output

The script produces 5 CSV files:

| File | What It Contains |
|------|------------------|
| `flights_2025.csv` | 14,480 flight records with all timestamps |
| `ground_processes_2025.csv` | Turnaround durations per flight |
| `irregularity_list_2025.csv` | Flights with >15 min delay + costs |
| `delay_cost_reference.csv` | IATA delay code definitions |
| `airports_reference.csv` | Airport information |

---

## Example Record

```
FLT_DATE:        2025-01-01
FLT_NO:          1001
AC_REG:          TC-SOM
ORIG:            AYT
DEST:            NUE
STD:             2025-01-01 05:15:00  (scheduled departure)
STA:             2025-01-01 08:05:00  (scheduled arrival)
OFFBLOCK:        2025-01-01 05:15:00  (actual gate departure)
AIRBORNE:        2025-01-01 05:27:00  (actual takeoff)
LANDING:         2025-01-01 07:53:00  (actual landing)
ONBLOCK:         2025-01-01 08:01:00  (actual gate arrival)
DELAY_CODE:      00                   (no delay)
DELAY_MINUTES:   0
```

---

## Regenerate Data

```bash
python3 src/generate_synthetic_data.py
```

Edit the script to change:
- Number of aircraft (`AIRCRAFT_REGISTRATIONS`)
- Delay probabilities (`DELAY_CODES`)
- Flight durations (`FLIGHT_DURATIONS`)
- Date range (`start_date`, `end_date`)
