/* Borradores de formularios a prueba de cortes de luz (decisión 0015).
 *
 * Mientras alguien escribe en un formulario (POST), lo capturado se guarda en el
 * navegador de esa PC (localStorage). Si se va la luz o se cierra la ventana antes
 * de «Guardar», al volver a abrir la misma página se recupera y se avisa.
 *
 * - Se guarda por usuario y por página. Se borra al enviar el formulario y a los 7 días.
 * - Nunca se guardan contraseñas, archivos ni el campo CSRF. Los formularios con
 *   contraseña o con data-sin-borrador no se guardan.
 * - Solo es un respaldo local: lo que vale es lo que se guarda en el SICE.
 */
(function () {
  'use strict';
  var usuario = document.body.getAttribute('data-usuario');
  var almacen;
  try { almacen = window.localStorage; almacen.getItem('x'); } catch (e) { return; }
  if (!usuario || !almacen) { return; }

  var PREFIJO = 'sice-borrador:';
  var VIGENCIA = 7 * 24 * 3600 * 1000;
  var OMITIR = { hidden: 1, password: 1, file: 1, submit: 1, button: 1, reset: 1, image: 1 };

  // Se borran los borradores vencidos (de cualquier usuario).
  for (var i = almacen.length - 1; i >= 0; i--) {
    var llave = almacen.key(i);
    if (llave && llave.indexOf(PREFIJO) === 0) {
      try {
        if (Date.now() - JSON.parse(almacen.getItem(llave)).t > VIGENCIA) { almacen.removeItem(llave); }
      } catch (e) { almacen.removeItem(llave); }
    }
  }

  function campos(form) {
    var lista = [];
    for (var j = 0; j < form.elements.length; j++) {
      var el = form.elements[j];
      if (el.name && el.name !== 'csrf_token' && !OMITIR[el.type] && !el.disabled) { lista.push(el); }
    }
    return lista;
  }

  function leer(form) {
    var datos = {};
    campos(form).forEach(function (el) {
      if (el.type === 'checkbox' || el.type === 'radio') {
        if (!(el.name in datos)) { datos[el.name] = []; }
        if (el.checked) { datos[el.name].push(el.value); }
      } else if (el.type === 'select-multiple') {
        datos[el.name] = Array.prototype.filter.call(el.options, function (o) { return o.selected; })
          .map(function (o) { return o.value; });
      } else {
        // Campos con el mismo nombre (varias filas): se guardan en orden.
        if (!(el.name in datos)) { datos[el.name] = []; }
        datos[el.name].push(el.value);
      }
    });
    return datos;
  }

  function escribir(form, datos) {
    var vistos = {};
    campos(form).forEach(function (el) {
      if (!(el.name in datos)) { return; }
      var valores = datos[el.name];
      var anterior;
      if (el.type === 'checkbox' || el.type === 'radio') {
        anterior = el.checked;
        el.checked = valores.indexOf(el.value) !== -1;
        if (anterior === el.checked) { return; }
      } else if (el.type === 'select-multiple') {
        Array.prototype.forEach.call(el.options, function (o) { o.selected = valores.indexOf(o.value) !== -1; });
      } else {
        var n = vistos[el.name] || 0;
        vistos[el.name] = n + 1;
        if (n >= valores.length || el.value === valores[n]) { return; }
        el.value = valores[n];
      }
      // Para que reaccionen las páginas que muestran u ocultan campos según lo elegido.
      el.dispatchEvent(new Event('change', { bubbles: true }));
    });
  }

  function iguales(a, b) { return JSON.stringify(a) === JSON.stringify(b); }

  function aviso(form, momento, original, llave) {
    var caja = document.createElement('div');
    caja.className = 'alert alert-info d-flex flex-wrap align-items-center gap-2 py-2';
    caja.setAttribute('role', 'status');
    var hora = new Date(momento);
    var texto = document.createElement('span');
    texto.innerHTML = '<i class="bi bi-lightning-charge"></i> ';
    texto.appendChild(document.createTextNode(
      'Se recuperó lo que estabas escribiendo (' + hora.toLocaleDateString('es-MX') + ' ' +
      hora.toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' }) + '). Revísalo y guarda.'));
    var boton = document.createElement('button');
    boton.type = 'button';
    boton.className = 'btn btn-sm btn-outline-secondary ms-auto';
    boton.textContent = 'Descartar';
    boton.addEventListener('click', function () {
      escribir(form, original);
      almacen.removeItem(llave);
      caja.remove();
    });
    caja.appendChild(texto);
    caja.appendChild(boton);
    form.parentNode.insertBefore(caja, form);
  }

  var formularios = document.querySelectorAll('form');
  Array.prototype.forEach.call(formularios, function (form, indice) {
    if ((form.getAttribute('method') || 'get').toLowerCase() !== 'post') { return; }
    if (form.hasAttribute('data-sin-borrador') || form.querySelector('input[type=password]')) { return; }
    var editables = campos(form).filter(function (el) {
      return el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || /^(text|number|date|time|datetime-local|email|tel|search|url)$/.test(el.type);
    });
    if (!editables.length) { return; }

    var llave = PREFIJO + usuario + ':' + location.pathname + location.search + ':' + (form.getAttribute('action') || '') + ':' + indice;
    var original = leer(form);
    try {
      var guardado = JSON.parse(almacen.getItem(llave) || 'null');
      if (guardado && guardado.campos && !iguales(guardado.campos, original)) {
        escribir(form, guardado.campos);
        aviso(form, guardado.t, original, llave);
      }
    } catch (e) { almacen.removeItem(llave); }

    var pendiente = null;
    function guardar() {
      pendiente = null;
      var datos = leer(form);
      try {
        if (iguales(datos, original)) { almacen.removeItem(llave); }
        else { almacen.setItem(llave, JSON.stringify({ t: Date.now(), campos: datos })); }
      } catch (e) { /* sin espacio: no pasa nada, solo no hay borrador */ }
    }
    function programar() { if (!pendiente) { pendiente = setTimeout(guardar, 400); } }
    form.addEventListener('input', programar);
    form.addEventListener('change', programar);
    form.addEventListener('submit', function () {
      if (pendiente) { clearTimeout(pendiente); pendiente = null; }
      almacen.removeItem(llave);
    });
  });
})();
