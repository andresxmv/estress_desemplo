# -*- coding: utf-8 -*-
"""

@author: andre
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

xls_path = r"C:\Users\andre\OneDrive\Escritorio\Canasta_01112025163808.xlsx"  
df = pd.read_excel(xls_path, skiprows=1)

nombres = df.iloc[0, :].to_list()
df.columns = nombres

df = df.iloc[2:, :]

df["Periodo"] = pd.to_datetime(df["Periodo"], format="%Y-%m-%d", errors="coerce")

df.columns = [str(c).strip() for c in df.columns]
date_col = df.columns[0]

long_df = df.melt(id_vars=[date_col], var_name="Region", value_name="UnemploymentRate")
long_df = long_df.sort_values(["Region", date_col])

long_df["UnemploymentRate"] = (
    long_df["UnemploymentRate"]
    .astype(str)
    .str.replace(",", ".", regex=False)
    .str.extract(r"(\d+(?:\.\d+)?)")[0]
)
long_df["UnemploymentRate"] = pd.to_numeric(long_df["UnemploymentRate"], errors="coerce")

long_df["MinLast12m"] = (
    long_df.groupby("Region")["UnemploymentRate"]
    .rolling(window=13, min_periods=12)
    .min()
    .shift(1)
    .reset_index(level=0, drop=True)
)

long_df["Accelerating"] = (long_df["UnemploymentRate"] - long_df["MinLast12m"]) >= 0.5

stress_count = (
    long_df.groupby(date_col)["Accelerating"]
    .sum()
    .reset_index()
    .rename(columns={"Accelerating": "RegionsInStress"})
)
total_regions = long_df["Region"].nunique()
stress_count["PctRegionsInStress"] = 100 * stress_count["RegionsInStress"] / total_regions

last_date = long_df[date_col].max()
latest = long_df[long_df[date_col] == last_date].copy()
latest_stress = latest[latest["Accelerating"] == True][["Region", "UnemploymentRate", "MinLast12m"]]

stress_count.to_csv("LMSI_timeseries.csv", index=False)
latest_stress.to_csv("LMSI_latest_regions.csv", index=False)

plt.figure(figsize=(10, 5))
plt.plot(stress_count[date_col], stress_count["PctRegionsInStress"], marker="o", color="steelblue")
plt.axhline(y=30, color="red", linestyle="--", label="Umbral de recesión (30%)")
plt.title("Índice de Estrés Laboral Regional (Metodología FRBSF)")
plt.ylabel("% de regiones con desempleo acelerado (+0.5 pp en 12m)")
plt.xlabel("Fecha")
plt.legend()
plt.tight_layout()
plt.show()

regions = long_df["Region"].unique()

for region in regions:
    sub = long_df[long_df["Region"] == region]
    plt.figure(figsize=(8, 4))
    plt.plot(sub[date_col], sub["UnemploymentRate"], label="Tasa de desempleo", color="steelblue")
    plt.plot(sub[date_col], sub["MinLast12m"], linestyle="--", color="gray", label="Mínimo previo (12m)")

    stress_dates = sub.loc[sub["Accelerating"], date_col]
    plt.scatter(stress_dates, sub.loc[sub["Accelerating"], "UnemploymentRate"],
                color="red", s=50, label="En estrés")

    plt.title(f"Evolución del desempleo – {region}")
    plt.xlabel("Fecha")
    plt.ylabel("Tasa de desempleo (%)")
    plt.legend()
    plt.tight_layout()
    plt.show()
