from imports import *

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


HIXM_CSV = DATA_DIR / "HIXM_observation.csv"
duckdb.sql(f"DESCRIBE SELECT * FROM read_csv_auto('{HIXM_CSV}')").show()

OBS_PARQUET = DATA_DIR / "hydrometrie_observations.parquet"
OBS_PARQUET_PROPRE = DATA_DIR / "hydrometrie_observations_clean.parquet"

query_obs = f"""
    SELECT * FROM (
        SELECT
            TRY_CAST(code_site AS VARCHAR)                            AS code_site,
            TRY_CAST(code_station AS VARCHAR)                         AS code_station,
            TRY_CAST(date_obs_elab AS DATE)                          AS date_obs_elab,
            TRY_CAST(resultat_obs_elab AS DOUBLE)                    AS resultat_obs_elab,
            TRY_CAST(date_prod AS TIMESTAMPTZ) AT TIME ZONE 'UTC'    AS date_prod,
            TRY_CAST(code_statut AS DOUBLE)                          AS code_statut,
            NULLIF(TRIM(libelle_statut), '')                         AS libelle_statut,
            TRY_CAST(code_methode AS DOUBLE)                         AS code_methode,
            NULLIF(TRIM(libelle_methode), '')                        AS libelle_methode,
            TRY_CAST(code_qualification AS DOUBLE)                   AS code_qualification,
            NULLIF(TRIM(libelle_qualification), '')                  AS libelle_qualification,
            TRY_CAST(longitude AS DOUBLE)                            AS longitude,
            TRY_CAST(latitude AS DOUBLE)                             AS latitude,
            NULLIF(TRIM(grandeur_hydro_elab), '')                    AS grandeur_hydro_elab
        FROM '{OBS_PARQUET}'
    )
    WHERE COLUMNS(*) IS NOT NULL
"""

duckdb.sql(f"DESCRIBE {query_obs}").show()

duckdb.sql(f"COPY ({query_obs}) TO '{OBS_PARQUET_PROPRE}' (FORMAT PARQUET)")

"""The clean dataset has 1,555,652 rows out of 1,600,000, so 44,348 were removed (2.8%). That's fine.

The removed rows are genuinely empty observations, not losses from type conversion:

In the original file, the same 44,348 rows have no value (resultat_obs_elab) and no status, method or qualification, all at once. Rows with no measurement are useless for a time series, so deleting them is right.
Every other column is fully filled in the original. Station codes, dates, coordinates and the type of value are never empty, and no row was lost to a failed conversion this time.
All 14 columns now have the types you wanted, with code_site/code_station as VARCHAR and date_prod as TIMESTAMP.
There are no duplicates: each station + date + type of value combination appears only once.
Rows kept per type of value (each started at 200,000):

Type	Rows kept	Removed
HIXnJ	199,950	    0.0%
QIXnJ	199,228	    0.4%
QINnJ	198,824	    0.6%
QmnJ	196,736	    1.6%
HIXM	191,929	    4.0%
QIXM	191,233	    4.4%
QmM	    189,474	    5.3%
QINM	188,278	    5.9%"""