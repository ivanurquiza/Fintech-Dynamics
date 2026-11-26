"""
test_a7429_clase.py

A 7429 (vigente 1-ene-2022) a nivel clase. Las billeteras estan en la clase A
de Mercado Fondo y de SBS Ahorro Pesos; el resto del fondo (clases
institucionales) no deberia reaccionar. Se compara la cantidad de cuotapartes
de esas dos clases con las demas clases de money markets, semana a semana.

Outcomes (por clase y semana, desde panel_clase_dia):
  d_lccp   cambio semanal en log de la cantidad de cuotapartes (= flujo neto
           relativo, sin rendimiento)
  lccp     log de la cantidad de cuotapartes, indice a la ultima semana de 2021
  lpn      log PN

Tres piezas: (1) series crudas 2021 y 2022 de las dos clases tratadas contra
la mediana de las demas; (2) event study semanal con EF clase y semana,
referencia la ultima semana de diciembre, ventana de 16 semanas a cada lado;
(3) placebo con la misma ventana en 2021 e inferencia por permutacion del
flujo acumulado en las 8 semanas posteriores.

Salidas: Code/output/figuras/a7429_clase_*.png y Code/output/tablas/a7429_clase_*.csv
Uso: python Code/analysis/test_a7429_clase.py
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "Code" / "output" / "figuras"
TAB = ROOT / "Code" / "output" / "tablas"
mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888888", "axes.linewidth": 0.6,
                     "savefig.dpi": 170, "pdf.fonttype": 42})
ROJO, AZUL, GRIS = "#8b1a1a", "#1f4e79", "#555555"
TRAT = {(956, "A"): "Mercado Fondo A", (577, "A"): "SBS Ahorro Pesos A"}
H = 16

p = pd.read_parquet(ROOT / "Data" / "processed" / "FondosCNV" / "panel_clase_dia.parquet",
                    columns=["cod_cnv", "clase", "fondo", "fecha", "pn", "ccp"])
p = p.dropna(subset=["cod_cnv"]).copy()
p["cod_cnv"] = p["cod_cnv"].astype(int)
p["clase"] = p["clase"].fillna("").astype(str).str.strip()
p["semana"] = p["fecha"] + pd.to_timedelta((4 - p["fecha"].dt.weekday) % 7, unit="D")   # viernes
w = (p.sort_values("fecha").groupby(["cod_cnv", "clase", "semana"]).agg(pn=("pn", "last"), ccp=("ccp", "last"), fondo=("fondo", "last"))
     .reset_index().sort_values(["cod_cnv", "clase", "semana"]))
w = w[(w.pn > 0) & (w.ccp > 0)]
w["lccp"] = np.log(w.ccp); w["lpn"] = np.log(w.pn)
w["d_lccp"] = 100 * w.groupby(["cod_cnv", "clase"])["lccp"].diff()
w["uid"] = w.cod_cnv.astype(str) + "_" + w.clase
w["trat"] = [TRAT.get((c, k), "") for c, k in zip(w.cod_cnv, w.clase)]


def muestra(t0):
    """Clases presentes y con PN relevante (mas de $500 millones) en toda la ventana previa."""
    ini, fin = t0 - pd.Timedelta(weeks=H), t0 + pd.Timedelta(weeks=H)
    d = w[(w.semana >= ini) & (w.semana <= fin)].copy()
    pre = d[d.semana < t0].groupby("uid").agg(n=("semana", "count"), pn=("pn", "min"))
    ok = pre[(pre.n >= H - 2) & (pre.pn > 5e8)].index
    d = d[d.uid.isin(ok)].copy()
    d["k"] = ((d.semana - t0).dt.days // 7).astype(int)
    d["T"] = (d.trat != "").astype(float)
    return d


def fe2(df, y, xcols, fe=("uid", "semana"), cluster="uid", n_iter=30):
    dd = df.dropna(subset=[y] + xcols).copy()
    Z = dd[[y] + xcols].astype(float)
    for _ in range(n_iter):
        for f in fe:
            Z = Z - Z.groupby(dd[f]).transform("mean")
    return sm.OLS(Z[y], Z[xcols]).fit(cov_type="cluster", cov_kwds={"groups": dd[cluster]}), dd


def event_study(d, y):
    ks = sorted(k for k in d.k.unique() if k != -1)
    for k in ks:
        d[f"ev_{k}"] = d["T"] * (d.k == k)
    m, _ = fe2(d, y, [f"ev_{k}" for k in ks])
    return pd.DataFrame({"k": ks, "beta": [m.params[f"ev_{k}"] for k in ks], "se": [m.bse[f"ev_{k}"] for k in ks]})


def acumulado_post(d, y, ids, n_post=8):
    """Promedio de y en las semanas 0..n_post-1 menos promedio en -n_post..-1, tratados menos controles."""
    s = d[d.k.between(-n_post, n_post - 1)].copy()
    s["T"] = s.uid.isin(ids).astype(float); s["post"] = (s.k >= 0).astype(float); s["TP"] = s["T"] * s.post
    m, _ = fe2(s, y, ["TP"])
    return m.params["TP"]


filas, curvas = [], {}
rng = np.random.default_rng(3)
for nombre, t0 in [("2022", pd.Timestamp("2022-01-07")), ("2021 placebo", pd.Timestamp("2021-01-08"))]:
    d = muestra(t0)
    trat_ids = [u for u in d.uid.unique() if d[d.uid == u].trat.iloc[0] != ""]
    ctrl_ids = [u for u in d.uid.unique() if u not in trat_ids]
    for y in ["d_lccp", "lccp", "lpn"]:
        curvas[(nombre, y)] = event_study(d.copy(), y)
        b = acumulado_post(d, y, trat_ids)
        perm = np.array([acumulado_post(d, y, list(rng.choice(ctrl_ids, 2, replace=False))) for _ in range(300)])
        filas.append(dict(ventana=nombre, outcome=y, beta_did_8sem=round(b, 3), p_permutacion=round((np.abs(perm) >= abs(b)).mean(), 3),
                          n_clases=len(trat_ids) + len(ctrl_ids), n_fondos=d.cod_cnv.nunique()))
tab = pd.DataFrame(filas)
tab.to_csv(TAB / "a7429_clase_did.csv", index=False)

# (1) series crudas: cuotapartes indexadas a la semana -1
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for ax, (nombre, t0) in zip(axes, [("2022 (A 7429)", pd.Timestamp("2022-01-07")), ("2021 (placebo)", pd.Timestamp("2021-01-08"))]):
    d = muestra(t0)
    base = d[d.k == -1].set_index("uid")["lccp"]
    d["idx"] = 100 * (d.lccp - d.uid.map(base))
    ct = d[d["T"] == 0].groupby("k")["idx"]
    ax.fill_between(ct.quantile(0.25).index, ct.quantile(0.25), ct.quantile(0.75), color="#cccccc", alpha=0.6, lw=0, label="otras clases, p25 a p75")
    ax.plot(ct.median().index, ct.median(), color=GRIS, lw=1.1, label=f"otras clases, mediana (n = {len(d[d['T'] == 0].uid.unique())})")
    for (c, k), nom, col in [((956, "A"), "Mercado Fondo A", ROJO), ((577, "A"), "SBS Ahorro Pesos A", AZUL)]:
        s = d[(d.cod_cnv == c) & (d.clase == k)].set_index("k")["idx"]
        ax.plot(s.index, s, color=col, lw=1.5, marker="o", ms=2.5, label=nom)
    ax.axvline(-0.5, color="#888888", lw=0.8, ls="--"); ax.axhline(0, color="#888888", lw=0.5)
    ax.set_title(nombre, loc="left", fontsize=10); ax.set_xlabel("semanas desde el primer viernes de enero"); ax.grid(axis="y", color="#e5e5e5", lw=0.5)
axes[0].set_ylabel("cuotapartes, log x 100, semana -1 = 0"); axes[0].legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "a7429_clase_cuotapartes.pdf"); fig.savefig(FIG / "a7429_clase_cuotapartes.png"); plt.close(fig)

# (2) event studies
labs = {"d_lccp": "flujo neto semanal, % (cambio en log cuotapartes)", "lccp": "log cuotapartes x 100", "lpn": "log PN x 100"}
fig, axes = plt.subplots(2, 3, figsize=(12, 6.5), sharex=True)
for i, nombre in enumerate(["2022", "2021 placebo"]):
    for j, y in enumerate(["d_lccp", "lccp", "lpn"]):
        ax = axes[i, j]; c = curvas[(nombre, y)].copy()
        esc = 1 if y == "d_lccp" else 100
        ax.axhline(0, color="#888888", lw=0.5); ax.axvline(-0.5, color="#888888", lw=0.7, ls="--")
        ax.errorbar(c.k, esc * c.beta, yerr=1.96 * esc * c.se, fmt="o", ms=2.5, color=ROJO if i == 0 else GRIS, ecolor="#bbbbbb", capsize=1.5, lw=0.8)
        ax.set_title(f"{nombre}: {labs[y]}", loc="left", fontsize=9); ax.grid(axis="y", color="#e5e5e5", lw=0.5)
for ax in axes[-1]:
    ax.set_xlabel("semanas desde el primer viernes de enero")
fig.suptitle("A 7429 a nivel clase: Mercado Fondo A y SBS Ahorro Pesos A contra las demas clases de money market (EF clase y semana, cluster clase)",
             x=0.01, ha="left", fontsize=10)
fig.tight_layout(); fig.savefig(FIG / "a7429_clase_event_study.pdf"); fig.savefig(FIG / "a7429_clase_event_study.png"); plt.close(fig)

pd.set_option("display.width", 200)
print(tab.to_string(index=False))
