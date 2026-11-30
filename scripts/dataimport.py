from imports import *

## DATASET IMPORT FROM DATA.GOUV.FR

output_dir = Path("data")
output_dir.mkdir(parents=True, exist_ok=True)

rid = "915a2ec5-f360-4c47-93c5-a8a710aba133"
url = f"https://tabular-api.data.gouv.fr/api/resources/{rid}/data/csv/"

response = requests.get(url)
response.raise_for_status()

csv_text = response.content.decode("utf-8")
stations = pd.read_csv(StringIO(csv_text), encoding="utf-8")

csv_file = output_dir / "stations.csv"
stations.to_csv(csv_file, index=False, encoding="utf-8")