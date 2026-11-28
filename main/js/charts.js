/* Tiny dependency-free SVG charts used on the results pages. */
(function (global) {
  'use strict';

  let uidCounter = 0;
  function nextId(prefix) { return prefix + (++uidCounter); }

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function lineChart(points, options) {
    options = options || {};
    const width = options.width || 680, height = options.height || 250;
    const pad = { l: 42, r: 18, t: 18, b: 44 };
    const innerW = width - pad.l - pad.r, innerH = height - pad.t - pad.b;
    if (!points.length) return '<div class="empty-chart">No attempts recorded yet.</div>';
    const values = points.map((p) => p.value);
    const min = 0, max = 100;
    const xAt = (i) => pad.l + (points.length === 1 ? innerW / 2 : (i / (points.length - 1)) * innerW);
    const yAt = (v) => pad.t + innerH - ((v - min) / (max - min)) * innerH;
    const path = points.map((p, i) => (i ? 'L' : 'M') + xAt(i).toFixed(1) + ' ' + yAt(p.value).toFixed(1)).join(' ');
    const area = path + ' L' + xAt(points.length - 1).toFixed(1) + ' ' + (pad.t + innerH) + ' L' + xAt(0).toFixed(1) + ' ' + (pad.t + innerH) + ' Z';
    const gid = nextId('grad');
    let grid = '';
    for (let v = 0; v <= 100; v += 20) {
      const y = yAt(v);
      grid += '<line x1="' + pad.l + '" y1="' + y + '" x2="' + (width - pad.r) + '" y2="' + y + '" class="grid"/><text x="' + (pad.l - 8) + '" y="' + (y + 4) + '" class="axis-label" text-anchor="end">' + v + '</text>';
    }
    const dots = points.map((p, i) => '<circle cx="' + xAt(i) + '" cy="' + yAt(p.value) + '" r="4.5" class="dot"><title>' + esc(p.label) + ': ' + p.value + '</title></circle>').join('');
    const labels = points.map((p, i) => {
      if (points.length > 8 && i % Math.ceil(points.length / 8) !== 0 && i !== points.length - 1) return '';
      return '<text x="' + xAt(i) + '" y="' + (height - 12) + '" class="axis-label" text-anchor="middle">' + esc(p.label) + '</text>';
    }).join('');
    return '<svg viewBox="0 0 ' + width + ' ' + height + '" class="chart" role="img" aria-label="Performance over attempts">' +
      '<defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#22b8b0" stop-opacity="0.35"/><stop offset="100%" stop-color="#22b8b0" stop-opacity="0"/></linearGradient></defs>' +
      grid + '<path d="' + area + '" fill="url(#' + gid + ')"/><path d="' + path + '" class="line-path"/>' + dots + labels + '</svg>';
  }

  function barChart(items, options) {
    options = options || {};
    if (!items.length) return '<div class="empty-chart">No data yet.</div>';
    const rowH = 34, labelW = options.labelWidth || 175, width = options.width || 640;
    const height = items.length * rowH + 16;
    const barW = width - labelW - 70;
    const rows = items.map((item, i) => {
      const pct = Math.max(0, Math.min(100, (item.value / (item.max || 100)) * 100));
      const y = 10 + i * rowH;
      const colour = item.colour || (pct >= 80 ? '#18a999' : pct >= 55 ? '#e0a238' : '#e46b6b');
      return '<text x="' + (labelW - 10) + '" y="' + (y + 15) + '" class="bar-label" text-anchor="end">' + esc(item.label) + '</text>' +
        '<rect x="' + labelW + '" y="' + (y + 2) + '" width="' + barW + '" height="15" rx="7" class="bar-track"/>' +
        '<rect x="' + labelW + '" y="' + (y + 2) + '" width="' + (barW * pct / 100).toFixed(1) + '" height="15" rx="7" fill="' + colour + '"/>' +
        '<text x="' + (labelW + barW + 8) + '" y="' + (y + 15) + '" class="bar-value">' + esc(item.display != null ? item.display : item.value) + '</text>';
    }).join('');
    return '<svg viewBox="0 0 ' + width + ' ' + height + '" class="chart" role="img" aria-label="Skill breakdown">' + rows + '</svg>';
  }

  function radarChart(axes) {
    if (!axes.length) return '<div class="empty-chart">Complete a simulation to see your skill profile.</div>';
    const size = 260, cx = size / 2, cy = size / 2, radius = 92;
    const n = axes.length;
    const angle = (i) => -Math.PI / 2 + (i * 2 * Math.PI) / n;
    const point = (i, r) => [cx + Math.cos(angle(i)) * r, cy + Math.sin(angle(i)) * r];
    let rings = '';
    for (let ring = 1; ring <= 4; ring++) {
      const r = (radius * ring) / 4;
      const pts = axes.map((_, i) => point(i, r).map((v) => v.toFixed(1)).join(',')).join(' ');
      rings += '<polygon points="' + pts + '" class="radar-ring"/>';
    }
    const spokes = axes.map((_, i) => {
      const p = point(i, radius);
      return '<line x1="' + cx + '" y1="' + cy + '" x2="' + p[0].toFixed(1) + '" y2="' + p[1].toFixed(1) + '" class="radar-spoke"/>';
    }).join('');
    const shape = axes.map((a, i) => point(i, (Math.max(0, Math.min(100, a.value)) / 100) * radius).map((v) => v.toFixed(1)).join(',')).join(' ');
    const labels = axes.map((a, i) => {
      const p = point(i, radius + 20);
      const anchor = Math.abs(p[0] - cx) < 8 ? 'middle' : p[0] > cx ? 'start' : 'end';
      return '<text x="' + p[0].toFixed(1) + '" y="' + (p[1] + 4).toFixed(1) + '" text-anchor="' + anchor + '" class="radar-label">' + esc(a.label) + '</text>';
    }).join('');
    return '<svg viewBox="0 0 ' + size + ' ' + size + '" class="chart radar" role="img" aria-label="Skill radar chart">' +
      rings + spokes + '<polygon points="' + shape + '" class="radar-shape"/>' + labels + '</svg>';
  }

  function scoreRing(score, size) {
    size = size || 92;
    const r = (size - 14) / 2, cx = size / 2, cy = size / 2;
    const circumference = 2 * Math.PI * r;
    const pct = Math.max(0, Math.min(100, score)) / 100;
    const colour = score > 90 ? '#16a97f' : score >= 75 ? '#1aa7a6' : score >= 60 ? '#e0a238' : '#e46b6b';
    return '<svg viewBox="0 0 ' + size + ' ' + size + '" class="score-ring" aria-label="Score ' + score + '">' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="#e4edf0" stroke-width="8"/>' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="' + colour + '" stroke-width="8" stroke-linecap="round" stroke-dasharray="' + circumference.toFixed(1) + '" stroke-dashoffset="' + (circumference * (1 - pct)).toFixed(1) + '" transform="rotate(-90 ' + cx + ' ' + cy + ')"/>' +
      '<text x="' + cx + '" y="' + (cy + 5) + '" text-anchor="middle" class="score-ring-text">' + Math.round(score) + '</text></svg>';
  }

  global.DentalCharts = { lineChart, barChart, radarChart, scoreRing, esc };
})(window);
