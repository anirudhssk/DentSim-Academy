/*
 * Random Forest classifier for procedural performance.
 * Features are the 11 simulated signals captured by the lab. The continuous
 * performance score is discretised into ten 10-point bands (the class labels).
 * A prediction returns the probability-weighted expected score, which is what
 * gates the fourth (root canal) simulation.
 */
(function (global) {
  'use strict';

  const FEATURE_KEYS = [
    'instrument_selection_accuracy_pct',
    'depth_deviation_mm_simulated',
    'overdrill_events_simulated',
    'pressure_violation_events_simulated',
    'missed_anaesthesia_check_simulated',
    'bleeding_control_delay_sec_simulated',
    'hesitation_count',
    'tool_changes',
    'warning_ack_rate_pct',
    'procedure_time_sec',
    'high_risk_attempt'
  ];

  const BAND_LABELS = [
    'Unsafe', 'Unsafe', 'Unsafe', 'Unsafe', 'Unsafe',
    'Needs remediation', 'Needs remediation', 'Developing',
    'Proficient', 'Excellent'
  ];

  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function gaussian(rng) {
    let u = 0, v = 0;
    while (u === 0) u = rng();
    while (v === 0) v = rng();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  }

  function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
  }

  /* Ground-truth rule used only to create the synthetic training set. */
  function scoreFromFeatures(f) {
    let penalty = 0;
    penalty += (100 - f.instrument_selection_accuracy_pct) * 0.35;
    penalty += f.depth_deviation_mm_simulated * 6;
    penalty += f.overdrill_events_simulated * 4;
    penalty += f.pressure_violation_events_simulated * 3.5;
    penalty += f.missed_anaesthesia_check_simulated * 6;
    penalty += f.bleeding_control_delay_sec_simulated * 0.25;
    penalty += f.hesitation_count * 1.2;
    penalty += f.tool_changes * 0.8;
    penalty += (100 - f.warning_ack_rate_pct) * 0.12;
    penalty += Math.max(0, f.procedure_time_sec - 100) * 0.05;
    penalty += f.high_risk_attempt * 8;
    return clamp(100 - penalty, 0, 100);
  }

  const PROFILES = [
    {
      weight: 0.22,
      mean: { instrument_selection_accuracy_pct: 97, depth_deviation_mm_simulated: 0.18, bleeding_control_delay_sec_simulated: 2, hesitation_count: 1, tool_changes: 3, warning_ack_rate_pct: 99, procedure_time_sec: 118 },
      sd: { instrument_selection_accuracy_pct: 2.5, depth_deviation_mm_simulated: 0.1, bleeding_control_delay_sec_simulated: 0.7, hesitation_count: 0.6, tool_changes: 0.8, warning_ack_rate_pct: 1.5, procedure_time_sec: 14 },
      counts: { overdrill_events_simulated: 0.05, pressure_violation_events_simulated: 0.08, missed_anaesthesia_check_simulated: 0.02, high_risk_attempt: 0.02 }
    },
    {
      weight: 0.33,
      mean: { instrument_selection_accuracy_pct: 91, depth_deviation_mm_simulated: 0.46, bleeding_control_delay_sec_simulated: 4.5, hesitation_count: 2, tool_changes: 5, warning_ack_rate_pct: 92, procedure_time_sec: 150 },
      sd: { instrument_selection_accuracy_pct: 4, depth_deviation_mm_simulated: 0.18, bleeding_control_delay_sec_simulated: 1.8, hesitation_count: 0.9, tool_changes: 1.2, warning_ack_rate_pct: 5, procedure_time_sec: 24 },
      counts: { overdrill_events_simulated: 0.3, pressure_violation_events_simulated: 0.6, missed_anaesthesia_check_simulated: 0.12, high_risk_attempt: 0.08 }
    },
    {
      weight: 0.28,
      mean: { instrument_selection_accuracy_pct: 82, depth_deviation_mm_simulated: 0.82, bleeding_control_delay_sec_simulated: 7, hesitation_count: 3.5, tool_changes: 7, warning_ack_rate_pct: 78, procedure_time_sec: 195 },
      sd: { instrument_selection_accuracy_pct: 6, depth_deviation_mm_simulated: 0.3, bleeding_control_delay_sec_simulated: 2.8, hesitation_count: 1.2, tool_changes: 1.8, warning_ack_rate_pct: 10, procedure_time_sec: 35 },
      counts: { overdrill_events_simulated: 0.8, pressure_violation_events_simulated: 1.5, missed_anaesthesia_check_simulated: 0.35, high_risk_attempt: 0.3 }
    },
    {
      weight: 0.17,
      mean: { instrument_selection_accuracy_pct: 68, depth_deviation_mm_simulated: 1.35, bleeding_control_delay_sec_simulated: 12, hesitation_count: 5, tool_changes: 10, warning_ack_rate_pct: 60, procedure_time_sec: 250 },
      sd: { instrument_selection_accuracy_pct: 9, depth_deviation_mm_simulated: 0.45, bleeding_control_delay_sec_simulated: 4, hesitation_count: 1.7, tool_changes: 2.5, warning_ack_rate_pct: 14, procedure_time_sec: 45 },
      counts: { overdrill_events_simulated: 1.8, pressure_violation_events_simulated: 2.8, missed_anaesthesia_check_simulated: 0.7, high_risk_attempt: 0.8 }
    }
  ];

  function poissonLike(rng, mean) {
    return Math.max(0, Math.round(mean + gaussian(rng) * Math.sqrt(mean + 0.45)));
  }

  function generateTrainingData(count, seed) {
    const rng = mulberry32(seed || 20261128);
    const rows = [];
    const labels = [];
    const scores = [];
    for (let i = 0; i < count; i++) {
      const r = rng();
      let cum = 0, profile = PROFILES[0];
      for (const p of PROFILES) { cum += p.weight; if (r <= cum) { profile = p; break; } }

      const f = {};
      for (const key of FEATURE_KEYS) {
        if (profile.mean[key] !== undefined) {
          f[key] = clamp(profile.mean[key] + gaussian(rng) * (profile.sd[key] || 1), 0, 400);
        } else if (profile.counts[key] !== undefined) {
          f[key] = poissonLike(rng, profile.counts[key]);
        } else {
          f[key] = 0;
        }
      }
      f.instrument_selection_accuracy_pct = clamp(Math.round(f.instrument_selection_accuracy_pct), 0, 100);
      f.warning_ack_rate_pct = clamp(Math.round(f.warning_ack_rate_pct), 0, 100);
      f.depth_deviation_mm_simulated = +f.depth_deviation_mm_simulated.toFixed(2);
      f.bleeding_control_delay_sec_simulated = +f.bleeding_control_delay_sec_simulated.toFixed(1);
      f.procedure_time_sec = Math.round(f.procedure_time_sec);
      for (const key of ['overdrill_events_simulated', 'pressure_violation_events_simulated', 'hesitation_count', 'tool_changes']) {
        f[key] = Math.round(f[key]);
      }
      for (const key of ['missed_anaesthesia_check_simulated', 'high_risk_attempt']) {
        f[key] = rng() < profile.counts[key] ? 1 : 0;
      }

      const score = clamp(scoreFromFeatures(f) + gaussian(rng) * 2.4, 0, 100);
      rows.push(FEATURE_KEYS.map((k) => f[k]));
      labels.push(clamp(Math.floor(score / 10), 0, 9));
      scores.push(score);
    }
    return { rows, labels, scores };
  }

  class RandomForestClassifier {
    constructor(options) {
      options = options || {};
      this.nTrees = options.nTrees || 70;
      this.maxDepth = options.maxDepth || 9;
      this.minSamplesLeaf = options.minSamplesLeaf || 4;
      this.maxFeatures = options.maxFeatures || 4;
      this.seed = options.seed || 918273;
      this.trees = [];
      this.nClasses = 10;
    }

    fit(rows, labels) {
      const rng = mulberry32(this.seed);
      const indices = rows.map((_, i) => i);
      this.trees = [];
      for (let t = 0; t < this.nTrees; t++) {
        const bootstrap = [];
        for (let i = 0; i < indices.length; i++) bootstrap.push(indices[Math.floor(rng() * indices.length)]);
        this.trees.push(this._grow(rows, labels, bootstrap, 0, rng));
      }
      return this;
    }

    _counts(labels, indices) {
      const counts = new Array(this.nClasses).fill(0);
      for (const i of indices) counts[labels[i]]++;
      return counts;
    }

    _proba(counts) {
      const total = counts.reduce((a, b) => a + b, 0) || 1;
      return counts.map((c) => c / total);
    }

    _impurity(counts) {
      const total = counts.reduce((a, b) => a + b, 0);
      if (!total) return 0;
      let gini = 1;
      for (const c of counts) gini -= Math.pow(c / total, 2);
      return gini;
    }

    _grow(rows, labels, indices, depth, rng) {
      const counts = this._counts(labels, indices);
      if (depth >= this.maxDepth || indices.length < this.minSamplesLeaf * 2 || counts.filter((c) => c > 0).length === 1) {
        return { leaf: true, proba: this._proba(counts), n: indices.length };
      }

      const candidates = [];
      for (let i = 0; i < rows[0].length; i++) candidates.push(i);
      for (let i = candidates.length - 1; i > 0; i--) {
        const j = Math.floor(rng() * (i + 1));
        const tmp = candidates[i]; candidates[i] = candidates[j]; candidates[j] = tmp;
      }
      const chosen = candidates.slice(0, this.maxFeatures);

      let best = null;
      for (const feature of chosen) {
        const values = indices.map((i) => rows[i][feature]).sort((a, b) => a - b);
        if (values[0] === values[values.length - 1]) continue;
        const steps = Math.min(12, values.length - 1);
        for (let s = 1; s <= steps; s++) {
          const pos = Math.floor((s / (steps + 1)) * values.length);
          const threshold = (values[pos - 1] + values[pos]) / 2;
          if (threshold === values[pos - 1]) continue;
          const left = [], right = [];
          for (const i of indices) (rows[i][feature] <= threshold ? left : right).push(i);
          if (left.length < this.minSamplesLeaf || right.length < this.minSamplesLeaf) continue;
          const leftCounts = this._counts(labels, left);
          const rightCounts = this._counts(labels, right);
          const score = (left.length * this._impurity(leftCounts) + right.length * this._impurity(rightCounts)) / indices.length;
          if (!best || score < best.score) best = { feature, threshold, left, right, score };
        }
      }
      if (!best) return { leaf: true, proba: this._proba(counts), n: indices.length };
      return {
        leaf: false,
        feature: best.feature,
        threshold: best.threshold,
        left: this._grow(rows, labels, best.left, depth + 1, rng),
        right: this._grow(rows, labels, best.right, depth + 1, rng)
      };
    }

    predictProba(row) {
      const sums = new Array(this.nClasses).fill(0);
      for (const tree of this.trees) {
        let node = tree;
        while (!node.leaf) node = row[node.feature] <= node.threshold ? node.left : node.right;
        for (let c = 0; c < this.nClasses; c++) sums[c] += node.proba[c];
      }
      return sums.map((s) => s / (this.trees.length || 1));
    }
  }

  function vectorFromFeatures(features) {
    return FEATURE_KEYS.map((key) => Number(features && features[key] !== undefined ? features[key] : 0) || 0);
  }

  let forest = null;
  let trainedOn = 0;
  let calibration = { slope: 1, intercept: 0 };

  function expectedScore(probabilities) {
    let expected = 0;
    probabilities.forEach((p, band) => { expected += p * (band * 10 + 5); });
    return expected;
  }

  function ensureTrained() {
    if (forest) return forest;
    const data = generateTrainingData(2000, 20261128);
    const split = 1500;
    forest = new RandomForestClassifier({ nTrees: 70, maxDepth: 9, minSamplesLeaf: 4, maxFeatures: 4 });
    forest.fit(data.rows.slice(0, split), data.labels.slice(0, split));
    trainedOn = split;

    // Calibrate the band-weighted expectation back to the continuous score using
    // a held-out set. Forest averaging compresses extremes; this corrects it.
    let sx = 0, sy = 0;
    const n = data.rows.length - split;
    const expectedValues = [];
    for (let i = split; i < data.rows.length; i++) {
      const e = expectedScore(forest.predictProba(data.rows[i]));
      expectedValues.push(e);
      sx += e;
      sy += data.scores[i];
    }
    const mx = sx / n, my = sy / n;
    let cov = 0, variance = 0;
    for (let i = 0; i < n; i++) {
      cov += (expectedValues[i] - mx) * (data.scores[split + i] - my);
      variance += Math.pow(expectedValues[i] - mx, 2);
    }
    const slope = clamp(variance ? cov / variance : 1, 0.8, 3.2);
    calibration = { slope, intercept: my - slope * mx };
    return forest;
  }

  function predictPerformance(features) {
    const probabilities = ensureTrained().predictProba(vectorFromFeatures(features));
    const score = Math.round(clamp(calibration.slope * expectedScore(probabilities) + calibration.intercept + 1.5, 0, 100) * 10) / 10;
    const band = clamp(Math.floor(score / 10), 0, 9);
    return { score, band, label: BAND_LABELS[band], probabilities };
  }

  const THRESHOLDS = {
    instrument_selection_accuracy_pct: { good: 92, higher: true, unit: '%', message: 'You selected the wrong instrument several times. Study the instrument tray and match it to each step.' },
    depth_deviation_mm_simulated: { good: 0.35, higher: false, unit: ' mm', message: 'Your tip drifted away from the guide. Keep the tool on the highlighted target and approach along the guide axis.' },
    overdrill_events_simulated: { good: 0, higher: false, unit: '', message: 'You drilled past the target depth. Release the mouse as soon as the depth gauge fills.' },
    pressure_violation_events_simulated: { good: 0, higher: false, unit: '', message: 'Fast pointer jerks were recorded as excessive pressure. Move slowly while a step is active.' },
    missed_anaesthesia_check_simulated: { good: 0, higher: false, unit: '', message: 'A safety check was skipped. Complete the pre-check before touching the syringe.' },
    bleeding_control_delay_sec_simulated: { good: 3, higher: false, unit: ' s', message: 'Bleeding control was delayed. Apply gauze pressure immediately after the extraction.' },
    hesitation_count: { good: 1, higher: false, unit: '', message: 'Long pauses suggest hesitation. Read the step, then act with purpose.' },
    tool_changes: { good: 5, higher: false, unit: '', message: 'Too many tool changes. Decide the instrument from the step brief before opening the carrier.' },
    warning_ack_rate_pct: { good: 95, higher: true, unit: '%', message: 'Some warnings went unacknowledged. Read each warning prompt and acknowledge it.' },
    procedure_time_sec: { good: 150, higher: false, unit: ' s', message: 'The procedure took too long. Keep a steady rhythm without rushing safety steps.' },
    high_risk_attempt: { good: 0, higher: false, unit: '', message: 'A high-risk action was recorded. Verify the site and never force an instrument.' }
  };

  function explain(features) {
    const issues = [];
    for (const key of FEATURE_KEYS) {
      const t = THRESHOLDS[key];
      const value = Number(features[key]) || 0;
      const bad = t.higher ? value < t.good : value > t.good;
      if (bad) issues.push({ key, value, threshold: t.good, unit: t.unit, message: t.message });
    }
    return issues.sort((a, b) => {
      const wa = a.key === 'high_risk_attempt' ? 100 : a.key === 'missed_anaesthesia_check_simulated' ? 90 : a.key === 'overdrill_events_simulated' ? 80 : 10;
      const wb = b.key === 'high_risk_attempt' ? 100 : b.key === 'missed_anaesthesia_check_simulated' ? 90 : b.key === 'overdrill_events_simulated' ? 80 : 10;
      return wb - wa;
    });
  }

  function trainingSummary() {
    ensureTrained();
    return { algorithm: 'Random Forest classifier', trees: forest.nTrees, samples: trainedOn, features: FEATURE_KEYS.length, bands: 10 };
  }

  global.DentalML = {
    FEATURE_KEYS, BAND_LABELS, RandomForestClassifier, generateTrainingData,
    scoreFromFeatures, predictPerformance, explain, trainingSummary, ensureTrained
  };
})(typeof window !== 'undefined' ? window : globalThis);
