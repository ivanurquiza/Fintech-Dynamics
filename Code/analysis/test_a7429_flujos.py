"""
test_a7429_flujos.py

Test rapido del salto de flujos en enero de 2022 (A 7429: encaje del 100 %
sobre la custodia de los PSP, mientras la vista de FCI money market seguia
en 0 %). Compara el flujo neto relativo semanal de Mercado Fondo, el unico
money market con vinculo documentado y fecha estricta con una billetera en
esa fecha, contra la mediana de los demas money markets de la planilla.
La misma ventana un anio antes sirve de placebo.

Flujo relativo = flujo neto en cuotapartes valuado, sobre el PN de la
semana anterior (ya en panel_fondo_semana). Ventana: 12 semanas antes y
despues del primer viernes de enero.

Salidas: Code/output/figuras/a7429_flujos_mercado_fondo.pdf (y .png) y
Code/output/tablas/a7429_flujos_acumulados.csv

Uso: python Code/analysis/test_a7429_flujos.py
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "Data" / "processed" / "FondosCNV" / "panel_fondo_semana.parquet"
FIG = ROOT / "Code" / "output" / "figuras"
TAB = ROOT / "Code" / "output" / "tablas"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

TRATADO = 956              # Mercado Fondo
EVENTOS = {"2022 (A 7429)": pd.Timestamp("2022-01-07"),
           "2021 (placebo)": pd.Timestamp("2021-01-08")}
H = 12                     # semanas a cada lado
POST = 8                   # semanas para el acumulado

p = pd.read_parquet(PANEL, columns=["cod_cnv", "semana", "pn", "flujo"])
p = p.dropna(subset=["cod_cnv"]).copy()
p["cod_cnv"] = p["cod_cnv"].astype(int)
p = p.sort_values(["cod_cnv", "semana"])
p["pn_prev"] = p.groupby("cod_cnv")["pn"].shift(1)
p["flujo_rel"] = p["flujo"] / p["pn_prev"]
# fondos chicos o con PN previo nulo generan ratios absurdos
p = p[(p["pn_prev"] > 1e9) & p["flujo_rel"].abs().lt(1)]

mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#888888", "axes.linewidth": 0.6,
                     "savefig.dpi": 180, "pdf.fonttype": 42})

fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
acum = []
for ax, (nombre, t0) in zip(axes, EVENTOS.items()):
    semanas = pd.date_range(t0 - pd.Timedelta(weeks=H), t0 + pd.Timedelta(weeks=H), freq="W-FRI")
    w = p[p["semana"].isin(semanas)].copy()
    w["k"] = ((w["semana"] - t0).dt.days // 7).astype(int)
    tr = w[w.cod_cnv == TRATADO].set_index("k")["flujo_rel"]
    ct = w[w.cod_cnv != TRATADO].groupby("k")["flujo_rel"]
    med, q1, q3 = ct.median(), ct.quantile(0.25), ct.quantile(0.75)
    n_ct = w[w.cod_cnv != TRATADO].cod_cnv.nunique()

    ax.fill_between(q1.index, q1 * 100, q3 * 100, color="#c8c8c8", alpha=0.6, lw=0,
                    label="otros money markets, p25 a p75")
    ax.plot(med.index, med * 100, color="#444444", lw=1.2, label=f"otros money markets, mediana (n = {n_ct})")
    ax.plot(tr.index, tr * 100, color="#8b1a1a", lw=1.6, marker="o", ms=3, label="Mercado Fondo")
    ax.axvline(0, color="#888888", lw=0.8, ls="--")
    ax.axhline(0, color="#888888", lw=0.5)
    ax.set_title(nombre, fontsize=10.5, loc="left")
    ax.set_xlabel("semanas desde el primer viernes de enero")
    ax.grid(axis="y", color="#dddddd", lw=0.5)

    post_tr = tr.loc[1:POST].sum()
    post_ct = med.loc[1:POST].sum()
    pre_tr = tr.loc[-POST:-1].sum()
    pre_ct = med.loc[-POST:-1].sum()
    acum.append(dict(evento=nombre, semanas=POST,
                     tratado_pre=round(pre_tr * 100, 2), control_pre=round(pre_ct * 100, 2),
                     tratado_post=round(post_tr * 100, 2), control_post=round(post_ct * 100, 2),
                     dif_post=round((post_tr - post_ct) * 100, 2),
                     dif_en_dif=round(((post_tr - post_ct) - (pre_tr - pre_ct)) * 100, 2)))

axes[0].set_ylabel("flujo neto semanal, % del PN previo")
axes[0].legend(frameon=False, fontsize=8.5, loc="upper left")
fig.tight_layout()
fig.savefig(FIG / "a7429_flujos_mercado_fondo.pdf")
fig.savefig(FIG / "a7429_flujos_mercado_fondo.png")

tab = pd.DataFrame(acum)
tab.to_csv(TAB / "a7429_flujos_acumulados.csv", index=False)
print(tab.to_string(index=False))
