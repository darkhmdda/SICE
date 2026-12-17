// Revisión de todas las páginas del SICE, en varios anchos y con los tres tipos de usuario.
//
// Uso (con el SICE corriendo y usuarios «admin», «oficina» y «docente» con la misma contraseña):
//   node empaquetado/revisar_pantallas.js [dirección] [contraseña]
//   node empaquetado/revisar_pantallas.js http://localhost:5000 clave-segura-1
//
// Recorre todos los enlaces de cada usuario y revisa cada página en 8 anchos (celular, tablet y PC).
// Avisa si la página o algún elemento se sale de la pantalla, si una tabla no cabe, si faltan el menú o los
// botones ← → ⟳, si el menú se parte en dos renglones, si el título es raro o si hay errores de JS.
// Al final imprime cada falla con los usuarios y anchos donde apareció, y «FIN».
// Necesita Playwright con Chromium. Ver docs/empaquetado.md.
const { chromium } = require('playwright');
const BASE = (process.argv[2] || 'http://localhost:5000').replace(/\/$/, '');
const CLAVE = process.argv[3] || 'clave-segura-1';
const ANCHOS = [360, 412, 768, 1024, 1280, 1366, 1536, 1920];
const OMITIR = /\/(logout|exportar|descargar|plantilla|static|e)\/|\/manual\/img\/|\/salir|javascript:|mailto:/;
const patron = u => { const x = new URL(u); return x.pathname.replace(/\d+/g, 'N') + (x.search ? '?' + [...x.searchParams.keys()].sort().join('&') : ''); };

async function entrar(ctx, usuario) {
  const p = await ctx.newPage();
  await p.goto(BASE + '/login');
  await p.fill('[name=usuario]', usuario); await p.fill('[name=password]', CLAVE);
  await Promise.all([p.waitForNavigation(), p.click('button[type=submit]')]);
  return p;
}

async function recorrer(p) {
  const vistos = new Map(); const cola = ['/'];
  while (cola.length && vistos.size < 140) {
    const ruta = cola.shift(); const pat = patron(BASE + ruta);
    if (vistos.has(pat)) continue;
    const r = await p.goto(BASE + ruta).catch(() => null);
    if (!r || !(r.headers()['content-type'] || '').includes('text/html')) { vistos.set(pat, null); continue; }
    vistos.set(pat, ruta);
    const enlaces = await p.$$eval('a[href]', as => as.map(a => a.href));
    for (const e of enlaces) {
      if (!e.startsWith(BASE) || OMITIR.test(e)) continue;
      const u = new URL(e); const r2 = u.pathname + u.search;
      if (!vistos.has(patron(e))) cola.push(r2);
    }
  }
  return [...vistos.values()].filter(Boolean);
}

async function revisar(p, ruta, ancho) {
  await p.setViewportSize({ width: ancho, height: 800 });
  const errores = [];
  const alError = e => errores.push(String(e).slice(0, 120));
  p.on('pageerror', alError);
  const r = await p.goto(BASE + ruta);
  p.off('pageerror', alError);
  const datos = await p.evaluate(() => {
    const w = document.documentElement.clientWidth; const fallas = [];
    if (document.documentElement.scrollWidth > w + 1) fallas.push('la página se sale de lado (' + document.documentElement.scrollWidth + ' > ' + w + ')');
    const recortado = el => { for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) { const o = getComputedStyle(a).overflowX; if (o !== 'visible') return true; } return false; };
    const fuera = [];
    document.querySelectorAll('body *').forEach(el => {
      const rc = el.getBoundingClientRect(); const cs = getComputedStyle(el);
      if (rc.width === 0 || cs.visibility === 'hidden' || cs.position === 'fixed') return;
      if (rc.right > w + 1 && !recortado(el)) fuera.push(el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.split(' ').slice(0, 2).join('.') : '') + ' →' + Math.round(rc.right));
    });
    if (fuera.length) fallas.push('se sale de la pantalla: ' + fuera.slice(0, 3).join(', '));
    const t = document.title;
    if (/[<>]/.test(t) || t.length > 110 || !t.includes('SICE')) fallas.push('título raro: ' + t.slice(0, 60));
    if (!document.querySelector('[data-navegar]') && !location.pathname.startsWith('/login') && !location.pathname.startsWith('/configuracion-inicial')) fallas.push('sin botones ← → ⟳');
    if (document.body.dataset.usuario && !document.querySelector('.navbar-sice')) fallas.push('sin menú');
    const nav = document.querySelector('.navbar-sice'); const marca = document.querySelector('.navbar-brand'); const usuario = document.querySelector('.boton-usuario');
    if (nav && w >= 1200 && usuario && marca && usuario.getBoundingClientRect().top > marca.getBoundingClientRect().bottom) fallas.push('menú en dos renglones');
    // Tablas que no caben en escritorio (se tendrían que desplazar de lado).
    if (w >= 768) document.querySelectorAll('.table-responsive').forEach(c => { if (!c.querySelector('.no-tarjetas') && c.scrollWidth > c.clientWidth + 2) fallas.push('tabla más ancha que la pantalla (' + (c.querySelector('th') ? c.querySelector('th').textContent.trim().slice(0, 20) : '') + ')'); });
    return fallas;
  });
  if (r && r.status() >= 400) datos.push('respuesta ' + r.status());
  return datos.concat(errores.map(e => 'error JS: ' + e));
}

(async () => {
  const b = await chromium.launch();
  const resultado = {};
  for (const usuario of ['admin', 'oficina', 'docente']) {
    const ctx = await b.newContext({ viewport: { width: 1366, height: 800 } });
    const p = await entrar(ctx, usuario);
    const rutas = await recorrer(p);
    console.log(`== ${usuario}: ${rutas.length} páginas`);
    for (const ruta of rutas) for (const ancho of ANCHOS) {
      for (const f of await revisar(p, ruta, ancho)) {
        const k = `${f.replace(/\d+ > \d+|→\d+/g, '…')} | ${patron(BASE + ruta)}`;
        (resultado[k] = resultado[k] || new Set()).add(`${usuario}@${ancho}`);
      }
    }
    await ctx.close();
  }
  // Páginas sin sesión.
  const ctx = await b.newContext();
  const p = await ctx.newPage();
  for (const ruta of ['/login', '/no-existe']) for (const ancho of ANCHOS)
    for (const f of await revisar(p, ruta, ancho)) { const k = `${f} | ${ruta}`; (resultado[k] = resultado[k] || new Set()).add('anónimo@' + ancho); }
  for (const [k, v] of Object.entries(resultado)) console.log(k, '::', [...v].join(' '));
  console.log('FIN');
  await b.close();
})();
