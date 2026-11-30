from scripts.imports import *
from scripts.data_loaders import load_stations, load_observations

stations = load_stations()

COULEURS_STATUT = {"Active": "steelblue", "Inactive": "red"}

st.write("""
# Too much water or not enough water ? 
### We will explore the water level data from the French government open data platform to understand the water level variations in France and its overseas territories.
""")

"""The objective of this analysis is to explore the past water levels among French regions over time, and try to predict the possible future water levels during the year, hence possible floods or droughts. 
The data is collected from the [Hubeau API](https://hubeau.eaufrance.fr/), which provides access to hydrometric observations in France. The dataset contains information about water levels, flow rates, and other hydrological parameters measured at various stations across the country."""

st.write(""" 
#### Whether you are looking forward to investing in real estate and want to know the flood risk in different regions, you are an administrator or simply interested in the evolution of water levels in mainland France or in the overseas territories, this analysis will provide you with insights into the hydrological patterns and trends in these regions !""")

st.divider()


st.write("""
### Below is the map of the stations where water level data is collected. 
The color of the dots indicates whether the station is active (blue) or inactive (red). 
You can zoom in and out of the map to explore different regions.
""")


"""
### Station types
[(Sandre nomenclature 531)](https://www.sandre.eaufrance.fr/?urn=urn:sandre:donnees:531::::::referentiel:3.1:html)

| Code | Name | How it works and what it measures |
|---|---|---|
| STD | Standard station | Water level + flow. Measures the water level continuously and derives the flow from a stage-discharge relationship (rating curve). |
| H | Water level only | Water level only. Measures the level of the water surface (often for flood monitoring or lakes), with no rating curve. |
| DEB | Flow-measuring station | Direct flow. Measures the flow directly (e.g. electromagnetic or ultrasonic flowmeter, or calibrated weir) without a standard rating curve. |
| LIMNIMERE | Parent slope station | Flow from slope difference. Station on a river influenced by the tide or a downstream dam, where the flow is calculated with an associated child station (Boyer method). |
| HC | Calculated level station | Reconstructed water level. The level is not measured on site but calculated from other data. |
| FICTIVE | Virtual station | No physical measurement. A point with no field instruments, used only to attach forecasts or numerical model simulations. |

Note: older codes such as LIMNI or LIMNIFILLE have been frozen or replaced by H and STD in recent versions of the nomenclature."""

repartition = (
    pd.crosstab(stations["typestation"], stations["statut"])
    .reindex(columns=["Active", "Inactive"], fill_value=0)
)
repartition["Total"] = repartition.sum(axis=1)
repartition["Share (%)"] = (repartition["Total"] / repartition["Total"].sum() * 100).round(1)
repartition = repartition.sort_values("Total", ascending=False)
repartition.index.name = "Station type"
repartition.columns.name = None

st.table(repartition)

types_dispo = sorted(stations["typestation"].unique())

with st.container(border=True):
    typestation = st.pills(
        "Station type",
        types_dispo,
        selection_mode="multi",
        default=types_dispo,
    )

if not typestation:
    st.info("Select at least one station type to display the maps.")
    st.stop()

stations_filtrees = stations[stations["typestation"].isin(typestation)]


# 1. Séparation des stations : métropole vs outre-mer (via le code commune INSEE)
code_dep = stations_filtrees["cdcommune"].str[:3]
stations_metropole = stations_filtrees[~code_dep.str.startswith("97")]

TERRITOIRES = {
    "Guadeloupe": {"code": "971", "center": {"lat": 16.20, "lon": -61.55}, "zoom": 8.8},
    "Martinique": {"code": "972", "center": {"lat": 14.65, "lon": -61.02}, "zoom": 9.3},
    "French Guiana": {"code": "973", "center": {"lat": 4.00,  "lon": -53.10}, "zoom": 6.2},
    "Réunion":    {"code": "974", "center": {"lat": -21.12, "lon": 55.50}, "zoom": 9.0},
    "Mayotte":    {"code": "976", "center": {"lat": -12.82, "lon": 45.15}, "zoom": 10.2},
}


def carte_stations(data, center, zoom, height, marker_size):
    fig = px.scatter_map(
        data,
        lat="lat",
        lon="lon",
        hover_name="lbstationhydro",
        hover_data=["cdcommune", "typestation", "dtmiseservice", "dtfermeture"],
        labels={"cdcommune": "Municipality code", "typestation": "Station type",
                "dtmiseservice": "Opened", "dtfermeture": "Closed", "statut": "Status"},
        color="statut",
        color_discrete_map=COULEURS_STATUT,
        category_orders={"statut": ["Inactive", "Active"]},  # actives dessinées au-dessus
        zoom=zoom,
        center=center,
        height=height,
        map_style="carto-positron",
    )
    fig.update_traces(marker=dict(size=marker_size, opacity=0.8))
    fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, legend_title_text="Status")
    return fig


def resume_statut(data):
    n = data["statut"].value_counts()
    return f"{n.get('Active', 0)} active · {n.get('Inactive', 0)} inactive"


# --- 2. Carte France Métropolitaine ---
st.subheader("Stations in mainland France")
st.caption(resume_statut(stations_metropole))
st.plotly_chart(
    carte_stations(stations_metropole, {"lat": 46.5, "lon": 2.5}, 4.8, 550, 7),
    width="stretch",
)

# --- 3. Outre-mer : un territoire à la fois ---
st.subheader("Overseas stations")

territoire = st.segmented_control(
    "Territory",
    list(TERRITOIRES),
    default="Guadeloupe",
    key="territoire",
) or "Guadeloupe"

conf = TERRITOIRES[territoire]
stations_dom = stations_filtrees[code_dep == conf["code"]]

st.caption(resume_statut(stations_dom))
st.plotly_chart(
    carte_stations(stations_dom, conf["center"], conf["zoom"], 500, 10),
    width="stretch",
)
