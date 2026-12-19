// Satsuma 2026 | three renderings of the same, data-driven diagram.
// All coordinates are in the common SVG viewBox. No raster artwork.
const {add,C,n,rect,path,line,points,group,end,label,math,sub,cut,pane,strip,nail,plank,arrow,rail,sprite,big,ribbon,save}=require('./art/base');
const I=require('./art/sprites'), person=require('./art/people');
const D=require('./data.json');
const px=process.argv[2]==='pixel',journal=process.argv[2]==='journal';
if(!px&&!journal&&process.argv[2]!=='stick')throw Error('Use node draw.js pixel, stick or journal --paper');
const mini=process.argv.includes('--paper');const W=1520,H=1208;
if(journal&&!mini)throw Error('Use node draw.js journal --paper');
const ink=px?'#322835':'#23313e', snd=px?'#574434':'#495663',edge=px?'#533733':'#374452';
const blue=px?'#204e79':'#205787',sea=px?'#367ba0':'#3475a5',o=px?'#a64524':'#aa451f',vio=px?'#694875':'#614571',green=px?'#105948':'#126550',red='#a53633';
const wash=px?'#fff7de':'#fffdf7',gBg=px?'#deefb6':'#d5f1e6',bBg=px?'#d7ecef':'#dfedfa',yBg=px?'#ffe6af':'#ffedcf',vBg=px?'#f5e9ed':'#f1ebfa',rose='#ffe3d9';
const hair=px?'#b19774':'#a3afb6';
const e=(x,y,s,sz=23,col=ink,an='middle')=>label(x,y,s,sz,col,700,an);
const t=(x,y,s,sz=23,col=ink,an='middle')=>label(x,y,s,sz,col,400,an);
const m=math,ep=m('ε');
const star=m('k')+'<tspan dy="-7" font-size="71%">∗</tspan><tspan dy="7">&#8203;</tspan>';
function dot(x,y,r,c,b='none',lw=0){add('<circle cx="'+n(x)+'" cy="'+n(y)+'" r="'+r+'" fill="'+C(c)+'" stroke="'+C(b)+'" stroke-width="'+lw+'"/>')}
function box(x,y,w,h,fill,b=edge,l=2,r=8){
 if(px){
  if(l>0)cut(x,y,w,h,b,r);cut(x+l,y+l,w-2*l,h-2*l,fill,Math.max(0,r-l))
 }else rect(x,y,w,h,fill,'stroke="'+C(b)+'" stroke-width="'+l+'" rx="'+r+'"')
}
function sep(x,y,u,v,c=hair,th=1.7,dashes='6 5'){path('M'+x+' '+y+'L'+u+' '+v,'none',c,th,'stroke-dasharray="'+dashes+'"')}
function section(x,y,w,h,c,a){if(px){
  box(x,y,w,h,c,edge,2.8,8);rect(x+9,y+3,w-18,3,'#fffdf1');
  rect(x+9,y+h-6,w-18,3,a)
 }else box(x,y,w,h,c,edge,2.2,4)}
function italic(x,y,str,sz,c=ink,an='middle'){
 add('<text font-family="Lora, DejaVu Serif, serif" font-size="'+sz+'" font-weight="700" font-style="italic" fill="'+C(c)+'" x="'+x+'" y="'+n(y+sz*.34)+'" text-anchor="'+an+'">'+str+'</text>')}
function head(x,y,w,title,ps,hs,c,typ='blue'){
 if(px){
  let pal={blue:['#326889','#78b5ce','#204662'],orange:['#a9562b','#dc9654','#803718'],green:['#287663','#68af7c','#164b42'],vio:['#6d527e','#b697ba','#4c3758'],wood:['#eaaa4f','#ffda8a','#ba6631']}[typ];
  strip(x,y-19,w,38,...pal,5,2.3);nail(x+12,y,1.7);nail(x+w-12,y,1.7);
  big(x+w/2,y-.85,title.toUpperCase(),ps,typ==='wood'?edge:'#fffdf2',1.43,.18,typ==='wood'?'#ffdb87':pal[2]);
 }else italic(x+w/2,y,title,hs,c)
}
function actor(action,x,y,w){
 if(!px)return person(action,x,y,w);
 let f={log:[I.book,15,16],blue:[I.owl,22,22],orange:[I.fox,22,22],choose:[I.lens,16,16],check:[I.seal,16,17],clock:[I.clock,18,19],paper:[I.page,14,15],key:[I.key,16,9],hourglass:[I.sand,16,18]}[action];
 if(f){let s=w/Math.max(f[1],f[2]);f[0](x+(w-f[1]*s)/2,y+(w-f[2]*s)/2,s)}
}
function arr(x,y,u,v,c=sea,sc=1,skin='wheat'){
 if(px)return arrow(x,y,u,v,skin,c,2.46*sc);
 let d=Math.hypot(u-x,v-y),ang=Math.atan2(v-y,u-x)*180/Math.PI;
 add('<g transform="translate('+x+' '+y+') rotate('+ang+') scale('+sc+')">');
 d=d/sc;path('M0 -3H'+(d-13)+'V-9L'+d+' 0L'+(d-13)+' 9V3H0Z',skin,c,2.25,'stroke-linejoin="round"'.replace('stroke-linejoin','data-join'));end()
}
function elbow(d,c,k=3){path(d,'none',c,k,'stroke-linecap="round"')}
function cross(x,y,bad=false,w=22){
 if(px){const a=bad?9:10,b=bad?9:8;I.tick(x-w/2,y-w*b/a/2,w/a,bad)}
 else{let s=w/21;add('<g transform="translate('+x+' '+y+') scale('+s+')">');path(bad?'M-7 -7L8 8M-7 7L8 -8':'M-9 0Q-5 3 -3 8Q1 0 10 -9','none',bad?red:green,4.2,'stroke-linecap="round"');end()}
}
function gem(x,y,r){
 if(px){I.diamond(x-r,y-r,r/4);return}
 points([[x,y-r],[x+r,y],[x,y+r],[x-r,y]],'#ffc94c',ink,2.5);
 line(x-4,y,x,y-4,'#fff7d4',2.1);
}
function tinted(x,y,w,h,fill,outline,sw=1.7,r=5){box(x,y,w,h,fill,outline,sw,r)}
function smallArrow(x,y,u,v,color,sz=5){
 let ang=Math.atan2(v-y,u-x),dx=Math.cos(ang),dy=Math.sin(ang);
 line(x,y,u-1.4*sz*dx,v-1.4*sz*dy,color,Math.max(2.5,sz*.62));
 points([[u,v],[u-1.9*sz*dx-sz*dy,v-1.9*sz*dy+sz*dx],[u-1.9*sz*dx+sz*dy,v-1.9*sz*dy-sz*dx]],color)
}
function strokeText(x,y,s,sz=24,col=ink){if(px)e(x,y,s,sz,col);else italic(x,y,s,sz,col)}
function badge(x,y,num,sz=32,kind='quiet'){
 const colors={quiet:[px?'#fff0c7':'white',px?'#ba9253':'#9babac',ink],path:[bBg,blue,blue],pass:[gBg,green,green],gold:[yBg,'#9d6630','#724112']};
 const [bg,b,c]=colors[kind];
 if(px){strip(x-.56*sz,y-.51*sz,sz*1.12,sz*1.02,bg,'#fffdf7',kind==='path'?'sky':kind==='pass'?'lightleaf':'#e7b961',4,1.7);big(x,y-.5,String(num),sz*.078,c,1.4,.14)}
 else{tinted(x-sz*.58,y-sz*.48,sz*1.16,sz*.96,bg,b,1.9,7);e(x,y,num,sz*.76,c)}
}
function pair(x,y,a,b,sz=36,off=false){
 badge(x-sz*.89,y,a,sz,a===6?'path':'pass');
 e(x,y+sz*.12,',',sz*.72,off?green:ink);
 badge(x+sz*.89,y,b,sz,b===9?'path':'pass')
}
// Entire page, with the log flowing into the quota test above the exchange.

// Slopegraph. p and q are categories, never points on a continuous time axis.
function rankNode(x,y,id,font=25,w=48,h=34){
 const is10=id===10,c=is10?blue:o;
 if(px){
  cut(x-w/2,y-h/2,w,h,edge,7);
  cut(x-w/2+2,y-h/2+2,w-4,h-4,c,5);
  rect(x-w/2+7,y-h/2+2,w-14,2,is10?'#9dcfdd':'#f9be82');
 }else rect(x-w/2,y-h/2,w,h,c,'rx="'+(is10?h/2:2)+'"');
 e(x,y-.4,id,font,'white')
}
function order(left,right,x,y,d,compact=false){
 const tw=compact?30.5:23,hh=compact?38:33,ww=compact?56:47;
 e(x,y,'1st',tw,snd);e(x,y+d,'2nd',tw,snd);
 const l=left+ww*.4, r=right-ww*.4;
 if(px){
  for(let z=0;z<2;z++){
   let cnt=Math.floor((r-l)/5);for(let i=0;i<cnt;i++){
    let dx=(r-l)/cnt;
    rect(l+i*dx,y+(z?1-(i+.5)/cnt:(i+.5)/cnt)*d-2,dx+.2,4,z?o:blue)
   }
  }
 }else {
  sep(l,y+d,r,y,o,compact?4.8:4.2,compact?'10 5':'7 3.5');
  line(l,y,r,y+d,'white',compact?10:9);
  line(l,y,r,y+d,blue,compact?5:4)
 }
 rankNode(left,y,10,tw,ww,hh);rankNode(right,y,9,tw,ww,hh);
 rankNode(left,y+d,9,tw,ww,hh);rankNode(right,y+d,10,tw,ww,hh);
}
function timer(x,y,w,alt=false){
 if(px){I.clock(x,y,w/19,alt);return}
 const co=alt?o:blue;
 add('<g transform="translate('+x+' '+y+') scale('+w/50+')" stroke-linecap="round">')
 rect(19,0,12,6,co,'rx="1.8"');line(25,6,25,10,co,3);line(39,14,43,10,co,4.5);
 dot(25,28,18.5,'white',co,3.6);
 line(25,14,25,16.2,co,2.3);line(11,28,13.4,28,co,2.3);line(39,28,36.6,28,co,2.3);line(25,42,25,39.5,co,2.3);
 dot(25,28,2.7,co);line(25,28,32,21,co,3.9);line(25,28,19,24,co,2.8);end()
}
function runSymbol(x,y,w,alt=false){
 let c=alt?o:blue;
 if(px){actor(alt?'orange':'blue',x,y,w);return}
 add('<g transform="translate('+x+' '+y+') scale('+w/52+')" stroke-linecap="round">');
 rect(2,6,47,36,'white','rx="4" stroke="'+ink+'" stroke-width="2.4"');
 rect(2,6,47,9,c,'rx="3"');
 for(let z=0;z<3;z++)dot(8+5*z,10,1.4,'white');
 path('M9 21L15 26L9 31M19 32H26','none',ink,2.7);
 timer(24,20,30,alt);
 end()
}
function exchangeMan(x,y,w){
 add('<g transform="translate('+x+' '+y+') scale('+w/146+')" stroke-linejoin="round" stroke-linecap="round">');
 // The two slips are the outgoing and incoming ranks. Rank 9 stays in place.
 const dark='#24394a';
 line(73,36,73,56,dark,4);path('M60 66L73 54L84 65','none',dark,4);
 path('M40 36Q54 51 72 40Q87 50 104 25','none',dark,4);
 dot(72,20,15.5,'white',dark,3.4);dot(73,20,1.9,dark);dot(81,18,1.9,dark);
 path('M74 26Q78 29 82 23','none',dark,2.2);
 path('M65 36Q73 40 79 34L78 42Q72 46 68 42L54 43Z','#7fbad9',dark,1.7);
 badge(23,38,6,38,'path');badge(121,23,7,38,'pass');
 dot(42,38,3.4,dark);dot(102,27,3.4,dark);
 end()
}


// Printed across the full 140 mm type area. One unit is 0.261 PDF points.
rect(0,0,W,H,'white')
section(4,4,395,1084,'#f1f8ef')
section(413,4,1103,265,'#fff8e9')
section(413,301,1103,458,'#f8f8fc')
section(413,773,1103,315,'#eff6fa')
const body=31, muted='#364958';
function log(){
 group('full-run-table');
 italic(192,39,'Satsuma 2026',39)
 e(200,89,'Full log · 400 instances',30.5,muted);
 const data=D.counts;
 [63,170,264,352].forEach((x,i)=>e(x,136,['ID','≤ 60 s','Late','Fail'][i],30.5,muted));
 for(let i=0;i<2;i++){
   let y=188+59*i,co=i?o:blue;
   runSymbol(12,y-26,52,i===1)
   e(91,y,i?'9':'10',33,co)
   for(let j=0;j<3;j++){
    let x=[170,264,352][j],w=j==2?77:81;
    tinted(x-w/2,y-24,w,48,j===1?yBg:(i?'#fff0df':'#e4f1f6'),j===1?'#ac7327':(i?'#dfa76e':'#8bb2c8'),2,6);
    e(x,y,data[i][j],32,j===1?'#6a411a':co)
   }
 }
 tinted(17,285,368,50,'#fff1c4','#b68239',2,7)
 e(201,310,'157 + 147 = 304 late',32,'#684116')
 arr(382,40,442,40,edge,1.19,'#ffcf61')
 end()
}
function wins(){
 group('PAR2-reversal-at-two-left-limits')
 italic(568,39,'PAR-2 reversal',34)
 e(894,39,'One list '+m('S'),33)
 e(524,85,m('p'),33);e(606,85,m('q'),33)
 order(524,606,453,132,59,true)
 sep(649,65,649,212,hair,2)
 for(let r=0;r<2;r++){
   const y=106+r*74,c=r?o:blue
   tinted(663,y-31,408,62,r?'#ffebd7':'#e0eff7',r?'#cb895f':'#759cba',2,7)
   timer(666,y-18,36,r===1)
   e(709,y,(r?m('q')+'&#8201;=&#8201;3519.11':m('p')+'&#8201;=&#8201;80.74')+'<tspan dy="-10" font-size="76%">−</tspan><tspan dy="10"> s</tspan>',30,c,'start')
   line(910,y-21,910,y+21,r?'#c48855':'#6b96ba',2)
   e(988,y,(r?m('U'):m('L'))+sub('S')+'('+(r?m('q'):m('p'))+')'+(r?'&#8201;&lt;&#8201;−':'&#8201;&gt;&#8201;')+ep,30.5,c)
 }
 e(744,239,ep+' = 1.352 s   ·   both total leads &gt; 540.8 s',30.5,ink)
 sep(1085,20,1085,252,hair,2)
 end()
}
function quotas(){
 group('selected-quota-split')
 italic(1299,39,'Omit 47 times',37)
 e(1133,95,'ID',31,muted)
 e(1239,95,'By '+m('p'),31);e(1419,95,'After '+m('p'),31)
 for(let j=0;j<2;j++){
  let y=144+j*53
  e(1131,y,j?'9':'10',33,j?o:blue)
  for(let l=0;l<2;l++){
   let x=l?1419:1239,w=l?167:143,vals=D.quotas[j][l]
   tinted(x-w/2,y-22,w,44,j?'#fffcf5':l?gBg:yBg,j?'#baa78f':l?green:'#b4742b',j?1.6:2.5,6)
   e(x,y,vals[0]+' of '+vals[1],30.5,j?muted:l?green:'#7a4515')
  }
 }
 t(1330,243,'('+m('i, j, α, β')+') = (2, 0, 45, 0)',30.5,muted)
 elbow('M1168 144H1157V285H400V374H368','#a05e26',4)
 arr(978,285,920,285,'#a05e26',1.04,'#ffc76a')
 arr(397,374,347,374,'#a05e26',1.08,'#ffd176')
 end()
}
function ledger(){
 group('the-nine-early-times')
 italic(185,373,'9 ranked runs',36)
 e(53,424,'ID',31,muted)
 e(156,424,m('t')+' (s)',31,muted)
 e(301,424,'2'+m('p')+' − '+m('t')+' (s)',30.5,muted)
 for(let i=1;i<=9;i++){
   const y=471+(i-1)*47,loss=D.loss[i-1],p=80.74,tim=(2*p-loss).toFixed(2),bluePair=i===6||i===9,hit=i===7||i===8
   const col=bluePair?blue:hit?green:ink
   const outline=bluePair?'#79aac6':hit?'#61a48e':'#c1cfc5'
   tinted(15,y-21.5,365,43,bluePair?bBg:hit?gBg:'#fff',outline,1.6,6)
   dot(51,y,18.7,bluePair?blue:hit?green:'#456354');e(51,y,i,30,'white')
   t(152,y,tim,31.5,col);e(292,y,loss.toFixed(2),31.5,col)
   if(hit)gem(362,y,10.0)
   if(bluePair)rect(354,y-8,16,16,blue)
 }
 elbow('M381 450H388V866H381',edge,2);arr(388,619,422,619,edge,1.04,'#efd78b')
 end()
}
function triangle(){
 group('all-36-pairs')
 italic(606,342,'36 index pairs',36,vio)
 const sx=479, sy=432, step=37, X=c=>sx+step*(c-2), Y=r=>sy+step*(r-1)
 for(let c=2;c<=9;c++)e(X(c),391,c,30.5,c===8?green:c===9?blue:muted)
 for(let r=1;r<=8;r++)e(440,Y(r),r,30.5,r===7?green:r===6?blue:muted)
 const spots=[]
 for(let r=1;r<=8;r++)for(let c=r+1;c<=9;c++){
   const x=X(c),y=Y(r),pathPair=r===1||c===9
   const w=Math.round((D.loss[r-1]+D.loss[c-1])*1e6)
   const hit=D.lo<=w && w<=D.hi
   const crossing=c===9&&(r===6||r===7)
   let bg=hit?green:crossing?blue:pathPair?'#b4d9f1':'#fffefa'
   let rim=hit?green:crossing?blue:pathPair?blue:'#91839e'
   box(x-15.5,y-15.5,31,31,bg,rim,pathPair||hit?2.1:1.6,5)
   if(pathPair){if(c<9)smallArrow(x-10,y,x+10,y,blue,5.2)
    else if(r<8)smallArrow(x,y-10,x,y+10,crossing?'white':blue,5.2)
    else dot(x,y,5,blue)
   }else if(hit)gem(x,y,12.2)
   else dot(x,y,3.1,'#aa99b8')
   spots.push({r,c,w,pathPair,hit})
 }
 if(spots.length!==36||spots.filter(z=>z.pathPair).length!==15||spots.filter(z=>z.hit).length!==1)throw Error('matrix')
 actor('choose',466,506,55)
 tinted(467,570,24,24,'#b7daee',blue,2,4);smallArrow(469,582,489,582,blue,4.8)
 e(498,582,'15 on',30,blue,'start')
 tinted(467,612,24,24,'white','#9788a2',2,4);dot(479,624,3,'#ab98b1')
 e(499,624,'21 off',30,muted,'start')
 gem(479,666,12);e(499,666,'(7, 8)',30,green,'start')
 italic(595,730,'Path misses both',32,green)
 sep(773,318,773,746,'#ada0b5',1.8,'5 5')
 arr(755,655,795,655,vio,1.08,'#e0c1df')
 end()
}
function illustration(){
 group('which-pair-certifies-both-wins')
 italic(950,342,'One exchange',36,vio)
 e(1308,342,m('W')+' = pair loss at '+m('p')+' (s)',30.5,muted)
 const loX=949,hiX=1429
 const sum=(r,s)=>Math.round((D.loss[r-1]+D.loss[s-1])*1e6)
 const a=sum(6,9),b=sum(7,9),hit=sum(7,8)
 const X=w=>loX+(hiX-loX)*(w-a)/(b-a),hx=X(hit)
 pair(loX,417,6,9,44);pair(hiX,417,7,9,44)
 line(1020,417,1104,417,blue,4);smallArrow(1276,417,1353,417,blue,8)
 exchangeMan(1110,370,157)
 e(1189,461,'Swap 6 for 7',30,blue)
 e(839,417,'Path',31,blue)
 for(let [x,v] of [[loX,a],[hiX,b]]){
   e(x-3,474,(v/1e6).toFixed(2),31,red);cross(x+63,474,true,18.5)
   sep(x,496,x,639,'#925745',2,'5 4')
 }
 e(835,476,ep+' (s)',30,muted)
 for(let j=0;j<2;j++){
   let y=537+j*74,tick=[1352,1354][j]*400000,l=tick+1-343950047,h=740020000-tick-1,L=X(l),R=X(h)
   const good=l<=hit&&hit<=h
   if(!j&&(l!==D.lo||h!==D.hi))throw Error('bad endpoint')
   tinted(793,y-25,126,50,j?rose:bBg,j?'#c78363':'#76a8c6',1.7,7)
   e(856,y,j?'1.354':'1.352',32,j?o:blue)
   box(loX-10,y-14,hiX-loX+20,28,'#eee8de','#9f9186',1.8,5)
   box(L,y-22,R-L,44,'#b7e5cd',green,2.3,3)
   rect(L+4,y-19,R-L-8,4.8,'#d1f3de')
   for(let x of [loX,hiX]){dot(x,y,8.4,'white',red,3);dot(x,y,3.8,red)}
   if(good)e(L+(hx-L)/2,y,'Target',30.5,green)
   else{e(L-20,y,'Target',30,green,'end');smallArrow(L-17,y,L+8,y,green,6)}
   cross(1481,y,!good,27)
 }
 sep(hx,492,hx,673,ink,2.5,'5 5')
 for(let j=0;j<2;j++)gem(hx,537+j*74,14)
 smallArrow(hx,667,hx,638,green,6)
 tinted(795,661,702,78,gBg,green,2.5,9)
 italic(870,699,'Off path',30.5,green)
 pair(1012,699,7,8,41,true)
 e(1265,699,'98.92&#8201;+&#8201;99.68 = 198.60 s',30.5,green)
 gem(1470,699,15)
 end()
}
function fixed45(){
 group('fixed-omissions')
 line(17,885,384,885,hair,2)
 e(201,910,'45 omitted times (s)',31)
 const Y=v=>1039-.245*v
 for(let k=0;k<45;k++){
  let x=31+7.74*k,yy=Y(D.later[k])
  rect(x-3.1,yy,6.2,1039-yy,k===0||k===44?green:'#55a391')
  rect(x-3.1,yy,6.2,3.7,green)
 }
 line(21,1039,384,1039,snd,2);line(21,1039,21,Y(329),snd,2)
 for(let v of [0,100,200,300])line(15,Y(v),21,Y(v),snd,2)
 dot(31,Y(D.later[0]),4,green);dot(371.56,Y(D.later[44]),4,green)
 elbow('M31 1015V975H43',green,2);elbow('M371.56 958V943H357',green,2)
 e(48,976,'85.56 s',30,green,'start');e(345,945,'324.72 s',30,green,'end')
 t(201,1063,'10 · first 45 after '+m('p'),30.5,muted)
 arr(380,1005,431,1005,green,1.16,'#b9df88')
 end()
}
function results(){
 group('one-list-verification-and-minimum')
 arr(845,739,845,791,green,1.17,'#b9df88')
 italic(566,818,'Shared list',37,green)
 e(813,817,ep+' = 1.352 s',32,green)
 actor('check',428,842,100)
 const shown=D.counts.map((row,r)=>row[1]-D.quotas[r][0][0]-D.quotas[r][1][0])
 const total=shown[0]+shown[1],w=332*shown[0]/total
 if(shown[0]!==110 || shown[1]!==147)throw Error('disclosures')
 rect(553,848,w,42,blue);rect(553+w,848,332-w,42,o);rect(552+w,848,2,42,'white')
 for(let k=0;k<2;k++){
  let x=k?553+w:553,width=k?332-w:w,col=k?o:blue
  let cx=x+width*.25
  rect(cx-23,852,46,34,'white','rx="'+(k?1:16)+'"')
  e(cx,868,k?'9':'10',30,col);e(x+width*.702,868,shown[k],32,'white')
 }
 e(726,921,'|'+m('S')+'| = 304 − (45 + 2) = '+total,32)
 for(let i=0;i<2;i++){
  let y=978+i*64,c=i?o:blue
  tinted(437,y-28,517,56,i?'#ffecda':'#e0eff7',i?'#d7a578':'#96bbcf',1.9,6)
  e(528,y,i?'−400'+m('U')+sub('S')+'('+m('q')+')':'400'+m('L')+sub('S')+'('+m('p')+')',30,c)
  line(609,y-17,609,y+17,i?'#d79c68':'#8daabf',1.8)
  e(768,y,i?'542.550047&#8201;&gt;&#8201;540.8&#8201;s':'541.42 &gt; 540.8 s',30,c)
  cross(935,y,false,21)
 }
 sep(969,789,969,1073,hair,2)
 e(1236,811,'Bounds   '+m('k')+sub('I')+' ≤ '+star+' ≤ '+m('k')+sub('P')+' ≤ '+m('k')+sub('I')+' + 1',34,green)
 const xs=[1040,1140,1242,1345,1454]
 for(let i=0;i<5;i++) e(xs[i],857,[ep+' (s)','Tails',m('k')+sub('I'),m('k')+sub('P'),star][i],32,muted)
 line(984,881,1502,881,hair,1.8)
 D.sizes.forEach((row,i)=>{
  let y=901+i*33.0
  if(i===2||i===3){rect(984,y-16.5,515,33,i===2?bBg:rose);rect(984,y-16.5,6,33,i===2?blue:o)}
  row.forEach((v,j)=>label(xs[j],y,v,30.5,[ink,ink,green,blue,ink][j],j===4||(j===0&&(i===2||i===3))?700:400))
 })
 line(1396,839,1396,1079,hair,2)
 end()
}
function screening(){
 group('global-optimality-at-the-two-margins')
 section(4,1101,1512,103,'#f4faf9')
 e(143,1131,'5,540 site pairs',30)
 t(148,1172,'per margin',30,muted)
 arr(269,1151,308,1151,edge,1.13,'#f6ce78')
 e(518,1131,'48 ruled out, 46 feasible',30.5)
 t(518,1172,'47 only at ('+m('p')+', '+m('q')+')',31,muted)
 sep(716,1112,716,1193,hair,1.8)
 t(851,1131,'(1, 0, 45, 1) fails',30,muted)
 e(850,1172,'Try (2, 0, 45, 0)',30)
 elbow('M970 1172H991V1131H993',edge,3)
 for(let j=0;j<2;j++){
  let y=1131+41*j,c=j?o:blue
  smallArrow(991,y,1020,y,c,6)
  e(1089,y,j?'1.354 s':'1.352 s',31,c)
  e(1214,y,j?'0 / 36':'1 / 36',31)
  smallArrow(1283,y,1329,y,c,7)
  e(1424,y,star+(j?' = 258':' = 257'),33,c)
 }
 end()
}
log();wins();ledger();quotas();triangle();illustration();fixed45();results();screening()
save('framework.svg',W,H,'PAR-2 rank reversal for two Satsuma configurations in 2026. The path visits 15 pairs. Of the 21 it misses, only (7,8) wins at both sites for a margin of 1.352 seconds. None wins at 1.354 seconds. The minimum rises from 257 to 258.','A shared list for two strict PAR-2 wins')

