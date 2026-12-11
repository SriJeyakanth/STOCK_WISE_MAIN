(() => {
  const menu = document.getElementById('mobile-menu');
  const sidebar = document.getElementById('sidebar');
  menu?.addEventListener('click', () => sidebar?.classList.toggle('open'));
  document.addEventListener('click', (event) => {
    if (window.innerWidth <= 760 && sidebar?.classList.contains('open')
        && !sidebar.contains(event.target) && !menu?.contains(event.target)) {
      sidebar.classList.remove('open');
    }
  });
})();

/* CSV export (reports page) */
function exportTableToCSV(filename) {
  const table = document.getElementById('inventory-table');
  if (!table) return;
  const rows = [...table.querySelectorAll('tr')].map(row =>
    [...row.querySelectorAll('th,td')]
      .map(cell => '"' + cell.innerText.replaceAll('"', '""').trim() + '"')
      .join(',')
  );
  const blob = new Blob(['\ufeff' + rows.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

/* Dashboard analytics — pulls real data from /api/analytics */
async function initDashboardCharts() {
  const canvasIds = ['trendChart', 'categoryChart', 'topChart', 'mixChart'];
  if (!canvasIds.some(id => document.getElementById(id))) return;
  if (typeof Chart === 'undefined') return;

  Chart.defaults.color = '#a39a86';
  Chart.defaults.font.family = 'Inter, system-ui, sans-serif';
  Chart.defaults.font.size = 10;
  
  const gridColor = 'rgba(231,185,85,0.08)';
  const gold = '#e7b955';
  const goldStrong = '#c99a2e';
  const green = '#63c995';
  const red = '#ef7f74';
  const brown = '#8f6a20';

  const formatINR = (n) => {
    n = Number(n);
    if (n >= 10000000) return '₹' + (n / 10000000).toFixed(2) + 'Cr';
    if (n >= 100000) return '₹' + (n / 100000).toFixed(2) + 'L';
    if (n >= 1000) return '₹' + (n / 1000).toFixed(1) + 'k';
    return '₹' + n.toFixed(0);
  };

  let data;
  try {
    const res = await fetch('/api/analytics', { headers: { Accept: 'application/json' } });
    data = await res.json();
  } catch (err) {
    console.error('Analytics failed', err);
    return;
  }

  const setText = (id, value) => { const el = document.getElementById(id); if (el) el.textContent = value; };
  setText('kpi-products', data.kpis.products);
  setText('kpi-low', data.kpis.low_stock);
  setText('kpi-value', '₹' + Number(data.kpis.stock_value).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
  setText('kpi-sales', '₹' + Number(data.kpis.sales_total).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));

  /* 14-day in/out trend */
  const trendEl = document.getElementById('trendChart');
  if (trendEl) {
    new Chart(trendEl, {
      type: 'line',
      data: {
        labels: data.trend.labels,
        datasets: [
          {
            label: 'Units in',
            data: data.trend.inbound,
            borderColor: green,
            backgroundColor: green,
            borderWidth: 2,
            tension: 0.4,
            pointRadius: 2,
            pointHoverRadius: 5
          },
          {
            label: 'Units out',
            data: data.trend.outbound,
            borderColor: red,
            backgroundColor: red,
            borderWidth: 2,
            tension: 0.4,
            pointRadius: 2,
            pointHoverRadius: 5
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#191510',
            borderColor: '#3a3223',
            borderWidth: 1,
            titleColor: '#f4efe3',
            bodyColor: '#a39a86',
            padding: 10,
            cornerRadius: 8
          }
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 7, font: {size: 10} }
          },
          y: {
            beginAtZero: true,
            grid: { color: gridColor },
            ticks: { precision: 0, font: {size: 10} }
          }
        }
      }
    });
  }

  /* Category stock value donut — Dynamic colors & grouping */
  const catEl = document.getElementById('categoryChart');
  if (catEl) {
    // 1. Group data: Top 5 + "Other"
    let labels = data.category.labels;
    let values = data.category.values;
    
    if (labels.length > 6) {
      const combined = labels.map((label, i) => ({ label, value: values[i] }));
      combined.sort((a, b) => b.value - a.value); // Sort highest first
      
      const top5 = combined.slice(0, 5);
      const otherValue = combined.slice(5).reduce((sum, item) => sum + item.value, 0);
      
      labels = top5.map(i => i.label).concat(['Other']);
      values = top5.map(i => i.value).concat([otherValue]);
    }

    // 2. Generate distinct colors based on data length
    const generateColors = (count) => {
      const colors = [];
      const baseHues = [40, 150, 0, 200, 280, 320]; // Gold, Green, Red, Blue, Purple, Pink
      for (let i = 0; i < count; i++) {
        const hue = baseHues[i % baseHues.length];
        // Vary lightness to distinguish items with same hue
        const lightness = 50 + (Math.floor(i / baseHues.length) * 15); 
        colors.push(`hsl(${hue}, 70%, ${lightness}%)`);
      }
      return colors;
    };

    new Chart(catEl, {
      type: 'doughnut',
      data: {
        labels: labels.length ? labels : ['No data'],
        datasets: [{
          data: values.length ? values : [1],
          backgroundColor: labels.length ? generateColors(labels.length) : ['#2a2418'],
          borderColor: '#12100c',
          borderWidth: 2,
          hoverOffset: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '72%',
        layout: { padding: 5 },
        plugins: {
          legend: {
            position: 'bottom',
            labels: { boxWidth: 8, boxHeight: 8, padding: 10, usePointStyle: true, pointStyle: 'rectRounded', font: {size: 10} }
          },
          tooltip: {
            backgroundColor: '#191510',
            borderColor: '#3a3223',
            borderWidth: 1,
            padding: 10,
            cornerRadius: 8,
            callbacks: { label: (ctx) => ' ' + formatINR(ctx.parsed) }
          }
        }
      }
    });
  }

  /* Top products */
  const topEl = document.getElementById('topChart');
  if (topEl) {
    new Chart(topEl, {
      type: 'bar',
      data: {
        labels: data.top.labels.length ? data.top.labels : ['No data'],
        datasets: [{
          data: data.top.values.length ? data.top.values : [0],
          backgroundColor: 'rgba(231,185,85,0.25)',
          hoverBackgroundColor: gold,
          borderRadius: 6,
          borderSkipped: false,
          barThickness: 14
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#191510',
            borderColor: '#3a3223',
            borderWidth: 1,
            titleColor: '#f4efe3',
            bodyColor: '#a39a86',
            padding: 10,
            cornerRadius: 8,
            callbacks: { label: (ctx) => ' ' + formatINR(ctx.parsed.x) }
          }
        },
        scales: {
          x: { beginAtZero: true, grid: { color: gridColor }, ticks: { callback: (v) => formatINR(v), maxTicksLimit: 5, font: {size: 10} } },
          y: { grid: { display: false }, ticks: { font: { size: 10 } } }
        }
      }
    });
  }

  /* Movement mix */
  const mixEl = document.getElementById('mixChart');
  if (mixEl) {
    const palette = ['#e7b955', '#63c995', '#ef7f74', '#b17b18', '#c99a2e'];
    new Chart(mixEl, {
      type: 'polarArea',
      data: {
        labels: data.mix.labels.length ? data.mix.labels : ['No data'],
        datasets: [{
          data: data.mix.values.length ? data.mix.values : [1],
          backgroundColor: data.mix.labels.length ? palette : ['#2a2418'],
          borderColor: '#12100c',
          borderWidth: 2
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 8, boxHeight: 8, padding: 10, usePointStyle: true, pointStyle: 'rectRounded', font: {size: 10} } }
        },
        scales: {
          r: { grid: { color: gridColor }, angleLines: { color: gridColor }, ticks: { display: false } }
        }
      }
    });
  }
}

document.addEventListener('DOMContentLoaded', initDashboardCharts);