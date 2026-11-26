"""
test_a7429_controles.py

A 7429 con otros grupos de control, sobre la cantidad de cuotapartes de la
clase A de Mercado Fondo y de SBS Ahorro Pesos.

  1. Control minorista: solo las clases A (o la unica clase) de los demas
     money markets, en vez de todas las clases. Mismo tipo de cliente y
     misma estacionalidad de fin de anio. DiD como en test_a7429_ventanas.
  2. Control sintetico (Abadie, Diamond y Hainmueller): para cada tratado,
     una combinacion convexa de clases de control que calca su trayectoria
     de log cuotapartes durante 2021 (52 semanas previas). Se mira si despues
     del 1 de enero de 2022 el tratado se separa de su sintetico. Inferencia
     por placebos en el espacio: el mismo ejercicio para cada clase de
     control, y se compara la brecha post del tratado con la distribucion.

Salidas: Code/output/tablas/a7429_controles_*.csv, Code/output/figuras/a7429_sintetico.png
Uso: python Code/analysis/test_a7429_controles.py
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "Code" / "output" / "figuras"
TAB = ROOT / "Code" / "output" / "tablas"
mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888888", "axes.linewidth": 0.6,
                     "savefig.dpi": 170, "pdf.fonttype": 42})
ROJO, AZUL, GRIS = "#8b1a1a", "#1f4e79", "#555555"
T0 = pd.Timestamp("2022-01-07")
TRAT = {"956_A": ("Mercado Fondo A", ROJO), "577_A": ("SBS Ahorro Pesos A", AZUL)}
PRE, POST = 52, 26

p = pd.read_parquet(ROOT / "Data" / "processed" / "FondosCNV" / "panel_clase_dia.parquet",
                    columns=["cod_cnv", "clase", "fecha", "pn", "ccp"])
p = p.dropna(subset=["cod_cnv"]).copy(); p["cod_cnv"] = p["cod_cnv"].astype(int)
p["clase"] = p["clase"].fillna("").astype(str).str.strip()
p["semana"] = p["fecha"] + pd.to_timedelta((4 - p["fecha"].dt.weekday) % 7, unit="D")
w = (p.sort_values("fecha").groupby(["cod_cnv", "clase", "semana"]).agg(pn=("pn", "last"), ccp=("ccp", "last")).reset_index())
w = w[(w.pn > 0) & (w.ccp > 0)].copy()
w["uid"] = w.cod_cnv.astype(str) + "_" + w.clase
w["lccp"] = 100 * np.log(w.ccp)
w["k"] = ((w.semana - T0).dt.days // 7).astype(int)
w = w[w.k.between(-PRE, POST - 1)].sort_values(["uid", "k"])
w["d"] = w.groupby("uid")["lccp"].diff()
w["T"] = w.uid.isin(TRAT).astype(float)
w["minorista"] = w.clase.isin(["A", ""])


def fe2(df, y, xcols, fe=("uid", "semana"), cluster="uid", n_iter=30):
    dd = df.dropna(subset=[y] + xcols).copy()
    Z = dd[[y] + xcols].astype(float)
    for _ in range(n_iter):
        for g in fe:
            Z = Z - Z.groupby(dd[g]).transform("mean")
    return sm.OLS(Z[y], Z[xcols]).fit(cov_type="cluster", cov_kwds={"groups": dd[cluster]})


# ---------------------------------------------------------------------------
# 1. DiD con control minorista
# ---------------------------------------------------------------------------
filas = []
for nombre, base in [("todas las clases", w), ("solo clases minoristas", w[(w["T"] == 1) | w.minorista])]:
    for h in [8, 12, 26]:
        s = base[base.k.between(-h, h - 1)].copy()
        pre = s[s.k < 0].groupby("uid").agg(n=("k", "count"), pn=("pn", "min"))
        s = s[s.uid.isin(pre[(pre.n >= h - 1) & (pre.pn > 5e8)].index)].copy()
        s["TP"] = s["T"] * (s.k >= 0)
        for y, lab in [("d", "flujo semanal"), ("lccp", "nivel cuotapartes")]:
            m = fe2(s, y, ["TP"])
            filas.append(dict(control=nombre, outcome=lab, semanas=h, beta=round(m.params["TP"], 2), se=round(m.bse["TP"], 2),
                              p=round(m.pvalues["TP"], 3), n_controles=s[s["T"] == 0].uid.nunique()))
did = pd.DataFrame(filas); did.to_csv(TAB / "a7429_controles_did.csv", index=False)

# ---------------------------------------------------------------------------
# 2. Control sintetico
# ---------------------------------------------------------------------------
panel = w.pivot_table(index="k", columns="uid", values="lccp")
completas = panel.columns[panel.notna().all()]
pn_min = w[w.k < 0].groupby("uid")["pn"].min()
donantes_todos = [u for u in completas if u not in TRAT and pn_min.get(u, 0) > 5e8]
donantes_min = [u for u in donantes_todos if w[w.uid == u].minorista.iloc[0]]
panel = panel[completas]
# se centra cada serie en su promedio previo, para calcar trayectorias y no niveles
panel = panel - panel.loc[panel.index < 0].mean()


def sintetico(y_tr, Y_don):
    """pesos convexos que minimizan el error cuadratico previo"""
    pre = Y_don.index < 0
    A, b = Y_don[pre].values, y_tr[pre].values
    n = A.shape[1]
    obj = lambda v: np.mean((A @ v - b) ** 2)
    r = minimize(obj, np.ones(n) / n, bounds=[(0, 1)] * n, constraints=[{"type": "eq", "fun": lambda v: v.sum() - 1}], method="SLSQP",
                 options={"maxiter": 500, "ftol": 1e-10})
    return r.x


res, series = [], {}
for pool_nombre, pool in [("todas", donantes_todos), ("minoristas", donantes_min)]:
    for uid, (nom, col) in TRAT.items():
        y = panel[uid]; Y = panel[pool]
        v = sintetico(y, Y); sint = Y @ v
        gap = y - sint
        rmspe_pre = np.sqrt((gap[gap.index < 0] ** 2).mean()); rmspe_post = np.sqrt((gap[gap.index >= 0] ** 2).mean())
        # placebos en el espacio
        ratios = []
        for u in pool:
            yu = panel[u]; Yu = panel[[d for d in pool if d != u]]
            vu = sintetico(yu, Yu); gu = yu - Yu @ vu
            ratios.append(np.sqrt((gu[gu.index >= 0] ** 2).mean()) / np.sqrt((gu[gu.index < 0] ** 2).mean()))
        ratio = rmspe_post / rmspe_pre
        pesos = pd.Series(v, index=pool).sort_values(ascending=False)
        res.append(dict(pool=pool_nombre, tratado=nom, n_donantes=len(pool), rmspe_pre=round(rmspe_pre, 2), rmspe_post=round(rmspe_post, 2),
                        brecha_media_post=round(gap[gap.index >= 0].mean(), 2), brecha_8sem=round(gap.loc[0:7].mean(), 2),
                        ratio_post_pre=round(ratio, 2), p_placebo=round((np.array(ratios) >= ratio).mean(), 3),
                        pesos=", ".join(f"{k} {x:.2f}" for k, x in pesos.head(4).items())))
        series[(pool_nombre, uid)] = (y, sint, pd.DataFrame({u: panel[u] - panel[[d for d in pool if d != u]] @ sintetico(panel[u], panel[[d for d in pool if d != u]]) for u in pool}))
sc = pd.DataFrame(res); sc.to_csv(TAB / "a7429_controles_sintetico.csv", index=False)

fig, axes = plt.subplots(2, 2, figsize=(12, 7))
for j, (pool_nombre, titulo) in enumerate([("todas", "donantes: todas las clases"), ("minoristas", "donantes: clases minoristas")]):
    for i, (uid, (nom, col)) in enumerate(TRAT.items()):
        ax = axes[i, j]; y, sint, placebos = series[(pool_nombre, uid)]
        for u in placebos.columns:
            ax.plot(placebos.index, placebos[u], color="#d9d9d9", lw=0.6)
        ax.plot(y.index, y - sint, color=col, lw=1.8, label=f"{nom} menos su sintetico")
        ax.axvline(-0.5, color="#888888", lw=0.8, ls="--"); ax.axhline(0, color="#888888", lw=0.5)
        ax.set_title(f"{nom}, {titulo}", loc="left", fontsize=10); ax.grid(axis="y", color="#e5e5e5", lw=0.5)
        ax.set_ylabel("brecha en log cuotapartes x 100"); ax.set_ylim(-60, 60)
        if i == 1: ax.set_xlabel("semanas desde el 1 de enero de 2022")
axes[0, 0].legend(frameon=False, fontsize=9, loc="upper left")
fig.suptitle("Control sintetico: brecha entre cada tratado y su combinacion de controles (gris, lo mismo para cada control como placebo)", x=0.01, ha="left", fontsize=11)
fig.tight_layout(); fig.savefig(FIG / "a7429_sintetico.png"); fig.savefig(FIG / "a7429_sintetico.pdf"); plt.close(fig)

pd.set_option("display.width", 250, "display.max_colwidth", 80)
print(did.to_string(index=False)); print(); print(sc.to_string(index=False))
