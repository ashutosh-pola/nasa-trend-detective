"""
server.py - Flask backend serving ClimaLens UAE and trend analysis API.
"""
import pandas as pd
from flask import Flask, render_template, request, jsonify
from stats_engine import analyze_trend

app = Flask(__name__)
LOCATIONS = ["Al_Ruwais_Al_Dhannah", "Abu_Dhabi", "Dubai", "Al_Ain", "Liwa_Oasis", "Sharjah", "Ajman", "Umm_Al_Quwain", "Ras_Al_Khaimah", "Fujairah"]
SITE_INFO = {
    "Al_Ruwais_Al_Dhannah": {"lat": 24.11, "lon": 52.73, "context": "Abu Dhabi Emirate · coastal Al Dhafra"},
    "Abu_Dhabi": {"lat": 24.45, "lon": 54.38, "context": "Abu Dhabi Emirate · capital"},
    "Dubai": {"lat": 25.20, "lon": 55.27, "context": "Dubai Emirate · coastal metropolis"},
    "Al_Ain": {"lat": 24.21, "lon": 55.74, "context": "Abu Dhabi Emirate · inland oasis"},
    "Liwa_Oasis": {"lat": 23.13, "lon": 53.78, "context": "Abu Dhabi Emirate · inland desert"},
    "Sharjah": {"lat": 25.3463, "lon": 55.4209, "context": "Sharjah Emirate · city center"},
    "Ajman": {"lat": 25.4052, "lon": 55.5136, "context": "Ajman Emirate · city center"},
    "Umm_Al_Quwain": {"lat": 25.5647, "lon": 55.5553, "context": "Umm Al Quwain Emirate · city center"},
    "Ras_Al_Khaimah": {"lat": 25.7895, "lon": 55.9432, "context": "Ras Al Khaimah Emirate · city center"},
    "Fujairah": {"lat": 25.1288, "lon": 56.3265, "context": "Fujairah Emirate · city center"},
}
VARIABLES = {"T2M", "T2M_MIN", "T2M_MAX", "RH2M", "PRECTOTCORR", "ALLSKY_SFC_SW_DWN"}
SEASONS = {"All Year", "Summer", "Winter"}


def common_data_coverage():
    starts, ends = [], []
    for location in LOCATIONS:
        years = pd.read_csv(f"data/{location}.csv", usecols=["Year"])["Year"]
        starts.append(int(years.min()))
        ends.append(int(years.max()))
    return max(starts), min(ends)


DATA_START_YEAR, DATA_END_YEAR = common_data_coverage()

def process_trend(df, var, start_yr, end_yr, season):
    res = analyze_trend(df, var, start_yr, end_yr, season)
    yrs = res["annual_df"]["Year"].tolist()
    vals = res["annual_df"][var].tolist()
    return {
        "years": yrs, "values": vals, "regression": res["regression_line"],
        "ci_upper": res["ci_fit_upper"], "ci_lower": res["ci_fit_lower"],
        "slope": res["slope"], "slope_per_decade": res["slope_per_decade"],
        "ci_95_bounds": list(res["ci_95_bounds"]), "linear_p_value": res["linear_p_value"],
        "mk_trend": res["mk_trend"], "mk_p_value": res["mk_p_value"],
        "is_significant": res["is_significant"],
    }

@app.route("/")
def index():
    return render_template(
        "index.html",
        data_start_year=DATA_START_YEAR,
        data_end_year=DATA_END_YEAR,
    )

@app.route("/api/analyze")
def analyze():
    p_loc = request.args.get("primary_loc", "Al_Ruwais_Al_Dhannah")
    c_loc = request.args.get("compare_loc", "None")
    var = request.args.get("variable", "T2M")
    season = request.args.get("season", "All Year")
    try:
        s_yr = int(request.args.get("start_year", DATA_START_YEAR))
        e_yr = int(request.args.get("end_year", DATA_END_YEAR))
    except ValueError:
        return jsonify({"error": "Years must be whole numbers."}), 400

    if p_loc not in LOCATIONS or (c_loc != "None" and c_loc not in LOCATIONS):
        return jsonify({"error": "Choose a listed UAE location."}), 400
    if var not in VARIABLES or season not in SEASONS:
        return jsonify({"error": "Choose a listed climate variable and season."}), 400
    if s_yr < DATA_START_YEAR or e_yr > DATA_END_YEAR or s_yr > e_yr:
        return jsonify({"error": f"Choose a year range from {DATA_START_YEAR} to {DATA_END_YEAR}."}), 400

    try:
        p_df = pd.read_csv(f"data/{p_loc}.csv")
        primary_data = process_trend(p_df, var, s_yr, e_yr, season)

        compare_data = None
        if c_loc and c_loc != "None" and c_loc != p_loc:
            c_df = pd.read_csv(f"data/{c_loc}.csv")
            compare_data = process_trend(c_df, var, s_yr, e_yr, season)

        leaderboard = []
        for loc in LOCATIONS:
            df_loc = pd.read_csv(f"data/{loc}.csv")
            r = analyze_trend(df_loc, var, s_yr, e_yr, season)
            leaderboard.append({
                "location": loc, "rate": r["slope_per_decade"],
                "abs_rate": abs(r["slope_per_decade"]), "is_significant": r["is_significant"],
                "p_value": r["linear_p_value"], **SITE_INFO[loc],
            })
        leaderboard.sort(key=lambda x: x["abs_rate"], reverse=True)
    except ValueError as error:
        return jsonify({"error": str(error)}), 422

    return jsonify({
        "primary": primary_data, "compare": compare_data,
        "leaderboard": leaderboard,
        "data_coverage": {"start_year": DATA_START_YEAR, "end_year": DATA_END_YEAR},
        "params": {
            "primary_loc": p_loc, "compare_loc": c_loc, "variable": var,
            "season": season, "start_year": s_yr, "end_year": e_yr
        }
    })

if __name__ == "__main__":
    app.run(debug=True, port=5001)

