"""
04_dummy_psp.py

Dummy fondo x semana de relacion vigente con una billetera o PSP.

Lee Data/crosswalks/psp_fci_vinculos.csv (una fila por spell billetera x
fondo x clase, con fecha_inicio, fecha_fin y tipo_vinculo) y el panel fondo
x semana, y escribe Data/crosswalks/psp_fondo_semana.csv con:

  cod_cnv, semana (cierre viernes, W-FRI)
  psp_any          1 si hay al menos un vinculo de saldo remunerado vigente
                   esa semana, con cualquier tipo de fecha de inicio
  psp_noint        1 si hay un vinculo de saldo remunerado vigente con
                   integrado = 0
  psp_int          idem con integrado = 1
  n_vinculos       cantidad de vinculos de saldo remunerado vigentes
  psp_any_estricta 1 si hay un vinculo de saldo remunerado vigente cuyo
                   inicio es de tipo convenio, planilla o hecho relevante
                   (no cuenta los inicios "observados" en TyC o Wayback,
                   que son cotas superiores)
  psp_any_amplia   1 si hay cualquier vinculo vigente, incluidos los de
                   oferta de inversion (la billetera coloca el fondo pero
                   no hay evidencia de que invierta el saldo de la cuenta)

Regla de vigencia: el vinculo esta vigente en la semana w si
fecha_inicio <= viernes(w) y (fecha_fin vacia o fecha_fin >= lunes(w)).
Un vinculo sin fecha_inicio no cuenta.

Se corre desde esta carpeta:  python 04_dummy_psp.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

from fondoscnv import raiz_repo

ROOT = raiz_repo(Path(__file__).resolve().parent)
VINCULOS = ROOT / "Data" / "crosswalks" / "psp_fci_vinculos.csv"
PANEL = ROOT / "Data" / "processed" / "FondosCNV" / "panel_fondo_semana.parquet"
SALIDA = ROOT / "Data" / "crosswalks" / "psp_fondo_semana.csv"

INICIOS_ESTRICTOS = {"convenio", "planilla_alta", "planilla_salto", "hecho_relevante"}


def main() -> None:
    v = pd.read_csv(VINCULOS, dtype={"cod_cnv": "Int64"})
    v["fecha_inicio"] = pd.to_datetime(v["fecha_inicio"], errors="coerce")
    v["fecha_fin"] = pd.to_datetime(v["fecha_fin"], errors="coerce")
    v = v[v["fecha_inicio"].notna() & v["cod_cnv"].notna()].copy()
    v["integrado"] = v["integrado"].fillna(0).astype(int)
    v["estricto"] = v["tipo_fecha_inicio"].isin(INICIOS_ESTRICTOS)
    v["saldo"] = v["tipo_vinculo"].eq("saldo_remunerado")

    panel = pd.read_parquet(PANEL, columns=["cod_cnv", "semana"])
    panel["cod_cnv"] = panel["cod_cnv"].astype(int)
    semanas = panel[["cod_cnv", "semana"]].drop_duplicates()
    semanas["lunes"] = semanas["semana"] - pd.Timedelta(days=4)

    filas = []
    for cod, g in semanas.groupby("cod_cnv"):
        vv = v[v["cod_cnv"] == cod]
        viernes = g["semana"].to_numpy()
        lunes = g["lunes"].to_numpy()
        n = np.zeros(len(g), dtype=int)
        noint = np.zeros(len(g), dtype=int)
        integ = np.zeros(len(g), dtype=int)
        estr = np.zeros(len(g), dtype=int)
        amplia = np.zeros(len(g), dtype=int)
        for _, r in vv.iterrows():
            fin = r["fecha_fin"] if pd.notna(r["fecha_fin"]) else pd.Timestamp.max
            vig = (r["fecha_inicio"] <= viernes) & (fin >= lunes)
            amplia |= vig
            if not r["saldo"]:
                continue
            n += vig
            if r["integrado"] == 1:
                integ |= vig
            else:
                noint |= vig
            if r["estricto"]:
                estr |= vig
        out = g[["cod_cnv", "semana"]].copy()
        out["psp_any"] = (n > 0).astype(int)
        out["psp_noint"] = noint
        out["psp_int"] = integ
        out["n_vinculos"] = n
        out["psp_any_estricta"] = estr
        out["psp_any_amplia"] = amplia
        filas.append(out)

    res = pd.concat(filas).sort_values(["cod_cnv", "semana"])
    res["semana"] = res["semana"].dt.strftime("%Y-%m-%d")
    res.to_csv(SALIDA, index=False)

    # Resumen por semestre para la nota
    r = res.copy()
    r["semana"] = pd.to_datetime(r["semana"])
    r["semestre"] = r["semana"].dt.year.astype(str) + "S" + ((r["semana"].dt.month > 6) + 1).astype(str)
    fondos_con = lambda col: (col, lambda s: r.loc[s.index][s == 1]["cod_cnv"].nunique())
    cob = r.groupby("semestre").agg(
        fondos=("cod_cnv", "nunique"),
        psp_any=fondos_con("psp_any"),
        psp_noint=fondos_con("psp_noint"),
        psp_int=fondos_con("psp_int"),
        psp_estricta=fondos_con("psp_any_estricta"),
        psp_amplia=fondos_con("psp_any_amplia"),
    )
    print(f"{len(res)} filas, {res.cod_cnv.nunique()} fondos -> {SALIDA.relative_to(ROOT)}")
    print(cob.to_string())


if __name__ == "__main__":
    main()
