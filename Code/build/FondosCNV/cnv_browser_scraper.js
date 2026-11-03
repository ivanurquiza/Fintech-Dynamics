// cnv_browser_scraper.js
//
// Funciones que se corren en la consola de un navegador con sesion en la CNV
// (el sitio no responde a clientes fuera de Argentina ni a scripts fuera del
// navegador). Con ellas se armaron los indices de Data/raw/FondosCNV/vinculos_psp/
// en octubre y noviembre de 2026:
//
//   agentes_pdic.csv              registro de ACD-FCI (503) y ACD-FCI Integral (504)
//   ficha_agentes_rows.json       filas de las fichas de los 206 agentes (convenios,
//                                 informes art. 25, detalle de fondos que coloca)
//   ficha_fondos_rows.json        reglamentos y hechos relevantes de los 82 fondos
//   forms_raw.json                formulario AIF de cada presentacion (propiedades,
//                                 grilla de fondos, adjuntos con guid)
//   convenios_presentaciones.csv  una fila por presentacion de convenio
//   convenios_fondos.csv          una fila por fondo listado en cada convenio
//   fondos_presentaciones.csv     una fila por presentacion de reglamento o HR
//   reglamentos_texto.json        texto extraido de cada adjunto de reglamento
//   hechos_relevantes_texto.json  idem para hechos relevantes
//
// Orden: (1) y (2) en una pestana de www.cnv.gov.ar; (3) a (5) en una pestana de
// aif2.cnv.gov.ar. Para pasar datos entre origenes se usa window.name, que
// sobrevive a la navegacion. Los adjuntos se bajan con la clave publica del
// servicio de blobs y el texto se extrae con pdf.js (PDF) y JSZip (docx).

// ---------------------------------------------------------------------------
// (1) Registro de agentes: DataTables server-side, 100 por pagina.
// ---------------------------------------------------------------------------
async function registroAgentes(tipoAgente) {            // '503' o '504'
  const out = [];
  for (let start = 0; ; start += 100) {
    const body = new URLSearchParams({ draw: '1', start: String(start), length: '100',
      'search[value]': '', 'search[regex]': 'false', 'order[0][column]': '4', 'order[0][dir]': 'asc',
      apellidoRazonSocial: '', cuitCuil: '', tipoAgente });
    const cols = ['cuitCuil', 'tipoAgente', 'tipoAgenteId', 'tipoPersona', 'apellidoRzonSocial', 'estado', ''];
    cols.forEach((c, i) => { body.set(`columns[${i}][data]`, c); body.set(`columns[${i}][searchable]`, 'true');
      body.set(`columns[${i}][orderable]`, 'true'); body.set(`columns[${i}][search][value]`, ''); body.set(`columns[${i}][search][regex]`, 'false'); });
    const r = await fetch('/SitioWeb/RegistrosPublicos/DataTableAgentesPDIC', { method: 'POST', body, headers: { 'X-Requested-With': 'XMLHttpRequest' } });
    const j = await r.json();
    out.push(...j.data);
    if (out.length >= j.recordsTotal || j.data.length === 0) break;
  }
  return out;   // {id, tipoAgenteId, cuitCuil, apellidoRzonSocial, estado}
}

// ---------------------------------------------------------------------------
// (2) Ficha de un agente o de un fondo: secciones acordeon con tablas
//     FECHA | DESCRIPCION | DOCUMENTO | VER (link a la presentacion AIF).
// ---------------------------------------------------------------------------
async function fichaAgente(id, tipoAgenteId) {
  const r = await fetch(`/SitioWeb/RegistrosPublicos/DetallesRegistrosPublicos/${id}?tipoEntidadId=9&razonSocial=x&tipoAgente=${tipoAgenteId}`);
  const d = new DOMParser().parseFromString(await r.text(), 'text/html');
  const rows = [];
  for (const h of d.querySelectorAll('[id^=heading]')) {
    const title = h.textContent.replace(/\s+/g, ' ').trim();
    if (!/Convenio|Detalle de Fondos|Ficha FCIA|Informes FCIC|Modalidad/i.test(title)) continue;
    const tb = d.getElementById(h.id.replace('heading', 'collapse'))?.querySelector('table');
    if (!tb) continue;
    for (const row of [...tb.rows].slice(1)) {
      const cells = [...row.cells].map(x => x.textContent.replace(/\s+/g, ' ').trim());
      const a = row.querySelector('a[href*=publicview]');
      rows.push({ agente_id: id, sec: title, fecha: cells[0], desc: cells[1], doc: cells[2],
                  guid: a ? (a.href.match(/publicview\/([0-9A-Fa-f-]+)/) || [])[1] : '' });
    }
  }
  return rows;
}

async function fichaFondo(lfc) {   // collapse12_ = reglamentos, collapse6_ = hechos relevantes
  const r = await fetch(`/SitioWeb/FondosComunesInversion/DetallesFCI/${lfc}?denominacion=x&estado=Aprobado%20Lanzado&idEstado=5`);
  const d = new DOMParser().parseFromString(await r.text(), 'text/html');
  const rows = [];
  for (const sec of ['collapse12_', 'collapse6_']) {
    const tb = d.querySelector(`[id^=${sec}] table`);
    if (!tb) continue;
    for (const row of [...tb.rows].slice(1)) {
      const cells = [...row.cells].map(x => x.textContent.replace(/\s+/g, ' ').trim());
      const a = row.querySelector('a[href*=publicview]');
      rows.push({ lfc, sec: sec === 'collapse12_' ? 'RG' : 'HR', fecha: cells[0], desc: cells[1], doc: cells[2],
                  guid: a ? (a.href.match(/publicview\/([0-9A-Fa-f-]+)/) || [])[1] : '' });
    }
  }
  return rows;
}

// ---------------------------------------------------------------------------
// (3) Formulario AIF de una presentacion. El HTML trae var presentation = '<modeloDatos>...'
//     con propiedades (Tipo, Fecha, MesesDeVigencia, Observaciones, NumeroDeResolucion...),
//     grillas (NumeroFCI / NumeroSeleccionado = codigo CNV del fondo) y adjuntos
//     como JSON [{nombreArchivo, guid}].
// ---------------------------------------------------------------------------
async function formularioAIF(guid) {
  const html = await fetch('/Presentations/publicview/' + guid).then(r => r.text());
  const m = html.match(/var presentation ='([\s\S]*?)';\s*\n/);
  if (!m) return null;
  const d = new DOMParser().parseFromString(m[1].replace(/\\'/g, "'"), 'text/xml');
  const props = {}, grid = [], adj = [];
  for (const ent of d.querySelectorAll('entidad')) {
    if (ent.getAttribute('grid')) {
      for (const fila of ent.querySelectorAll('fila')) {
        const row = {};
        for (const p of fila.querySelectorAll('propiedad')) row[p.getAttribute('id')] = p.textContent;
        grid.push(row);
      }
    } else {
      for (const p of ent.querySelectorAll(':scope > propiedad')) {
        const id = p.getAttribute('id'), v = p.textContent;
        if (p.getAttribute('uploader') || v.trim().startsWith('[{')) {
          try { for (const a of JSON.parse(v)) adj.push({ campo: id, nombre: a.nombreArchivo, guid: a.guid }); } catch (e) { props[id] = v; }
        } else props[id] = v;
      }
    }
  }
  return { ft: (html.match(/var formTypeName = '([^']*)'/) || [])[1], pid: (html.match(/var presentationIdGlobal = '([^']*)'/) || [])[1], props, grid, adj };
}

// ---------------------------------------------------------------------------
// (4) Descarga de un adjunto: clave publica + POST al servicio de blobs.
// ---------------------------------------------------------------------------
async function adjunto(guid) {
  const k = await fetch(`/api/ValetKeyProvider/GetPublicValetKey/${guid}?operation=DownloadBlob`).then(r => r.json());
  const fd = new URLSearchParams(); fd.set('ValetKey', k.valetKeyData);
  const r = await fetch(`https://blob.cnv.gov.ar/BlobWebService.svc/DownloadBlob/${guid}`, { method: 'POST', body: fd });
  if (!r.ok) throw new Error('http ' + r.status);
  return await r.blob();
}

// ---------------------------------------------------------------------------
// (5) Texto de un adjunto. pdf.js y JSZip cargados desde cdnjs:
//     pdf.js/3.11.174/pdf.min.js (+ pdf.worker.min.js) y jszip/3.10.1/jszip.min.js.
//     Los PDF escaneados (unos 80 de 542 reglamentos) quedan sin texto.
// ---------------------------------------------------------------------------
async function textoPdf(buf) {
  const pdf = await pdfjsLib.getDocument({ data: buf }).promise;
  const out = [];
  for (let i = 1; i <= pdf.numPages; i++) {
    const pg = await pdf.getPage(i); const tc = await pg.getTextContent();
    out.push(tc.items.map(it => it.str).join(' ')); pg.cleanup();
  }
  const n = pdf.numPages; await pdf.destroy();
  return { text: out.join('\n'), pages: n };
}

async function textoDocx(buf) {
  const z = await JSZip.loadAsync(buf); const f = z.file('word/document.xml');
  if (!f) return { text: '', pages: 0 };
  const xml = await f.async('string');
  return { text: xml.replace(/<\/w:p>/g, '\n').replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"'), pages: 0 };
}

// Para sacar un resultado grande del navegador: un Blob y un <a download>.
function descargar(nombre, blob) {
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nombre;
  document.body.appendChild(a); a.click(); setTimeout(() => a.remove(), 2000);
}

// ---------------------------------------------------------------------------
// (6) Wayback: capturas de los sitios de las billeteras. Desde una pestana de
//     web.archive.org. La API CDX devuelve HTML cuando limita el ritmo: esperar
//     y reintentar. Contenido crudo en /web/{ts}id_/{url}.
// ---------------------------------------------------------------------------
async function capturasCDX(dominio, filtroUrl, desde, hasta) {
  const r = await fetch(`https://web.archive.org/cdx/search/cdx?url=${encodeURIComponent(dominio)}/*&output=json&filter=statuscode:200&filter=original:${encodeURIComponent(filtroUrl)}&from=${desde}&to=${hasta}&limit=30000`);
  const txt = await r.text();
  if (!txt.trim().startsWith('[')) throw new Error('cdx limitado: ' + r.status);
  return JSON.parse(txt).slice(1);   // [urlkey, timestamp, original, mimetype, statuscode, digest, length]
}
