// Builds replacement_plan.json (vehicles only) from a Collective Data "Fleet Plan" CSV export.
// Vehicles are assets like V10060. Fleet Equipment (any other asset) and Non Targeted assets (Z then a letter) are left out.
// The equipment plan is separate. See equipment_plan.json.
// Usage: node tools/build_plan.js path/to/FTL_Fleet_Plan.csv
// Year columns in the export are fiscal years (FY runs Oct 1 to Sep 30, named for the year it ends).
var fs=require('fs'),path=require('path');
var src=process.argv[2];if(!src){console.log('Usage: node tools/build_plan.js FleetPlan.csv');process.exit(1)}
var text=fs.readFileSync(src,'utf8').replace(/^﻿/,'');
function parse(t){var rows=[],r=[],f='',q=false,i,c;for(i=0;i<t.length;i++){c=t[i];
  if(q){if(c==='"'){if(t[i+1]==='"'){f+='"';i++}else q=false}else f+=c}
  else if(c==='"')q=true;else if(c===','){r.push(f);f=''}
  else if(c==='\n'||c==='\r'){if(c==='\r'&&t[i+1]==='\n')i++;r.push(f);f='';rows.push(r);r=[]}
  else f+=c}
  if(f!==''||r.length){r.push(f);rows.push(r)}return rows}
var rows=parse(text),hi=-1,i;
for(i=0;i<rows.length;i++){if(rows[i][0]==='Asset'){hi=i;break}}
if(hi<0){console.log('No header row starting with Asset');process.exit(1)}
var h=rows[hi],ix={};h.forEach(function(n,k){ix[n]=k});
var y0=ix['2026'],years=[];h.forEach(function(n,k){if(/^\d{4}$/.test(n)&&k>=y0)years.push(+n)});
function s(r,n){return String(r[ix[n]]==null?'':r[ix[n]]).trim()}
function num(v){v=String(v||'').replace(/[$,\s]/g,'');return v===''||isNaN(+v)?0:+v}
var sets={veh:{rows:[],tot:years.map(function(){return 0}),file:'data/replacement_plan.json'}},skipped=0;
rows.slice(hi+1).forEach(function(r){
  if(!r[0]||!String(r[0]).trim())return;
  var asset=String(r[0]).trim(),set=/^V\d+$/i.test(asset)?sets.veh:null;
  if(!set){skipped++;return}
  var c=years.map(function(y,k){return Math.round(num(r[ix[String(y)]]))});
  c.forEach(function(v,k){set.tot[k]+=v});
  set.rows.push({a:asset,y:s(r,'Year'),mk:s(r,'Make'),md:s(r,'Model'),dp:s(r,'Department'),dv:s(r,'Division'),
    cl:s(r,'Class Code'),pd:s(r,'Purchase Date'),pc:Math.round(num(r[ix['Capital Cost']])),pf:+s(r,'Purch Fiscal Year')||0,
    ey:+s(r,'Expected Replacement Year')||0,el:+s(r,'Expected Life (Yrs.)')||0,mi:Math.round(num(r[ix['Miles']])),
    lm:Math.round(num(r[ix['Last Yr Maint Cost']])),c:c});
});
var run=(text.match(/Run Date:\s*([\d\/]+)/)||[])[1]||'';
Object.keys(sets).forEach(function(k){var st=sets[k];
  fs.writeFileSync(path.join(__dirname,'..',st.file),JSON.stringify({run:run,years:years,rows:st.rows}));
  console.log(st.file,'rows',st.rows.length,'totals',st.tot.join(' '))});
console.log('years',years[0]+'-'+years[years.length-1],'run',run,'non-vehicle assets skipped',skipped);
