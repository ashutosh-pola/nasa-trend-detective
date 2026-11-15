"""
app.py - ClimaLens UAE: Earth System Trend Diagnostics.
Light-mode scientific SaaS dashboard analyzing NASA POWER MERRA-2 climate data.
"""

import os, pandas as pd, plotly.graph_objects as go, streamlit as st
from stats_engine import analyze_trend

st.set_page_config(page_title="ClimaLens UAE", layout="wide")

# Modern Light-Mode SaaS Styling
st.markdown("""
<style>
.stApp { background-color: #F8FAFC; }
[data-testid='stSidebar'] { background-color: #F1F5F9 !important; }
[data-testid='stSidebar'] * { color: #0F172A !important; }
div[data-testid="stVerticalBlockBorderWrapper"] > div {
    background-color: #FFFFFF !important; border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important; padding: 16px !important;
}
.block-container { padding-top: 2.8rem !important; padding-bottom: 1.25rem !important; }
</style>
""", unsafe_allow_html=True)

# Mappings & Metadata
LOC_MAP = {
    "Al Ruwais (Al Dhannah)": "Al_Ruwais_Al_Dhannah", "Abu Dhabi": "Abu_Dhabi",
    "Dubai": "Dubai", "Al Ain": "Al_Ain", "Liwa Oasis": "Liwa_Oasis",
}
VAR_MAP = {
    "Mean Air Temperature (2m)": "T2M", "Nighttime Min Temperature (2m)": "T2M_MIN",
    "Daytime Max Temperature (2m)": "T2M_MAX", "Relative Humidity (2m)": "RH2M",
    "Total Precipitation": "PRECTOTCORR", "Surface Solar Irradiance": "ALLSKY_SFC_SW_DWN",
}
VAR_INFO = {
    "T2M": ("°C", "Mean air temp at 2m. Primary metric for long-term regional warming or cooling."),
    "T2M_MIN": ("°C", "Nighttime minimum temp. Crucial for nocturnal heat stress and urban heat islands."),
    "T2M_MAX": ("°C", "Daytime maximum temp. Highlights peak extreme daytime heating trends."),
    "RH2M": ("%", "Surface relative humidity. Primary driver for coastal fog formation and moisture retention."),
    "PRECTOTCORR": ("mm/day", "Daily precipitation rate. Arid desert climates exhibit high natural noise."),
    "ALLSKY_SFC_SW_DWN": ("kWh/m²/day", "Solar irradiance. Reflects aerosol dust concentration and cloud dynamics."),
}

# Top Navigation Bar
c_title, c_badge, c_cases = st.columns([3.5, 3, 2])
with c_title:
    st.markdown("<div style='font-size:20px; font-weight:700; color:#0F172A; padding-top:4px;'>"
                "ClimaLens UAE <span style='color:#CBD5E1; margin:0 6px;'>|</span>"
                "<span style='font-size:14px; font-weight:500; color:#64748B;'>Earth System Trend Diagnostics</span></div>", unsafe_allow_html=True)
with c_badge:
    st.markdown("<div style='text-align:center; padding-top:7px;'><span style='background:#F1F5F9; border:1px solid #CBD5E1; color:#475569; "
                "font-size:12px; font-weight:600; padding:4px 12px; border-radius:9999px;'>Data Source: NASA POWER (MERRA-2, 1981–2025)</span></div>", unsafe_allow_html=True)
with c_cases:
    with st.popover("View Case Studies", use_container_width=True):
        st.markdown("<div style='font-size:13px; font-weight:700; color:#0F172A; margin-bottom:8px;'>Preset Diagnostics</div>", unsafe_allow_html=True)
        if st.button("Case 1: Al Ruwais Warming", use_container_width=True):
            st.session_state.update(primary="Al Ruwais (Al Dhannah)", comp="None", var="Mean Air Temperature (2m)", season="All Year", years=(1981, 2022))
            st.rerun()
        if st.button("Case 2: Winter Humidity & Fog", use_container_width=True):
            st.session_state.update(primary="Abu Dhabi", comp="None", var="Relative Humidity (2m)", season="Winter (Dec–Feb)", years=(1981, 2022))
            st.rerun()
        if st.button("Case 3: Desert Rainfall Noise", use_container_width=True):
            st.session_state.update(primary="Dubai", comp="None", var="Total Precipitation", season="All Year", years=(1981, 2022))
            st.rerun()

# Default Session State
st.session_state.setdefault("primary", "Al Ruwais (Al Dhannah)")
st.session_state.setdefault("comp", "None")
st.session_state.setdefault("var", "Mean Air Temperature (2m)")
st.session_state.setdefault("season", "All Year")
st.session_state.setdefault("years", (1984, 2025))

# Sidebar Controls
st.sidebar.markdown("<div style='font-size:15px; font-weight:700; color:#0F172A; margin-bottom:8px;'>Diagnostic Controls</div>", unsafe_allow_html=True)
primary_label = st.sidebar.selectbox("Primary Location", list(LOC_MAP.keys()), key="primary")
comp_label = st.sidebar.selectbox("Comparison Location", ["None"] + list(LOC_MAP.keys()), key="comp")
var_label = st.sidebar.selectbox("Environmental Variable", list(VAR_MAP.keys()), key="var")
season = st.sidebar.selectbox("Season", ["All Year", "Summer (Jun–Aug)", "Winter (Dec–Feb)"], key="season")
year_range = st.sidebar.slider("Year Range", min_value=1981, max_value=2025, key="years")
start_year, end_year = year_range

var_code = VAR_MAP[var_label]
unit, var_desc = VAR_INFO[var_code]
st.sidebar.markdown(f"""
<div style='border:1px solid #E2E8F0; border-radius:10px; padding:12px; background:#FFFFFF; margin-top:14px;'>
    <div style='font-size:11px; font-weight:700; color:#64748B; text-transform:uppercase;'>Physical Definition</div>
    <div style='font-size:13px; font-weight:600; color:#0F172A; margin-top:2px;'>{var_label} ({unit})</div>
    <div style='font-size:12px; color:#475569; margin-top:4px; line-height:1.4;'>{var_desc}</div>
</div>
""", unsafe_allow_html=True)

# Main 2-Column Workspace
col_main, col_lead = st.columns([2.1, 1], gap="medium")
primary_df = pd.read_csv(os.path.join("data", f"{LOC_MAP[primary_label]}.csv"))
p_res = analyze_trend(primary_df, var_code, start_year, end_year, season)

with col_main:
    with st.container(border=True):
        st.markdown(f"<div style='font-size:16px; font-weight:700; color:#0F172A;'>{var_label}</div>"
                    f"<div style='font-size:12px; color:#64748B; margin-bottom:10px;'>Annual trend analysis across UAE micro-climates ({start_year}–{end_year} | {season})</div>", unsafe_allow_html=True)

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=p_res["annual_df"]["Year"], y=p_res["annual_df"][var_code], mode="lines+markers",
                                 name=f"{primary_label}", line=dict(color="#0284C7", width=2.5), marker=dict(size=5, color="#0284C7")))
        fig.add_trace(go.Scatter(x=p_res["annual_df"]["Year"], y=p_res["regression_line"], mode="lines",
                                 name=f"{primary_label} Trend ({p_res['slope_per_decade']:+.2f} {unit}/dec)", line=dict(color="#DC2626", dash="dash", width=2)))

        if comp_label != "None" and comp_label != primary_label:
            c_df = pd.read_csv(os.path.join("data", f"{LOC_MAP[comp_label]}.csv"))
            c_res = analyze_trend(c_df, var_code, start_year, end_year, season)
            fig.add_trace(go.Scatter(x=c_res["annual_df"]["Year"], y=c_res["annual_df"][var_code], mode="lines+markers",
                                     name=f"{comp_label}", line=dict(color="#64748B", width=2), marker=dict(size=5, color="#64748B")))
            fig.add_trace(go.Scatter(x=c_res["annual_df"]["Year"], y=c_res["regression_line"], mode="lines",
                                     name=f"{comp_label} Trend ({c_res['slope_per_decade']:+.2f} {unit}/dec)", line=dict(color="#F59E0B", dash="dash", width=2)))

        fig.update_layout(template="plotly_white", height=380, margin=dict(t=20, b=30, l=40, r=20),
                          paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", font=dict(color="#0F172A"),
                          xaxis=dict(title="Year", tickmode="linear", dtick=5, gridcolor="#E2E8F0", linecolor="#CBD5E1"),
                          yaxis=dict(title=f"{var_label} ({unit})", gridcolor="#E2E8F0", linecolor="#CBD5E1"), hovermode="x unified",
                          legend=dict(orientation="h", yanchor="bottom", y=1.08, xanchor="right", x=1, font=dict(size=11)))
        st.plotly_chart(fig, use_container_width=True)

        # Statistical Diagnostics Bar (4 HTML/CSS Mini-Cards)
        b_bg, b_txt, b_lbl = ("#DCFCE7", "#166534", "SIGNIFICANT") if p_res["is_significant"] else ("#FEF3C7", "#92400E", "NOISE")
        p_val_str = f"{p_res['linear_p_value']:.2e}" if p_res['linear_p_value'] < 0.001 else f"{p_res['linear_p_value']:.4f}"
        mk_p_str = f"{p_res['mk_p_value']:.2e}" if p_res['mk_p_value'] < 0.001 else f"{p_res['mk_p_value']:.4f}"
        ci_lo, ci_hi = p_res["ci_95_bounds"]

        st.markdown(f"""
        <div style="display:grid; grid-template-columns:repeat(4, 1fr); gap:10px; margin:8px 0 10px 0;">
            <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:8px; padding:8px 10px;">
                <div style="font-size:10px; font-weight:700; color:#64748B; text-transform:uppercase;">Decadal Rate</div>
                <div style="font-size:14px; font-weight:700; color:#0F172A; margin-top:2px;">{p_res['slope_per_decade']:+.3f} {unit}/dec</div>
            </div>
            <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:8px; padding:8px 10px;">
                <div style="font-size:10px; font-weight:700; color:#64748B; text-transform:uppercase;">95% Conf. Interval</div>
                <div style="font-size:13px; font-weight:600; color:#0F172A; margin-top:3px;">[{ci_lo:+.3f}, {ci_hi:+.3f}]</div>
            </div>
            <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:8px; padding:8px 10px;">
                <div style="font-size:10px; font-weight:700; color:#64748B; text-transform:uppercase;">Linear p-value</div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:2px;">
                    <span style="font-size:13px; font-weight:600; color:#0F172A;">{p_val_str}</span>
                    <span style="background:{b_bg}; color:{b_txt}; font-size:9px; font-weight:700; padding:2px 5px; border-radius:4px;">{b_lbl}</span>
                </div>
            </div>
            <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:8px; padding:8px 10px;">
                <div style="font-size:10px; font-weight:700; color:#64748B; text-transform:uppercase;">Mann-Kendall Test</div>
                <div style="font-size:13px; font-weight:700; color:#0F172A; margin-top:2px;">{p_res['mk_trend'].capitalize()}</div>
                <div style="font-size:10px; color:#64748B;">p = {mk_p_str}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Diagnostic Synthesis Box (2 sentences)
        span_yrs = max(1, int(p_res["annual_df"]["Year"].max()) - int(p_res["annual_df"]["Year"].min()))
        net_shift = p_res["slope"] * span_yrs
        direction = "increase" if p_res["slope"] > 0 else "decrease"
        if p_res["is_significant"]:
            s_bg, s_bd, s_tx = "#F0FDF4", "#BBF7D0", "#166534"
            synth_msg = (
                f"Between {start_year} and {end_year}, {primary_label} recorded a statistically confirmed {direction} of "
                f"{abs(net_shift):.2f} {unit} ({p_res['slope_per_decade']:+.3f} {unit}/decade). "
                f"With both linear regression and Mann-Kendall tests yielding p < 0.05, this demonstrates an authentic "
                f"long-term climate shift rather than natural weather variability."
            )
        else:
            s_bg, s_bd, s_tx = "#FFFBEB", "#FDE68A", "#92400E"
            synth_msg = (
                f"Between {start_year} and {end_year}, {primary_label} exhibited an observed net shift of "
                f"{net_shift:+.2f} {unit} ({p_res['slope_per_decade']:+.3f} {unit}/decade). "
                f"Because the linear p-value ({p_val_str}) and Mann-Kendall p-value ({mk_p_str}) remain above 0.05, "
                f"this signal is statistically indistinguishable from random meteorological noise."
            )

        st.markdown(f"""
        <div style="background:{s_bg}; border:1px solid {s_bd}; border-radius:8px; padding:10px 14px; font-size:12px; color:{s_tx}; line-height:1.45;">
            <strong>Diagnostic Synthesis:</strong> {synth_msg}
        </div>
        """, unsafe_allow_html=True)

# Right Column: UAE Regional Leaderboard Card
with col_lead:
    with st.container(border=True):
        st.markdown("<div style='font-size:16px; font-weight:700; color:#0F172A;'>Regional Leaderboard</div>"
                    "<div style='font-size:12px; color:#64748B; margin-bottom:12px;'>Ranked by decadal change magnitude</div>", unsafe_allow_html=True)

        ranks = []
        for city_name, city_file in LOC_MAP.items():
            df_city = pd.read_csv(os.path.join("data", f"{city_file}.csv"))
            r_city = analyze_trend(df_city, var_code, start_year, end_year, season)
            ranks.append({"city": city_name, "rate": r_city["slope_per_decade"], "abs": abs(r_city["slope_per_decade"]), "sig": r_city["is_significant"]})
        ranks.sort(key=lambda x: x["abs"], reverse=True)

        for i, item in enumerate(ranks, 1):
            rate_val = item["rate"]
            r_col = "#DC2626" if rate_val > 0 else "#0284C7"
            sig_html = "<span style='color:#16A34A; font-weight:600;'>Significant (p < 0.05)</span>" if item["sig"] else "<span style='color:#64748B;'>Not Significant</span>"
            is_cur = (item["city"] == primary_label)
            bg, bd = ("#F0F9FF", "1.5px solid #0284C7") if is_cur else ("#FFFFFF", "1px solid #E2E8F0")

            st.markdown(f"""
            <div style="border:{bd}; border-radius:8px; padding:10px 12px; background:{bg}; margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-size:13px; font-weight:700; color:#0F172A;">{i}. {item['city']}</span>
                    <span style="font-size:13px; font-weight:700; color:{r_col};">{rate_val:+.3f} {unit}/dec</span>
                </div>
                <div style="font-size:11px; margin-top:3px;">{sig_html}</div>
            </div>
            """, unsafe_allow_html=True)
