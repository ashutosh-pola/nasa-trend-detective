import os
import time
import requests
import pandas as pd
from stats_engine import analyze_trend

# 1. Create a folder to store our clean local NASA datasets
os.makedirs("data", exist_ok=True)

# 2. Define UAE study locations (Latitude, Longitude)
LOCATIONS = {
    "Al_Ruwais_Al_Dhannah": {"lat": 24.11, "lon": 52.73, "desc": "Coastal Industrial Hub (Al Dhafra)"},
    "Abu_Dhabi":            {"lat": 24.45, "lon": 54.38, "desc": "Coastal Urban Island (Capital)"},
    "Dubai":                {"lat": 25.20, "lon": 55.27, "desc": "High-Density Coastal Metropolis"},
    "Al_Ain":               {"lat": 24.21, "lon": 55.74, "desc": "Inland Oasis City"},
    "Liwa_Oasis":           {"lat": 23.13, "lon": 53.78, "desc": "Deep Inland Desert Baseline"},
    "Sharjah":              {"lat": 25.3463, "lon": 55.4209, "desc": "Sharjah Emirate city center"},
    "Ajman":                {"lat": 25.4052, "lon": 55.5136, "desc": "Ajman Emirate city center"},
    "Umm_Al_Quwain":        {"lat": 25.5647, "lon": 55.5553, "desc": "Umm Al Quwain Emirate city center"},
    "Ras_Al_Khaimah":       {"lat": 25.7895, "lon": 55.9432, "desc": "Ras Al Khaimah Emirate city center"},
    "Fujairah":             {"lat": 25.1288, "lon": 56.3265, "desc": "Fujairah Emirate city center"},
}

# 3. NASA POWER monthly variables used in the dashboard. POWER combines
# meteorological reanalysis and separate satellite/model radiation products.
# T2M = Mean Temp (C), T2M_MIN = Nighttime/Min Temp (C), T2M_MAX = Daytime Max Temp (C)
# RH2M = Relative Humidity (%), PRECTOTCORR = Precipitation (mm/day), ALLSKY_SFC_SW_DWN = Solar Radiation (kWh/m2/day)
PARAMETERS = "T2M,T2M_MIN,T2M_MAX,RH2M,PRECTOTCORR,ALLSKY_SFC_SW_DWN"

BASE_URL = "https://power.larc.nasa.gov/api/temporal/monthly/point"

print("Fetching NASA POWER monthly data (1984 - 2025)...\n")

for name, info in LOCATIONS.items():
    params = {
        "parameters": PARAMETERS,
        "community": "RE",            # Renewable Energy / Climatology community
        "longitude": info["lon"],
        "latitude": info["lat"],
        "start": 1984,
        "end": 2025,
        "format": "JSON"
    }
    
    response = requests.get(BASE_URL, params=params)
    response.raise_for_status()
    raw_json = response.json()
    
    # Extract the parameter dictionary from NASA's JSON response
    param_data = raw_json["properties"]["parameter"]
    
    # Convert into a clean Pandas DataFrame
    df = pd.DataFrame(param_data)
    df.index.name = "YYYYMM"
    df = df.reset_index()
    
    # NASA uses "-999" for missing values and month "13" for the annual average row.
    # Let's keep only months 01 through 12 so we have a true monthly time series!
    df = df[~df["YYYYMM"].str.endswith("13")].copy()
    df = df.replace(-999.0, pd.NA).dropna()
    
    # Create clean Year, Month, and Date columns
    df["Year"] = df["YYYYMM"].str[:4].astype(int)
    df["Month"] = df["YYYYMM"].str[4:6].astype(int)
    df["Date"] = pd.to_datetime(df["YYYYMM"], format="%Y%m")
    
    # Save to CSV
    file_path = f"data/{name}.csv"
    df.to_csv(file_path, index=False)
    print(f"Saved {file_path} ({len(df)} monthly records)")
    
    # Pause 1 second between requests to be polite to NASA's API
    time.sleep(1)

# 4. Summarize the downloaded series with the same analysis used by the dashboard.
print("\n--- DATA CHECK: Al Ruwais Mean Air Temperature (T2M) ---")
ruwais_df = pd.read_csv("data/Al_Ruwais_Al_Dhannah.csv")
trend = analyze_trend(ruwais_df, "T2M", 1984, 2025, "All Year")
low, high = trend["ci_95_bounds"]
print(f"Rate of change: {trend['slope_per_decade']:+.3f} °C per decade")
print(f"95% slope interval: [{low * 10:+.3f}, {high * 10:+.3f}] °C per decade")
print(f"Linear regression p-value: {trend['linear_p_value']:.3g}")
print(f"Mann–Kendall trend: {trend['mk_trend']} (p-value: {trend['mk_p_value']:.3g})")
print("Note: p-values are nominal and do not adjust for year-to-year autocorrelation.")
