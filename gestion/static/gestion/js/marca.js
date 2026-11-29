(function () {
  var prev = document.getElementById('preview');
  if (!prev) return;
  function enlazar(id, fn) { var el = document.getElementById(id); if (el) { el.addEventListener('input', function () { fn(el.value); }); } }
  enlazar('id_color_primario', function (v) { prev.style.setProperty('--prev-primario', v); });
  enlazar('id_color_acento', function (v) { prev.style.setProperty('--prev-acento', v); });
  enlazar('id_nombre', function (v) { document.getElementById('prevNombre').textContent = v; });
  enlazar('id_subtitulo', function (v) { document.getElementById('prevSub').textContent = v; });
  enlazar('id_eslogan', function (v) { document.getElementById('prevEslogan').textContent = v; });
  var logo = document.getElementById('id_logo_oscuro');
  if (logo) logo.addEventListener('change', function () {
    var f = logo.files && logo.files[0];
    if (f) prev.querySelector('img').src = URL.createObjectURL(f);
  });
})();
