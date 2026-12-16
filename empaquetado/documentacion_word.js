// Arma el .docx de la documentación del SICE a partir de la estructura que escribe
// empaquetado/documentacion.py. Uso: node documentacion_word.js estructura.json salida.docx
// Necesita el paquete «docx» de npm (npm install --prefix empaquetado docx@9.7.1).
"use strict";
const fs = require("fs");
const {
  AlignmentType, BorderStyle, Bookmark, Document, ExternalHyperlink, Footer, Header, HeadingLevel, ImageRun,
  InternalHyperlink, LevelFormat, LineRuleType, Packer, PageBreak, PageNumber, Paragraph, ShadingType, Table, TableCell,
  TableOfContents, TableRow, TabStopType, TextRun, WidthType, VerticalAlign,
} = require("docx");

const [, , entrada, salida] = process.argv;
const datos = JSON.parse(fs.readFileSync(entrada, "utf-8"));

const VERDE = "1F6F43";
const VERDE_CLARO = "E8F3EC";
const GRIS = "5F6B66";
const FUENTE = "Calibri";
const CODIGO = "Consolas";
const ANCHO = 9360; // carta con márgenes de 1": 6.5" en DXA
const ROMANOS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"];
const AVISOS = {
  note: ["Nota", "0B7285", "E3F6F9"], tip: ["Consejo", VERDE, VERDE_CLARO],
  important: ["Importante", "1C4E9A", "E7EEFA"], warning: ["Atención", "A15C00", "FFF4E0"],
  caution: ["Cuidado", "B02A37", "FBE9EB"], cita: [null, "9AA5A0", "F5F7F6"],
};

// --- Numeración: viñetas y listas numeradas (cada lista numerada empieza en su propio número) ---
const inicios = new Set([1]);
let instancia = 0;
const NIVELES = 4;
function niveles(formato, inicio) {
  return Array.from({ length: NIVELES }, (_, nivel) => ({
    level: nivel,
    format: formato === "vineta" ? LevelFormat.BULLET : LevelFormat.DECIMAL,
    text: formato === "vineta" ? ["•", "◦", "▪", "•"][nivel] : `%${nivel + 1}.`,
    start: nivel === 0 ? inicio : 1,
    alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 420 + nivel * 400, hanging: 300 } } },
  }));
}

// --- Texto en línea ---
function runs(tramos, extra = {}) {
  const hijos = [];
  for (const t of tramos || []) {
    if (t.imagen !== undefined) {
      if (t.archivo) hijos.push(imagenRun(t.archivo, 300));
      continue;
    }
    const opciones = {
      text: t.texto, bold: t.negrita || extra.bold, italics: t.cursiva || extra.italics,
      size: extra.size, color: extra.color,
    };
    if (t.codigo) {
      Object.assign(opciones, { font: CODIGO, size: (extra.size || 21) - 2,
        shading: { type: ShadingType.CLEAR, color: "auto", fill: "EEF1EF" } });
    }
    if (t.interno || t.externo) {
      const enlace = new TextRun({ ...opciones, style: "Hyperlink" });
      hijos.push(t.interno ? new InternalHyperlink({ anchor: t.interno, children: [enlace] })
        : new ExternalHyperlink({ link: t.externo, children: [enlace] }));
    } else {
      hijos.push(new TextRun(opciones));
    }
  }
  return hijos;
}

function imagenRun(img, anchoMax) {
  const ancho = Math.min(anchoMax, img.ancho);
  return new ImageRun({
    type: img.tipo, data: fs.readFileSync(img.ruta),
    transformation: { width: ancho, height: Math.round(img.alto * ancho / img.ancho) },
    altText: { title: "Captura", description: "Captura de pantalla del SICE", name: "captura" },
  });
}

// Los párrafos dentro de un aviso llevan su borde izquierdo y su fondo.
function parrafo(opciones, ctx) {
  if (ctx && ctx.caja) {
    const [, color, fondo] = ctx.caja;
    opciones = {
      ...opciones,
      border: { left: { style: BorderStyle.SINGLE, size: 18, color, space: 10 } },
      shading: { type: ShadingType.CLEAR, color: "auto", fill: fondo },
      indent: { ...(opciones.indent || {}), left: ((opciones.indent || {}).left || 0) + 160, right: 160 },
    };
  }
  return new Paragraph(opciones);
}

// --- Tablas ---
function textoCelda(celda) {
  return (celda || []).map((t) => t.texto || "").join("");
}

function anchos(tabla) {
  const columnas = tabla.encabezado.length;
  const pesos = Array.from({ length: columnas }, (_, k) => {
    const largos = [tabla.encabezado, ...tabla.filas].map((fila) => textoCelda(fila[k]).length);
    return Math.min(60, Math.max(5, ...largos));
  });
  const total = pesos.reduce((a, b) => a + b, 0);
  const minimo = Math.min(1000, Math.floor(ANCHO / columnas));
  // Las columnas cortas reciben el mínimo; el resto del ancho se reparte entre las demás según su texto.
  const fijas = new Set();
  let valores = [];
  for (let vuelta = 0; vuelta <= columnas; vuelta++) {
    const libre = ANCHO - fijas.size * minimo;
    const pesoLibre = pesos.reduce((a, p, k) => a + (fijas.has(k) ? 0 : p), 0) || 1;
    valores = pesos.map((p, k) => (fijas.has(k) ? minimo : Math.round(libre * p / pesoLibre)));
    const nuevas = valores.map((v, k) => (v < minimo && !fijas.has(k) ? k : -1)).filter((k) => k >= 0);
    if (!nuevas.length) break;
    nuevas.forEach((k) => fijas.add(k));
  }
  const mayor = valores.indexOf(Math.max(...valores));
  valores[mayor] += ANCHO - valores.reduce((a, b) => a + b, 0); // redondeo: que sumen exacto
  return valores;
}

const BORDE = { style: BorderStyle.SINGLE, size: 4, color: "C9D3CE" };
function tabla(b) {
  const cols = anchos(b);
  const alinear = (k) => ({ centro: AlignmentType.CENTER, derecha: AlignmentType.RIGHT }[b.alineacion[k]] || AlignmentType.LEFT);
  const celda = (contenido, k, encabezado) => new TableCell({
    width: { size: cols[k], type: WidthType.DXA },
    shading: encabezado ? { type: ShadingType.CLEAR, color: "auto", fill: VERDE_CLARO } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    verticalAlign: VerticalAlign.TOP,
    borders: { top: BORDE, bottom: BORDE, left: BORDE, right: BORDE },
    children: [new Paragraph({ alignment: alinear(k), spacing: { before: 0, after: 0, line: 260 },
      children: runs(contenido, { size: 19, bold: encabezado || undefined }) })],
  });
  return new Table({
    width: { size: ANCHO, type: WidthType.DXA },
    columnWidths: cols,
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: b.encabezado.map((c, k) => celda(c, k, true)) }),
      ...b.filas.map((fila) => new TableRow({ cantSplit: true, children: fila.map((c, k) => celda(c, k, false)) })),
    ],
  });
}

// --- Bloques ---
function titulo(b, nivelDoc, ctx) {
  const contenido = runs(b.tramos);
  const hijos = b.marcador ? [new Bookmark({ id: b.marcador, children: contenido })] : contenido;
  const nivel = b.nivel + nivelDoc; // «##» dentro de un documento = Título 3
  if (nivel <= 4) {
    const niveles = [null, HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4];
    return [new Paragraph({ heading: niveles[nivel], children: hijos })];
  }
  return [parrafo({ keepNext: true, spacing: { before: 160, after: 60 }, children: runs(b.tramos, { bold: true, color: GRIS }) }, ctx)];
}

function bloques(lista, ctx = {}) {
  const salida = [];
  for (const b of lista) {
    switch (b.tipo) {
      case "titulo":
        salida.push(...titulo(b, ctx.nivelDoc || 1, ctx));
        break;
      case "parrafo":
        salida.push(parrafo({ children: runs(b.tramos), indent: b.sangria ? { left: 500 } : ctx.sangria ? { left: ctx.sangria } : undefined }, ctx));
        break;
      case "linea":
        salida.push(new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "C9D3CE", space: 1 } }, children: [] }));
        break;
      case "codigo": {
        const lineas = b.texto.split("\n");
        lineas.forEach((linea, k) => salida.push(new Paragraph({
          spacing: { before: k === 0 ? 80 : 0, after: k === lineas.length - 1 ? 160 : 0, line: 240 },
          shading: { type: ShadingType.CLEAR, color: "auto", fill: "F3F5F4" },
          indent: { left: 160 + (ctx.sangria || 0), right: 160 },
          keepLines: true, keepNext: k < lineas.length - 1,
          children: [new TextRun({ text: linea || " ", font: CODIGO, size: 17 })],
        })));
        break;
      }
      case "imagen":
        if (b.archivo) {
          // Interlineado sencillo: con el proporcional, algunos programas recortan la imagen.
          salida.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60, line: 240, lineRule: LineRuleType.AUTO },
            children: [imagenRun(b.archivo, 600)] }));
          if (b.alt) salida.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
            children: [new TextRun({ text: b.alt, italics: true, size: 18, color: GRIS })] }));
        }
        break;
      case "tabla":
        salida.push(tabla(b), new Paragraph({ spacing: { before: 0, after: 80 }, children: [] }));
        break;
      case "aviso": {
        const caja = AVISOS[b.clase] || AVISOS.cita;
        const interior = { ...ctx, caja };
        if (caja[0]) salida.push(parrafo({ keepNext: true, spacing: { before: 120, after: 0 },
          children: [new TextRun({ text: caja[0], bold: true, color: caja[1] })] }, interior));
        const contenido = bloques(b.bloques, interior);
        salida.push(...contenido, new Paragraph({ spacing: { before: 0, after: 60 }, children: [] }));
        break;
      }
      case "lista":
        salida.push(...lista_(b, ctx, ctx.nivelLista || 0));
        break;
      default:
        break;
    }
  }
  return salida;
}

function lista_(b, ctx, nivel) {
  const salida = [];
  let numeracion;
  if (b.ordenada) {
    inicios.add(b.inicio);
    instancia += 1;
    numeracion = { reference: `numeros-${b.inicio}`, level: Math.min(nivel, NIVELES - 1), instance: instancia };
  } else {
    numeracion = { reference: "vinetas", level: Math.min(nivel, NIVELES - 1) };
  }
  const sangria = 420 + (nivel + 1) * 400 - 400;
  for (const elemento of b.elementos) {
    elemento.forEach((hijo, k) => {
      if (k === 0 && hijo.tipo === "parrafo") {
        salida.push(parrafo({ numbering: numeracion, spacing: { after: 60 }, children: runs(hijo.tramos) }, ctx));
      } else if (hijo.tipo === "lista") {
        salida.push(...lista_(hijo, ctx, nivel + 1));
      } else {
        salida.push(...bloques([hijo], { ...ctx, sangria, nivelLista: nivel + 1 }));
      }
    });
  }
  return salida;
}

// --- Portada y contenido ---
function portada() {
  const filaDato = (etiqueta, valor) => new TableRow({ children: [
    new TableCell({ width: { size: 2600, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, color: "auto", fill: VERDE_CLARO },
      margins: { top: 80, bottom: 80, left: 140, right: 140 }, borders: { top: BORDE, bottom: BORDE, left: BORDE, right: BORDE },
      children: [new Paragraph({ children: [new TextRun({ text: etiqueta, bold: true, size: 20 })] })] }),
    new TableCell({ width: { size: 6760, type: WidthType.DXA },
      margins: { top: 80, bottom: 80, left: 140, right: 140 }, borders: { top: BORDE, bottom: BORDE, left: BORDE, right: BORDE },
      children: [new Paragraph({ children: [new TextRun({ text: valor, size: 20 })] })] }),
  ] });
  return [
    new Paragraph({ spacing: { before: 1400, after: 200, line: 240, lineRule: LineRuleType.AUTO }, children: [new ImageRun({ type: "png", data: fs.readFileSync(datos.logo),
      transformation: { width: 96, height: 96 }, altText: { title: "Logo", description: "Logo del SICE", name: "logo" } })] }),
    new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: "SICE", bold: true, size: 96, color: VERDE })] }),
    new Paragraph({ spacing: { after: 120 }, children: [new TextRun({ text: "Sistema de Inventario y Control de Equipos", size: 36, color: "26332D" })] }),
    new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 18, color: VERDE, space: 6 } }, spacing: { after: 360 }, children: [] }),
    new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: "Documentación del proyecto", bold: true, size: 40 })] }),
    new Paragraph({ spacing: { after: 960 }, children: [new TextRun({ text: "Manual de usuario y documentación técnica", size: 26, color: GRIS })] }),
    new Table({ width: { size: ANCHO, type: WidthType.DXA }, columnWidths: [2600, 6760], rows: [
      filaDato("Institución", "CECyTEM Plantel Senguio"),
      filaDato("Versión del programa", `SICE ${datos.version}`),
      filaDato("Fecha del documento", datos.fecha),
      filaDato("Uso", "Interno del CECyTEM Plantel Senguio"),
    ] }),
    new Paragraph({ spacing: { before: 1200 }, children: [new TextRun({
      text: "Copyright © 2026 darkhmdda. Todos los derechos reservados. Prohibida su copia, distribución o venta sin autorización del titular.",
      size: 17, color: GRIS })] }),
  ];
}

function contenido() {
  const salida = [
    new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Contenido", bold: true, size: 36, color: VERDE })] }),
    new TableOfContents("Contenido", { hyperlink: true, headingStyleRange: "1-3" }),
    new Paragraph({ children: [new PageBreak()] }),
    new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Cómo está organizado este documento", bold: true, size: 36, color: VERDE })] }),
    new Paragraph({ children: [new TextRun(`Este documento reúne toda la documentación del SICE ${datos.version}. Se genera a partir de los mismos archivos que están en el repositorio y en el programa, así que siempre coincide con la versión indicada en la portada.`)] }),
  ];
  datos.partes.forEach((parte, k) => {
    const nombre = parte.titulo === "Anexos" ? "Anexos" : `Parte ${ROMANOS[k]}. ${parte.titulo}`;
    salida.push(new Paragraph({ numbering: { reference: "vinetas", level: 0 }, spacing: { after: 60 }, children: [
      new TextRun({ text: `${nombre}: `, bold: true }), new TextRun(parte.intro)] }));
  });
  salida.push(new Paragraph({ spacing: { before: 200 }, children: [new TextRun({ text:
    "Si el contenido aparece vacío, en Word haz clic derecho sobre él y elige «Actualizar campos» (o acepta actualizar al abrir el documento).",
    italics: true, size: 18, color: GRIS })] }));
  return salida;
}

function partes() {
  const salida = [];
  datos.partes.forEach((parte, k) => {
    const nombre = parte.titulo === "Anexos" ? "Anexos" : `Parte ${ROMANOS[k]}. ${parte.titulo}`;
    salida.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun(nombre)] }));
    salida.push(new Paragraph({ spacing: { after: 240 }, children: [new TextRun({ text: parte.intro, italics: true, color: GRIS })] }));
    const corrido = ["Decisiones técnicas", "Bitácora por fase"].includes(parte.titulo);
    parte.documentos.forEach((doc, j) => {
      salida.push(new Paragraph({
        heading: HeadingLevel.HEADING_2, pageBreakBefore: !corrido && j > 0,
        children: [new Bookmark({ id: doc.marcador, children: [new TextRun(doc.titulo)] })],
      }));
      salida.push(...bloques(doc.bloques, { nivelDoc: 1 }));
    });
  });
  return salida;
}

const cuerpo = [...contenido(), ...partes()];

const titulos = (tamano, antes, despues, extra = {}) => ({
  run: { font: FUENTE, size: tamano, bold: true, color: extra.color || VERDE },
  paragraph: { spacing: { before: antes, after: despues }, keepNext: true, keepLines: true, ...(extra.paragraph || {}) },
});

const doc = new Document({
  creator: "SICE", title: `SICE ${datos.version} · Documentación del proyecto`,
  description: "Manual de usuario y documentación técnica del SICE",
  features: { updateFields: true },
  styles: {
    default: {
      document: { run: { font: FUENTE, size: 21, color: "1E2622" }, paragraph: { spacing: { after: 120, line: 276, lineRule: LineRuleType.AUTO } } },
      title: { run: { font: FUENTE, size: 56, bold: true, color: VERDE } },
      heading1: titulos(40, 0, 240, { paragraph: { border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: VERDE, space: 6 } } } }),
      heading2: titulos(32, 360, 160),
      heading3: titulos(26, 280, 100, { color: "26332D" }),
      heading4: titulos(22, 200, 80, { color: "26332D" }),
      hyperlink: { run: { color: "1C4E9A", underline: {} } },
    },
  },
  numbering: {
    config: [
      { reference: "vinetas", levels: niveles("vineta", 1) },
      ...[...inicios].map((inicio) => ({ reference: `numeros-${inicio}`, levels: niveles("numero", inicio) })),
    ],
  },
  sections: [
    {
      properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      children: portada(),
    },
    {
      properties: {
        page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1300, left: 1440, right: 1440, header: 600, footer: 600 },
          pageNumbers: { start: 1 } },
      },
      headers: { default: new Header({ children: [new Paragraph({
        border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "C9D3CE", space: 4 } },
        tabStops: [{ type: TabStopType.RIGHT, position: ANCHO }],
        children: [new TextRun({ text: "SICE · Documentación del proyecto", size: 17, color: GRIS }),
          new TextRun({ text: `\tVersión ${datos.version}`, size: 17, color: GRIS })] })] }) },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
        new TextRun({ children: ["Página ", PageNumber.CURRENT, " de ", PageNumber.TOTAL_PAGES], size: 17, color: GRIS })] })] }) },
      children: cuerpo,
    },
  ],
});

Packer.toBuffer(doc).then((buffer) => fs.writeFileSync(salida, buffer));
