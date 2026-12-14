(() => {
  'use strict';

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const SHADE_NAMES = ['Light green', 'Deep green', 'Earthy brown'];
  const SEASON_LABELS = { spring: 'April\u2013May', summer: 'July\u2013August' };
  const COS_LAT = Math.cos((38.5 * Math.PI) / 180);
  const DELTA_STOPS = ['#fef0c7', '#f7c56a', '#e68a32', '#c1521c', '#7c2511'];
  const NIR_STOPS = ['#edf5f0', '#a9d6c6', '#53a698', '#24756c', '#0e4440'];
  const SCATTER_BOUNDS = { aMin: -16, aMax: 10, bMin: -8, bMax: 50 };

  const state = {
    observations: [],
    summary: null,
    nir: null,
    geojson: null,
    season: 'spring',
    year: 2025,
    colorBy: 'color',
    selectedSiteId: null,
    currentObs: [],
    mapProj: null,
    mapRings: [],
    mapRingEl: null,
    scatterRingEl: null,
    scatterScale: null
  };

  function el(tag, attrs = {}, text = '') {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v !== null && v !== undefined) node.setAttribute(k, String(v));
    }
    if (text) node.textContent = text;
    return node;
  }

  function svgEl(tag, attrs = {}, text = '') {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v !== null && v !== undefined) node.setAttribute(k, String(v));
    }
    if (text) node.textContent = text;
    return node;
  }

  function fmtNum(val, decimals = 1) {
    if (!Number.isFinite(val)) return '\u2014';
    const fixed = val.toFixed(decimals);
    return fixed.startsWith('-') ? '\u2212' + fixed.slice(1) : fixed;
  }

  function shareScale(metric) {
    const hi = metric.ci95 ? metric.ci95[1] : metric.estimate;
    return hi <= 1.0001 ? 100 : 1;
  }

  function fmtDeltaMetric(metric) {
    const est = fmtNum(metric.estimate, 1);
    const ci = metric.ci95
      ? `likely range ${fmtNum(metric.ci95[0], 1)}\u2013${fmtNum(metric.ci95[1], 1)}`
      : '';
    return { est, ci };
  }

  function fmtPctMetric(metric) {
    const s = shareScale(metric);
    const est = `${Math.round(metric.estimate * s)}%`;
    const ci = metric.ci95
      ? `likely range ${Math.round(metric.ci95[0] * s)}\u2013${Math.round(metric.ci95[1] * s)}%`
      : '';
    return { est, ci };
  }

  function hexToRgb(hex) {
    const n = parseInt(hex.slice(1), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function interpolateRamp(t, stops) {
    const clamped = Math.max(0, Math.min(1, t));
    const scaled = clamped * (stops.length - 1);
    const idx = Math.min(stops.length - 2, Math.floor(scaled));
    const frac = scaled - idx;
    const a = hexToRgb(stops[idx]);
    const b = hexToRgb(stops[idx + 1]);
    const r = Math.round(a[0] + (b[0] - a[0]) * frac);
    const g = Math.round(a[1] + (b[1] - a[1]) * frac);
    const bl = Math.round(a[2] + (b[2] - a[2]) * frac);
    return `rgb(${r}, ${g}, ${bl})`;
  }

  function getNirValue(obs) {
    const key = `${obs.year}|${obs.site_id}|${obs.season}`;
    const v = state.nir && state.nir.nir_by_obs ? state.nir.nir_by_obs[key] : null;
    return Number.isFinite(v) ? v : null;
  }

  function getNearestDelta(obs) {
    return Math.min(...obs.delta_e00);
  }

  function getSiteFill(obs) {
    if (state.colorBy === 'color') return obs.hex;
    if (state.colorBy === 'delta') return interpolateRamp(getNearestDelta(obs) / 20, DELTA_STOPS);
    const nir = getNirValue(obs);
    return nir === null ? '#bdb9af' : interpolateRamp((nir - 10) / 50, NIR_STOPS);
  }

  function extractRings(geojson) {
    const geoms = [];
    if (geojson.type === 'FeatureCollection') {
      for (const f of geojson.features) if (f.geometry) geoms.push(f.geometry);
    } else if (geojson.type === 'Feature') {
      if (geojson.geometry) geoms.push(geojson.geometry);
    } else {
      geoms.push(geojson);
    }
    const rings = [];
    for (const g of geoms) {
      const polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
      for (const poly of polys) {
        for (const ring of poly) rings.push(ring);
      }
    }
    return rings;
  }

  function buildProjection(rings, observations, width, height, pad) {
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    const include = (lon, lat) => {
      const x = lon * COS_LAT;
      const y = -lat;
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
    };
    for (const ring of rings) {
      for (const pt of ring) include(pt[0], pt[1]);
    }
    for (const obs of observations) include(obs.lon, obs.lat);
    const spanX = maxX - minX || 1;
    const spanY = maxY - minY || 1;
    const scale = Math.min((width - 2 * pad) / spanX, (height - 2 * pad) / spanY);
    const offX = (width - spanX * scale) / 2 - minX * scale;
    const offY = (height - spanY * scale) / 2 - minY * scale;
    return (lon, lat) => [lon * COS_LAT * scale + offX, -lat * scale + offY];
  }

  function renderMetrics() {
    const p = state.summary.palettes;
    const fabricDe = fmtDeltaMetric(p.fabric.score.mean_nearest_delta_e00);
    const within5 = fmtPctMetric(p.fabric.score.share_within_5);
    const optDe = fmtDeltaMetric(p.optimal_observed_three.score.mean_nearest_delta_e00);
    const nirIn = fmtPctMetric(state.nir.all.inside_any_shade);
    const env = state.nir.envelope_pct;

    document.getElementById('metric-fabric-de').textContent = fabricDe.est;
    document.getElementById('metric-fabric-de-ci').textContent = fabricDe.ci;
    document.getElementById('metric-within-5').textContent = within5.est;
    document.getElementById('metric-within-5-ci').textContent = within5.ci;
    document.getElementById('metric-optimal-de').textContent = optDe.est;
    document.getElementById('metric-optimal-de-ci').textContent = optDe.ci;
    document.getElementById('metric-nir-label').textContent =
      `Share of land inside the fabric\u2019s infrared limits (${env[0]}\u2013${env[1]}%)`;
    document.getElementById('metric-nir-inside').textContent = nirIn.est;
    document.getElementById('metric-nir-inside-ci').textContent = nirIn.ci;
  }

  function renderPalettes() {
    const container = document.getElementById('palettes');
    container.replaceChildren();
    const rows = [
      { label: 'The uniform\u2019s three colors (official specification)', data: state.summary.palettes.fabric, names: SHADE_NAMES },
      { label: 'Best three colors of Greece (picked from the measurements)', data: state.summary.palettes.optimal_observed_three, names: null },
      { label: 'One average color of Greece', data: state.summary.palettes.single_pooled_mean, names: null }
    ];

    for (const row of rows) {
      const labs = Array.isArray(row.data.lab[0]) ? row.data.lab : [row.data.lab];
      const hexes = Array.isArray(row.data.hex) ? row.data.hex : [row.data.hex];
      const score = fmtDeltaMetric(row.data.score.mean_nearest_delta_e00);

      const rowEl = el('div', { class: 'palette-row' });
      rowEl.appendChild(el('div', { class: 'palette-title' }, row.label));

      const swatches = el('div', { class: 'swatch-list' });
      labs.forEach((lab, i) => {
        const item = el('div', { class: 'swatch-item' });
        item.appendChild(el('span', { class: 'swatch-chip', style: `background:${hexes[i]}` }));
        const meta = el('div', { class: 'swatch-meta' });
        if (row.names) meta.appendChild(el('span', { class: 'swatch-name' }, row.names[i]));
        meta.appendChild(el('span', { class: 'swatch-lab' },
          `L* ${fmtNum(lab[0], 1)}  a* ${fmtNum(lab[1], 1)}  b* ${fmtNum(lab[2], 1)}`));
        item.appendChild(meta);
        swatches.appendChild(item);
      });
      rowEl.appendChild(swatches);

      const scoreEl = el('div', { class: 'palette-score' });
      scoreEl.appendChild(el('strong', {}, `Typical \u0394E ${score.est}`));
      if (score.ci) scoreEl.appendChild(el('span', {}, score.ci));
      rowEl.appendChild(scoreEl);

      container.appendChild(rowEl);
    }
  }

  function renderLegend() {
    const legend = document.getElementById('map-legend');
    legend.replaceChildren();

    if (state.colorBy === 'delta') {
      legend.appendChild(el('div', {}, '\u0394E to the nearest uniform color (0\u201320)'));
      const wrap = el('div', { class: 'legend-bar-wrap' });
      wrap.appendChild(el('div', {
        class: 'legend-bar',
        style: `background:linear-gradient(to right, ${DELTA_STOPS.join(', ')})`
      }));
      legend.appendChild(wrap);
      const ticks = el('div', { class: 'legend-ticks' });
      for (const t of ['0', '5', '10', '15', '20+']) ticks.appendChild(el('span', {}, t));
      legend.appendChild(ticks);
    } else if (state.colorBy === 'nir') {
      const [lo, hi] = state.nir.envelope_pct;
      legend.appendChild(el('div', {}, `Infrared reflection, % (fabric limits ${lo}\u2013${hi}% outlined)`));
      const wrap = el('div', { class: 'legend-bar-wrap' });
      wrap.appendChild(el('div', {
        class: 'legend-bar',
        style: `background:linear-gradient(to right, ${NIR_STOPS.join(', ')})`
      }));
      const leftPct = Math.max(0, Math.min(100, ((lo - 10) / 50) * 100));
      const widthPct = Math.max(0, Math.min(100 - leftPct, ((hi - lo) / 50) * 100));
      wrap.appendChild(el('div', {
        class: 'legend-envelope',
        style: `left:${leftPct}%;width:${widthPct}%`,
        title: `Fabric NIR envelope: ${lo}\u2013${hi}%`
      }));
      legend.appendChild(wrap);
      const ticks = el('div', { class: 'legend-ticks' });
      for (const t of ['10%', '20%', '30%', '40%', '50%', '60%']) ticks.appendChild(el('span', {}, t));
      legend.appendChild(ticks);
    } else {
      legend.appendChild(el('div', {}, 'Daylight color of each measured place'));
    }

    const hasNonPhysical = state.currentObs.some((o) => o.physical === false);
    if (hasNonPhysical) {
      const note = el('div', { class: 'legend-note' });
      note.appendChild(el('span', { class: 'dashed-sample', 'aria-hidden': 'true' }));
      note.appendChild(el('span', {}, 'Dashed outline: the color conversion gave an impossible color here'));
      legend.appendChild(note);
    }
  }

  function siteAriaLabel(obs) {
    const nir = getNirValue(obs);
    const parts = [
      obs.land_cover,
      `${obs.lat.toFixed(2)}N ${obs.lon.toFixed(2)}E`,
      `Delta E00 ${fmtNum(getNearestDelta(obs), 1)} to ${obs.nearest_shade}`
    ];
    if (nir !== null) parts.push(`NIR ${fmtNum(nir, 0)}%`);
    if (obs.physical === false) parts.push('non-physical XYZ conversion');
    return parts.join(', ');
  }

  function renderMap() {
    const svg = document.getElementById('map-svg');
    svg.replaceChildren();

    const landParts = state.mapRings.map((ring) => {
      if (!ring.length) return '';
      const pts = ring.map(([lon, lat]) => {
        const [x, y] = state.mapProj(lon, lat);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      });
      return `M${pts.join('L')}Z`;
    });

    svg.appendChild(svgEl('path', {
      d: landParts.join(' '),
      fill: '#e8e5dc',
      stroke: '#d0cdc2',
      'stroke-width': 0.85,
      'fill-rule': 'evenodd'
    }));

    const dotsGroup = svgEl('g', { id: 'map-dots' });
    for (const obs of state.currentObs) {
      const [cx, cy] = state.mapProj(obs.lon, obs.lat);
      const nonPhys = obs.physical === false;
      const circle = svgEl('circle', {
        class: 'site-dot',
        'data-site-id': obs.site_id,
        cx: cx.toFixed(1),
        cy: cy.toFixed(1),
        r: 4.1,
        fill: getSiteFill(obs),
        stroke: nonPhys ? '#1f1e1b' : 'rgba(31,30,27,0.35)',
        'stroke-width': nonPhys ? 1.15 : 0.65,
        'stroke-dasharray': nonPhys ? '2.2 1.6' : null,
        tabindex: 0,
        role: 'button',
        'aria-label': siteAriaLabel(obs)
      });
      const tip = nonPhys
        ? `${obs.land_cover} \u2014 non-physical conversion (negative XYZ coordinate)`
        : `${obs.land_cover} (\u0394E00 ${fmtNum(getNearestDelta(obs), 1)})`;
      circle.appendChild(svgEl('title', {}, tip));
      circle.addEventListener('mouseenter', () => selectSite(obs));
      circle.addEventListener('focus', () => selectSite(obs));
      circle.addEventListener('click', () => selectSite(obs));
      dotsGroup.appendChild(circle);
    }
    svg.appendChild(dotsGroup);

    state.mapRingEl = svgEl('circle', {
      r: 7,
      fill: 'none',
      stroke: '#1f1e1b',
      'stroke-width': 2,
      'pointer-events': 'none',
      visibility: 'hidden'
    });
    svg.appendChild(state.mapRingEl);
    renderLegend();
  }

  function updateMapColors() {
    const dots = document.querySelectorAll('#map-dots .site-dot');
    const byId = new Map(state.currentObs.map((o) => [o.site_id, o]));
    for (const dot of dots) {
      const obs = byId.get(dot.getAttribute('data-site-id'));
      if (obs) dot.setAttribute('fill', getSiteFill(obs));
    }
    renderLegend();
  }

  function renderScatter() {
    const svg = document.getElementById('scatter-svg');
    svg.replaceChildren();
    document.getElementById('scatter-subtitle').textContent =
      `${SEASON_LABELS[state.season]} ${state.year} \u00b7 ${state.currentObs.length} sites`;

    const W = 680, H = 420;
    const m = { top: 20, right: 24, bottom: 48, left: 56 };
    const pw = W - m.left - m.right;
    const ph = H - m.top - m.bottom;
    const { aMin, aMax, bMin, bMax } = SCATTER_BOUNDS;
    const xOf = (a) => m.left + ((a - aMin) / (aMax - aMin)) * pw;
    const yOf = (b) => m.top + ((bMax - b) / (bMax - bMin)) * ph;
    state.scatterScale = { xOf, yOf };

    const defs = svgEl('defs');
    const clip = svgEl('clipPath', { id: 'scatter-clip' });
    clip.appendChild(svgEl('rect', { x: m.left, y: m.top, width: pw, height: ph }));
    defs.appendChild(clip);
    svg.appendChild(defs);

    const grid = svgEl('g', { stroke: '#e8e5dc', 'stroke-width': 1 });
    for (let a = -15; a <= 10; a += 5) {
      const x = xOf(a);
      grid.appendChild(svgEl('line', {
        x1: x, y1: m.top, x2: x, y2: m.top + ph,
        stroke: a === 0 ? '#cfcbb9' : '#ebe8df',
        'stroke-dasharray': a === 0 ? '3 3' : null
      }));
      svg.appendChild(svgEl('text', {
        x, y: m.top + ph + 17, 'text-anchor': 'middle', fill: '#4a4943', 'font-size': 11
      }, fmtNum(a, 0)));
    }
    for (let b = 0; b <= 50; b += 10) {
      const y = yOf(b);
      grid.appendChild(svgEl('line', {
        x1: m.left, y1: y, x2: m.left + pw, y2: y,
        stroke: b === 0 ? '#cfcbb9' : '#ebe8df',
        'stroke-dasharray': b === 0 ? '3 3' : null
      }));
      svg.appendChild(svgEl('text', {
        x: m.left - 8, y: y + 4, 'text-anchor': 'end', fill: '#4a4943', 'font-size': 11
      }, fmtNum(b, 0)));
    }
    svg.appendChild(grid);
    svg.appendChild(svgEl('rect', {
      x: m.left, y: m.top, width: pw, height: ph, fill: 'none', stroke: '#d0cdc2', 'stroke-width': 1
    }));

    svg.appendChild(svgEl('text', {
      x: m.left + pw / 2, y: H - 10, 'text-anchor': 'middle', fill: '#1f1e1b', 'font-size': 12.5
    }, 'a* (green \u2192 red)'));
    svg.appendChild(svgEl('text', {
      x: 16, y: m.top + ph / 2, 'text-anchor': 'middle', fill: '#1f1e1b', 'font-size': 12.5,
      transform: `rotate(-90 16 ${m.top + ph / 2})`
    }, 'b* (blue \u2192 yellow)'));

    const ptsGroup = svgEl('g', { 'clip-path': 'url(#scatter-clip)' });
    for (const obs of state.currentObs) {
      const nonPhys = obs.physical === false;
      const dot = svgEl('circle', {
        class: 'site-dot',
        cx: xOf(obs.lab[1]).toFixed(1),
        cy: yOf(obs.lab[2]).toFixed(1),
        r: 3.6,
        fill: obs.hex,
        'fill-opacity': 0.88,
        stroke: nonPhys ? '#1f1e1b' : 'rgba(31,30,27,0.28)',
        'stroke-width': nonPhys ? 1.1 : 0.5,
        'stroke-dasharray': nonPhys ? '2 1.5' : null
      });
      dot.addEventListener('mouseenter', () => selectSite(obs));
      dot.addEventListener('click', () => selectSite(obs));
      ptsGroup.appendChild(dot);
    }
    svg.appendChild(ptsGroup);

    const fabric = state.summary.palettes.fabric;
    const offsets = [
      { dx: 0, dy: -11, anchor: 'middle' },
      { dx: -10, dy: 4, anchor: 'end' },
      { dx: 10, dy: 4, anchor: 'start' }
    ];
    fabric.lab.forEach((lab, i) => {
      const fx = xOf(lab[1]);
      const fy = yOf(lab[2]);
      const g = svgEl('g');
      g.appendChild(svgEl('rect', {
        x: fx - 6, y: fy - 6, width: 12, height: 12,
        fill: fabric.hex[i], stroke: '#faf8f3', 'stroke-width': 3
      }));
      g.appendChild(svgEl('rect', {
        x: fx - 6, y: fy - 6, width: 12, height: 12,
        fill: fabric.hex[i], stroke: '#1f1e1b', 'stroke-width': 1.5
      }));
      g.appendChild(svgEl('text', {
        x: fx + offsets[i].dx,
        y: fy + offsets[i].dy,
        'text-anchor': offsets[i].anchor,
        fill: '#1f1e1b',
        'font-size': 11.5,
        'font-weight': 600,
        'paint-order': 'stroke',
        stroke: '#faf8f3',
        'stroke-width': 3.5,
        'stroke-linejoin': 'round'
      }, SHADE_NAMES[i]));
      svg.appendChild(g);
    });

    state.scatterRingEl = svgEl('circle', {
      r: 6.5,
      fill: 'none',
      stroke: '#1f1e1b',
      'stroke-width': 2,
      'pointer-events': 'none',
      visibility: 'hidden'
    });
    svg.appendChild(state.scatterRingEl);
  }

  function renderDetail(obs) {
    const panel = document.getElementById('detail-panel');
    panel.replaceChildren();

    panel.appendChild(el('h3', { class: 'detail-title' }, obs.land_cover));
    panel.appendChild(el('p', { class: 'detail-meta' },
      `${SEASON_LABELS[obs.season]} ${obs.year} \u00b7 ${obs.lat.toFixed(2)}\u00b0N, ${obs.lon.toFixed(2)}\u00b0E \u00b7 ${fmtNum(obs.weight_km2, 1)} km\u00b2`));

    if (obs.physical === false) {
      panel.appendChild(el('p', { class: 'detail-warn' },
        'Non-physical conversion: transforming this site\u2019s spectrum produced a negative XYZ coordinate (marked with a dashed outline).'));
    }

    const fabric = state.summary.palettes.fabric;
    const nearestIdx = Math.max(0, SHADE_NAMES.indexOf(obs.nearest_shade));
    const pair = el('div', { class: 'detail-pair' });

    const obsBox = el('div', { class: 'detail-swatch-box' });
    obsBox.appendChild(el('span', {
      class: obs.physical === false ? 'detail-chip non-physical' : 'detail-chip',
      style: `background:${obs.hex}`
    }));
    const obsMeta = el('div', { class: 'swatch-meta' });
    obsMeta.appendChild(el('span', { class: 'swatch-name' }, 'Site color'));
    obsMeta.appendChild(el('span', { class: 'swatch-lab' },
      `L* ${fmtNum(obs.lab[0], 1)}  a* ${fmtNum(obs.lab[1], 1)}  b* ${fmtNum(obs.lab[2], 1)}`));
    obsBox.appendChild(obsMeta);
    pair.appendChild(obsBox);

    const fabBox = el('div', { class: 'detail-swatch-box' });
    fabBox.appendChild(el('span', {
      class: 'detail-chip',
      style: `background:${fabric.hex[nearestIdx]}`
    }));
    const fabMeta = el('div', { class: 'swatch-meta' });
    fabMeta.appendChild(el('span', { class: 'swatch-name' }, obs.nearest_shade));
    fabMeta.appendChild(el('span', { class: 'swatch-lab' },
      `Nearest shade (\u0394E00 ${fmtNum(obs.delta_e00[nearestIdx], 1)})`));
    fabBox.appendChild(fabMeta);
    pair.appendChild(fabBox);
    panel.appendChild(pair);

    panel.appendChild(el('p', { class: 'detail-block-title' }, '\u0394E00 to fabric shades (tick at 5)'));
    SHADE_NAMES.forEach((name, i) => {
      const d = obs.delta_e00[i];
      const isNearest = i === nearestIdx;
      const row = el('div', { class: isNearest ? 'bar-row is-nearest' : 'bar-row' });
      const label = el('span', { class: 'bar-label' });
      label.appendChild(el('span', { class: 'bar-dot', style: `background:${fabric.hex[i]}` }));
      label.appendChild(document.createTextNode(name));
      row.appendChild(label);

      const track = el('div', { class: 'bar-track' });
      track.appendChild(el('div', {
        class: isNearest ? 'bar-fill nearest' : 'bar-fill',
        style: `width:${Math.min(100, (d / 25) * 100).toFixed(1)}%`
      }));
      track.appendChild(el('div', { class: 'bar-ref' }));
      row.appendChild(track);
      row.appendChild(el('span', { class: 'bar-val' }, fmtNum(d, 1)));
      panel.appendChild(row);
    });

    panel.appendChild(el('p', { class: 'detail-block-title' }, 'Near-infrared (Sentinel-2 B08)'));
    const nirVal = getNirValue(obs);
    const [lo, hi] = state.nir.envelope_pct;
    const nirRow = el('div', { class: 'nir-row' });
    if (nirVal === null) {
      nirRow.appendChild(el('strong', {}, 'Unavailable'));
    } else {
      const inside = nirVal >= lo && nirVal <= hi;
      nirRow.appendChild(el('strong', {}, `${fmtNum(nirVal, 0)}% reflectance`));
      const badgeText = inside
        ? `Inside ${lo}\u2013${hi}% envelope`
        : nirVal < lo ? `Below ${lo}\u2013${hi}% envelope` : `Above ${lo}\u2013${hi}% envelope`;
      nirRow.appendChild(el('span', { class: `nir-badge ${inside ? 'inside' : 'outside'}` }, badgeText));
    }
    panel.appendChild(nirRow);
  }

  function selectSite(obs) {
    state.selectedSiteId = obs.site_id;
    if (state.mapRingEl && state.mapProj) {
      const [mx, my] = state.mapProj(obs.lon, obs.lat);
      state.mapRingEl.setAttribute('cx', mx.toFixed(1));
      state.mapRingEl.setAttribute('cy', my.toFixed(1));
      state.mapRingEl.setAttribute('visibility', 'visible');
    }
    if (state.scatterRingEl && state.scatterScale) {
      const a = obs.lab[1], b = obs.lab[2];
      const inBounds = a >= SCATTER_BOUNDS.aMin && a <= SCATTER_BOUNDS.aMax &&
        b >= SCATTER_BOUNDS.bMin && b <= SCATTER_BOUNDS.bMax;
      if (inBounds) {
        state.scatterRingEl.setAttribute('cx', state.scatterScale.xOf(a).toFixed(1));
        state.scatterRingEl.setAttribute('cy', state.scatterScale.yOf(b).toFixed(1));
        state.scatterRingEl.setAttribute('visibility', 'visible');
      } else {
        state.scatterRingEl.setAttribute('visibility', 'hidden');
      }
    }
    renderDetail(obs);
  }

  function pickDefaultSite(list) {
    const existing = state.selectedSiteId
      ? list.find((o) => o.site_id === state.selectedSiteId)
      : null;
    if (existing) return existing;
    return list.reduce((best, cur) => (cur.weight_km2 > best.weight_km2 ? cur : best), list[0]);
  }

  function refreshSlice() {
    state.currentObs = state.observations.filter(
      (o) => o.season === state.season && o.year === state.year
    );
    renderMap();
    renderScatter();
    if (state.currentObs.length) selectSite(pickDefaultSite(state.currentObs));
  }

  function bindControls() {
    document.querySelectorAll('[data-control]').forEach((group) => {
      const key = group.getAttribute('data-control');
      group.querySelectorAll('button[data-value]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const val = btn.getAttribute('data-value');
          const next = key === 'year' ? Number(val) : val;
          if (state[key] === next) return;
          state[key] = next;
          group.querySelectorAll('button[data-value]').forEach((b) => {
            b.setAttribute('aria-pressed', String(b === btn));
          });
          if (key === 'colorBy') updateMapColors();
          else refreshSlice();
        });
      });
    });
  }

  async function loadJson(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Failed to load ${url} (${res.status})`);
    return res.json();
  }

  async function init() {
    try {
      const [observations, summary, nir, geojson] = await Promise.all([
        loadJson('data/observations.json'),
        loadJson('data/summary.json'),
        loadJson('data/nir.json'),
        loadJson('data/greece.geojson')
      ]);
      state.observations = observations;
      state.summary = summary;
      state.nir = nir;
      state.geojson = geojson;
      state.mapRings = extractRings(geojson);
      state.mapProj = buildProjection(state.mapRings, observations, 560, 480, 18);
      bindControls();
      renderMetrics();
      renderPalettes();
      refreshSlice();
    } catch (err) {
      const status = document.getElementById('status');
      status.textContent = `Unable to load data files: ${err.message}`;
      status.hidden = false;
    }
  }

  init();
})();
