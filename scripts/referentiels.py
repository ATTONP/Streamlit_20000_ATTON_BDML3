"""Référentiels partagés entre les pages : régions, territoires, saisons, mois."""

# Région -> codes départements (inversé ci-dessous en DEPT_TO_REGION)
_REGIONS = {
    "Auvergne-Rhône-Alpes": "01 03 07 15 26 38 42 43 63 69 73 74",
    "Bourgogne-Franche-Comté": "21 25 39 58 70 71 89 90",
    "Bretagne": "22 29 35 56",
    "Centre-Val de Loire": "18 28 36 37 41 45",
    "Corse": "2A 2B",
    "Grand Est": "08 10 51 52 54 55 57 67 68 88",
    "Hauts-de-France": "02 59 60 62 80",
    "Île-de-France": "75 77 78 91 92 93 94 95",
    "Normandie": "14 27 50 61 76",
    "Nouvelle-Aquitaine": "16 17 19 23 24 33 40 47 64 79 86 87",
    "Occitanie": "09 11 12 30 31 32 34 46 48 65 66 81 82",
    "Pays de la Loire": "44 49 53 72 85",
    "Provence-Alpes-Côte d'Azur": "04 05 06 13 83 84",
    "Guadeloupe": "971",
    "Martinique": "972",
    "French Guiana": "973",
    "Réunion": "974",
    "Mayotte": "976",
}
DEPT_TO_REGION = {dep: region for region, deps in _REGIONS.items() for dep in deps.split()}

TERRITOIRES = {
    "Guadeloupe": {"code": "971", "center": {"lat": 16.20, "lon": -61.55}, "zoom": 8.8},
    "Martinique": {"code": "972", "center": {"lat": 14.65, "lon": -61.02}, "zoom": 9.3},
    "French Guiana": {"code": "973", "center": {"lat": 4.00,  "lon": -53.10}, "zoom": 6.2},
    "Réunion":    {"code": "974", "center": {"lat": -21.12, "lon": 55.50}, "zoom": 9.0},
    "Mayotte":    {"code": "976", "center": {"lat": -12.82, "lon": 45.15}, "zoom": 10.2},
}

SAISONS = {
    "All year": (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12),
    "Winter (Dec-Feb)": (12, 1, 2),
    "Spring (Mar-May)": (3, 4, 5),
    "Summer (Jun-Aug)": (6, 7, 8),
    "Autumn (Sep-Nov)": (9, 10, 11),
}

MOIS_NOMS = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}

TOUTES_REGIONS = "All regions"
AUTRE = "Other"

# Libellés anglais des colonnes KPI (infobulles des cartes)
LIBELLES_KPI = {
    "region": "Region",
    "statut": "Status",
    "freq_crue_pct": "Flood frequency (%)",
    "freq_secheresse_pct": "Drought frequency (%)",
    "duree_secheresse_mois": "Drought duration (months)",
    "ecart_median_pct": "Deviation from normal (%)",
    "imprevisibilite_pct": "Unpredictability (%)",
    "pic_debit_m3s": "Peak flow (m³/s)",
    "pic_hauteur_m": "Peak water level (m)",
    "amplitude_parde": "Seasonal amplitude (Pardé)",
    "erreur_backtest_pct": "Backtest error (%)",
}
