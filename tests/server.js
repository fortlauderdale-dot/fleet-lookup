// Starts server.js on a spare port with a throwaway database and checks logins and syncing.
const { spawn, execFileSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path'), http = require('http');
const root = path.join(__dirname, '..'), dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fc-')), DB = path.join(dir, 't.db'), PORT = 8137;
const env = Object.assign({}, process.env, { DB, PORT, NODE_NO_WARNINGS: '1' });
const chk = (n, ok) => { if (!ok) throw new Error('FAIL ' + n); console.log('ok ' + n); };
const make = (n, r) => execFileSync('node', ['server.js', 'adduser', n, r], { cwd: root, env }).toString().match(/Username (\S+)\s+Temporary password (\S+)/);
function call(method, p, body, cookie, extra) {
  return new Promise((ok, no) => {
    const h = Object.assign({}, extra); if (body) h['Content-Type'] = 'application/json'; if (cookie) h.Cookie = cookie;
    const q = http.request({ port: PORT, path: p, method, headers: h }, r => { const b = []; r.on('data', c => b.push(c)); r.on('end', () => ok({ code: r.statusCode, headers: r.headers, buf: Buffer.concat(b), text: Buffer.concat(b).toString() })); });
    q.on('error', no); if (body) q.write(JSON.stringify(body)); q.end();
  });
}
async function signIn(user, temp, pw) {
  const r = await call('POST', '/api/login', { username: user, password: temp }); const c = r.headers['set-cookie'][0].split(';')[0];
  await call('POST', '/api/password', { password: pw }, c); return c;
}
(async () => {
  const a = make('Ann Admin', 'admin');
  const srv = spawn('node', ['server.js'], { cwd: root, env, stdio: ['ignore', 'pipe', 'inherit'] });
  try {
    await new Promise(r => srv.stdout.once('data', r));
    chk('page needs a login', (await call('GET', '/')).code === 302);
    chk('data needs a login', (await call('GET', '/data/vehicles.json')).code === 401);
    chk('saved records need a login', (await call('GET', '/api/sync?since=0')).code === 401);
    chk('wrong password refused', (await call('POST', '/api/login', { username: a[1], password: 'nope' })).code === 401);
    const first = await call('POST', '/api/login', { username: a[1], password: a[2] });
    const tc = first.headers['set-cookie'][0].split(';')[0];
    chk('temporary password must be changed', JSON.parse(first.text).temp && (await call('GET', '/data/vehicles.json', null, tc)).code === 403);
    const ac = await signIn(a[1], a[2], 'longpassword1');
    const pg = await call('GET', '/', null, ac);
    chk('app page carries the login', pg.code === 200 && pg.text.indexOf('window.FC_ME={"name":"Ann Admin"') > 0);
    chk('database and code are not served', (await call('GET', '/server.js', null, ac)).code === 404 && (await call('GET', '/fleet.db', null, ac)).code === 404 && (await call('GET', '/data/..%2Fserver.js', null, ac)).code === 404);
    const z = await call('GET', '/data/vehicles.json', null, ac, { 'Accept-Encoding': 'gzip' });
    chk('data is compressed', z.headers['content-encoding'] === 'gzip' && z.buf.length * 4 < fs.statSync(path.join(root, 'data/vehicles.json')).size);
    chk('unchanged data is not sent again', (await call('GET', '/data/vehicles.json', null, ac, { 'If-None-Match': z.headers.etag })).code === 304);
    const made = JSON.parse((await call('POST', '/api/users', { op: 'add', users: Array.from({ length: 50 }, (_, i) => ({ name: 'Tech Number' + String.fromCharCode(65 + i % 26) + (i > 25 ? 'x' : ''), role: 'tech', shop: i % 2 ? 'Heavy' : 'Light' })) }, ac)).text);
    chk('50 logins at once', made.length === 50 && made.every(m => m.password));
    const tech = await signIn(made[0].username, made[0].password, 'longpassword2');
    chk('techs cannot manage logins', (await call('GET', '/api/users', null, tech)).code === 403);
    chk('techs cannot change settings', (await call('PUT', '/api/kv/settings/main', { v: {} }, tech)).code === 403);
    await call('PUT', '/api/kv/wonotes/' + encodeURIComponent("a(1)~'x'"), { t: 'hi' }, tech);
    let s = JSON.parse((await call('GET', '/api/sync?since=0', null, ac)).text);
    chk('another login sees the save', s.changes.length === 1 && s.changes[0][2].t === 'hi');
    chk('nothing new, nothing sent', JSON.parse((await call('GET', '/api/sync?since=' + s.seq, null, ac)).text).changes.length === 0);
    await call('DELETE', '/api/kv/wonotes/' + encodeURIComponent("a(1)~'x'"), null, tech);
    const d = JSON.parse((await call('GET', '/api/sync?since=' + s.seq, null, ac)).text);
    chk('a removal syncs too', d.changes.length === 1 && d.changes[0][2] === null);
    await call('POST', '/api/users', { op: 'active', username: made[0].username, on: false }, ac);
    chk('a turned off login stops at once', (await call('GET', '/api/sync?since=0', null, tech)).code === 401);
    for (let i = 0; i < 5; i++) await call('POST', '/api/login', { username: made[1].username, password: 'bad' });
    chk('repeated wrong passwords lock out', (await call('POST', '/api/login', { username: made[1].username, password: made[1].password })).code === 429);
  } finally { srv.kill(); fs.rmSync(dir, { recursive: true, force: true }); }
})().catch(e => { console.log(e.message); process.exit(1); });
