from imports import *

stations = pd.read_csv("data/stations.csv")

# Afficher les premières lignes
st.dataframe(stations.head())
print("Nombre de stations :", len(stations))

msno.matrix(stations)
plt.show()

stations_active = stations[stations["dtfermeture"].isna()]

stations_active = stations_active.drop(columns=["dtfermeture"])

st.dataframe(stations_active.head())
print("Nombre de stations actives :", len(stations_active))

status_station = stations_active["typestation"].value_counts()

Deps = stations_active["cdcommune"].unique()

print("Nombre de départements :", len(Deps))
print("Liste des départements :", Deps)

msno.matrix(stations_active)
plt.show()

# Formats alignés sur hydrometrie_observations_clean.parquet
stations_active = stations_active.astype({
    "__id": "int64",
    "cdentite": "string",        # = code_station (VARCHAR)
    "lbstationhydro": "string",
    "typestation": "string",
    "cdcommune": "string",       # garde les zéros initiaux et 2A/2B
    "lon": "float64",            # = longitude (DOUBLE)
    "lat": "float64",            # = latitude (DOUBLE)
})
stations_active["dtmiseservice"] = pd.to_datetime(stations_active["dtmiseservice"])  # TIMESTAMP

stations_active.to_csv("data/stations_actives.csv", index=False)
stations_active.to_parquet("data/stations_actives.parquet", index=False)  # conserve les formats




