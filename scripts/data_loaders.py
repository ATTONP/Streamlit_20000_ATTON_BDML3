from scripts.imports import *
from scripts.referentiels import AUTRE, DEPT_TO_REGION

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

@st.cache_data
def load_stations_actives():
    return pd.read_parquet(DATA_DIR / "stations_actives.parquet")

@st.cache_data
def load_observations():
    return pd.read_parquet(DATA_DIR / "hydrometrie_observations_clean.parquet")

@st.cache_data
def load_stations():
    """Toutes les stations (actives + fermées), formats alignés sur les observations."""
    stations = pd.read_csv(
        DATA_DIR / "stations.csv",
        dtype={
            "cdentite": "string",        # = code_station
            "lbstationhydro": "string",
            "typestation": "string",
            "cdcommune": "string",       # garde les zéros initiaux et 2A/2B
            "lon": "float64",
            "lat": "float64",
        },
        parse_dates=["dtmiseservice", "dtfermeture"],
    )
    stations["statut"] = stations["dtfermeture"].isna().map({True: "Active", False: "Inactive"})

    # Département : 3 caractères en outre-mer (971...), 2 sinon (dont 2A/2B)
    dom = stations["cdcommune"].str.startswith("97")
    stations["code_dep"] = stations["cdcommune"].str[:2].where(~dom, stations["cdcommune"].str[:3])
    stations["region"] = stations["code_dep"].map(DEPT_TO_REGION).fillna(AUTRE)
    return stations


@st.cache_data
def load_observations_mensuelles():
    """Observations mensuelles fiables (QIXM, QmM, HIXM), en m3/s et en m.

    On garde les grandeurs mensuelles car elles couvrent ~800 stations, contre ~40
    pour les journalières dans l'échantillon. On écarte les données brutes ou
    non « Bonne », qui contiennent des valeurs aberrantes.
    """
    obs = pd.read_parquet(
        DATA_DIR / "hydrometrie_observations_clean.parquet",
        columns=["code_station", "date_obs_elab", "resultat_obs_elab", "grandeur_hydro_elab",
                 "libelle_statut", "libelle_qualification"],
        filters=[("grandeur_hydro_elab", "in", ["QIXM", "QmM", "HIXM"])],
    )
    obs = obs[(obs["libelle_qualification"] == "Bonne") & (obs["libelle_statut"] != "Donnée brute")]

    date = pd.to_datetime(obs["date_obs_elab"])
    region = load_stations().set_index("cdentite")["region"]
    return pd.DataFrame({
        "code_station": obs["code_station"],
        "grandeur": obs["grandeur_hydro_elab"],
        "date": date,
        "year": date.dt.year,
        "month": date.dt.month,
        "valeur": obs["resultat_obs_elab"] / 1000,  # l/s -> m3/s, mm -> m
        "region": obs["code_station"].map(region).fillna(AUTRE),
    })


@st.cache_data
def load_previsions():
    """Prévisions Prophet 2027-2031 (créées par scripts/predictions_prophet.py), ou None."""
    fichier = DATA_DIR / "predictions_mensuelles.parquet"
    if not fichier.exists():
        return None
    previsions = pd.read_parquet(fichier)
    previsions["year"] = previsions["date"].dt.year
    previsions["month"] = previsions["date"].dt.month
    region = load_stations().set_index("cdentite")["region"]
    previsions["region"] = previsions["code_station"].map(region).fillna(AUTRE)
    return previsions


@st.cache_data
def resume_observations():
    """Chiffres clés du fichier d'observations nettoyé (calculés, pas écrits à la main)."""
    return duckdb.sql(f"""
        SELECT
            COUNT(*)                                          AS observations,
            COUNT(DISTINCT code_station)                      AS stations,
            COUNT(DISTINCT grandeur_hydro_elab)               AS grandeurs,
            COUNT(DISTINCT year(date_obs_elab))               AS annees,
            COUNT(DISTINCT strftime(date_obs_elab, '%Y-%m'))  AS mois,
            MIN(date_obs_elab)                                AS debut,
            MAX(date_obs_elab)                                AS fin
        FROM '{DATA_DIR / "hydrometrie_observations_clean.parquet"}'
    """).df().iloc[0]
