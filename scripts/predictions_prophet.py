"""Prévisions mensuelles sur 5 ans avec Prophet, station par station.

Pour chaque station et chaque grandeur (QmM : débit moyen mensuel, QIXM : débit
max instantané mensuel) :
- Prophet est ajusté sur log(débit) depuis 1995 (saison annuelle, sans tendance :
  la tendance extrapolée sur 5 ans biaisait les prévisions vers le bas) ;
- on prévoit chaque mois de 2027 à 2031, avec un intervalle à 80 % ;
- on en déduit la probabilité que le mois soit en crue (QIXM > 95e centile
  historique de la station) ou en sécheresse (QmM < 10e centile), mêmes seuils
  que la page Statistiques ;
- un backtest (ajustement sans les 60 derniers mois, puis comparaison) donne
  l'erreur typique de la station.

Résultat : data/predictions_mensuelles.parquet, lu par pages/predictions.py.

Lancement depuis la racine du projet (quelques minutes) :
    python -m scripts.predictions_prophet
"""
import logging
import warnings

import numpy as np
import pandas as pd
from prophet import Prophet
from scipy.stats import norm

from scripts.data_loaders import DATA_DIR, load_observations_mensuelles

logging.getLogger("cmdstanpy").disabled = True
warnings.filterwarnings("ignore")

DEBUT_HISTO = "1995-01-01"
DEBUT_PREVISION, FIN_PREVISION = "2027-01-01", "2031-12-01"
MIN_MOIS = 60                 # au moins 5 ans d'historique
DERNIERE_OBS_MIN = "2020-01-01"  # station encore suivie récemment
MOIS_BACKTEST = 60            # backtest à l'horizon réel : 5 ans
Z80 = norm.ppf(0.9)           # demi-largeur d'un intervalle à 80 %
SORTIE = DATA_DIR / "predictions_mensuelles.parquet"


def ajuster_prevoir(serie, fin):
    """Ajuste Prophet sur log(serie) et renvoie (prévision log, écart-type des résidus)."""
    df = pd.DataFrame({"ds": serie.index, "y": np.log(serie.values)})
    modele = Prophet(
        yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False,
        # Sans tendance : au backtest sur 5 ans, la tendance extrapolée crée un biais de
        # -18 % (pour la même erreur) ; sans elle, le biais est de +2 %.
        growth="flat",
        uncertainty_samples=0,
    ).fit(df)
    futur = pd.DataFrame({"ds": pd.date_range(df["ds"].min(), fin, freq="MS")})
    prevu = modele.predict(futur).set_index("ds")["yhat"]
    sigma = (df.set_index("ds")["y"] - prevu).std()
    return prevu, sigma


def traiter_station(grandeur, serie):
    serie = serie[serie > 0]
    prevu, sigma = ajuster_prevoir(serie, FIN_PREVISION)
    futur = prevu[DEBUT_PREVISION:]

    seuil_crue = serie.quantile(0.95)
    seuil_secheresse = serie.quantile(0.10)
    if grandeur == "QIXM":
        proba = 1 - norm.cdf((np.log(seuil_crue) - futur) / sigma)
    else:
        proba = norm.cdf((np.log(seuil_secheresse) - futur) / sigma)
    normale = serie.groupby(serie.index.month).median()

    # Backtest : on cache les 60 derniers mois et on mesure l'erreur
    erreur = erreur_ref = np.nan
    if len(serie) >= MIN_MOIS + MOIS_BACKTEST:
        train, test = serie.iloc[:-MOIS_BACKTEST], serie.iloc[-MOIS_BACKTEST:]
        prevu_bt, _ = ajuster_prevoir(train, test.index.max())
        erreur = (np.exp(prevu_bt.reindex(test.index)) / test - 1).abs().median() * 100
        # Référence naïve : la médiane historique du même mois calendaire
        normale_train = train.groupby(train.index.month).median()
        erreur_ref = (test.index.month.map(normale_train).values / test - 1).abs().median() * 100

    return pd.DataFrame({
        "grandeur": grandeur,
        "code_station": serie.name,
        "date": futur.index,
        "prevision": np.exp(futur.values),
        "basse": np.exp(futur.values - Z80 * sigma),
        "haute": np.exp(futur.values + Z80 * sigma),
        "proba_extreme": np.asarray(proba),
        "normale": futur.index.month.map(normale).values,
        "erreur_backtest_pct": erreur,
        "erreur_reference_pct": erreur_ref,
    })


if __name__ == "__main__":
    obs = load_observations_mensuelles()
    obs = obs[obs["grandeur"].isin(["QmM", "QIXM"]) & (obs["date"] >= DEBUT_HISTO)]

    groupes = [
        (grandeur, g.set_index("date")["valeur"].sort_index().rename(code))
        for (grandeur, code), g in obs.groupby(["grandeur", "code_station"])
        if len(g) >= MIN_MOIS and g["date"].max() >= pd.Timestamp(DERNIERE_OBS_MIN)
    ]
    print(f"{len(groupes)} séries à prévoir")

    resultats = []
    for i, (grandeur, serie) in enumerate(groupes, 1):
        try:
            resultats.append(traiter_station(grandeur, serie))
        except Exception as erreur:  # une série problématique ne bloque pas les autres
            print(f"  {grandeur} {serie.name} ignorée : {erreur}")
        if i % 100 == 0:
            print(f"{i} / {len(groupes)}")

    previsions = pd.concat(resultats, ignore_index=True)
    previsions.to_parquet(SORTIE, index=False)
    print(f"{len(previsions):,} lignes, {previsions['code_station'].nunique()} stations -> {SORTIE}")
    print("Erreur backtest médiane (%) - Prophet vs médiane du mois :")
    par_station = previsions.drop_duplicates(["grandeur", "code_station"])
    print(par_station.groupby("grandeur")[["erreur_backtest_pct", "erreur_reference_pct"]].median().round(1).to_string())
