// Fleet lookup server. No dependencies. Needs Node 22 or newer.
// Run:  node server.js        (then open http://localhost:8080)
// Serves the app files and stores shop data (tech PINs, clock in and out) in fleet.db.
const http = require('http'), fs = require('fs'), path = require('path');
const { DatabaseSync } = require('node:sqlite');
const PORT = process.env.PORT || 8080;
const ROOT = __dirname;
const db = new DatabaseSync(process.env.DB || path.join(ROOT, 'fleet.db'));
db.exec('create table if not exists kv(coll text not null, id text not null, data text not null, updated integer not null, primary key(coll,id))');
const qList = db.prepare('select id,data from kv where coll=?');
const qSet = db.prepare('insert into kv(coll,id,data,updated) values(?,?,?,?) on conflict(coll,id) do update set data=excluded.data, updated=excluded.updated');
const qDel = db.prepare('delete from kv where coll=? and id=?');
const TYPES = { '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml', '.ico': 'image/x-icon' };
const send = (res, code, body, type) => { res.writeHead(code, { 'Content-Type': type || 'application/json', 'Cache-Control': 'no-store' }); res.end(body); };
http.createServer((req, res) => {
  const url = new URL(req.url, 'http://x'), p = url.pathname;
  if (p === '/api/ping') return send(res, 200, '{"ok":true}');
  const m = p.match(/^\/api\/kv\/([a-z]{1,20})(?:\/([A-Za-z0-9_.%~-]{1,160}))?$/);
  if (m) {
    const coll = m[1], id = m[2] && decodeURIComponent(m[2]);
    if (req.method === 'GET' && !id) {
      const o = {}; for (const r of qList.all(coll)) o[r.id] = JSON.parse(r.data);
      return send(res, 200, JSON.stringify(o));
    }
    if (req.method === 'DELETE' && id) { qDel.run(coll, id); return send(res, 200, '{"ok":true}'); }
    if (req.method === 'PUT' && id) {
      let b = ''; req.on('data', c => { b += c; if (b.length > 100000) req.destroy(); });
      req.on('end', () => { try { JSON.parse(b); qSet.run(coll, id, b, Date.now()); send(res, 200, '{"ok":true}'); } catch (e) { send(res, 400, '{"error":"bad json"}'); } });
      return;
    }
    return send(res, 405, '{"error":"method"}');
  }
  let f = p === '/' ? '/index.html' : decodeURIComponent(p);
  const full = path.normalize(path.join(ROOT, f));
  if (!full.startsWith(ROOT + path.sep) || !TYPES[path.extname(full)] || path.basename(full) === 'server.js') return send(res, 404, 'Not found', 'text/plain');
  fs.readFile(full, (e, d) => e ? send(res, 404, 'Not found', 'text/plain') : send(res, 200, d, TYPES[path.extname(full)]));
}).listen(PORT, () => console.log('Fleet lookup running on port ' + PORT));
