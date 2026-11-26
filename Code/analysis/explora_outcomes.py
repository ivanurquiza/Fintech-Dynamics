"""
explora_outcomes.py

Exploracion de outcomes del panel fondo x semana para decidir el diseno.
Cuatro bloques, cada uno con figuras en Code/output/figuras/explora/ y
tablas en Code/output/tablas/explora/:

  A. Series 2020-2026 de cada outcome: los dos fondos tratados en enero de
     2022 (Mercado Fondo, SBS Ahorro Pesos) contra la mediana y el rango
     intercuartil de los demas money markets, con las fechas de las normas.
  B. Shock A 7429 (ene-2022): DiD con tratamiento fijo ex ante (Mercado
     Fondo y SBS), event study mensual con efectos fijos de fondo y mes, e
     inferencia por permutacion (dos tratados sorteados entre los controles).
  C. Escalones de encaje al FCI (abr-2024 en adelante): dosis continua =
     porcentaje en disponibilidades antes del primer escalon; event study
     dosis x semana con efectos fijos de fondo y semana, cluster por fondo;
     heterogeneidad por billetera (fija a abril de 2024).
  D. Entradas de billeteras como eventos (stacked DiD): flujos y PN del
     fondo alrededor de cada inicio de vinculo de saldo remunerado, contra
     fondos todavia sin billetera.

Uso: python Code/analysis/explora_outcomes.py
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "Data" / "processed" / "FondosCNV" / "panel_fondo_semana.parquet"
VINC = ROOT / "Data" / "crosswalks" / "psp_fci_vinculos.csv"
DUMMY = ROOT / "Data" / "crosswalks" / "psp_fondo_semana.csv"
FIG = ROOT / "Code" / "output" / "figuras" / "explora"
TAB = ROOT / "Code" / "output" / "tablas" / "explora"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#888888", "axes.linewidth": 0.6,
                     "savefig.dpi": 170, "pdf.fonttype": 42})
ROJO, GRIS, AZUL, VERDE = "#8b1a1a", "#555555", "#1f4e79", "#2e6b3a"

NORMAS = {"A 7429\nene-22": "2022-01-01", "A 7611\nsep-22": "2022-09-22", "A 7825\nago-23": "2023-08-25",
          "10%\nabr-24": "2024-04-15", "15%\nmay-24": "2024-05-15", "20%\nnov-24": "2024-11-01",
          "30/40%\nago-25": "2025-08-01"}
TRAT_2022 = {956: "Mercado Fondo", 577: "SBS Ahorro Pesos"}

OUTCOMES = {"lpn": "log PN", "flujo_rel": "flujo neto, % del PN previo", "tna_bruta": "TNA bruta, %",
            "fee_medio": "honorarios, % anual", "pct_disponibilidades": "disponibilidades, % cartera",
            "pct_plazo_fijo": "plazo fijo, % cartera", "pct_caucion": "caucion, % cartera",
            "n_bancos_pf": "bancos con plazo fijo"}

# ---------------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------------
p = pd.read_parquet(PANEL)
p = p.dropna(subset=["cod_cnv"]).copy()
p["cod_cnv"] = p["cod_cnv"].astype(int)
p = p.sort_values(["cod_cnv", "semana"])
p["pn_prev"] = p.groupby("cod_cnv")["pn"].shift(1)
p["flujo_rel"] = 100 * p["flujo"] / p["pn_prev"]
p.loc[(p["pn_prev"] < 5e8) | p["flujo_rel"].abs().gt(100), "flujo_rel"] = np.nan
p["lpn"] = np.log(p["pn"].where(p["pn"] > 0))
p.loc[(p["tna_bruta"] < 0) | (p["tna_bruta"] > 150), "tna_bruta"] = np.nan
p["mes"] = p["semana"].dt.to_period("M").dt.to_timestamp()

d = pd.read_csv(DUMMY, parse_dates=["semana"])
p = p.merge(d[["cod_cnv", "semana", "psp_any", "psp_any_estricta", "psp_int", "psp_noint"]], on=["cod_cnv", "semana"], how="left")
v = pd.read_csv(VINC, parse_dates=["fecha_inicio", "fecha_fin"])


def ols_fe(df, y, xcols, fe=("cod_cnv", "semana"), cluster="cod_cnv", n_iter=30):
    """OLS con dos efectos fijos por desmediado alternado y errores cluster."""
    dd = df.dropna(subset=[y] + xcols).copy()
    cols = [y] + xcols
    Z = dd[cols].astype(float).copy()
    for _ in range(n_iter):
        for f in fe:
            Z = Z - Z.groupby(dd[f]).transform("mean")
    m = sm.OLS(Z[y], Z[xcols]).fit(cov_type="cluster", cov_kwds={"groups": dd[cluster]})
    return m, dd


# ---------------------------------------------------------------------------
# A. Series largas: tratados de 2022 contra el resto
# ---------------------------------------------------------------------------
def bloque_a():
    ctrl = p[~p.cod_cnv.isin(TRAT_2022)]
    fig, axes = plt.subplots(4, 2, figsize=(11, 12), sharex=True)
    for ax, (y, lab) in zip(axes.ravel(), OUTCOMES.items()):
        g = ctrl.groupby("semana")[y]
        med, q1, q3 = g.median(), g.quantile(0.25), g.quantile(0.75)
        if y == "flujo_rel":   # suavizar: suma movil de 4 semanas
            med, q1, q3 = [s.rolling(4).sum() for s in (med, q1, q3)]
        ax.fill_between(q1.index, q1, q3, color="#cccccc", alpha=0.6, lw=0)
        ax.plot(med.index, med, color=GRIS, lw=1.0, label="otros MM, mediana y p25 a p75")
        for cod, nom, col in [(956, "Mercado Fondo", ROJO), (577, "SBS Ahorro Pesos", AZUL)]:
            s = p[p.cod_cnv == cod].set_index("semana")[y]
            if y == "flujo_rel":
                s = s.rolling(4).sum()
            ax.plot(s.index, s, color=col, lw=1.1, label=nom)
        for k, f in NORMAS.items():
            ax.axvline(pd.Timestamp(f), color="#999999", lw=0.6, ls=":")
        ax.set_title(lab, loc="left", fontsize=9.5)
        ax.grid(axis="y", color="#e5e5e5", lw=0.5)
    for ax in axes[0]:
        for k, f in NORMAS.items():
            ax.text(pd.Timestamp(f), ax.get_ylim()[1], k, fontsize=6, ha="center", va="bottom", color="#666666")
    axes[0, 0].legend(frameon=False, fontsize=8, loc="lower right")
    fig.suptitle("Tratados de enero de 2022 contra los demas money markets, 2020 a 2026", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "A_series_tratados_2022.pdf"); fig.savefig(FIG / "A_series_tratados_2022.png")
    plt.close(fig)

    # lo mismo con el grupo billetera (dummy, variable en el tiempo) contra el resto
    fig, axes = plt.subplots(4, 2, figsize=(11, 12), sharex=True)
    for ax, (y, lab) in zip(axes.ravel(), OUTCOMES.items()):
        for val, col, nom in [(0, GRIS, "sin billetera"), (1, ROJO, "con billetera (dummy)")]:
            g = p[p.psp_any == val].groupby("semana")[y]
            med = g.median()
            if y == "flujo_rel":
                med = med.rolling(4).sum()
            ax.plot(med.index, med, color=col, lw=1.1, label=nom + ", mediana")
        for k, f in NORMAS.items():
            ax.axvline(pd.Timestamp(f), color="#999999", lw=0.6, ls=":")
        ax.set_title(lab, loc="left", fontsize=9.5)
        ax.grid(axis="y", color="#e5e5e5", lw=0.5)
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle("Fondos con y sin billetera (dummy semanal), medianas", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "A_series_dummy_billetera.pdf"); fig.savefig(FIG / "A_series_dummy_billetera.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
# B. A 7429: DiD con dos tratados fijos e inferencia por permutacion
# ---------------------------------------------------------------------------
def bloque_b(n_perm=500, seed=7):
    t0 = pd.Timestamp("2022-01-01")
    ini, fin = pd.Timestamp("2021-04-01"), pd.Timestamp("2022-09-30")   # termina antes de la mudanza de Uala
    m = p[(p.mes >= ini) & (p.mes <= fin)].copy()
    # muestra: fondos presentes en todo 2021 (evita entradas y salidas)
    pres = m[m.mes < t0].groupby("cod_cnv")["semana"].count()
    m = m[m.cod_cnv.isin(pres[pres >= 30].index)]
    m["trat"] = m.cod_cnv.isin(TRAT_2022).astype(int)
    m["post"] = (m.mes >= t0).astype(int)
    # agregacion mensual: PN de fin de mes, flujos sumados, carteras promedio
    agg = {"lpn": "last", "flujo_rel": "sum", "tna_bruta": "mean", "fee_medio": "mean",
           "pct_disponibilidades": "mean", "pct_plazo_fijo": "mean", "pct_caucion": "mean", "n_bancos_pf": "mean"}
    mm = m.groupby(["cod_cnv", "mes", "trat", "post"]).agg(agg).reset_index()
    mm["k"] = ((mm.mes.dt.year - 2022) * 12 + mm.mes.dt.month - 1).astype(int)   # 0 = ene-2022
    rng = np.random.default_rng(seed)
    controles = sorted(set(mm.cod_cnv) - set(TRAT_2022))
    adoptan_despues = set(v[(v.tipo_vinculo == "saldo_remunerado") & (v.fecha_inicio > t0) & (v.fecha_inicio <= fin)].cod_cnv)

    filas, curvas = [], {}
    for y in OUTCOMES:
        base = mm.dropna(subset=[y])
        for muestra, dd in [("todos", base), ("sin adoptantes 2022", base[~base.cod_cnv.isin(adoptan_despues)])]:
            def did(dd, trat_ids):
                d2 = dd.copy(); d2["T"] = d2.cod_cnv.isin(trat_ids).astype(float); d2["TP"] = d2["T"] * d2["post"]
                mod, _ = ols_fe(d2, y, ["TP"], fe=("cod_cnv", "mes"))
                return mod.params["TP"]
            b = did(dd, set(TRAT_2022))
            perm = []
            for _ in range(n_perm):
                ids = set(rng.choice(controles, 2, replace=False))
                try:
                    perm.append(did(dd, ids))
                except Exception:
                    pass
            perm = np.array(perm)
            pval = (np.abs(perm) >= abs(b)).mean()
            filas.append(dict(outcome=y, muestra=muestra, beta_did=round(b, 3), p_permutacion=round(pval, 3),
                              n_fondos=dd.cod_cnv.nunique(), n_perm=len(perm)))
            if muestra == "todos":
                # event study mensual, referencia dic-2021 (k = -1)
                d2 = dd.copy(); d2["T"] = d2.cod_cnv.isin(TRAT_2022).astype(float)
                ks = sorted(k for k in d2.k.unique() if k != -1)
                for k in ks:
                    d2[f"ev_{k}"] = d2["T"] * (d2.k == k)
                mod, _ = ols_fe(d2, y, [f"ev_{k}" for k in ks], fe=("cod_cnv", "mes"))
                curvas[y] = pd.DataFrame({"k": ks, "beta": [mod.params[f"ev_{k}"] for k in ks],
                                          "se": [mod.bse[f"ev_{k}"] for k in ks]})
    tab = pd.DataFrame(filas)
    tab.to_csv(TAB / "B_a7429_did.csv", index=False)

    fig, axes = plt.subplots(4, 2, figsize=(11, 11), sharex=True)
    for ax, (y, lab) in zip(axes.ravel(), OUTCOMES.items()):
        c = curvas[y]
        ax.axhline(0, color="#888888", lw=0.5); ax.axvline(-0.5, color="#888888", lw=0.7, ls="--")
        ax.errorbar(c.k, c.beta, yerr=1.96 * c.se, fmt="o", ms=3, color=ROJO, ecolor="#bbbbbb", capsize=2, lw=1)
        ax.set_title(lab, loc="left", fontsize=9.5); ax.grid(axis="y", color="#e5e5e5", lw=0.5)
    for ax in axes[-1]:
        ax.set_xlabel("meses desde enero de 2022")
    fig.suptitle("A 7429: event study mensual, Mercado Fondo y SBS Ahorro Pesos contra el resto (EF fondo y mes; referencia dic-2021)",
                 x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(FIG / "B_a7429_event_study.pdf"); fig.savefig(FIG / "B_a7429_event_study.png")
    plt.close(fig)
    return tab


# ---------------------------------------------------------------------------
# C. Escalones de encaje al FCI: dosis continua
# ---------------------------------------------------------------------------
def bloque_c(t0=pd.Timestamp("2024-04-15"), ini="2023-10-01", fin="2025-03-31", nombre="2024"):
    w = p[(p.semana >= ini) & (p.semana <= fin)].copy()
    pre = w[(w.semana < t0) & (w.semana >= t0 - pd.Timedelta(weeks=8))]
    dosis = pre.groupby("cod_cnv")["pct_disponibilidades"].mean().rename("dosis")
    bill = pre.groupby("cod_cnv")["psp_any"].max().rename("bill_pre")   # fija ex ante
    pres = w[w.semana < t0].groupby("cod_cnv")["semana"].count()
    w = w[w.cod_cnv.isin(pres[pres >= 20].index)].merge(dosis, on="cod_cnv").merge(bill, on="cod_cnv")
    w["dosis"] = w["dosis"] / 10          # por cada 10 puntos de cartera en disponibilidades
    w["k"] = ((w.semana - t0).dt.days // 7).astype(int)
    w["post"] = (w.k >= 0).astype(int)
    w["mes_k"] = (w.k // 4)               # bloques de 4 semanas para el event study

    filas, curvas = [], {}
    for y in OUTCOMES:
        dd = w.dropna(subset=[y, "dosis"]).copy()
        dd["DP"] = dd.dosis * dd.post
        mod, _ = ols_fe(dd, y, ["DP"])
        dd["DPB"] = dd.DP * dd.bill_pre; dd["PB"] = dd.post * dd.bill_pre
        mod2, _ = ols_fe(dd, y, ["DP", "DPB", "PB"])
        filas.append(dict(outcome=y, beta_dosis_post=round(mod.params["DP"], 3), se=round(mod.bse["DP"], 3),
                          beta_dosis_post_billetera=round(mod2.params["DPB"], 3), se_b=round(mod2.bse["DPB"], 3),
                          beta_post_billetera=round(mod2.params["PB"], 3), se_pb=round(mod2.bse["PB"], 3),
                          n_fondos=dd.cod_cnv.nunique(), n_billetera=int(dd.groupby("cod_cnv").bill_pre.max().sum())))
        ks = sorted(k for k in dd.mes_k.unique() if k != -1)
        for k in ks:
            dd[f"ev_{k}"] = dd.dosis * (dd.mes_k == k)
        mod3, _ = ols_fe(dd, y, [f"ev_{k}" for k in ks])
        curvas[y] = pd.DataFrame({"k": ks, "beta": [mod3.params[f"ev_{k}"] for k in ks], "se": [mod3.bse[f"ev_{k}"] for k in ks]})
    tab = pd.DataFrame(filas)
    tab.to_csv(TAB / f"C_encaje_{nombre}_dosis.csv", index=False)

    fig, axes = plt.subplots(4, 2, figsize=(11, 11), sharex=True)
    for ax, (y, lab) in zip(axes.ravel(), OUTCOMES.items()):
        c = curvas[y]
        ax.axhline(0, color="#888888", lw=0.5); ax.axvline(-0.5, color="#888888", lw=0.7, ls="--")
        ax.errorbar(c.k, c.beta, yerr=1.96 * c.se, fmt="o", ms=3, color=AZUL, ecolor="#bbbbbb", capsize=2, lw=1)
        ax.set_title(lab, loc="left", fontsize=9.5); ax.grid(axis="y", color="#e5e5e5", lw=0.5)
    for ax in axes[-1]:
        ax.set_xlabel(f"bloques de 4 semanas desde {t0.date()}")
    fig.suptitle(f"Encaje al FCI ({nombre}): efecto por cada 10 puntos de cartera en disponibilidades antes del escalon (EF fondo y semana, cluster fondo)",
                 x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / f"C_encaje_{nombre}_event_study.pdf"); fig.savefig(FIG / f"C_encaje_{nombre}_event_study.png")
    plt.close(fig)

    # dispersión de la dosis, con los fondos de billetera marcados
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    dz = w.groupby("cod_cnv").agg(dosis=("dosis", "first"), bill=("bill_pre", "first"), pn=("pn", "last"), fondo=("fondo", "last"))
    ax.scatter(dz.dosis * 10, np.log10(dz.pn.clip(lower=1e8)), s=14, color=np.where(dz.bill == 1, ROJO, GRIS))
    for r in dz[dz.bill == 1].itertuples():
        ax.annotate(r.fondo[:18], (r.dosis * 10, np.log10(max(r.pn, 1e8))), fontsize=6.5, xytext=(3, 2), textcoords="offset points", color=ROJO)
    ax.set_xlabel("disponibilidades, % de la cartera, 8 semanas previas"); ax.set_ylabel("log10 PN")
    ax.set_title(f"Dosis antes del escalon de {nombre}; en rojo los fondos con billetera", loc="left", fontsize=9.5)
    fig.tight_layout(); fig.savefig(FIG / f"C_encaje_{nombre}_dosis.png"); plt.close(fig)
    return tab


# ---------------------------------------------------------------------------
# D. Entradas de billeteras como eventos (stacked)
# ---------------------------------------------------------------------------
def bloque_d(H=16):
    ev = v[(v.tipo_vinculo == "saldo_remunerado") & (v.tipo_fecha_inicio != "observada")].copy()
    # un evento por fondo: el primer inicio con fecha dura
    ev = ev.sort_values("fecha_inicio").drop_duplicates("cod_cnv")
    ev = ev[ev.fecha_inicio >= pd.Timestamp("2020-04-01")]
    primera_bill = v.groupby("cod_cnv")["fecha_inicio"].min()
    stack = []
    for e in ev.itertuples():
        t0 = e.fecha_inicio
        w = p[(p.semana >= t0 - pd.Timedelta(weeks=H)) & (p.semana <= t0 + pd.Timedelta(weeks=H))].copy()
        w["k"] = ((w.semana - t0).dt.days // 7).astype(int)
        # controles: fondos sin billetera hasta t0 + H
        limpio = [c for c in w.cod_cnv.unique() if c not in primera_bill.index or primera_bill[c] > t0 + pd.Timedelta(weeks=H)]
        w = w[(w.cod_cnv == e.cod_cnv) | w.cod_cnv.isin(limpio)]
        w["T"] = (w.cod_cnv == e.cod_cnv).astype(float); w["evento"] = e.cod_cnv
        w["uid"] = w.evento.astype(str) + "_" + w.cod_cnv.astype(str)
        w["ut"] = w.evento.astype(str) + "_" + w.semana.dt.strftime("%Y%m%d")
        stack.append(w)
    s = pd.concat(stack)
    curvas, filas = {}, []
    for y in ["flujo_rel", "lpn", "pct_disponibilidades", "tna_bruta", "fee_medio"]:
        dd = s.dropna(subset=[y]).copy()
        ks = sorted(k for k in dd.k.unique() if k != -1)
        for k in ks:
            dd[f"ev_{k}"] = dd["T"] * (dd.k == k)
        mod, _ = ols_fe(dd, y, [f"ev_{k}" for k in ks], fe=("uid", "ut"), cluster="cod_cnv")
        curvas[y] = pd.DataFrame({"k": ks, "beta": [mod.params[f"ev_{k}"] for k in ks], "se": [mod.bse[f"ev_{k}"] for k in ks]})
        dd["TP"] = dd["T"] * (dd.k >= 0)
        mod2, _ = ols_fe(dd, y, ["TP"], fe=("uid", "ut"), cluster="cod_cnv")
        filas.append(dict(outcome=y, beta_post=round(mod2.params["TP"], 3), se=round(mod2.bse["TP"], 3), n_eventos=len(ev)))
    pd.DataFrame(filas).to_csv(TAB / "D_entradas_billetera.csv", index=False)
    ev[["billetera", "fondo", "cod_cnv", "fecha_inicio", "tipo_fecha_inicio"]].to_csv(TAB / "D_eventos.csv", index=False)

    fig, axes = plt.subplots(2, 3, figsize=(11, 6), sharex=True)
    for ax, (y, c) in zip(axes.ravel(), curvas.items()):
        ax.axhline(0, color="#888888", lw=0.5); ax.axvline(-0.5, color="#888888", lw=0.7, ls="--")
        ax.errorbar(c.k, c.beta, yerr=1.96 * c.se, fmt="o", ms=2.5, color=VERDE, ecolor="#bbbbbb", capsize=1.5, lw=0.8)
        ax.set_title(OUTCOMES[y], loc="left", fontsize=9.5); ax.grid(axis="y", color="#e5e5e5", lw=0.5)
    axes[-1, -1].axis("off")
    for ax in axes[-1]:
        ax.set_xlabel("semanas desde la entrada de la billetera")
    fig.suptitle(f"Entrada de una billetera al fondo: {len(ev)} eventos con fecha dura, controles sin billetera (stacked, EF fondo x evento y semana x evento)",
                 x=0.01, ha="left", fontsize=10)
    fig.tight_layout(); fig.savefig(FIG / "D_entradas_event_study.pdf"); fig.savefig(FIG / "D_entradas_event_study.png"); plt.close(fig)
    return pd.DataFrame(filas)


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    bloque_a()
    print("B. A 7429, DiD con permutacion\n", bloque_b().to_string(index=False))
    print("\nC. Encaje 2024\n", bloque_c().to_string(index=False))
    print("\nC. Encaje 2025\n", bloque_c(t0=pd.Timestamp("2025-08-01"), ini="2025-02-01", fin="2026-03-31", nombre="2025").to_string(index=False))
    print("\nD. Entradas de billeteras\n", bloque_d().to_string(index=False))
