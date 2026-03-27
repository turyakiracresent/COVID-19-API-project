"""
Generate COMPLETE realistic COVID-19 training data with ALL features
Includes all features from the old dataset plus realistic patterns
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from uganda_districts_complete import UGANDA_DISTRICTS

# Load real Uganda COVID-19 data
real_covid = pd.read_csv('uganda_covid_real_data.csv')
real_covid['date'] = pd.to_datetime(real_covid['date'])

print(f"Loaded {len(real_covid)} days of real COVID-19 data")
print(f"Date range: {real_covid['date'].min()} to {real_covid['date'].max()}")
print(f"Total cases: {real_covid['total_cases'].max()}")

# Define COVID-19 waves
def get_wave_intensity(date):
    """Get COVID-19 wave intensity for a given date"""
    if date < datetime(2020, 3, 21):
        return 0.0
    elif date < datetime(2020, 8, 1):
        return 0.3  # Wave 1
    elif date < datetime(2020, 12, 1):
        return 0.1
    elif date < datetime(2021, 4, 1):
        return 0.6  # Wave 2
    elif date < datetime(2021, 9, 1):
        return 1.0  # Wave 3 - Delta
    elif date < datetime(2021, 12, 1):
        return 0.2
    elif date < datetime(2022, 3, 1):
        return 0.7  # Wave 4 - Omicron
    else:
        return 0.15

# District characteristics
DISTRICT_INFO = {}

for district_name, info in UGANDA_DISTRICTS.items():
    lat, lon = info['lat'], info['lon']
    population = info['pop']
    region = info['region']
    
    # Urban centers
    urban_centers = ['Kampala', 'Wakiso', 'Mukono', 'Jinja', 'Mbarara', 'Gulu', 
                     'Lira', 'Mbale', 'Arua', 'Fort Portal', 'Masaka', 'Entebbe']
    is_urban = any(city.lower() in district_name.lower() for city in urban_centers)
    
    # Border districts
    border_districts = ['Busia', 'Tororo', 'Mbale', 'Kisoro', 'Kabale', 'Ntungamo',
                       'Isingiro', 'Rakai', 'Masaka', 'Kalangala', 'Arua', 'Moyo',
                       'Adjumani', 'Yumbe', 'Koboko', 'Bundibugyo', 'Kasese']
    is_border = any(border.lower() in district_name.lower() for border in border_districts)
    
    # International airports
    has_airport = district_name in ['Kampala', 'Entebbe', 'Wakiso']
    
    # Urban level (0=rural, 1=semi-urban, 2=urban, 3=major city)
    if district_name in ['Kampala']:
        urban_level = 3
    elif is_urban:
        urban_level = 2
    elif population > 300000:
        urban_level = 1
    else:
        urban_level = 0
    
    # Population density (people per sq km)
    if district_name == 'Kampala':
        pop_density = 8000  # Very high
    elif is_urban:
        pop_density = np.random.uniform(500, 2000)
    else:
        pop_density = np.random.uniform(50, 300)
    
    # Border proximity (0=inland, 1=near border, 2=border district)
    if is_border:
        border_proximity = 2
    elif region in ['West', 'East'] or lat > 3.0 or lat < -1.0:
        border_proximity = 1
    else:
        border_proximity = 0
    
    # Healthcare facilities per 100k
    if urban_level >= 2:
        healthcare = np.random.uniform(40, 80)
    elif urban_level == 1:
        healthcare = np.random.uniform(25, 45)
    else:
        healthcare = np.random.uniform(10, 30)
    
    # Risk factor
    base_risk = 0.5
    if is_urban:
        base_risk += 0.4
    if is_border:
        base_risk += 0.2
    if -0.5 < lat < 1.0 and 31.5 < lon < 33.5:  # Central region
        base_risk += 0.3
    base_risk = max(0.2, min(1.5, base_risk))
    
    DISTRICT_INFO[district_name] = {
        'region': region,
        'latitude': lat,
        'longitude': lon,
        'population': population,
        'population_density': pop_density,
        'border_proximity': border_proximity,
        'international_airport': 1 if has_airport else 0,
        'urban_level': urban_level,
        'healthcare_facilities_per_100k': healthcare,
        'risk_factor': base_risk
    }

print(f"\nDistrict information prepared for {len(DISTRICT_INFO)} districts")

# Generate training data
training_data = []

start_date = datetime(2020, 3, 21)
end_date = datetime(2022, 12, 31)
date_range = pd.date_range(start_date, end_date, freq='D')

print(f"\nGenerating complete data for {len(date_range)} days across {len(UGANDA_DISTRICTS)} districts...")

# Track cumulative cases per district
district_cumulative = {d: 0 for d in UGANDA_DISTRICTS.keys()}
district_cumulative_deaths = {d: 0 for d in UGANDA_DISTRICTS.keys()}
district_tests_conducted = {d: 0 for d in UGANDA_DISTRICTS.keys()}

# Store last 14 days of cases for rolling averages
district_case_history = {d: [] for d in UGANDA_DISTRICTS.keys()}

for date_idx, date in enumerate(date_range):
    # Get real national data
    real_day = real_covid[real_covid['date'] == date]
    if len(real_day) > 0:
        national_new_cases = real_day['new_cases'].values[0]
        national_new_deaths = real_day['new_deaths'].values[0]
    else:
        national_new_cases = 0
        national_new_deaths = 0
    
    wave_intensity = get_wave_intensity(date)
    
    # Distribute cases across districts
    total_risk = sum(info['risk_factor'] for info in DISTRICT_INFO.values())
    
    for district_name, info in DISTRICT_INFO.items():
        # Calculate new cases for this district
        if national_new_cases > 0:
            expected_cases = (national_new_cases * info['risk_factor'] / total_risk)
            new_cases = max(0, int(np.random.poisson(expected_cases)))
        else:
            new_cases = 0
        
        # Calculate new deaths (roughly 2% case fatality rate)
        if national_new_deaths > 0 and new_cases > 0:
            death_prob = 0.02 * (1 + wave_intensity * 0.5)  # Higher during waves
            new_deaths = 1 if np.random.random() < death_prob * new_cases else 0
        else:
            new_deaths = 0
        
        # Update cumulative
        district_cumulative[district_name] += new_cases
        district_cumulative_deaths[district_name] += new_deaths
        cumulative_cases = district_cumulative[district_name]
        cumulative_deaths = district_cumulative_deaths[district_name]
        
        # Update case history
        district_case_history[district_name].append(new_cases)
        if len(district_case_history[district_name]) > 14:
            district_case_history[district_name].pop(0)
        
        # Calculate rolling averages
        if len(district_case_history[district_name]) >= 7:
            cases_7day_avg = np.mean(district_case_history[district_name][-7:])
        else:
            cases_7day_avg = np.mean(district_case_history[district_name])
        
        if len(district_case_history[district_name]) >= 14:
            cases_14day_avg = np.mean(district_case_history[district_name][-14:])
        else:
            cases_14day_avg = np.mean(district_case_history[district_name])
        
        # Active cases (assume 14-day recovery period)
        active_cases = sum(district_case_history[district_name])
        
        # Weather features
        month = date.month
        day_of_year = date.timetuple().tm_yday
        
        base_temp = 23.0
        seasonal_temp = 3.0 * np.sin(2 * np.pi * day_of_year / 365)
        temperature = base_temp + seasonal_temp + np.random.normal(0, 1.5)
        
        if month in [3, 4, 5, 9, 10, 11]:
            rainfall = np.random.gamma(5, 20)
            humidity = 0.75 + np.random.uniform(0, 0.15)
        else:
            rainfall = np.random.gamma(2, 5)
            humidity = 0.75 - np.random.uniform(0, 0.10)
        humidity = max(0.4, min(0.95, humidity))
        
        # Mobility index
        if date < datetime(2020, 6, 1) or datetime(2021, 6, 1) < date < datetime(2021, 8, 1):
            mobility = np.random.uniform(20, 40)  # Lockdown
        else:
            mobility = np.random.uniform(60, 100)
        
        # Testing rate
        days_since_start = (date - start_date).days
        testing_rate = min(100, 10 + days_since_start * 0.05 + np.random.normal(0, 5))
        testing_rate = max(5, testing_rate)
        
        # Tests conducted
        daily_tests = int(info['population'] * testing_rate / 100000)
        district_tests_conducted[district_name] += daily_tests
        tests_conducted = district_tests_conducted[district_name]
        
        # Growth rate
        if cases_14day_avg > 0 and len(district_case_history[district_name]) >= 14:
            prev_7day = np.mean(district_case_history[district_name][-14:-7]) if len(district_case_history[district_name]) >= 14 else cases_7day_avg
            if prev_7day > 0:
                growth_rate_pct = ((cases_7day_avg - prev_7day) / prev_7day) * 100
            else:
                growth_rate_pct = 0
        else:
            growth_rate_pct = 0
        growth_rate_pct = max(-100, min(200, growth_rate_pct))
        
        # Positivity rate
        if daily_tests > 0:
            positivity_rate_pct = (new_cases / daily_tests) * 100
        else:
            positivity_rate_pct = 0
        positivity_rate_pct = min(50, positivity_rate_pct)
        
        # Cases per 100k
        cases_per_100k = (cumulative_cases / info['population']) * 100000
        
        # Outbreak probability (based on multiple factors)
        outbreak_prob = 0.0
        if new_cases > 0:
            outbreak_prob += 0.3
        if cases_7day_avg > 5 * info['risk_factor']:
            outbreak_prob += 0.3
        if growth_rate_pct > 20:
            outbreak_prob += 0.2
        if positivity_rate_pct > 10:
            outbreak_prob += 0.2
        outbreak_prob = min(1.0, outbreak_prob)
        
        # Risk level (0=low, 1=medium, 2=high, 3=critical)
        if outbreak_prob >= 0.75:
            risk_level = 3
        elif outbreak_prob >= 0.5:
            risk_level = 2
        elif outbreak_prob >= 0.25:
            risk_level = 1
        else:
            risk_level = 0
        
        # Is hotspot (threshold-based)
        risk_adjusted_threshold = 5 * info['risk_factor']
        is_hotspot = 1 if new_cases >= risk_adjusted_threshold else 0
        
        # Add 5% noise
        if np.random.random() < 0.05:
            is_hotspot = 1 - is_hotspot
        
        training_data.append({
            'date': date.strftime('%Y-%m-%d'),
            'district': district_name,
            'region': info['region'],
            'latitude': info['latitude'],
            'longitude': info['longitude'],
            'population': info['population'],
            'population_density': round(info['population_density'], 2),
            'border_proximity': info['border_proximity'],
            'international_airport': info['international_airport'],
            'urban_level': info['urban_level'],
            'healthcare_facilities_per_100k': round(info['healthcare_facilities_per_100k'], 2),
            'temperature': round(temperature, 2),
            'humidity': round(humidity, 3),
            'rainfall': round(rainfall, 2),
            'mobility_index': round(mobility, 2),
            'testing_rate': round(testing_rate, 2),
            'new_cases_today': int(new_cases),
            'cumulative_cases': int(cumulative_cases),
            'active_cases': int(active_cases),
            'cumulative_deaths': int(cumulative_deaths),
            'new_deaths_today': int(new_deaths),
            'tests_conducted': int(tests_conducted),
            'cases_7day_avg': round(cases_7day_avg, 2),
            'cases_14day_avg': round(cases_14day_avg, 2),
            'growth_rate_pct': round(growth_rate_pct, 2),
            'positivity_rate_pct': round(positivity_rate_pct, 2),
            'cases_per_100k': round(cases_per_100k, 2),
            'outbreak_probability': round(outbreak_prob, 3),
            'risk_level': risk_level,
            'is_hotspot': is_hotspot
        })
    
    if (date_idx + 1) % 100 == 0:
        print(f"  Processed {date_idx + 1}/{len(date_range)} days...")

# Create DataFrame
df = pd.DataFrame(training_data)

print(f"\n{'='*70}")
print(f"COMPLETE DATASET GENERATED")
print(f"{'='*70}")
print(f"\nTotal samples: {len(df):,}")
print(f"Date range: {df['date'].min()} to {df['date'].max()}")
print(f"Districts: {df['district'].nunique()}")
print(f"Total cases: {df['new_cases_today'].sum():,}")
print(f"Total deaths: {df['new_deaths_today'].sum():,}")
print(f"Hotspot samples: {df['is_hotspot'].sum():,} ({df['is_hotspot'].mean()*100:.1f}%)")

print(f"\nFeature summary:")
print(f"- District info: region, lat, lon, population, density")
print(f"- Infrastructure: border, airport, urban level, healthcare")
print(f"- Weather: temperature, humidity, rainfall")
print(f"- Mobility: mobility index, testing rate")
print(f"- Cases: new, cumulative, active, deaths")
print(f"- Metrics: 7-day avg, 14-day avg, growth rate, positivity rate")
print(f"- Risk: outbreak probability, risk level, is_hotspot")

# Display statistics
print(f"\n{'='*70}")
print("FEATURE STATISTICS")
print(f"{'='*70}")
print(df.describe())

# Save to CSV
output_file = 'covid_complete_realistic_data.csv'
df.to_csv(output_file, index=False)
print(f"\n✅ Saved to {output_file}")

# Display sample data
print(f"\nSample data (first 5 rows):")
print(df.head())

print(f"\nSample hotspot cases:")
print(df[df['is_hotspot'] == 1].head(5))

print(f"\n{'='*70}")
print("READY TO TRAIN MODELS WITH COMPLETE FEATURE SET!")
print(f"{'='*70}")
