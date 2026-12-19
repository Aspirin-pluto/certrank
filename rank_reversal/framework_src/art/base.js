// Small vector primitives for a print-safe pixel figure. No raster layers.
const colors={ink:'#362c36',edge:'#482d31',oak:'#965134',redwood:'#803c29',chestnut:'#713923',wood:'#ca7540',honey:'#eda44e',wheat:'#ffd681',glow:'#fff1b9',milk:'#fffbec',cream:'#fff2cd',page:'#fff3d7',paper:'#fff8e7',line:'#c09c69',taupe:'#826047',dusk:'#5e4c46',blue:'#224d71',ocean:'#367694',sky:'#76bbcd',ice:'#dfefec',lightblue:'#abe0dc',deep:'#1c5149',teal:'#257361',leaf:'#58a060',lightleaf:'#a7d77a',sage:'#d8ebae',mint:'#e7f2d0',plum:'#5d4667',orchid:'#b299c6',lilac:'#efdfed',rust:'#9c3b25',gold:'#ffcd4f',persimmon:'#e57233',coral:'#ef9953',apricot:'#ffe0b2',rose:'#f8c0a3',white:'#ffffff'};
let svg=[];
const add=s=>svg.push(s);
const C=s=>colors[s]||s;
const n=a=>+a.toFixed(3);
function rect(x,y,w,h,col,e=''){add('<rect x="'+n(x)+'" y="'+n(y)+'" width="'+n(w)+'" height="'+n(h)+'" fill="'+C(col)+'" '+e+'/>')}
function path(d,c='none',s='none',k=1,opts=''){add('<path d="'+d+'" fill="'+C(c)+'" stroke="'+C(s)+'" stroke-width="'+n(k)+'" stroke-linejoin="miter" '+opts+'/>')}
function line(x,y,u,v,c,k=2){path('M'+[x,y]+'L'+[u,v],'none',c,k)}
function points(p,c,s='none',k=1){path('M'+p.map(dp=>dp.join(' ')).join('L')+'Z',c,s,k)}
function group(id){add('<g id="'+id+'">')}
function end(){add('</g>')}
function label(x,y,t,size=20,color='ink',weight=400,a='middle',extra=''){add('<text x="'+x+'" y="'+n(y+size*.345)+'" fill="'+C(color)+'" font-family="IBM Plex Sans, DejaVu Sans, sans-serif" font-weight="'+weight+'" font-size="'+size+'" text-anchor="'+a+'" '+extra+'>'+t+'</text>')}
const math=(t)=>'<tspan font-family="DejaVu Serif, serif" font-style="italic">'+t+'</tspan>';
const sub=(t)=>'<tspan dy="5" font-size="70%">'+t+'</tspan><tspan dy="-5">&#8203;</tspan>';
function cut(x,y,w,h,c,r=8){
 let s=r/2;
 path('M'+(x+r)+','+y+'H'+(x+w-r)+'v'+s+'h'+s+'v'+s+'h'+s+'V'+(y+h-r)+'h-'+s+'v'+s+'h-'+s+'v'+s+'H'+(x+r)+'v-'+s+'h-'+s+'v-'+s+'h-'+s+'V'+(y+r)+'h'+s+'v-'+s+'h'+s+'Z',c);
}
function pane(x,y,w,h,fill='paper',shading='line',k=2){
 cut(x,y,w,h,'edge',4*k);cut(x+k,y+k,w-2*k,h-2*k,shading,3*k);
 cut(x+2*k,y+2*k,w-4*k,h-4*k,fill,2*k);
}
function strip(x,y,w,h,c,lit,shade,r=6,k=3){
 cut(x,y,w,h,'edge',r+k);cut(x+k,y+k,w-2*k,h-2*k,shade,r);
 cut(x+k,y+k,w-2*k,h-3*k,lit,r);cut(x+2*k,y+2*k,w-4*k,h-4*k,c,r-k);
}
function nail(x,y,d=2.2){rect(x-d,y-d*2,d*2,d*4,'edge');rect(x-d*2,y-d,d*4,d*2,'edge');rect(x-d,y-d,d*2,d*2,'honey');rect(x-d,y-d,d,d,'glow')}
function plank(x,y,w,h,pattern=0){
  cut(x,y+4,w,h,'edge',12);
  cut(x,y,w,h,'edge',12);
  cut(x+3,y+3,w-6,h-6,'redwood',10);
  cut(x+3,y+3,w-6,h-12,'wheat',10);
  cut(x+6,y+6,w-12,h-16,'honey',8);
  rect(x+8,y+h-12,w-16,3,'wood');
  for(let i=0;i<Math.floor(w/72);i++){
    let xx=x+12+(i*93+pattern*31)%(w-65),yy=y+11+(i*23+1)%(h-27);
    rect(xx,yy,12+(i*8)%26,2,i%3?'#e29443':'#fbbb63');if(i%3==1)rect(xx+20,yy-3,7,2,'#e29443');
  }
}
function arrow(x1,y1,x2,y2,skin='honey',edge='edge',unit=2.5){
 let dx=x2-x1,dy=y2-y1,L=Math.hypot(dx,dy),angle=Math.atan2(dy,dx)*180/Math.PI;
 add('<g transform="translate('+x1+' '+y1+') rotate('+angle+')">');
 const u=unit;
 function shape(l,s,d,fill){
 let shape=[[s,-d*2],[l-7*u,-d*2],[l-7*u,-d*5],[l-5*u,-d*5],[l-5*u,-d*4],[l-4*u,-d*4],[l-4*u,-d*3],[l-3*u,-d*3],[l-3*u,-d*2],[l-1.6*u,-d*2],[l-1.6*u,-d],[l,-d]];
 points(shape.concat(shape.slice().reverse().map(([a,b])=>[a,-b])),fill);
 }
 shape(L,0,u,edge);
 points([[u,-u],[L-6*u,-u],[L-6*u,-3.5*u],[L-5*u,-3.5*u],[L-5*u,-2.5*u],[L-4*u,-2.5*u],[L-4*u,-1.5*u],[L-3*u,-1.5*u],[L-3*u,-.65*u],[L-1.7*u,-.65*u],[L-1.7*u,.65*u],[L-3*u,.65*u],[L-3*u,1.5*u],[L-4*u,1.5*u],[L-4*u,2.5*u],[L-5*u,2.5*u],[L-5*u,3.5*u],[L-6*u,3.5*u],[L-6*u,u],[u,u]],skin);
 rect(u,-u,Math.max(1,L-7*u),.72*u,'glow');end()
}
function rail(d,c='honey',width=10,outline='edge'){
 path(d,'none',outline,width);path(d,'none',c,width-4);
}
function sprite(rows,x,y,s,map){
 let out={};
 for(let j=0;j<rows.length;j++){let row=rows[j];
 for(let i=0;i<row.length;){
  let tag=row[i],k=i+1;while(row[k]===tag)k++;
  if(tag!=='.' && map[tag]){
    let str='M'+n(x+i*s)+' '+n(y+j*s)+'h'+n((k-i)*s)+'v'+n(s)+'h-'+n((k-i)*s)+'Z';
    (out[tag]??=[]).push(str);
  }i=k;
 }}
 for(let [k,ds] of Object.entries(out))path(ds.join(''),map[k],'none',0,'shape-rendering="crispEdges"');
}
// Variable-width seven-row face, drawn as outlines so labels cannot reflow.
const glyph={'=':[0,0,31,0,31,0,0],
'A':[14,17,17,31,17,17,17],'B':[30,17,17,30,17,17,30],'C':[15,16,16,16,16,16,15],
'D':[30,17,17,17,17,17,30],'E':[31,16,16,30,16,16,31],'F':[31,16,16,30,16,16,16],
'G':[15,16,16,23,17,17,15],'H':[17,17,17,31,17,17,17],'I':[7,2,2,2,2,2,7],
'J':[7,2,2,2,2,18,12],'K':[17,18,20,24,20,18,17],'L':[16,16,16,16,16,16,31],
'M':[17,27,21,21,17,17,17],'N':[17,25,25,21,19,19,17],'O':[14,17,17,17,17,17,14],
'P':[30,17,17,30,16,16,16],'Q':[14,17,17,17,21,18,13],'R':[30,17,17,30,20,18,17],
'S':[15,16,16,14,1,1,30],'T':[31,4,4,4,4,4,4],'U':[17,17,17,17,17,17,14],
'V':[17,17,17,17,17,10,4],'W':[17,17,17,21,21,27,17],'X':[17,17,10,4,10,17,17],
'Y':[17,17,10,4,4,4,4],'Z':[31,1,2,4,8,16,31],
'1':[2,6,2,2,2,2,7],'2':[14,17,1,2,4,8,31],'3':[30,1,1,14,1,1,30],'4':[2,6,10,18,31,2,2],
'5':[31,16,16,30,1,1,30],'6':[14,16,16,30,17,17,14],'7':[31,1,2,4,8,8,8],
'8':[14,17,17,14,17,17,14],'9':[14,17,17,15,1,1,14],'0':[14,17,19,21,25,17,14],
'-':[0,0,0,15,0,0,0],'+':[0,4,4,31,4,4,0],'?':[14,17,1,2,4,0,4],' ':[0,0,0,0,0,0,0]};
function big(x,y,msg,s,col='ink',sp=1.5,weight=.18,shadow=null){
 const width=t=>t===' '?2.25:(t==='I'||t==='1'?3:t==='-'?4:5);
 let w=Array.from(msg).reduce((u,t)=>u+width(t)+sp,-sp)+weight,xx=x-w*s/2,yy=y-s*3.5;
 let d='';
 for(let t of msg){
 let g=glyph[t];if(!g)throw Error(t);
 for(let j=0;j<7;j++){
  for(let i=0;i<width(t);i++)if(g[j]&(1<<(width(t)-1-i))){
    let u=(weight+1)*s,v=(1+weight*.6)*s;
    d+='M'+n(xx+s*i)+' '+n(yy+s*j)+'h'+n(u)+'v'+n(v)+'h-'+n(u)+'Z';
  }
 }
 xx+=(width(t)+sp)*s;
 }
 add('<g aria-label="'+msg+'"><title>'+msg+'</title>');
 if(shadow)path(d,shadow,'none',0,'transform="translate(0 '+n(s*.64)+')"');
 path(d,col);end();
}
const tabs={
 blue:['ocean','sky','blue'], green:['teal','leaf','deep'],rust:['#b45330','#e4914a','#873929'],
 plum:['#71517d','#aa7e9d','#503851'],dark:['#74452d','#b67746','#4e302e']
};
function ribbon(x,y,w,title,type='blue',s=2.7){
 let [c,h,b]=tabs[type];strip(x,y,w,42,c,h,b,6,2.5);nail(x+13,y+21,1.8);nail(x+w-13,y+21,1.8);
 big(x+w/2,y+20,title,s,'milk',1.52,.19,b);
}
function save(file,w,h,description,title){
 let doc='<svg xmlns="http://www.w3.org/2000/svg" width="'+(w===1320?140:177)+'mm" height="'+(h*(w===1320?140:177)/w)+'mm" viewBox="0 0 '+w+' '+h+'" role="img" aria-labelledby="title desc"><title id="title">'+title+'</title><desc id="desc">'+description+'</desc>'+svg.join('\n')+'</svg>';
 require('fs').writeFileSync(file,doc);
}
module.exports={colors,add,C,n,rect,path,line,points,group,end,label,math,sub,cut,pane,strip,nail,plank,arrow,rail,sprite,big,ribbon,save};

