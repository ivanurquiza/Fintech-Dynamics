# Vínculos billetera, fondo money market y clase (2018 a 2026)

Nota de trabajo. Primera versión del 15 de octubre de 2026; segunda ronda del 3 y 4 de noviembre de 2026; búsqueda a fondo de Ualá y SBS el 26 de noviembre de 2026. Acompaña a `Data/crosswalks/psp_fci_evidencias.csv`, `Data/crosswalks/psp_fci_vinculos.csv` y `Data/crosswalks/psp_fondo_semana.csv`. Documenta cómo se armaron las tablas, qué dice cada fuente, qué se infiere y qué no cierra con la planilla diaria.

## 1. Qué cambió en la segunda ronda

La primera ronda produjo una tabla de 18 vínculos cargada a mano, con dos fuentes por fila. La segunda ronda separa la evidencia de la inferencia: `psp_fci_evidencias.csv` tiene una fila por documento o por dato de la planilla (64 filas, con cita literal, URL y archivo local), y `psp_fci_vinculos.csv` se deriva de ahí con reglas fijas en `Code/build/FondosCNV/06_vinculos_psp.py`. La tabla de vínculos no se edita a mano: si falta algo se agrega una evidencia en `05_evidencias_psp.py` y se vuelve a correr. `04_dummy_psp.py` convierte los vínculos en la dummy fondo por semana.

Además se hicieron tres barridos sistemáticos que la primera ronda no tenía:

**A. Convenios de colocación.** Registro completo de agentes de colocación y distribución de la CNV (193 ACD-FCI Integral y 49 ACD-FCI, 206 entidades distintas) y la ficha de cada uno. De las fichas se tomaron todas las presentaciones de "Suscripción y rescisión de convenios de colocación" (971, de 127 agentes, desde 2018), los informes del art. 25 (140) y los "detalle de fondos que coloca" (74). De cada presentación se leyó el formulario de la AIF: tipo (suscripción o rescisión), fecha del convenio, meses de vigencia, observaciones y lista de fondos. 612 presentaciones de 103 agentes incluyen al menos uno de los 82 money market.

**B. Clases de canal PSP en los reglamentos.** De las fichas de los 82 fondos se tomaron las 636 presentaciones de reglamento de gestión y los 638 hechos relevantes. Para las 518 de reglamento presentadas desde 2019 se bajaron los 542 adjuntos (330 MB; 462 con texto, 80 son escaneos o .doc viejos) y se buscaron las cláusulas de clases que mencionan proveedores de servicios de pago, billeteras, cuentas de pago o nombres de billeteras. Salen 65 clases en 27 fondos (`Data/crosswalks/psp_clases_reglamento.csv`), con la fecha de la primera presentación y, cuando el formulario la trae, la resolución y fecha de aprobación. También se extrajo el texto de 521 hechos relevantes; aportan poco (honorarios y cambios de gerente), salvo el de sustitución de gerente de Mercado Fondo.

**D. Planilla.** Para las 286 clases de los 82 fondos: primer día con PN positivo, último día con PN relevante y saltos diarios de más de $5 mil millones que superan la mitad del PN (`Data/raw/FondosCNV/vinculos_psp/planilla_eventos_clase.csv`: 247 altas, 44 bajas, 2.319 saltos). El 4 de noviembre se agregó el cruce en sentido inverso (`07_planilla_vs_vinculos.py`): cada vínculo se compara con el alta y la baja de su clase en la planilla, y cada clase con plata que ningún vínculo cubre se lista con los convenios y hechos relevantes presentados en los 120 días alrededor de su alta. Los resultados están en la sección 4.

**C. TyC y Wayback.** Para 21 dominios de billeteras se pidieron a la API CDX de la Wayback Machine todas las capturas de páginas de legales, términos, cuenta remunerada, rendimientos, ayuda y preguntas frecuentes, se bajó una por trimestre y por URL (y una por mes para las URL conocidas de TyC) y se buscó en el texto el nombre de alguno de los 82 fondos o de sus gerentes. Wayback estuvo caída o muy lenta buena parte de la sesión del 3 y 4 de noviembre (503 intermitentes), así que el barrido quedó incompleto: cubrió Personal Pay, Prex, Claro Pay, AstroPay, Lemon (lemon.me y digifin.ghost.io), Global66, Ualá, Naranja X, Fiwind, Cocos, Reba, Cresium, ARQ, Mercado Pago, Belo y Buenbit; y también Ripio, N1U, Ank, Cencopay, Yoy, Lemon Cash y Let'sBit, sin ningún hallazgo. Las páginas renderizadas con JavaScript (Lemon, Ualá antes de 2024, Naranja X, Fiwind, Belo, Reba) no dejan texto en las capturas, y ahí el método no ve nada. Las 1.486 capturas revisadas, con lo que encontró cada una o la marca de que no encontró nada, están en `Data/raw/FondosCNV/vinculos_psp/wayback_capturas.csv`.

Los índices crudos de A y B (presentaciones, formularios, adjuntos con guid, texto extraído) quedaron en `Data/raw/FondosCNV/vinculos_psp/`, fuera de git, y los adjuntos en `Data/raw/FondosCNV/documentos/<lfc>/`. Cualquier fila se puede verificar abriendo `https://aif2.cnv.gov.ar/Presentations/publicview/{guid}`.

## 2. Reglas de datación y de nivel

Las aplica `06_vinculos_psp.py`; se transcriben para que la tabla se pueda auditar sin leer el código.

*Spells.* Dentro de cada par billetera y fondo hay un spell por clase que nombre alguna evidencia que no sea un reglamento (TyC, planilla, convenio o prensa). Las evidencias sin clase se asignan a todos los spells del par; si ninguna evidencia nombra una clase, el spell queda con clase en blanco. Una clase que sólo aparece en un reglamento no crea spell: la aprobación de un canal no es un vínculo.

*Inicio.* La evidencia más temprana con `que_dice` igual a inicio o cambio de clase y de tipo convenio, alta en planilla, salto en planilla o hecho relevante; `tipo_fecha_inicio` guarda cuál fue. Si no hay ninguna, la primera captura de TyC o Wayback, marcada `observada` (cota superior del inicio). Si sólo hay prensa, la fecha de la nota. Cuando un hecho relevante fija una fecha de efecto distinta de la de presentación (el inicio de actividad de Mercado Fondo Ahorro, la sustitución de gerente de Mercado Fondo) se usa la fecha de efecto.

*Fin.* La evidencia más temprana con `que_dice` igual a fin: rescisión de convenio, PN de la clase que cae a cero o captura que nombra otro fondo. Un salto de planilla marcado como cambio de clase cierra el spell de la clase anterior el día hábil previo. Una sustitución de gerente parte el spell en dos, uno por gerente. Si no hay nada, queda vacío.

*Nivel.* Confirmado si hay al menos dos familias de fuentes independientes (CNV, planilla, billetera) y una de ellas es CNV o planilla; probable si hay una sola familia que no sea prensa; indicio si sólo hay prensa. Un reglamento cuenta como fuente CNV sólo si la clase que define aparece también en una fuente de la billetera o de la planilla (el caso de Fima Premium P con Lemon). Si la billetera no nombra la clase, el reglamento no suma, porque define un canal y no un vínculo.

*Tipo de vínculo.* Un convenio de colocación prueba que la billetera puede vender el fondo, no que el saldo de la cuenta se invierta en él. Si la única fuente de un spell es el convenio (ninguna TyC, planilla, hecho relevante ni nota de prensa habla del vínculo), `tipo_vinculo` queda en `oferta_inversion`; en los demás casos, `saldo_remunerado`. Hoy son tres: Fiwind con Toronto Trust Ahorro y con Max Ahorro Pesos, y Reba con MAF Money Market. La dummy principal los deja afuera; `psp_any_amplia` los incluye. La distinción está pendiente de discusión.

*Integración.* `integrado` sale de la propiedad de la gerente (tabla `GRUPOS` en el script), no de las evidencias. Mercado Fondo es no integrado hasta el 31 de mayo de 2025 (gerente Industrial Asset Management) e integrado desde el 1 de junio (Mercado Pago Asset Management). Los demás integrados son Ualá, Naranja X y Cocos.

*Dummy.* `psp_fondo_semana.csv` marca `psp_any = 1` en la semana (cierre viernes) si algún vínculo del fondo está vigente: inicio hasta el viernes y fin vacío o posterior al lunes. `psp_any_estricta` sólo cuenta inicios de tipo convenio, planilla o hecho relevante, y deja afuera los observados en TyC y los de prensa. `psp_int` y `psp_noint` separan por `integrado`; `n_vinculos` cuenta los vigentes. Todas estas columnas cuentan sólo vínculos de saldo remunerado; `psp_any_amplia` agrega los de oferta de inversión.

## 3. Resultado

23 vínculos de 15 billeteras: 13 confirmados y 10 probables, ninguno que dependa sólo de prensa; 20 de saldo remunerado y 3 de oferta de inversión. Inicios: 7 por alta en planilla, 7 por convenio, 1 por salto en planilla, 1 por hecho relevante y 7 observados en TyC.

| Billetera | Fondo y clase | Integrado | Desde (tipo) | Hasta | Nivel |
|---|---|:-:|---|---|---|
| Mercado Pago | Mercado Fondo A (gerente IAM) | 0 | 19-feb-2020 (planilla, censurado) | 30-may-2025 | confirmado |
| Mercado Pago | Mercado Fondo A (gerente MPAM) | 1 | 1-jun-2025 (hecho relevante) | | confirmado |
| Mercado Pago | Mercado Fondo Ahorro A | 1 | 11-mar-2025 (convenio) | 5-ago-2025 | confirmado |
| Ualá | Ualintec Ahorro Pesos A | 1 | 17-feb-2022 (convenio) | | confirmado |
| Ualá | SBS Ahorro Pesos | 0 | 2-oct-2019 (prensa) | | indicio |
| Personal Pay | Delta Pesos X | 0 | 15-dic-2022 (convenio de Delta AM) | | confirmado |
| Fiwind | Delta Pesos | 0 | 13-ago-2025 (convenio) | | confirmado |
| Fiwind | Toronto Trust Ahorro | 0 | 6-ago-2025 (convenio) | | probable |
| Fiwind | Max Ahorro Pesos | 0 | 15-jul-2026 (convenio) | | probable |
| Prex | Allaria Ahorro A | 0 | 27-jul-2023 (observada) | 11-jul-2025 | probable |
| Prex | Allaria Ahorro E | 0 | 14-jul-2025 (salto planilla) | | confirmado |
| Lemon | Adcap Ahorro Pesos | 0 | 6-dic-2022 (observada; TyC del 13-oct-2022) | 11-nov-2024 | probable |
| Lemon | Fima Premium P | 0 | 15-jul-2024 (planilla) | 22-jun-2026 | confirmado |
| Lemon | Vinci Compass Liquidez F | 0 | 23-jun-2026 (planilla) | | confirmado |
| AstroPay | Consultatio Zero | 0 | 20-may-2025 (observada) | | probable |
| (no identificada) | Consultatio Zero D | 0 | 20-ene-2023 (planilla) | | probable |
| Claro Pay | SBS Ahorro Pesos | 0 | 10-dic-2024 (observada) | | probable |
| Global66 | Vinci Compass Liquidez D | 0 | 27-mar-2026 (planilla) | | confirmado |
| Naranja X | Fima Premium N | 1 | 5-ago-2026 (planilla) | | confirmado |
| Cocos | Cocos Ahorro A | 1 | 15-ene-2024 (planilla) | | confirmado |
| Reba | MAF Money Market | 0 | 28-oct-2022 (convenio) | | probable |
| Cresium | MAF Money Market | 0 | 20-abr-2026 (observada) | | probable |
| ARQ (DolarApp) | MEGAQM Pesos | 0 | 13-abr-2026 (observada) | | probable |

Mercado Fondo arranca el 19-feb-2020 porque ese es el primer día del fondo en la sección money market de la planilla; la relación con Mercado Pago existe desde la creación de las clases en noviembre de 2018, pero la planilla empieza en enero de 2020 y la primera captura del TyC que nombra el fondo es de noviembre de 2020. Es un inicio censurado por la izquierda, no una fecha de entrada.

**Cobertura por semestre** (fondos con al menos una semana con la dummy en 1, sobre los fondos presentes en el panel; `psp_any` y sus derivadas cuentan sólo vínculos de saldo remunerado, `amplia` suma los de oferta de inversión):

| Semestre | Fondos | psp_any | no integrados | integrados | estricta | amplia |
|---|---:|---:|---:|---:|---:|---:|
| 2020S1 | 34 | 1 | 1 | 0 | 1 | 1 |
| 2020S2 | 39 | 2 | 2 | 0 | 1 | 2 |
| 2021S1 | 41 | 2 | 2 | 0 | 1 | 2 |
| 2021S2 | 46 | 2 | 2 | 0 | 1 | 2 |
| 2022S1 | 47 | 3 | 2 | 1 | 2 | 3 |
| 2022S2 | 50 | 5 | 4 | 1 | 3 | 6 |
| 2023S1 | 54 | 5 | 4 | 1 | 4 | 6 |
| 2023S2 | 54 | 6 | 5 | 1 | 4 | 7 |
| 2024S1 | 59 | 7 | 5 | 2 | 5 | 8 |
| 2024S2 | 63 | 9 | 7 | 2 | 6 | 10 |
| 2025S1 | 66 | 9 | 6 | 4 | 7 | 10 |
| 2025S2 | 68 | 9 | 5 | 4 | 8 | 11 |
| 2026S1 | 62 | 11 | 8 | 3 | 8 | 12 |
| 2026S2 | 65 | 11 | 7 | 4 | 8 | 12 |

Durante 2022 hay cinco fondos tratados con saldo remunerado (Mercado Fondo, SBS Ahorro Pesos por Ualá hasta octubre, Ualintec, Delta Pesos desde diciembre y Adcap Ahorro Pesos por Lemon desde el cuarto trimestre), tres con inicio estricto; MAF Money Market por Reba (octubre de 2022) queda como oferta de inversión. Antes de agosto de 2023 son seis, al sumarse la clase D de Consultatio Zero en enero de 2023 y salir SBS. En el primer semestre de 2020 el único tratado es Mercado Fondo: Ualá con SBS recién se observa en diciembre de 2020, aunque la prensa lo fecha en noviembre de 2019 (ver sección 4). El salto grande sigue siendo posterior a 2023.

## 4. Hallazgos de la segunda ronda

**Ualá con SBS Ahorro Pesos pasa de indicio a confirmado, y termina en octubre de 2022, no en febrero.** Las capturas de la página renderizada de Ualá no traían texto, pero el sitio viejo cargaba cada sección desde `assets/html/pages/*.html` y el sitio Next.js de 2022 lleva el texto embebido en los chunks de `_next/static/chunks/pages/`. Con eso aparecen: la sección Inversiones del 11-dic-2020 ("con tu plata suscribís cuotapartes del fondo SBS Ahorro Pesos FCI, administrado por SBS Asset Management"); el TyC de inversiones capturado el 23-ene-2022, que es el documento fuerte: el cliente instruye "invertir todo o parte de su saldo disponible en su cuenta Ualá" en el fondo, SBS Trading S.A. actúa como ACDI integral y Alau Tecnología gestiona los pagos; y la FAQ de /inversiones que sigue nombrando SBS el 20-abr-2022, dos meses después del alta de Ualintec Ahorro Pesos. La fuente CNV es el convenio de SBS Trading con SBS Asset Management (familia de fondos, renovación automática desde 2016, AIF B5E36C9D), que no nombra a Ualá, con el mismo criterio que se usó para Delta y Personal Pay. El fin es observado: la FAQ del 30-ago-2022 ya habla de "un fondo común de inversión administrado por una Sociedad Gerente" sin nombrarlo, el PDF del TyC que nombra SBS se captura por última vez el 3-oct-2022, y la planilla muestra la mudanza: la clase A de SBS Ahorro Pesos baja de $4.300 a $1.600 millones entre fines de agosto y fines de diciembre de 2022 mientras la clase A de Ualintec sube de $400 a $6.000 millones. Dos consecuencias. Primera, Ualintec Ahorro Pesos tiene alta en planilla el 17-feb-2022 pero recibe el saldo de Ualá recién desde septiembre de 2022; la fecha de convenio es el inicio documental y no el operativo. Segunda, la plata de Ualá en SBS estuvo en la clase A, no en una clase PSP: el reglamento de 2020 crea la clase X para PSP y nunca tuvo PN, y la clase A (3 a 4 mil millones, 1,3 millones de cuentas según la prensa de diciembre de 2021) es la que cae cuando Ualá se va. No se asigna la clase en la tabla porque ningún documento la nombra; queda como inferencia en las notas. El inicio queda en la primera captura (11-dic-2020) por la regla de datación; la prensa fecha el lanzamiento en beta a principios de octubre de 2019 y abierto en noviembre (Endeavor, 27-nov-2019: 52 mil cuentas y $32 millones), así que el vínculo ya existía en toda la ventana de la planilla.


**Lemon usaba Adcap Ahorro Pesos desde octubre de 2022.** El anexo de términos y condiciones "money market" de Digifin, fechado el 13 de octubre de 2022 y capturado el 6 de diciembre de 2022, dice que las inversiones se hacen en el FCI Adcap Ahorro Pesos Fondo de Dinero a través de Adcap Securities Argentina S.A. Es el primer vínculo no integrado documentado antes de 2023 que no es Mercado Pago, y no estaba en la primera ronda. El contrato de adhesión de agosto de 2024 ya nombra la clase P de Fima Premium, con cuenta cuotapartista en Banco Coinag; el paso de un fondo al otro no se ve en la planilla de Adcap (la clase PSP H casi no tiene plata y la A es chica), así que el float de Lemon en 2022 y 2023 era pequeño o entró por una clase genérica.

**Personal Pay y Prex se fechan antes.** La página de cuentas remuneradas de Personal Pay nombra Delta Pesos desde su primera captura, el 17 de marzo de 2023, diez días después del lanzamiento del producto; la ayuda de Prex nombra a Allaria Ledesma desde el 27 de julio de 2023, seis días después del anuncio en prensa. Las dos son cotas superiores que caen muy cerca del lanzamiento real.


**Los convenios registran ACDI y gerente, no billetera.** De los 971 convenios, sólo los de agentes que son la propia billetera identifican el vínculo: Mercado Pago Inversiones (desde marzo de 2025), Ualá Inversiones (febrero de 2022), Fiwind Capital (agosto de 2025), Reba (octubre de 2022) y Cocos Capital. Personal Pay, Prex, Lemon, Claro Pay, AstroPay y Global66 colocan a través de terceros y no aparecen en ningún formulario. La asignación billetera a fondo sigue dependiendo de los TyC, como anticipaba la primera ronda.

**Fechas estrictas nuevas.** Fiwind con Delta Pesos y Cohen Pesos el 13-ago-2025 (antes teníamos "observada jul-2025"); Delta Asset Management registrándose como colocador de su propio fondo "en todos sus roles" el 15-dic-2022, una semana antes del alta de la clase X, que es consistente con la entrada de Personal Pay; Reba con MAF Money Market y Transatlántica Liquidez el 28-oct-2022. Brubank tiene un convenio del 18-nov-2021 pero sobre un fondo que no es money market.

**Mercado Pago sólo registra convenios desde marzo de 2025.** Antes de eso Mercado Fondo se colocaba por Banco Industrial, que figura como ACDI con un "detalle de fondos que coloca" de mayo de 2018. El convenio de MPI del 11-mar-2025 (presentado en marzo para Mercado Fondo Ahorro y en junio agregando Mercado Fondo) coincide con la internalización de la gerente.

**Clases PSP aprobadas pero vacías.** De las 65 clases de canal PSP, sólo 13 tienen PN en la planilla y apenas seis tienen montos relevantes: Delta Pesos X (desde dic-2022), Consultatio Zero D (ene-2023), Fima Premium P (jul-2024 a jun-2026), Allaria Ahorro E (jul-2025), Vinci Compass Liquidez F (jun-2026) y Fima Premium N (ago-2026). El resto (Adcap, BAVSA, Gainvest, Max, Novus, Pellegrini, Único, Wise, IAM, MEGAQM E, Vinci Compass D y E) está aprobado sin uso o con montos de prueba. La aprobación de un canal PSP no es un buen tratamiento; la clase activa sí.

**La clase D de Consultatio Zero tiene plata desde enero de 2023 y no sabemos de quién.** Llega a $201 mil millones. AstroPay recién aparece en Wayback en mayo de 2025. ACA Valores tiene un convenio con Southern Trust para Consultatio Zero desde el 3-oct-2022, una semana después de que se aprobaran las clases D y E. Es el candidato más fuerte a vínculo no integrado durante el período de la A 7429 y la A 7611, y está sin identificar.

**Agentes nuevos con muchos convenios de money market.** Alynk (SBS Ahorro Pesos abr-2021, MEGAQM ago-2024, y una docena más en 2024 a 2026), Don Capital, Truegrit Capital, Les Cinq Capital, Greenfield Capital Markets, Cruzando Fronteras (Consultatio Zero y MEGAQM Pesos, may-2025), Incapital (Vinci Compass Liquidez, nov-2025), Quilmes Bursátil, Wise Capital Securities, LS Capital. Por el patrón (muchos convenios recientes, sin cartera propia) parecen colocadores de fintech, pero no identifiqué qué billetera hay detrás de cada uno. Son el primer lugar donde buscar los vínculos que faltan en 2021 y 2022.

**El cruce con la planilla no mueve ninguna fecha.** `vinculos_vs_planilla.csv` tiene una fila por vínculo. De los 14 vínculos con clase identificada, los siete fechados por planilla coinciden por construcción; los tres fechados por convenio reciben plata a los 0 (Ualá), 2 (Mercado Fondo Ahorro) y 7 días (Personal Pay, clase X), lo que respalda usar el convenio como inicio operativo. AstroPay en Consultatio Zero D es el único caso en que la planilla precede a la captura de TyC (851 días), y ya está tratado como spell aparte sin billetera identificada. Prex en Allaria Ahorro A cae en una clase general con plata desde 2020, así que la planilla no dice nada de Prex. Los dos tramos de Mercado Fondo A se juzgan como uno solo. Los nueve vínculos sin clase (Fiwind, Reba, Claro Pay, Cresium, ARQ, Lemon en Adcap, Ualá en SBS) no se pueden validar por planilla; para ellos el archivo lista qué clases del fondo tenían plata durante la vigencia. Ningún fin fijado queda contradicho por una clase que siga con PN.

**No hay clases huérfanas que escondan una billetera.** `clases_huerfanas.csv` lista las clases con PN máximo mayor a $5 mil millones que ningún vínculo cubre y que no nacieron con el fondo ni son del blanqueo de 2024: 31 clases. Las más grandes son clases institucionales o de tramos por monto: SBS Ahorro Pesos D (alta nov-2021, 44 % del fondo) es por reglamento la clase de personas jurídicas con monto mínimo; Delta Pesos D (abr-2022) es un tramo por inversión total; Fima Premium C y las de Pionero, Balanz y Super Ahorro son clases mayoristas. Los convenios presentados alrededor de cada alta son de agentes bursátiles y bancos (Estructuras Financieras Regionales, Buenos Aires Valores, Centaurus, Aurum, Nuevo Banco de Entre Ríos), no de billeteras. El resultado es negativo pero útil: fuera de Consultatio Zero D, no queda en la planilla una clase grande con alta posterior a 2020 que pida una billetera que no tengamos. Lo que sí deja en claro es que el float de las billeteras que no tienen clase propia (Lemon en Adcap en 2022 y 2023, Ualá en SBS, Claro Pay) está mezclado en clases generales y no se puede medir por planilla.

**Una clase de `psp_clases_reglamento.csv` está mal etiquetada.** Adcap Ahorro Pesos I quedó como clase PSP por el patrón "corresponderán a la clase" tomado del párrafo anterior; el reglamento la define como suscripciones de otros fondos comunes a través del administrador o de Adcap Securities. No se usa en ningún vínculo, pero conviene sacarla si la tabla se publica.

## 5. Inconsistencias (no resueltas)

1. **SBS Ahorro Pesos.** El reglamento de 2020 (res. 20640, 19-feb-2020) crea una clase X para PSP. La planilla no tiene clase X: tiene A, B, C y D, con C y D desde el 9-nov-2021. Ualá estuvo en la clase A (inferencia por la planilla, ver sección 4); no sé en qué clase está Claro Pay.
2. **Allaria Ahorro E.** Aprobada el 3-ene-2024, sin PN hasta el 14-jul-2025. Entre septiembre de 2023 y julio de 2025 Prex habría estado en la clase A, que no es exclusiva de PSP.
3. **Delta Pesos X.** Aprobada el 30-jun-2022 (DI-2022-32), alta en planilla el 22-dic-2022 con PN casi nulo; despega en febrero y marzo de 2023.
4. **Consultatio Zero D.** PN desde el 20-ene-2023, sin billetera identificada hasta 2025, y oscilaciones de $1.500 a $95.000 millones dentro de un mismo mes en 2026.
5. **Mercado Fondo Ahorro.** La clase A deja de tener PN el 5-ago-2025 y el fondo sale de la planilla money market el 19-ene-2026 (renombrado MP Ahorro, DI-2026-2). El vínculo con Mercado Pago sigue, pero fuera del universo.
6. **Lemon.** El mapa anterior tenía como entidad a Bay Treasure Caramel (CUIT 30-71753495-2). Los TyC del producto money market los emite Digifin S.A. (30-71573560-8).
7. **AstroPay.** El TyC vigente nombra ST Zero y Southern Trust; en la planilla el fondo ya es Consultatio Zero de One618.
8. **Mercado Fondo 2018 a 2020.** El inicio en la tabla (19-feb-2020) es el comienzo de la planilla, no de la relación.

## 6. Dudas para auditoría

- ¿Quién usa la clase D de Consultatio Zero desde enero de 2023? Revisar los convenios de ACA Valores (3-oct-2022) y de Cruzando Fronteras (may-2025) y buscar TyC de billeteras que nombren ST Zero en 2023 y 2024.
- Personal Pay: la fecha de inicio (15-dic-2022) sale de un convenio de Delta AM que no nombra a Personal Pay. Si se prefiere una regla más estricta, el inicio pasa al alta de la clase X (22-dic-2022) y el nivel sigue confirmado.
- Reba (28-oct-2022, MAF Money Market y Transatlántica): el convenio existe, pero no hay TyC que diga que el saldo de la app se invierte en el fondo. Puede ser sólo oferta de inversión. Igual con Fiwind y Toronto Trust Ahorro, y con Cocos y los fondos de terceros.
- Prex en la clase A de Allaria Ahorro entre 2023 y 2025: la clase no es exclusiva de PSP y el inicio es observado; el flujo de la clase A en ese período mezcla a Prex con otros minoristas.
- Qué billetera hay detrás de Alynk, Don Capital, Truegrit, Les Cinq, Greenfield, Cruzando Fronteras, Incapital, Quilmes Bursátil, Wise Capital Securities y LS Capital.
- Ualá con SBS: el fin (3-oct-2022) es la última captura que nombra el fondo, no un documento que diga que terminó; no hay captura de Ualá que nombre a Ualintec Ahorro Pesos como destino del saldo (el TyC FCI Ualintec no está archivado). La migración se ve en la planilla entre septiembre y diciembre de 2022. El inicio (11-dic-2020) es la primera captura con texto; la prensa lo lleva a noviembre de 2019.
- Lemon en Adcap Ahorro Pesos (oct-2022 a 2024): una sola captura del TyC y sin rastro en la planilla; el fin (11-nov-2024) es la primera captura que nombra Fima Premium, aunque la clase P recibe plata desde el 15-jul-2024.
- Naranja X: falta una segunda fuente de la billetera; su TyC no nombra FCI.
- 80 adjuntos de reglamentos son escaneos sin texto; pueden esconder clases PSP anteriores a 2022 (Pellegrini Renta Pesos C de 2021, por ejemplo, sólo aparece en documentos de 2024 en adelante).
- La planilla empieza en enero de 2020: todo inicio anterior está censurado.

## 7. Archivos

| Archivo | Qué es |
|---|---|
| `Data/crosswalks/psp_fci_evidencias.csv` | 59 evidencias con cita, URL y archivo local; se genera con `05_evidencias_psp.py` |
| `Data/crosswalks/psp_fci_vinculos.csv` | 23 spells billetera, fondo, clase; se deriva con `06_vinculos_psp.py` |
| `Data/crosswalks/psp_fondo_semana.csv` | dummy fondo por semana; `04_dummy_psp.py` |
| `Data/crosswalks/psp_clases_reglamento.csv` | 65 clases de canal PSP en 27 fondos, con resolución y fecha |
| `Data/crosswalks/vinculos_vs_planilla.csv` | cada vínculo contra el alta y la baja de su clase en la planilla; `07_planilla_vs_vinculos.py` |
| `Data/crosswalks/clases_huerfanas.csv` | 31 clases con plata que ningún vínculo cubre, con convenios y hechos relevantes cercanos al alta; mismo script |
| `Code/build/FondosCNV/cnv_browser_scraper.js` | funciones de navegador con las que se armaron los índices |
| `Data/raw/FondosCNV/vinculos_psp/` (fuera de git) | registro de agentes, presentaciones, formularios AIF, texto de reglamentos y hechos relevantes, eventos de la planilla |
| `Data/raw/FondosCNV/documentos/<lfc>/` (fuera de git) | 542 adjuntos de reglamentos desde 2019 |
| `Data/raw/FondosCNV/documentos/uala/` (fuera de git) | texto del TyC de inversiones de Ualá con SBS (captura del 23-ene-2022) |

`psp_fci_map.csv` queda como estaba hasta revisar esta tabla; la propuesta de reemplazo es la misma de la primera ronda: una vista derivada de `psp_fci_vinculos.csv` con las columnas de depositaria y entidad BCRA, y una tabla aparte de "tecnología de remuneración" para las billeteras que pagan contra balance propio.
