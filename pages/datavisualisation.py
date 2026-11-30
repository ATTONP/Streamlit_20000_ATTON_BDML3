from scripts.imports import *
from scripts.data_loaders import load_observations_mensuelles, load_stations, resume_observations
from scripts.kpis import kpis_par_station, series_region
from scripts.cartes import cartes_metropole_outremer
from scripts.referentiels import AUTRE, MOIS_NOMS, SAISONS, TOUTES_REGIONS

st.write("""
### Objectives of this analysis
This page looks back at past river flows in France to understand where and when water has been
a problem. It answers four questions: which regions have faced the most floods and droughts,
at what time of year these extremes happen, how far flows drift from their usual level from one
year to the next, and how marked the seasonal cycle of each river is. Use the filters in the
sidebar to compare periods, seasons and regions.

### About the dataset
""")

resume = resume_observations()
stations = load_stations()
nb_mensuelles = len(load_observations_mensuelles())
st.table({
    "What?": [
        "Observations (all measurement types)",
        "Reliable monthly observations used on this page",
        "Stations with observations",
        "Stations in the national network",
        "Measurement types",
        "Years covered",
        "Months covered",
        "Period covered",
    ],
    "How many?": [
        f"{resume['observations']:,}",
        f"{nb_mensuelles:,}",
        f"{resume['stations']:,}",
        f"{len(stations):,}",
        f"{resume['grandeurs']}",
        f"{resume['annees']}",
        f"{resume['mois']:,}",
        f"{resume['debut']:%b %Y} – {resume['fin']:%b %Y}",
    ],
})
st.caption(
    "Reliable monthly observations: monthly mean flow, monthly max flow and monthly max water level, "
    "keeping only values validated or pre-validated and qualified as good."
)

st.divider()

# Filters

st.sidebar.header("Analysis filters")
annees = st.sidebar.slider("Historical period", 1900, 2026, (1990, 2026))
saison = st.sidebar.selectbox("Season", list(SAISONS))
statuts = st.sidebar.pills(
    "Station status", ["Active", "Inactive"], selection_mode="multi", default=["Active", "Inactive"]
)

INDICATEURS = {
    "Flood frequency (% of months)": ("freq_crue_pct", "Blues"),
    "Drought frequency (% of months)": ("freq_secheresse_pct", "YlOrBr"),
    "Average drought duration (months)": ("duree_secheresse_mois", "OrRd"),
    "Median deviation from normal (%)": ("ecart_median_pct", "RdBu"),
    "Unpredictability (std. dev. of deviation, %)": ("imprevisibilite_pct", "Purples"),
    "Peak flow (m³/s)": ("pic_debit_m3s", "Viridis"),
    "Seasonal amplitude (Pardé)": ("amplitude_parde", "Plasma"),
}
indicateur = st.sidebar.selectbox("Indicator shown on the map", list(INDICATEURS))
colonne, palette = INDICATEURS[indicateur]

# Stations ayant des données sur la période / saison choisies
stations_kpi = stations.join(kpis_par_station(annees, SAISONS[saison]), on="cdentite", how="inner")

# Seules les régions présentes dans les données sont proposées
region = st.sidebar.selectbox(
    "Region", [TOUTES_REGIONS] + sorted(stations_kpi["region"].unique())
)
stations_kpi = stations_kpi[stations_kpi["statut"].isin(statuts or [])]
if region != TOUTES_REGIONS:
    stations_kpi = stations_kpi[stations_kpi["region"] == region]

if stations_kpi.empty:
    st.info("No station with data for these filters.")
    st.stop()

# ==============================================================================
# Indicateurs clés
# ==============================================================================
st.subheader(f"Key indicators ({annees[0]}–{annees[1]} · {saison})")
st.caption(
    "Thresholds are calculated per station over its whole history: a month is a flood month if its "
    "maximum flow exceeds the station's 95th percentile, and a drought month if its mean flow is below "
    "the 10th percentile. Over the whole history these frequencies are therefore ~5% and ~10%: they are "
    "meaningful when comparing periods or seasons."
)
n = len(stations_kpi)
indicateurs_cles = [
    ("Flood frequency", f"{stations_kpi['freq_crue_pct'].mean():.1f}%",
     f"Average share of months in flood across the {n} stations: the month's maximum flow was "
     "above the station's 95th percentile."),
    ("Drought frequency", f"{stations_kpi['freq_secheresse_pct'].mean():.1f}%",
     "Average share of months in drought: the month's mean flow was below the station's "
     "10th percentile."),
    ("Drought duration (months)", f"{stations_kpi['duree_secheresse_mois'].mean():.1f}",
     "Average length of a drought episode, i.e. a run of consecutive drought months at a station."),
    ("Maximum peak flow (m³/s)", f"{stations_kpi['pic_debit_m3s'].max():,.0f}",
     "Highest monthly maximum flow recorded at any of the stations over the selected period "
     "and season."),
]
for label, valeur, explication in indicateurs_cles:
    gauche, droite = st.columns([2, 3], vertical_alignment="center")
    gauche.metric(label, valeur, border=True)
    droite.write(explication)

st.divider()


# Maps
cartes_metropole_outremer(
    stations_kpi, colonne, palette,
    hover=["region", "statut", "freq_crue_pct", "freq_secheresse_pct", "duree_secheresse_mois",
           "ecart_median_pct", "pic_debit_m3s", "pic_hauteur_m"],
    titre=indicateur, key="territoire_kpi",
)

st.divider()

# Charts and tables
st.header("Detailed analysis")
saisonnalite, anomalie, parde = series_region(annees, region)

st.subheader("Most exposed regions")
classement = (
    stations_kpi[stations_kpi["region"] != AUTRE]
    .groupby("region")[["freq_crue_pct", "freq_secheresse_pct"]]
    .median()
    .rename(columns={"freq_crue_pct": "Flood", "freq_secheresse_pct": "Drought"})
    .sort_values("Flood")
)
fig = px.bar(classement, orientation="h", barmode="group",
             labels={"value": "% of months", "region": "", "variable": ""})
st.plotly_chart(fig, width="stretch")
st.caption(
    "Median, across each region's stations, of the share of months in flood or drought over "
    "the selected period and season. A long bar means extremes are frequent there."
)

st.subheader("Seasonality of extremes")
fig = px.line(saisonnalite.rename(index=MOIS_NOMS), markers=True,
              labels={"value": "% of months", "month": "Month", "variable": ""})
st.plotly_chart(fig, width="stretch")
st.caption(
    "For each calendar month, share of station-months in flood (max flow above the station's "
    "95th percentile) or drought (mean flow below its 10th percentile), over the selected period."
)

st.subheader("Deviation from normal over time")
fig = px.bar(
    anomalie,
    color=np.where(anomalie >= 0, "Surplus", "Deficit"),
    color_discrete_map={"Surplus": "steelblue", "Deficit": "darkorange"},
    labels={"value": "Median deviation (%)", "year": "Year", "color": ""},
)
fig.update_layout(showlegend=True)
st.plotly_chart(fig, width="stretch")
st.caption(
    "For each year, median across stations of how far the monthly mean flow is from the "
    "station's usual level for that month (its historical median)."
)

st.subheader("Hydrological regime (Pardé)")
fig = px.bar(parde.rename(index=MOIS_NOMS), labels={"value": "Monthly / annual flow", "month": "Month"})
fig.add_hline(y=1.0, line_dash="dash", line_color="red", annotation_text="Annual mean")
fig.update_layout(showlegend=False)
st.plotly_chart(fig, width="stretch")
st.caption(
    "Pardé coefficient: each month's mean flow divided by that year's annual mean, averaged over "
    "stations and complete years. Above 1, the month is wetter than the year's average."
)
