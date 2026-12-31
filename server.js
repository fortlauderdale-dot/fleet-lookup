// Fleet Command server. No dependencies. Needs Node 22 or newer.
//   node server.js                              start on port 8080
//   node server.js adduser "First Last" admin   make a login and print its temporary password
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib'), crypto = require('crypto');
const { DatabaseSync } = require('node:sqlite');
const rules = require('./server/rules');
const PORT = process.env.PORT || 8080;
const ROOT = __dirname;
const ROLES = ['admin', 'manager', 'parts', 'tech'];
const SHOPS = ['Light Duty', 'Heavy Duty', 'Fire'];
const SESSION_MS = 12 * 3600e3;
const MAX_BODY = 2 * 1024 * 1024;

const db = new DatabaseSync(process.env.DB || path.join(ROOT, 'fleet.db'));
db.exec('pragma journal_mode=wal; pragma busy_timeout=5000');
db.exec('create table if not exists kv(coll text not null, id text not null, data text not null, updated integer not null, seq integer not null default 0, primary key(coll,id))');
if (!db.prepare('pragma table_info(kv)').all().some(c => c.name === 'seq')) db.exec('alter table kv add column seq integer not null default 0; update kv set seq=rowid');
db.exec('create index if not exists kv_seq on kv(seq)');
db.exec('create table if not exists users(username text primary key, name text not null unique, role text not null, shop text not null, salt text not null, hash text not null, active integer not null default 1, temp integer not null default 1, created integer not null)');
db.exec('create table if not exists sessions(token text primary key, username text not null, expires integer not null)');
db.exec('create table if not exists counters(kind text primary key, n integer not null)');

let SEQ = db.prepare('select coalesce(max(seq),0) n from kv').get().n;
const qSince = db.prepare('select coll,id,data,seq from kv where seq>? order by seq');
const qList = db.prepare("select id,data from kv where coll=? and data<>''");
const qSet = db.prepare('insert into kv(coll,id,data,updated,seq) values(?,?,?,?,?) on conflict(coll,id) do update set data=excluded.data, updated=excluded.updated, seq=excluded.seq');
const qUser = db.prepare('select * from users where username=?');
const qSess = db.prepare('select u.* from sessions s join users u on u.username=s.username where s.token=? and s.expires>? and u.active=1');

const qOne = db.prepare('select data from kv where coll=? and id=?');
const stored = (coll, id) => { const r = qOne.get(coll, id); return r && r.data !== '' ? JSON.parse(r.data) : undefined; };

/* work order and part request numbers are handed out here, so two people never get the same one */
const NUMBERS = { wo: { coll: 'newwo', field: 'n', first: 7000000, under: 9000000 }, pr: { coll: 'preq', field: 'num', first: 1, under: 9000000 } };
function nextNumber(kind) {
  const k = NUMBERS[kind], have = db.prepare('select n from counters where kind=?').get(kind);
  let n = have ? have.n + 1 : k.first;
  if (!have) for (const r of qList.all(k.coll)) { const v = +JSON.parse(r.data)[k.field]; if (v >= n && v < k.under) n = v + 1; }
  db.prepare('insert into counters(kind,n) values(?,?) on conflict(kind) do update set n=excluded.n').run(kind, n);
  return n;
}

/* one save: combine it with what arrived since that screen last looked, then check the role */
function write(u, coll, id, body) {
  const cur = stored(coll, id);
  const free = k => { const b = stored('pbill', k); return !!(b && b.nc); };
  let next = null;
  if (body) {
    const b = body.b === null ? undefined : body.b;
    if (cur === undefined) next = b === undefined ? body.v : null;          // removed by someone else in the meantime
    else next = rules.same(cur, b) ? body.v : rules.combine(coll, b, body.v, cur, free);
  }
  const set = stored('settings', 'main'), lim = set && set.v && +set.v.APPROVE_LIMIT;
  const why = rules.refuse(u, coll, id, cur, next, { limit: lim >= 0 ? lim : 1000, free });
  if (why) return { code: 403, out: { error: why, v: cur === undefined ? null : cur } };
  if (!rules.same(cur === undefined ? null : cur, next)) qSet.run(coll, id, next === null ? '' : JSON.stringify(next), Date.now(), ++SEQ);
  return { code: 200, out: body && !rules.same(next, body.v) ? { ok: true, v: next } : { ok: true } };
}

/* ---------------- users ---------------- */
const scrypt = (pw, salt) => new Promise((ok, no) => crypto.scrypt(pw, salt, 32, (e, k) => e ? no(e) : ok(k.toString('hex'))));
const sha = s => crypto.createHash('sha256').update(s).digest('hex');
function tempPassword() {
  const a = 'abcdefghjkmnpqrstuvwxyz23456789';
  return Array.from({ length: 10 }, () => a[crypto.randomInt(a.length)]).join('');
}
function newUsername(name) {
  const p = name.toLowerCase().replace(/[^a-z ]/g, '').split(/\s+/).filter(Boolean);
  const base = (p.length > 1 ? p[0][0] + p[p.length - 1] : p[0]) || 'user';
  let u = base, n = 2;
  while (qUser.get(u)) u = base + n++;
  return u;
}
async function setPassword(username, pw, temp) {
  const salt = crypto.randomBytes(16).toString('hex');
  db.prepare('update users set salt=?, hash=?, temp=? where username=?').run(salt, await scrypt(pw, salt), temp ? 1 : 0, username);
}
async function addUser(name, role, shop) {
  name = String(name || '').trim().replace(/\s+/g, ' ');
  role = String(role || 'tech').trim().toLowerCase();
  const sh = SHOPS.find(s => s.toLowerCase().indexOf(String(shop || 'light').trim().toLowerCase()) === 0) || SHOPS[0];
  if (!name || name.length > 60) return { name, error: 'Name is missing or too long' };
  if (!ROLES.includes(role)) return { name, error: 'Unknown role ' + role };
  if (db.prepare('select 1 from users where lower(name)=lower(?)').get(name)) return { name, error: 'Already has a login' };
  const username = newUsername(name), password = tempPassword();
  db.prepare('insert into users(username,name,role,shop,salt,hash,created) values(?,?,?,?,?,?,?)').run(username, name, role, sh, '', '', Date.now());
  await setPassword(username, password, true);
  return { name, role, username, password };
}

/* ---------------- requests ---------------- */
const HEAD = { 'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'same-origin' };
function send(req, res, code, body, type, extra) {
  const h = Object.assign({ 'Content-Type': type || 'application/json', 'Cache-Control': 'no-store' }, HEAD, extra);
  if (body && body.length > 1400 && /\bgzip\b/.test(req.headers['accept-encoding'] || '')) {
    body = zlib.gzipSync(body); h['Content-Encoding'] = 'gzip'; h.Vary = 'Accept-Encoding';
  }
  res.writeHead(code, h); res.end(body);
}
const json = (req, res, o, code, extra) => send(req, res, code || 200, JSON.stringify(o), 'application/json', extra);
const redirect = (res, to) => { res.writeHead(302, Object.assign({ Location: to, 'Cache-Control': 'no-store' }, HEAD)); res.end(); };
function readBody(req) {
  return new Promise((ok, no) => {
    const parts = []; let n = 0;
    req.on('data', c => { n += c.length; if (n > MAX_BODY) { parts.length = 0; no(413); } else parts.push(c); });
    req.on('end', () => { try { ok(JSON.parse(Buffer.concat(parts).toString('utf8'))); } catch (e) { no(400); } });
  });
}
const token = req => (/(?:^|;\s*)fc=([a-f0-9]{64})/.exec(req.headers.cookie || '') || [])[1];
const whoIs = req => { const t = token(req); return t ? qSess.get(sha(t), Date.now()) : null; };
function cookie(req, value, age) {
  const secure = req.headers['x-forwarded-proto'] === 'https' ? '; Secure' : '';
  return 'fc=' + value + '; Path=/; HttpOnly; SameSite=Strict; Max-Age=' + age + secure;
}

/* five wrong passwords locks that name from that address for 15 minutes */
const FAILS = new Map();
function ip(req) {
  const a = req.socket.remoteAddress || '';
  const f = req.headers['x-forwarded-for'];
  return /127\.0\.0\.1|::1/.test(a) && f ? String(f).split(',').pop().trim() : a;
}
async function login(req, res, b) {
  const username = String(b.username || '').trim().toLowerCase(), key = username + '|' + ip(req);
  const f = FAILS.get(key);
  if (f && f.n >= 5 && Date.now() - f.at < 15 * 60e3) return json(req, res, { error: 'Too many tries. Wait 15 minutes.' }, 429);
  const u = qUser.get(username);
  const h = await scrypt(String(b.password || ''), u ? u.salt : 'none');
  if (!u || !u.active || h !== u.hash) {
    FAILS.set(key, { n: (f && Date.now() - f.at < 15 * 60e3 ? f.n : 0) + 1, at: Date.now() });
    return json(req, res, { error: 'That username or password did not match' }, 401);
  }
  FAILS.delete(key);
  const t = crypto.randomBytes(32).toString('hex');
  db.prepare('delete from sessions where expires<?').run(Date.now());
  db.prepare('insert into sessions(token,username,expires) values(?,?,?)').run(sha(t), username, Date.now() + SESSION_MS);
  json(req, res, { ok: true, temp: !!u.temp }, 200, { 'Set-Cookie': cookie(req, t, SESSION_MS / 1000) });
}

/* ---------------- files ---------------- */
const CACHE = new Map();
function dataFile(req, res, full) {
  fs.stat(full, (e, st) => {
    if (e) return send(req, res, 404, 'Not found', 'text/plain');
    const tag = 'W/"' + st.size.toString(36) + '-' + Math.round(st.mtimeMs).toString(36) + '"';
    const h = Object.assign({ 'Content-Type': 'application/json', 'Cache-Control': 'private, no-cache', ETag: tag, Vary: 'Accept-Encoding' }, HEAD);
    if (req.headers['if-none-match'] === tag) { res.writeHead(304, h); return res.end(); }
    let c = CACHE.get(full);
    if (!c || c.tag !== tag) { const raw = fs.readFileSync(full); c = { tag, raw, gz: zlib.gzipSync(raw, { level: 9 }) }; CACHE.set(full, c); }
    const gz = /\bgzip\b/.test(req.headers['accept-encoding'] || '');
    if (gz) h['Content-Encoding'] = 'gzip';
    res.writeHead(200, h); res.end(gz ? c.gz : c.raw);
  });
}
function appPage(req, res, u) {
  const me = { name: u.name, username: u.username, role: u.role,
    techs: db.prepare("select name,shop from users where role='tech' and active=1 order by name").all() };
  const tag = '<script>window.FC_ME=' + JSON.stringify(me).replace(/</g, '\\u003c') + '</script>';
  const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8').replace('<script>', () => tag + '\n<script>');
  send(req, res, 200, html, 'text/html; charset=utf-8');
}
const page = (req, res, name) => send(req, res, 200, fs.readFileSync(path.join(ROOT, 'server', name)), 'text/html; charset=utf-8');

async function handle(req, res) {
  const url = new URL(req.url, 'http://x'), p = url.pathname, m = req.method;
  if (p === '/api/ping') return json(req, res, { ok: true });
  if ((m === 'POST' || m === 'PUT') && !/^application\/json/.test(req.headers['content-type'] || '')) return json(req, res, { error: 'json only' }, 415);
  if (p === '/api/login' && m === 'POST') return login(req, res, await readBody(req));
  if (p === '/login') return page(req, res, 'login.html');
  if (p === '/logout') {
    const t = token(req); if (t) db.prepare('delete from sessions where token=?').run(sha(t));
    res.writeHead(302, Object.assign({ Location: '/login', 'Set-Cookie': cookie(req, '', 0) }, HEAD)); return res.end();
  }
  const u = whoIs(req);
  if (!u) return p.indexOf('/api/') === 0 || p.indexOf('/data/') === 0 ? json(req, res, { error: 'sign in' }, 401) : redirect(res, '/login');
  if (p === '/api/password' && m === 'POST') {
    const b = await readBody(req), pw = String(b.password || '');
    if (pw.length < 8) return json(req, res, { error: 'Use at least 8 characters' }, 400);
    if (await scrypt(pw, u.salt) === u.hash) return json(req, res, { error: 'Pick a different password' }, 400);
    await setPassword(u.username, pw, false);
    db.prepare('delete from sessions where username=? and token<>?').run(u.username, sha(token(req)));
    return json(req, res, { ok: true });
  }
  if (p === '/password') return page(req, res, 'login.html');
  /* a temporary password only gets you as far as picking a new one */
  if (u.temp) return p.indexOf('/api/') === 0 || p.indexOf('/data/') === 0 ? json(req, res, { error: 'change your password' }, 403) : redirect(res, '/password');

  if (p === '/users') return u.role === 'admin' ? page(req, res, 'users.html') : redirect(res, '/');
  if (p === '/api/users') {
    if (u.role !== 'admin') return json(req, res, { error: 'admins only' }, 403);
    if (m === 'GET') return json(req, res, db.prepare('select username,name,role,shop,active,temp from users order by name').all());
    if (m === 'POST') {
      const b = await readBody(req);
      if (b.op === 'add') { const out = []; for (const r of (b.users || []).slice(0, 200)) out.push(await addUser(r.name, r.role, r.shop)); return json(req, res, out); }
      const t = qUser.get(String(b.username || ''));
      if (!t) return json(req, res, { error: 'No such login' }, 404);
      if (t.username === u.username && (b.op === 'active' || b.op === 'role')) return json(req, res, { error: 'You cannot change your own login this way' }, 400);
      if (b.op === 'reset') { const password = tempPassword(); await setPassword(t.username, password, true); db.prepare('delete from sessions where username=?').run(t.username); return json(req, res, [{ name: t.name, username: t.username, password }]); }
      if (b.op === 'active') { db.prepare('update users set active=? where username=?').run(b.on ? 1 : 0, t.username); if (!b.on) db.prepare('delete from sessions where username=?').run(t.username); return json(req, res, { ok: true }); }
      if (b.op === 'role' && ROLES.includes(b.role)) { db.prepare('update users set role=? where username=?').run(b.role, t.username); return json(req, res, { ok: true }); }
      return json(req, res, { error: 'bad request' }, 400);
    }
  }
  /* only what changed since the last time this screen asked */
  if (p === '/api/sync' && m === 'GET') {
    const since = Number(url.searchParams.get('since')) || 0;
    const rows = qSince.all(since > SEQ ? 0 : since);
    const changes = [];
    for (const r of rows) if (since || r.data !== '') changes.push([r.coll, r.id, r.data === '' ? null : JSON.parse(r.data)]);
    return json(req, res, { seq: SEQ, changes });
  }
  if (p === '/api/number' && m === 'POST') {
    const b = await readBody(req);
    if (!NUMBERS[b.kind]) return json(req, res, { error: 'bad request' }, 400);
    return json(req, res, { n: nextNumber(b.kind) });
  }
  const k = p.match(/^\/api\/kv\/([a-z]{1,20})(?:\/([^/]{1,300}))?$/);
  if (k) {
    const coll = k[1], id = k[2] && decodeURIComponent(k[2]);
    if (m === 'GET' && !id) { const o = {}; for (const r of qList.all(coll)) o[r.id] = JSON.parse(r.data); return json(req, res, o); }
    if (!id || (m !== 'PUT' && m !== 'DELETE')) return json(req, res, { error: 'method' }, 405);
    if (!rules.COLLS.includes(coll)) return json(req, res, { error: 'bad request' }, 400);
    let body = null;
    if (m === 'PUT') { body = await readBody(req); if (!body || body.v === null || typeof body.v !== 'object') return json(req, res, { error: 'bad request' }, 400); }
    const r = write(u, coll, id, body);
    return json(req, res, r.out, r.code);
  }
  if (p === '/' || p === '/index.html') return appPage(req, res, u);
  const f = /^\/data\/([A-Za-z0-9_-]+\.json)$/.exec(p);
  if (f) return dataFile(req, res, path.join(ROOT, 'data', f[1]));
  send(req, res, 404, 'Not found', 'text/plain');
}

if (process.argv[2] === 'adduser') {
  addUser(process.argv[3], process.argv[4], process.argv[5]).then(r => {
    console.log(r.error ? r.name + ': ' + r.error : 'Username ' + r.username + '   Temporary password ' + r.password);
    process.exit(r.error ? 1 : 0);
  });
} else {
  http.createServer((req, res) => {
    handle(req, res).catch(e => {
      if (typeof e !== 'number') console.error(e);
      if (!res.headersSent) json(req, res, { error: 'request failed' }, typeof e === 'number' ? e : 500);
    });
  }).listen(PORT, process.env.HOST, () => console.log('Fleet Command running on port ' + PORT));
}
