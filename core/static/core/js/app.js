/* Comportamientos comunes, sin JavaScript en línea en las plantillas. */
(function () {
  var html = document.documentElement;

  // Tema claro/oscuro
  function leerTema() { try { return localStorage.getItem('cc_tema'); } catch (e) { return null; } }
  function aplicarTema(preferido) {
    var t = preferido || leerTema() || html.dataset.tema || 'auto';
    var oscuro = t === 'oscuro' || (t === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
    html.setAttribute('data-bs-theme', oscuro ? 'dark' : 'light');
    var btn = document.getElementById('temaBtn');
    if (btn) {
      var label = oscuro ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro';
      btn.setAttribute('aria-pressed', oscuro ? 'true' : 'false');
      btn.setAttribute('aria-label', label);
      btn.setAttribute('title', label);
    }
  }
  var themeButton = document.getElementById('temaBtn');
  if (themeButton) themeButton.addEventListener('click', function () {
    var preferido = html.getAttribute('data-bs-theme') === 'dark' ? 'claro' : 'oscuro';
    try { localStorage.setItem('cc_tema', preferido); } catch (e) {}
    aplicarTema(preferido);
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

  // Asistencia por píldoras (Presente / Tardanza / Falta) + conteo en vivo + buscador rápido
  function actualizarConteoAsistencia() {
    var badge = document.querySelector('[data-asistencia-conteo]');
    var radios = document.querySelectorAll('input[type=radio][name^="estado_"]:checked');
    if (!badge || !radios.length) return;
    var presentes = 0;
    radios.forEach(function (r) { if (r.value !== 'falta') presentes += 1; });
    badge.textContent = '(' + presentes + '/' + radios.length + ')';
  }
  document.querySelectorAll('input[type=radio][name^="estado_"]').forEach(function (r) {
    r.addEventListener('change', actualizarConteoAsistencia);
  });
  document.querySelectorAll('[data-marcar-estado]').forEach(function (b) {
    b.addEventListener('click', function () {
      var v = b.dataset.marcarEstado;
      document.querySelectorAll('input[type=radio][name^="estado_"][value="' + v + '"]').forEach(function (r) { r.checked = true; });
      actualizarConteoAsistencia();
    });
  });
  document.querySelectorAll('[data-filtrar-filas]').forEach(function (inp) {
    function normalizar(t) { return (t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
    inp.addEventListener('input', function () {
      var q = normalizar(inp.value.trim());
      document.querySelectorAll(inp.dataset.filtrarFilas).forEach(function (tr) {
        var nombre = normalizar(tr.dataset.alumnoNombre || tr.textContent);
        tr.hidden = q !== '' && nombre.indexOf(q) === -1;
      });
    });
  });

  // Mostrar/ocultar contraseña: <button data-ver-clave="id_input">
  document.querySelectorAll('[data-ver-clave]').forEach(function (b) {
    b.addEventListener('click', function () {
      var i = document.getElementById(b.dataset.verClave);
      if (i) { i.type = i.type === 'password' ? 'text' : 'password'; b.setAttribute('aria-pressed', i.type === 'text'); }
    });
  });

  // Select buscable: <select data-searchable-select="placeholder">
  (function () {
    var MAX_OPCIONES = 60;
    function normalizar(t) { return (t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }

    document.querySelectorAll('select[data-searchable-select]').forEach(function (select) {
      var placeholder = select.dataset.searchableSelect || 'Buscar…';
      var id = select.id || 'cc-combo-' + Math.random().toString(36).slice(2);
      var esRequerido = select.hasAttribute('required');

      var opciones = [];
      Array.from(select.options).forEach(function (opt) {
        if (opt.value === '' || opt.disabled) return;
        var texto = opt.text.trim();
        var sub = (opt.dataset.subtext || '').trim();
        var buscable = normalizar(texto + ' ' + (opt.dataset.search || sub));
        opciones.push({ value: opt.value, texto: texto, sub: sub, norm: buscable });
      });

      select.removeAttribute('required');
      select.classList.add('d-none');
      select.tabIndex = -1;

      var wrapper = document.createElement('div');
      wrapper.className = 'cc-combo-box';

      var icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      icon.setAttribute('class', 'cc-combo-icon');
      icon.setAttribute('viewBox', '0 0 24 24');
      icon.setAttribute('aria-hidden', 'true');
      var circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      circle.setAttribute('cx', '11');
      circle.setAttribute('cy', '11');
      circle.setAttribute('r', '7');
      var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', 'm20 20-3.5-3.5');
      icon.appendChild(circle);
      icon.appendChild(path);

      var input = document.createElement('input');
      input.type = 'text';
      input.className = 'form-control cc-combo-input';
      input.placeholder = placeholder;
      input.id = id + '-input';
      input.required = esRequerido;
      input.setAttribute('autocomplete', 'off');
      input.setAttribute('role', 'combobox');
      input.setAttribute('aria-expanded', 'false');
      input.setAttribute('aria-autocomplete', 'list');
      input.setAttribute('aria-controls', id + '-menu');

      var clearBtn = document.createElement('button');
      clearBtn.type = 'button';
      clearBtn.className = 'cc-combo-clear';
      clearBtn.setAttribute('aria-label', 'Limpiar búsqueda');
      clearBtn.textContent = '×';
      clearBtn.hidden = true;

      var menu = document.createElement('div');
      menu.className = 'cc-combo-menu';
      menu.id = id + '-menu';
      menu.setAttribute('role', 'listbox');
      menu.hidden = true;

      var items = [];
      var activeIndex = -1;
      var seleccionadoTexto = '';

      function sincronizarClear() {
        clearBtn.hidden = input.value === '';
      }

      function seleccionarOpcion(op) {
        select.value = op.value;
        seleccionadoTexto = op.texto;
        input.value = op.texto;
        input.setCustomValidity('');
        sincronizarClear();
        cerrar();
        select.dispatchEvent(new Event('change', { bubbles: true }));
      }

      function construirMenu(filtro) {
        menu.innerHTML = '';
        items = [];
        activeIndex = -1;
        var q = normalizar((filtro || '').trim());
        var coincidencias = q === '' ? opciones : opciones.filter(function (op) { return op.norm.indexOf(q) !== -1; });

        var visibles = coincidencias.slice(0, MAX_OPCIONES);
        visibles.forEach(function (op, idx) {
          var item = document.createElement('button');
          item.type = 'button';
          item.className = 'cc-combo-item';
          item.setAttribute('role', 'option');
          item.id = id + '-item-' + idx;
          if (op.value === select.value) {
            item.classList.add('is-selected');
            item.setAttribute('aria-selected', 'true');
          } else {
            item.setAttribute('aria-selected', 'false');
          }

          var spanNombre = document.createElement('span');
          spanNombre.textContent = op.texto;
          item.appendChild(spanNombre);

          if (op.sub) {
            var spanSub = document.createElement('small');
            spanSub.className = 'cc-combo-sub';
            spanSub.textContent = op.sub;
            item.appendChild(spanSub);
          }

          item.addEventListener('mousedown', function (e) {
            e.preventDefault();
            seleccionarOpcion(op);
          });
          menu.appendChild(item);
          items.push({ el: item, op: op });
        });

        if (coincidencias.length > MAX_OPCIONES) {
          var mas = document.createElement('div');
          mas.className = 'cc-combo-empty';
          mas.textContent = 'Mostrando ' + MAX_OPCIONES + ' de ' + coincidencias.length + ' · escribe para filtrar';
          menu.appendChild(mas);
        } else if (visibles.length === 0) {
          var empty = document.createElement('div');
          empty.className = 'cc-combo-empty';
          empty.textContent = 'Sin coincidencias';
          menu.appendChild(empty);
        }
      }

      function activarItem(idx) {
        if (!items.length) return;
        if (idx < 0) idx = items.length - 1;
        if (idx >= items.length) idx = 0;
        activeIndex = idx;
        items.forEach(function (it, i) { it.el.classList.toggle('is-active', i === idx); });
        items[idx].el.scrollIntoView({ block: 'nearest' });
        input.setAttribute('aria-activedescendant', items[idx].el.id);
      }

      function abrir(filtrarConTexto) {
        construirMenu(filtrarConTexto ? input.value : '');
        menu.hidden = false;
        input.setAttribute('aria-expanded', 'true');
        input.setAttribute('aria-activedescendant', '');
      }

      function cerrar() {
        menu.hidden = true;
        input.setAttribute('aria-expanded', 'false');
        input.setAttribute('aria-activedescendant', '');
        activeIndex = -1;
      }

      input.addEventListener('focus', function () {
        var yaSeleccionado = select.value !== '' && input.value === seleccionadoTexto;
        abrir(!yaSeleccionado);
        if (yaSeleccionado) input.select();
      });

      input.addEventListener('input', function () {
        if (input.value !== seleccionadoTexto) {
          select.value = '';
          seleccionadoTexto = '';
        }
        input.setCustomValidity('');
        sincronizarClear();
        abrir(true);
      });

      input.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowDown') {
          e.preventDefault();
          if (menu.hidden) abrir(input.value !== seleccionadoTexto);
          activarItem(activeIndex + 1);
        } else if (e.key === 'ArrowUp') {
          e.preventDefault();
          if (menu.hidden) abrir(input.value !== seleccionadoTexto);
          activarItem(activeIndex - 1);
        } else if (e.key === 'Enter') {
          if (!menu.hidden && items.length > 0) {
            e.preventDefault();
            var objetivo = activeIndex >= 0 ? items[activeIndex] : items[0];
            seleccionarOpcion(objetivo.op);
          }
        } else if (e.key === 'Escape') {
          cerrar();
        }
      });

      input.addEventListener('blur', function () {
        setTimeout(cerrar, 120);
      });

      clearBtn.addEventListener('mousedown', function (e) {
        e.preventDefault();
        select.value = '';
        seleccionadoTexto = '';
        input.value = '';
        input.setCustomValidity('');
        sincronizarClear();
        input.focus();
        abrir(false);
      });

      if (select.form) {
        select.form.addEventListener('submit', function (e) {
          if (esRequerido && !select.value) {
            e.preventDefault();
            input.setCustomValidity('Selecciona un participante de la lista.');
            input.reportValidity();
          } else {
            input.setCustomValidity('');
          }
        });
      }

      if (select.value) {
        var optSel = select.options[select.selectedIndex];
        if (optSel) {
          seleccionadoTexto = optSel.text.trim();
          input.value = seleccionadoTexto;
        }
      }
      sincronizarClear();

      wrapper.appendChild(icon);
      wrapper.appendChild(input);
      wrapper.appendChild(clearBtn);
      wrapper.appendChild(menu);
      select.parentNode.insertBefore(wrapper, select.nextSibling);

      var label = select.id && document.querySelector('label[for="' + select.id + '"]');
      if (label) label.setAttribute('for', input.id);
    });
  })();
})();
