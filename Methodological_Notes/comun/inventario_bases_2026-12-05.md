# Inventario de bases, 5-dic-2026

Diagnóstico para el encuadre de Martín: efecto de los encajes (A 7429 sobre PSP en ene-2022; vista de FCI MM en abr-2024, may-2024, nov-2024; precancelables en ene-2025; ago-2025) sobre tasas bancarias, carteras de los FCI MM y rendimiento del cliente. No se movió ni se borró nada.

Clave: **Sí** = insumo directo; **Control** = sirve como control o para construir exposición; **Otra línea** = B (liquidez 2025) o C (orden de repago); **Revisar** = roto, desactualizado o duplicado.

## Fondos (Data/processed/FondosCNV)

| Base | Unidad y variación | Cobertura | Uso |
|---|---|---|---|
| `carteras_lineas.parquet` | fondo (lfc) × fecha de cartera × línea; % del PN por plazo fijo de cada banco, caución, pases, títulos | nov-2019 a sep-2026, 82 fondos, 237 mil líneas | **Sí.** Es casi la cartera_detalle que pide Martín. Falta: contraparte a `ent` (56 nombres de plazo fijo, texto libre de la gerente), monto (sale de % × `pn_cartera`), vista sin abrir por banco, sin tasa ni plazo |
| `carteras_encabezado.parquet` | fondo × fecha; PN de cartera, gerente, depositaria | ídem, 19.209 | **Sí**, para pasar % a montos |
| `carteras_ancha.parquet` | fondo × semana; % por rubro, n de bancos | ídem, 17.642 (185 con `cartera_valida = 0`) | **Sí**, versión agregada de lo anterior |
| `panel_fondo_semana.dta` / `.parquet` | fondo × semana; PN, flujo, TNA bruta, honorario, composición | ene-2020 a sep-2026, 17.893 | **Sí.** Contra esta se reconcilia la cartera_detalle. `tiene_cartera` cae a 91% en 2026 |
| `panel_fondo_semana_planilla.parquet` | ídem, sólo planilla | ídem | **Revisar**: subconjunto de la anterior, intermedio |
| `panel_clase_dia.parquet` | clase × día; VCP, cuotapartes, PN, honorarios | jul-2018 a sep-2026, 287 clases | **Sí.** Rendimiento del cliente (VCP neto de honorarios) por clase |
| `panel_fondo_dia.parquet` | fondo × día; PN, flujo, TNA bruta | ene-2020 a sep-2026 | **Sí**, frecuencia alta para ventanas cortas |
| `planillas_mm.parquet` | clase × día, crudo apilado | ídem | **Revisar**: misma base que `panel_clase_dia` sin derivadas |
| `planillas_por_dia/`, `carteras_por_fondo/` | un archivo por día o por fondo | ídem | **Revisar**: intermedios; ya están apilados |
| `fondos_billeteras_datos.xlsx` | libro para circular (paneles, vínculos PSP, normas, IPC) | hasta sep-2026 | **Sí**, incluye la hoja `normas`. **Duplicado** idéntico (mismo md5) en `Data/` sin trackear |

## Normas (Regulation/)

| Base | Contenido | Uso |
|---|---|---|
| `cronologia_normativa.csv` | 55 comunicaciones con fecha de emisión y vigencia | **Sí.** Ya tiene A 7429, 7988, 8000, 8119, 8189, 8281 y 8289. Ojo: ago-2025 son dos subas (20 a 30 y 30 a 40) separadas por dos semanas |
| `alicuotas_efectivo_minimo.csv` | categoría × mes, alícuota y norma | **Sí**, con `alicuotas_TODO_v1.md` pendiente de cerrar |

## Crosswalks (Data/crosswalks)

| Archivo | Uso |
|---|---|
| `fondos_cnv_lfc.csv`, `fondos_cnv_lista.csv` | **Sí**, llave fondo planilla ↔ ficha |
| `psp_fondo_semana.csv`, `psp_fci_vinculos.csv`, `psp_fci_evidencias.csv`, `psp_clases_reglamento.csv`, `vinculos_vs_planilla.csv`, `clases_huerfanas.csv` | **Sí** para A 7429: qué fondo o clase recibe saldos de billeteras, semana a semana |
| `psp_fci_map.csv` | **Revisar**: versión de julio, superada por `psp_fci_vinculos` |
| `cendeu_lenders.csv`, `provincias_arca_indec.csv` | Otra línea |
| Falta | contraparte de plazo fijo de la cartera ↔ `ent`. Es lo que une cartera con balances |

## Bancos

| Base | Unidad | Cobertura | Uso |
|---|---|---|---|
| `balances_bancos.dta` | entidad × mes, 328 variables (311723, 311724, precancelables) | 2018m1 a 2026m4 | **Control** y outcome de cantidades. **Desactualizada**: no tiene `lefi`, `leliq`, `pases_bcra`, `liq_publica`; falta volver a correr `build_dta.do`. `dep_fci_proxy` no es la vista total de los FCI |
| `caracteristicas_bancos.dta` | entidad × mes × código; incluye tasas implícitas | ídem | **Control.** Es la única tasa bancaria del repo y es implícita y mensual. Extremos sin recortar |
| `raw/bcra_balhist`, `raw/cafci/fci_cuentas.csv` | partidas por entidad desde 1994 | | **Control**, serie larga de 311724 |
| `raw/bcra_ief/` | directorios 202605 a 202609 vacíos o casi | | **Revisar** |

Falta para el encuadre: tasa pagada por banco a la vista y al plazo fijo de los FCI (diaria o semanal). La cartera CNV no trae tasa. Candidatos: series de tasas por entidad del BCRA (régimen de transparencia, plazo fijo a 30 días) o TNA implícita por fondo como cota.

## Otras líneas (no sirven al encuadre nuevo)

| Base | Cobertura | Línea |
|---|---|---|
| `processed/cendeu/` (9 bases, 9 GB, microdato identificado, fuera de git) y `raw/bcra_cendeu/` | ago-2024 a jul-2026 | B y C |
| `prestamos_depositos_prov.dta`, `inclusion_prov.dta`, `pda_*` (dta y parquet duplicados) | 2017 a 2026 | Motivación provincial; a lo sumo exposición de bancos a la adopción de billeteras |
| `ipc.dta` | dic-2016 a jun-2026 | **Sí**, para deflactar |
| `Code/output/liquidez_fintech`, `pecking_order` | | B y C |

## Salidas de Code/

Las `a7429_*` (figuras y tablas, de `Code/analysis/test_a7429_*.py`) son el único análisis de la línea A sobre fondos; los scripts no figuran en `Code/analysis/README.md` y tres PDF tienen cambios sin commitear. Los `08_excel_datos.py` y `04` a `07` de `Code/build/FondosCNV` tampoco están en su README.

## Reorganización propuesta (pendiente de confirmación)

1. Borrar `Data/fondos_billeteras_datos.xlsx` (duplicado exacto).
2. Pasar a `Data/raw/FondosCNV/_manifests_lote/` los 94 `manifest_*_b*` y `manifest_lote_*`.
3. Borrar intermedios reconstruibles: `planillas_mm.parquet`, `panel_fondo_semana_planilla.parquet`, `pda_*.parquet` que duplican un `.dta`, `Code/output/tmp/`, `.duckdb_tmp/`, `Data/processed/cendeu/.tmp/`, `raw/FondosCNV/vinculos_psp/_to_delete/`.
4. Borrar la copia huérfana `Documents/GitHub/personal/Fintech-Dynamics`.
5. Mover `test_a7429_*.py` a `Code/analysis/fondos_encajes/` y documentar 04 a 08 en el README de FondosCNV.
6. Separar `Data/processed/` en `fondos/`, `bancos/`, `geo/` y dejar `cendeu/` aparte, con las rutas de los `.do` actualizadas.
7. Antes de la entrega de Martín: crosswalk contraparte ↔ `ent`, volver a pedir las 24 carteras cortadas y volver a correr `build_dta.do`.
