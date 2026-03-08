# Phase 1: Data Engineering & Pre-processing

**Duration:** Feb 17 - Mar 10, 2026 (3 weeks)

---

## Objective

Transform raw flight data into a structured format ready for delay propagation simulation.

---

## 1. Data Collection

### Input Files
| File | Purpose |
|------|---------|
| `flights_2025.csv` | Flight timestamps (STD, ATD, STA, ATA) |
| `ground_processes_2025.csv` | Turnaround durations |
| `irregularity_list_2025.csv` | Delay records with costs |
| `delay_cost_reference.csv` | IATA delay codes |

### Key Columns Needed
```
Identifiers:  FLT_DATE, FLT_NO, AC_REG
Scheduled:    STD, STA
Actual:       OFFBLOCK, AIRBORNE, LANDING, ONBLOCK
Delays:       DELAY_CODE, DELAY_MINUTES, DELAY_CATEGORY
Route:        ORIG, DEST, FLT_LINE
```

---

## 2. Data Cleaning

### 2.1 Handle Missing Values
```python
# Check for missing actual times (cancelled flights)
flights[flights['OFFBLOCK'].isna()]

# Option A: Remove cancelled flights
flights = flights[flights['LEG_STATE'] == 'ARR']

# Option B: Flag them for separate analysis
flights['IS_CANCELLED'] = flights['LEG_STATE'] == 'CNL'
```

### 2.2 Outlier Detection
```python
# Flag extreme delays (>180 min) for review
flights['IS_OUTLIER'] = flights['DELAY_MINUTES'] > 180

# Check for impossible times (arrival before departure)
flights['INVALID_TIME'] = flights['ONBLOCK'] < flights['OFFBLOCK']
```

### 2.3 Data Type Conversion
```python
# Convert timestamp strings to datetime
time_cols = ['STD', 'STA', 'OFFBLOCK', 'AIRBORNE', 'LANDING', 'ONBLOCK']
for col in time_cols:
    flights[col] = pd.to_datetime(flights[col])
```

---

## 3. Feature Engineering

### 3.1 Aircraft Rotation Chain
Link consecutive flights by the same aircraft:

```python
# Sort by aircraft and time
flights = flights.sort_values(['AC_REG', 'STD'])

# Create rotation sequence
flights['ROTATION_SEQ'] = flights.groupby(['AC_REG', 'FLT_DATE']).cumcount() + 1

# Link to previous flight
flights['PREV_FLT_NO'] = flights.groupby('AC_REG')['FLT_NO'].shift(1)
flights['PREV_ONBLOCK'] = flights.groupby('AC_REG')['ONBLOCK'].shift(1)
```

### 3.2 Turnaround Time (TAT)
Time between arrival and next departure:

```python
# Actual TAT = Next departure - Current arrival
flights['ACTUAL_TAT'] = (flights['OFFBLOCK'] - flights['PREV_ONBLOCK']).dt.total_seconds() / 60

# Scheduled TAT
flights['SCHEDULED_TAT'] = (flights['STD'] - flights.groupby('AC_REG')['STA'].shift(1)).dt.total_seconds() / 60
```

### 3.3 Slack Time (Buffer)
Available buffer before delay propagates:

```
Slack = STD_next - ATA_current - minTAT
```

```python
# Minimum TAT: 30 min domestic, 50 min international
flights['MIN_TAT'] = flights['FLT_LINE'].map({'D': 30, 'I': 50})

# Slack time
flights['SLACK'] = flights['SCHEDULED_TAT'] - flights['MIN_TAT']
```

### 3.4 Delay Decomposition
Separate primary (root cause) from propagated delays:

```python
# Propagated delay from previous flight
flights['PROPAGATED_DELAY'] = np.maximum(0,
    flights['PREV_ARRIVAL_DELAY'] - flights['SLACK'])

# Primary delay (new delay at this station)
flights['PRIMARY_DELAY'] = flights['DEPARTURE_DELAY'] - flights['PROPAGATED_DELAY']
```

### 3.5 Delay Connectivity ID
Track delay chains across rotations:

```python
# Assign chain ID when propagation occurs
flights['DELAY_CHAIN_ID'] = None
chain_id = 0

for ac in flights['AC_REG'].unique():
    ac_flights = flights[flights['AC_REG'] == ac].sort_values('STD')
    in_chain = False

    for idx, row in ac_flights.iterrows():
        if row['PROPAGATED_DELAY'] > 0:
            if not in_chain:
                chain_id += 1
                in_chain = True
            flights.loc[idx, 'DELAY_CHAIN_ID'] = chain_id
        else:
            in_chain = False
```

---

## 4. Stochastic Distribution Fitting

Fit probability distributions to process times for simulation.

### 4.1 Ground Process Distributions
```python
from scipy import stats

# Fit log-normal to cleaning times
cleaning_times = ground_df['CLEANING_DURATION']
shape, loc, scale = stats.lognorm.fit(cleaning_times, floc=0)

# Store parameters
distributions = {
    'cleaning': {'dist': 'lognorm', 'shape': shape, 'scale': scale},
    'fueling': {...},
    'boarding': {...}
}
```

### 4.2 Delay Duration Distributions
```python
# Fit by delay category
for category in ['ground', 'passenger', 'technical', 'atc']:
    delays = flights[flights['DELAY_CATEGORY'] == category]['DELAY_MINUTES']
    params = stats.lognorm.fit(delays[delays > 0], floc=0)
    distributions[f'delay_{category}'] = params
```

### 4.3 Validation
```python
# Q-Q plot to verify fit
import matplotlib.pyplot as plt
stats.probplot(cleaning_times, dist=stats.lognorm, sparams=(shape,), plot=plt)
```

---

## 5. Output: Processed Dataset

### New Columns Added
| Column | Description |
|--------|-------------|
| `ROTATION_SEQ` | Flight sequence in daily rotation (1, 2, 3...) |
| `PREV_FLT_NO` | Previous flight number (same aircraft) |
| `PREV_ONBLOCK` | Previous flight arrival time |
| `ACTUAL_TAT` | Actual turnaround time (minutes) |
| `SCHEDULED_TAT` | Planned turnaround time (minutes) |
| `MIN_TAT` | Minimum required TAT |
| `SLACK` | Buffer time available |
| `PROPAGATED_DELAY` | Delay inherited from previous flight |
| `PRIMARY_DELAY` | New delay at this station |
| `DELAY_CHAIN_ID` | Links flights in same delay chain |

### Save Processed Data
```python
flights.to_csv('data/flights_processed.csv', index=False)
```

---

## Deliverables

| ID | Deliverable | Due |
|----|-------------|-----|
| D1.1 | Cleaned dataset with rotation links | Mar 5 |
| D1.2 | Feature-engineered dataset | Mar 8 |
| D1.3 | Fitted distribution parameters | Mar 10 |

---

## Next Phase

With processed data ready, proceed to **Phase 2: Delay Propagation Modeling** to build the simulation engine.
