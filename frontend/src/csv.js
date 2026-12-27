'use strict';

const BOM = '\uFEFF';
const EOL = '\r\n';
const FORMULA = /^\s*[=+\-@]/;
const NEEDS_QUOTE = /[",\r\n]/;

function escapeField(s) {
  if (NEEDS_QUOTE.test(s) || /^\s/.test(s) || /\s$/.test(s)) {
    return '"' + s.replace(/"/g, '""') + '"';
  }
  return s;
}

function toCell(value) {
  if (value === null || value === undefined) return '';
  if (typeof value === 'number') return Number.isFinite(value) ? String(value) : '';
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  let s = String(value);
  if (FORMULA.test(s)) s = "'" + s;
  return escapeField(s);
}

function toCsv(columns, rows) {
  const cols = Array.isArray(columns) ? columns : [];
  const list = Array.isArray(rows) ? rows : [];
  const lines = [cols.map(function (c) {
    const label = c && c.label != null ? String(c.label) : (c && c.key != null ? String(c.key) : '');
    return toCell(label);
  }).join(',')];
  for (const row of list) {
    lines.push(cols.map(function (c) {
      return toCell(row == null || !c ? undefined : row[c.key]);
    }).join(','));
  }
  return BOM + lines.join(EOL) + EOL;
}

function downloadCsv(filename, columns, rows) {
  const csv = toCsv(columns, rows);
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename || 'download.csv';
  a.style.display = 'none';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(function () { URL.revokeObjectURL(url); }, 0);
}

export { toCsv, downloadCsv };
