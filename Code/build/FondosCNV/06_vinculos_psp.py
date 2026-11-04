"""
06_vinculos_psp.py

Deriva Data/crosswalks/psp_fci_vinculos.csv (una fila por spell billetera x
fondo x clase) a partir de Data/crosswalks/psp_fci_evidencias.csv, con reglas
fijas. No se edita a mano: si falta algo, se agrega la evidencia en
05_evidencias_psp.py y se vuelve a correr.

Reglas
  spells: dentro de cada par billetera x fondo, hay un spell por clase que
          nombre alguna evidencia que no sea un reglamento (TyC, planilla,
          convenio, prensa). Las evidencias sin clase se asignan a todos los
          spells del par; si ninguna evidencia nombra una clase, el spell
          queda con clase en blanco. Una clase que solo aparece en un
          reglamento no crea spell (la aprobacion no es un vinculo); queda en
          notas.
  fecha:  se usa fecha_efecto cuando el documento fija una (un HR que anuncia
          un inicio); si no, fecha_documento.
  inicio: la evidencia mas temprana con que_dice = inicio o cambio_clase de
          tipo convenio, planilla_alta, planilla_salto o hecho_relevante
          (tipo_fecha_inicio = ese tipo). Si no hay, la captura mas temprana
          de tipo tyc o tyc_wayback (tipo_fecha_inicio = observada, cota
          superior del inicio). Si solo hay prensa, la fecha de prensa.
          La aprobacion de una clase en un reglamento nunca es fecha de inicio.
  fin:    la evidencia mas temprana con que_dice = fin (rescision, PN a cero,
          captura que nombra otro fondo). Un cambio_clase cierra el spell de la
          clase anterior del mismo par el dia habil previo. Un hecho relevante
          de sustitucion de gerente parte el spell en dos (uno por gerente).
          Si no hay nada, vacio.
  nivel:  confirmado si hay al menos dos familias de fuentes independientes
          (cnv, planilla, billetera) y una es cnv o planilla; probable si hay
          una sola familia que no sea prensa; indicio si solo hay prensa.
  tipo_vinculo: saldo_remunerado si alguna fuente distinta del reglamento
          habla del vinculo (TyC, planilla, hecho relevante o prensa);
          oferta_inversion si la unica fuente es un convenio de colocacion.

gerente, grupo_gerente e integrado salen de la tabla GRUPOS (propiedad de la
gerente, por fondo y por fecha), que es lo unico que no viene de las evidencias.
"""

from pathlib import Path

import pandas as pd

from fondoscnv import raiz_repo

ROOT = raiz_repo(Path(__file__).resolve().parent)
EVID = ROOT / "Data" / "crosswalks" / "psp_fci_evidencias.csv"
OUT = ROOT / "Data" / "crosswalks" / "psp_fci_vinculos.csv"

INICIO_DURO = ["convenio", "planilla_alta", "planilla_salto", "hecho_relevante"]
OBSERVADA = ["tyc", "tyc_wayback"]
FAMILIA = {"convenio": "cnv", "reglamento": "cnv", "hecho_relevante": "cnv",
           "planilla_alta": "planilla", "planilla_salto": "planilla",
           "tyc": "billetera", "tyc_wayback": "billetera", "prensa": "prensa"}

# (billetera, fondo) -> lista de (fecha_desde, gerente, grupo, integrado)
GRUPOS = {
    ("Mercado Pago", "Mercado Fondo"): [("1900-01-01", "Industrial Asset Management S.G.F.C.I.S.A.", "Banco Industrial (BIND)", 0),
                                        ("2025-06-01", "Mercado Pago Asset Management S.A.", "Mercado Libre", 1)],
    ("Mercado Pago", "Mercado Fondo Ahorro"): [("1900-01-01", "Mercado Pago Asset Management S.A.", "Mercado Libre", 1)],
    ("Ualá", "Ualintec Ahorro Pesos"): [("1900-01-01", "Ualintec Inversiones S.A.U. (Ualá Fondos S.A.U. desde dic-2025)", "Ualá", 1)],
    ("Ualá", "SBS Ahorro Pesos"): [("1900-01-01", "SBS Asset Management S.A.S.G.F.C.I.", "SBS", 0)],
    ("Personal Pay", "Delta Pesos"): [("1900-01-01", "Delta Asset Management S.A.", "Delta (independiente)", 0)],
    ("Fiwind", "Delta Pesos"): [("1900-01-01", "Delta Asset Management S.A.", "Delta (independiente)", 0)],
    ("Fiwind", "Toronto Trust Ahorro"): [("1900-01-01", "BACS Administradora de Activos S.A.", "BACS / Banco Hipotecario", 0)],
    ("Fiwind", "Max Ahorro Pesos"): [("1900-01-01", "Max Capital Asset Management S.A.", "Max Capital", 0)],
    ("Prex", "Allaria Ahorro"): [("1900-01-01", "Allaria Fondos Administrados S.G.F.C.I.S.A. (ex Allaria Ledesma)", "Allaria", 0)],
    ("Lemon", "Fima Premium"): [("1900-01-01", "Galicia Asset Management S.A.U.", "Grupo Financiero Galicia", 0)],
    ("Lemon", "Vinci Compass Liquidez"): [("1900-01-01", "Investis Asset Management S.A.S.G.F.C.I. (Vinci Compass)", "Vinci Compass", 0)],
    ("AstroPay", "Consultatio Zero"): [("1900-01-01", "Southern Trust S.G.F.C.I.S.A. / One618 Asset Management", "Consultatio", 0)],
    ("(no identificada)", "Consultatio Zero"): [("1900-01-01", "Southern Trust S.G.F.C.I.S.A. / One618 Asset Management", "Consultatio", 0)],
    ("Claro Pay", "SBS Ahorro Pesos"): [("1900-01-01", "SBS Asset Management S.A.S.G.F.C.I.", "SBS", 0)],
    ("Global66", "Vinci Compass Liquidez"): [("1900-01-01", "Investis Asset Management S.A.S.G.F.C.I. (Vinci Compass)", "Vinci Compass", 0)],
    ("Naranja X", "Fima Premium"): [("1900-01-01", "Galicia Asset Management S.A.U.", "Grupo Financiero Galicia", 1)],
    ("Cocos", "Cocos Ahorro"): [("1900-01-01", "Cocos Asset Management S.A.", "Cocos", 1)],
    ("Reba", "MAF Money Market"): [("1900-01-01", "Mariva Asset Management S.A.U.S.G.F.C.I.", "Banco Mariva", 0)],
    ("Cresium", "MAF Money Market"): [("1900-01-01", "Mariva Asset Management S.A.U.S.G.F.C.I.", "Banco Mariva", 0)],
    ("ARQ (DolarApp)", "MEGAQM Pesos"): [("1900-01-01", "MEGA QM S.A.", "Mega QM", 0)],
}


def grupo(billetera, fondo, fecha):
    tramos = GRUPOS.get((billetera, fondo), [("1900-01-01", "", "", 0)])
    out = tramos[0][1:]
    for desde, ger, grp, integ in tramos:
        if pd.notna(fecha) and fecha >= pd.Timestamp(desde):
            out = (ger, grp, integ)
    return out


def dia_habil_previo(d):
    d = d - pd.Timedelta(days=1)
    while d.weekday() >= 5:
        d = d - pd.Timedelta(days=1)
    return d


def armar_spell(bill, fondo, clase, g):
    g = g.sort_values("fecha")
    ini = g[g.que_dice.isin(["inicio", "cambio_clase"]) & g.tipo_fuente.isin(INICIO_DURO)]
    if len(ini):
        f_ini, t_ini = ini.fecha.iloc[0], ini.tipo_fuente.iloc[0]
    else:
        obs = g[g.tipo_fuente.isin(OBSERVADA)]
        if len(obs):
            f_ini, t_ini = obs.fecha.iloc[0], "observada"
        else:
            pr = g[g.tipo_fuente == "prensa"]
            f_ini, t_ini = (pr.fecha.iloc[0], "prensa") if len(pr) else (pd.NaT, "")
    fin = g[g.que_dice == "fin"]
    f_fin, t_fin = (fin.fecha.iloc[0], fin.tipo_fuente.iloc[0]) if len(fin) else (pd.NaT, "")
    # Un reglamento solo cuenta como fuente si la clase que define aparece
    # tambien en una fuente de la billetera o de la planilla; si no, define
    # un canal, no un vinculo.
    g_nivel = g.copy()
    nombra_clase = g[(g.clase == clase) & (clase != "") & g.familia.isin(["billetera", "planilla"])].shape[0] > 0
    if not nombra_clase:
        g_nivel = g_nivel[g_nivel.tipo_fuente != "reglamento"]
    fam = set(g_nivel.familia) - {"prensa"}
    if len(fam) >= 2 and fam & {"cnv", "planilla"}:
        nivel = "confirmado"
    elif fam:
        nivel = "probable"
    else:
        nivel = "indicio"
    # Tipo de vinculo. Un convenio de colocacion prueba que la billetera puede
    # vender el fondo, no que el saldo de la cuenta se invierta en el. Si la
    # unica fuente es el convenio (sin TyC, planilla, hecho relevante ni prensa
    # que hablen del saldo), el vinculo queda como oferta de inversion.
    tipos = set(g.tipo_fuente) - {"reglamento"}
    tipo_vinc = "oferta_inversion" if tipos <= {"convenio"} else "saldo_remunerado"
    ger, grp, integ = grupo(bill, fondo, f_ini)
    return dict(
        billetera=bill, entidad_legal=g.entidad_legal.iloc[0], cuit_billetera=g.cuit_billetera.iloc[0],
        fondo=fondo, cod_cnv=int(g.cod_cnv.iloc[0]), lfc=int(g.lfc.iloc[0]), clase=clase,
        cod_cafci=int(g.cod_cafci.dropna().iloc[0]) if g.cod_cafci.notna().any() else pd.NA,
        gerente=ger, grupo_gerente=grp, integrado=integ,
        fecha_inicio=f_ini, tipo_fecha_inicio=t_ini, fecha_fin=f_fin, tipo_fecha_fin=t_fin,
        nivel=nivel, tipo_vinculo=tipo_vinc, evidencias=";".join(g.id_evidencia),
        notas="; ".join(n for n in g.notas.dropna().astype(str) if n)[:700],
    )


def main() -> None:
    e = pd.read_csv(EVID, dtype={"clase": "string", "cuit_billetera": "string", "fecha_efecto": "string"})
    e["clase"] = e["clase"].fillna("")
    e["fecha"] = pd.to_datetime(e["fecha_efecto"].where(e["fecha_efecto"].notna() & (e["fecha_efecto"] != ""), e["fecha_documento"]))
    e["familia"] = e["tipo_fuente"].map(FAMILIA)

    spells = []
    for (bill, fondo), g in e.groupby(["billetera", "fondo"], sort=False):
        nombradas = sorted(set(g[(g.clase != "") & (g.tipo_fuente != "reglamento")].clase))
        solo_reglamento = sorted(set(g[(g.clase != "") & (g.tipo_fuente == "reglamento")].clase) - set(nombradas))
        if not nombradas:
            s = armar_spell(bill, fondo, "", g)
            if solo_reglamento:
                s["notas"] = (f"Clase(s) {', '.join(solo_reglamento)} aprobadas para PSP en el reglamento, sin documento que las asigne a esta billetera. " + s["notas"])[:700]
            spells.append(s)
            continue
        for cl in nombradas:
            gg = g[(g.clase == cl) | (g.clase == "")]
            s = armar_spell(bill, fondo, cl, gg)
            if solo_reglamento:
                s["notas"] = (f"Otras clases PSP del fondo solo en reglamento: {', '.join(solo_reglamento)}. " + s["notas"])[:700]
            spells.append(s)
    v = pd.DataFrame(spells)

    # Cambio de clase dentro de un par: el spell de la clase anterior termina
    # el dia habil previo al salto de la planilla.
    for _, r in e[(e.que_dice == "cambio_clase") & (e.tipo_fuente == "planilla_salto")].iterrows():
        prev = (v.billetera == r.billetera) & (v.fondo == r.fondo) & (v.clase != r.clase) & (v.clase != "") \
               & (v.fecha_inicio < r.fecha) & v.fecha_fin.isna()
        v.loc[prev, "fecha_fin"] = dia_habil_previo(r.fecha)
        v.loc[prev, "tipo_fecha_fin"] = "planilla_salto"

    # Sustitucion de gerente (HR con que_dice = cambio_clase): parte el spell
    # en dos a la fecha de efecto, con la gerente de cada tramo.
    nuevos = []
    for _, r in e[(e.que_dice == "cambio_clase") & (e.tipo_fuente == "hecho_relevante")].iterrows():
        m = (v.billetera == r.billetera) & (v.fondo == r.fondo) & (v.clase == r.clase)
        if not m.any():
            continue
        i = v[m].index[0]
        base = v.loc[i].copy()
        v.loc[i, "fecha_fin"] = dia_habil_previo(r.fecha)
        v.loc[i, "tipo_fecha_fin"] = "hecho_relevante"
        v.loc[i, ["gerente", "grupo_gerente", "integrado"]] = list(grupo(base.billetera, base.fondo, base.fecha_inicio))
        nuevo = base.to_dict()
        nuevo.update(fecha_inicio=r.fecha, tipo_fecha_inicio="hecho_relevante", fecha_fin=pd.NaT, tipo_fecha_fin="")
        nuevo["gerente"], nuevo["grupo_gerente"], nuevo["integrado"] = grupo(base.billetera, base.fondo, r.fecha)
        nuevos.append(nuevo)
    if nuevos:
        v = pd.concat([v, pd.DataFrame(nuevos)], ignore_index=True)

    v["fecha_inicio"] = pd.to_datetime(v.fecha_inicio).dt.strftime("%Y-%m-%d")
    v["fecha_fin"] = pd.to_datetime(v.fecha_fin).dt.strftime("%Y-%m-%d")
    v["integrado"] = v["integrado"].astype(int)
    v = v.sort_values(["billetera", "fondo", "fecha_inicio"]).reset_index(drop=True)
    v.to_csv(OUT, index=False)
    print(f"{len(v)} vinculos -> {OUT.relative_to(ROOT)}")
    print(v.nivel.value_counts().to_string())
    cols = ["billetera", "fondo", "clase", "integrado", "fecha_inicio", "tipo_fecha_inicio", "fecha_fin", "tipo_fecha_fin", "nivel", "tipo_vinculo"]
    print(v[cols].to_string(index=False))


if __name__ == "__main__":
    main()
