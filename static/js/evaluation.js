/* Render clean SaaS-style SVG analytics charts from actual saved evaluation results */
document.addEventListener("DOMContentLoaded", () => {
  const dataEl = document.getElementById("eval-chart-data");
  const donutSlot = document.getElementById("donut-chart-slot");
  const barSlot = document.getElementById("bar-chart-slot");
  const trendSlot = document.getElementById("trend-chart-slot");

  if (!dataEl || !donutSlot || !barSlot || !trendSlot) return;

  const payload = JSON.parse(dataEl.textContent || "{}");
  const summary = payload.summary || {};
  const rows = payload.rows || [];

  if (summary.status !== "completed" || !summary.baseline || !summary.optimized) {
    const pendingBox = (label) => `
      <div class="chart-pending">
        <div class="chart-pending__icon">⏳</div>
        <strong>Pending Real Evaluation</strong>
        <span>${label}</span>
      </div>
    `;
    donutSlot.innerHTML = pendingBox("Token share chart populates after running python evaluate.py");
    barSlot.innerHTML = pendingBox("Comparison bars populate after running python evaluate.py");
    trendSlot.innerHTML = pendingBox("Q1–Q15 per-question token trend populates after running python evaluate.py");
    return;
  }

  const baseIn = Number(summary.baseline.avg_input_tokens || 0);
  const optIn = Number(summary.optimized.avg_input_tokens || 0);
  const totalIn = baseIn + optIn || 1;
  const optPct = Math.round((optIn / totalIn) * 100);
  const basePct = 100 - optPct;

  // 1. Donut Chart
  const radius = 56;
  const circ = 2 * Math.PI * radius;
  const optArc = (optIn / totalIn) * circ;
  const baseArc = circ - optArc;

  donutSlot.innerHTML = `
    <div class="donut-layout">
      <svg viewBox="0 0 160 160" class="donut-svg" aria-label="Average input token share">
        <circle cx="80" cy="80" r="${radius}" fill="none" stroke="#E5DDD1" stroke-width="22"></circle>
        <circle cx="80" cy="80" r="${radius}" fill="none" stroke="#4F6F52" stroke-width="22"
          stroke-dasharray="${optArc} ${circ}" transform="rotate(-90 80 80)"></circle>
        <circle cx="80" cy="80" r="${radius}" fill="none" stroke="#3B2314" stroke-width="22"
          stroke-dasharray="${baseArc} ${circ}" stroke-dashoffset="${-optArc}" transform="rotate(-90 80 80)"></circle>
        <text x="80" y="76" text-anchor="middle" font-size="14" font-weight="800" fill="#2C1810">-${summary.token_reduction_pct}%</text>
        <text x="80" y="94" text-anchor="middle" font-size="10" fill="#6E5241">Saved</text>
      </svg>
      <div class="chart-legend">
        <div class="legend-item">
          <span class="legend-swatch" style="background:#3B2314"></span>
          <span>Baseline: <strong>${baseIn}</strong> (${basePct}%)</span>
        </div>
        <div class="legend-item">
          <span class="legend-swatch" style="background:#4F6F52"></span>
          <span>BM25 Opt: <strong>${optIn}</strong> (${optPct}%)</span>
        </div>
      </div>
    </div>
  `;

  // 2. Horizontal Comparison Bars
  const maxCost = Math.max(summary.baseline.est_cost_per_1000_inr, summary.optimized.est_cost_per_1000_inr, 0.01);
  const maxLat = Math.max(summary.baseline.avg_latency_s, summary.optimized.avg_latency_s, 0.01);

  const barRow = (label, baseVal, optVal, maxVal, unit = "") => `
    <div class="hbar-group">
      <div class="hbar-label">${label}</div>
      <div class="hbar-track">
        <div class="hbar-fill hbar-fill--base" style="width:${Math.max(8, (baseVal / maxVal) * 100)}%"></div>
        <span>Baseline: ${unit}${baseVal}</span>
      </div>
      <div class="hbar-track">
        <div class="hbar-fill hbar-fill--opt" style="width:${Math.max(8, (optVal / maxVal) * 100)}%"></div>
        <span>BM25 Opt: ${unit}${optVal}</span>
      </div>
    </div>
  `;

  barSlot.innerHTML = `
    <div class="hbar-stack">
      ${barRow("Avg Input Tokens", baseIn, optIn, Math.max(baseIn, optIn, 1))}
      ${barRow("Est. Cost / 1,000 Queries", summary.baseline.est_cost_per_1000_inr, summary.optimized.est_cost_per_1000_inr, maxCost, "₹")}
      ${barRow("Avg Latency (seconds)", summary.baseline.avg_latency_s, summary.optimized.avg_latency_s, maxLat)}
    </div>
  `;

  // 3. Per-Question Dual Line Trend Chart (Q1-Q15)
  if (rows.length > 0) {
    const w = 680;
    const h = 210;
    const padL = 44;
    const padR = 16;
    const padT = 18;
    const padB = 30;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;
    const maxTok = Math.max(
      ...rows.map((r) => Math.max(r.baseline.input_tokens || 0, r.optimized.input_tokens || 0)),
      10
    );

    const xAt = (i) => padL + (rows.length === 1 ? plotW / 2 : (i / (rows.length - 1)) * plotW);
    const yAt = (v) => padT + plotH - (v / maxTok) * plotH;

    const basePts = rows.map((r, i) => `${xAt(i)},${yAt(r.baseline.input_tokens || 0)}`).join(" ");
    const optPts = rows.map((r, i) => `${xAt(i)},${yAt(r.optimized.input_tokens || 0)}`).join(" ");

    const xLabels = rows
      .map((r, i) => `<text x="${xAt(i)}" y="${h - 8}" text-anchor="middle" font-size="10" fill="#6E5241">Q${r.id}</text>`)
      .join("");

    const baseCircles = rows
      .map((r, i) => `<circle cx="${xAt(i)}" cy="${yAt(r.baseline.input_tokens || 0)}" r="3.5" fill="#3B2314"><title>Q${r.id} Baseline: ${r.baseline.input_tokens} tokens</title></circle>`)
      .join("");

    const optCircles = rows
      .map((r, i) => `<circle cx="${xAt(i)}" cy="${yAt(r.optimized.input_tokens || 0)}" r="3.5" fill="#4F6F52"><title>Q${r.id} BM25: ${r.optimized.input_tokens} tokens</title></circle>`)
      .join("");

    trendSlot.innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" class="trend-svg" role="img" aria-label="Per-question input token comparison">
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#DDD0BE"/>
        <line x1="${padL}" y1="${padT + plotH}" x2="${w - padR}" y2="${padT + plotH}" stroke="#DDD0BE"/>
        <text x="${padL - 6}" y="${padT + 8}" text-anchor="end" font-size="10" fill="#6E5241">${maxTok}</text>
        <text x="${padL - 6}" y="${padT + plotH}" text-anchor="end" font-size="10" fill="#6E5241">0</text>
        <polyline fill="none" stroke="#3B2314" stroke-width="2.5" points="${basePts}"/>
        <polyline fill="none" stroke="#4F6F52" stroke-width="2.5" points="${optPts}"/>
        ${baseCircles}
        ${optCircles}
        ${xLabels}
      </svg>
    `;
  }
});
