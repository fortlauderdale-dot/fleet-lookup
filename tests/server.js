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
    chk('techs cannot change settings', (await call('PUT', '/api/kv/settings/main', { v: { v: {} } }, tech)).code === 403);
    await call('PUT', '/api/kv/pinst/' + encodeURIComponent("a(1)~'x'"), { v: { t: 'hi' } }, tech);
    let s = JSON.parse((await call('GET', '/api/sync?since=0', null, ac)).text);
    chk('another login sees the save', s.changes.length === 1 && s.changes[0][2].t === 'hi');
    chk('nothing new, nothing sent', JSON.parse((await call('GET', '/api/sync?since=' + s.seq, null, ac)).text).changes.length === 0);
    await call('DELETE', '/api/kv/pinst/' + encodeURIComponent("a(1)~'x'"), null, tech);
    const d = JSON.parse((await call('GET', '/api/sync?since=' + s.seq, null, ac)).text);
    chk('a removal syncs too', d.changes.length === 1 && d.changes[0][2] === null);
    const put = async (who, p, v, b) => { const r = await call('PUT', '/api/kv/' + p, { v, b }, who); return Object.assign({ code: r.code }, JSON.parse(r.text)); };
    const get = async coll => JSON.parse((await call('GET', '/api/kv/' + coll, null, ac)).text);
    const num = async (who, kind) => JSON.parse((await call('POST', '/api/number', { kind }, who)).text).n;
    const nums = await Promise.all(Array.from({ length: 40 }, (_, i) => num(i % 2 ? tech : ac, 'wo')));
    chk('work order numbers never repeat', new Set(nums).size === 40 && Math.min(...nums) === 7000000 && Math.max(...nums) === 7000039);
    chk('part request numbers never repeat', await num(ac, 'pr') === 1 && await num(tech, 'pr') === 2);
    const T = JSON.parse((await call('GET', '/api/users', null, ac)).text).find(x => x.username === made[0].username).name;

    const base = { id: 'r1', num: 1, wo: 1, status: 'Requested', by: T, at: 5, total: 10, items: [{ pn: 'A', name: 'Pad', qty: 1, cost: 10 }] };
    chk('a tech sends a part request', (await put(tech, 'preq/r1', base, null)).code === 200);
    const one = JSON.parse(JSON.stringify(base)); one.items[0].ordAt = 9; one.status = 'Ordered'; one.hist = [{ at: 9, by: 'Ann Admin', t: 'ordered' }];
    await put(ac, 'preq/r1', one, base);
    const two = JSON.parse(JSON.stringify(base)); two.items.push({ pn: 'B', name: 'Rotor', qty: 2, cost: 20 }); two.hist = [{ at: 10, by: 'Ann Admin', t: 'added rotor' }];
    const m = await put(ac, 'preq/r1', two, base);
    chk('two saves to one request are both kept', m.v && m.v.status === 'Ordered' && m.v.items.length === 2 && m.v.items[0].ordAt === 9 && m.v.hist.length === 2 && m.v.total === 50);
    await put(ac, 'woflow/1', { wo: 1, noticeAt: 3 }, null);
    chk('first saves from two screens are combined', (await put(ac, 'woflow/1', { wo: 1, qcAt: 4 }, null)).v.noticeAt === 3);
    await put(ac, 'stock/A', { q: 10 }, null); await put(ac, 'stock/A', { q: 8 }, { q: 10 });
    chk('two stock uses both come off the count', (await put(ac, 'stock/A', { q: 7 }, { q: 10 })).v.q === 5);
    await put(ac, 'wostatus/1', { wo: 1, s: 'Closed', at: 2 }, null);
    const late = await put(ac, 'wostatus/1', { wo: 1, s: 'In Shop', at: 3 }, { wo: 1, s: 'In Shop', at: 1 });
    chk('a screen that missed the close cannot reopen it', late.v.s === 'Closed');
    await call('DELETE', '/api/kv/wosub/1', null, ac);
    chk('a save does not bring back a removed record', (await put(ac, 'wosub/1', { wo: 1, c: 2 }, { wo: 1, c: 1 })).v === null);

    const no = async (p, v, b) => (await put(tech, p, v, b)).code === 403;
    chk('techs cannot change vehicles or PMs', await no('newveh/V1', { a: 1 }, null) && await no('pmed/x', { a: 1 }, null) && await no('stock/A', { q: 99 }, null));
    const now = (await get('preq')).r1;
    chk('techs cannot order or change parts', await no('preq/r1', Object.assign({}, now, { status: 'Ready' }), now) && await no('preq/r1', Object.assign({}, now, { items: [] }), now));
    await put(ac, 'preq/r1', Object.assign({}, now, { status: 'Ready' }), now);
    const rdy = (await get('preq')).r1;
    chk('techs can pick parts up', (await put(tech, 'preq/r1', Object.assign({}, rdy, { status: 'Picked Up', pickedAt: 12, pickedBy: T }), rdy)).code === 200);
    chk('techs cannot close or pass quality check', await no('wostatus/2', { wo: 2, s: 'Closed' }, null) && await no('woflow/2', { wo: 2, qcAt: 5 }, null) && await no('wostatus/1', { wo: 1, s: 'In Shop' }, { wo: 1, s: 'Closed', at: 2 }));
    chk('techs can do their own work', (await put(tech, 'clocks/t', { name: T, wo: 2, since: 1 }, null)).code === 200 && (await put(tech, 'wostatus/2', { wo: 2, s: 'In Shop' }, null)).code === 200 && (await put(tech, 'wonotes/2-1', { wo: 2, name: T, text: 'ok' }, null)).code === 200);
    chk('techs cannot clock someone else in', await no('clocks/u', { name: 'Ann Admin', wo: 2, since: 1 }, null));
    const big = { id: 'r2', num: 2, status: 'Pending Approval', by: 'Ann Admin', at: 1, items: [{ name: 'Engine', qty: 1, cost: 5000 }] };
    await put(ac, 'preq/r2', big, null);
    const apr = Object.assign({}, big, { status: 'Requested', approvedBy: 'Ann Admin', approvedAt: 2, okTotal: 5000 });
    chk('only an approver approves over the limit', (await put(ac, 'preq/r2', apr, big)).code === 403);
    const made2 = JSON.parse((await call('POST', '/api/users', { op: 'add', users: [{ name: 'Anthony Casale', role: 'admin' }] }, ac)).text);
    const anthony = await signIn(made2[0].username, made2[0].password, 'longpassword3');
    chk('the approver can', (await put(anthony, 'preq/r2', Object.assign({}, apr, { approvedBy: 'Anthony Casale' }), big)).code === 200);
    chk('unknown records refused', (await put(ac, 'junk/1', { a: 1 }, null)).code === 400);
    const lists = fs.readFileSync(path.join(root, 'index.html'), 'utf8'), R = require('../server/rules');
    const has = (name, list) => lists.indexOf(name + '=[' + list.map(x => "'" + x + "'").join(',') + ']') >= 0;
    const kvc = lists.match(/var KVC=\[([^\]]*)\]/)[1].split(',').map(x => x.replace(/'/g, ''));
    chk('server lists match the app', kvc.join() === R.COLLS.join() && has('APPROVERS', R.APPROVERS) && has('DMD', R.DAMAGE) && lists.indexOf("OWNER='" + R.OWNER + "'") > 0);

    await call('POST', '/api/users', { op: 'active', username: made[0].username, on: false }, ac);
    chk('a turned off login stops at once', (await call('GET', '/api/sync?since=0', null, tech)).code === 401);
    for (let i = 0; i < 5; i++) await call('POST', '/api/login', { username: made[1].username, password: 'bad' });
    chk('repeated wrong passwords lock out', (await call('POST', '/api/login', { username: made[1].username, password: made[1].password })).code === 429);
  } finally { srv.kill(); fs.rmSync(dir, { recursive: true, force: true }); }
})().catch(e => { console.log(e.message); process.exit(1); });
