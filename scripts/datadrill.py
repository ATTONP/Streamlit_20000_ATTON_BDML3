from scripts.imports import *
import time

# DATASET IMPORT FROM HUBEAU.EAUFRANCE.FR 
url = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab" # API endpoint for hydrometric observations
modalites = ["HIXM", "HIXnJ", "QINM", "QINnJ", "QIXM", "QIXnJ", "QmM", "QmnJ"] # Types of hydrometric measurements to retrieve

output_dir = Path("data") # export directory for CSV and Parquet files

session = requests.Session() # create a session to reuse TCP connections for multiple requests

# Loop through each modality and retrieve data from the API, handling pagination and saving to CSV
for modalite in modalites:
    csv_file = output_dir / f"{modalite}_observation.csv"

    if csv_file.exists():
        nombre_lignes = len(pd.read_csv(csv_file))
        if nombre_lignes == 200000:
            print(f"{modalite}: CSV déjà créé avec 200 000 lignes")
            continue

    lignes = []
    next_url = url
    params = {
        "format": "json",
        "size": 20000,
        "grandeur_hydro_elab": modalite
    }

    # each API request retrieves a maximum of 20,000 lines, so we loop until we reach 200,000 lines 
    while next_url and len(lignes) < 200000:
        for tentative in range(5): # maximum of 5 attempts for each request in case of failure
            try:
                if next_url == url:
                    response = session.get(
                        next_url,
                        params=params,
                        timeout=(30, 300)
                    )
                else:
                    response = session.get(
                        next_url,
                        timeout=(30, 300)
                    )

                response.raise_for_status()
                break

            except requests.RequestException:
                if tentative == 4:
                    raise

                attente = 2 ** tentative # for the last attempt, we wait 16 seconds before retrying
                print(f"Nouvelle tentative dans {attente} secondes")
                time.sleep(attente)

        resultat = response.json()

        if not resultat.get("data"):
            break

        remaining = 200000 - len(lignes)
        lignes.extend(resultat["data"][:remaining])

        print(f"{modalite}: {len(lignes):,} / 200 000 lignes")

        next_url = resultat.get("next")
        params = None

        if next_url:
            time.sleep(1)

    if len(lignes) != 200000:
        raise RuntimeError(
            f"Seulement {len(lignes):,} lignes disponibles pour {modalite}"
        ) # protect against the case where there are fewer than 200,000 lines available for a modality

    pd.DataFrame(lignes).to_csv(csv_file, index=False)
    print(f"CSV créé : {csv_file}")

csv_files = [output_dir / f"{modalite}_observation.csv" for modalite in modalites]
parquet_file = output_dir / "hydrometrie_observations.parquet"

csv_glob = str(output_dir / "*_observation.csv").replace("\\", "/")

if parquet_file.exists():
    parquet_file.unlink()

duckdb.sql(f"""
    COPY (
        SELECT *
        FROM read_csv_auto(
            '{csv_glob}',
            union_by_name=true,
            all_varchar=true
        )
    ) TO '{parquet_file}'
    (FORMAT PARQUET, COMPRESSION ZSTD)
""") # to populate the Parquet file, we read all CSV files and combine them into a single table, then write it to Parquet format with ZSTD compression

print("Nombre de lignes par modalité :")
print(duckdb.sql(f"""
    SELECT grandeur_hydro_elab, COUNT(*) AS nombre_lignes
    FROM read_parquet('{parquet_file}')
    GROUP BY grandeur_hydro_elab
    ORDER BY grandeur_hydro_elab
""").df())

print(f"Parquet créé : {parquet_file}")