/*
 * Dependency graph for plan-story and review-issue pages.
 * Taken from the monitoring-coverage project map (Dec 2026), made generic.
 *
 * Paste this file into the page's <script> (artifacts load scripts only from
 * allowed CDNs, so inline it), then:
 *
 *   var g = renderGraph({
 *     key: 'overview',                       // unique per graph on the page
 *     label: 'Story dependency graph',       // aria-label
 *     nodeWidth: 230,                        // optional, default 240
 *     nodes: [{ id, kind, title, meta, href, changed, done, group }],
 *     edges: [{ from, to, proposed }]        // arrow from `from` to `to`
 *   });
 *   el.innerHTML = g.html;                   // g.cycles lists ids where a cycle was cut
 *
 * kind: 'story' | 'root' | 'sub' | 'proposed' (not in Linear yet, dashed)
 *       | 'outside' (outside the page's scope, dashed and faded)
 * href: '#vel-123' to open a tab, or a Linear URL. Omit for no link.
 * group: optional CSS colour for a stripe on the left (e.g. a milestone).
 * Rows follow the edges: a node sits one row below the lowest node it waits
 * for. A cycle is broken where it is found and reported in result.cycles.
 *
 * Theme tokens it reads: --card, --panel (falls back to --card), --text,
 * --text-2, --border-2, --accent. Add GRAPH_CSS to the page's <style>.
 */
var GRAPH_CSS =
  '.graph{overflow-x:auto;-webkit-overflow-scrolling:touch}' +
  '.graph svg{display:block;height:auto;width:100%}' +
  '.graph text{fill:var(--text);font:15px/1.3 var(--body,inherit)}' +
  '.graph text.g-id{font-weight:600;font-size:14px}' +
  '.graph text.g-meta{fill:var(--text-2);font-size:14px}' +
  '.graph a:focus-visible rect{stroke:var(--accent);stroke-width:2.5}';

function renderGraph(opts) {
  var NW = opts.nodeWidth || 240, GX = 16, GY = 44, PAD = 8, LH = 18, TOP = 30;
  var nodes = opts.nodes, edges = opts.edges, key = opts.key;
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function wrap(text, max) {
    var words = String(text || '').split(/\s+/), lines = [], line = '';
    words.forEach(function (w) {
      if ((line + ' ' + w).trim().length > max && line) { lines.push(line); line = w; }
      else line = (line + ' ' + w).trim();
    });
    if (line) lines.push(line);
    return lines;
  }

  var byId = {}, parents = {}, cycles = [];
  nodes.forEach(function (n) { byId[n.id] = n; parents[n.id] = []; });
  edges.forEach(function (e) { if (byId[e.from] && byId[e.to]) parents[e.to].push(e.from); });

  // Row = longest chain of blockers above the node; break cycles where found.
  var row = {}, visiting = {};
  function depth(id) {
    if (row[id] != null) return row[id];
    if (visiting[id]) { cycles.push(id); return 0; }
    visiting[id] = true;
    var p = parents[id];
    var d = p.length ? 1 + Math.max.apply(null, p.map(depth)) : 0;
    visiting[id] = false;
    row[id] = d;
    return d;
  }

  var rows = [];
  nodes.forEach(function (n) {
    n._t = wrap(n.title, Math.floor((NW - 26) / 7.6));
    n._m = wrap(n.meta, Math.floor((NW - 26) / 7));
    var d = depth(n.id);
    (rows[d] = rows[d] || []).push(n);
  });
  rows = rows.filter(Boolean);

  var maxPer = Math.max.apply(null, rows.map(function (r) { return r.length; }));
  var W = Math.max(opts.width || 640, maxPer * (NW + GX) - GX + PAD * 2);
  var pos = {}, y = PAD;
  rows.forEach(function (r) {
    var h = TOP + 14 + Math.max.apply(null, r.map(function (n) {
      return n._t.length * LH + n._m.length * 16;
    }));
    var total = r.length * NW + (r.length - 1) * GX, x0 = (W - total) / 2;
    r.forEach(function (n, i) { pos[n.id] = { x: x0 + i * (NW + GX), y: y, h: h }; });
    y += h + GY;
  });
  var H = y - GY + PAD;

  var KIND = { story: 'Story', root: 'Root', sub: 'Sub-issue', proposed: 'Proposed', outside: 'Outside' };
  var o = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(opts.label) +
    '" style="min-width:' + Math.min(W, 560) + 'px"><defs>' +
    '<marker id="ga-' + key + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--text-2)"/></marker>' +
    '<marker id="gp-' + key + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--accent)"/></marker></defs>';

  edges.forEach(function (e) {
    var a = pos[e.from], b = pos[e.to];
    if (!a || !b) return;
    var x1 = a.x + NW / 2, y1 = a.y + a.h, x2 = b.x + NW / 2, y2 = b.y - 3, my = (y1 + y2) / 2;
    o += '<path d="M' + x1 + ' ' + y1 + ' C' + x1 + ' ' + my + ' ' + x2 + ' ' + my + ' ' + x2 + ' ' + y2 +
      '" fill="none" stroke="' + (e.proposed ? 'var(--accent)' : 'var(--border-2)') + '" stroke-width="1.6"' +
      (e.proposed ? ' stroke-dasharray="5 4"' : '') + ' marker-end="url(#' + (e.proposed ? 'gp-' : 'ga-') + key + ')"/>';
  });

  nodes.forEach(function (n) {
    var p = pos[n.id], dash = n.kind === 'proposed' || n.kind === 'outside';
    var faded = n.kind === 'outside' || n.done;
    o += n.href ? '<a href="' + esc(n.href) + '">' : '<g>';
    o += '<g' + (faded ? ' opacity=".6"' : '') + '>';
    o += '<rect x="' + p.x + '" y="' + p.y + '" width="' + NW + '" height="' + p.h + '" rx="8" fill="' +
      (n.kind === 'story' ? 'var(--panel,var(--card))' : 'var(--card)') + '" stroke="' +
      (n.changed ? 'var(--accent)' : 'var(--border-2)') + '" stroke-width="' + (n.changed ? 2 : 1.2) + '"' +
      (dash ? ' stroke-dasharray="5 4"' : '') + '/>';
    if (n.group) o += '<rect x="' + p.x + '" y="' + p.y + '" width="6" height="' + p.h + '" rx="3" fill="' + esc(n.group) + '"/>';
    o += '<text class="g-id" x="' + (p.x + 14) + '" y="' + (p.y + 20) + '">' + esc(n.id) + ' · ' + (KIND[n.kind] || '') + '</text>';
    if (n.changed) o += '<text class="g-meta" x="' + (p.x + NW - 10) + '" y="' + (p.y + 20) + '" text-anchor="end" style="fill:var(--accent)">Changed</text>';
    n._t.forEach(function (l, i) { o += '<text x="' + (p.x + 14) + '" y="' + (p.y + TOP + 12 + i * LH) + '">' + esc(l) + '</text>'; });
    n._m.forEach(function (l, i) { o += '<text class="g-meta" x="' + (p.x + 14) + '" y="' + (p.y + p.h - 10 - (n._m.length - 1 - i) * 16) + '">' + esc(l) + '</text>'; });
    o += '</g>' + (n.href ? '</a>' : '</g>');
  });

  return { html: '<div class="graph">' + o + '</svg></div>', cycles: cycles };
}
