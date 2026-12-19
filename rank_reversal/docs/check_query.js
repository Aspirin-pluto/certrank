const fs=require('fs'),assert=require('assert')
let script=fs.readFileSync(require('path').join(__dirname,'margins.html'),'utf8').split('<script>')[1].split('</script>')[0]
const els={}
class Option{constructor(text,value){this.value=value;this.text=text}}
const document={getElementById(id){return els[id]??=({replaceChildren(...options){this.value=options[0].value},set value(x){this.v=String(x)},get value(){return this.v}})}}
eval(script+
"assert.equal(el('t').textContent,257);el('quota').onclick();assert.equal(el('lp').textContent,287);assert.equal(el('i').textContent,288);el('six').onclick();assert.equal(el('lp').textContent,288);el('reset').onclick();"+
" \n assert.equal(el('l').textContent,293);assert(el('quick').textContent.includes('差 2 条'));el('near').onclick();assert.equal(el('t').textContent,256);assert(el('quick').textContent.includes('差 1 条'));el('inside').onclick();assert.equal(el('t').textContent,257);assert(el('quick').textContent.includes('差 1 条'));el('six').onclick();assert.equal(el('t').textContent,288);assert(el('quick').textContent.includes('差 0 条'));el('reset').onclick();assert.equal(el('t').textContent,291);el('one').onclick();assert.equal(el('l').textContent,254);assert.equal(el('t').textContent,254);let count=0;"+
"for(let key of keys){let [y,c,a,b]=key.split(',');el('y').value=y;el('c').value=c;setup(a+','+b);el('miss').onclick();assert.equal(Number(el('l').textContent)-Number(el('t').textContent),Math.max(...rows.map(t=>t[5]-t[4])));el('peak').onclick();assert.equal(Number(el('t').textContent)-Number(el('k').textContent),Math.max(...rows.map(t=>t[4]-t[2])));"+
"for(const t of rows){for(let u of [t[0],t[1]-1]){enter(u);assert.equal(el('k').textContent,t[2]);assert.equal(el('i').textContent,t[3]);assert.equal(el('t').textContent,t[4]);assert.equal(el(\x27l\x27).textContent,t[5]);assert.equal(el(\x27h\x27).textContent,m-t[4]);count++;}}enter(k1);assert.equal(el('t').textContent,'—')} console.log('PASS',keys.length,'domains',count,'cost queries and all right-open endpoints');"+
"let checks=0;for(let [id,list] of Object.entries(cuts)){let [y,c,a,b]=id.split(',');el('y').value=y;el('c').value=c;setup(a+','+b);for(let [l,h,i,t] of list){if(t>l){enter(t-1);assert.equal(el('lp').textContent,i-1);checks++}if(t<h){enter(t);assert.equal(el('lp').textContent,i);checks++}}}assert.equal(checks,6472);console.log('PASS',checks,'LP endpoint queries');el('reset').onclick();setup('0,1');el('eps').value='41.6198';show();assert.equal(el('t').textContent,317);el('eps').value='41.619800005';show();assert.equal(el('t').textContent,318);el('reset').onclick();" +  `
let probes=0, thresholds=0, interior=0, absent=0, certified=0, retrospective=0, missed=0;
assert.equal(Object.keys(pathCaps).length,102);
assert.deepEqual(Object.keys(pathCaps).sort(),Object.keys(cuts).sort());
for(const id of keys){
 const [y,c,a,b]=id.split(',');
 el('y').value=y;el('c').value=c;setup(a+','+b);
 const series=pathCaps[id];
 if(!series){
   assert(c==='300'||y==='20260');
   enter(k0);assert.equal(el('kp').textContent,'—');assert.equal(el('lp').textContent,'—');
   assert(el('pathStatus').textContent.includes('未计算'));absent++;continue;
 }
 assert(c==='60'&&(y==='2025'||y==='2026'));
 const [first,...P]=series;
 assert.equal(P.length,m-first+1);assert.equal(P[P.length-1],k1);
 assert(P.every((v,j)=>v>=k0&&(!j||P[j-1]<=v)));
 thresholds+=P.length;
 const testPoints=new Set();
 for(const [l,h,,ki] of rows){
   testPoints.add(l);testPoints.add(h-1);
   const cap=P[ki-first];
   if(l<cap&&cap<h)interior++;
 }
 for(const p of P){
   if(p>k0)testPoints.add(p-1);
   if(p<k1)testPoints.add(p);
 }
 for(const v of testPoints){
   // Independently minimise the size over ALL stored path thresholds.
   const direct=first+P.findIndex(p=>p>v);
   enter(v);
   const ki=Number(el('i').textContent),opt=Number(el('t').textContent);
   assert.equal(el('kp').textContent,direct);
   assert(ki<=opt&&opt<=direct&&direct<=ki+1);
   if(direct===ki){certified++;assert(el('pathStatus').textContent.includes('无需精确搜索'))}
   else if(direct===opt){retrospective++;assert(el('pathStatus').textContent.includes('事后对照'))}
   else missed++;
   const t=Number(el('l').textContent), b=Number(el('lp').textContent);
   const d=decide(ki,t,direct,b);
   assert.equal(d.tails==='optimal',t===ki);
   assert.equal(d.tails==='path',direct<t);
   assert.equal(d.proof!=='open',Math.min(t,direct,b+1)===ki);
   assert.equal(d.tails==='open',ki<t&&direct===t&&b===ki);
   if(d.proof!=='open')assert.equal(ki,opt);
   if(d.tails==='path'||d.tails==='lp')assert(opt<t);
   assert.equal(el('quick').textContent,d.quick);
   assert((el('proof').textContent+el('pathStatus').textContent).includes(d.reason));
   probes++;
 }
 enter(k1);assert.equal(el('kp').textContent,'—');assert.equal(el('pathStatus').textContent,'');
}
assert.equal(absent,145);assert.equal(thresholds,11576);assert.equal(interior,544);
assert(certified>0&&retrospective>0&&missed>0);
el('near').onclick();assert.equal(el('kp').textContent,256);
el('inside').onclick();assert.equal(el('kp').textContent,257);
for(const [s,k] of [['1.226625119999',256],['1.22662512',257],['1.22811256',257]]){
 el('eps').value=s;show();assert.equal(el('kp').textContent,k);
}
el('eps').value='';show();assert.equal(el('kp').textContent,'—');
assert.equal(el('proof').textContent,'');assert.equal(el('quick').textContent,'');
function checkSatsuma(k){
 assert.equal(el('y').value,'2026');assert.equal(el('c').value,'60');assert.equal(el('pair').value,'9,10');
 assert.deepStrictEqual(['k','lp','i','kp','l','t'].map(id=>Number(el(id).textContent)),[257,257,257,258,258,k]);
 assert(el('quick').textContent.includes('无法确定 Tails'));
 assert(el('proof').textContent.includes('仍待确定'));
 assert(el('verdict').textContent.includes(k===257?'Tails 多披露 1 条':'Tails 最短'));
 assert(el('plot').innerHTML.includes('1.35355 秒 · 最少条数从 257 升至 258'));
}
for(const [button,s,k] of [['before','1.352',257],['jump','1.35355',258],['after','1.354',258]]){
 el('y').value=2025;el('c').value=300;setup();
 assert(!el('plot').innerHTML.includes('1.35355 秒'));
 el(button).onclick();assert.equal(el('eps').value,s);checkSatsuma(k);
}
for(const [s,k] of [['1.35105',257],['1.353549999999',257],['1.35355',258],['1.354962557499',258]]){
 el('eps').value=s;show();checkSatsuma(k);
}
el('eps').value='1.3549625575';show();assert.equal(el('i').textContent,258);
assert(el('quick').textContent.includes('已证明 Tails 最短'));
el('near').onclick();assert(el('quick').textContent.includes('找到更短清单'));
el('inside').onclick();assert(el('quick').textContent.includes('无法确定 Tails'));
// Include valid decision branches even when absent from the archived tables.
for(const [i,t,p,b,tails,proof] of [
 [20,20,21,20,'optimal','tails'],[20,21,21,19,'lp','lp'],
 [20,22,21,20,'path','open'],[20,22,21,19,'path','lp'],
 [20,22,null,null,'bound','open'],[20,21,null,null,'open','open']
]){
 const d=decide(i,t,p,b);assert.equal(d.tails,tails);assert.equal(d.proof,proof);
}
console.log('PASS Satsuma buttons, strict 1.35355 s breakpoint, Tails decisions and independent optimum certificates');
el('reset').onclick();
console.log('PASS',thresholds,'path thresholds,',probes,'path queries,',interior,'interior cuts and',absent,'unavailable domains');
`)
