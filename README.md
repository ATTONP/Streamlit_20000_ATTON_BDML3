# Too much water or not enough? Exploring French rivers

This project is a small website (built with [Streamlit](https://streamlit.io)) that shows how
French rivers have behaved in the past and what we can expect in the next five years. It uses
official measurements from thousands of river monitoring stations in mainland France and its
overseas territories to answer simple questions:

- Where and when have floods and droughts happened?
- At what time of year are they most likely?
- Are rivers drifting away from their usual level?
- What can we expect between 2027 and 2031?

No coding knowledge is needed to use the app: you open it in your web browser and use the
menus, buttons and maps.

---

## What you will find in the app

The app has three pages, listed in the menu on the left.

| Page | What it shows |
|---|---|
| **Welcome!** | An introduction, an explanation of the different types of stations, and two maps of all stations: mainland France and the overseas territories (Guadeloupe, Martinique, French Guiana, Réunion, Mayotte). Blue dots are stations still in service, red dots are closed ones. |
| **Statistics** | The past. A summary of the data, key figures (how often floods and droughts happened, how long droughts lasted, the highest flow recorded), maps coloured by the indicator of your choice, and charts by region, month and year. |
| **Predictions** | The next five years (2027–2031). The same indicators, calculated from forecasts and compared with 2000–2026, plus a close-up on any department. A box at the top explains how reliable the forecasts are. |

On the Statistics and Predictions pages, the **sidebar on the left** lets you choose a period,
a season, a region and the indicator shown on the maps. Every number, map and chart updates
straight away.

---

## Where the data comes from

All measurements come from **[Hub'Eau](https://hubeau.eaufrance.fr/)**, the French government's
open data platform for water. We use its hydrometry service, which publishes the water levels
and river flows recorded by the national network of monitoring stations. The list of stations
(name, location, opening and closing dates) comes from the same source.

The data is free and public. Nothing in this project requires an account or a password.

---

## Key words explained

| Word | Meaning |
|---|---|
| **Station** | A measuring point on a river, which records the water level and often the flow. |
| **Flow** (or discharge) | The volume of water passing a point every second, in cubic metres per second (m³/s). |
| **Flood month** | A month whose highest flow is above what that station reaches only 5% of the time (its 95th percentile). |
| **Drought month** | A month whose average flow is below what that station goes under only 10% of the time (its 10th percentile). |
| **Normal** | The usual flow of a station for a given month, measured as the median of all past values for that month. "−20% from normal" means 20% less water than usual. |
| **Pardé coefficient** | A month's flow divided by the average flow of the year. Above 1, the month is wetter than average; below 1, drier. It describes the seasonal rhythm of a river. |
| **Forecast** | An estimate of future monthly flows, made here with a statistical model called Prophet. |
| **Backtest** | A check of the model: we pretend the last five years are unknown, forecast them, and compare with what really happened. |

Because each station is compared with its own history, a small stream and a large river can be
compared fairly.

---

## How to open the app on your computer

You only need to do steps 1 to 3 once.

1. **Install Python** (version 3.10 or newer) from [python.org](https://www.python.org/downloads/).
2. **Open a terminal** in this project folder:
   - on a Mac: open the *Terminal* app, type `cd ` (with a space), drag the project folder into
     the window and press Enter;
   - on Windows: open the folder in File Explorer, click the address bar, type `cmd` and press
     Enter.
3. **Install the tools the app needs** by copying these lines into the terminal, one at a time:

   On a Mac:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

   On Windows:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Start the app:**
   ```bash
   streamlit run app.py
   ```
   Your web browser opens the app automatically. If it does not, go to
   <http://localhost:8501>.

To stop the app, go back to the terminal and press `Ctrl + C`. The next time, you only need to
activate the environment (`source venv/bin/activate` on a Mac, `venv\Scripts\activate` on
Windows) and run step 4.

The app reads its data from the `data/` folder. If that folder is empty, follow the next section
first.

---

## How to refresh the data (optional)

This is only needed to download newer or more complete data. Run these commands from the project
folder, with the environment activated, in this order:

| Step | Command | What it does | Duration |
|---|---|---|---|
| 1 | `python -m scripts.datadrill_2000` | Downloads all monthly measurements since 1 January 2000 for every station, plus daily measurements for about 5 stations per region. If it stops, run it again: it resumes where it left off. | A few hours |
| 2 | `python scripts/cleansing_observations.py` | Cleans the data: gives each column the right format (numbers, dates, text) and removes incomplete rows. | A few minutes |
| 3 | `python -m scripts.predictions_prophet` | Calculates the forecasts for 2027–2031 used by the Predictions page. | A few minutes |

Then restart the app (`Ctrl + C`, then `streamlit run app.py`).

---

## About the data used

The figures below describe the sample currently in the `data/` folder: about 1.5 million
observations from 964 stations. They will change after a new download.

Hub'Eau publishes eight types of measurement, but the app uses only three of them:

| Type | Meaning | Observations | Stations | Used? |
|---|---|---|---|---|
| QmM | Monthly mean flow | 189,474 | 762 | ✅ 146,795 reliable values |
| QIXM | Monthly maximum flow | 191,233 | 783 | ✅ 151,172 reliable values |
| HIXM | Monthly maximum water level | 191,929 | 832 | ✅ 172,090 reliable values |
| QINM | Monthly minimum flow | 188,278 | 770 | ❌ |
| QmnJ, QIXnJ, QINnJ, HIXnJ | Daily values | 794,738 | 42 | ❌ |

That leaves 470,057 observations, about a third of the file. Three reasons explain the gap:

1. **Daily data covers too few stations.** Half of the file is daily data, but it comes from
   only 42 stations. The first download kept 200,000 rows per type, and with 365 values per
   station per year that limit was reached after a few dozen stations. Maps and regional
   comparisons built on so few stations would be mostly empty. Monthly data needs only 12 values
   per station per year, so the same limit covers about 800 stations.
2. **Monthly minimum flow is not needed.** Droughts are measured with the monthly *mean* flow,
   which is more stable than the single lowest value of the month.
3. **Unreliable values are removed.** Only values that are validated, pre-validated or corrected,
   and qualified as "good", are kept. The others include impossible values, such as a flow of
   80,000 m³/s (about six times the Rhône's record flood) or a water level of 20 km. This removes
   about 18% of the monthly rows.

The new download script (`datadrill_2000`, see above) fixes the first problem: it retrieves
**all** monthly data since 2000 for every station, about 5 million rows, so every region will be
covered.

Daily data was not used because calculations are made on monthly data, and the daily data covers too few stations. 

I discovered it adter the dowload, and before I looked after the calculation rules, this is a good lesson for the future.
---

## Limits to keep in mind

- **Regional coverage.** With the current sample, only 10 of the 18 regions have data (mainly
  Grand Est, Hauts-de-France, Île-de-France and the overseas territories), because the stations
  were downloaded in code order. This is solved by the new download.
- **Frequencies are relative.** Flood and drought thresholds are calculated from each station's
  own history. Over the whole history, about 5% of months are flood months and 10% drought
  months by definition. These figures become meaningful when comparing periods, seasons or
  regions.
- **Forecasts describe the usual seasonal pattern, not the future climate.** Tested on the last
  five known years, the model is about as accurate as simply predicting the usual level of each
  month. It does not use rainfall or temperature, so it cannot anticipate the effects of climate
  change, and it cannot say *when* the next flood will happen. It gives the expected seasonal
  pattern and the probability of extremes.

---

## How the project is organised

For readers who want to look inside:

| Item | Content |
|---|---|
| `app.py` | Starts the app and lists its pages. |
| `pages/` | One file per page: `welcome.py`, `datavisualisation.py` (Statistics), `predictions.py`. |
| `scripts/datadrill_2000.py` | Downloads the data from Hub'Eau. (`datadrill.py` is the first, smaller version.) |
| `scripts/cleansing_observations.py` | Cleans the downloaded data. |
| `scripts/predictions_prophet.py` | Calculates the forecasts. |
| `scripts/kpis.py` | Calculates the indicators shown in the app. |
| `scripts/data_loaders.py`, `cartes.py`, `referentiels.py` | Shared tools: reading the data, drawing the maps, lists of regions, seasons and months. |
| `data/` | The data files read by the app. |

---

## Lesson learned

The limits of the first download (too few stations for daily data, regions missing) were only
discovered after the download, when the calculations were designed. Next time, the plan is to
decide which calculations will be made and check how much data the source holds *before*
downloading, so that the download matches what the analysis needs.
