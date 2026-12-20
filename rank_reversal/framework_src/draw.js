// Figure 2. Rebuild the vector artwork with node draw.js.
const {add,save}=require('./art/base'), person=require('./art/people');
const assert=require('node:assert/strict'), data=require('./flow.json');
const W=1520,H=1208;
const ink='#203341',edge='#354752',slate='#405866',blue='#205b8a',navy='#254d71', sky='#e0effb',orange='#a9441f',peach='#ffebd9',green='#116550',mint='#d2f1e4',gold='#ffd16b',brown='#92531e',purple='#614473',lilac='#f0eaf7',red='#aa3835',hair='#95a7ac',white='#ffffff',teal='#297b71';
const paper=['#f0f8ef','#fff9eb','#f9f8fc','#eff6fb'];
const group=id=>add('<g id="'+id+'">'), end=()=>add('</g>');
const num=x=>Math.round(x*1000)/1000;
function box(x,y,w,h,f=white,c=edge,s=2,r=6){
 add('<rect x="'+num(x)+'" y="'+num(y)+'" width="'+num(w)+'" height="'+num(h)+'" fill="'+f+'" stroke="'+c+'" stroke-width="'+s+'" rx="'+r+'"/>')
}
function curve(d,c=ink,s=2,f='none',dots=''){add('<path d="'+d+'" fill="'+f+'" stroke="'+c+'" stroke-width="'+s+'"'+(dots?' stroke-dasharray="'+dots+'"':'')+'/>')}
const ln=(x,y,u,v,c=edge,s=2,d='')=>curve('M'+num(x)+' '+num(y)+'L'+num(u)+' '+num(v),c,s,'none',d);
const dot=(x,y,r,f,c='none',sw=0)=>add('<circle cx="'+num(x)+'" cy="'+num(y)+'" r="'+r+'" stroke="'+c+'" stroke-width="'+sw+'" fill="'+f+'"/>');
const it=t=>'<tspan font-family="Lora,Georgia,serif" font-style="italic">'+t+'</tspan>';
const sb=t=>'<tspan dy="7" font-size="80%">'+t+'</tspan><tspan dy="-7">&#8203;</tspan>';
const sup=t=>'<tspan dy="-11" font-size="77%">'+t+'</tspan><tspan dy="11">&#8203;</tspan>';
const ep=it('ε'),p=it('p'),q=it('q'),S=it('S'),star=it('k')+sup('∗');
const text=(x,y,t,size=30,c=ink,wt=600,anchor='middle',ser=false)=>{
 add('<text x="'+num(x)+'" y="'+num(y+size*.337)+'" text-anchor="'+anchor+'" font-family="'+(ser?'Lora,Georgia,serif':'IBM Plex Sans,Arial,sans-serif')+'" font-style="'+(ser?'italic':'normal')+'" font-size="'+size+'" font-weight="'+wt+'" fill="'+c+'">'+t+'</text>')
};
const title=(x,y,t,z=37,c=ink,an='middle')=>text(x,y,t,z,c,700,an,true);
const label=(x,y,t,z=30,c=ink,an='middle')=>text(x,y,t,z,c,600,an);
const bold=(x,y,t,z=30,c=ink,an='middle')=>text(x,y,t,z,c,700,an);
const light=(x,y,t,z=29,c=slate,an='middle')=>text(x,y,t,z,c,500,an);
function arrow(x,y,u,v,c=slate,th=3.5,w=13){
 let dx=u-x,dy=v-y,d=Math.hypot(dx,dy);dx/=d;dy/=d;
 let xx=u-w*dx,yy=v-w*dy;
 ln(x,y,xx,yy,c,th);
 curve('M'+u+' '+v+' L'+(xx-.51*w*dy)+' '+(yy+.51*w*dx)+' L'+(xx+.51*w*dy)+' '+(yy-.51*w*dx)+'Z',c,1.4,c);
}
function bridge(x,y,angle=0,fill='#ffcf72',c='#464034',len=57){
 add('<g transform="translate('+x+' '+y+') rotate('+angle+')">');
 curve('M0 -4 H'+(len-19)+' V-12 L'+len+' 0 L'+(len-19)+' 12 V4 H0Z',c,2.5,fill);end()
}
function diamond(x,y,r=13){
 curve('M'+(x-r)+' '+y+'l'+r+' '+(-r)+'l'+r+' '+r+'l'+(-r)+' '+r+'Z',ink,2.6,gold);
 ln(x-r*.48,y,x,y-r*.48,'#fffbe5',2.6);
}
function check(x,y,ok=true,s=1){
 add('<g transform="translate('+x+' '+y+') scale('+s+')">');
 curve(ok?'M-10 0L-3 7L11 -9':'M-8 -8L8 8M-8 8L8 -8',ok?green:red,5);end()
}
function clip(x,y,s=1){
 add('<g transform="translate('+x+' '+y+') scale('+s+')">');
 box(-29,-36,59,78,'#c7d2dd',ink,3.2,5);
 box(-23,-30,47,65,'#fffefa',ink,2.1,2);
 box(-12,-42,25,12,'#eec277',ink,2.8,3);
 [-14,0,14].forEach((y,i)=>{
 curve('M-17 '+y+'l3 3 6 -7',green,2.6);ln(-3,y,15,y,i===0?blue:i===1?orange:slate,3.2);
 });end()
}
function timer(x,y,c){
 add('<g transform="translate('+x+' '+y+')">');
 box(-6,-22,12,5,c,c,1,2);ln(0,-19,0,-14,c,3);ln(10,-12,13,-16,c,3);
 dot(0,1,16,white,c,2.5);
 for(let a=0;a<4;a++){let q=a*Math.PI/2;ln(12*Math.cos(q),1+12*Math.sin(q),10*Math.cos(q),1+10*Math.sin(q),c,2.1)}
 curve('M-6 -4 L0 1 L5 -7',c,2.5);dot(0,1,2.5,c);end()
}
function banner(iconX,y,icon,titleX,t,xDiv,u,c,sz=35){
 if(icon==='clipboard')clip(iconX,y,.62);else person(icon,iconX-32,y-32,62)
 title(titleX,y,t,sz,ink,'start');ln(xDiv,y-17,xDiv,y+20,c,2.4);
 title(xDiv+25,y,u,32,c,'start')
}
box(0,0,W,H,white,'none',0,0);
const h=it('h'),m=it('m'),kc=it('k'),ki=kc+sb('I'),kp=kc+sb('P'), wi=it('W'),wm=wi+sb('−'),wp=wi+sb('+'),K=it('K'), c0=it('c');
const accent='#0b7764', lineGrey='#859da8', plum='#73528c',lightBlue='#e7f2fc';
function badge(x,y,a,z=45){
 const c=a==='A'?blue:orange;
 box(x-z*.58,y-z/2,z*1.16,z,c,c,1.5,a==='A'?z*.52:z*.13);title(x,y-1,a,z*.77,white)
}
function shield(x,y,z){
 add('<g transform="translate('+x+' '+y+') scale('+z+')">');
 curve('M0 -30L26 -21V0Q24 19 0 32Q-24 19 -26 0V-21Z',ink,2.7,'#a1dabc');
 curve('M0 -23L20 -16V0Q18 15 0 25Q-18 15 -20 0V-16Z',white,1.9,green);
 curve('M-11 -1L-4 6L11 -10',white,4.2);end()
}
function mask(x,y,s,w,ht,outline='#7992a0',fill=accent,gap=2){
 const cell=(w-gap*(s.length-1))/s.length;
 [...s].forEach((v,i)=>{
   const xx=x+i*(cell+gap);
   box(xx,y-ht*.5,cell,ht,v==='1'?fill:white,v==='1'?green:outline,1.65,Math.min(4,cell/7));
   if(v==='1'&&cell>13){ln(xx+cell*.29,y+ht*.19,xx+cell*.71,y-ht*.19,'#a6e3ce',1.7)}
 })
}
function pin(x,y,moves,c=navy){
 if(moves){arrow(x-8,y,x-32,y,c,3,10);arrow(x+8,y,x+32,y,c,3,10);dot(x,y,8,white,c,3)}
 else {dot(x,y,8,c);ln(x,y-9,x,y-17,c,3.3);ln(x-6,y-17,x+6,y-17,c,3.3)}
}
function track(y,mode,pMoves,qMoves){
 label(24,y+1,mode,29,ink,'start');
 const xp=199,xq=qMoves?311:355;
 ln(148,y,355,y,'#829894',2.5);ln(148,y-6,148,y+6,slate,2.3);ln(355,y-6,355,y+6,slate,2.3);
 pin(xp,y,pMoves,blue);pin(xq,y,qMoves,orange);
 title(xp,y-32,'p',28,blue);label(xq,y-35,qMoves?q:q+' = '+it('H'),26,orange,qMoves?'middle':'end')
}
box(4,4,391,1200,paper[0],edge,2.6,5);
box(410,4,1106,246,paper[1],edge,2.6,5);
box(410,266,1106,663,paper[2],edge,2.6,5);
box(410,945,1106,259,paper[3],edge,2.6,5);

group('input-public-information');
// One common benchmark set for A and B; a timeout has no finite solve time.
add('<rect x="16" y="15" width="365" height="165" rx="14" fill="#fcfef9" stroke="#638478" stroke-width="2.1" stroke-dasharray="7 6"/>');
title(198,47,'SAT run log',35.5,ink);
person('sheets',36,68,70);
person('solvers',155,61,84);
person('runlog',289,65,75);
arrow(105,105,140,105,navy,3.5,13);arrow(247,105,284,105,green,3.5,13);
label(68,157,it('n')+' CNFs',26,ink);label(198,157,'Solvers',26,ink);label(325,157,'Log',26,ink);
label(153,212,'By '+c0,27.5,ink);label(242,212,'Late',27.5,ink);label(336,212,'Timeout',25.5,ink);
ln(192,199,192,320,'#879f94',1.9,'5 5');
for(let t=0;t<2;t++){
 const y=256+50*t,co=t?orange:blue;
 person(t?'orange':'blue',20,y-26,51);badge(96,y,t?'B':'A',34);
 timer(153,y,co);
 for(let i=0;i<3;i++){
 const x=209+33*i;
 if(i===1){for(let dx of [-8,0,8])dot(x+dx,y,2.3,brown);continue}
 box(x-13,y-17,26,34,'#fff5d6','#b18740',1.8,5);bold(x,y,'?',25.5,brown)
 }
 box(311,y-17,56,34,white,'#899fa7',1.9,6);
 bold(339,y-1,'∞',36,slate)
}
label(198,353,'Public outcomes at '+it('H'),28.5,green);
label(198,386,'Exact times through '+c0,28.5,green);
ln(21,408,377,408,'#8ba59a',1.9,'7 6');
end();
group('curator-chooses-the-list');
person('archivist',17,414,90);
title(117,454,'Full log',32,green,'start');ln(240,437,240,476,'#849f92',1.7);
light(359,454,'Curator',25.5,slate,'end');
label(197,524,'Sort '+m+' late solves by time',28.5);
const logA='0101110000',logB='1000000011';
const tally=s=>[...s].filter(t=>t==='1').length;
assert.deepEqual([logA,logB].map(s=>[tally(s.slice(0,4)),tally(s.slice(4))]),[[2,2],[1,2]]);
function slip(x,y,f,co,w=24,h=35){
 add('<g transform="translate('+x+' '+y+') scale('+(w/24)+' '+(h/35)+')">');
 if(f){
  box(-12,-17.5,24,35,accent,green,1.9,3);
  curve('M-5 0V-4A5 5 0 0 1 5 -4V0','white',2.4);
  box(-7,-1.5,14,11,'#e2fff2','none',0,2);
  ln(0,2,0,5,green,2.4)
 }else{
  curve('M-12 -17.5 H4 L12 -9.5 V17.5 H-12Z',co,1.75,white);
  curve('M4 -17.5V-9.5H12',co,1.65,'#d9e9eb');
  ln(-6,-3,6,-3,co,1.8);ln(-6,3,6,3,co,1.8);ln(-6,9,1,9,co,1.8)
 }
 end()
}
for(const [a,y,s,co] of [['A',576,logA,blue],['B',642,logB,orange]]){
 badge(45,y,a,36);
 [...s].forEach((v,i)=>slip(94+i*28.35+(i>3?11:0),y,v==='1',co,24,37))
}
ln(198.7,545,198.7,671,ink,2.1,'4 5');
box(185,593,28,29,paper[0],'none',0,0);title(199,606,'p',26,ink);
slip(45,701,true,green,27,36);label(72,701,'Hidden',27,green,'start');
slip(226,701,false,slate,27,36);label(254,701,'In '+S,27,slate,'start');
box(26,742,346,62,'#e0f2e9','#85ae9e',1.9,8);
bold(199,773,h+' hidden  ·  |'+S+'| = '+m+' − '+h,30,green);
end();
group('timeout-regimes');

ln(21,833,377,833,'#8ba59a',1.9,'7 6');
timer(48,876,navy);title(84,876,'Timeout choices',31,navy,'start');
track(966,'Fixed',false,false);track(1041,'Horizon',true,false);track(1116,'Free',true,true);
pin(39,1171,false,slate);light(61,1170,'given',27,slate,'start');
pin(206,1171,true,slate);light(255,1170,'search',27,slate,'start');
end();
group('reader-checks-one-disclosure');
banner(462,43,'clipboard',505,'PAR-2 reversal',786,'One list for both wins in every completion',brown,36);
bridge(369,43,0,'#ffce73',ink,61);
ln(430,78,1495,78,'#d8caad',1.7);
// The two solvers keep their colours and horizontal positions as the winner changes.
for(const [mid,atP] of [[497,true],[640,false]]){
 title(mid,102,atP?'p':'q',28.5,atP?blue:orange);
 for(const a of [true,false]){
   const top=a===atP,x=mid+(a?-29:29),y=top?187:207,co=a?blue:orange;
   const name=(top?'podium':'lower')+(a?'A':'B'), w=top?66:53;
   person(name,x-w/2,y-w*.94,w);
   box(x-28,y,56,237-y,co,co,1.6,2.8);
   title(x,y+(237-y)*.5+(top?2:-1),a?'A':'B',top?31:26,white);
   if(top)box(x-29.5,y-1,59,6,'#ffce67',ink,1.5,1.9)
 }
}
label(568,102,'&lt;',25,slate);
arrow(553,164,583,164,slate,2.8,10);

ln(719,97,719,231,'#bfaf92',1.7,'6 5');
person('verification',766,84,98);
bold(820,207,'Public log + '+S,28,ink);
curve('M877 142H930V124H961 M930 143V201H961',slate,3.2);
dot(930,142,5.4,slate);
arrow(946,124,978,124,blue,3.3);arrow(946,201,978,201,orange,3.3);
for(let j=0;j<2;j++){
 const y=124+j*77,c=j?orange:blue;
 box(984,y-29,413,58,j?peach:sky,j?'#cd8c68':'#80a5c7',2,8);
 timer(1013,y,c);
 bold(1043,y,j?'B at '+q:'A at '+p,30,c,'start');
 ln(1150,y-19,1150,y+19,j?'#c98859':'#719bbc',1.7);
 bold(1273,y,(j?it('U'):it('L'))+sb('S')+'('+(j?q:p)+') '+(j?'&lt; −':'&gt; ')+ep,32,c)
}
curve('M1398 124H1421V201H1398',slate,3);
ln(1421,162,1448,162,slate,3);shield(1468,162,1);
end();

group('split-and-test');
banner(454,305,'ledger',501,'Joint search',737,'How many records can we hide?',purple,35);
bridge(819,281,-90,'#93d9bf',edge,52);
box(1284,281,212,48,'#f3edf9','#b3a0c6',1.7,8);
label(1390,304,it('θ')+' = ⌊'+it('nε')+'⌋ + 1',27.5,ink);
ln(430,338,1494,338,'#cfc6df',1.7);
bridge(370,464,0,'#b2ddca',edge,58);
title(589,372,'Four hidden counts',30.5,navy);
label(548,417,'By '+p,27.5,slate);label(677,417,'After '+p,27.5,slate);
ln(611,402,611,537,'#9b93ae',1.8,'5 5');
for(const [a,y,s,t,f,col] of [['A',461,'i','α',sky,blue],['B',514,'j','β',peach,orange]]){
 badge(457,y,a,35);
 for(const [x,v] of [[551,s],[677,t]]){
   box(x-53,y-20,106,40,f,col,1.8,7);
   const code=a==='A'?logA:logB;
   mask(x-44,y,x<611?code.slice(0,4):code.slice(4),58,23,'#849ead',accent,1.8);
   title(x+32,y-1,v,30,col)
 }
}
label(588,565,h+' = '+it('i')+' + '+it('j')+' + '+it('α')+' + '+it('β'),28.5);
arrow(743,483,791,483,purple,3.5,14);
// The two guaranteed TOTAL leads move by equal and opposite amounts.
// The gold range is the set where both totals reach the integer threshold.
title(962,372,'Totals at fixed counts',29.5,navy);
const gx=961, dx=41;
assert.equal((452-476.5)*82/49,-dx);
box(gx-dx,399,2*dx,118,'#ffe8ad','none',0,2);
ln(gx-dx,407,gx-dx,513,'#9f7538',1.65,'4 4');
ln(gx+dx,407,gx+dx,513,'#9f7538',1.65,'4 4');
ln(833,476.5,1089,476.5,slate,2.4,'7 5');title(812,475,'θ',27,slate);
arrow(835,515,1095,515,slate,2,10);title(1111,516,'W',25.5,slate);
const leadP=it('nL')+sb('S')+'('+p+')',leadQ='−'+it('nU')+sb('S')+'('+q+')';
label(824,419,leadP,28.5,blue);
label(1100,419,leadQ,28.5,orange);
ln(879,403,1043,501,blue,4);
ln(879,501,1043,403,orange,4,'9 6');
dot(879,403,5,blue);dot(1043,403,5,orange);
dot(gx-dx,476.5,5,orange,white,1.6);dot(gx+dx,476.5,5,blue,white,1.6);
label(962,560,wm+' ≤ '+wi+' ≤ '+wp,30,brown);
arrow(1120,472,1156,472,purple,3.4,12);
title(1328,372,'Overlap bound',30.5,navy);
const xL=1185,xR=1471;
title(xL,409,'M',27,purple);title(xR,409,'N',27,purple);
label(1336,408,'Relaxed range',26,purple);
ln(xL,444,xR,444,'#baa5d0',14);dot(xL,444,7.5,purple,purple,1.7);dot(xR,444,7.5,purple,purple,1.7);
box(1220.75,437,71.5,55,'#fff0bd','none',0,1);
ln(1220.75,444,1292.25,444,'#eab14e',15);
for(const v of [1220.75,1292.25])ln(v,437,v,488,'#a66b31',1.9,'4 5');
box(1220.75,475,71.5,15,'#ffd16b',brown,2,5);
label(1218,524,wm,27,brown);label(1292,524,wp,27,brown);
ln(1293,485,1357,485,'#af8451',1.9,'4 5');label(1422,483,'Target',27,brown);
// A magnifier surrounds the overlap. It is not a feasibility check mark.
ln(1291,493,1334,524,ink,13);ln(1291,493,1334,524,'#edbb74',7.5);
dot(1256.5,465,44,'none',ink,3.2);dot(1256.5,465,40,'none','#82b1bf',3.5);
curve('M1223 455Q1225 447 1234 439',white,3);
label(1327,564,ki+' = '+m+' − max'+sb('overlap')+'&#8194;'+h,28,ink);

end();
group('two-constructions');
// Both branches use the same split and the same illustrative solved group.
// Increase one selected position at a time, then contrast consecutive windows.
const {firstLoss:weights,hidden:r,target}=data.example;
const states=(function(){
 const rank=Array.from({length:r},(_,i)=>i),ordered=[rank.slice()];
 for(let i=r-1;i>=0;i--)while(rank[i]<weights.length-r+i){rank[i]++;ordered.push(rank.slice())}return ordered
})();
const windows=Array.from({length:weights.length-r+1},(_,i)=>Array.from({length:r},(_,j)=>i+j));
const cost=seq=>seq.reduce((s,i)=>s+weights[i],0);
const pattern=seq=>weights.map((_,i)=>seq.includes(i)?'1':'0').join('');
const common=windows[0].filter(i=>windows[1].includes(i));
assert.deepEqual(states.map(cost),[54,56,58,60,62]);
assert.deepEqual(windows.map(cost),[54,58,62]);assert.equal(cost(states[1]),target);
assert(cost(windows[0])<target && target<cost(windows[1]));
assert.equal(common.length,r-1);
assert.deepEqual(data.example.interval,[target-1,target+1]);
curve('M1326 587V602H689V614 M1229 603V614',purple,2.8);
dot(1229,602,4.6,purple);
arrow(689,605,689,625,purple,3.1,12);arrow(1229,605,1229,625,purple,3.1,12);
box(427,626,524,238,'#edf5fd','#739bb8',1.9,11);
box(971,626,527,238,'#f3eef9','#a791b9',1.9,11);
// Two ways to move the same pair of hidden records. The small arrows over
// the first mask describe elementary moves, not additional selected runs.
title(450,653,'Path',34,navy,'start');ln(549,638,549,671,'#8aa7ba',2);
label(568,654,'Adjacent exchanges',28.5,navy,'start');
title(992,653,'Window',33,purple,'start');ln(1139,638,1139,671,'#aa95bf',2);
label(1159,654,'Slide a whole block',28,purple,'start');
const xs=i=>568+i*85,ys=732;
const xl=i=>1130+i*147;
person('exchange',430,687,105);
person('shift',976,669,109);
for(let i=0;i<5;i++){
 const x=xs(i);
 if(i<4)arrow(x+34,ys,x+51,ys,blue,2.5,7);
 mask(x-32,ys,pattern(states[i]),64,33,'#8196a3',accent,1.7);
}
curve('M558 706 C546 677 586 676 580 703',blue,2.7);
curve('M572 698L580 708L586 696',blue,2.3,blue);
dot(558,704,3,blue);
for(let i=0;i<2;i++){
 const x=xl(i);
 if(i<1)arrow(x+55,ys,x+94,ys,plum,3,10);
 mask(x-48,ys,pattern(windows[i]),96,33,'#8ea4b1',accent,2.4);
 box(x-52+24.6*i,710,55,44,'none',plum,3,5.6);
}
arrow(1080,696,1135,696,purple,2.9,10);
ln(1080,691,1080,701,purple,2.6);
function axis(x,start,end,y,step,lc){
 const xt=x(0)+step;
 box(xt-step/2,y-15,step,30,'#ffe4a0','#b98b41',1.6,5);
 ln(x(start)-8,y,x(end)+10,y,lc,3.1);
 for(let i=start;i<=end;i++){
  ln(x(i),y-30,x(i),y-11,'#829aa5',1.9,'4 4');
  if(x(i)===xt)diamond(x(i),y,11.2);else dot(x(i),y,7.3,lc,white,1.5)
 }
}
axis(xs,0,4,784,85,blue);axis(xl,0,1,784,73.5,plum);
title(933,784,'W',25,navy);title(1309,784,'W',25,purple);
arrow(1336,733,1373,733,purple,3.1,12);
label(1423,693,'On a skip,',25.5,purple);
mask(1384,733,pattern(common),94,33,'#8ea4b1',accent,2.4);
label(1430,779,'intersect',25.5,purple);
label(689,832,ki+' ≤ '+star+' ≤ '+kp+' ≤ '+ki+' + 1',32,navy);
label(1233,832,'≤ 2 blocks per solver  ·  |'+S+'| ≤ '+ki+' + 1',28,purple);

end();
group('exact-decision');
check(466,896,true,1.12);
bold(574,896,ki+' = '+kp,30,green);arrow(650,896,691,896,green,3.3);
bold(797,896,'Path optimal',28,green);
ln(907,877,907,915,hair,1.8);
bold(1006,896,ki+' &lt; '+kp,30,navy);
arrow(1082,896,1127,896,navy,3.3);
label(1310,896,'Test sums for |'+S+'| = '+ki,28,navy);
end();

group('length-versus-margin');

const F=data.fixed, addUp=v=>v.reduce((a,b)=>a+b,0),short=addUp(F.oneSecondByMinBlocks.slice(0,2)),strong=addUp(F.atCeilingByMinBlocks.slice(3));
assert.equal(F.tasks,addUp(F.oneSecondByMinBlocks));assert.equal(F.tasks,addUp(F.atCeilingByMinBlocks));
assert.equal(short,70);assert.equal(strong,29);
bridge(373,967,0,'#b2ddca',edge,56);
person('finish',439,950,65);
title(523,980,'SAT Competitions '+F.years,31,navy,'start');
ln(944,957,944,1004,'#90aabc',1.8);
label(1214,964,'Fixed  ·  '+F.tasks+' tasks  ·  49 pairs',27,navy);
label(1214,996,p+' = 1,000 or 2,500 s   ·   '+q+' = 5,000 s',25.5,slate);
ln(431,1016,1494,1016,'#adc2cf',1.8);
title(654,1046,'Shortest list at 1 s',32,navy);
title(1252,1046,'Best guarantee at length '+K,30,purple);
bold(656,1086,K+' = '+star+'(1 s)',32,ink);
bold(1258,1087,'max'+sb('|S|=K')+' min { '+it('L')+sb('S')+'('+p+'), −'+it('U')+sb('S')+'('+q+') }',29,ink);
arrow(794,1086,891,1086,slate,3.1,12);
arrow(1010,1086,1048,1086,slate,3.1,12);
person('measure',902,1030,101);
label(956,1154,'Same '+K,28,green);
function segments(s){return [...s.matchAll(/1+/g)].map(v=>[v.index,v[0].length])}
function strip(x,y,s,up,co){
 const pitch=15.3;
 for(let i=0;i<8;i++)box(x+i*pitch,y-9,12.6,18,s[i]==='1'?accent:white,s[i]==='1'?green:'#8fa1af',1.85,2.5);
 for(const [idx,len] of segments(s)){
  const l=x+idx*pitch,r=l+len*pitch-3;
  curve('M'+l+' '+(y+up*13)+'v'+(up*5)+'H'+r+'v'+(-up*5),co,2.4)
 }
}
function result(x,w,s1,s2,d,ct,c){
 box(x,1116,w,73,white,'#9db8c7',1.9,10);
 strip(x+15,1141,s1,-1,c);strip(x+15,1165,s2,1,c);
 assert.equal(segments(s1).length+segments(s2).length,d);
 assert.equal((s1+s2).split('1').length-1,5);
 label(x+150,1153,'Min. blocks '+(d===2?'≤ 2':'≥ 4'),26.5,c,'start');
 bold(x+w-12,1153,ct+'/'+F.tasks,29.5,c,'end');
}
result(430,448,'00111000','00110000',2,short,navy);
result(1030,464,'01100100','01000100',4,strong,purple);

end();
save(W,H,'Certifying a PAR-2 ranking reversal with one disclosure','The reader checks both strict leads from the public log and a single list of late times. The curator partitions late solves by solver and by status at the earlier timeout. The two guarantees give a target interval. Its overlap with the range of loss sums bounds the shortest list. The gold band indicates the target for both methods. Path exchanges adjacent positions. Window slides a contiguous block and retains the intersection when it skips across the target. The fixed-timeout comparison keeps the same minimum length for both objectives.');
