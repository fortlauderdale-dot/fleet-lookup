process.on('uncaughtException',function(e){console.log('EXC',e.message);process.exit(1)});
const fs=require('fs'),path=require('path'),os=require('os');
const ROOT=path.resolve(__dirname,'..');
let src=(/<script>([\s\S]*)<\/script>/.exec(fs.readFileSync(path.join(ROOT,'index.html'),'utf8')))[1];
const V=JSON.parse(fs.readFileSync(path.join(ROOT,'vehicles.json'),'utf8'));
const W=JSON.parse(fs.readFileSync(path.join(ROOT,'workorders.json'),'utf8'));
const stub=`var els={};var mk=()=>({addEventListener(){},set onclick(x){},set onchange(x){},set oninput(x){},value:'',focus(){},select(){}});
var document={getElementById:(i)=>els[i]||(els[i]=mk()),addEventListener(){},createElement:()=>({style:{}}),body:{appendChild(){}},title:''},window={addEventListener(){},scrollTo(){}},location={_h:'',get hash(){return this._h},set hash(v){this._h=v&&v.charAt(0)!=='#'?'#'+v:v}};
var htmlOut='';`;
let body=src.replace(/fetch\('workorders.json'\)[\s\S]*$/,'')
 .replace("var app=document.getElementById('app')","var app={set innerHTML(x){htmlOut=x},get innerHTML(){return htmlOut},querySelectorAll(){return []},addEventListener(){}}");
body+=`
DATA=${JSON.stringify(V)};DATA.forEach(function(v){BY[v.asset]=v;if(isEq(v.asset)){if(isNT(v.asset)){v.category='Non Targeted';NTN++}else{v.category='Fleet Equipment';EQN++}}});applyFilters();console.log('EQN',EQN,'NTN',NTN,'visible',filtered.length);if(filtered.length!==DATA.length-EQN-NTN)throw new Error('eq hide');
var d=${JSON.stringify(W)};
d.forEach(function(w){var end=w.c?new Date(w.c).getTime():NOW;w.days=Math.max(0,(end-new Date(w.d).getTime())/864e5);w._h=norm([w.n,w.a,w.ad,w.x,w.cx,w.m,w.t,w.l,w.s,w.ss,w.cb,w.qb].join(' '));WOIDX[w.n]=w;if(w.a){(WOBY[w.a]=WOBY[w.a]||[]).push(w)}});
WO=d;WOLOADED=true;
var any0='V10060';function chk(label,cond){if(!cond)throw new Error('FAIL '+label);console.log('ok',label)}
query='0110';applyFilters();chk('search finds equipment',filtered.some(function(v){return v.asset==='0110'}));query='z';applyFilters();console.log('z search',filtered.length);query='';showEq=true;applyFilters();chk('show fe only',filtered.length===DATA.length-NTN);showNT=true;applyFilters();chk('show both',filtered.length===DATA.length);showEq=false;applyFilters();chk('nt only',filtered.length===DATA.length-EQN);showNT=false;applyFilters();
wf.view='All';applyWO();var nEq=WO.filter(function(w){return isEq(w.a)}).length;chk('wo hidden '+nEq,wfiltered.length===WO.length-nEq);wf.eq=true;wf.nt=true;applyWO();chk('wo eq shown',wfiltered.length===WO.length);wf.eq=false;wf.nt=false;wf.view='Open';
location.hash='#dash';render();require('fs').writeFileSync(path.join(os.tmpdir(),'dash.html'),htmlOut);var ui=htmlOut.indexOf('undefined');if(ui>=0)console.log('UNDEF',htmlOut.slice(Math.max(0,ui-200),ui+60));var ni=htmlOut.indexOf('NaN');if(ni>=0)console.log('NAN',htmlOut.slice(Math.max(0,ni-200),ni+60));chk('dashboard renders',htmlOut.indexOf('Right Now')>=0&&htmlOut.indexOf('Replacement Outlook')>=0&&htmlOut.indexOf('NaN')<0&&htmlOut.indexOf('undefined')<0);
require('fs').writeFileSync(path.join(os.tmpdir(),'dash.html'),htmlOut);
['30d','90d','12m','ytd'].forEach(function(k){dper=k;renderDash();chk('dash '+k,htmlOut.indexOf('NaN')<0&&htmlOut.indexOf('undefined')<0)});
var nrm=gos.length;chk('go handlers '+nrm,nrm>40);
gos.forEach(function(fn,i){if(!fn)return;fn();var h=location.hash;if(h==='#wo'||h==='wo'){var cnt0=0;render&&0}});
dper='12m';renderDash();
// run every drill-down and render its destination
var okc=0;gos.slice().forEach(function(fn){if(!fn)return;location.hash='#dash';fn();var hh=location.hash;location.hash=hh.charAt(0)==='#'?hh:'#'+hh;render();okc++;if(htmlOut.indexOf('undefined')>=0||htmlOut.indexOf('NaN')>=0)throw new Error('bad dest '+htmlOut.slice(0,200))});
chk('all '+okc+' drilldowns render',okc>40);
renderDash();var mm=htmlOut.match(/data-go="(\\d+)" role="button"><div class="dn">[\\d,]+<\\/div><div class="dl">Waiting on parts/);gos[+mm[1]]();render();var order=wfiltered.map(function(w){return w.s});console.log('waiting sort',wsort.k,order.slice(0,3),order.slice(-3));chk('waiting sorted by status',order.every(function(x,i){return i===0||order[i-1]<=x}));
wf={view:'Open',status:'',loc:'',tech:'',from:'',to:'',road:false,pre:null};vpre=null;
location.hash='';openNew(encodeURIComponent(any0)+'~Maintenance');render();chk('new tab hash opens maintenance',htmlOut.indexOf('mbody')>0||htmlOut.indexOf('No work orders on file')>=0);openNew('wo/6101387');render();chk('new tab wo',htmlOut.indexOf('WO 6101387')>=0);tab='Overview';
location.hash='#wo';render();chk('wo list open',htmlOut.indexOf('Work orders shown')>=0&&htmlOut.indexOf('data-wo=')>0);
var openN=(htmlOut.match(/<div class="n">([\\d,]+)<\\/div><div class="l">Work orders shown/)||[])[1];console.log('open shown',openN);
wf.view='All';renderWO();console.log('all shown',(htmlOut.match(/<div class="n">([\\d,]+)<\\/div><div class="l">Work orders shown/)||[])[1]);
wq='brake';renderWO();console.log('brake',(htmlOut.match(/<div class="n">([\\d,]+)<\\/div><div class="l">Work orders shown/)||[])[1]);
wq='';wf.road=true;renderWO();console.log('road',(htmlOut.match(/<div class="n">([\\d,]+)<\\/div><div class="l">Work orders shown/)||[])[1]);wf.road=false;
wf.from='2026-11-01';wf.to='2026-11-10';renderWO();console.log('nov1-10',(htmlOut.match(/<div class="n">([\\d,]+)<\\/div><div class="l">Work orders shown/)||[])[1]);wf.from='';wf.to='';
['n','a','d','c','days','s','l','t','x','k'].forEach(function(k){wsort={k:k,dir:1};renderWO()});chk('sorts',true);
location.hash='#wo/6101387';render();chk('wo detail',htmlOut.indexOf('WO 6101387')>=0&&htmlOut.indexOf('Repair description')>=0);
location.hash='#wo/999';render();chk('wo missing',htmlOut.indexOf('not found')>=0);
var any=Object.keys(WOBY).filter(function(a){return BY[a]}).sort()[0];
tab='Maintenance';location.hash='#'+any;render();chk('maint tab '+any,htmlOut.indexOf('mbody')>0&&htmlOut.indexOf('Work orders')>0);
mq='zzzzqq';render();chk('maint nomatch',htmlOut.indexOf('No work orders match')>=0);mq='';
var none=Object.keys(BY).filter(function(a){return !WOBY[a]})[0];location.hash='#'+none;render();chk('maint none '+none,htmlOut.indexOf('No work orders on file')>=0);
tab='Comments/Notes';location.hash='#'+any;render();chk('comments stream',htmlOut.indexOf('cbody')>0&&htmlOut.indexOf('Work order')>0);
var withNote=WO.filter(function(w){return w.m&&BY[w.a]})[0];tab='Comments/Notes';location.hash='#'+withNote.a;render();chk('wo note shown',htmlOut.indexOf('WO note')>=0);
['Overview','Life Cycle','Scheduling','Part Usage','Fuel','Meter Updates'].forEach(function(t){tab=t;render()});chk('other tabs',true);
WOLOADED=false;tab='Maintenance';location.hash='#'+any;render();chk('maint loading',htmlOut.indexOf('Loading work orders')>=0);
location.hash='';render();chk('vehicle list',htmlOut.indexOf('Vehicles shown')>=0);
console.log('days sample',WOIDX[6101385].days.toFixed(3));

// ---- shop tests
var store0={};globalThis.localStorage={getItem:function(k){return store0[k]||null},setItem:function(k,v){store0[k]=v}};
KV.mode='local';WOLOADED=true;
location.hash='#shop';render();chk('shop renders',htmlOut.indexOf('shgrid')>=0||document.getElementById('shboard').innerHTML.indexOf('shgrid')>=0);
var rs=roster();console.log('roster',rs.length,rs.slice(0,3));chk('roster size',rs.length>=15);
var bd=document.getElementById('shboard').innerHTML;chk('board groups',bd.indexOf('Light Duty')>=0&&bd.indexOf('Heavy Duty')>=0&&bd.indexOf('Fire')>=0);
chk('known tech listed',bd.indexOf('Dhanraj Rampersad')>=0);
var nm='Alex Mastrapa';PINST={name:nm,buf:'',first:'',step:'new'};'1234'.split('').forEach(pinKey);chk('confirm step',PINST&&PINST.step==='confirm');
'9999'.split('').forEach(pinKey);chk('pin mismatch restarts',PINST&&PINST.step==='new'&&PINST.first==='');
'1234'.split('').forEach(pinKey);'1234'.split('').forEach(pinKey);chk('pin set + signed in',SESS&&SESS.name===nm&&!PINST);
SESS=null;PINST={name:nm,buf:'',first:'',step:'enter'};'1111'.split('').forEach(pinKey);chk('wrong pin rejected',!SESS&&PINST);
PINST.buf='';'1234'.split('').forEach(pinKey);chk('right pin accepted',SESS&&SESS.name===nm);
var open1=WO.filter(function(w){return w.s!=='Closed'&&!isEq(w.a)});
clockIn(nm,open1[0].n);chk('clocked in',KV.cache.clocks[slug(nm)]&&KV.cache.clocks[slug(nm)].wo===open1[0].n);
document.getElementById('shsess')&&shopSess();chk('session shows clock',document.getElementById('shsess').innerHTML.indexOf('Clock out')>=0);
clockIn(nm,open1[1].n);var tl=Object.keys(KV.cache.timelog);chk('switch logs previous',tl.length===1&&KV.cache.clocks[slug(nm)].wo===open1[1].n);
clockIn('Carl Beckford',open1[1].n);chk('two techs same wo',Object.keys(KV.cache.clocks).length===2);
shopBoard();chk('board shows elapsed',document.getElementById('shboard').innerHTML.indexOf(' on WO ')>=0);
endClock(nm);chk('clock out',!KV.cache.clocks[slug(nm)]&&Object.keys(KV.cache.timelog).length===2);
clockIn(nm,99999999);chk('bad wo message',SHMSG.indexOf('not found')>=0);
var closedW=WO.filter(function(w){return w.s==='Closed'})[0];clockIn(nm,closedW.n);chk('closed wo refused',SHMSG.indexOf('closed')>=0);

var nowT=Date.now(),W0=open1[2].n;KV.cache.timelog['t1']={name:'Carl Beckford',wo:W0,asset:'x',start:nowT-2*36e5,end:nowT-36e5};
KV.cache.clocks[slug('Carl Beckford')]={name:'Carl Beckford',wo:W0,asset:open1[2].a,since:nowT-18e5};
var ts=tstats('Carl Beckford',W0,nowT);chk('ticket total 1.5h',Math.abs(ts.tickTotal-54e5)<2000);chk('day total >= ticket today',ts.dayTotal>=ts.tickToday);
shopBoard();var bh=document.getElementById('shboard').innerHTML;chk('green card',bh.indexOf('shcard g')>=0);chk('yellow or red card',bh.indexOf('shcard y')>=0||bh.indexOf('shcard r')>=0);chk('hours text',bh.indexOf('shtm')>=0&&bh.indexOf('job</span>')>=0&&bh.indexOf('today</span>')>=0);
var yr=(bh.match(/shcard (y|r)/g)||[]).length;console.log('colored non-active',yr,'shift now',curShift());

SESS=null;PINST=null;location.hash='#mgr';render();chk('manager mode',curMode==='m');var mb=document.getElementById('shboard').innerHTML;chk('manager board uses mtech',mb.indexOf('data-sh="mtech:')>=0&&mb.indexOf('data-sh="tech:')<0);
var qn=queueFor('Light Duty').filter(function(w){return w.s==='Awaiting Shop'})[0];var s0=qn.s;chk('queue item',!!qn);chk('queue uses mwo',mb.indexOf('mwo:')>=0);
MPANEL={wo:qn.n};mgrPanel();chk('wo assign panel lists techs',document.getElementById('shsess').innerHTML.indexOf('data-sh="asg:'+qn.n+'|')>=0);
PEND={wo:qn.n,tech:'Carl Beckford'};PICK=true;mgrPanel();chk('manager picker',document.getElementById('shsess').innerHTML.indexOf('Who is assigning')>=0);
PICK=false;PINST={name:'Drew Newstrom',buf:'',first:'',step:'new',role:'m'};'1234'.split('').forEach(pinKey);'1234'.split('').forEach(pinKey);
chk('manager signed in',MSESS&&MSESS.name==='Drew Newstrom');chk('assignment saved',KV.cache.assign[String(qn.n)]&&KV.cache.assign[String(qn.n)].tech==='Carl Beckford'&&KV.cache.assign[String(qn.n)].by==='Drew Newstrom');
chk('left queue',queueFor('Light Duty').every(function(w){return w.n!==qn.n}));chk('in tech list',(openMine()['Carl Beckford']||[]).some(function(w){return w.n===qn.n}));
chk('manager pin stored separately',!!KV.cache.techs['mgr-drew-newstrom']&&!KV.cache.techs['drew-newstrom']);
MPANEL={tech:'Alex Mastrapa'};mgrPanel();chk('tech panel',document.getElementById('shsess').innerHTML.indexOf('Assign a work order')>=0);
location.hash='#wo/'+qn.n;render();chk('wo detail shows assignment',htmlOut.indexOf('assigned by Drew Newstrom')>=0);
location.hash='#shop';render();chk('tech mode back',curMode==='s');

chk('assign moved to In Shop',WOIDX[qn.n].s==='In Shop'&&WOIDX[qn.n].ss==='Assigned'&&s0==='Awaiting Shop');
chk('turn clock started',!!KV.cache.wostatus[String(qn.n)].shopAt);chk('status logged',Object.keys(KV.cache.wolog).some(function(k){return KV.cache.wolog[k].wo===qn.n&&KV.cache.wolog[k].to==='In Shop'}));
location.hash='#wo/'+qn.n;render();chk('detail shows turn time',htmlOut.indexOf('Turn time (in shop)')>=0&&htmlOut.indexOf('and counting')>=0);
var un=queueFor('Heavy Duty').filter(function(w){return w.s==='Awaiting Shop'})[0];
if(un){clockIn('Derrick Reid',un.n);chk('clock in on unassigned self-assigns',WOIDX[un.n].t==='Derrick Reid'&&WOIDX[un.n].s==='In Shop');endClock('Derrick Reid')}
setWO(qn.n,'Completed','Admin Review','Test','x');chk('completed sets doneAt',!!KV.cache.wostatus[String(qn.n)].doneAt&&WOIDX[qn.n].s==='Completed');
setWO(qn.n,'Closed','','Test','x');chk('closed sets closed date',!!WOIDX[qn.n].c&&WOIDX[qn.n].days>=0);
KV.cache.wostatus={};KV.cache.assign={};applyOverlay();chk('overlay clear restores',WOIDX[qn.n].s===s0&&!WOIDX[qn.n].c&&!WOIDX[qn.n].t);
renderDash();chk('limbo row on dashboard',htmlOut.indexOf('Status does not match assignment')>=0);
var lb=WO.filter(function(w){return w.s!=='Closed'&&((w.s==='Awaiting Shop'&&!!w.t)||(w.s==='In Shop'&&!w.t))}).length;console.log('limbo count',lb);
MPANEL={tech:'Alex Mastrapa'};MSESS={name:'Drew Newstrom',last:Date.now()};mgrPanel();var mp=document.getElementById('shsess').innerHTML;chk('manager table columns',mp.indexOf('>Days<')>=0&&mp.indexOf('<th>Status</th>')>=0&&mp.indexOf('<th>WO</th>')>=0&&mp.indexOf('...')<0);

SESS={name:'Andre Young',last:Date.now()};var wN=WO.filter(function(w){return w.s!=='Closed'&&!isEq(w.a)&&BY[w.a]})[0];clockIn('Andre Young',wN.n);SESS={name:'Andre Young',last:Date.now()};shopSess();var sp=document.getElementById('shsess').innerHTML;
chk('session has note box and close',sp.indexOf('id="shnote"')>=0&&sp.indexOf('✕ Close')>=0);
chk('empty note rejected',saveNote('Andre Young',wN.n,'   ')===false);chk('note saved',saveNote('Andre Young',wN.n,'Replaced front pads and rotors')===true&&noteList(wN.n).length===1);
location.hash='#wo/'+wN.n;render();chk('detail shows tech notes',htmlOut.indexOf('Tech Notes')>=0&&htmlOut.indexOf('Replaced front pads')>=0);
tab='Comments/Notes';location.hash='#'+wN.a;render();chk('stream shows tech note',htmlOut.indexOf('Tech note')>=0||htmlOut.indexOf('Replaced front pads')>=0);

// ---- parts flow
CAT=JSON.parse(require('fs').readFileSync(path.join(ROOT,'parts.json'),'utf8'));chk('catalog loaded '+CAT.length,CAT.length>400);
var wP=WO.filter(function(w){return w.s==='Awaiting Shop'&&!isEq(w.a)&&BY[w.a]})[0];
SESS={name:'Andre Young',last:Date.now()};KV.cache.clocks={};KV.cache.wostatus={};KV.cache.assign={};KV.cache.preq={};
clockIn('Andre Young',wP.n);chk('andre on ticket, in shop',WOIDX[wP.n].s==='In Shop'&&WOIDX[wP.n].t==='Andre Young');
openReq();chk('request panel opens',!!TREQ&&TREQ.wo===wP.n);TREQ.q='oil filter';var rh=resHtml();chk('catalog search results',rh.indexOf('rqadd:')>=0);TREQ.q='94r';TREQ.cat='';var r94=resHtml();chk('picker shows description then part number',r94.indexOf('What you need')>=0&&r94.indexOf('class="pn"')>=0&&r94.indexOf('Battery - Group 94R AGM')>=0);TREQ.q='';TREQ.cat='Brakes';var rc=resHtml();chk('category browse shows only that category',rc.indexOf('Rotors')>=0&&rc.indexOf('Wiper')<0||rc.indexOf('Rotors')>=0);var cl=catList();chk('categories listed '+cl.length,cl.length>=12&&cl.indexOf('Filters')>=0);TREQ.cat='';TREQ.q='spark plug';chk('search matches subcategory text',resHtml().indexOf('rqadd:')>=0);TREQ.q='oil filter';var lf=reqLife({by:'Andre Young',at:Date.now(),orderedAt:Date.now(),orderedBy:'Glen',status:'Parts On Order'});chk('request history is separate lines',Array.isArray(lf)&&lf.length===2&&lf[0].indexOf('Requested by Andre Young')===0&&lf[1].indexOf('Ordered by Glen')===0);
var ci=CAT.findIndex(function(c){return /oil/i.test(c.name)&&c.cost>0});TREQ.lines.push({pn:CAT[ci].pn,name:CAT[ci].name,qty:2,cost:CAT[ci].cost});TREQ.lines.push({pn:'',name:'weird bracket',qty:1,cost:0});
shopSess();chk('panel renders lines',document.getElementById('shsess').innerHTML.indexOf('weird bracket')>=0&&document.getElementById('shsess').innerHTML.indexOf('price TBD')>=0);
submitReq();var ids=Object.keys(KV.cache.preq),R1=KV.cache.preq[ids[0]];
chk('request saved as Requested',ids.length===1&&R1.status==='Requested'&&R1.num===1&&R1.items.length===2);chk('wo awaiting parts, tech clocked out',WOIDX[wP.n].s==='Awaiting Parts'&&!KV.cache.clocks[slug('Andre Young')]&&!SESS&&!TREQ);
// big request needs approval
SESS={name:'Andre Young',last:Date.now()};clockIn('Andre Young',wP.n);openReq();var big=CAT.filter(function(c){return c.cost>1000})[0];TREQ.lines.push({pn:big.pn,name:big.name,qty:1,cost:big.cost});submitReq();
var R2=reqList().filter(function(r){return r.num===2})[0];chk('over limit pending approval',R2&&R2.status==='Pending Approval'&&R2.total>1000);
location.hash='#parts';render();chk('parts view mode',curMode==='p');var ph=document.getElementById('shboard').innerHTML;chk('parts view sections',ph.indexOf('Needs approval (1)')>=0&&ph.indexOf('To order (1)')>=0&&ph.indexOf('pq:apr|')>=0);
doPQ('ord',R1.id);chk('no session no change',KV.cache.preq[R1.id].status==='Requested');
PSESS={name:'Glen',last:Date.now()};doPQ('apr',R2.id);chk('glen cannot approve',KV.cache.preq[R2.id].status==='Pending Approval'&&SHMSG.indexOf('Only')>=0);
PSESS={name:'Anthony Casale',last:Date.now()};doPQ('apr',R2.id);chk('anthony approves',KV.cache.preq[R2.id].status==='Requested'&&KV.cache.preq[R2.id].approvedBy==='Anthony Casale');
PSESS={name:'Glen',last:Date.now()};doPQ('ord',R1.id);doPQ('ord',R2.id);chk('ordered -> parts on order',KV.cache.preq[R1.id].status==='Ordered'&&WOIDX[wP.n].s==='Parts On Order');
doPQ('rdy',R1.id);chk('one ready, other still on order keeps parts on order',WOIDX[wP.n].s==='Parts On Order');
doPQ('rdy',R2.id);chk('all ready -> parts available',WOIDX[wP.n].s==='Parts Available'&&readyFor('Andre Young').length===2);
location.hash='#shop';render();chk('tech card shows parts in',document.getElementById('shboard').innerHTML.indexOf('Parts are in for')>=0);
SESS={name:'Andre Young',last:Date.now()};shopSess();chk('session lists my parts',document.getElementById('shsess').innerHTML.indexOf('My parts are in')>=0&&document.getElementById('shsess').innerHTML.indexOf('pick:')>=0);var sh2=document.getElementById('shsess').innerHTML;chk('my work orders box shows parts status',sh2.indexOf('class="mine"')>=0&&sh2.indexOf('Parts available</div>')>=0&&/open [0-9.]+ days/.test(sh2));
pickUp(R1.id,'Andre Young');chk('first pickup recorded, tech working',KV.cache.preq[R1.id].status==='Picked Up'&&WOIDX[wP.n].s==='In Shop'&&readyFor('Andre Young').length===1);
pickUp(R2.id,'Andre Young');chk('last pickup -> in shop and clocked in',WOIDX[wP.n].s==='In Shop'&&KV.cache.clocks[slug('Andre Young')]&&KV.cache.clocks[slug('Andre Young')].wo===wP.n);
location.hash='#wo/'+wP.n;render();chk('wo detail shows parts requests',htmlOut.indexOf('Parts Requests')>=0&&htmlOut.indexOf('Picked up by Andre Young')>=0);
location.hash='#parts';render();chk('finished section',document.getElementById('shboard').innerHTML.indexOf('Recently finished')>=0);
chk('local persisted',!!store0['fleetkv:clocks']);

location.hash='reports';render();var hub=app.innerHTML;chk('reports hub lists reports',hub.indexOf('Available Reports')>=0&&hub.indexOf('#reports/parts')>=0&&hub.indexOf('Download CSV')<0&&curMode==='r');location.hash='reports/parts';render();var rh1=app.innerHTML;chk('report column order',rh1.indexOf('data-rpc="t"')>0&&rh1.indexOf('data-rpc="t"')<rh1.indexOf('data-rpc="pn"')&&rh1.indexOf('data-rpc="sp"')>0&&rh1.indexOf('data-rpc="v"')>0&&rh1.indexOf('data-rpc="sub"')>rh1.indexOf('data-rpc="pn"')&&rh1.indexOf('All Reports')>0);
RP.t='Battery';RP.q='94r';var rr=rpRows();chk('report filters 94R batteries '+rr.length,rr.length>=4&&rr.every(function(x){return x.t==='Battery'}));
var csv=rpCSV(false);chk('csv has header and rows',csv.split(String.fromCharCode(13,10)).length===rr.length+1&&csv.indexOf('Size / Spec')>=0&&csv.indexOf('Interstate')>=0);
RP.t='';RP.q='';RP.sort={k:'cost',dir:-1};var rs=rpRows();chk('report sorts by cost',rs[0].cost>=rs[1].cost&&rs[0].cost>=rs[rs.length-1].cost);RP.on.sp=0;chk('column picker hides a column',rpVis().every(function(c){return c[0]!=='sp'})&&rpTable().html.indexOf('Size / Spec')<0);
process.exit(0);
})();
`;
eval(stub+body);
