/* Ajustes de interfaz del SICE (decisión 0019).
 *
 * 1. Tablas como tarjetas en el celular: cada celda recibe el nombre de su columna
 *    (data-label) para que, en pantallas chicas, cada renglón se vea como una tarjeta
 *    con «Columna: valor» y no se corten columnas a la derecha. Las tablas con la clase
 *    «no-tarjetas» (como el horario semanal) se quedan como tabla con desplazamiento.
 * 2. Botones Atrás, Adelante y Recargar de la barra: la ventana del SICE no trae los
 *    del navegador.
 */
(function () {
  'use strict';

  function textoDe(celda) {
    return (celda.getAttribute('data-label') || celda.textContent || '').replace(/\s+/g, ' ').trim();
  }

  document.querySelectorAll('main table').forEach(function (tabla) {
    if (tabla.classList.contains('no-tarjetas') || !tabla.tHead) { return; }
    var filaTitulos = tabla.tHead.rows[tabla.tHead.rows.length - 1];
    if (!filaTitulos) { return; }
    var titulos = [];
    Array.prototype.forEach.call(filaTitulos.cells, function (th) {
      for (var k = 0; k < (th.colSpan || 1); k++) { titulos.push(textoDe(th)); }
    });
    tabla.classList.add('tabla-tarjetas');
    Array.prototype.forEach.call(tabla.tBodies, function (cuerpo) {
      Array.prototype.forEach.call(cuerpo.rows, function (fila) {
        var columna = 0;
        Array.prototype.forEach.call(fila.cells, function (celda) {
          if (!celda.hasAttribute('data-label') && (celda.colSpan || 1) === 1 && titulos[columna]) {
            celda.setAttribute('data-label', titulos[columna]);
          }
          // Celdas con campos de formulario: el nombre arriba y el campo a todo lo ancho.
          if (celda.querySelector('input:not([type=checkbox]):not([type=radio]), select, textarea')) {
            celda.classList.add('celda-campo');
          }
          if (!celda.textContent.trim() && !celda.querySelector('input, select, textarea, img, a, button, i')) {
            celda.classList.add('celda-vacia');
          } else if (!celda.classList.contains('celda-campo')) {
            // Todo el contenido en un solo bloque, para que en la tarjeta no se separe.
            var valor = document.createElement('span');
            valor.className = 'celda-valor';
            while (celda.firstChild) { valor.appendChild(celda.firstChild); }
            celda.appendChild(valor);
          }
          columna += celda.colSpan || 1;
        });
      });
    });
  });

  document.querySelectorAll('[data-navegar]').forEach(function (boton) {
    boton.addEventListener('click', function () {
      var accion = boton.getAttribute('data-navegar');
      if (accion === 'atras') { history.back(); }
      else if (accion === 'adelante') { history.forward(); }
      else { location.reload(); }
    });
  });
})();
