"""
07_planilla_vs_vinculos.py

Barrido D. Cruza los vinculos billetera x fondo x clase (psp_fci_vinculos.csv)
con las planillas semanales de la CNV (panel_clase_dia.parquet, desde el
2-ene-2020). Dos salidas en Data/crosswalks/:

  vinculos_vs_planilla.csv   una fila por vinculo: fecha propia contra alta y
                             baja de la clase en planilla, PN al inicio, veredicto
  clases_huerfanas.csv       clases con patrimonio que ningun vinculo cubre,
                             con los convenios y hechos relevantes cercanos al
                             alta para orientar la busqueda de la billetera

No modifica evidencias ni vinculos: lo que surja de aca se carga a mano en
05_evidencias_psp.py con su cita y su fuente, como el resto.

Uso: python Code/build/FondosCNV/07_planilla_vs_vinculos.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
CW = ROOT / "Data" / "crosswalks"
RAW = ROOT / "Data" / "raw" / "FondosCNV" / "vinculos_psp"
PROC = ROOT / "Data" / "processed" / "FondosCNV"

INICIO_PLANILLA = pd.Timestamp("2020-01-02")   # primera planilla disponible
VENTANA = pd.Timedelta(days=120)                 # busqueda de convenios y HR alrededor del alta
UMBRAL_PN = 5e9                                  # pesos; por debajo no vale la pena auditar


def norm_clase(x):
    if pd.isna(x) or str(x).strip() == "":
        return ""
    return str(x).strip()


# ---------------------------------------------------------------------------
# Planillas: primera y ultima fecha con PN > 0 por (cod_cnv, clase)
# ---------------------------------------------------------------------------
panel = pd.read_parquet(PROC / "panel_clase_dia.parquet",
                        columns=["cod_cnv", "cod_cafci", "fondo", "clase", "gerente", "fecha", "pn"])
panel = panel.dropna(subset=["cod_cnv"]).copy()
panel["cod_cnv"] = panel["cod_cnv"].astype(int)
panel["clase"] = panel["clase"].map(norm_clase)
panel["fecha"] = pd.to_datetime(panel["fecha"])
FIN_PANEL = panel["fecha"].max()

con_pn = panel[panel["pn"] > 0]
clases = (con_pn.groupby(["cod_cnv", "clase"])
          .agg(fondo=("fondo", "last"), cod_cafci=("cod_cafci", "last"), gerente=("gerente", "last"),
               primera_pn=("fecha", "min"), ultima_pn=("fecha", "max"),
               pn_max=("pn", "max"), pn_ult=("pn", "last"))
          .reset_index())
clases["censurada_izq"] = clases["primera_pn"] <= INICIO_PLANILLA
inicio_fondo = con_pn.groupby("cod_cnv")["fecha"].min().to_dict()

# PN total del fondo por fecha, para medir el peso de cada clase
pn_fondo = panel.groupby(["cod_cnv", "fecha"])["pn"].sum().rename("pn_fondo").reset_index()


def pn_en(cod, clase, fecha, dias=10):
    """PN de la clase en la primera planilla a partir de fecha (hasta `dias` despues)."""
    s = con_pn[(con_pn.cod_cnv == cod) & (con_pn.clase == clase) &
               (con_pn.fecha >= fecha) & (con_pn.fecha <= fecha + pd.Timedelta(days=dias))]
    return s.sort_values("fecha")["pn"].iloc[0] if len(s) else np.nan


def clases_activas(cod, desde, hasta):
    """Clases del fondo con PN > 0 en la ventana, con su participacion promedio."""
    s = con_pn[(con_pn.cod_cnv == cod) & (con_pn.fecha >= desde) & (con_pn.fecha <= hasta)]
    if not len(s):
        return ""
    tot = s.groupby("fecha")["pn"].transform("sum")
    part = (s.assign(part=s["pn"] / tot).groupby("clase")["part"].mean().sort_values(ascending=False))
    return "; ".join(f"{c or '(unica)'} {p:.0%}" for c, p in part.items())


# ---------------------------------------------------------------------------
# Paso 1: cada vinculo contra la planilla
# ---------------------------------------------------------------------------
vinc = pd.read_csv(CW / "psp_fci_vinculos.csv")
vinc["clase"] = vinc["clase"].map(norm_clase)
for c in ["fecha_inicio", "fecha_fin"]:
    vinc[c] = pd.to_datetime(vinc[c])

filas = []
for _, v in vinc.iterrows():
    cod = int(v.cod_cnv)
    r = dict(billetera=v.billetera, fondo=v.fondo, cod_cnv=cod, clase=v.clase,
             fecha_inicio=v.fecha_inicio.date(), tipo_fecha_inicio=v.tipo_fecha_inicio,
             fecha_fin=v.fecha_fin.date() if pd.notna(v.fecha_fin) else "",
             tipo_fecha_fin=v.tipo_fecha_fin if pd.notna(v.tipo_fecha_fin) else "",
             nivel=v.nivel, evidencias=v.evidencias)
    hasta = v.fecha_fin if pd.notna(v.fecha_fin) else FIN_PANEL

    if v.clase == "":
        # el vinculo no identifica clase: se informa que clases tenian dinero en la vigencia
        r.update(alta_planilla="", baja_planilla="", dif_inicio_dias="", pn_inicio="", pn_max="",
                 clases_activas=clases_activas(cod, v.fecha_inicio, hasta),
                 veredicto="sin clase: no se puede fechar por planilla")
        filas.append(r)
        continue

    m = clases[(clases.cod_cnv == cod) & (clases.clase == v.clase)]
    if not len(m):
        r.update(alta_planilla="", baja_planilla="", dif_inicio_dias="", pn_inicio="", pn_max="",
                 clases_activas=clases_activas(cod, v.fecha_inicio, hasta),
                 veredicto="clase sin PN en toda la planilla: el vinculo no opero")
        filas.append(r)
        continue

    m = m.iloc[0]
    dif = (m.primera_pn - v.fecha_inicio).days
    notas = []
    # tramos de un mismo vinculo partidos por un cambio de gerente: el alta y la
    # baja de planilla se juzgan sobre el primero y el ultimo tramo
    mismos = vinc[(vinc.billetera == v.billetera) & (vinc.cod_cnv == v.cod_cnv) & (vinc.clase == v.clase)]
    continua_antes = ((mismos.fecha_fin >= v.fecha_inicio - pd.Timedelta(days=7)) &
                      (mismos.fecha_fin < v.fecha_inicio)).any()
    continua_despues = pd.notna(v.fecha_fin) and ((mismos.fecha_inicio > v.fecha_fin) &
                                                  (mismos.fecha_inicio <= v.fecha_fin + pd.Timedelta(days=7))).any()
    if continua_antes:
        notas.append("tramo que continua uno anterior: el alta se juzga en el primer tramo")
    elif m.censurada_izq:
        notas.append("clase con PN desde la primera planilla (ene-2020): alta censurada")
        if v.fecha_inicio > INICIO_PLANILLA:
            notas.append(f"la clase ya tenia dinero {-dif} dias antes del inicio fijado")
    elif dif < 0:
        if v.tipo_fecha_inicio in ("observada", "prensa"):
            notas.append(f"alta de planilla {-dif} dias antes de la captura: adelantar inicio a planilla_alta")
        else:
            notas.append(f"alta de planilla {-dif} dias antes del {v.tipo_fecha_inicio}: revisar, "
                         "la clase tenia dinero antes de la fecha dura")
    elif dif == 0:
        notas.append("alta de planilla coincide con el inicio")
    else:
        notas.append(f"la clase recibe dinero {dif} dias despues del {v.tipo_fecha_inicio}")
        if dif > 90:
            notas.append("rezago mayor a 90 dias: el inicio documental no es el operativo")

    if continua_despues:
        notas.append("el tramo siguiente continua el vinculo: la baja se juzga en el ultimo tramo")
    elif pd.notna(v.fecha_fin):
        if m.ultima_pn < v.fecha_fin - pd.Timedelta(days=7):
            notas.append(f"la clase queda en cero el {m.ultima_pn.date()}, antes del fin fijado")
        elif m.ultima_pn > v.fecha_fin + pd.Timedelta(days=14):
            notas.append(f"la clase sigue con PN hasta {m.ultima_pn.date()}, despues del fin fijado")
    elif m.ultima_pn < FIN_PANEL - pd.Timedelta(days=14):
        notas.append(f"sin fin fijado pero la clase esta en cero desde {m.ultima_pn.date()}: posible fin")

    r.update(alta_planilla=m.primera_pn.date(), baja_planilla=m.ultima_pn.date(),
             dif_inicio_dias=dif, pn_inicio=round(pn_en(cod, v.clase, v.fecha_inicio) / 1e6, 1),
             pn_max=round(m.pn_max / 1e6, 1), clases_activas="", veredicto="; ".join(notas))
    filas.append(r)

out1 = pd.DataFrame(filas)
out1.to_csv(CW / "vinculos_vs_planilla.csv", index=False)

# ---------------------------------------------------------------------------
# Paso 2: clases con dinero que ningun vinculo cubre
# ---------------------------------------------------------------------------
lfc = pd.read_csv(CW / "fondos_cnv_lfc.csv").dropna(subset=["cod_cnv"])
lfc["cod_cnv"] = lfc["cod_cnv"].astype(int)
cod2lfc = dict(zip(lfc.cod_cnv, lfc.lfc))

regl = pd.read_csv(CW / "psp_clases_reglamento.csv")
regl["clase"] = regl["clase"].map(norm_clase)
regl_set = {(int(a), b): c for a, b, c in zip(regl.cod_cnv, regl.clase, regl.primera_res)}

cubiertas = {(int(a), b) for a, b in zip(vinc.cod_cnv, vinc.clase) if b != ""}
fondos_sin_clase = {int(a) for a, b in zip(vinc.cod_cnv, vinc.clase) if b == ""}

# convenios por fondo y fecha
cp = pd.read_csv(RAW / "convenios_presentaciones.csv")
cf = pd.read_csv(RAW / "convenios_fondos.csv")
cp["fecha_convenio"] = pd.to_datetime(cp["fecha_convenio"], errors="coerce")
cp["fecha_pres"] = pd.to_datetime(cp["fecha_pres"], errors="coerce")
cp["fecha_ref"] = cp["fecha_convenio"].fillna(cp["fecha_pres"])
# fila_pres es el numero de fila (desde 1) en convenios_presentaciones.csv
cf["idx"] = cf["fila_pres"] - 1
cf["cod_cnv"] = pd.to_numeric(cf["cod_cnv"], errors="coerce")
cf = cf.dropna(subset=["cod_cnv"]).astype({"cod_cnv": int})
conv = cf.merge(cp[["razon_social", "tipo", "fecha_ref"]], left_on="idx", right_index=True, how="left")
conv = conv.dropna(subset=["fecha_ref"])

# hechos relevantes con fecha de presentacion
hr = pd.DataFrame(json.load(open(RAW / "hechos_relevantes_texto.json")))
fp = pd.read_csv(RAW / "fondos_presentaciones.csv")
fp["fecha_pres"] = pd.to_datetime(fp["fecha_pres"], errors="coerce")
hr = hr.merge(fp[["guid", "fecha_pres", "desc_ficha"]].drop_duplicates("guid").rename(columns={"guid": "guid_pres"}),
              on="guid_pres", how="left")


def convenios_cerca(cod, fecha):
    s = conv[(conv.cod_cnv == cod) & ((conv.fecha_ref - fecha).abs() <= VENTANA)]
    s = s.sort_values("fecha_ref")
    return " | ".join(f"{r.fecha_ref.date()} {'susc' if r.tipo == 1 else 'resc'} {r.razon_social}"
                      for r in s.itertuples())


def hr_cerca(cod, fecha):
    l = cod2lfc.get(cod)
    if l is None or "fecha_pres" not in hr.columns:
        return ""
    s = hr[(hr.lfc == l) & ((hr.fecha_pres - fecha).abs() <= VENTANA)].drop_duplicates("guid_pres")
    return " | ".join(f"{r.fecha_pres.date()} {str(r.nombre)[:60]}" for r in s.sort_values("fecha_pres").itertuples())


huer = []
for _, c in clases.iterrows():
    k = (c.cod_cnv, c.clase)
    if k in cubiertas or c.pn_max < UMBRAL_PN:
        continue
    en_regl = k in regl_set
    if not en_regl:
        if c.censurada_izq:
            continue        # clase vieja, sin etiqueta PSP: no es candidata
        if "27.743" in c.clase or "27743" in c.clase:
            continue        # clases del blanqueo de 2024, nada que ver con billeteras
        if c.primera_pn <= inicio_fondo[c.cod_cnv] + pd.Timedelta(days=30):
            continue        # la clase nace con el fondo: no es una clase agregada para un canal
    peso = pn_fondo[(pn_fondo.cod_cnv == c.cod_cnv) & (pn_fondo.fecha == c.ultima_pn)]["pn_fondo"]
    huer.append(dict(
        cod_cnv=c.cod_cnv, lfc=cod2lfc.get(c.cod_cnv, ""), fondo=c.fondo, clase=c.clase or "(unica)",
        gerente=c.gerente, alta_planilla=c.primera_pn.date(),
        censurada="si" if c.censurada_izq else "no",
        baja_planilla=c.ultima_pn.date() if c.ultima_pn < FIN_PANEL - pd.Timedelta(days=14) else "",
        pn_max_mm=round(c.pn_max / 1e6, 0), pn_ult_mm=round(c.pn_ult / 1e6, 0),
        part_fondo_ult=round(c.pn_ult / peso.iloc[0], 3) if len(peso) and peso.iloc[0] > 0 else np.nan,
        clase_psp_reglamento=regl_set.get(k, ""),
        fondo_con_vinculo_sin_clase="si" if c.cod_cnv in fondos_sin_clase else "no",
        convenios_cerca_alta=convenios_cerca(c.cod_cnv, c.primera_pn),
        hr_cerca_alta=hr_cerca(c.cod_cnv, c.primera_pn)))

out2 = pd.DataFrame(huer).sort_values("pn_max_mm", ascending=False)
out2.to_csv(CW / "clases_huerfanas.csv", index=False)

pd.set_option("display.width", 250, "display.max_colwidth", 110)
print(f"planillas hasta {FIN_PANEL.date()}; {len(clases)} clases con PN; {len(vinc)} vinculos\n")
print(out1[["billetera", "fondo", "clase", "fecha_inicio", "tipo_fecha_inicio", "alta_planilla",
            "dif_inicio_dias", "pn_inicio", "veredicto"]].to_string(index=False))
print(f"\n{len(out2)} clases huerfanas (PN max > {UMBRAL_PN/1e9:.0f} mil millones)")
print(out2[["fondo", "clase", "alta_planilla", "censurada", "baja_planilla", "pn_max_mm",
            "part_fondo_ult", "clase_psp_reglamento", "fondo_con_vinculo_sin_clase"]].to_string(index=False))
