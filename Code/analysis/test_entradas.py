"""
test_entradas.py

La entrada de una billetera a un fondo como evento (adopcion escalonada).
Tres niveles de exigencia, de menos a mas:

  1. Antes y despues en el propio fondo: promedio semanal del outcome en las
     8 semanas previas y las 8 posteriores a la entrada, evento por evento.
  2. Diferencias en diferencias contra los fondos que todavia no tienen
     billetera en esa fecha (controles "aun no tratados"), evento por evento
     y promedio.
  3. Stacked: todos los eventos apilados, efectos fijos de fondo por evento y
     de semana por evento, errores agrupados por fondo. Es la version de
     Cengiz et al. (2019) de Callaway y Sant'Anna.

Eventos: primer vinculo de saldo remunerado de cada fondo con fecha de inicio,
excluidos los fondos que nacen con la billetera (sin periodo previo). Se usan
outcomes a nivel fondo porque en la mayoria de las entradas la clase de la
billetera es nueva y no tiene antes.

Outcomes: flujo relativo semanal (%), log PN x 100, disponibilidades (% cartera),
honorarios (% anual).

Salidas: Code/output/tablas/entradas_*.csv y Code/output/figuras/entradas_*.png
Uso: python Code/analysis/test_entradas.py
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
mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888888", "axes.linewidth": 0.6,
                     "savefig.dpi": 170, "pdf.fonttype": 42})
VERDE, GRIS = "#2e6b3a", "#555555"
H = 8
OUT = {"flujo_rel": "flujo semanal, % del PN", "lpn": "log PN x 100", "pct_disponibilidades": "disponibilidades, % cartera", "fee_medio": "honorarios, % anual"}

p = pd.read_parquet(ROOT / "Data" / "processed" / "FondosCNV" / "panel_fondo_semana.parquet",
                    columns=["cod_cnv", "fondo", "semana", "pn", "flujo", "pct_disponibilidades", "fee_medio"])
p = p.dropna(subset=["cod_cnv"]).copy(); p["cod_cnv"] = p["cod_cnv"].astype(int)
p = p.sort_values(["cod_cnv", "semana"])
p["pn_prev"] = p.groupby("cod_cnv")["pn"].shift(1)
p["flujo_rel"] = 100 * p["flujo"] / p["pn_prev"]
p.loc[(p.pn_prev < 5e8) | p.flujo_rel.abs().gt(100), "flujo_rel"] = np.nan
p["lpn"] = 100 * np.log(p.pn.where(p.pn > 0))

v = pd.read_csv(ROOT / "Data" / "crosswalks" / "psp_fci_vinculos.csv", parse_dates=["fecha_inicio", "fecha_fin"])
primera = v.groupby("cod_cnv")["fecha_inicio"].min()     # primera billetera de cada fondo, de cualquier tipo
ev = v[v.tipo_vinculo == "saldo_remunerado"].sort_values("fecha_inicio").drop_duplicates("cod_cnv")
ev = ev[ev.fecha_inicio >= pd.Timestamp("2020-06-01")]
# el fondo tiene que existir con PN relevante las 8 semanas previas
ok = []
for e in ev.itertuples():
    pre = p[(p.cod_cnv == e.cod_cnv) & (p.semana < e.fecha_inicio) & (p.semana >= e.fecha_inicio - pd.Timedelta(weeks=H))]
    ok.append(len(pre) >= H - 1 and pre.pn.min() > 5e8)
ev = ev[ok].copy()


def fe2(df, y, xcols, fe, cluster, n_iter=30):
    dd = df.dropna(subset=[y] + xcols).copy()
    Z = dd[[y] + xcols].astype(float)
    for _ in range(n_iter):
        for g in fe:
            Z = Z - Z.groupby(dd[g]).transform("mean")
    return sm.OLS(Z[y], Z[xcols]).fit(cov_type="cluster", cov_kwds={"groups": dd[cluster]})


filas, stack = [], []
for e in ev.itertuples():
    t0 = e.fecha_inicio
    w = p[(p.semana >= t0 - pd.Timedelta(weeks=H)) & (p.semana < t0 + pd.Timedelta(weeks=H))].copy()
    w["k"] = ((w.semana - t0).dt.days // 7).astype(int); w["post"] = (w.k >= 0).astype(int)
    # controles: fondos sin billetera hasta el fin de la ventana y presentes en las 16 semanas
    cuenta = w.groupby("cod_cnv")["semana"].count()
    limpios = [c for c in w.cod_cnv.unique()
               if (c not in primera.index or primera[c] > t0 + pd.Timedelta(weeks=H)) and cuenta[c] >= 2 * H - 1]
    w = w[(w.cod_cnv == e.cod_cnv) | w.cod_cnv.isin(limpios)].copy()
    w["T"] = (w.cod_cnv == e.cod_cnv).astype(float); w["evento"] = e.cod_cnv
    w["uid"] = w.evento.astype(str) + "_" + w.cod_cnv.astype(str); w["ut"] = w.evento.astype(str) + "_" + w.semana.dt.strftime("%Y%m%d")
    stack.append(w)
    fila = dict(billetera=e.billetera, fondo=e.fondo, fecha=t0.date(), n_controles=len(limpios))
    for y in OUT:
        tr = w[w["T"] == 1].groupby("post")[y].mean(); ct = w[w["T"] == 0].groupby("post")[y].mean()
        fila[f"{y}_antes"] = round(tr.get(0, np.nan), 2); fila[f"{y}_despues"] = round(tr.get(1, np.nan), 2)
        fila[f"{y}_cambio"] = round(tr.get(1, np.nan) - tr.get(0, np.nan), 2)
        fila[f"{y}_did"] = round((tr.get(1, np.nan) - tr.get(0, np.nan)) - (ct.get(1, np.nan) - ct.get(0, np.nan)), 2)
    filas.append(fila)
por_evento = pd.DataFrame(filas)
por_evento.to_csv(TAB / "entradas_por_evento.csv", index=False)

s = pd.concat(stack)
res = []
for y in OUT:
    dd = s.copy(); dd["TP"] = dd["T"] * dd.post
    m = fe2(dd, y, ["TP"], fe=("uid", "ut"), cluster="cod_cnv")
    res.append(dict(outcome=OUT[y], nivel_1_cambio_promedio=round(por_evento[f"{y}_cambio"].mean(), 2),
                    nivel_2_did_promedio=round(por_evento[f"{y}_did"].mean(), 2),
                    nivel_3_stacked=round(m.params["TP"], 2), se=round(m.bse["TP"], 2), p=round(m.pvalues["TP"], 3), n_eventos=len(ev)))
resumen = pd.DataFrame(res); resumen.to_csv(TAB / "entradas_resumen.csv", index=False)

# figura: flujo semanal del fondo que recibe la billetera, evento por evento, con la mediana de los controles
n = len(ev); fig, axes = plt.subplots(int(np.ceil(n / 4)), 4, figsize=(14, 2.6 * np.ceil(n / 4)), sharex=True)
for ax, w, ev_i in zip(axes.ravel(), stack, ev.itertuples()):
    e = w[w["T"] == 1]; nom = f"{ev_i.billetera}, {ev_i.fondo[:22]}"
    ct = w[w["T"] == 0].groupby("k")["flujo_rel"]
    ax.fill_between(ct.quantile(0.25).index, ct.quantile(0.25), ct.quantile(0.75), color="#cccccc", alpha=0.6, lw=0)
    ax.plot(ct.median().index, ct.median(), color=GRIS, lw=0.9)
    ax.plot(e.k, e.flujo_rel, color=VERDE, lw=1.4, marker="o", ms=2.5)
    ax.axvline(-0.5, color="#888888", lw=0.8, ls="--"); ax.axhline(0, color="#888888", lw=0.4)
    ax.set_title(nom, loc="left", fontsize=9); ax.grid(axis="y", color="#e5e5e5", lw=0.5)
for ax in axes.ravel()[n:]:
    ax.axis("off")
fig.suptitle("Flujo semanal del fondo (% del PN) alrededor de la entrada de la billetera; gris, los fondos sin billetera", x=0.01, ha="left", fontsize=11)
fig.tight_layout(); fig.savefig(FIG / "entradas_flujos.png"); plt.close(fig)

pd.set_option("display.width", 250)
print(por_evento[["billetera", "fondo", "fecha", "n_controles", "flujo_rel_antes", "flujo_rel_despues", "flujo_rel_did", "lpn_did", "pct_disponibilidades_did", "fee_medio_did"]].to_string(index=False))
print(); print(resumen.to_string(index=False))
