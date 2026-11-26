"""
test_a7429_ventanas.py

Evaluacion del evento A 7429 (vigente 1-ene-2022) con la cantidad de
cuotapartes como outcome principal, en varias ventanas.

Tratados: la clase A de Mercado Fondo (Mercado Pago) y la clase A de SBS
Ahorro Pesos (Uala). Controles: las demas clases de money market con PN
mayor a $500 millones en toda la ventana previa. Outcome: log de la cantidad
de cuotapartes (el flujo acumulado, sin rendimiento), tambien log PN y, a
nivel fondo, disponibilidades y honorarios.

Para cada ventana de h semanas: DiD = (tratados post - tratados pre) -
(controles post - controles pre), con efectos fijos de clase y de semana y
errores agrupados por clase. h = 4, 8, 12, 26.

Salidas: Code/output/figuras/a7429_evento_*.png y Code/output/tablas/a7429_evento_ventanas.csv
Uso: python Code/analysis/test_a7429_ventanas.py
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
mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888888", "axes.linewidth": 0.6,
                     "savefig.dpi": 170, "pdf.fonttype": 42})
ROJO, AZUL, GRIS = "#8b1a1a", "#1f4e79", "#555555"
T0 = pd.Timestamp("2022-01-07")          # primer viernes de 2022
TRAT = {(956, "A"): "Mercado Fondo A", (577, "A"): "SBS Ahorro Pesos A"}
HMAX = 26

# clase x semana
p = pd.read_parquet(ROOT / "Data" / "processed" / "FondosCNV" / "panel_clase_dia.parquet",
                    columns=["cod_cnv", "clase", "fondo", "fecha", "pn", "ccp"])
p = p.dropna(subset=["cod_cnv"]).copy()
p["cod_cnv"] = p["cod_cnv"].astype(int)
p["clase"] = p["clase"].fillna("").astype(str).str.strip()
p["semana"] = p["fecha"] + pd.to_timedelta((4 - p["fecha"].dt.weekday) % 7, unit="D")
w = (p.sort_values("fecha").groupby(["cod_cnv", "clase", "semana"]).agg(pn=("pn", "last"), ccp=("ccp", "last"))
     .reset_index().sort_values(["cod_cnv", "clase", "semana"]))
w = w[(w.pn > 0) & (w.ccp > 0)].copy()
w["lccp"] = 100 * np.log(w.ccp); w["lpn"] = 100 * np.log(w.pn)
w["uid"] = w.cod_cnv.astype(str) + "_" + w.clase
w["T"] = [1.0 if (c, k) in TRAT else 0.0 for c, k in zip(w.cod_cnv, w.clase)]
w["k"] = ((w.semana - T0).dt.days // 7).astype(int)
w = w[w.k.between(-HMAX, HMAX)]
pre = w[w.k < 0].groupby("uid").agg(n=("k", "count"), pn=("pn", "min"))
w = w[w.uid.isin(pre[(pre.n >= HMAX - 2) & (pre.pn > 5e8)].index)].copy()

# fondo x semana (cartera y honorarios)
f = pd.read_parquet(ROOT / "Data" / "processed" / "FondosCNV" / "panel_fondo_semana.parquet",
                    columns=["cod_cnv", "semana", "pn", "pct_disponibilidades", "fee_medio"])
f = f.dropna(subset=["cod_cnv"]).copy(); f["cod_cnv"] = f["cod_cnv"].astype(int)
f["k"] = ((f.semana - T0).dt.days // 7).astype(int)
f = f[f.k.between(-HMAX, HMAX)]
f["uid"] = f.cod_cnv.astype(str); f["T"] = f.cod_cnv.isin([956, 577]).astype(float)
f["lpn"] = 100 * np.log(f.pn.where(f.pn > 0))
pre = f[f.k < 0].groupby("uid").agg(n=("k", "count"), pn=("pn", "min"))
f = f[f.uid.isin(pre[(pre.n >= HMAX - 2) & (pre.pn > 5e8)].index)].copy()


def fe2(df, y, xcols, fe=("uid", "semana"), cluster="uid", n_iter=30):
    dd = df.dropna(subset=[y] + xcols).copy()
    Z = dd[[y] + xcols].astype(float)
    for _ in range(n_iter):
        for g in fe:
            Z = Z - Z.groupby(dd[g]).transform("mean")
    return sm.OLS(Z[y], Z[xcols]).fit(cov_type="cluster", cov_kwds={"groups": dd[cluster]})


filas = []
for nivel, d, ys in [("clase", w, {"lccp": "log cuotapartes x 100", "lpn": "log PN x 100"}),
                     ("fondo", f, {"lpn": "log PN x 100", "pct_disponibilidades": "disponibilidades, % cartera", "fee_medio": "honorarios, %"})]:
    for y, lab in ys.items():
        for h in [4, 8, 12, 26]:
            s = d[d.k.between(-h, h - 1)].copy(); s["TP"] = s["T"] * (s.k >= 0)
            m = fe2(s, y, ["TP"])
            filas.append(dict(nivel=nivel, outcome=lab, semanas=h, beta=round(m.params["TP"], 2), se=round(m.bse["TP"], 2),
                              p=round(m.pvalues["TP"], 3), n_unidades=s.uid.nunique()))
tab = pd.DataFrame(filas); tab.to_csv(TAB / "a7429_evento_ventanas.csv", index=False)

# figura: cuatro paneles en la ventana de 26 semanas, indexados a la semana -1
fig, axes = plt.subplots(2, 2, figsize=(12, 7.2))
paneles = [(w, "lccp", "Cuotapartes de la clase A, log x 100, semana previa = 0", True),
           (w, "lpn", "Patrimonio de la clase A, log x 100, semana previa = 0", True),
           (f, "pct_disponibilidades", "Disponibilidades del fondo, % de la cartera", False),
           (f, "fee_medio", "Honorarios del fondo, % anual", False)]
for ax, (d, y, titulo, idx) in zip(axes.ravel(), paneles):
    dd = d.copy()
    if idx:
        base = dd[dd.k == -1].set_index("uid")[y]; dd["v"] = dd[y] - dd.uid.map(base)
    else:
        dd["v"] = dd[y]
    ct = dd[dd["T"] == 0].groupby("k")["v"]
    ax.fill_between(ct.quantile(0.25).index, ct.quantile(0.25), ct.quantile(0.75), color="#cccccc", alpha=0.6, lw=0, label="otros, p25 a p75")
    ax.plot(ct.median().index, ct.median(), color=GRIS, lw=1.1, label=f"otros, mediana (n = {dd[dd['T'] == 0].uid.nunique()})")
    for cod, nom, col in [(956, "Mercado Fondo", ROJO), (577, "SBS Ahorro Pesos", AZUL)]:
        s = dd[dd.cod_cnv == cod]
        if "clase" in s.columns: s = s[s.clase == "A"]
        s = s.set_index("k")["v"]
        ax.plot(s.index, s, color=col, lw=1.6, marker="o", ms=2.5, label=nom)
    ax.axvline(-0.5, color=ROJO, lw=1, ls="--"); ax.axhline(0 if idx else np.nan, color="#888888", lw=0.5)
    ax.set_title(titulo, loc="left", fontsize=11); ax.grid(axis="y", color="#e5e5e5", lw=0.5)
    ax.set_xlabel("semanas desde el 1 de enero de 2022")
axes[0, 0].legend(frameon=False, fontsize=9, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "a7429_evento_paneles.png"); fig.savefig(FIG / "a7429_evento_paneles.pdf"); plt.close(fig)

# figura: DiD por ventana, cuotapartes
fig, ax = plt.subplots(figsize=(7, 3.6))
t = tab[(tab.nivel == "clase") & (tab.outcome == "log cuotapartes x 100")]
ax.axhline(0, color="#888888", lw=0.6)
ax.errorbar(t.semanas, t.beta, yerr=1.96 * t.se, fmt="o", color=ROJO, ecolor="#bbbbbb", capsize=3, ms=5)
ax.set_xticks([4, 8, 12, 26]); ax.set_xlabel("semanas antes y despues del 1 de enero de 2022")
ax.set_ylabel("diferencia en log cuotapartes x 100"); ax.set_title("DiD de cuotapartes por ventana, tratados menos controles", loc="left", fontsize=11)
ax.grid(axis="y", color="#e5e5e5", lw=0.5)
fig.tight_layout(); fig.savefig(FIG / "a7429_evento_ventanas.png"); plt.close(fig)

pd.set_option("display.width", 200)
print(tab.to_string(index=False))
