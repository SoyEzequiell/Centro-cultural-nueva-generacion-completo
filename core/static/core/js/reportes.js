(function () {
  var el = document.getElementById('datos-reporte');
  if (!el || !window.Chart) return;
  var D = JSON.parse(el.textContent), cs = getComputedStyle(document.documentElement);
  var primario = cs.getPropertyValue('--bs-primary').trim() || '#012963';
  var acento = cs.getPropertyValue('--cc-acento').trim() || '#0072D2';
  Chart.defaults.color = cs.getPropertyValue('--bs-body-color').trim();
  Chart.defaults.borderColor = cs.getPropertyValue('--bs-border-color').trim();
  new Chart(document.getElementById('graficoTalleres'), {
    type: 'bar',
    data: { labels: D.talleres, datasets: [
      { label: 'Inscritos', data: D.inscritos, backgroundColor: acento },
      { label: 'Capacidad', data: D.capacidad, backgroundColor: 'rgba(142,51,164,.35)' }] },
    options: { scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
  });
  new Chart(document.getElementById('graficoCategorias'), {
    type: 'doughnut',
    data: { labels: D.categorias, datasets: [{ data: D.por_categoria, backgroundColor: D.colores }] }
  });
  new Chart(document.getElementById('graficoMeses'), {
    type: 'line',
    data: { labels: D.meses, datasets: [{ label: 'Matrículas', data: D.matriculas, borderColor: primario, tension: .3 }] },
    options: { scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
  });
})();
