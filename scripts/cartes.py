from scripts.imports import *

from scripts.referentiels import LIBELLES_KPI, TERRITOIRES


def carte_kpi(data, colonne, palette, hover, center, zoom, height, marker_size):
    data = data.dropna(subset=[colonne])
    # Échelle de couleur bornée aux centiles 5-95 pour que quelques extrêmes n'écrasent pas tout
    bornes = tuple(data[colonne].quantile([0.05, 0.95])) if len(data) > 1 else None
    fig = px.scatter_map(
        data,
        lat="lat",
        lon="lon",
        color=colonne,
        color_continuous_scale=palette,
        color_continuous_midpoint=0 if "ecart" in colonne else None,
        range_color=bornes,
        hover_name="lbstationhydro",
        hover_data={**{c: True for c in hover}, "lat": False, "lon": False},
        labels=LIBELLES_KPI,
        zoom=zoom,
        center=center,
        height=height,
        map_style="carto-positron",
    )
    fig.update_traces(marker=dict(size=marker_size, opacity=0.85))
    fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, coloraxis_colorbar_title_text="")
    return fig


def cartes_metropole_outremer(stations_kpi, colonne, palette, hover, titre, key):
    """Affiche la carte métropole puis la carte d'un territoire d'outre-mer au choix."""
    est_dom = stations_kpi["code_dep"].str.startswith("97")

    st.subheader(f"{titre} · Mainland France")
    st.plotly_chart(
        carte_kpi(stations_kpi[~est_dom], colonne, palette, hover, {"lat": 46.5, "lon": 2.5}, 4.8, 550, 7),
        width="stretch",
    )

    st.subheader(f"{titre} · Overseas")
    territoire = st.segmented_control(
        "Territory", list(TERRITOIRES), default="Guadeloupe", key=key
    ) or "Guadeloupe"
    conf = TERRITOIRES[territoire]
    stations_dom = stations_kpi[stations_kpi["code_dep"] == conf["code"]]
    if stations_dom[colonne].notna().any():
        st.plotly_chart(
            carte_kpi(stations_dom, colonne, palette, hover, conf["center"], conf["zoom"], 500, 10),
            width="stretch",
        )
    else:
        st.info(f"No station with data in {territoire} for these filters.")
