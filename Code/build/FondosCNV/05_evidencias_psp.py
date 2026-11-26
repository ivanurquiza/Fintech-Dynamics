"""
05_evidencias_psp.py

Construye Data/crosswalks/psp_fci_evidencias.csv: una fila por documento (o
dato de la planilla) que dice algo sobre un vinculo billetera x fondo x clase.

Las filas se cargan a mano a partir de los barridos documentados en
Methodological_Notes/A_fondos_encajes/vinculos_psp_fondos.md:
  A. convenios de colocacion de los agentes ACDI (ficha del agente en la CNV)
  B. clases de canal PSP en los reglamentos de gestion de los 82 fondos
  C. terminos y condiciones de las billeteras, vigentes y archivados (Wayback)
  D. altas, bajas y saltos de patrimonio por clase en la planilla diaria

Cada fila trae la URL del documento (presentacion AIF, captura de Wayback o
TyC vigente) y, cuando se bajo, la carpeta local en Data/raw/FondosCNV.
Los indices completos de A y B estan en Data/raw/FondosCNV/vinculos_psp/.

La tabla de vinculos se deriva de este archivo con 06_vinculos_psp.py; no se
edita a mano.
"""

from pathlib import Path

import pandas as pd

from fondoscnv import raiz_repo

ROOT = raiz_repo(Path(__file__).resolve().parent)
AIF = "https://aif2.cnv.gov.ar/Presentations/publicview/"
PLAN = "https://www.cnv.gov.ar/SitioWeb/FondosComunesInversion/CuotaPartes"
PARQ = "Data/processed/FondosCNV/planillas_mm.parquet"

rows = []


def add(billetera, entidad, cuit, fondo, cod_cnv, lfc, clase, cod_cafci, fecha,
        tipo, que_dice, cita, url, archivo="", notas="", fecha_efecto=""):
    """fecha_documento es la fecha del documento o del dato; fecha_efecto, cuando
    el documento fija otra fecha de efecto (un HR que anuncia un inicio)."""
    rows.append(dict(billetera=billetera, entidad_legal=entidad, cuit_billetera=cuit,
                     fondo=fondo, cod_cnv=cod_cnv, lfc=lfc, clase=clase, cod_cafci=cod_cafci,
                     fecha_documento=fecha, fecha_efecto=fecha_efecto, tipo_fuente=tipo,
                     que_dice=que_dice, cita=cita, url=url, archivo_local=archivo, notas=notas))


# ---------------------------------------------------------------------------
# Mercado Pago
# ---------------------------------------------------------------------------
MP = ("Mercado Pago", "Mercado Libre S.R.L.; desde 2025 Mercado Pago Inversiones S.R.L. (ACDI 105330)", "30718635140")
add(*MP, "Mercado Fondo", 956, 63968, "C", 1984, "2018-11-26", "reglamento", "vigente",
    "clase C: suscripciones realizadas por el administrador, sus controlantes o vinculadas, o MercadoLibre S.R.L., sus controlantes o vinculadas",
    AIF + "3547458C-B202-4039-9BBC-3B518DDEAE4A", "documentos/63968/",
    "DI-2018-9-APN-GFCI: estructura de clases A (canales electronicos), B y C. No nombra a Mercado Pago como colocador de la clase A; la clase C queda reservada al grupo MercadoLibre.")
add(*MP, "Mercado Fondo", 956, 63968, "A", 1982, "2020-02-19", "planilla_alta", "inicio",
    "primer dia del fondo en la seccion money market de la planilla; la clase A concentra casi todo el PN",
    PLAN, PARQ,
    "Antes era de renta fija (IAM Retorno Total). La planilla empieza en ene-2020, asi que el inicio real (2018) no se observa en ella.")
add(*MP, "Mercado Fondo", 956, 63968, "A", 1982, "2020-11-01", "tyc_wayback", "vigente",
    "TyC de Mercado Pago nombra Mercado Fondo e Industrial Asset Management",
    "https://web.archive.org/web/20201101013710/https://www.mercadopago.com.ar/ayuda/terminos-y-condiciones_299", "",
    "Capturas del 1-nov-2020 al 24-may-2025 nombran IAM; la del 22-sep-2020 todavia no nombra el fondo.")
add(*MP, "Mercado Fondo", 956, 63968, "A", 1982, "2025-05-30", "hecho_relevante", "cambio_clase",
    "informa fecha de sustitucion de sociedad gerente: Mercado Pago Asset Management reemplaza a Industrial Asset Management desde el 1-jun-2025",
    AIF + "91E2A91B-B294-4AF6-BB4B-A6AE4180B7A8", "",
    "RESFC-2025-23061 (25-feb-2025) aprueba la sustitucion. Cierra el spell no integrado (IAM) y abre el integrado (MPAM). En la planilla la gerente cambia entre el 30-may y el 2-jun-2025.",
    fecha_efecto="2025-06-01")
add(*MP, "Mercado Fondo", 956, 63968, "A", 1982, "2025-03-11", "convenio", "inicio",
    "convenio de colocacion entre Mercado Pago Inversiones S.R.L. (ACDI), Mercado Pago Asset Management (gerente) y Banco Industrial (depositaria)",
    AIF + "C40F48A4-289B-4DE2-9335-724A366B95F5", "",
    "Presentado el 3-jun-2025, vigencia 24 meses, lista Mercado Fondo y Mercado Fondo Ahorro. Primer convenio registrado por un ACDI del grupo Mercado Pago.")
add(*MP, "Mercado Fondo", 956, 63968, "A", 1982, "2025-06-05", "tyc_wayback", "vigente",
    "la pagina /cuenta de Mercado Pago nombra a Mercado Pago Asset Management como gerente de Mercado Fondo",
    "https://web.archive.org/web/2025/https://www.mercadopago.com.ar/cuenta", "",
    "Capturas hasta el 1-jun-2025 nombran IAM; desde el 5-jun-2025, MPAM.")
add(*MP, "Mercado Fondo Ahorro", 1650, 87359, "A", 5393, "2025-03-06", "hecho_relevante", "inicio",
    "comienzo de actividad del fondo Mercado Fondo Ahorro, gerente Mercado Pago Asset Management, inicio 13-mar-2025",
    AIF + "620AB832-E061-42CD-BA94-4F500626FF6F", "",
    "RESFC-2025-23049. Fondo chico (PN maximo de la clase A $187 millones).",
    fecha_efecto="2025-03-13")
add(*MP, "Mercado Fondo Ahorro", 1650, 87359, "A", 5393, "2025-09-30", "reglamento", "vigente",
    "clase A: suscripciones realizadas a traves del canal de la billetera virtual Mercado Pago mediante agentes de colocacion y distribucion integral",
    AIF + "5FD259C7-22AF-4EBD-B24A-4392E5CA8D3C", "documentos/87359/",
    "DI-2025-72-APN-GFCI, adenda presentada el 18-dic-2025. El documento nombra la billetera.")
add(*MP, "Mercado Fondo Ahorro", 1650, 87359, "A", 5393, "2025-03-11", "convenio", "inicio",
    "convenio de colocacion MPI, MPAM y Banco Industrial para Mercado Fondo Ahorro",
    AIF + "E54D2049-1AB2-4A89-A3F4-E2B062514274", "",
    "Presentado el 14-mar-2025, vigencia 24 meses.")
add(*MP, "Mercado Fondo Ahorro", 1650, 87359, "A", 5393, "2025-03-13", "planilla_alta", "inicio",
    "primer dia con PN positivo de la clase A en la planilla", PLAN, PARQ,
    "La clase A deja de tener PN el 5-ago-2025 y el fondo sale de la seccion money market el 19-ene-2026 (renombrado MP Ahorro, DI-2026-2).")
add(*MP, "Mercado Fondo Ahorro", 1650, 87359, "A", 5393, "2025-08-05", "planilla_salto", "fin",
    "ultimo dia con PN positivo de la clase A", PLAN, PARQ,
    "Desde el 25-jul-2025 aparece la clase B con montos minimos. Fin de la clase, no necesariamente del vinculo.")

# ---------------------------------------------------------------------------
# Uala
# ---------------------------------------------------------------------------
UA = ("Ualá", "Ualá Inversiones S.A.U. (ACDI 102615); app de Alau Tecnología S.A.U.", "30717096246")
add(*UA, "Ualintec Ahorro Pesos", 1202, 84094, "A", 3713, "2022-02-17", "convenio", "inicio",
    "suscripcion de acuerdo de colocacion con Ualintec Inversiones S.A.U. (gerente) y Banco de Valores S.A.; FCI 1201, 1202 y 1203",
    AIF + "46F707CF-36C8-4BD4-90E3-C564649B94D1", "",
    "Presentado el 23-feb-2022, vigencia 60 meses. Fecha del convenio 17-feb-2022.")
add(*UA, "Ualintec Ahorro Pesos", 1202, 84094, "A", 3713, "2022-02-17", "planilla_alta", "inicio",
    "primer dia con PN positivo de las clases A y C; la clase B aparece el 2-feb-2023", PLAN, PARQ,
    "Clase A = personas humanas segun el reglamento; asignacion de la billetera a la clase A por inferencia.")
add(*UA, "Ualintec Ahorro Pesos", 1202, 84094, "A", 3713, "2024-07-16", "tyc_wayback", "vigente",
    "la pagina /inversiones de Uala nombra los fondos Ualintec",
    "https://web.archive.org/web/2024/https://www.uala.com.ar/inversiones", "",
    "TyC FCI Ualintec de Uala Inversiones (version 1.0, sin fecha): https://www.ualainversiones.com.ar/assets/legales/TyC%20FCI%20Ualintec.pdf")
add(*UA, "Ualintec Ahorro Pesos", 1202, 84094, "A", 3713, "2025-11-19", "hecho_relevante", "vigente",
    "Ualintec Inversiones S.A.U. en proceso de cambio de razon social a Uala Fondos S.A.U.",
    AIF + "4B07BC93-0802-4A5D-A34D-B9FE92F0AFD2", "",
    "Sostiene la clasificacion de la gerente como parte del grupo Uala.")
add("Ualá", "Alau Tecnología S.A.U.", "", "SBS Ahorro Pesos", 577, 63522, "", None, "2019-10-02", "prensa", "inicio",
    "iProUP: Uala lanzo en beta un fondo comun de inversion administrado por SBS",
    "https://www.iproup.com/finanzas/7883-fintech-tarjeta-de-credito-tarjeta-de-debito-Uala-lanzo-su-fondo-de-inversion-cuanto-ganas-con-la-app", "",
    "Lanzamiento en beta a principios de octubre de 2019 y abierto en noviembre (Endeavor 27-nov-2019: 52 mil cuentas y $32 millones invertidos). No hay ACDI de Uala hasta 2022: colocaba SBS Trading. Las capturas del sitio que nombran el fondo empiezan el 11-dic-2020 (ver filas siguientes).")
add("Ualá", "Alau Tecnología S.A.U.", "", "SBS Ahorro Pesos", 577, 63522, "", None, "2021-12-07", "prensa", "vigente",
    "El Economista, 7-dic-2021: el fondo de Uala es administrado por SBS", "", "",
    "Cronista 11-may-2021 en el mismo sentido (un millon de cuentas de inversion). Cronista 7-dic-2021: 1,3 millones de cuentas.")
# Busqueda a fondo del 26-nov-2026: el sitio viejo de Uala cargaba cada seccion
# desde assets/html/pages/*.html, y el sitio Next.js de 2022 trae el texto en
# los chunks de _next/static/chunks/pages/. Ahi esta lo que la captura de la
# pagina renderizada no mostraba.
UA_WB = "https://web.archive.org/web/"
add("Ualá", "Alau Tecnología S.A.U.", "", "SBS Ahorro Pesos", 577, 63522, "", None, "2020-12-11", "tyc_wayback", "vigente",
    "Donde se invierte tu plata? Cuando invertis a traves de Uala, con tu plata suscribis cuotapartes del fondo SBS Ahorro Pesos FCI, administrado por SBS Asset Management",
    UA_WB + "20201211002702id_/https://www.uala.com.ar/assets/html/pages/investment.html", "",
    "Seccion Inversiones del sitio de Uala (fragmento HTML que cargaba la SPA). Unica captura de ese archivo.")
add("Ualá", "Alau Tecnología S.A.U.", "", "SBS Ahorro Pesos", 577, 63522, "", None, "2022-01-23", "tyc_wayback", "vigente",
    "estara instruyendo invertir todo o parte de su saldo disponible en su cuenta Uala en cuotapartes del Fondo Comun de Inversion SBS Ahorro Pesos FCI",
    UA_WB + "20220123id_/https://www.uala.com.ar/assets/legales/T%C3%A9rminos%20y%20Condiciones%20Inversiones%20(2).pdf",
    "Data/raw/FondosCNV/documentos/uala/tyc_inversiones_sbs_2022-01-23.txt",
    "TyC de inversiones de Uala (4 paginas, sin fecha en el texto). SBS Trading S.A. actua como ACDI integral; el cliente tiene cuenta en SBS Trading solo para suscribir y rescatar. Alau gestiona los pagos. No nombra clase. El mismo PDF se captura el 7-ago-2022 (inversiones_TyC.pdf) y el 3-oct-2022 (TyC FCI SBS.pdf).")
add("Ualá", "Alau Tecnología S.A.U.", "", "SBS Ahorro Pesos", 577, 63522, "", None, "2022-04-20", "tyc_wayback", "vigente",
    "con tu plata suscribis cuotapartes del fondo SBS Ahorro Pesos FCI, administrado por SBS Asset Management S.A.S.G.F.C.I.",
    UA_WB + "20220420215158id_/https://www.uala.com.ar/_next/static/chunks/pages/inversiones-ed07dc735f0fbb18aaa7.js", "",
    "FAQ de /inversiones embebida en el chunk de Next.js; igual en las capturas del 11-feb-2022 y 23-feb-2022. Dos meses despues del alta de Ualintec Ahorro Pesos el saldo de Uala seguia yendo a SBS.")
add("Ualá", "Alau Tecnología S.A.U.", "", "SBS Ahorro Pesos", 577, 63522, "", None, "2022-10-03", "tyc_wayback", "fin",
    "ultima captura del TyC que nombra SBS Ahorro Pesos (TyC FCI SBS.pdf); la FAQ de /inversiones del 30-ago-2022 ya solo dice 'un fondo comun de inversion administrado por una Sociedad Gerente'",
    UA_WB + "20221003id_/https://www.uala.com.ar/assets/legales/TyC%20FCI%20SBS.pdf", "",
    "Fin observado, no documentado: no hay captura que nombre a Ualintec como destino del saldo. La planilla muestra la migracion: la clase A de SBS Ahorro Pesos cae de $4.300 a $1.600 millones entre fines de agosto y fines de diciembre de 2022 y la clase A de Ualintec Ahorro Pesos sube de $400 a $6.000 millones en el mismo lapso. La pagina /terminos-y-condiciones-sbs todavia existe el 1-dic-2022.")
add("Ualá", "Alau Tecnología S.A.U.", "", "SBS Ahorro Pesos", 577, 63522, "", None, "2016-08-11", "convenio", "vigente",
    "SBS Trading S.A. (ACDI integral) renueva automaticamente el convenio de colocacion con SBS Asset Management, familia de fondos (23 FCI, incluido SBS Ahorro Pesos)",
    AIF + "B5E36C9D-F56A-4005-84A8-9122C4445019", "",
    "Presentado el 16-ene-2023. Es el ACDI que nombra el TyC de Uala; el convenio no nombra a Uala. Mismo criterio que Delta AM con Personal Pay: fuente CNV que sostiene el canal, no fecha de inicio.")

# ---------------------------------------------------------------------------
# Personal Pay
# ---------------------------------------------------------------------------
PP = ("Personal Pay", "Micro Sistemas S.A.U.", "30572975831")
add(*PP, "Delta Pesos", 536, 63473, "X", 3919, "2022-06-30", "reglamento", "vigente",
    "clase X: suscripciones realizadas en pesos desde proveedores de servicios de pago que brinden el servicio de billetera digital",
    AIF + "36F3AAD7-7721-4DC6-AA97-3331DB42780C", "documentos/63473/",
    "DI-2022-32-APN-GFCI (30-jun-2022), presentada el 23-ago-2022. No nombra a Personal Pay.")
add(*PP, "Delta Pesos", 536, 63473, "X", 3919, "2022-12-15", "convenio", "inicio",
    "oferta de servicios entre Delta Asset Management S.A. (en todos sus roles) y Banco de Valores S.A. para colocacion y distribucion integral de Delta Pesos",
    AIF + "5DA45479-8693-49BD-95D2-CFF41CA0814D", "",
    "Presentado el 4-ene-2023. La gerente actua como ACDI propio una semana antes del alta de la clase X. No nombra a Personal Pay; se toma como inicio porque el TyC de Personal Pay nombra a Delta AM y el fondo no tiene otro canal PSP activo en esa fecha.")
add(*PP, "Delta Pesos", 536, 63473, "X", 3919, "2022-12-22", "planilla_alta", "inicio",
    "primer dia con PN positivo de la clase X ($0,3 millones); el PN despega en feb-mar 2023", PLAN, PARQ,
    "Consistente con el lanzamiento de rendimientos de Personal Pay del 7-mar-2023 segun prensa.")
add(*PP, "Delta Pesos", 536, 63473, "", None, "2023-03-17", "tyc_wayback", "vigente",
    "Personal Pay ofrece el servicio saldos remunerados por medio del FCI Delta Pesos; reglamento en deltaam.com.ar",
    "https://web.archive.org/web/20230317102110/https://personalpay.com.ar/cuentas-remuneradas", "",
    "Primera captura de /cuentas-remuneradas, diez dias despues del lanzamiento del producto (7-mar-2023 segun prensa). Las capturas siguientes (may-2023 a feb-2026) nombran el mismo fondo; las preguntas frecuentes nombran a Delta Asset Management desde ene-2024.")
add(*PP, "Delta Pesos", 536, 63473, "X", 3919, "2026-01-26", "tyc_wayback", "vigente",
    "preguntas frecuentes de saldos remunerados: el dinero se invierte en el FCI Delta Pesos administrado por Delta Asset Management",
    "https://web.archive.org/web/20260126032646/https://www.personalpay.com.ar/_next/data/qx2qxb6jNNM0nKogNhWz0/preguntas-frecuentes/saldos-remunerados.json?page=preguntas-frecuentes&page=saldos-remunerados", "",
    "TyC vigente de saldos remunerados (sin fecha) en el mismo sentido: https://www.personalpay.com/terminos-y-condiciones/tyc_506793184. No hay capturas del TyC de saldos remunerados en 2023-2025. Clase X por inferencia (unica clase PSP del fondo); prensa (iProfesional 1-oct-2025) dice clase X.")

# ---------------------------------------------------------------------------
# Fiwind
# ---------------------------------------------------------------------------
FW = ("Fiwind", "Fiwind Pay S.A. (billetera); Fiwind Capital S.A. (ACDI 105097)", "30717733319")
add(*FW, "Delta Pesos", 536, 63473, "", None, "2025-07-22", "tyc_wayback", "vigente",
    "TyC Earn ARS de Fiwind: los saldos se invierten en Delta Pesos, administrado por Delta Asset Management",
    "https://web.archive.org/web/20250722144348/https://www.fiwind.io/terms/earn/ars", "",
    "Capturas del 22-jul-2025 al 13-abr-2026 nombran Delta Pesos. Las capturas de 2022 de fiwind.io/faq/rendimientos no nombran fondo. Clase no nombrada.")
add(*FW, "Delta Pesos", 536, 63473, "", None, "2025-08-13", "convenio", "inicio",
    "convenio de colocacion de Fiwind Capital S.A. con Delta Asset Management S.A.: Delta Pesos y Cohen Pesos",
    AIF + "C9C4AABE-912C-4E54-8389-949FBE73C763", "",
    "Presentado el 20-ago-2025, vigencia 60 meses. Fiwind Capital es ACDI integral del grupo Fiwind.")
add(*FW, "Toronto Trust Ahorro", 707, 63683, "", None, "2025-08-06", "convenio", "inicio",
    "convenio suscripto con BACS (Toronto Trust Ahorro)",
    AIF + "BCBC4A1F-3795-42B4-8A25-58D74AB093A1", "",
    "Presentado el 20-ago-2025. Ningun TyC de Fiwind nombra Toronto Trust; puede ser oferta de inversion de la app y no barrido del saldo.")
add(*FW, "Max Ahorro Pesos", 1288, 85371, "", None, "2026-07-15", "convenio", "inicio",
    "convenio de colocacion de Fiwind Capital con Max Capital Asset Management (Max Ahorro Pesos)",
    AIF + "93F3AABD-0161-4EC7-8B37-2D2AD43B5383", "",
    "Presentado el 30-sep-2026. Sin TyC que lo nombre. El fondo casi no tiene PN en la planilla.")

# ---------------------------------------------------------------------------
# Prex
# ---------------------------------------------------------------------------
PX = ("Prex", "Prex Card S.A.S.", "33716797959")
add(*PX, "Allaria Ahorro", 584, 63527, "A", 837, "2023-07-27", "tyc_wayback", "vigente",
    "los rendimientos se obtienen porque tu saldo se invierte en un fondo comun de inversion de liquidez de Allaria Ledesma Fondos Administrados SGFCI",
    "https://web.archive.org/web/20230727/https://www.prexcard.com.ar/ayuda", "",
    "Pagina de ayuda de Prex; primera captura con el texto, seis dias despues del anuncio en prensa (iProUP 21-jul-2023). Capturas de nov-2023, feb, may y jul-2024 repiten el texto. No nombra el fondo exacto ni la clase; clase A por inferencia hasta el salto a la E.")
add(*PX, "Allaria Ahorro", 584, 63527, "A", 837, "2023-09-26", "tyc_wayback", "vigente",
    "cuenta remunerada de Prex: Fondo Comun de Inversion de liquidez de Allaria Ledesma",
    "https://web.archive.org/web/20230926051139/https://www.prexcard.com.ar/cuenta-remunerada", "",
    "Capturas del 26-sep-2023 al 1-ene-2025. No nombra el fondo exacto ni la clase. Prensa: iProUP 21-jul-2023 anuncia el lanzamiento.")
add(*PX, "Allaria Ahorro", 584, 63527, "E", 5127, "2024-01-03", "reglamento", "vigente",
    "clase E: suscripciones realizadas por cualquier clase de sujeto por canales digitales de proveedores de servicios de pago inscriptos en el BCRA, mediante ACDI",
    AIF + "6232CAC3-C6B0-4E33-8252-43CD29B5BF4B", "documentos/63527/",
    "Adenda aprobada el 3-ene-2024, presentada el 15-ene-2024. No nombra a Prex.")
add(*PX, "Allaria Ahorro", 584, 63527, "E", 5127, "2025-07-14", "planilla_salto", "cambio_clase",
    "la clase A pierde unos $59 mil millones y la clase E nace con $57 mil millones el mismo dia", PLAN, PARQ,
    "Fecha del paso de la clase A a la clase E. Fin del spell A el 11-jul-2025 (ultimo dia habil previo).")
add(*PX, "Allaria Ahorro", 584, 63527, "E", 5127, "2025-09-01", "tyc_wayback", "vigente",
    "ayuda de Prex: los rendimientos del saldo en pesos provienen del FCI de liquidez de Allaria",
    "https://www.prexcard.com.ar/centro-de-ayuda/mis-rendimientos/cuenta-remunerada-en-pesos/como-se-obtienen-los-rendimientos-de-mi-saldo-en-pesos", "",
    "Capturas de sep y nov-2025. Prensa (iProfesional 1-oct-2025) dice clase E.")

# ---------------------------------------------------------------------------
# Lemon
# ---------------------------------------------------------------------------
LM = ("Lemon", "Digifin S.A. (ex Findi S.A.)", "30715735608")
add(*LM, "Adcap Ahorro Pesos Fondo de Dinero", 1106, 81208, "", None, "2022-12-06", "tyc_wayback", "inicio",
    "Anexo I, terminos y condiciones money market (13-oct-2022): inversiones en el FCI Adcap Ahorro Pesos Fondo de Dinero a traves de Adcap Securities Argentina S.A.",
    "https://web.archive.org/web/20221206/https://digifin.ghost.io/anexo-i-terminos-y-condiciones-money-market/", "",
    "Unica captura de la pagina; el texto esta fechado 13-oct-2022 (fecha de publicacion del anexo). Primer vinculo no integrado de Lemon, anterior a Fima Premium. Clase no nombrada; la clase PSP H del fondo casi no tiene PN, asi que el float habra entrado por la clase A, que es chica (menos de $1.000 millones hasta 2023).")
add(*LM, "Adcap Ahorro Pesos Fondo de Dinero", 1106, 81208, "", None, "2024-11-11", "tyc_wayback", "fin",
    "contrato de adhesion money market (PDF de ago-2024): cuenta cuotapartista en Banco Coinag e inversion en cuotapartes clase P de Fima Premium",
    "https://web.archive.org/web/20241111id_/https://digifin.ghost.io/content/files/2024/08/_DIGIFIN-S.A.---CONTRATO-DE-ADHESIO-N---LEY-24.240---Money-Market--1-.pdf", "",
    "Primera captura que nombra otro fondo. El cambio real es anterior: la clase P de Fima Premium recibe plata desde el 15-jul-2024 y el PDF es de agosto de 2024. El TyC de nov-2023 no nombra fondo.")
add(*LM, "Fima Premium", 445, 63383, "P", 4556, "2024-11-11", "tyc_wayback", "vigente",
    "contrato de adhesion money market (PDF de ago-2024): el usuario instruye la inversion de su saldo en cuotapartes clase P de Fima Premium, via cuenta cuotapartista en Banco Coinag",
    "https://web.archive.org/web/20241111id_/https://digifin.ghost.io/content/files/2024/08/_DIGIFIN-S.A.---CONTRATO-DE-ADHESIO-N---LEY-24.240---Money-Market--1-.pdf", "",
    "Identifica al colocador: Banco Coinag (ACDI 100176), que no registra convenios en su ficha de la CNV.")
add(*LM, "Fima Premium", 445, 63383, "P", 4556, "2023-12-15", "reglamento", "vigente",
    "clase P: suscripciones realizadas por cualquier clase de sujeto por canales digitales de proveedores de servicios de pago inscriptos en el BCRA",
    AIF + "03C7F512-7400-40E5-BBB2-9B277FC696C1", "documentos/63383/",
    "Adenda del 10-ene-2024 (aprobacion 15-dic-2023, res. 2023-53), presentada el 19-feb-2024.")
add(*LM, "Fima Premium", 445, 63383, "P", 4556, "2024-07-15", "planilla_alta", "inicio",
    "primer dia con PN positivo de la clase P", PLAN, PARQ, "")
add(*LM, "Fima Premium", 445, 63383, "P", 4556, "2024-11-11", "tyc_wayback", "vigente",
    "TyC Money Market de Digifin: cuotapartes clase P del FCI Fima Premium, administrado por Galicia Asset Management",
    "https://web.archive.org/web/20241111092428/https://digifin.ghost.io/t-c-mm/", "",
    "Capturas del 11-nov-2024 al 12-mar-2026; el PDF de ago-2024 ya nombra la clase P. El TyC nombra fondo y clase.")
add(*LM, "Fima Premium", 445, 63383, "P", 4556, "2026-06-22", "planilla_salto", "fin",
    "la clase P pasa de $26,3 mil millones a cero el 23-jun-2026", PLAN, PARQ,
    "Mismo dia en que la clase F de Vinci Compass Liquidez aparece con $29 mil millones.")
add(*LM, "Vinci Compass Liquidez", 1156, 82286, "F", 6543, "2026-06-04", "reglamento", "vigente",
    "clases F y G: suscripciones por canales digitales de PSP inscriptos en el BCRA cuando el PSP supera un umbral de tenencia",
    AIF + "012EDBCC-88F2-4E22-A1F8-7190191A35DE", "documentos/82286/",
    "DI-2026-38-APN-GFCI (4-jun-2026). HR del 11-jun-2026 fija honorarios de la clase F.")
add(*LM, "Vinci Compass Liquidez", 1156, 82286, "F", 6543, "2026-06-23", "planilla_alta", "inicio",
    "primer dia con PN positivo de la clase F ($29 mil millones)", PLAN, PARQ, "")
add(*LM, "Vinci Compass Liquidez", 1156, 82286, "F", 6543, "2026-06-23", "tyc", "vigente",
    "TyC Money Market de Digifin (modificado 23-jun-2026): los saldos se invierten en Vinci Compass Liquidez FCI",
    "https://digifin.ghost.io/t-c-mm/", "",
    "El TyC no nombra la clase; F segun el blog de Lemon y prensa (La Nacion 4-ago-2026).")

# ---------------------------------------------------------------------------
# AstroPay y la clase D de Consultatio Zero
# ---------------------------------------------------------------------------
AP = ("AstroPay", "AstroPay (entidad local no informada en el TyC)", "")
add(*AP, "Consultatio Zero", 1158, 82292, "D", 3924, "2022-09-27", "reglamento", "vigente",
    "clases D y E: suscripciones desde proveedores de servicios de pago segun la definicion de la Comunicacion A 6859 del BCRA, por umbral de tenencia",
    AIF + "A1132C37-FB12-4C4D-8408-1B89D63D9542", "documentos/82292/",
    "DI-2022-48-APN-GFCI (27-sep-2022), adenda ST Zero presentada el 31-oct-2022. No nombra billetera.")
add("(no identificada)", "", "", "Consultatio Zero", 1158, 82292, "D", 3924, "2023-01-20", "planilla_alta", "inicio",
    "primer dia con PN positivo de la clase D; llega a $201 mil millones", PLAN, PARQ,
    "Algun PSP usa la clase D desde ene-2023, mas de dos anios antes de la primera captura de AstroPay. Billetera no identificada: a auditar. ACA Valores tiene convenio con Southern Trust para Consultatio Zero desde el 3-oct-2022 (AIF 695B7363).")
add(*AP, "Consultatio Zero", 1158, 82292, "", None, "2025-05-20", "tyc_wayback", "vigente",
    "TyC earnings-argentina de AstroPay: los fondos se invierten en ST Zero FCI, administrado por Southern Trust",
    "https://web.archive.org/web/20250520204114/https://www.astropay.com/rest-of-the-world/earnings-argentina", "",
    "Capturas del 20-may-2025 al 18-may-2026. El TyC sigue nombrando a Southern Trust aunque el fondo ya figura como Consultatio Zero de One618. No nombra la clase.")
add(*AP, "Consultatio Zero", 1158, 82292, "D", 3924, "2025-10-01", "prensa", "vigente",
    "iProfesional, 1-oct-2025: AstroPay remunera saldos con la clase D de Consultatio Zero",
    "", "", "Solo prensa para la clase. La clase D tiene saltos de PN muy grandes en 2026 (de 1,5 a 95 mil millones dentro del mes): no parece solo float minorista de una billetera.")

# ---------------------------------------------------------------------------
# Claro Pay
# ---------------------------------------------------------------------------
CP = ("Claro Pay", "OPM Argentina S.A.", "30680743068")
add(*CP, "SBS Ahorro Pesos", 577, 63522, "X", None, "2020-02-19", "reglamento", "vigente",
    "clase X: suscripciones realizadas desde proveedores de servicios de pago conforme la Comunicacion A 6859 del BCRA",
    AIF + "0ED30E15-5FDB-44BF-973A-8C3398312318", "documentos/63522/",
    "Res. 20640 (19-feb-2020). La planilla no tiene clase X en SBS Ahorro Pesos: tiene A, B, C y D (C y D desde nov-2021).")
add(*CP, "SBS Ahorro Pesos", 577, 63522, "", None, "2024-12-10", "tyc_wayback", "vigente",
    "TyC de Claro Pay (legals.html): los saldos se invierten en SBS Ahorro Pesos FCI, administrado por SBS Asset Management",
    "https://web.archive.org/web/20241210230406/https://claropay.com.ar/p/claropay/legals.html", "",
    "Capturas del 10-dic-2024 al 3-jul-2026; TyC vigente, seccion 6.1. Clase no nombrada; prensa dice A.")

# ---------------------------------------------------------------------------
# Global66
# ---------------------------------------------------------------------------
G6 = ("Global66", "ARGPAGOS S.A.", "")
add(*G6, "Vinci Compass Liquidez", 1156, 82286, "", None, "2026-04-13", "tyc", "inicio",
    "TyC Cuenta Remunerada ARS de Global66, version 1 del 13-abr-2026: Compass Liquidez FCI, administrado por Investis",
    "https://global-files-statics.s3.us-east-1.amazonaws.com/TC-Cuenta-Remunerada-ARS+-Global66-13-04-2026+.pdf", "",
    "Clase no nombrada; prensa dice A, comparatasas D.")
add(*G6, "Vinci Compass Liquidez", 1156, 82286, "D", 6160, "2026-03-27", "planilla_alta", "inicio",
    "primer dia con PN positivo de la clase D ($2,6 millones); llega a $5 mil millones", PLAN, PARQ,
    "Asignacion de Global66 a la clase D por inferencia (unica clase PSP activa del fondo antes de la F de Lemon).")

# ---------------------------------------------------------------------------
# Naranja X
# ---------------------------------------------------------------------------
NX = ("Naranja X", "Naranja Digital Compañía Financiera S.A.U.", "30716639645")
add(*NX, "Fima Premium", 445, 63383, "N", 6564, "2026-02-11", "reglamento", "vigente",
    "clase N: suscripciones realizadas a traves de la plataforma NaranjaX, en su calidad de entidad financiera inscripta en el BCRA, mediante ACDI",
    AIF + "52C9C118-81F1-4F5A-817F-BF90BF049E66", "documentos/63383/",
    "Adenda del 11-feb-2026 presentada el 26-feb-2026. El documento nombra la billetera.")
add(*NX, "Fima Premium", 445, 63383, "N", 6564, "2026-08-05", "planilla_alta", "inicio",
    "primer dia con PN positivo de la clase N; llega a $177 mil millones en septiembre", PLAN, PARQ,
    "El TyC de Naranja X (ene-2026) dice que los saldos devengan intereses a la tasa que fija Naranja X y no nombra FCI.")

# ---------------------------------------------------------------------------
# Cocos
# ---------------------------------------------------------------------------
CC = ("Cocos", "Cocos Capital S.A. (ALyC y ACDI 31538)", "30708424478")
add(*CC, "Cocos Ahorro", 1438, 86331, "A", 4337, "2024-01-15", "planilla_alta", "inicio",
    "primer dia con PN positivo de las clases A y B de Cocos Ahorro", PLAN, PARQ,
    "Clase A = personas humanas (RESFC-2023-22487).")
add(*CC, "Cocos Ahorro", 1438, 86331, "A", 4337, "2026-06-22", "tyc", "vigente",
    "ayuda de Cocos Pay: los pagos se hacen con cuotapartes del FCI COCOA (Cocos Ahorro)",
    "https://intercom.help/cocoscapital/es/articles/11628841-cocos-pay", "",
    "No es barrido del saldo: el usuario paga con cuotapartes que ya tiene. Una sola fuente de la billetera.")

# ---------------------------------------------------------------------------
# Reba
# ---------------------------------------------------------------------------
RB = ("Reba", "Reba Compañía Financiera S.A. (ACDI 32178)", "30628284357")
add(*RB, "MAF Money Market", 637, 63584, "", None, "2022-10-28", "convenio", "inicio",
    "modelo de oferta de servicios de colocacion y distribucion integral de FCI: MAF Money Market, MAF Estrategia y Transatlantica Liquidez Pesos",
    AIF + "A60852EE-9DE1-4774-95AE-1046FFECC76A", "",
    "Presentado el 16-abr-2024, vigencia 60 meses. Reba es compania financiera con app; sin TyC que diga que el saldo se invierte en el fondo. Candidato a auditar.")

# ---------------------------------------------------------------------------
# Cresium
# ---------------------------------------------------------------------------
add("Cresium", "Cresium S.A.", "30718456602", "MAF Money Market", 637, 63584, "", None, "2026-04-20", "tyc_wayback", "vigente",
    "terminos de Cresium: los saldos se invierten en MAF Money Market, administrado por Mariva Asset Management",
    "https://web.archive.org/web/20260420/https://cresium.com/terminos", "",
    "Primera captura de /terminos; la pagina de cuenta remunerada y las preguntas frecuentes del 12-may-2026 nombran a Mariva.")
add("Cresium", "Cresium S.A.", "30718456602", "MAF Money Market", 637, 63584, "", None, "2026-10-15", "tyc", "vigente",
    "TyC de Cresium: los saldos de la Cuenta Virtual se invierten en MAF Money Market",
    "https://cresium.com/terminos", "",
    "PSP para empresas. Fecha = acceso; el TyC (ultima actualizacion oct-2025) no da dia de vigencia.")

# ---------------------------------------------------------------------------
# ARQ (DolarApp)
# ---------------------------------------------------------------------------
AQ = ("ARQ (DolarApp)", "Garpa S.A.", "30716589575")
add(*AQ, "MEGAQM Pesos", 737, 63693, "", None, "2026-04-13", "tyc_wayback", "vigente",
    "legales de ARQ: FCI MEGAQM Pesos, gerente MEGA QM",
    "https://web.archive.org/web/20260413/https://www.arqfinance.com/es-AR/legal", "",
    "Primera captura de /legal con el nombre del fondo; el blog lo nombra desde abr-2026.")
add(*AQ, "MEGAQM Pesos", 737, 63693, "", None, "2026-10-01", "tyc", "vigente",
    "ayuda de ARQ, cuenta de rendimientos en pesos: FCI MEGAQM Pesos, gerente MEGA QM",
    "https://www.arqfinance.com/es-AR/help/articles/what-is-the-earnings-account-in-ars", "",
    "Clase no nombrada. La clase E (PSP) esta activa desde el 15-ago-2024 con PN chico.")
add(*AQ, "MEGAQM Pesos", 737, 63693, "E", 4568, "2023-01-26", "reglamento", "vigente",
    "clase E: suscripciones en pesos, cualquiera sea su monto, por canales digitales de proveedores de servicios de pago inscriptos en el BCRA mediante un ACDI",
    AIF + "6E77186D-DED4-46E7-A3C2-BC4DEBD0E7C5", "documentos/63693/",
    "Res. 22138 (26-ene-2023), adenda Quinquela Pesos presentada el 3-feb-2023. No nombra billetera.")


def main() -> None:
    e = pd.DataFrame(rows)
    e.insert(0, "id_evidencia", [f"E{i:03d}" for i in range(1, len(e) + 1)])
    e["cod_cafci"] = e["cod_cafci"].astype("Int64")
    out = ROOT / "Data" / "crosswalks" / "psp_fci_evidencias.csv"
    e.to_csv(out, index=False)
    print(f"{len(e)} evidencias, {e.billetera.nunique()} billeteras -> {out.relative_to(ROOT)}")
    print(e.tipo_fuente.value_counts().to_string())


if __name__ == "__main__":
    main()
