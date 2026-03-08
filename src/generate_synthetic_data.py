"""
Synthetic Flight Data Generator for SunExpress OTP Analysis Project
INDR 491 Engineering Design Project - Spring 2026

This script generates realistic synthetic flight data based on the DFAR Data Catalog schema.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

# ============= CONFIGURATION =============

# Aircraft fleet (SunExpress operates Boeing 737-800 mainly)
AIRCRAFT_REGISTRATIONS = [
    'TC-SNR', 'TC-SNT', 'TC-SNU', 'TC-SNV', 'TC-SNW', 'TC-SNX', 'TC-SNY', 'TC-SNZ',
    'TC-SOA', 'TC-SOB', 'TC-SOC', 'TC-SOD', 'TC-SOE', 'TC-SOF', 'TC-SOG', 'TC-SOH',
    'TC-SOI', 'TC-SOJ', 'TC-SOK', 'TC-SOL', 'TC-SOM', 'TC-SON', 'TC-SOO', 'TC-SOP',
    'TC-SOQ', 'TC-SOR', 'TC-SOS', 'TC-SOT', 'TC-SOU', 'TC-SOV'
]

# Turkish airports (hubs and domestic)
TURKISH_AIRPORTS = {
    'AYT': {'name': 'Antalya', 'type': 'hub'},
    'IST': {'name': 'Istanbul', 'type': 'major'},
    'SAW': {'name': 'Sabiha Gokcen', 'type': 'major'},
    'ADB': {'name': 'Izmir', 'type': 'major'},
    'ESB': {'name': 'Ankara', 'type': 'domestic'},
    'ADA': {'name': 'Adana', 'type': 'domestic'},
    'GZT': {'name': 'Gaziantep', 'type': 'domestic'},
    'DLM': {'name': 'Dalaman', 'type': 'domestic'},
    'BJV': {'name': 'Bodrum', 'type': 'domestic'},
    'TZX': {'name': 'Trabzon', 'type': 'domestic'},
}

# European airports (main destinations)
EUROPEAN_AIRPORTS = {
    'BER': {'name': 'Berlin', 'country': 'DE'},
    'DUS': {'name': 'Dusseldorf', 'country': 'DE'},
    'FRA': {'name': 'Frankfurt', 'country': 'DE'},
    'MUC': {'name': 'Munich', 'country': 'DE'},
    'HAM': {'name': 'Hamburg', 'country': 'DE'},
    'STR': {'name': 'Stuttgart', 'country': 'DE'},
    'CGN': {'name': 'Cologne', 'country': 'DE'},
    'HAJ': {'name': 'Hannover', 'country': 'DE'},
    'NUE': {'name': 'Nuremberg', 'country': 'DE'},
    'VIE': {'name': 'Vienna', 'country': 'AT'},
    'ZRH': {'name': 'Zurich', 'country': 'CH'},
    'AMS': {'name': 'Amsterdam', 'country': 'NL'},
    'BRU': {'name': 'Brussels', 'country': 'BE'},
    'CDG': {'name': 'Paris CDG', 'country': 'FR'},
    'LHR': {'name': 'London Heathrow', 'country': 'GB'},
    'MAN': {'name': 'Manchester', 'country': 'GB'},
}

# Flight duration estimates (in minutes) from AYT
FLIGHT_DURATIONS = {
    # Turkish domestic
    'IST': 60, 'SAW': 65, 'ADB': 50, 'ESB': 55, 'ADA': 45,
    'GZT': 50, 'DLM': 30, 'BJV': 35, 'TZX': 90,
    # European
    'BER': 180, 'DUS': 195, 'FRA': 185, 'MUC': 165, 'HAM': 200,
    'STR': 175, 'CGN': 190, 'HAJ': 195, 'NUE': 170, 'VIE': 140,
    'ZRH': 170, 'AMS': 210, 'BRU': 205, 'CDG': 215, 'LHR': 240, 'MAN': 235
}

# Delay codes (IATA standard)
DELAY_CODES = {
    '00': {'desc': 'No delay', 'category': 'none', 'probability': 0.70},
    '11': {'desc': 'Late check-in', 'category': 'passenger', 'probability': 0.03},
    '12': {'desc': 'Late boarding', 'category': 'passenger', 'probability': 0.04},
    '13': {'desc': 'Pax discrepancy', 'category': 'passenger', 'probability': 0.02},
    '21': {'desc': 'Cargo documentation', 'category': 'cargo', 'probability': 0.01},
    '31': {'desc': 'Aircraft defect', 'category': 'technical', 'probability': 0.02},
    '32': {'desc': 'Scheduled maintenance', 'category': 'technical', 'probability': 0.01},
    '35': {'desc': 'Cleaning', 'category': 'ground', 'probability': 0.04},
    '36': {'desc': 'Fueling', 'category': 'ground', 'probability': 0.02},
    '37': {'desc': 'Catering', 'category': 'ground', 'probability': 0.03},
    '41': {'desc': 'Load sheet', 'category': 'ground', 'probability': 0.01},
    '81': {'desc': 'ATC restriction', 'category': 'atc', 'probability': 0.03},
    '82': {'desc': 'ATC capacity', 'category': 'atc', 'probability': 0.02},
    '93': {'desc': 'Reactionary - rotation', 'category': 'reactionary', 'probability': 0.02},
}

# Per-minute delay cost (EUR) based on Cook & Tanner reference
DELAY_COST_PER_MINUTE = {
    'tactical': {  # Immediate costs
        'fuel': 0.5,
        'maintenance': 0.3,
        'crew': 0.8,
        'total_tactical': 1.6
    },
    'strategic': {  # Longer-term costs
        'passenger_compensation': 2.5,  # Average per affected pax
        'rebooking': 1.2,
        'total_strategic': 3.7
    },
    'total_per_minute': 5.3  # EUR per minute of delay
}


def generate_flight_schedule(start_date, end_date, flights_per_day=80):
    """Generate a realistic flight schedule for the given date range."""

    flights = []
    current_date = start_date
    flight_counter = 1

    while current_date <= end_date:
        # Generate flights for this day
        daily_flights = generate_daily_flights(current_date, flights_per_day, flight_counter)
        flights.extend(daily_flights)
        flight_counter += len(daily_flights)
        current_date += timedelta(days=1)

    return flights


def generate_daily_flights(date, num_flights, start_counter):
    """Generate flights for a single day."""

    flights = []

    # Assign aircraft to rotation chains
    aircraft_rotations = {ac: [] for ac in AIRCRAFT_REGISTRATIONS[:25]}  # Use 25 aircraft

    # Generate base flight pairs (outbound and return)
    num_pairs = num_flights // 2

    for i in range(num_pairs):
        aircraft = random.choice(list(aircraft_rotations.keys()))

        # Decide flight type
        if random.random() < 0.7:  # 70% international
            origin = 'AYT'
            dest = random.choice(list(EUROPEAN_AIRPORTS.keys()))
            flt_line = 'I'  # International
        else:  # 30% domestic
            if random.random() < 0.5:
                origin = 'AYT'
                dest = random.choice(list(TURKISH_AIRPORTS.keys()))
                while dest == origin:
                    dest = random.choice(list(TURKISH_AIRPORTS.keys()))
            else:
                origin = random.choice(list(TURKISH_AIRPORTS.keys()))
                dest = 'AYT'
            flt_line = 'D'  # Domestic

        # Generate departure time (spread throughout the day)
        base_hour = 5 + (i * 18 // num_pairs)  # Spread from 05:00 to 23:00
        base_minute = random.randint(0, 59)

        # Outbound flight
        outbound = generate_single_flight(
            date=date,
            aircraft=aircraft,
            origin=origin,
            dest=dest,
            flt_line=flt_line,
            dep_hour=base_hour,
            dep_minute=base_minute,
            flight_num=1000 + start_counter + i * 2
        )
        flights.append(outbound)

        # Return flight (with turnaround time)
        duration_out = FLIGHT_DURATIONS.get(dest if origin == 'AYT' else origin, 120)
        turnaround = 50 if flt_line == 'I' else 30  # Min TAT
        turnaround += random.randint(0, 30)  # Buffer

        return_dep_time = datetime.combine(date, datetime.min.time()) + \
                          timedelta(hours=base_hour, minutes=base_minute) + \
                          timedelta(minutes=duration_out + turnaround)

        return_flight = generate_single_flight(
            date=date,
            aircraft=aircraft,
            origin=dest,
            dest=origin,
            flt_line=flt_line,
            dep_hour=return_dep_time.hour,
            dep_minute=return_dep_time.minute,
            flight_num=1000 + start_counter + i * 2 + 1
        )
        flights.append(return_flight)

    return flights


def generate_single_flight(date, aircraft, origin, dest, flt_line, dep_hour, dep_minute, flight_num):
    """Generate a single flight record with all required fields."""

    # Scheduled times
    std = datetime.combine(date, datetime.min.time()) + timedelta(hours=dep_hour, minutes=dep_minute)

    # Flight duration
    if origin == 'AYT':
        duration = FLIGHT_DURATIONS.get(dest, 120)
    else:
        duration = FLIGHT_DURATIONS.get(origin, 120)

    sta = std + timedelta(minutes=duration)

    # Generate delays (primary delay)
    delay_code, delay_minutes = generate_delay()

    # Calculate actual times
    offblock = std + timedelta(minutes=delay_minutes)
    taxi_out = random.randint(8, 15)
    airborne = offblock + timedelta(minutes=taxi_out)

    # Flight time variation (+/- 10 minutes due to wind, routing)
    flight_variation = random.randint(-10, 10)
    landing = airborne + timedelta(minutes=duration + flight_variation)

    taxi_in = random.randint(5, 12)
    onblock = landing + timedelta(minutes=taxi_in)

    # Block time
    block_time = int((onblock - offblock).total_seconds() / 60)

    # Determine leg state
    if random.random() < 0.02:
        leg_state = 'CNL'  # 2% cancelled
    else:
        leg_state = 'ARR'  # Completed

    # Determine leg type
    if flt_line == 'I':
        leg_type = 'J'  # Commercial international
        leg_type_desc = 'Commercial International'
    else:
        leg_type = 'C'  # Commercial domestic
        leg_type_desc = 'Commercial Domestic'

    return {
        'FLT_DATE': date.strftime('%Y-%m-%d'),
        'FLT_DATE_YMD': date.strftime('%Y%m%d'),
        'AC_REG': aircraft,
        'AC_OWNER': 'SunExpress',
        'FLT_LINE': flt_line,
        'FLT_TYPE': 'J',  # Scheduled
        'FLT_SUB_TYPE': 'PAX',  # Passenger
        'FLT_CAR': 'XQ',  # SunExpress IATA code
        'FLT_NO': flight_num,
        'FLT_SFX': '',
        'CALL_SIGN': f'SXS{flight_num}',
        'ORIG': origin,
        'DEST': dest,
        'STD': std.strftime('%Y-%m-%d %H:%M:%S'),
        'STD_YMD': std.strftime('%Y%m%d'),
        'STA': sta.strftime('%Y-%m-%d %H:%M:%S'),
        'STA_YMD': sta.strftime('%Y%m%d'),
        'LEG_TYPE': leg_type,
        'LEG_TYPE_DESC': leg_type_desc,
        'LEG_STATE': leg_state,
        'OFFBLOCK': offblock.strftime('%Y-%m-%d %H:%M:%S') if leg_state != 'CNL' else None,
        'OFFBLOCK_YMD': offblock.strftime('%Y%m%d') if leg_state != 'CNL' else None,
        'AIRBORNE': airborne.strftime('%Y-%m-%d %H:%M:%S') if leg_state != 'CNL' else None,
        'AIRBORNE_YMD': airborne.strftime('%Y%m%d') if leg_state != 'CNL' else None,
        'LANDING': landing.strftime('%Y-%m-%d %H:%M:%S') if leg_state != 'CNL' else None,
        'LANDING_YMD': landing.strftime('%Y%m%d') if leg_state != 'CNL' else None,
        'ONBLOCK': onblock.strftime('%Y-%m-%d %H:%M:%S') if leg_state != 'CNL' else None,
        'ONBLOCK_YMD': onblock.strftime('%Y%m%d') if leg_state != 'CNL' else None,
        'BLKTME': block_time if leg_state != 'CNL' else None,
        # Additional fields for analysis
        'DELAY_CODE': delay_code,
        'DELAY_MINUTES': delay_minutes,
        'DELAY_CATEGORY': DELAY_CODES[delay_code]['category'],
        'DEPARTURE_DELAY': delay_minutes,
        'ARRIVAL_DELAY': delay_minutes + flight_variation,
    }


def generate_delay():
    """Generate a delay based on probability distribution."""

    rand = random.random()
    cumulative_prob = 0

    for code, info in DELAY_CODES.items():
        cumulative_prob += info['probability']
        if rand < cumulative_prob:
            if code == '00':
                return code, 0
            else:
                # Generate delay duration based on category
                if info['category'] == 'ground':
                    delay = int(np.random.lognormal(2.0, 0.7))  # Mean ~10 min
                elif info['category'] == 'technical':
                    delay = int(np.random.lognormal(3.0, 1.0))  # Mean ~30 min
                elif info['category'] == 'atc':
                    delay = int(np.random.lognormal(2.5, 0.8))  # Mean ~15 min
                elif info['category'] == 'passenger':
                    delay = int(np.random.lognormal(1.8, 0.6))  # Mean ~8 min
                elif info['category'] == 'reactionary':
                    delay = int(np.random.lognormal(2.3, 0.9))  # Mean ~12 min
                else:
                    delay = int(np.random.lognormal(2.0, 0.7))

                return code, max(1, min(delay, 180))  # Cap at 180 minutes

    return '00', 0


def generate_irregularity_list(flights_df):
    """Generate irregularity list with delay costs."""

    irregularities = []

    for _, flight in flights_df.iterrows():
        if flight['DELAY_MINUTES'] > 15:  # Only significant delays
            cost = flight['DELAY_MINUTES'] * DELAY_COST_PER_MINUTE['total_per_minute']

            irregularity = {
                'FLT_DATE': flight['FLT_DATE'],
                'FLT_NO': flight['FLT_NO'],
                'AC_REG': flight['AC_REG'],
                'ORIG': flight['ORIG'],
                'DEST': flight['DEST'],
                'DELAY_CODE': flight['DELAY_CODE'],
                'DELAY_CATEGORY': flight['DELAY_CATEGORY'],
                'DELAY_MINUTES': flight['DELAY_MINUTES'],
                'ESTIMATED_COST_EUR': round(cost, 2),
                'TACTICAL_COST_EUR': round(flight['DELAY_MINUTES'] * DELAY_COST_PER_MINUTE['tactical']['total_tactical'], 2),
                'STRATEGIC_COST_EUR': round(flight['DELAY_MINUTES'] * DELAY_COST_PER_MINUTE['strategic']['total_strategic'], 2),
                'IS_REACTIONARY': flight['DELAY_CODE'] == '93',
            }
            irregularities.append(irregularity)

    return pd.DataFrame(irregularities)


def generate_ground_process_times(flights_df):
    """Generate ground process duration data for turnaround analysis."""

    ground_processes = []

    for _, flight in flights_df[flights_df['LEG_STATE'] == 'ARR'].iterrows():
        # Simulate ground process durations
        is_international = flight['FLT_LINE'] == 'I'

        processes = {
            'FLT_DATE': flight['FLT_DATE'],
            'FLT_NO': flight['FLT_NO'],
            'AC_REG': flight['AC_REG'],
            'STATION': flight['DEST'],
            'FLT_LINE': flight['FLT_LINE'],
            # Process durations in minutes (log-normal distributed)
            'CLEANING_DURATION': max(5, int(np.random.lognormal(2.7, 0.3))),  # ~15 min avg
            'CATERING_DURATION': max(8, int(np.random.lognormal(2.9, 0.3))) if is_international else 0,  # ~18 min
            'FUELING_DURATION': max(10, int(np.random.lognormal(2.8, 0.25))),  # ~16 min
            'BOARDING_DURATION': max(15, int(np.random.lognormal(3.0, 0.25))),  # ~20 min
            'DEBOARDING_DURATION': max(10, int(np.random.lognormal(2.7, 0.25))),  # ~15 min
            'CARGO_UNLOAD_DURATION': max(8, int(np.random.lognormal(2.5, 0.3))),  # ~12 min
            'CARGO_LOAD_DURATION': max(8, int(np.random.lognormal(2.5, 0.3))),  # ~12 min
        }

        # Calculate total turnaround time
        processes['TOTAL_TAT'] = max(
            processes['CLEANING_DURATION'] + processes['BOARDING_DURATION'],
            processes['FUELING_DURATION'],
            processes['CATERING_DURATION'] if is_international else 0,
            processes['CARGO_UNLOAD_DURATION'] + processes['CARGO_LOAD_DURATION']
        ) + processes['DEBOARDING_DURATION']

        ground_processes.append(processes)

    return pd.DataFrame(ground_processes)


def main():
    """Main function to generate all synthetic data."""

    print("=" * 60)
    print("SunExpress OTP Analysis - Synthetic Data Generator")
    print("=" * 60)

    # Date range: January to June 2025
    start_date = datetime(2025, 1, 1)
    end_date = datetime(2025, 6, 30)

    print(f"\nGenerating flight data from {start_date.date()} to {end_date.date()}...")

    # Generate flight schedule
    flights = generate_flight_schedule(start_date, end_date, flights_per_day=80)
    flights_df = pd.DataFrame(flights)

    print(f"Generated {len(flights_df)} flight records")

    # Save flights data
    flights_df.to_csv('data/flights_2025.csv', index=False)
    print("Saved: data/flights_2025.csv")

    # Generate irregularity list
    print("\nGenerating irregularity list...")
    irregularities_df = generate_irregularity_list(flights_df)
    irregularities_df.to_csv('data/irregularity_list_2025.csv', index=False)
    print(f"Generated {len(irregularities_df)} irregularity records")
    print("Saved: data/irregularity_list_2025.csv")

    # Generate ground process times
    print("\nGenerating ground process duration data...")
    ground_df = generate_ground_process_times(flights_df)
    ground_df.to_csv('data/ground_processes_2025.csv', index=False)
    print(f"Generated {len(ground_df)} ground process records")
    print("Saved: data/ground_processes_2025.csv")

    # Generate delay cost reference table
    print("\nGenerating delay cost reference table...")
    delay_costs = []
    for code, info in DELAY_CODES.items():
        delay_costs.append({
            'DELAY_CODE': code,
            'DESCRIPTION': info['desc'],
            'CATEGORY': info['category'],
            'BASE_PROBABILITY': info['probability'],
            'COST_PER_MINUTE_EUR': DELAY_COST_PER_MINUTE['total_per_minute'] if code != '00' else 0
        })
    delay_costs_df = pd.DataFrame(delay_costs)
    delay_costs_df.to_csv('data/delay_cost_reference.csv', index=False)
    print("Saved: data/delay_cost_reference.csv")

    # Generate airport reference data
    print("\nGenerating airport reference data...")
    airports = []
    for code, info in {**TURKISH_AIRPORTS, **EUROPEAN_AIRPORTS}.items():
        airports.append({
            'IATA_CODE': code,
            'NAME': info['name'],
            'COUNTRY': info.get('country', 'TR'),
            'TYPE': info.get('type', 'international'),
            'MIN_TAT_DOMESTIC': 30,
            'MIN_TAT_INTERNATIONAL': 50
        })
    airports_df = pd.DataFrame(airports)
    airports_df.to_csv('data/airports_reference.csv', index=False)
    print("Saved: data/airports_reference.csv")

    # Print summary statistics
    print("\n" + "=" * 60)
    print("DATA SUMMARY")
    print("=" * 60)
    print(f"\nTotal Flights: {len(flights_df)}")
    print(f"Date Range: {flights_df['FLT_DATE'].min()} to {flights_df['FLT_DATE'].max()}")
    print(f"Unique Aircraft: {flights_df['AC_REG'].nunique()}")
    print(f"Unique Routes: {flights_df.groupby(['ORIG', 'DEST']).ngroups}")

    print(f"\nFlight Line Distribution:")
    print(flights_df['FLT_LINE'].value_counts())

    print(f"\nDelay Statistics:")
    delayed = flights_df[flights_df['DELAY_MINUTES'] > 0]
    print(f"  Flights with delay: {len(delayed)} ({100*len(delayed)/len(flights_df):.1f}%)")
    print(f"  On-time (<=15 min): {100*(flights_df['DELAY_MINUTES'] <= 15).sum()/len(flights_df):.1f}%")
    print(f"  Average delay: {delayed['DELAY_MINUTES'].mean():.1f} minutes")
    print(f"  Max delay: {flights_df['DELAY_MINUTES'].max()} minutes")

    print(f"\nDelay by Category:")
    print(flights_df[flights_df['DELAY_MINUTES'] > 0].groupby('DELAY_CATEGORY')['DELAY_MINUTES'].agg(['count', 'mean', 'sum']))

    print(f"\nTotal Estimated Delay Cost: EUR {irregularities_df['ESTIMATED_COST_EUR'].sum():,.2f}")

    print("\n" + "=" * 60)
    print("Data generation complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
