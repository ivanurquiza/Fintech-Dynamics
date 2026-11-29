"""
08_excel_datos.py

Arma el Excel con los datos del proyecto para compartir:
Data/processed/FondosCNV/fondos_billeteras_datos.xlsx

Tabs:
  diccionario     que es cada tab y que mide cada variable
  panel_fondo_semana    fondo x semana (cierre viernes), con la dummy de billetera
  panel_clase_semana    clase x semana
  vinculos        una fila por vinculo billetera x fondo x clase, con fechas
  evidencias      una fila por documento que sostiene un vinculo, con cita y URL
  normas          cronologia de las comunicaciones del BCRA
  ipc             IPC nacional mensual del INDEC, para deflactar

Sin formulas: son datos. Encabezados en castellano con la unidad en el nombre.

Uso: python Code/build/FondosCNV/08_excel_datos.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[3]
PROC = ROOT / "Data" / "processed" / "FondosCNV"
CW = ROOT / "Data" / "crosswalks"
SALIDA = PROC / "fondos_billeteras_datos.xlsx"

FUENTE_PLANILLA = "Planilla diaria de la CNV"
FUENTE_CARTERA = "Cartera semanal de la CNV"
FUENTE_AIF = "Autopista de la Informacion Financiera (CNV)"
FUENTE_TYC = "Terminos y condiciones historicos de la billetera"

# ---------------------------------------------------------------------------
# fondo x semana
# ---------------------------------------------------------------------------
f = pd.read_parquet(PROC / "panel_fondo_semana.parquet")
f = f.dropna(subset=["cod_cnv"]).copy(); f["cod_cnv"] = f["cod_cnv"].astype(int)
f = f.sort_values(["cod_cnv", "semana"])
f["pn_prev"] = f.groupby("cod_cnv")["pn"].shift(1)
f["flujo_pct"] = 100 * f["flujo"] / f["pn_prev"]
f.loc[(f["pn_prev"] <= 0) | f["flujo_pct"].abs().gt(100), "flujo_pct"] = np.nan

d = pd.read_csv(CW / "psp_fondo_semana.csv", parse_dates=["semana"])
f = f.merge(d, on=["cod_cnv", "semana"], how="left")

v = pd.read_csv(CW / "psp_fci_vinculos.csv", parse_dates=["fecha_inicio", "fecha_fin"])
vs = v[v.tipo_vinculo == "saldo_remunerado"]


def billeteras_vigentes(cod, semana):
    lunes = semana - pd.Timedelta(days=4)
    s = vs[(vs.cod_cnv == cod) & (vs.fecha_inicio <= semana) & (vs.fecha_fin.isna() | (vs.fecha_fin >= lunes))]
    return ", ".join(sorted(set(s.billetera)))


f["billeteras"] = [billeteras_vigentes(c, s) if a == 1 else "" for c, s, a in zip(f.cod_cnv, f.semana, f.psp_any.fillna(0))]

fondo_semana = pd.DataFrame({
    "fecha_semana": f.semana.dt.date,
    "codigo_cnv": f.cod_cnv,
    "fondo": f.fondo,
    "sociedad_gerente": f.gerente,
    "sociedad_depositaria": f.depositaria,
    "patrimonio_pesos": f.pn.round(0),
    "flujo_neto_pesos": f.flujo.round(0),
    "flujo_neto_pct_patrimonio": f.flujo_pct.round(3),
    "tna_bruta_pct": f.tna_bruta.round(3),
    "honorarios_pct_anual": f.fee_medio.round(4),
    "dias_habiles_en_la_semana": f.n_dias,
    "cartera_disponibilidades_pct": f.pct_disponibilidades,
    "cartera_plazo_fijo_pct": f.pct_plazo_fijo,
    "cartera_plazo_fijo_uva_pct": f.pct_plazo_fijo_uva,
    "cartera_caucion_pct": f.pct_caucion,
    "cartera_titulos_pct": f.pct_titulos,
    "cartera_otros_fci_pct": f.pct_cuotapartes_fci,
    "cartera_otros_activos_pct": f.pct_otros_activos,
    "cartera_pasivos_pct": f.pct_pasivos,
    "bancos_con_plazo_fijo": f.n_bancos_pf,
    "fecha_cartera": pd.to_datetime(f.cartera_al).dt.date,
    "billetera_vigente": f.psp_any.fillna(0).astype(int),
    "billetera_vigente_fecha_estricta": f.psp_any_estricta.fillna(0).astype(int),
    "billetera_integrada": f.psp_int.fillna(0).astype(int),
    "billetera_no_integrada": f.psp_noint.fillna(0).astype(int),
    "cantidad_billeteras": f.n_vinculos.fillna(0).astype(int),
    "billeteras": f.billeteras,
})

# ---------------------------------------------------------------------------
# clase x semana
# ---------------------------------------------------------------------------
c = pd.read_parquet(PROC / "panel_clase_dia.parquet",
                    columns=["cod_cnv", "clase", "fondo", "gerente", "fecha", "vcp", "ccp", "pn", "fee", "tna_bruta", "flujo", "dias"])
c = c.dropna(subset=["cod_cnv"]).copy(); c["cod_cnv"] = c["cod_cnv"].astype(int)
c["clase"] = c["clase"].fillna("").astype(str).str.strip()
c["semana"] = c["fecha"] + pd.to_timedelta((4 - c["fecha"].dt.weekday) % 7, unit="D")
c = c.sort_values("fecha")
g = c.groupby(["cod_cnv", "clase", "semana"])
cs = g.agg(fondo=("fondo", "last"), gerente=("gerente", "last"), vcp=("vcp", "last"), ccp=("ccp", "last"), pn=("pn", "last"),
           fee=("fee", "mean"), tna_bruta=("tna_bruta", "mean"), flujo=("flujo", "sum"), dias=("dias", "sum")).reset_index()
cs = cs.sort_values(["cod_cnv", "clase", "semana"])
cs["vcp_prev"] = cs.groupby(["cod_cnv", "clase"])["vcp"].shift(1)
cs["pn_prev"] = cs.groupby(["cod_cnv", "clase"])["pn"].shift(1)
cs["rend"] = 100 * (cs.vcp / cs.vcp_prev - 1)
cs["flujo_pct"] = 100 * cs.flujo / cs.pn_prev
cs.loc[(cs.pn_prev <= 0) | cs.flujo_pct.abs().gt(100), "flujo_pct"] = np.nan

cl_vinc = vs[vs.clase.notna()][["cod_cnv", "clase", "billetera", "fecha_inicio", "fecha_fin"]]


def billetera_clase(cod, clase, semana):
    lunes = semana - pd.Timedelta(days=4)
    s = cl_vinc[(cl_vinc.cod_cnv == cod) & (cl_vinc.clase == clase) & (cl_vinc.fecha_inicio <= semana) & (cl_vinc.fecha_fin.isna() | (cl_vinc.fecha_fin >= lunes))]
    return ", ".join(sorted(set(s.billetera)))


claves = set(zip(cl_vinc.cod_cnv, cl_vinc.clase))
cs["billeteras"] = [billetera_clase(a, b, s) if (a, b) in claves else "" for a, b, s in zip(cs.cod_cnv, cs.clase, cs.semana)]

clase_semana = pd.DataFrame({
    "fecha_semana": cs.semana.dt.date,
    "codigo_cnv": cs.cod_cnv,
    "fondo": cs.fondo,
    "clase": cs.clase.replace("", "(unica)"),
    "sociedad_gerente": cs.gerente,
    "patrimonio_pesos": cs.pn.round(0),
    "cuotapartes_cantidad": cs.ccp.round(2),
    "valor_cuotaparte_pesos": cs.vcp.round(4),
    "rendimiento_neto_semanal_pct": cs.rend.round(4),
    "tna_bruta_pct": cs.tna_bruta.round(3),
    "honorarios_pct_anual": cs.fee.round(4),
    "flujo_neto_pesos": cs.flujo.round(0),
    "flujo_neto_pct_patrimonio": cs.flujo_pct.round(3),
    "billetera_en_la_clase": (cs.billeteras != "").astype(int),
    "billeteras": cs.billeteras,
})

# ---------------------------------------------------------------------------
# vinculos, evidencias, normas
# ---------------------------------------------------------------------------
vinculos = v.rename(columns={
    "billetera": "billetera", "entidad_legal": "billetera_razon_social", "cuit_billetera": "billetera_cuit", "fondo": "fondo",
    "cod_cnv": "codigo_cnv", "lfc": "codigo_ficha_cnv", "clase": "clase", "cod_cafci": "codigo_cafci", "gerente": "sociedad_gerente",
    "grupo_gerente": "grupo_economico_gerente", "integrado": "billetera_y_gerente_mismo_grupo", "fecha_inicio": "fecha_inicio",
    "tipo_fecha_inicio": "fuente_fecha_inicio", "fecha_fin": "fecha_fin", "tipo_fecha_fin": "fuente_fecha_fin", "nivel": "nivel_de_certeza",
    "tipo_vinculo": "tipo_de_vinculo", "evidencias": "ids_evidencias", "notas": "notas"})
for col in ["fecha_inicio", "fecha_fin"]:
    vinculos[col] = pd.to_datetime(vinculos[col]).dt.date

e = pd.read_csv(CW / "psp_fci_evidencias.csv")
e["tipo_fuente"] = e["tipo_fuente"].replace({"tyc_wayback": "tyc_historico"})
evidencias = e.rename(columns={
    "id_evidencia": "id_evidencia", "billetera": "billetera", "entidad_legal": "billetera_razon_social", "cuit_billetera": "billetera_cuit",
    "fondo": "fondo", "cod_cnv": "codigo_cnv", "lfc": "codigo_ficha_cnv", "clase": "clase", "cod_cafci": "codigo_cafci",
    "fecha_documento": "fecha_del_documento", "tipo_fuente": "tipo_de_fuente", "que_dice": "que_dice", "cita": "cita_textual",
    "url": "url", "archivo_local": "archivo_en_el_repo", "notas": "notas"})
if "fecha_efecto" in evidencias.columns:
    evidencias = evidencias.rename(columns={"fecha_efecto": "fecha_de_efecto"})

n = pd.read_csv(ROOT / "Regulation" / "cronologia_normativa.csv")
normas = pd.DataFrame({
    "fecha_publicacion": n.fecha_norma, "fecha_vigencia": n.fecha_vigencia, "comunicacion": n.com_a,
    "bloque": n.bloque, "tema": n.tema, "que_hace": n.que_hace, "alcance": n.alcance})

# ipc
ipc_raw = pd.read_stata(ROOT / "Data" / "processed" / "ipc.dta")
ipc = pd.DataFrame({"mes": pd.to_datetime(ipc_raw.ym).dt.date, "ipc_nacional_dic2016_100": ipc_raw.ipc_nacional.round(2)})
ipc["inflacion_mensual_pct"] = (100 * ipc_raw.ipc_nacional.pct_change()).round(2)
ipc["inflacion_interanual_pct"] = (100 * ipc_raw.ipc_nacional.pct_change(12)).round(1)

# ---------------------------------------------------------------------------
# diccionario
# ---------------------------------------------------------------------------
AGREG = "Semanal. El dato viene diario y se agrega a la semana (cierre viernes): patrimonio y cuotapartes del viernes, flujo sumado, TNA y honorarios promediados."
tabs = [
    ("panel_fondo_semana", "Base de analisis. Una fila por fondo y semana, con todas las variables: planilla (sumando las clases del fondo), cartera y billeteras. 82 money markets en pesos, enero de 2020 a septiembre de 2026.", AGREG, f"{FUENTE_PLANILLA} y {FUENTE_CARTERA}"),
    ("panel_clase_semana", "Lo mismo, abierto por clase. Una clase de cuotapartes es una parte del mismo fondo con su propia comision, pensada para un tipo de cliente (minoristas, empresas, una billetera). Todas las clases comparten la cartera.", AGREG, FUENTE_PLANILLA),
    ("vinculos", "Una fila por relacion entre una billetera y un fondo (y clase, si se conoce), con fecha de inicio y de fin.", "Una fila por vinculo", f"{FUENTE_AIF} y {FUENTE_TYC}"),
    ("evidencias", "Una fila por documento que sostiene un vinculo, con la cita textual y la URL.", "Una fila por documento", f"{FUENTE_AIF} y {FUENTE_TYC}"),
    ("normas", "Cronologia de las comunicaciones del BCRA sobre pagos, billeteras y encajes.", "Una fila por norma", "Comunicaciones del BCRA"),
    ("ipc", "Indice de precios al consumidor nacional, para deflactar. Todos los pesos de los paneles son nominales.", "Mensual", "INDEC"),
]
D = []
def var(tab, nombre, que_mide, unidad, fuente):
    D.append(dict(tab=tab, variable=nombre, que_mide=que_mide, unidad=unidad, fuente=fuente))

for tab in ["panel_fondo_semana", "panel_clase_semana"]:
    var(tab, "fecha_semana", "Viernes de cierre de la semana", "fecha", FUENTE_PLANILLA)
    var(tab, "codigo_cnv", "Numero del fondo en el registro de la CNV", "numero entero", FUENTE_PLANILLA)
    var(tab, "fondo", "Nombre del fondo", "texto", FUENTE_PLANILLA)
    if tab == "panel_clase_semana":
        var(tab, "clase", "Letra de la clase de cuotapartes: parte del fondo con su propia comision y tipo de cliente. (unica) si el fondo tiene una sola", "texto", FUENTE_PLANILLA)
    var(tab, "sociedad_gerente", "Quien administra el fondo", "texto", FUENTE_PLANILLA)
    if tab == "panel_fondo_semana":
        var(tab, "sociedad_depositaria", "Banco que custodia los activos del fondo", "texto", FUENTE_PLANILLA)
    var(tab, "patrimonio_pesos", "Patrimonio neto al cierre de la semana", "pesos", FUENTE_PLANILLA)
    if tab == "panel_clase_semana":
        var(tab, "cuotapartes_cantidad", "Cantidad de cuotapartes en circulacion al cierre. Si sube entro plata, si baja salio", "numero (cuotapartes)", FUENTE_PLANILLA)
        var(tab, "valor_cuotaparte_pesos", "Precio de una cuotaparte al cierre. Su variacion es el rendimiento neto", "pesos", FUENTE_PLANILLA)
        var(tab, "rendimiento_neto_semanal_pct", "Variacion del valor de cuotaparte contra la semana anterior", "%", "calculado")
    var(tab, "flujo_neto_pesos", "Plata que entro menos plata que salio en la semana: cambio en la cantidad de cuotapartes por el valor de cuotaparte del dia, sumado por dia", "pesos", "calculado")
    var(tab, "flujo_neto_pct_patrimonio", "Flujo neto sobre el patrimonio de la semana anterior", "%", "calculado")
    var(tab, "tna_bruta_pct", "Rendimiento anualizado antes de honorarios, promedio de los dias de la semana", "% anual", "calculado")
    var(tab, "honorarios_pct_anual", "Honorarios de gerente y depositaria mas gastos" + (", ponderados por patrimonio de cada clase" if tab == "panel_fondo_semana" else ""), "% anual", FUENTE_PLANILLA)
    if tab == "panel_fondo_semana":
        var(tab, "dias_habiles_en_la_semana", "Cantidad de planillas en la semana", "numero entero", FUENTE_PLANILLA)
        for nombre, que in [("cartera_disponibilidades_pct", "Cuentas a la vista en bancos (cuenta remunerada)"), ("cartera_plazo_fijo_pct", "Plazos fijos"),
                            ("cartera_plazo_fijo_uva_pct", "Plazos fijos UVA"), ("cartera_caucion_pct", "Cauciones"), ("cartera_titulos_pct", "Titulos publicos y privados"),
                            ("cartera_otros_fci_pct", "Cuotapartes de otros fondos"), ("cartera_otros_activos_pct", "Otros activos"), ("cartera_pasivos_pct", "Pasivos del fondo")]:
            var(tab, nombre, que + ", como porcentaje de la cartera", "% de la cartera", FUENTE_CARTERA)
        var(tab, "bancos_con_plazo_fijo", "Cantidad de bancos distintos donde el fondo tiene plazo fijo", "numero entero", FUENTE_CARTERA)
        var(tab, "fecha_cartera", "Fecha de la cartera usada para esa semana", "fecha", FUENTE_CARTERA)
        var(tab, "billetera_vigente", "1 si esa semana el fondo tiene al menos una billetera que invierte ahi el saldo de sus usuarios (segun la tab vinculos)", "0 o 1", "tab vinculos")
        var(tab, "billetera_vigente_fecha_estricta", "Igual, pero contando solo vinculos cuya fecha de inicio viene de un convenio, un hecho relevante o la planilla (no de terminos y condiciones)", "0 o 1", "tab vinculos")
        var(tab, "billetera_integrada", "1 si alguna billetera vigente pertenece al mismo grupo que la sociedad gerente", "0 o 1", "tab vinculos")
        var(tab, "billetera_no_integrada", "1 si alguna billetera vigente es de otro grupo que la sociedad gerente", "0 o 1", "tab vinculos")
        var(tab, "cantidad_billeteras", "Cantidad de vinculos vigentes esa semana", "numero entero", "tab vinculos")
    else:
        var(tab, "billetera_en_la_clase", "1 si esa semana hay una billetera que usa esa clase en particular", "0 o 1", "tab vinculos")
    var(tab, "billeteras", "Nombres de las billeteras vigentes, separados por coma", "texto", "tab vinculos")

t = "vinculos"
for nombre, que, uni in [("billetera", "Nombre comercial de la billetera", "texto"), ("billetera_razon_social", "Razon social", "texto"), ("billetera_cuit", "CUIT", "texto"),
                         ("fondo", "Fondo donde invierte el saldo", "texto"), ("codigo_cnv", "Numero del fondo en la CNV", "numero entero"), ("codigo_ficha_cnv", "Numero de la ficha del fondo en el sitio de la CNV", "numero entero"),
                         ("clase", "Clase de cuotapartes donde esta la billetera; vacio si no se conoce", "texto"), ("codigo_cafci", "Codigo del fondo en CAFCI", "numero entero"),
                         ("sociedad_gerente", "Gerente del fondo durante el vinculo", "texto"), ("grupo_economico_gerente", "Grupo al que pertenece la gerente", "texto"),
                         ("billetera_y_gerente_mismo_grupo", "1 si la billetera y la gerente son del mismo grupo", "0 o 1"),
                         ("fecha_inicio", "Primera fecha con prueba de que el vinculo existe", "fecha"),
                         ("fuente_fecha_inicio", "De donde sale la fecha de inicio: convenio, planilla_alta, planilla_salto, hecho_relevante, observada (primera captura de terminos y condiciones, es una cota) o prensa", "categoria"),
                         ("fecha_fin", "Fecha en que el vinculo termina; vacio si sigue", "fecha"), ("fuente_fecha_fin", "De donde sale la fecha de fin", "categoria"),
                         ("nivel_de_certeza", "confirmado: dos fuentes independientes. probable: una. indicio: solo prensa", "categoria"),
                         ("tipo_de_vinculo", "saldo_remunerado: la billetera invierte el saldo de la cuenta en el fondo. oferta_inversion: solo hay convenio de colocacion", "categoria"),
                         ("ids_evidencias", "Ids de la tab evidencias que sostienen el vinculo", "texto"), ("notas", "Aclaraciones", "texto")]:
    var(t, nombre, que, uni, f"{FUENTE_AIF} y {FUENTE_TYC}")
t = "evidencias"
for nombre, que, uni in [("id_evidencia", "Identificador", "texto"), ("billetera", "Billetera", "texto"), ("billetera_razon_social", "Razon social", "texto"), ("billetera_cuit", "CUIT", "texto"), ("fondo", "Fondo", "texto"),
                    ("codigo_cnv", "Numero del fondo en la CNV", "numero entero"), ("codigo_ficha_cnv", "Numero de la ficha del fondo en la CNV", "numero entero"), ("clase", "Clase, si el documento la nombra", "texto"), ("codigo_cafci", "Codigo CAFCI", "numero entero"),
                    ("fecha_del_documento", "Fecha del documento o de la captura", "fecha"), ("fecha_de_efecto", "Fecha desde la que rige lo que dice el documento, si difiere", "fecha"),
                    ("tipo_de_fuente", "convenio, rescision_convenio, reglamento, hecho_relevante, tyc, tyc_historico, planilla_alta, planilla_salto, prensa", "categoria"),
                    ("que_dice", "inicio, vigente, fin o cambio_clase", "categoria"), ("cita_textual", "Fragmento literal del documento", "texto"), ("url", "Donde esta el documento", "texto"),
                    ("archivo_en_el_repo", "Copia local, si la hay", "texto"), ("notas", "Aclaraciones", "texto")]:
    var(t, nombre, que, uni, f"{FUENTE_AIF} y {FUENTE_TYC}")
t = "normas"
for nombre, que, uni in [("fecha_publicacion", "Fecha de la comunicacion", "fecha"), ("fecha_vigencia", "Desde cuando rige", "fecha"), ("comunicacion", "Numero de la comunicacion A", "texto"),
                    ("bloque", "interoperabilidad, psp o encajes", "categoria"), ("tema", "Tema", "texto"), ("que_hace", "Que cambia", "texto"), ("alcance", "A quien alcanza", "texto")]:
    var(t, nombre, que, uni, "Comunicaciones del BCRA")
t = "ipc"
var(t, "mes", "Mes", "fecha", "INDEC")
var(t, "ipc_nacional_dic2016_100", "Nivel general del IPC nacional, diciembre de 2016 = 100", "indice", "INDEC")
var(t, "inflacion_mensual_pct", "Variacion del IPC contra el mes anterior", "%", "calculado")
var(t, "inflacion_interanual_pct", "Variacion del IPC contra el mismo mes del anio anterior", "%", "calculado")
dic_vars = pd.DataFrame(D)

# ---------------------------------------------------------------------------
# escritura
# ---------------------------------------------------------------------------
FONT = "Arial"
wb = Workbook()
ws = wb.active; ws.title = "diccionario"
negrita = Font(name=FONT, bold=True, size=10); normal = Font(name=FONT, size=10); titulo = Font(name=FONT, bold=True, size=12)
relleno = PatternFill("solid", fgColor="EDEDED")

ws["A1"] = "Fondos money market y billeteras en Argentina, 2020 a 2026"; ws["A1"].font = titulo
ws["A2"] = "Datos publicos: planilla diaria y cartera semanal de la CNV, documentos presentados en la CNV, terminos y condiciones historicos de las billeteras, comunicaciones del BCRA e IPC del INDEC. Los pesos son nominales."
ws["A2"].font = normal
ws["A4"] = "Tabs"; ws["A4"].font = titulo
ws.append(["tab", "que contiene", "frecuencia", "fuente"])
for c_ in ws[5]: c_.font = negrita; c_.fill = relleno
for t_, q_, fr_, s_ in tabs:
    ws.append([t_, q_, fr_, s_])
fila = ws.max_row + 2
ws.cell(row=fila, column=1, value="Variables").font = titulo
ws.append(["tab", "variable", "que mide", "unidad", "fuente"])
for c_ in ws[fila + 1]: c_.font = negrita; c_.fill = relleno
for r in dic_vars.itertuples(index=False):
    ws.append(list(r))
for row in ws.iter_rows(min_row=6):
    for c_ in row:
        if c_.font != titulo and not c_.font.bold:
            c_.font = normal
        c_.alignment = Alignment(wrap_text=True, vertical="top")
for col, ancho in zip("ABCDE", [18, 34, 90, 18, 48]):
    ws.column_dimensions[col].width = ancho


def hoja(nombre, df, anchos=None, formatos=None):
    w = wb.create_sheet(nombre)
    w.append(list(df.columns))
    for c_ in w[1]: c_.font = negrita; c_.fill = relleno
    for r in df.itertuples(index=False):
        w.append([None if (isinstance(x, float) and np.isnan(x)) else x for x in r])
    w.freeze_panes = "A2"
    for i, col in enumerate(df.columns, 1):
        w.column_dimensions[get_column_letter(i)].width = (anchos or {}).get(col, max(12, min(40, len(col) + 2)))
        if formatos and col in formatos:
            for c_ in w.iter_cols(min_col=i, max_col=i, min_row=2):
                for x in c_:
                    x.number_format = formatos[col]
    for row in w.iter_rows(min_row=2):
        for c_ in row:
            c_.font = normal
    return w


fmt_pesos = "#,##0"; fmt_fecha = "yyyy-mm-dd"
hoja("panel_fondo_semana", fondo_semana, anchos={"fondo": 34, "sociedad_gerente": 40, "sociedad_depositaria": 32, "billeteras": 30},
     formatos={"patrimonio_pesos": fmt_pesos, "flujo_neto_pesos": fmt_pesos, "fecha_semana": fmt_fecha, "fecha_cartera": fmt_fecha})
hoja("panel_clase_semana", clase_semana, anchos={"fondo": 34, "sociedad_gerente": 40, "billeteras": 24},
     formatos={"patrimonio_pesos": fmt_pesos, "flujo_neto_pesos": fmt_pesos, "cuotapartes_cantidad": "#,##0.00", "fecha_semana": fmt_fecha})
hoja("vinculos", vinculos, anchos={"fondo": 30, "sociedad_gerente": 40, "notas": 80, "billetera_razon_social": 30},
     formatos={"fecha_inicio": fmt_fecha, "fecha_fin": fmt_fecha})
hoja("evidencias", evidencias, anchos={"fondo": 30, "cita_textual": 80, "url": 60, "notas": 60, "archivo_en_el_repo": 50})
hoja("normas", normas, anchos={"que_hace": 70, "tema": 28})
hoja("ipc", ipc, anchos={"ipc_nacional_dic2016_100": 26, "inflacion_mensual_pct": 24, "inflacion_interanual_pct": 26}, formatos={"mes": fmt_fecha})
wb.save(SALIDA)
print(f"{SALIDA.relative_to(ROOT)}: fondo_semana {len(fondo_semana)} filas, clase_semana {len(clase_semana)}, vinculos {len(vinculos)}, evidencias {len(evidencias)}, normas {len(normas)}, diccionario {len(dic_vars)} variables")
