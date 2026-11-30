"""Calcul des KPIs hydrologiques à partir des observations mensuelles.

Définitions (seuils calculés par station sur tout l'historique disponible) :
- mois de crue      : débit max instantané du mois (QIXM) > 95e centile de la station
- mois de sécheresse : débit moyen du mois (QmM) < 10e centile de la station
- écart à la normale : QmM vs médiane historique de la station pour ce mois calendaire
  (médiane plutôt que moyenne : les débits sont asymétriques, la moyenne est tirée par les crues)
- coefficient de Pardé : QmM / moyenne de l'année (années complètes uniquement)
"""
import numpy as np
import pandas as pd
import streamlit as st

from scripts.data_loaders import load_observations_mensuelles, load_previsions, load_stations
from scripts.referentiels import TOUTES_REGIONS


@st.cache_data
def observations_enrichies():
    """Ajoute aux observations les indicateurs mensuels (indépendants des filtres)."""
    obs = load_observations_mensuelles()
    par_station = obs.groupby(["grandeur", "code_station"])["valeur"]

    obs["crue"] = (obs["grandeur"] == "QIXM") & (obs["valeur"] > par_station.transform(lambda s: s.quantile(0.95)))
    obs["secheresse"] = (obs["grandeur"] == "QmM") & (obs["valeur"] < par_station.transform(lambda s: s.quantile(0.10)))

    normale = obs.groupby(["grandeur", "code_station", "month"])["valeur"].transform("median")
    obs["ecart_pct"] = ((obs["valeur"] / normale - 1) * 100).replace([np.inf, -np.inf], np.nan)

    annee = obs.groupby(["grandeur", "code_station", "year"])["valeur"]
    obs["parde"] = (obs["valeur"] / annee.transform("mean")).where(annee.transform("size") == 12)

    # Épisodes de sécheresse : suites de mois consécutifs en sécheresse
    qmm = obs[obs["grandeur"] == "QmM"].sort_values(["code_station", "date"])
    num_mois = qmm["year"] * 12 + qmm["month"]
    rupture = (
        qmm["secheresse"].ne(qmm.groupby("code_station")["secheresse"].shift())
        | num_mois.groupby(qmm["code_station"]).diff().ne(1)
    )
    obs["episode"] = rupture.cumsum().reindex(obs.index)
    return obs


def _filtrer(obs, annees, mois):
    return obs[obs["year"].between(*annees) & obs["month"].isin(mois)]


@st.cache_data
def kpis_par_station(annees: tuple, mois: tuple) -> pd.DataFrame:
    obs = _filtrer(observations_enrichies(), annees, mois)
    qix = obs[obs["grandeur"] == "QIXM"].groupby("code_station")
    qmm = obs[obs["grandeur"] == "QmM"]
    hix = obs[obs["grandeur"] == "HIXM"].groupby("code_station")

    episodes = qmm[qmm["secheresse"]].groupby(["code_station", "episode"]).size()

    kpis = pd.concat({
        "freq_crue_pct": qix["crue"].mean() * 100,
        "freq_secheresse_pct": qmm.groupby("code_station")["secheresse"].mean() * 100,
        "duree_secheresse_mois": episodes.groupby("code_station").mean(),
        "ecart_median_pct": qmm.groupby("code_station")["ecart_pct"].median(),
        "imprevisibilite_pct": qmm.groupby("code_station")["ecart_pct"].std(),
        "pic_debit_m3s": qix["valeur"].max(),
        "pic_hauteur_m": hix["valeur"].max(),
        "amplitude_parde": qmm.groupby(["code_station", "month"])["parde"].mean()
                              .groupby("code_station").agg(lambda s: s.max() - s.min()),
    }, axis=1)
    return kpis.round(2)


@st.cache_data
def series_region(annees: tuple, region: str):
    """Séries pour les graphiques (toute l'année, filtrées par région si besoin)."""
    obs = _filtrer(observations_enrichies(), annees, range(1, 13))
    if region != TOUTES_REGIONS:
        obs = obs[obs["region"] == region]
    qix = obs[obs["grandeur"] == "QIXM"]
    qmm = obs[obs["grandeur"] == "QmM"]

    saisonnalite = pd.concat({
        "Flood": qix.groupby("month")["crue"].mean() * 100,
        "Drought": qmm.groupby("month")["secheresse"].mean() * 100,
    }, axis=1).round(1)
    anomalie = qmm.groupby("year")["ecart_pct"].median().round(1)
    parde = qmm.groupby("month")["parde"].mean().round(2)
    return saisonnalite, anomalie, parde


@st.cache_data
def previsions_enrichies():
    p = load_previsions()
    p["ecart_pct"] = (p["prevision"] / p["normale"] - 1) * 100
    p["parde"] = p["prevision"] / p.groupby(["grandeur", "code_station", "year"])["prevision"].transform("mean")
    return p


@st.cache_data
def kpis_previsions(mois: tuple) -> pd.DataFrame:
    """Mêmes KPIs que kpis_par_station, mais sur les prévisions 2027-2031.

    Les fréquences sont des fréquences attendues : moyenne des probabilités mensuelles
    de dépasser le seuil historique de la station.
    """
    p = previsions_enrichies()
    p = p[p["month"].isin(mois)]
    qix = p[p["grandeur"] == "QIXM"].groupby("code_station")
    qmm = p[p["grandeur"] == "QmM"]

    kpis = pd.concat({
        "freq_crue_pct": qix["proba_extreme"].mean() * 100,
        "freq_secheresse_pct": qmm.groupby("code_station")["proba_extreme"].mean() * 100,
        "ecart_median_pct": qmm.groupby("code_station")["ecart_pct"].median(),
        "pic_debit_m3s": qix["haute"].max(),
        "amplitude_parde": qmm.groupby(["code_station", "month"])["parde"].mean()
                              .groupby("code_station").agg(lambda s: s.max() - s.min()),
        "erreur_backtest_pct": qmm.groupby("code_station")["erreur_backtest_pct"].first(),
    }, axis=1)
    return kpis.round(2)


@st.cache_data
def series_previsions(region: str):
    p = previsions_enrichies()
    if region != TOUTES_REGIONS:
        p = p[p["region"] == region]
    qix = p[p["grandeur"] == "QIXM"]
    qmm = p[p["grandeur"] == "QmM"]
    saisonnalite = pd.concat({
        "Flood": qix.groupby("month")["proba_extreme"].mean() * 100,
        "Drought": qmm.groupby("month")["proba_extreme"].mean() * 100,
    }, axis=1).round(1)
    anomalie = qmm.groupby("year")["ecart_pct"].median().round(1)
    return saisonnalite, anomalie


@st.cache_data
def serie_departement(code_dep: str, grandeur: str, depuis: int = 2015):
    """Débit d'un département en % de la normale (médiane sur ses stations prévues).

    On ne somme pas les débits (des rivières de tailles très différentes) : chaque
    station est rapportée à sa normale du mois, puis on prend la médiane.
    """
    departement = load_stations().set_index("cdentite")["code_dep"]
    p = previsions_enrichies()
    p = p[(p["grandeur"] == grandeur) & (p["code_station"].map(departement) == code_dep)]
    codes = p["code_station"].unique()

    obs = observations_enrichies()
    obs = obs[(obs["grandeur"] == grandeur) & (obs["year"] >= depuis) & obs["code_station"].isin(codes)]
    observe = 100 + obs.groupby("date")["ecart_pct"].median()

    prevu = pd.DataFrame({
        "prevision": p["prevision"] / p["normale"] * 100,
        "basse": p["basse"] / p["normale"] * 100,
        "haute": p["haute"] / p["normale"] * 100,
        "date": p["date"],
    }).groupby("date").median()
    return observe, prevu, len(codes)
