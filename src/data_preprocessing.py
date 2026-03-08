"""
Phase 1: Data Engineering & Pre-processing
INDR 491 - SunExpress OTP Analysis

This module cleans raw flight data and engineers features for delay propagation analysis.
"""

import pandas as pd
import numpy as np
from scipy import stats
import warnings
warnings.filterwarnings('ignore')


def load_data(data_path='data/'):
    """Load all required datasets."""

    flights = pd.read_csv(f'{data_path}flights_2025.csv')
    ground = pd.read_csv(f'{data_path}ground_processes_2025.csv')

    print(f"Loaded {len(flights)} flights")
    print(f"Loaded {len(ground)} ground process records")

    return flights, ground


def clean_data(flights):
    """Clean and validate flight data."""

    print("\n--- Data Cleaning ---")
    initial_count = len(flights)

    # 1. Convert timestamps
    time_cols = ['STD', 'STA', 'OFFBLOCK', 'AIRBORNE', 'LANDING', 'ONBLOCK']
    for col in time_cols:
        flights[col] = pd.to_datetime(flights[col])

    # 2. Flag cancelled flights
    flights['IS_CANCELLED'] = flights['LEG_STATE'] == 'CNL'
    cancelled = flights['IS_CANCELLED'].sum()
    print(f"Cancelled flights: {cancelled} ({100*cancelled/len(flights):.1f}%)")

    # 3. Remove cancelled for analysis (keep copy)
    flights_all = flights.copy()
    flights = flights[~flights['IS_CANCELLED']].copy()
    print(f"Active flights: {len(flights)}")

    # 4. Flag outliers
    flights['IS_OUTLIER'] = flights['DELAY_MINUTES'] > 180
    outliers = flights['IS_OUTLIER'].sum()
    print(f"Outlier delays (>180 min): {outliers}")

    # 5. Validate times
    flights['INVALID_TIME'] = flights['ONBLOCK'] < flights['OFFBLOCK']
    invalid = flights['INVALID_TIME'].sum()
    print(f"Invalid time sequences: {invalid}")

    return flights


def build_rotation_chains(flights):
    """Link consecutive flights by aircraft (rotation chains)."""

    print("\n--- Building Rotation Chains ---")

    # Sort by aircraft and scheduled departure
    flights = flights.sort_values(['AC_REG', 'STD']).reset_index(drop=True)

    # Daily rotation sequence (1st, 2nd, 3rd flight of the day per aircraft)
    flights['ROTATION_SEQ'] = flights.groupby(['AC_REG', 'FLT_DATE']).cumcount() + 1

    # Link to previous flight (same aircraft)
    flights['PREV_FLT_NO'] = flights.groupby('AC_REG')['FLT_NO'].shift(1)
    flights['PREV_ONBLOCK'] = flights.groupby('AC_REG')['ONBLOCK'].shift(1)
    flights['PREV_DEST'] = flights.groupby('AC_REG')['DEST'].shift(1)
    flights['PREV_ARRIVAL_DELAY'] = flights.groupby('AC_REG')['ARRIVAL_DELAY'].shift(1)

    # Validate rotation (previous destination = current origin)
    flights['VALID_ROTATION'] = flights['PREV_DEST'] == flights['ORIG']

    valid_rotations = flights['VALID_ROTATION'].sum()
    print(f"Valid rotation links: {valid_rotations}")

    return flights


def calculate_turnaround_metrics(flights):
    """Calculate TAT, slack, and delay propagation metrics."""

    print("\n--- Calculating Turnaround Metrics ---")

    # Minimum TAT by flight type
    flights['MIN_TAT'] = flights['FLT_LINE'].map({'D': 30, 'I': 50})

    # Actual TAT (time between previous arrival and current departure)
    flights['ACTUAL_TAT'] = (
        flights['OFFBLOCK'] - flights['PREV_ONBLOCK']
    ).dt.total_seconds() / 60

    # Only valid for connected rotations
    flights.loc[~flights['VALID_ROTATION'], 'ACTUAL_TAT'] = np.nan

    # Scheduled TAT
    prev_sta = flights.groupby('AC_REG')['STA'].shift(1)
    flights['SCHEDULED_TAT'] = (flights['STD'] - prev_sta).dt.total_seconds() / 60

    # Slack time (buffer available)
    flights['SLACK'] = flights['SCHEDULED_TAT'] - flights['MIN_TAT']

    # Propagated delay (inherited from previous flight)
    flights['PROPAGATED_DELAY'] = np.maximum(0,
        flights['PREV_ARRIVAL_DELAY'].fillna(0) - flights['SLACK'].fillna(999)
    )

    # Primary delay (new delay at this station)
    flights['PRIMARY_DELAY'] = np.maximum(0,
        flights['DEPARTURE_DELAY'] - flights['PROPAGATED_DELAY']
    )

    # Summary stats
    has_propagation = (flights['PROPAGATED_DELAY'] > 0).sum()
    print(f"Flights with propagated delay: {has_propagation} ({100*has_propagation/len(flights):.1f}%)")
    print(f"Average slack time: {flights['SLACK'].mean():.1f} min")
    print(f"Average actual TAT: {flights['ACTUAL_TAT'].mean():.1f} min")

    return flights


def assign_delay_chains(flights):
    """Assign chain IDs to track delay propagation through rotations."""

    print("\n--- Assigning Delay Chains ---")

    flights['DELAY_CHAIN_ID'] = np.nan
    chain_id = 0

    for ac in flights['AC_REG'].unique():
        ac_mask = flights['AC_REG'] == ac
        ac_indices = flights[ac_mask].index

        in_chain = False

        for idx in ac_indices:
            if flights.loc[idx, 'PROPAGATED_DELAY'] > 0:
                if not in_chain:
                    chain_id += 1
                    in_chain = True
                flights.loc[idx, 'DELAY_CHAIN_ID'] = chain_id
            else:
                in_chain = False

    chains = flights['DELAY_CHAIN_ID'].nunique()
    print(f"Identified {chains} delay chains")

    return flights


def fit_distributions(flights, ground):
    """Fit probability distributions to process times."""

    print("\n--- Fitting Distributions ---")

    distributions = {}

    # Ground process distributions
    process_cols = ['CLEANING_DURATION', 'FUELING_DURATION', 'BOARDING_DURATION',
                    'CATERING_DURATION', 'DEBOARDING_DURATION']

    for col in process_cols:
        data = ground[col][ground[col] > 0]
        if len(data) > 100:
            shape, loc, scale = stats.lognorm.fit(data, floc=0)
            distributions[col] = {
                'distribution': 'lognorm',
                'shape': round(shape, 4),
                'loc': round(loc, 4),
                'scale': round(scale, 4),
                'mean': round(data.mean(), 2),
                'std': round(data.std(), 2)
            }
            print(f"{col}: lognorm(shape={shape:.3f}, scale={scale:.3f}), mean={data.mean():.1f}")

    # Delay distributions by category
    for category in flights['DELAY_CATEGORY'].unique():
        if category == 'none':
            continue
        data = flights[flights['DELAY_CATEGORY'] == category]['DELAY_MINUTES']
        data = data[data > 0]
        if len(data) > 50:
            shape, loc, scale = stats.lognorm.fit(data, floc=0)
            distributions[f'DELAY_{category.upper()}'] = {
                'distribution': 'lognorm',
                'shape': round(shape, 4),
                'scale': round(scale, 4),
                'mean': round(data.mean(), 2),
                'std': round(data.std(), 2)
            }

    return distributions


def calculate_otp_metrics(flights):
    """Calculate On-Time Performance metrics."""

    print("\n--- OTP Metrics ---")

    # OTP definitions
    flights['ON_TIME_D15'] = flights['DEPARTURE_DELAY'] <= 15  # Industry standard
    flights['ON_TIME_D0'] = flights['DEPARTURE_DELAY'] <= 0    # Strict

    otp_15 = 100 * flights['ON_TIME_D15'].mean()
    otp_0 = 100 * flights['ON_TIME_D0'].mean()

    print(f"OTP (D+15): {otp_15:.1f}%")
    print(f"OTP (D+0):  {otp_0:.1f}%")

    # OTP by station
    print("\nOTP by Origin Station (Top 5 worst):")
    otp_by_station = flights.groupby('ORIG')['ON_TIME_D15'].mean().sort_values()
    print(otp_by_station.head())

    return flights


def save_processed_data(flights, distributions, output_path='data/'):
    """Save processed data and distribution parameters."""

    print("\n--- Saving Processed Data ---")

    # Save processed flights
    flights.to_csv(f'{output_path}flights_processed.csv', index=False)
    print(f"Saved: {output_path}flights_processed.csv")

    # Save distribution parameters
    dist_df = pd.DataFrame(distributions).T
    dist_df.to_csv(f'{output_path}fitted_distributions.csv')
    print(f"Saved: {output_path}fitted_distributions.csv")


def main():
    """Run the complete data preprocessing pipeline."""

    print("=" * 60)
    print("Phase 1: Data Engineering & Pre-processing")
    print("=" * 60)

    # Load data
    flights, ground = load_data()

    # Clean data
    flights = clean_data(flights)

    # Build rotation chains
    flights = build_rotation_chains(flights)

    # Calculate turnaround metrics
    flights = calculate_turnaround_metrics(flights)

    # Assign delay chain IDs
    flights = assign_delay_chains(flights)

    # Calculate OTP metrics
    flights = calculate_otp_metrics(flights)

    # Fit distributions
    distributions = fit_distributions(flights, ground)

    # Save results
    save_processed_data(flights, distributions)

    print("\n" + "=" * 60)
    print("Phase 1 Complete!")
    print("=" * 60)

    return flights, distributions


if __name__ == "__main__":
    flights, distributions = main()
