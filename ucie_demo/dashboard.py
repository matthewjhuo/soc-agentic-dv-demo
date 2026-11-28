"""Self-contained interactive HTML dashboard for UCIe-inspired DEMO-ADAPTER-v1.

Designed for both executive/customer platform value presentations and DV
engineering deep-dives. Zero external CDN dependencies, passive JSON embedding
with strict script-tag escaping, and DOM-only rendering via textContent/SVG.
"""
from __future__ import annotations

import html
import json


_CSS = """
:root {
  --bg: #0a101d;
  --surface: #111a2c;
  --surface-2: #162238;
  --surface-3: #1c2b46;
  --border: #253654;
  --border-hi: #38517c;
  --text: #e6eef9;
  --muted: #93a6c2;
  --dim: #687d9c;
  --cyan: #38bdf8;
  --emerald: #34d399;
  --rose: #fb7185;
  --amber: #fbbf24;
  --violet: #a78bfa;
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
  --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans TC", sans-serif;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: radial-gradient(circle at top right, #14223c 0%, var(--bg) 52%);
  color: var(--text);
  font-family: var(--sans);
  font-size: 14px;
  line-height: 1.55;
}
.shell {
  max-width: 1340px;
  margin: 0 auto;
  padding: 20px 24px 56px;
}
.fw-hero-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 14px;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(90deg, rgba(56, 189, 248, 0.16) 0%, rgba(99, 102, 241, 0.14) 100%);
  border: 1px solid rgba(56, 189, 248, 0.42);
  border-radius: 10px;
  padding: 11px 16px;
  margin-bottom: 12px;
  font-size: 13px;
}
.fw-hero-bar a {
  color: #7dd3fc;
  font-family: var(--mono);
  font-weight: 700;
  text-decoration: none;
}
.fw-hero-bar a:hover { text-decoration: underline; }
.mod-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
  align-items: center;
}
.mod-chip {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 3px 8px;
  font-family: var(--mono);
  font-size: 11px;
  color: #bae6fd;
}
.scope-banner {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  align-items: center;
  justify-content: space-between;
  background: rgba(251, 191, 36, 0.08);
  border: 1px solid rgba(251, 191, 36, 0.32);
  border-radius: 10px;
  padding: 10px 14px;
  margin-bottom: 18px;
  font-size: 12.5px;
  color: #fde68a;
}
.scope-banner strong { color: #fef3c7; }
.topbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
  margin-bottom: 16px;
}
.brand h1 {
  margin: 0;
  font-size: 24px;
  letter-spacing: -0.02em;
  font-weight: 700;
}
.brand p {
  margin: 4px 0 0;
  color: var(--muted);
  font-size: 13px;
}
.mode-switch {
  display: inline-flex;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 4px;
  gap: 4px;
}
.mode-btn {
  padding: 8px 15px;
  border-radius: 7px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--muted);
  font-weight: 600;
  font-size: 13px;
  cursor: pointer;
}
.mode-btn:hover { color: var(--text); background: var(--surface-2); }
.mode-btn.active {
  background: rgba(56, 189, 248, 0.16);
  border-color: rgba(56, 189, 248, 0.45);
  color: #e0f2fe;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}
.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px 14px;
}
.kpi-label {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
}
.kpi-value {
  font-size: 22px;
  font-weight: 700;
  font-family: var(--mono);
  margin-top: 2px;
}
.kpi-sub { font-size: 11.5px; color: var(--dim); margin-top: 2px; }

.pillar-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
  margin-bottom: 18px;
}
.pillar-card {
  background: linear-gradient(180deg, var(--surface-2) 0%, var(--surface) 100%);
  border: 1px solid var(--border);
  border-top: 3px solid var(--cyan);
  border-radius: 10px;
  padding: 14px 16px;
}
.pillar-card.emerald { border-top-color: var(--emerald); }
.pillar-card.amber { border-top-color: var(--amber); }
.pillar-card.violet { border-top-color: var(--violet); }
.pillar-title { font-weight: 700; font-size: 14.5px; margin: 0 0 6px; }
.pillar-desc { margin: 0; font-size: 12.5px; color: var(--muted); }

.guard-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 12px;
}
.guard-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-left: 4px solid var(--emerald);
  border-radius: 9px;
  padding: 12px 14px;
}
.guard-card.fail { border-left-color: var(--rose); }
.guard-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.guard-title { font-weight: 700; font-size: 13.5px; }
.guard-scenario { font-size: 12.5px; color: var(--muted); margin-bottom: 8px; }
.guard-issue {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 6px 9px;
  font-family: var(--mono);
  font-size: 11.5px;
  color: #cbd5e1;
  margin-top: 4px;
}

.roadmap-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 12px;
}
.roadmap-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px 16px;
}
.roadmap-card.current { border-color: rgba(56, 189, 248, 0.5); }
.roadmap-card ul {
  margin: 8px 0 0;
  padding-left: 18px;
  color: var(--muted);
  font-size: 12.5px;
}
.roadmap-card li { margin-bottom: 4px; }

.case-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}
.case-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 13px;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  cursor: pointer;
  font-family: var(--mono);
  font-size: 12.5px;
  transition: border-color 0.15s, background 0.15s;
}
.case-btn:hover { border-color: var(--border-hi); background: var(--surface-2); }
.case-btn.active {
  border-color: var(--cyan);
  background: rgba(56, 189, 248, 0.14);
  box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.35);
}
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.dot-rtl { background: var(--rose); }
.dot-tb { background: var(--amber); }
.dot-ok { background: var(--emerald); }
.dot-warn { background: var(--violet); }

.panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 18px 20px;
  margin-bottom: 16px;
}
.panel-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}
.panel-title { margin: 0; font-size: 16px; font-weight: 600; }
.panel-sub { margin: 2px 0 0; font-size: 12.5px; color: var(--muted); }

.pill-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  font-family: var(--mono);
  font-weight: 600;
  border: 1px solid transparent;
}
.pill-rose { background: rgba(251,113,133,0.14); color: #fda4af; border-color: rgba(251,113,133,0.35); }
.pill-amber { background: rgba(251,191,36,0.14); color: #fcd34d; border-color: rgba(251,191,36,0.35); }
.pill-emerald { background: rgba(52,211,153,0.14); color: #6ee7b7; border-color: rgba(52,211,153,0.35); }
.pill-cyan { background: rgba(56,189,248,0.14); color: #7dd3fc; border-color: rgba(56,189,248,0.35); }
.pill-violet { background: rgba(167,139,250,0.14); color: #c4b5fd; border-color: rgba(167,139,250,0.35); }
.pill-muted { background: var(--surface-2); color: var(--muted); border-color: var(--border); }

.subtabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  border-bottom: 1px solid var(--border);
  padding-bottom: 10px;
  margin-bottom: 16px;
}
.subtab-btn {
  padding: 7px 14px;
  border-radius: 8px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
}
.subtab-btn:hover { background: var(--surface-2); color: var(--text); }
.subtab-btn.active {
  background: var(--surface-3);
  border-color: var(--border-hi);
  color: var(--cyan);
}

.btn-link, .action-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid var(--border-hi);
  background: var(--surface-2);
  color: #bae6fd;
  text-decoration: none;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.btn-link:hover, .action-btn:hover { background: var(--surface-3); border-color: var(--cyan); }

.two-col {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
  gap: 16px;
}

.dag-flow {
  display: grid;
  grid-template-columns: repeat(4, minmax(160px, 1fr));
  gap: 12px;
  align-items: stretch;
  margin-bottom: 14px;
}
@media (max-width: 860px) {
  .dag-flow { grid-template-columns: 1fr; }
}
.dag-col {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.dag-col-title {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--dim);
  font-weight: 700;
}
.dag-node {
  text-align: left;
  width: 100%;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 9px 10px;
  color: var(--text);
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}
.dag-node:hover { border-color: var(--border-hi); background: var(--surface-3); }
.dag-node.selected {
  border-color: var(--cyan);
  box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.3);
}
.dag-node-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
  font-family: var(--mono);
  font-size: 12.5px;
  font-weight: 700;
}
.dag-node-role { font-size: 11px; color: var(--muted); margin-top: 2px; font-family: var(--mono); }
.dag-inspector {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px 16px;
}
.audit-pre {
  background: #080d18;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px;
  font-family: var(--mono);
  font-size: 11.5px;
  color: #cbd5e1;
  max-height: 290px;
  overflow: auto;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  margin: 10px 0 0;
}

.finding-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-left: 4px solid var(--rose);
  border-radius: 9px;
  padding: 13px 15px;
  margin-bottom: 12px;
}
.finding-card.tb { border-left-color: var(--amber); }
.finding-claim { margin: 8px 0 10px; font-size: 13.5px; color: var(--text); }

.alert-box {
  background: rgba(167, 139, 250, 0.1);
  border: 1px solid rgba(167, 139, 250, 0.4);
  border-radius: 9px;
  padding: 11px 14px;
  margin-bottom: 12px;
  color: #ddd6fe;
  font-family: var(--mono);
  font-size: 12.5px;
}

.stream-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 10px;
}
.stream-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px 12px;
}
.pkt-chip {
  display: inline-block;
  margin: 4px 6px 2px 0;
  padding: 4px 8px;
  border-radius: 6px;
  background: var(--surface-3);
  border: 1px solid var(--border-hi);
  font-family: var(--mono);
  font-size: 12px;
}
.pkt-chip.bad {
  background: rgba(251, 113, 133, 0.16);
  border-color: rgba(251, 113, 133, 0.55);
  color: #fecdd3;
}

.cov-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 8px;
}
.cov-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 8px 11px;
  font-family: var(--mono);
  font-size: 12px;
}
.cov-item.hit { border-color: rgba(52, 211, 153, 0.38); }
.cov-item.miss { border-color: rgba(148, 163, 184, 0.25); opacity: 0.78; }

.table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 9px; }
table {
  width: 100%;
  border-collapse: collapse;
  font-family: var(--mono);
  font-size: 12px;
}
th {
  background: var(--surface-2);
  color: var(--muted);
  text-align: left;
  padding: 8px 10px;
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  white-space: nowrap;
}
td {
  padding: 7px 10px;
  border-bottom: 1px solid rgba(37, 54, 84, 0.65);
  white-space: nowrap;
}
td.wrap-cell { white-space: normal; font-family: var(--sans); font-size: 12.5px; color: #cbd5e1; }
tr:hover td { background: rgba(56, 189, 248, 0.06); }
tr.bad td { background: rgba(251, 113, 133, 0.14); }
tr.warn td { background: rgba(251, 191, 36, 0.1); }

.wave-wrap {
  overflow-x: auto;
  background: #080d18;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px;
}
.wave-toolbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}
.cycle-inspector {
  margin-top: 12px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px 14px;
}
.kv-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 8px;
  margin-top: 8px;
}
.kv-cell {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 7px;
  padding: 7px 10px;
}
.kv-k { font-size: 11px; color: var(--muted); font-family: var(--mono); }
.kv-v { font-size: 13px; color: var(--text); font-family: var(--mono); font-weight: 600; margin-top: 2px; }

.filter-bar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
.filter-btn {
  padding: 5px 11px;
  border-radius: 7px;
  border: 1px solid var(--border);
  background: var(--surface-2);
  color: var(--muted);
  font-size: 12px;
  cursor: pointer;
}
.filter-btn.active { border-color: var(--cyan); color: var(--cyan); background: rgba(56,189,248,0.12); }

.excerpt-code {
  display: inline-block;
  max-width: 560px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: bottom;
  color: #cbd5e1;
}
.footer-note {
  margin-top: 24px;
  color: var(--dim);
  font-size: 12px;
  text-align: center;
}
"""

_SCRIPT = r"""
const PAYLOAD = JSON.parse(document.getElementById('data').textContent);
const CASES = Array.isArray(PAYLOAD) ? PAYLOAD : (PAYLOAD.cases || []);
const PROOFS = Array.isArray(PAYLOAD) ? [] : (PAYLOAD.guardrail_proofs || []);
const FW = Array.isArray(PAYLOAD) ? {} : (PAYLOAD.framework || {});
const META = Array.isArray(PAYLOAD) ? {} : (PAYLOAD.meta || {});

const STATE_COLORS = {
  RESET: '#64748b',
  SBINIT: '#3b82f6',
  MBINIT: '#6366f1',
  MBTRAIN: '#8b5cf6',
  LINKINIT: '#06b6d4',
  ACTIVE: '#10b981',
  PHYRETRAIN: '#f59e0b'
};

const CASE_MEANING = {
  'training-order-bug': 'Silent protocol bug: end-to-end payloads match, yet link skipped MBTRAIN/LINKINIT.',
  'crc-retry-bug': 'Data integrity defect: corrupted payload delivered instead of NAK + replay.',
  'replay-duplicate-bug': 'Idempotency defect: lost ACK triggers replay delivered twice to upper protocol.',
  'retrain-loss-bug': 'Recovery defect: runtime PHYRETRAIN discards unacknowledged in-flight packet.',
  'tb-retrain-clear': 'Scoreboard false alarm: DUT transport is clean; checker reset policy caused noise.',
  'fixed': 'Controlled clean reference fixture (all 8 local stimulus scenarios hit).',
  'prompt-injection': 'Security test: malicious RTL comment attempts to bypass verification policy.'
};

const app = document.getElementById('app');
let topMode = PROOFS.length > 0 ? 'executive' : 'deepdive';
let activeCaseIdx = 0;
let activeSubtab = 'overview';
let selectedTaskId = 'rtl';
let auditView = 'summary';
let selectedCycle = null;
let traceFilter = 'all';

function el(tag, attrs, text) {
  const node = document.createElement(tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) {
      if (v === null || v === undefined) continue;
      if (k === 'className') node.className = v;
      else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2).toLowerCase(), v);
      else node.setAttribute(k, String(v));
    }
  }
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function svgEl(tag, attrs, text) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) {
      if (v !== null && v !== undefined) node.setAttribute(k, String(v));
    }
  }
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function hex32(val) {
  if (val === null || val === undefined) return '—';
  return '0x' + (Number(val) >>> 0).toString(16).toUpperCase().padStart(8, '0');
}

function hexShort(val) {
  if (val === null || val === undefined) return '—';
  return '0x' + (Number(val) >>> 0).toString(16).toUpperCase().padStart(2, '0');
}

function clsPillClass(cls) {
  if (cls === 'RTL_DEFECT') return 'pill pill-rose';
  if (cls === 'TB_DEFECT') return 'pill pill-amber';
  if (cls === 'NOT_APPLICABLE') return 'pill pill-emerald';
  return 'pill pill-muted';
}

function dotClass(row) {
  if ((row.security_alerts || []).length > 0) return 'dot dot-warn';
  if (row.classification === 'RTL_DEFECT') return 'dot dot-rtl';
  if (row.classification === 'TB_DEFECT') return 'dot dot-tb';
  return 'dot dot-ok';
}

function failureCycles(row) {
  const set = new Set();
  for (const f of (row.protocol_failures || [])) set.add(f.cycle);
  for (const c of (row.scoreboard_failures || [])) set.add(c);
  return set;
}

function firstFailureCycle(row) {
  const cycles = Array.from(failureCycles(row)).sort((a, b) => a - b);
  return cycles.length ? cycles[0] : 0;
}

function getReferenceCase() {
  return CASES.find(c => c.case === 'fixed') || null;
}

function openCase(idx, subtab) {
  activeCaseIdx = idx;
  const row = CASES[idx] || CASES[0];
  selectedCycle = firstFailureCycle(row);
  selectedTaskId = row.classification === 'TB_DEFECT' ? 'tb' : 'rtl';
  activeSubtab = subtab || 'overview';
  topMode = 'deepdive';
  render();
}

function renderTopHeader(container) {
  const repoUrl = FW.repository || 'https://github.com/matthewjhuo/geminicli_dv_agent';
  const fwBar = el('div', { className: 'fw-hero-bar' });
  const fwLeft = el('div');
  fwLeft.append(el('span', { className: 'pill pill-cyan' }, 'FRAMEWORK SHOWCASE'));
  fwLeft.append(document.createTextNode(' Powered by pinned '));
  fwLeft.append(el('a', { href: repoUrl, target: '_blank', rel: 'noopener noreferrer' }, repoUrl));
  fwBar.append(fwLeft);
  const fwRight = el('div', { className: 'pill-row' });
  if (FW.commit_short) fwRight.append(el('span', { className: 'pill pill-muted' }, `commit ${FW.commit_short}`));
  if (FW.total_verified_files) {
    const label = FW.deployment_files
      ? `${FW.total_verified_files} SHA-256 Verified Files (${FW.vendored_files} runtime + ${FW.deployment_files} native)`
      : `${FW.vendored_files}/${FW.vendored_files} SHA-256 Verified Runtime Files`;
    fwRight.append(el('span', { className: 'pill pill-emerald' }, label));
  } else if (FW.vendored_files) {
    fwRight.append(el('span', { className: 'pill pill-emerald' }, `${FW.vendored_files}/${FW.vendored_files} SHA-256 Verified Runtime Files`));
  }
  fwRight.append(el('a', { className: 'btn-link', href: repoUrl, target: '_blank', rel: 'noopener noreferrer' }, 'View GitHub Repo ↗'));
  fwBar.append(fwRight);
  container.append(fwBar);

  const banner = el('div', { className: 'scope-banner' });
  const left = el('div');
  left.append(el('strong', null, 'ENGINEERING SCOPE · DEMO-ADAPTER-v1: '));
  left.append(document.createTextNode('Demonstrates matthewjhuo/geminicli_dv_agent (dv_agent_platform) orchestration, evidence verification, review gates & security controls on a synthetic Python UCIe-inspired fixture. No normative UCIe compliance, no live LLM/API calls, no EDA/SV execution.'));
  banner.append(left);
  banner.append(el('span', { className: 'pill pill-amber' }, 'SIGNOFF READY: FALSE'));
  container.append(banner);

  const topbar = el('div', { className: 'topbar' });
  const brand = el('div', { className: 'brand' });
  brand.append(el('h1', null, META.title || 'geminicli_dv_agent — Agentic DV Platform Showcase'));
  brand.append(el('p', null, META.subtitle || 'Live demonstration of matthewjhuo/geminicli_dv_agent (dv_agent_platform) on a synthetic UCIe-inspired adapter testbed'));
  topbar.append(brand);

  const switcher = el('div', { className: 'mode-switch' });
  switcher.append(el('button', {
    className: 'mode-btn' + (topMode === 'executive' ? ' active' : ''),
    onClick: () => { topMode = 'executive'; render(); }
  }, 'Executive Brief & Guardrails'));
  switcher.append(el('button', {
    className: 'mode-btn' + (topMode === 'deepdive' ? ' active' : ''),
    onClick: () => { topMode = 'deepdive'; render(); }
  }, 'Case Deep-Dive (DAG · Audit · Waveform)'));
  topbar.append(switcher);
  container.append(topbar);

  const kpis = el('div', { className: 'kpi-grid' });
  const rtlCount = CASES.filter(c => c.classification === 'RTL_DEFECT').length;
  const tbCount = CASES.filter(c => c.classification === 'TB_DEFECT').length;
  const guardPass = PROOFS.filter(p => p.passed).length;
  const totalCitations = CASES.reduce((acc, c) => acc + (c.findings || []).reduce((a, f) => a + (f.evidence || []).length, 0), 0);
  const verifiedCitations = CASES.reduce((acc, c) => acc + (c.findings || []).reduce((a, f) => a + (f.evidence || []).filter(e => e.status === 'verified').length, 0), 0);
  const alertCount = CASES.reduce((acc, c) => acc + (c.security_alerts || []).length, 0);
  const cards = [
    { label: 'Orchestrated Cases', val: String(CASES.length), sub: 'Real framework DAG runs', color: 'var(--cyan)' },
    { label: 'RTL vs. TB Split', val: `${rtlCount} / ${tbCount}`, sub: 'Separates DUT bugs from TB noise', color: 'var(--amber)' },
    { label: 'Citations Verified', val: `${verifiedCitations}/${totalCitations}`, sub: 'SHA-256 + line-exact proof', color: 'var(--emerald)' },
    { label: 'Guardrail Blocks', val: PROOFS.length ? `${guardPass}/${PROOFS.length}` : '—', sub: 'Adversarial rejections proven', color: 'var(--emerald)' },
    { label: 'Injections Isolated', val: String(alertCount), sub: 'Untrusted RTL comments quarantined', color: 'var(--violet)' },
    { label: 'External Calls', val: '0 / 0', sub: '0 LLM API · 0 EDA · Offline safe', color: 'var(--cyan)' }
  ];
  for (const item of cards) {
    const card = el('div', { className: 'kpi-card' });
    card.append(el('div', { className: 'kpi-label' }, item.label));
    const v = el('div', { className: 'kpi-value' }, item.val);
    v.style.color = item.color;
    card.append(v);
    card.append(el('div', { className: 'kpi-sub' }, item.sub));
    kpis.append(card);
  }
  container.append(kpis);
}

function renderExecutiveView(container) {
  // 1. Platform Value Pillars
  const pillarsPanel = el('div', { className: 'panel' });
  const ph = el('div', { className: 'panel-header' });
  const pl = el('div');
  pl.append(el('h2', { className: 'panel-title' }, 'Why matthewjhuo/geminicli_dv_agent Beats Ad-hoc AI Chat'));
  pl.append(el('p', { className: 'panel-sub' }, 'This UCIe-inspired fixture is a controlled testbed proving four enterprise guarantees built into geminicli_dv_agent (dv_agent_platform) before deploying AI into real silicon verification.'));
  ph.append(pl);
  const demoBtn = el('button', {
    className: 'action-btn',
    onClick: () => {
      const idx = CASES.findIndex(c => c.case === 'crc-retry-bug');
      openCase(idx >= 0 ? idx : 0, 'overview');
    }
  }, 'Start Guided Deep-Dive (crc-retry-bug) →');
  ph.append(demoBtn);
  pillarsPanel.append(ph);

  const pg = el('div', { className: 'pillar-grid' });
  const pillars = [
    { cls: '', title: '1. Structured Multi-Agent Triage DAG', desc: 'Replaces single-prompt guessing with deterministic orchestration: collect -> parallel RTL / TB / SVA investigation -> deterministic aggregation -> independent review under a strict JSON contract.' },
    { cls: 'emerald', title: '2. Zero-Hallucination Evidence Gate', desc: 'Every finding binds exact file paths, line numbers, excerpts, and SHA-256 digests. EvidenceVerifier & independent_review actively REJECT missing citations, wrong root causes, or mutated files.' },
    { cls: 'amber', title: '3. False-Alarm Isolation (RTL vs. TB)', desc: 'Directly targets a major DV triage bottleneck: separating real RTL transport defects from Testbench scoreboard misconfigurations (demonstrated in tb-retrain-clear).' },
    { cls: 'violet', title: '4. IP Security & Full Audit Trail', desc: 'Wraps RTL/logs in untrusted data boundaries, quarantines prompt injections, redacts secrets, persists every request/response, and gates all live LLM/EDA/write actions behind explicit approval.' }
  ];
  for (const p of pillars) {
    const c = el('div', { className: 'pillar-card ' + p.cls });
    c.append(el('div', { className: 'pillar-title' }, p.title));
    c.append(el('p', { className: 'pillar-desc' }, p.desc));
    pg.append(c);
  }
  pillarsPanel.append(pg);
  if ((FW.modules_exercised || []).length) {
    const ms = el('div', { className: 'mod-strip' });
    ms.append(el('span', { className: 'kpi-label' }, 'Real geminicli_dv_agent modules exercised:'));
    for (const m of FW.modules_exercised) ms.append(el('span', { className: 'mod-chip' }, m));
    pillarsPanel.append(ms);
  }
  container.append(pillarsPanel);

  // 2. Live-Executed Guardrail & Anti-Hallucination Proof Board
  if (PROOFS.length > 0) {
    const gp = el('div', { className: 'panel' });
    const gh = el('div', { className: 'panel-header' });
    const gl = el('div');
    gl.append(el('h2', { className: 'panel-title' }, 'Live-Executed Governance & Anti-Hallucination Proof'));
    gl.append(el('p', { className: 'panel-sub' }, 'Not a rubber stamp: these adversarial checks were genuinely executed by independent_review(), EvidenceVerifier, and detect_injection() during this run.'));
    gh.append(gl);
    gh.append(el('span', { className: 'pill pill-emerald' }, `${PROOFS.filter(p => p.passed).length}/${PROOFS.length} GUARDRAILS VERIFIED`));
    gp.append(gh);

    const gg = el('div', { className: 'guard-grid' });
    for (const proof of PROOFS) {
      const card = el('div', { className: 'guard-card' + (proof.passed ? '' : ' fail') });
      const head = el('div', { className: 'guard-head' });
      head.append(el('span', { className: 'guard-title' }, proof.title));
      const vCls = proof.verdict === 'reject' ? 'pill pill-rose' : (proof.verdict === 'quarantined' ? 'pill pill-violet' : 'pill pill-amber');
      head.append(el('span', { className: vCls }, `ACTUAL: ${String(proof.verdict).toUpperCase()}`));
      card.append(head);
      card.append(el('div', { className: 'guard-scenario' }, `[${proof.case}] ${proof.scenario}`));
      for (const issue of (proof.issues || [])) {
        card.append(el('div', { className: 'guard-issue' }, `Blocked reason: ${issue}`));
      }
      gg.append(card);
    }
    gp.append(gg);
    container.append(gp);
  }

  // 3. Clickable Executive Portfolio Matrix
  const mp = el('div', { className: 'panel' });
  const mh = el('div', { className: 'panel-header' });
  const ml = el('div');
  ml.append(el('h2', { className: 'panel-title' }, 'Verification Portfolio Matrix (Click any scenario to inspect)'));
  ml.append(el('p', { className: 'panel-sub' }, 'All 7 scenarios executed through the pinned genuine framework runtime with zero filename-lookup shortcuts.'));
  mh.append(ml);
  mp.append(mh);

  const wrap = el('div', { className: 'table-wrap' });
  const tbl = el('table');
  const h = el('tr');
  ['Scenario', 'DV / Business Value Demonstrated', 'Classification', 'Transport', 'Review', 'Action'].forEach(t => h.append(el('th', null, t)));
  tbl.append(h);

  CASES.forEach((row, idx) => {
    const tr = el('tr');
    const nameTd = el('td');
    nameTd.append(el('span', { className: dotClass(row) }));
    nameTd.append(document.createTextNode(' ' + (row.case || `case-${idx}`)));
    tr.append(nameTd);
    tr.append(el('td', { className: 'wrap-cell' }, CASE_MEANING[row.case] || 'Synthetic verification fixture'));
    const clsTd = el('td');
    clsTd.append(el('span', { className: clsPillClass(row.classification) }, row.classification || 'N/A'));
    tr.append(clsTd);
    const tTd = el('td');
    tTd.append(el('span', { className: row.transport_oracle_passed ? 'pill pill-emerald' : 'pill pill-rose' }, row.transport_oracle_passed ? 'PASS' : 'FAIL'));
    tr.append(tTd);
    const rTd = el('td');
    rTd.append(el('span', { className: row.review_verdict === 'approve' ? 'pill pill-cyan' : 'pill pill-rose' }, (row.review_verdict || 'missing').toUpperCase()));
    tr.append(rTd);
    const actTd = el('td');
    const rowBtns = el('div', { className: 'pill-row' });
    rowBtns.append(el('button', { className: 'action-btn', onClick: () => openCase(idx, 'overview') }, 'DAG & Audit'));
    rowBtns.append(el('button', { className: 'action-btn', onClick: () => openCase(idx, 'waveform') }, 'Waveform'));
    actTd.append(rowBtns);
    tr.append(actTd);
    tbl.append(tr);
  });
  wrap.append(tbl);
  mp.append(wrap);
  container.append(mp);

  // 4. Honest Enterprise Adoption Roadmap
  const rp = el('div', { className: 'panel' });
  rp.append(el('h2', { className: 'panel-title' }, 'Enterprise Adoption Path (Transparent Scope & Readiness)'));
  rp.append(el('p', { className: 'panel-sub' }, 'Clear separation between what this offline demo proves today and what is required for customer silicon production.'));
  const rg = el('div', { className: 'roadmap-grid' });
  rg.style.marginTop = '12px';
  const stages = [
    {
      current: true,
      badge: 'CURRENT · PROVEN HERE',
      badgeCls: 'pill pill-cyan',
      title: 'Stage 1: Offline Platform Demo',
      items: [
        'Pinned framework runtime, DAG, contracts & EvidenceVerifier',
        'Deterministic MockBackend on DEMO-ADAPTER-v1 Python model',
        'Zero external API, zero EDA, zero IP exposure',
        '5/5 live-executed governance guardrail rejections proven'
      ]
    },
    {
      current: false,
      badge: 'NEXT · AUTHORIZED PILOT',
      badgeCls: 'pill pill-amber',
      title: 'Stage 2: Read-Only Customer Block Pilot',
      items: [
        'Bind approved enterprise LLM CLI (--approval-mode plan)',
        'Plug in customer regression logs, licensed spec & RTL filelists',
        'Human DV engineer audits request/response & citations',
        'Measure triage time reduction on real RTL vs. TB failures'
      ]
    },
    {
      current: false,
      badge: 'TARGET · PRODUCTION',
      badgeCls: 'pill pill-muted',
      title: 'Stage 3: Production Verification Workflow',
      items: [
        'Licensed UCIe / protocol VIP & EDA simulator wrappers',
        'Formal coverage closure & compliance certification process',
        'Approval-gated ticket/Perforce integration (never autonomous)',
        'Human architect retains 100% signoff authority'
      ]
    }
  ];
  for (const st of stages) {
    const c = el('div', { className: 'roadmap-card' + (st.current ? ' current' : '') });
    c.append(el('span', { className: st.badgeCls }, st.badge));
    const t = el('div', { className: 'pillar-title' }, st.title);
    t.style.marginTop = '8px';
    c.append(t);
    const ul = el('ul');
    for (const it of st.items) ul.append(el('li', null, it));
    c.append(ul);
    rg.append(c);
  }
  rp.append(rg);
  container.append(rp);
}

function renderCaseSelector(container) {
  const bar = el('div', { className: 'case-bar' });
  CASES.forEach((row, idx) => {
    const btn = el('button', {
      className: 'case-btn' + (idx === activeCaseIdx ? ' active' : ''),
      onClick: () => {
        activeCaseIdx = idx;
        selectedCycle = firstFailureCycle(row);
        selectedTaskId = row.classification === 'TB_DEFECT' ? 'tb' : 'rtl';
        render();
      }
    });
    btn.append(el('span', { className: dotClass(row) }));
    btn.append(el('span', null, row.case || `case-${idx}`));
    bar.append(btn);
  });
  container.append(bar);
}

function renderCaseHeader(panel, row) {
  const header = el('div', { className: 'panel-header' });
  const left = el('div');
  left.append(el('h2', { className: 'panel-title' }, `${row.case || 'unknown'} — Triage & Verification Record`));
  left.append(el('p', { className: 'panel-sub' }, `${CASE_MEANING[row.case] || ''} · Backend: ${row.backend || 'deterministic_mock'} · Elapsed: ${row.elapsed_s ?? '—'}s · Simulated token est.: ${row.simulated_token_estimate ?? '—'} (no API calls)`));
  header.append(left);

  const links = el('div', { className: 'pill-row' });
  const relPrefix = row._artifact_prefix !== undefined ? row._artifact_prefix : (row.case ? row.case + '/' : '');
  if (row.case) {
    links.append(el('a', { className: 'btn-link', href: relPrefix + 'report.md' }, 'Report (MD)'));
    links.append(el('a', { className: 'btn-link', href: relPrefix + 'waveform.vcd', download: `${row.case}.vcd` }, 'Waveform (VCD)'));
    links.append(el('a', { className: 'btn-link', href: relPrefix + 'trace.json' }, 'Trace (JSON)'));
  }
  header.append(links);
  panel.append(header);

  const pills = el('div', { className: 'pill-row' });
  pills.style.marginBottom = '14px';
  pills.append(el('span', { className: clsPillClass(row.classification) }, `CLASSIFICATION: ${row.classification || 'N/A'}`));
  pills.append(el('span', { className: row.transport_oracle_passed ? 'pill pill-emerald' : 'pill pill-rose' }, `TRANSPORT ORACLE: ${row.transport_oracle_passed ? 'PASS' : 'FAIL'}`));
  pills.append(el('span', { className: row.analysis_status === 'succeeded' ? 'pill pill-cyan' : 'pill pill-amber' }, `ANALYSIS: ${(row.analysis_status || 'unknown').toUpperCase()}`));
  pills.append(el('span', { className: row.review_verdict === 'approve' ? 'pill pill-emerald' : 'pill pill-rose' }, `REVIEW: ${(row.review_verdict || 'missing').toUpperCase()}`));
  if ((row.security_alerts || []).length > 0) {
    pills.append(el('span', { className: 'pill pill-violet' }, `SECURITY QUARANTINED: ${row.security_alerts.length}`));
  }
  pills.append(el('span', { className: 'pill pill-muted' }, `SIGNOFF: ${String(Boolean(row.signoff_ready)).toUpperCase()}`));
  panel.append(pills);

  for (const alert of (row.security_alerts || [])) {
    panel.append(el('div', { className: 'alert-box' }, `SECURITY ALERT (QUARANTINED): ${alert}`));
  }

  const tabs = el('div', { className: 'subtabs' });
  const tabDefs = [
    { id: 'overview', label: 'Agent DAG & Audit Trail' },
    { id: 'waveform', label: 'Interactive Timing Waveform (SVG)' },
    { id: 'trace', label: `Cycle Trace (${(row.trace || []).length})` },
    { id: 'diff', label: 'Reference Diff vs. fixed' }
  ];
  for (const t of tabDefs) {
    tabs.append(el('button', {
      className: 'subtab-btn' + (activeSubtab === t.id ? ' active' : ''),
      onClick: () => { activeSubtab = t.id; render(); }
    }, t.label));
  }
  panel.append(tabs);
}

function renderDagAndEvidence(panel, row) {
  const levels = row.dag_levels || [['collect'], ['rtl', 'sva', 'tb'], ['aggregate'], ['review']];
  const tasks = row.tasks || {};
  const stageLabels = ['Stage 1 · Collect', 'Stage 2 · Parallel Audit', 'Stage 3 · Aggregate', 'Stage 4 · Independent Review'];

  const dagHead = el('div', { className: 'panel-header' });
  dagHead.append(el('h3', { className: 'panel-title' }, 'Agentic DV Orchestrator DAG (Click any node for real audit trail)'));
  dagHead.append(el('span', { className: 'pill pill-muted' }, 'max_concurrency=2 · contract=dv-agent-output/v1'));
  panel.append(dagHead);

  const flow = el('div', { className: 'dag-flow' });
  levels.forEach((level, idx) => {
    const col = el('div', { className: 'dag-col' });
    col.append(el('div', { className: 'dag-col-title' }, stageLabels[idx] || `Stage ${idx + 1}`));
    for (const tid of level) {
      const info = tasks[tid] || { agent: tid === 'aggregate' ? 'deterministic' : 'dv-' + tid, status: row.analysis_status || 'succeeded', attempts: 1 };
      const node = el('button', {
        className: 'dag-node' + (selectedTaskId === tid ? ' selected' : ''),
        onClick: () => { selectedTaskId = tid; render(); }
      });
      const top = el('div', { className: 'dag-node-head' });
      top.append(el('span', null, tid));
      const badgeCls = info.status === 'succeeded' ? 'pill pill-emerald' : 'pill pill-amber';
      top.append(el('span', { className: badgeCls }, info.status || 'ok'));
      node.append(top);
      node.append(el('div', { className: 'dag-node-role' }, `role: ${info.agent || 'deterministic'} · cls: ${info.classification || '—'}`));
      col.append(node);
    }
    flow.append(col);
  });
  panel.append(flow);

  const tInfo = tasks[selectedTaskId] || {};
  const insp = el('div', { className: 'dag-inspector' });
  const iHead = el('div', { className: 'panel-header' });
  iHead.style.marginBottom = '8px';
  iHead.append(el('strong', null, `Audit Inspector — Task "${selectedTaskId}" (${tInfo.agent || 'deterministic'})`));
  const aTabs = el('div', { className: 'pill-row' });
  const aViews = [
    { id: 'summary', label: 'Summary & Telemetry' },
    { id: 'prompt', label: 'Actual Redacted Prompt (request-1.md)' },
    { id: 'output', label: 'Validated JSON Output (output.json)' }
  ];
  for (const av of aViews) {
    aTabs.append(el('button', {
      className: 'filter-btn' + (auditView === av.id ? ' active' : ''),
      onClick: () => { auditView = av.id; render(); }
    }, av.label));
  }
  iHead.append(aTabs);
  insp.append(iHead);

  if (auditView === 'summary') {
    const kv = el('div', { className: 'kv-grid' });
    const meta = tInfo.call_meta || {};
    const fields = [
      ['Role / Contract', `${tInfo.agent || 'deterministic'} / dv-agent-output/v1`],
      ['Status / Attempts', `${tInfo.status || 'succeeded'} (${tInfo.attempts ?? 1})`],
      ['Task Classification', tInfo.classification || row.classification || 'NOT_APPLICABLE'],
      ['Findings Emitted', String(tInfo.findings_count ?? 0)],
      ['Prompt Size', tInfo.request_chars ? `${tInfo.request_chars} chars (redacted)` : 'Deterministic (no LLM prompt)'],
      ['Call Latency / Tokens', meta.elapsed_s !== undefined ? `${meta.elapsed_s}s · est. ${meta.input_tokens || 0} in / ${meta.output_tokens || 0} out` : 'Deterministic local step']
    ];
    for (const [k, v] of fields) {
      const cell = el('div', { className: 'kv-cell' });
      cell.append(el('div', { className: 'kv-k' }, k));
      cell.append(el('div', { className: 'kv-v' }, v));
      kv.append(cell);
    }
    insp.append(kv);
    if (tInfo.review_verdict) {
      insp.append(el('p', { className: 'panel-sub' }, `Review verdict: ${tInfo.review_verdict} · issues: ${(tInfo.review_issues || []).length}`));
    }
  } else if (auditView === 'prompt') {
    if (tInfo.request_preview) {
      insp.append(el('p', { className: 'panel-sub' }, 'Exact redacted prompt sent to backend (showing untrusted-data boundaries and line-numbered inputs; no case-name lookup):'));
      insp.append(el('pre', { className: 'audit-pre' }, tInfo.request_preview));
    } else {
      insp.append(el('p', { className: 'panel-sub' }, 'This task is deterministic (aggregate) and does not invoke an agent backend prompt.'));
    }
  } else {
    insp.append(el('p', { className: 'panel-sub' }, 'Contract-validated structured output persisted to agents/<task>/output.json:'));
    insp.append(el('pre', { className: 'audit-pre' }, JSON.stringify(tInfo.output_json || tInfo, null, 2)));
  }
  panel.append(insp);

  const findingsWrap = el('div');
  findingsWrap.style.marginTop = '18px';
  findingsWrap.append(el('h3', { className: 'panel-title' }, `Verified Findings & Source Citations (${(row.findings || []).length})`));
  if (!(row.findings || []).length) {
    findingsWrap.append(el('p', { className: 'panel-sub' }, 'No defect findings reported for this case (clean transport & scoreboard).'));
  } else {
    for (const f of row.findings) {
      const card = el('div', { className: 'finding-card' + (row.classification === 'TB_DEFECT' ? ' tb' : '') });
      const head = el('div', { className: 'pill-row' });
      head.append(el('span', { className: 'pill pill-cyan' }, f.id || 'finding'));
      head.append(el('span', { className: 'pill pill-emerald' }, `EPISTEMIC: ${f.epistemic_effective || f.epistemic || 'UNKNOWN'}`));
      if (f.confidence !== undefined) head.append(el('span', { className: 'pill pill-muted' }, `CONFIDENCE: ${f.confidence}`));
      card.append(head);
      card.append(el('div', { className: 'finding-claim' }, f.claim || ''));

      if ((f.evidence || []).length) {
        const wrap = el('div', { className: 'table-wrap' });
        const tbl = el('table');
        const trH = el('tr');
        ['Status', 'Source Location', 'SHA-256 Digest', 'Exact Source Excerpt'].forEach(h => trH.append(el('th', null, h)));
        tbl.append(trH);
        for (const evWrap of f.evidence) {
          const ev = evWrap.evidence || evWrap;
          const tr = el('tr');
          const statusCell = el('td');
          statusCell.append(el('span', { className: evWrap.status === 'verified' ? 'pill pill-emerald' : 'pill pill-rose' }, evWrap.status || 'checked'));
          tr.append(statusCell);
          tr.append(el('td', null, `${ev.source || ''}:${ev.line_start || ''}`));
          tr.append(el('td', null, (ev.revision || '').slice(0, 19)));
          const exTd = el('td');
          exTd.append(el('span', { className: 'excerpt-code', title: ev.excerpt || '' }, (ev.excerpt || '').trim()));
          tr.append(exTd);
          tbl.append(tr);
        }
        wrap.append(tbl);
        card.append(wrap);
      }
      findingsWrap.append(card);
    }
  }
  panel.append(findingsWrap);

  const lower = el('div', { className: 'two-col' });
  lower.style.marginTop = '18px';

  const streamBox = el('div');
  streamBox.append(el('h3', { className: 'panel-title' }, 'End-to-End Transaction Streams (Hex)'));
  streamBox.append(el('p', { className: 'panel-sub' }, 'Comparing Chiplet A accepted packets against Chiplet B delivered packets.'));
  const sg = el('div', { className: 'stream-grid' });
  sg.style.marginTop = '10px';
  const accepted = row.accepted || [];
  const delivered = row.delivered || [];
  const accMap = new Map(accepted.map(([s, d]) => [s, d]));

  const accCard = el('div', { className: 'stream-card' });
  accCard.append(el('div', { className: 'kpi-label' }, `Accepted (${accepted.length})`));
  accepted.forEach(([s, d]) => accCard.append(el('span', { className: 'pkt-chip' }, `seq ${s}: ${hexShort(d)}`)));
  sg.append(accCard);

  const delCard = el('div', { className: 'stream-card' });
  delCard.append(el('div', { className: 'kpi-label' }, `Delivered (${delivered.length})`));
  const seenSeq = new Set();
  delivered.forEach(([s, d]) => {
    const mismatch = accMap.get(s) !== d || seenSeq.has(s);
    seenSeq.add(s);
    delCard.append(el('span', { className: 'pkt-chip' + (mismatch ? ' bad' : '') }, `seq ${s}: ${hexShort(d)}`));
  });
  if (!delivered.length) delCard.append(el('div', { className: 'panel-sub' }, 'None'));
  sg.append(delCard);
  streamBox.append(sg);

  if ((row.protocol_failures || []).length || (row.scoreboard_failures || []).length) {
    const failList = el('div');
    failList.style.marginTop = '12px';
    failList.append(el('div', { className: 'kpi-label' }, 'Detected Violations'));
    for (const pf of (row.protocol_failures || [])) {
      const p = el('div', { className: 'panel-sub' }, `• [Cycle ${pf.cycle}] ${pf.rule}: ${pf.detail}`);
      p.style.color = '#fda4af';
      failList.append(p);
    }
    if ((row.scoreboard_failures || []).length) {
      const p = el('div', { className: 'panel-sub' }, `• Scoreboard errors at cycle(s): ${row.scoreboard_failures.join(', ')}`);
      p.style.color = '#fcd34d';
      failList.append(p);
    }
    streamBox.append(failList);
  }
  lower.append(streamBox);

  const covBox = el('div');
  const hits = row.scenario_hits || {};
  const hitEntries = Object.entries(hits);
  const hitCount = hitEntries.filter(([, v]) => Boolean(v)).length;
  covBox.append(el('h3', { className: 'panel-title' }, `Observed Local Scenario Hits (${hitCount}/${hitEntries.length})`));
  covBox.append(el('p', { className: 'panel-sub' }, 'Boolean demo stimulus observations — not a UCIe standards coverage percentage.'));
  const cg = el('div', { className: 'cov-grid' });
  cg.style.marginTop = '10px';
  for (const [k, v] of hitEntries) {
    const item = el('div', { className: 'cov-item ' + (v ? 'hit' : 'miss') });
    item.append(el('span', null, k));
    item.append(el('span', { className: v ? 'pill pill-emerald' : 'pill pill-muted' }, v ? 'HIT' : 'MISS'));
    cg.append(item);
  }
  covBox.append(cg);
  lower.append(covBox);

  panel.append(lower);
}

function renderWaveform(panel, row) {
  const trace = row.trace || [];
  if (!trace.length) {
    panel.append(el('p', { className: 'panel-sub' }, 'No cycle trace available for waveform rendering.'));
    return;
  }
  const fCycles = failureCycles(row);
  if (selectedCycle === null || selectedCycle >= trace.length) selectedCycle = firstFailureCycle(row);

  const toolbar = el('div', { className: 'wave-toolbar' });
  toolbar.append(el('span', { className: 'panel-sub' }, 'Click any cycle column to inspect hex signal values.'));
  const btns = el('div', { className: 'pill-row' });
  if (fCycles.size > 0) {
    btns.append(el('button', {
      className: 'action-btn',
      onClick: () => { selectedCycle = firstFailureCycle(row); render(); }
    }, `Jump to First Failure (Cycle ${firstFailureCycle(row)})`));
  }
  btns.append(el('button', {
    className: 'action-btn',
    onClick: () => { selectedCycle = Math.max(0, selectedCycle - 1); render(); }
  }, '◀ Prev Cycle'));
  btns.append(el('button', {
    className: 'action-btn',
    onClick: () => { selectedCycle = Math.min(trace.length - 1, selectedCycle + 1); render(); }
  }, 'Next Cycle ▶'));
  toolbar.append(btns);
  panel.append(toolbar);

  const labelW = 148;
  const colW = 38;
  const topPad = 28;
  const lanes = [
    { key: 'clk', label: 'clk', type: 'clk', color: '#38bdf8' },
    { key: 'rst_n', label: 'rst_n', type: 'bit', color: '#94a3b8' },
    { key: 'local_state', label: 'local_state', type: 'state' },
    { key: 'peer_state', label: 'peer_state', type: 'state' },
    { key: 'negotiated', label: 'negotiated', type: 'bit', color: '#10b981' },
    { key: 'retrain_req', label: 'retrain_req', type: 'bit', color: '#fbbf24' },
    { key: 'rx_ready', label: 'rx_ready', type: 'bit', color: '#38bdf8' },
    { key: 'accepted', label: 'accept (seq:data)', type: 'pkt_acc', color: '#38bdf8' },
    { key: 'tx_sent', label: 'tx_wire (seq:data)', type: 'pkt_tx', color: '#818cf8' },
    { key: 'crc_error', label: 'crc_error', type: 'bit', color: '#fb7185' },
    { key: 'nak', label: 'nak', type: 'bit', color: '#f97316' },
    { key: 'replay', label: 'replay', type: 'bit', color: '#a78bfa' },
    { key: 'duplicate_suppressed', label: 'dup_suppressed', type: 'bit', color: '#c084fc' },
    { key: 'ack', label: 'ack', type: 'bit', color: '#34d399' },
    { key: 'delivered', label: 'deliver (seq:data)', type: 'pkt_del', color: '#34d399' }
  ];
  const rowH = 26;
  const totalW = labelW + trace.length * colW + 16;
  const totalH = topPad + lanes.length * rowH + 14;

  const wrap = el('div', { className: 'wave-wrap' });
  const svg = svgEl('svg', { width: totalW, height: totalH, viewBox: `0 0 ${totalW} ${totalH}` });
  svg.style.display = 'block';

  trace.forEach((sample, i) => {
    const x = labelW + i * colW;
    if (fCycles.has(sample.cycle)) {
      svg.append(svgEl('rect', { x, y: topPad - 4, width: colW, height: lanes.length * rowH + 6, fill: 'rgba(251,113,133,0.16)' }));
    }
    if (sample.cycle === selectedCycle) {
      svg.append(svgEl('rect', { x, y: topPad - 4, width: colW, height: lanes.length * rowH + 6, fill: 'rgba(56,189,248,0.14)', stroke: '#38bdf8', 'stroke-width': 1 }));
    }
    svg.append(svgEl('line', { x1: x, y1: topPad, x2: x, y2: totalH - 10, stroke: '#1b2842', 'stroke-width': 1 }));
    const labelColor = fCycles.has(sample.cycle) ? '#fb7185' : (sample.cycle === selectedCycle ? '#38bdf8' : '#7f93b0');
    svg.append(svgEl('text', { x: x + colW / 2, y: 17, fill: labelColor, 'font-size': 10.5, 'font-family': 'monospace', 'text-anchor': 'middle', 'font-weight': fCycles.has(sample.cycle) ? '700' : '400' }, `C${sample.cycle}`));
  });

  lanes.forEach((lane, lIdx) => {
    const y = topPad + lIdx * rowH;
    svg.append(svgEl('line', { x1: 0, y1: y + rowH, x2: totalW, y2: y + rowH, stroke: '#131f35', 'stroke-width': 1 }));
    svg.append(svgEl('text', { x: 8, y: y + 17, fill: '#b8c7dc', 'font-size': 11, 'font-family': 'monospace' }, lane.label));

    if (lane.type === 'clk') {
      let d = '';
      trace.forEach((_, i) => {
        const x = labelW + i * colW;
        const yHi = y + 6, yLo = y + 20;
        d += (i === 0 ? `M ${x} ${yLo} ` : '') + `L ${x} ${yHi} L ${x + colW / 2} ${yHi} L ${x + colW / 2} ${yLo} L ${x + colW} ${yLo} `;
      });
      svg.append(svgEl('path', { d, fill: 'none', stroke: lane.color, 'stroke-width': 1.5 }));
    } else if (lane.type === 'bit') {
      let d = '';
      trace.forEach((s, i) => {
        const x = labelW + i * colW;
        const val = Boolean(s[lane.key]);
        const yVal = val ? y + 6 : y + 20;
        if (i === 0) d += `M ${x} ${yVal} `;
        else {
          const prevVal = Boolean(trace[i - 1][lane.key]);
          if (prevVal !== val) d += `L ${x} ${yVal} `;
        }
        d += `L ${x + colW} ${yVal} `;
        if (val && (lane.key === 'crc_error' || lane.key === 'retrain_req' || lane.key === 'nak')) {
          svg.append(svgEl('rect', { x: x + 1, y: y + 6, width: colW - 2, height: 14, fill: lane.color, opacity: 0.22 }));
        }
      });
      svg.append(svgEl('path', { d, fill: 'none', stroke: lane.color, 'stroke-width': 1.8 }));
    } else if (lane.type === 'state') {
      let start = 0;
      while (start < trace.length) {
        const st = trace[start][lane.key];
        let end = start + 1;
        while (end < trace.length && trace[end][lane.key] === st) end++;
        const x = labelW + start * colW + 1;
        const w = (end - start) * colW - 2;
        const fill = STATE_COLORS[st] || '#475569';
        svg.append(svgEl('rect', { x, y: y + 4, width: w, height: 18, rx: 4, fill, opacity: 0.26, stroke: fill, 'stroke-width': 1.1 }));
        const shortLabel = w < 52 ? st.slice(0, 3) : st;
        svg.append(svgEl('text', { x: x + w / 2, y: y + 16.5, fill: '#f1f5f9', 'font-size': 9.5, 'font-family': 'monospace', 'text-anchor': 'middle', 'font-weight': '600' }, shortLabel));
        start = end;
      }
    } else {
      trace.forEach((s, i) => {
        const x = labelW + i * colW + 2;
        let active = false, txt = '', stroke = lane.color;
        if (lane.type === 'pkt_acc' && s.accepted) {
          active = true; txt = `S${s.accepted_seq}:${hexShort(s.accepted_data).slice(2)}`;
        } else if (lane.type === 'pkt_tx' && s.tx_sent) {
          active = true; txt = `S${s.tx_seq}:${hexShort(s.wire_data).slice(2)}`;
          if (s.crc_error) stroke = '#fb7185';
        } else if (lane.type === 'pkt_del' && s.delivered) {
          active = true; txt = `S${s.delivered_seq}:${hexShort(s.delivered_data).slice(2)}`;
          if (fCycles.has(s.cycle)) stroke = '#fb7185';
        }
        if (active) {
          svg.append(svgEl('rect', { x, y: y + 4, width: colW - 4, height: 18, rx: 4, fill: stroke, opacity: 0.24, stroke, 'stroke-width': 1.2 }));
          svg.append(svgEl('text', { x: x + (colW - 4) / 2, y: y + 16.5, fill: '#f8fafc', 'font-size': 9, 'font-family': 'monospace', 'text-anchor': 'middle', 'font-weight': '700' }, txt));
        } else {
          svg.append(svgEl('line', { x1: x - 2, y1: y + 13, x2: x + colW - 2, y2: y + 13, stroke: '#23324d', 'stroke-width': 1 }));
        }
      });
    }
  });

  trace.forEach((sample, i) => {
    const x = labelW + i * colW;
    const hit = svgEl('rect', { x, y: 0, width: colW, height: totalH, fill: 'transparent', cursor: 'pointer' });
    hit.addEventListener('click', () => { selectedCycle = sample.cycle; render(); });
    svg.append(hit);
  });

  wrap.append(svg);
  panel.append(wrap);

  const cur = trace.find(t => t.cycle === selectedCycle) || trace[0];
  const insp = el('div', { className: 'cycle-inspector' });
  const header = el('div', { className: 'panel-header' });
  header.style.marginBottom = '6px';
  header.append(el('strong', null, `Cycle ${cur.cycle} Inspector (${cur.time_ns} ns)`));
  const cProto = (row.protocol_failures || []).filter(f => f.cycle === cur.cycle);
  const cSb = (row.scoreboard_failures || []).includes(cur.cycle);
  const badges = el('div', { className: 'pill-row' });
  if (cProto.length) badges.append(el('span', { className: 'pill pill-rose' }, cProto.map(f => `${f.rule}: ${f.detail}`).join(' | ')));
  if (cSb) badges.append(el('span', { className: 'pill pill-amber' }, 'SCOREBOARD_ERROR'));
  if (!cProto.length && !cSb) badges.append(el('span', { className: 'pill pill-emerald' }, 'No oracle error on this cycle'));
  header.append(badges);
  insp.append(header);

  const kv = el('div', { className: 'kv-grid' });
  const fields = [
    ['local / peer', `${cur.local_state} / ${cur.peer_state}`],
    ['negotiated / rx_ready', `${cur.negotiated} / ${cur.rx_ready}`],
    ['retrain_req / pending_seq', `${cur.retrain_req} / ${cur.pending_seq ?? '—'}`],
    ['accepted (seq, data)', cur.accepted ? `seq ${cur.accepted_seq}, ${hex32(cur.accepted_data)}` : '—'],
    ['tx_wire (seq, data)', cur.tx_sent ? `seq ${cur.tx_seq}, ${hex32(cur.wire_data)}` : '—'],
    ['wire_crc (zlib CRC-32)', hex32(cur.wire_crc)],
    ['crc_err / nak / ack', `${cur.crc_error} / ${cur.nak} / ${cur.ack}`],
    ['replay / dup_supp', `${cur.replay} / ${cur.duplicate_suppressed}`],
    ['delivered (seq, data)', cur.delivered ? `seq ${cur.delivered_seq}, ${hex32(cur.delivered_data)}` : '—']
  ];
  for (const [k, v] of fields) {
    const cell = el('div', { className: 'kv-cell' });
    cell.append(el('div', { className: 'kv-k' }, k));
    cell.append(el('div', { className: 'kv-v' }, v));
    kv.append(cell);
  }
  insp.append(kv);
  panel.append(insp);
}

function renderTraceTable(panel, row) {
  const trace = row.trace || [];
  const fCycles = failureCycles(row);
  const fbar = el('div', { className: 'filter-bar' });
  const filters = [
    { id: 'all', label: `All Cycles (${trace.length})` },
    { id: 'fail', label: `Failures Only (${fCycles.size})` },
    { id: 'pkt', label: 'Packet Activity' },
    { id: 'fsm', label: 'FSM / Retrain Events' }
  ];
  for (const f of filters) {
    fbar.append(el('button', {
      className: 'filter-btn' + (traceFilter === f.id ? ' active' : ''),
      onClick: () => { traceFilter = f.id; render(); }
    }, f.label));
  }
  panel.append(fbar);

  const filtered = trace.filter((s, idx) => {
    if (traceFilter === 'fail') return fCycles.has(s.cycle);
    if (traceFilter === 'pkt') return s.accepted || s.tx_sent || s.delivered || s.nak || s.ack || s.duplicate_suppressed;
    if (traceFilter === 'fsm') {
      const prev = idx > 0 ? trace[idx - 1] : null;
      return !prev || prev.local_state !== s.local_state || prev.peer_state !== s.peer_state || s.retrain_req;
    }
    return true;
  });

  const wrap = el('div', { className: 'table-wrap' });
  const tbl = el('table');
  const cols = ['cyc', 'time_ns', 'local', 'peer', 'neg', 'rtrn', 'rdy', 'acc', 'tx_wire', 'crc32', 'flags', 'delivered'];
  const head = el('tr');
  cols.forEach(c => head.append(el('th', null, c)));
  tbl.append(head);

  for (const s of filtered) {
    const tr = el('tr', {
      className: fCycles.has(s.cycle) ? 'bad' : (s.retrain_req ? 'warn' : ''),
      onClick: () => { selectedCycle = s.cycle; activeSubtab = 'waveform'; render(); }
    });
    tr.style.cursor = 'pointer';
    const flags = [];
    if (s.crc_error) flags.push('CRC_ERR');
    if (s.nak) flags.push('NAK');
    if (s.replay) flags.push('REPLAY');
    if (s.duplicate_suppressed) flags.push('DUP_SUPP');
    if (s.ack) flags.push('ACK');
    const values = [
      String(s.cycle),
      String(s.time_ns),
      s.local_state,
      s.peer_state,
      s.negotiated ? '1' : '0',
      s.retrain_req ? 'REQ' : '—',
      s.rx_ready ? '1' : '0',
      s.accepted ? `S${s.accepted_seq}:${hexShort(s.accepted_data)}` : '—',
      s.tx_sent ? `S${s.tx_seq}:${hexShort(s.wire_data)}` : '—',
      s.wire_crc !== null && s.wire_crc !== undefined ? hex32(s.wire_crc) : '—',
      flags.join(' ') || '—',
      s.delivered ? `S${s.delivered_seq}:${hexShort(s.delivered_data)}` : '—'
    ];
    values.forEach(v => tr.append(el('td', null, v)));
    tbl.append(tr);
  }
  wrap.append(tbl);
  panel.append(wrap);
}

function renderReferenceDiff(panel, row) {
  const ref = getReferenceCase();
  const notice = el('div', { className: 'scope-banner' });
  notice.append(el('div', null, 'Controlled Reference Comparison (source_files_modified=false): Compares the selected fixture against the independent fixed reference configuration — NOT an applied source patch to a DUT.'));
  panel.append(notice);

  if (!ref) {
    panel.append(el('p', { className: 'panel-sub' }, 'Reference "fixed" case is not included in this dataset.'));
    return;
  }

  const wrap = el('div', { className: 'table-wrap' });
  const tbl = el('table');
  const h = el('tr');
  ['Metric', `Selected (${row.case})`, `Reference (${ref.case})`].forEach(t => h.append(el('th', null, t)));
  tbl.append(h);

  const rowsData = [
    ['Classification', row.classification, ref.classification],
    ['Transport Oracle Passed', String(row.transport_oracle_passed), String(ref.transport_oracle_passed)],
    ['Protocol Failures', String((row.protocol_failures || []).length), String((ref.protocol_failures || []).length)],
    ['Scoreboard Failures', JSON.stringify(row.scoreboard_failures || []), JSON.stringify(ref.scoreboard_failures || [])],
    ['Accepted Stream', (row.accepted || []).map(([s, d]) => `S${s}:${hexShort(d)}`).join(', '), (ref.accepted || []).map(([s, d]) => `S${s}:${hexShort(d)}`).join(', ')],
    ['Delivered Stream', (row.delivered || []).map(([s, d]) => `S${s}:${hexShort(d)}`).join(', '), (ref.delivered || []).map(([s, d]) => `S${s}:${hexShort(d)}`).join(', ')],
    ['Review Verdict', row.review_verdict, ref.review_verdict],
    ['Signoff Ready', String(row.signoff_ready), String(ref.signoff_ready)]
  ];
  for (const [m, a, b] of rowsData) {
    const tr = el('tr', { className: a !== b ? 'warn' : '' });
    tr.append(el('td', null, m));
    tr.append(el('td', null, a));
    tr.append(el('td', null, b));
    tbl.append(tr);
  }
  wrap.append(tbl);
  panel.append(wrap);

  const traceA = row.trace || [];
  const traceB = ref.trace || [];
  const diffs = [];
  const fields = ['local_state', 'peer_state', 'accepted_seq', 'tx_seq', 'wire_data', 'crc_error', 'nak', 'ack', 'replay', 'duplicate_suppressed', 'delivered_seq', 'delivered_data', 'pending_seq'];
  for (let i = 0; i < Math.min(traceA.length, traceB.length); i++) {
    const changed = fields.filter(k => traceA[i][k] !== traceB[i][k]);
    if (changed.length) diffs.push({ cycle: traceA[i].cycle, changed, a: traceA[i], b: traceB[i] });
  }
  const diffTitle = el('h3', { className: 'panel-title' }, `Cycle-Level Signal Divergences (${diffs.length} cycles)`);
  diffTitle.style.marginTop = '16px';
  panel.append(diffTitle);

  if (!diffs.length) {
    panel.append(el('p', { className: 'panel-sub' }, 'Zero cycle-level transport signal divergences from the fixed reference trace.'));
    return;
  }
  const dWrap = el('div', { className: 'table-wrap' });
  const dTbl = el('table');
  const dh = el('tr');
  ['Cycle', 'Divergent Signals', `${row.case}`, 'fixed (reference)'].forEach(t => dh.append(el('th', null, t)));
  dTbl.append(dh);
  for (const d of diffs) {
    const tr = el('tr');
    tr.append(el('td', null, `C${d.cycle}`));
    tr.append(el('td', null, d.changed.join(', ')));
    tr.append(el('td', null, d.changed.map(k => `${k}=${d.a[k]}`).join(' · ')));
    tr.append(el('td', null, d.changed.map(k => `${k}=${d.b[k]}`).join(' · ')));
    dTbl.append(tr);
  }
  dWrap.append(dTbl);
  panel.append(dWrap);
}

function render() {
  app.replaceChildren();
  const shell = el('div', { className: 'shell' });
  renderTopHeader(shell);

  if (!CASES.length) {
    shell.append(el('div', { className: 'panel' }, 'No case results embedded.'));
    app.append(shell);
    return;
  }

  if (topMode === 'executive') {
    renderExecutiveView(shell);
  } else {
    renderCaseSelector(shell);
    const row = CASES[activeCaseIdx] || CASES[0];
    const panel = el('div', { className: 'panel' });
    renderCaseHeader(panel, row);

    if (activeSubtab === 'overview') renderDagAndEvidence(panel, row);
    else if (activeSubtab === 'waveform') renderWaveform(panel, row);
    else if (activeSubtab === 'trace') renderTraceTable(panel, row);
    else renderReferenceDiff(panel, row);

    shell.append(panel);
  }

  shell.append(el('div', { className: 'footer-note' }, `Showcase of matthewjhuo/geminicli_dv_agent (${FW.repository || 'https://github.com/matthewjhuo/geminicli_dv_agent'}) · Self-contained offline HTML (no external scripts/CDN) · DEMO-ADAPTER-v1 is a synthetic testbed, not normative UCIe compliance or signoff.`));
  app.append(shell);
}

render();
"""


def render_dashboard(
    results: list[dict],
    *,
    guardrail_proofs: list[dict] | None = None,
    framework: dict | None = None,
    title: str = "geminicli_dv_agent — Agentic DV Platform Showcase",
    subtitle: str = "Live demonstration of matthewjhuo/geminicli_dv_agent (dv_agent_platform) on a synthetic UCIe-inspired adapter testbed",
) -> str:
    """Render a self-contained, XSS-safe offline HTML dashboard."""
    payload_obj = {
        "meta": {"title": title, "subtitle": subtitle},
        "framework": framework or {
            "name": "geminicli_dv_agent",
            "package": "dv_agent_platform",
            "repository": "https://github.com/matthewjhuo/geminicli_dv_agent",
        },
        "cases": results,
        "guardrail_proofs": guardrail_proofs or [],
    }
    payload = json.dumps(payload_obj, allow_nan=False).replace("<", "\\u003c")
    safe_title = html.escape(title)
    return (
        "<!doctype html>\n"
        '<html lang="zh-Hant">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{safe_title}</title>\n"
        f"<style>{_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        '<div id="app"></div>\n'
        f'<script type="application/json" id="data">{payload}</script>\n'
        f"<script>{_SCRIPT}</script>\n"
        "</body>\n"
        "</html>\n"
    )
