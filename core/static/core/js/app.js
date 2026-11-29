/* Comportamientos comunes, sin JavaScript en línea en las plantillas. */
(function () {
  var html = document.documentElement;

  // Tema claro/oscuro
  function leerTema() { try { return localStorage.getItem('cc_tema'); } catch (e) { return null; } }
  function aplicarTema() {
    var t = leerTema() || html.dataset.tema || 'auto';
    var oscuro = t === 'oscuro' || (t === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
    html.setAttribute('data-bs-theme', oscuro ? 'dark' : 'light');
    var btn = document.getElementById('temaBtn');
    if (btn) btn.textContent = { claro: '☀ Claro', oscuro: '☾ Oscuro', auto: '◐ Automático' }[t] || 'Tema';
    document.querySelectorAll('#temaMenu [data-t]').forEach(function (b) { b.classList.toggle('active', b.dataset.t === t); });
  }
  document.querySelectorAll('#temaMenu [data-t]').forEach(function (b) {
    b.addEventListener('click', function () { try { localStorage.setItem('cc_tema', b.dataset.t); } catch (e) {} aplicarTema(); });
  });
  aplicarTema();

  // Avisos: se ocultan solos
  document.querySelectorAll('.toast').forEach(function (t) { setTimeout(function () { t.remove(); }, 6000); });

  // Confirmaciones: <form data-confirmar="¿Seguro?">
  document.addEventListener('submit', function (ev) {
    var f = ev.target, msg = f.getAttribute('data-confirmar');
    if (ev.submitter && ev.submitter.getAttribute('data-confirmar')) msg = ev.submitter.getAttribute('data-confirmar');
    if (msg && !confirm(msg)) ev.preventDefault();
  }, true);

  // Enviar el formulario al cambiar un filtro: <select data-autoenviar>
  document.querySelectorAll('[data-autoenviar]').forEach(function (el) {
    el.addEventListener('change', function () { el.form && el.form.submit(); });
  });

  // Imprimir: <button data-imprimir>
  document.querySelectorAll('[data-imprimir]').forEach(function (b) { b.addEventListener('click', function () { window.print(); }); });

  // Marcar todas / ninguna casilla: <button data-marcar="nombre" data-valor="1|0">
  document.querySelectorAll('[data-marcar]').forEach(function (b) {
    b.addEventListener('click', function () {
      var valor = b.dataset.valor === '1';
      document.querySelectorAll('input[type=checkbox][name="' + b.dataset.marcar + '"]').forEach(function (c) { c.checked = valor; });
    });
  });

  // Mostrar/ocultar contraseña: <button data-ver-clave="id_input">
  document.querySelectorAll('[data-ver-clave]').forEach(function (b) {
    b.addEventListener('click', function () {
      var i = document.getElementById(b.dataset.verClave);
      if (i) { i.type = i.type === 'password' ? 'text' : 'password'; b.setAttribute('aria-pressed', i.type === 'text'); }
    });
  });
})();
