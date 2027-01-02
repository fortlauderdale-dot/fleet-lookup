// How two people's saves are combined, and who may change what. Used by server.js.
'use strict';
const isObj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
function same(a, b) {
  if (a === b) return true;
  if (Array.isArray(a)) return Array.isArray(b) && a.length === b.length && a.every((x, i) => same(x, b[i]));
  if (!isObj(a) || !isObj(b)) return false;
  const k = Object.keys(a);
  return k.length === Object.keys(b).length && k.every(x => x in b && same(a[x], b[x]));
}

/* ---------------- combining saves ---------------- */
// what makes a list entry the same entry: a part line, a history entry, or the value itself
function ident(x) {
  if (!isObj(x)) return JSON.stringify(x);
  if (x.id !== undefined) return 'i' + x.id;
  if (x.name !== undefined && x.qty !== undefined) return 'p' + (x.pn || '') + '|' + x.name;
  if (x.at !== undefined) return 'a' + x.at + '|' + (x.by || '') + '|' + (x.k || '') + '|' + (x.t || '');
  return JSON.stringify(x);
}
function keyed(list) {
  const seen = {}, out = new Map();
  for (const x of list) { let k = ident(x); seen[k] = (seen[k] || 0) + 1; out.set(k + '#' + seen[k], x); }
  return out;
}
function mergeList(b, mine, theirs) {
  // nobody added or removed an entry, so line them up by position
  if (b.length === mine.length && b.length === theirs.length && b.every((x, i) => ident(x) === ident(mine[i]) || ident(x) === ident(theirs[i])))
    return b.map((x, i) => merge(x, mine[i], theirs[i]));
  const B = keyed(b), M = keyed(mine), T = keyed(theirs), out = [];
  for (const [k, t] of T) {
    if (M.has(k)) out.push(merge(B.get(k), M.get(k), t));
    else if (!B.has(k) || !same(B.get(k), t)) out.push(t);   // added by them, or changed by them after this screen removed it
  }
  for (const [k, m] of M) if (!T.has(k) && (!B.has(k) || !same(B.get(k), m))) out.push(m);
  return out;
}
// b is what the saving screen started from, mine is what it wants, theirs is what is stored now
function merge(b, mine, theirs) {
  if (same(mine, theirs)) return mine;
  if (same(mine, b)) return theirs;
  if (same(theirs, b)) return mine;
  if (Array.isArray(mine) && Array.isArray(theirs)) return mergeList(Array.isArray(b) ? b : [], mine, theirs);
  if (isObj(mine) && isObj(theirs)) {
    const out = {}, base = isObj(b) ? b : {};
    for (const k of new Set(Object.keys(theirs).concat(Object.keys(mine)))) {
      const v = merge(base[k], mine[k], theirs[k]);
      if (v !== undefined) out[k] = v;
    }
    return out;
  }
  return mine;
}
// lines marked no charge do not count, the same as reqTotal in index.html
const lineTotal = (r, free) => Math.round((r.items || []).reduce((s, i, ix) => s + (free && free(r.wo + '~r' + r.id + '.' + ix) ? 0 : (+i.qty || 0) * (+i.cost || 0)), 0) * 100) / 100;
function combine(coll, b, mine, theirs, free) {
  // these say where something stands right now, so the newest one is taken whole
  if (coll === 'clocks' || coll === 'assign') return mine;
  if (coll === 'wostatus') return theirs.s === 'Closed' && (!b || b.s !== 'Closed') ? theirs : mine;
  const out = merge(b, mine, theirs);
  if (coll === 'stock' && b && typeof b.q === 'number' && typeof mine.q === 'number' && typeof theirs.q === 'number')
    out.q = Math.max(0, theirs.q + mine.q - b.q);
  if (coll === 'preq' && out.items) out.total = lineTotal(out, free);
  return out;
}

/* ---------------- who may change what ---------------- */
// APPROVERS, OWNER and DAMAGE match the lists in index.html
const APPROVERS = ['Anthony Casale', 'Drew Newstrom'];
const OWNER = 'Drew Newstrom';
const DAMAGE = ['Dent', 'Scratch', 'Scuff', 'Chip', 'Crack', 'Missing Trim'];
const COLLS = 'techs clocks timelog assign wostatus wolog wonotes preq pbill wojobs newveh pmed pmtpl rptdef pinst woafter newwo notif woflow vcontact woinsp settings tirefu vscore vvisit vendors pmsched stock vdmg wojl wodesc wosub partfit msglog specs vphoto'.split(' ');
const ADMIN = ['admin'], MGR = ['admin', 'manager'], PARTS = ['admin', 'parts'];
const ONLY = {
  settings: ADMIN, newveh: ADMIN, pmtpl: ADMIN, vscore: ADMIN, techs: ADMIN,
  pmed: MGR, pmsched: MGR, vendors: MGR, vvisit: MGR, wosub: MGR, wodesc: MGR, specs: MGR, vphoto: MGR,
  stock: PARTS, partfit: PARTS, pbill: ['admin', 'manager', 'parts']
};
const WHO = { admin: 'an admin', 'admin,manager': 'a manager', 'admin,parts': 'parts staff', 'admin,manager,parts': 'a manager or parts staff' };
const changed = (a, b, keys) => keys.filter(k => !same((a || {})[k], (b || {})[k]));

function approval(u, cur, next, ctx) {
  if (!next || !cur) return '';
  const signed = changed(cur, next, ['approvedBy', 'approvedAt', 'okTotal']).length ||
    (next.status === 'Denied' && cur.status !== 'Denied') ||
    (cur.status === 'Pending Approval' && !['Pending Approval', 'Removed', 'Denied'].includes(next.status) && lineTotal(next, ctx.free) > ctx.limit);
  return signed && !APPROVERS.includes(u.name) ? 'Only ' + APPROVERS.join(' or ') + ' can approve' : '';
}
function techRequest(u, cur, next, ctx) {
  if (!next) return 'Parts staff remove a request';
  if (!cur) {
    if (next.by !== u.name || next.approvedBy || next.orderedAt || next.readyAt) return 'Parts staff change a request';
    if (next.status !== (lineTotal(next, ctx.free) > ctx.limit ? 'Pending Approval' : 'Requested')) return 'Parts staff change a request';
    return '';
  }
  // a tech only picks parts up
  const strip = r => {
    const o = Object.assign({}, r); delete o.hist; delete o.pickedAt; delete o.pickedBy; delete o.status;
    o.items = (r.items || []).map(i => { const c = Object.assign({}, i); delete c.pu; return c; });
    return o;
  };
  const moved = next.status !== cur.status && !(cur.status === 'Ready' && next.status === 'Picked Up');
  return moved || !same(strip(cur), strip(next)) ? 'Parts staff change a request' : '';
}

// returns why the change is refused, or nothing when it is fine. next is null for a removal
function refuse(u, coll, id, cur, next, ctx) {
  if (same(cur === undefined ? null : cur, next)) return '';
  if (coll === 'preq') return approval(u, cur, next, ctx) || (u.role === 'tech' ? techRequest(u, cur, next, ctx) : '');
  if (coll === 'wonotes' && cur && u.name !== OWNER) return 'Only ' + OWNER + ' edits a note';
  if (ONLY[coll]) return ONLY[coll].includes(u.role) ? '' : 'Only ' + WHO[ONLY[coll].join(',')] + ' can change that';
  if (MGR.includes(u.role)) return '';
  const mgr = 'Only a manager can change that';
  switch (coll) {
    case 'clocks': return next && next.name !== u.name ? mgr : '';
    case 'timelog': return cur || !next ? mgr : next.name !== u.name && Math.abs(Date.now() - next.end) > 10 * 60e3 && !next.auto ? mgr : '';
    case 'assign': return !next || (cur && cur.tech) || next.tech !== u.name ? mgr : '';
    case 'wostatus': return !next || ['Closed', 'Vendor'].includes(next.s) || (cur && ['Closed', 'Vendor'].includes(cur.s)) ? 'Only a manager can close, reopen or send to a vendor' : '';
    case 'woflow': return changed(cur, next, ['qcAt', 'qcBy', 'noticeAt', 'noticeBy', 'pickedAt', 'pickedBy', 'cxAt', 'cxBy', 'vendor']).some(k => next && next[k]) || !next ? mgr : '';
    case 'newwo': return cur || !next ? mgr : '';
    case 'vdmg': return !next || (cur && !same(cur.fx, next.fx) && DAMAGE.includes(cur.t)) ? mgr : '';
    case 'wolog': return cur || !next ? mgr : '';
  }
  return '';
}

module.exports = { merge, combine, refuse, same, COLLS, APPROVERS, OWNER, DAMAGE };
