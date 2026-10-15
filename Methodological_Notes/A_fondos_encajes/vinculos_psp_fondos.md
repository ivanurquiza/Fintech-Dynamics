# Vínculos billetera, fondo money market y clase (2018 a 2026)

Nota de trabajo, 15 de octubre de 2026. Acompaña a `Data/crosswalks/psp_fci_vinculos.csv`. Documenta cómo se armó la tabla, qué dice cada fuente, qué se infiere y qué no cierra con la planilla diaria.

## 1. Método

**Universo de fondos.** Los 82 fondos money market en pesos de `fondos_cnv_lfc.csv`. De la ficha CNV de cada uno se bajó el listado completo de "Reglamento de gestión" y "Hechos relevantes" (1.276 presentaciones). Para las 952 presentadas desde 2019 (sin suspensiones ni avisos de derivados) se leyó el formulario de la AIF, que trae el número y la fecha de la resolución o disposición que aprueba cada texto, y se extrajo el texto de 1.019 adjuntos (PDF, docx y doc). 109 son escaneos sin texto. Sobre ese corpus se buscaron las cláusulas de clases que mencionan proveedores de servicios de pago, billeteras, cuentas de pago o nombres de billeteras.

**Billeteras.** Términos y condiciones vigentes y versiones archivadas en la Wayback Machine, leídas con la API CDX desde el navegador de la máquina local (desde la nube web.archive.org está bloqueado). Para cada URL se recorrieron las capturas con contenido distinto y se registró qué fondo y qué gerente nombra cada una.

**Registro de agentes.** Listado de ACDI integrales de la CNV (193 agentes) y ficha de los que pertenecen a grupos de billeteras: Mercado Pago Inversiones, Ualá Inversiones, Fiwind Capital, Cocos Capital, Brubank, Reba. Sus presentaciones de "Suscripción y rescisión de convenios de colocación" traen, en el formulario, la lista de fondos del convenio y su fecha.

**Control con la planilla.** Cada clase identificada se cruzó con `planillas_mm.parquet` por `cod_cafci`: fecha de alta, primera fecha con PN positivo, PN al alta y a la última fecha, y trayectoria diaria cuando hacía falta fechar un cambio.

**Niveles.** "Confirmado" exige dos fuentes independientes, una de tipo 1 a 4. Agregué una regla explícita: cuando el TyC nombra fondo y clase y el reglamento define esa clase como exclusiva del canal PSP, cuento dos fuentes concordantes sobre la misma clase aunque el reglamento no nombre a la billetera. Es el caso de Lemon con Fima Premium P. Cuando el TyC nombra el fondo pero no la clase, la clase se marca como inferida en `notas` y el vínculo queda "probable" aunque la planilla sea muy elocuente. Las fechas tomadas de la planilla se marcan `alta_planilla`; las de Wayback, `observada`.

Los 39 documentos citados quedaron en `Data/raw/FondosCNV/documentos/<lfc>/` con la fecha de presentación en el nombre.

## 2. Resultado

18 vínculos: 5 confirmados, 12 probables y 1 indicio. 

| Billetera | Fondo y clase | Gerente | Integrado | Desde | Hasta | Nivel |
|---|---|---|:-:|---|---|---|
| Mercado Pago | Mercado Fondo A | Industrial AM (BIND) | 0 | 26-nov-2018 (res.) | 31-may-2025 | confirmado |
| Mercado Pago | Mercado Fondo A | Mercado Pago AM | 1 | 1-jun-2025 | | confirmado |
| Mercado Pago | Mercado Fondo Ahorro A | Mercado Pago AM | 1 | 13-mar-2025 | | confirmado |
| Ualá | Ualintec Ahorro Pesos A | Ualintec / Ualá Fondos | 1 | 17-feb-2022 | | confirmado |
| Ualá | SBS Ahorro Pesos | SBS | 0 | obs. oct-2019 | obs. dic-2021 | indicio |
| Personal Pay | Delta Pesos X | Delta | 0 | 22-dic-2022 (planilla) | | probable |
| Fiwind | Delta Pesos (clase s/d) | Delta | 0 | obs. jul-2025 | | probable |
| Prex | Allaria Ahorro A | Allaria | 0 | obs. sep-2023 | 11-jul-2025 | probable |
| Prex | Allaria Ahorro E | Allaria | 0 | 14-jul-2025 | | probable |
| Lemon | Fima Premium P | Galicia AM | 0 | 15-jul-2024 | 22-jun-2026 | confirmado |
| Lemon | Vinci Compass Liquidez F | Investis / Vinci Compass | 0 | 23-jun-2026 | | probable |
| AstroPay | Consultatio Zero (ex ST Zero) D | Southern Trust / One618 | 0 | obs. may-2025 | | probable |
| Claro Pay | SBS Ahorro Pesos (clase s/d) | SBS | 0 | obs. dic-2024 | | probable |
| Global66 | Vinci Compass Liquidez (clase s/d) | Investis | 0 | 13-abr-2026 (TyC) | | probable |
| Naranja X | Fima Premium N | Galicia AM | 1 | 5-ago-2026 | | probable |
| Cocos | Cocos Ahorro A | Cocos AM | 1 | 15-ene-2024 | | probable |
| Cresium | MAF Money Market | Mariva | 0 | obs. oct-2026 | | probable |
| ARQ | MEGAQM Pesos | Mega QM | 0 | obs. oct-2026 | | probable |

Integrados: Mercado Pago desde junio de 2025, Ualá, Naranja X y Cocos. No integrados: Mercado Pago hasta mayo de 2025, Personal Pay, Fiwind, Prex, Lemon (en los dos fondos), AstroPay, Claro Pay, Global66, Cresium, ARQ y Ualá en su etapa SBS. El grupo de cada gerente surge de la denominación y de documentos de la propia gerente (el HR de sustitución firmado por MPAM, la adenda que renombra Ualintec como Ualá Fondos); no revisé estados contables ni actas de accionistas, así que la clasificación por grupo sigue pendiente de la fuente 6.

## 3. Hallazgos que cambian el diseño

**Mercado Fondo no estaba integrado hasta junio de 2025.** La gerente fue Industrial Asset Management, del grupo Banco Industrial, desde la creación de las clases (DI-2018-9, 26-nov-2018) hasta el 31 de mayo de 2025. La sustitución por Mercado Pago Asset Management se aprobó por RESFC-2025-23061 (25-feb-2025) y se hizo efectiva el 1 de junio de 2025, según el hecho relevante del 30 de mayo; la planilla y las capturas de `mercadopago.com.ar/cuenta` coinciden con esa fecha. La nota `integracion_psp_money_market.md` toma a Mercado Fondo como integrado desde 2018, y eso no se sostiene por propiedad. Lo que sí hay desde 2018 es una relación contractual fuerte: el reglamento reserva la clase C a la gerente y a MercadoLibre S.R.L. y sus vinculadas. Para H1 hay dos lecturas posibles y conviene decidir cuál usar antes de estimar: o la integración se define por propiedad de la gerente (y entonces MP es no integrado hasta 2025, con un fondo prácticamente dedicado), o por control económico del canal. La internalización de junio de 2025 es además un cambio dentro del mismo PSP, que es justamente el tipo de variación que la nota de idea pedía.

**Las clases PSP son genéricas.** Salvo Fima Premium N (Naranja X) y Mercado Fondo Ahorro A (Mercado Pago), ningún reglamento nombra a la billetera. Lo habitual es una clase "para suscripciones por canales digitales de PSP vía ACDI". Encontré 37 clases de ese tipo en 24 de los 82 fondos, aprobadas entre febrero de 2020 (SBS Ahorro Pesos X) y octubre de 2026 (Único Liquidez Pesos G, H e I). La asignación billetera a clase sale entonces del TyC, de la prensa o de la planilla, no de la CNV.

**Casi todas las entradas no integradas son posteriores a 2023.** Personal Pay arranca entre diciembre de 2022 y marzo de 2023, Prex en 2023, Lemon en julio de 2024, Claro Pay y AstroPay aparecen en Wayback recién en 2024 y 2025. No encontré ningún vínculo no integrado documentado durante 2022, el período de la A 7429 y la A 7611. Puede ser falta de capturas, pero también puede ser que la entrada responda a la A 7825 o a otra cosa. Esto es lo primero a mirar en la figura de cronología.

**La planilla fecha cambios con precisión diaria.** El 23 de junio de 2026 la clase P de Fima Premium pasa de $26,3 mil millones a cero y la clase F de Vinci Compass Liquidez aparece con $29 mil millones: es el cambio de proveedor de Lemon. El 14 de julio de 2025 la clase A de Allaria Ahorro pierde unos $59 mil millones y nace la clase E con $57 mil millones: es el paso de Prex a su clase PSP. Estos saltos son útiles como eventos, pero confirman la clase sólo por inferencia.

## 4. Inconsistencias (no resueltas)

1. **SBS Ahorro Pesos.** El reglamento de 2020 (RESFC-2020-20640) crea una clase X para PSP. La planilla no tiene clase X en ese fondo; tiene A, B, C y D, con C y D desde noviembre de 2021. No sé en qué clase está Claro Pay.
2. **Allaria Ahorro E.** Aprobada el 3-ene-2024, sin alta en la planilla hasta el 14-jul-2025. Entre julio de 2023 y julio de 2025 Prex habría estado en la clase A.
3. **Delta Pesos X.** Aprobada por DI-2022-32 (30-jun-2022), alta en planilla el 22-dic-2022 con PN casi nulo. El crecimiento empieza en febrero y marzo de 2023.
4. **Clases PSP sin alta en la planilla.** Gainvest Pesos X (nov-2023), Pellegrini Renta Pesos C (ene-2021), BAVSA Ahorro F (abr-2025), Max Money Market I y J (ago-2025), Wise Capital H e I (jun-2025), Adcap Ahorro Dinámico K y L (2022). O no se lanzaron, o reportan con otra letra.
5. **Consultatio Zero D.** El PN oscila entre $1.500 y $95.000 millones dentro de un mismo mes en 2026. No parece el float de una sola billetera minorista.
6. **Mercado Fondo Ahorro.** Sale de la planilla money market el 19-ene-2026, cuando la adenda DI-2026-2 lo renombra MP Ahorro.
7. **AstroPay.** El TyC vigente nombra ST Zero y Southern Trust; en la planilla el fondo ya es Consultatio Zero de One618.
8. **Lemon.** El mapa anterior tenía como entidad a Bay Treasure Caramel (CUIT 30-71753495-2). Los TyC del producto money market los emite Digifin S.A. (30-71573560-8).

## 5. Lo que quedó sin resolver

- Personal Pay: no hay capturas de su TyC de saldos remunerados en Wayback. El vínculo con Delta descansa en el TyC vigente y en una FAQ archivada de enero de 2026; la fecha de inicio sale de la planilla.
- Fecha de entrada de Claro Pay, AstroPay, Fiwind y Global66: sólo hay fechas observadas.
- Naranja X: falta una segunda fuente; su TyC no nombra el fondo.
- Ualá con SBS (2019 a 2021): sólo prensa.
- App YPF (Santander, según prensa, sin fondo nombrado), Cencopay (SBS, según un comparador) y Novus Liquidez X e Y (clases PSP colocadas por PP Inversiones S.A.): sin billetera identificable con documentos.
- Accionistas de las gerentes (fuente 6): no revisados.

## 6. Cómo reemplazar `psp_fci_map.csv`

Propongo dejar `psp_fci_map.csv` como está hasta revisar esta tabla y después reemplazarlo por una vista derivada de `psp_fci_vinculos.csv`, con una fila por billetera, fondo, clase y período, y las mismas columnas de depositaria y entidad BCRA que tiene hoy el mapa. Las billeteras que remuneran contra balance propio (Naranja X antes de 2026, Brubank, Cuenta DNI, Ualá Bank) y MODO pueden seguir en una tabla aparte de "tecnología de remuneración", porque no son vínculos con un fondo. Los códigos que hoy están "a confirmar" en el mapa (Fiwind clase A, Global66 clase A, AstroPay y Claro Pay) quedan reemplazados por las filas de esta tabla, con la clase en blanco cuando no hay documento que la nombre.
