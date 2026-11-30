from scripts.imports import *
from scripts.cartes import cartes_metropole_outremer
from scripts.data_loaders import load_previsions, load_stations
from scripts.kpis import kpis_par_station, kpis_previsions, serie_departement, series_previsions, series_region
from scripts.referentiels import MOIS_NOMS, SAISONS, TOUTES_REGIONS

st.write("""
### Predictions for the next 5 years (2027–2031)
Monthly forecasts per station with [Prophet](https://pypi.org/project/prophet/) (yearly seasonality), compared with 2000–2026.
""")

previsions = load_previsions()
if previsions is None:
    st.info(
        "The forecasts have not been calculated yet. From the project root, run:\n\n"
        "`python -m scripts.predictions_prophet`",
        title="Missing forecasts",
    )
    st.stop()

# ==============================================================================
# Fiabilité du modèle
# ==============================================================================
fiabilite = previsions.drop_duplicates(["grandeur", "code_station"]).groupby("grandeur")[
    ["erreur_backtest_pct", "erreur_reference_pct"]
].median()
st.warning(
    f"Tested on the last 5 known years, Prophet's median error on monthly mean flow is "
    f"{fiabilite.loc['QmM', 'erreur_backtest_pct']:.0f}%, versus "
    f"{fiabilite.loc['QmM', 'erreur_reference_pct']:.0f}% when simply forecasting the historical "
    "median of each month. At this horizon, monthly flow is mostly predicted by its normal "
    "seasonal pattern. The model therefore has no trend: it gives the expected seasonal pattern "
    "and the probability of extremes, not the effect of a changing climate.",
    title="Forecast reliability",
)

# ==============================================================================
# Filtres
# ==============================================================================
HISTORIQUE = (2000, 2026)
stations = load_stations()

st.sidebar.header("Forecast filters")
saison = st.sidebar.selectbox("Season", list(SAISONS), key="saison_prev")

INDICATEURS = {
    "Expected flood frequency (% of months)": ("freq_crue_pct", "Blues"),
    "Expected drought frequency (% of months)": ("freq_secheresse_pct", "YlOrBr"),
    "Median deviation from normal (%)": ("ecart_median_pct", "RdBu"),
    "Plausible peak flow (m³/s, 80% upper bound)": ("pic_debit_m3s", "Viridis"),
    "Seasonal amplitude (Pardé)": ("amplitude_parde", "Plasma"),
    "Model backtest error (%)": ("erreur_backtest_pct", "Greys"),
}
indicateur = st.sidebar.selectbox("Indicator shown on the map", list(INDICATEURS), key="indic_prev")
colonne, palette = INDICATEURS[indicateur]

mois = SAISONS[saison]
stations_kpi = stations.join(kpis_previsions(mois), on="cdentite", how="inner")

region = st.sidebar.selectbox(
    "Region", [TOUTES_REGIONS] + sorted(stations_kpi["region"].unique()), key="region_prev"
)
if region != TOUTES_REGIONS:
    stations_kpi = stations_kpi[stations_kpi["region"] == region]

if stations_kpi.empty:
    st.info("No forecast station for these filters.")
    st.stop()

# Historique 2000-2026 des mêmes stations, pour comparer
historique = kpis_par_station(HISTORIQUE, mois).reindex(stations_kpi["cdentite"])

# ==============================================================================
# Indicateurs clés : prévision vs historique
# ==============================================================================
st.subheader(f"Indicators 2027–2031 · {saison}")
st.caption(
    f"Arrows show the change versus {HISTORIQUE[0]}–{HISTORIQUE[1]} for the same {len(stations_kpi)} stations. "
    "An expected frequency is the average monthly probability of crossing the station's historical "
    "threshold (95th percentile for floods, 10th for droughts)."
)


def comparer(col, agg="mean"):
    prevu = getattr(stations_kpi[col], agg)()
    passe = getattr(historique[col], agg)()
    return prevu, prevu - passe


with st.container(horizontal=True):
    v, d = comparer("freq_crue_pct")
    st.metric("Flood frequency", f"{v:.1f} %", f"{d:+.1f} pt", delta_color="inverse", border=True)
    v, d = comparer("freq_secheresse_pct")
    st.metric("Drought frequency", f"{v:.1f} %", f"{d:+.1f} pt", delta_color="inverse", border=True)
    v, d = comparer("ecart_median_pct", "median")
    st.metric("Deviation from normal", f"{v:+.1f} %", f"{d:+.1f} pt", border=True)
    v, d = comparer("amplitude_parde", "median")
    st.metric("Seasonal amplitude", f"{v:.2f}", f"{d:+.2f}", delta_color="off", border=True)

st.divider()

# ==============================================================================
# Cartes
# ==============================================================================
cartes_metropole_outremer(
    stations_kpi, colonne, palette,
    hover=["region", "freq_crue_pct", "freq_secheresse_pct", "ecart_median_pct",
           "pic_debit_m3s", "erreur_backtest_pct"],
    titre=indicateur, key="territoire_prev",
)

st.divider()

# ==============================================================================
# Graphiques
# ==============================================================================
st.header("Detailed analysis")
saison_prev, anomalie_prev = series_previsions(region)
saison_hist, _, _ = series_region(HISTORIQUE, region)

st.subheader("Seasonality of extremes")
comparaison = pd.concat({
    "Flood 2000–2026": saison_hist["Flood"], "Flood 2027–2031": saison_prev["Flood"],
    "Drought 2000–2026": saison_hist["Drought"], "Drought 2027–2031": saison_prev["Drought"],
}, axis=1).rename(index=MOIS_NOMS)
fig = px.line(comparaison, markers=True, labels={"value": "% of months", "month": "Month", "variable": ""},
              color_discrete_sequence=["#9ecae1", "steelblue", "#fdbe85", "darkorange"])
st.plotly_chart(fig, width="stretch")
st.caption(
    "For each calendar month: share of months in flood (max flow above the station's 95th "
    "percentile) or drought (mean flow below its 10th percentile). Past values are observed "
    "frequencies; forecast values are average probabilities from the model."
)

st.subheader("Deviation from normal by year")
fig = px.bar(
    anomalie_prev,
    color=np.where(anomalie_prev >= 0, "Surplus", "Deficit"),
    color_discrete_map={"Surplus": "steelblue", "Deficit": "darkorange"},
    labels={"value": "Median deviation (%)", "year": "Year", "color": ""},
)
st.plotly_chart(fig, width="stretch")
st.caption(
    "For each forecast year: median, across stations and months, of how far the forecast "
    "monthly mean flow is from the station's usual level for that month (its historical median)."
)

st.subheader("Department close-up")
departements = (
    stations_kpi[["code_dep", "region"]].drop_duplicates().sort_values("code_dep")
    .set_index("code_dep")["region"]
)
code_dep = st.selectbox(
    "Department", departements.index, format_func=lambda d: f"{d} · {departements[d]}"
)
grandeur = st.segmented_control(
    "Variable", ["QmM", "QIXM"],
    format_func={"QmM": "Mean flow", "QIXM": "Max flow"}.get,
    default="QmM", key="grandeur_prev",
) or "QmM"

observe, prevu, nb_stations = serie_departement(code_dep, grandeur)
if prevu.empty:
    st.info("No forecast for this variable in this department.")
else:
    fig = go.Figure([
        go.Scatter(x=prevu.index, y=prevu["haute"], line=dict(width=0), showlegend=False, hoverinfo="skip"),
        go.Scatter(x=prevu.index, y=prevu["basse"], line=dict(width=0), fill="tonexty",
                   fillcolor="rgba(70,130,180,0.2)", name="80% interval"),
        go.Scatter(x=observe.index, y=observe.values, name="Observed", line=dict(color="grey")),
        go.Scatter(x=prevu.index, y=prevu["prevision"], name="Forecast", line=dict(color="steelblue")),
    ])
    fig.add_hline(y=100, line_dash="dash", line_color="red")
    fig.update_layout(yaxis_title="% of normal", margin={"t": 10}, legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")
    st.caption(
        f"Median over the department's {nb_stations} forecast stations of each month's flow as a "
        "percentage of the station's normal for that month (100% = usual level). Flows are not "
        "added up, because rivers of very different sizes would hide each other."
    )
