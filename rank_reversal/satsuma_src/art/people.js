// Small ink figures. All artwork uses a 100-unit square, no font or bitmap.
const {add}=require('./base');
module.exports=function person(action,x,y,w){
 const K='#26323E',B='#2B6495',O='#B85B30',G='#197455',W='#FFFEF9';
 const group=transform=>add('<g transform="'+transform+'">'), end=()=>add('</g>');
 const path=(d,f='none',s=4,c=K)=>add('<path d="'+d+'" fill="'+f+'" stroke="'+c+'" stroke-width="'+s+'"/>');
 const dot=(a,b,r,c=K)=>add('<circle cx="'+a+'" cy="'+b+'" r="'+r+'" stroke="none" fill="'+c+'"/>');
 const oval=(a,b,u,v,c)=>add('<ellipse cx="'+a+'" cy="'+b+'" rx="'+u+'" ry="'+v+'" stroke="none" fill="'+c+'"/>');
 const shade=(x,y,u)=>oval(x,y,u,2.9,'#DAE2DF');
 function head(x,y,s,r,style){
  group('translate('+x+' '+y+') rotate('+r+') scale('+s+')');
  path('M-18 1 C-19 -11 -11 -18 0 -18 C10 -18 18 -11 18 -1 C18 10 11 18 0 18 C-10 18 -17 12 -18 1Z',W,3.5);
  path('M-16 -1 Q-13 12 4 15.7 Q-15 17 -16 -1','#DBE9EF',0);
  if(style==='yay')path('M-5 -1 Q-3 -5 -1 -1 M6 -1 Q8 -5 10 -1','none',2.5);
  else{oval(-2,-1,1.8,2.7,K);oval(9,-1,1.8,2.7,K)}
  if(style==='study')path('M2 6 L6 6','none',2.2);
  else path(style==='oops'?'M-1 8 Q3 3 8 7':'M-1 5 Q3 10 8 5','none',2.5);
  if(style==='oops')path('M-6 -6 l5 -2 M7 -8 l4 2','none',2);
  else{oval(-8,3,2.9,1.65,'#F8B19E');oval(13,3,2.25,1.65,'#F8B19E')}
  end();
 }
 function cloth(x,y,r,base,light){
  group('translate('+x+' '+y+') rotate('+r+')');
  path('M0 0 C-16 -5 -16 6 -30 4 L-24 10 L-27 14 Q-13 16 0 3Z',base,2.5);
  path('M-9 -3 Q-1 0 8 -3 L10 3 Q0 8 -10 4Z',light,2.3);
  end();
 }
 add('<g transform="translate('+x+' '+y+') scale('+(w/100)+')" stroke-linejoin="round" stroke-linecap="round">');
 if(action==='blue'||action==='orange'){
  const blue=action==='blue',fill=blue?'#7EBCE9':'#FFAF69',dark=blue?B:O;
  shade(36,94,27);
  path('M33 42 Q31 55 35 66 L20 90 L14 90 M35 66 Q45 72 49 90 L55 90','none',5);
  path('M33 47 Q23 54 14 66 M34 48 Q51 56 63 37','none',4.6);
  dot(14,66,3.1);
  path('M66 61 L59 7','none',3.7);
  path('M59 11 C75 2 77 18 96 10 L89 22 L96 33 C78 42 76 25 62 34 Z',fill,3);
  path('M62 25 C74 17 77 34 92 27 L96 33 C78 42 76 25 62 34 Z',dark,0);
  path('M59 11 C75 2 77 18 96 10 L89 22 L96 33 C78 42 76 25 62 34 Z','none',3);
  dot(59,7,3.5);dot(63,37,3.7);dot(63,37,1.4,W);
  head(30,22,1.02,-8,blue?'smile':'yay');cloth(31,41,6,dark,fill);
  path('M74 50 l5 -4 M76 57 l8 -1','none',2.7,dark);
 }else if(action==='log'){
  shade(49,93,45);
  path('M46 37 L48 68 M43 46 Q19 47 12 64 M50 44 Q73 44 87 60','none',5);
  head(44,24,1.08,12,'study');cloth(45,44,0,B,'#7EBCE9');
  path('M8 77 H92 V85 H8Z M14 85 V93 H21 V85 M79 85 V93 H86 V85','#E8BA84',3.3);
  path('M8 55 Q30 51 49 61 Q70 50 91 54 L91 77 Q70 75 49 80 Q30 76 8 78Z','#94B1D1',3);
  path('M13 50 Q34 50 49 59 Q69 48 86 49 V72 Q66 70 49 77 Q29 71 13 72 Z','#FFF4CE',3);
  path('M49 59 V76 M20 58 L39 62 M20 64 L35 67 M58 62 L78 57 M58 68 L71 65','none',2.45);
  dot(12,65,4);dot(87,64,4);
  path('M71 34 l12 -6 M71 42 l9 1','none',3,B);
 }else if(action==='choose'){
  shade(50,94,44);
  path('M37 39 Q35 56 30 66 L14 89 L8 89 M30 66 L44 72 L43 90 L50 90','none',5);
  path('M36 46 Q25 49 19 65 M36 46 Q39 63 55 63','none',4.7);
  head(35,23,1.04,15,'study');cloth(34,42,2,G,'#79C5A2');
  group('rotate(7 74 73)');
  path('M58 53 H84 L92 61 V89 H58Z','#FFF2CD',3);
  path('M84 54 V62 H91 M65 70 H85 M65 76 H85 M65 82 H76','none',2.4);end();
  path('M51 70 L66 54','none',7);path('M51 70 L66 54','none',2.8,'#FDB263');
  path('M57 40 C57 17 91 14 93 38 C95 64 57 65 57 40Z','#C6E7F2',4);
  path('M63 37 Q64 30 72 28','none',3.5,W);
  path('M70 40 L75 45 L84 33','none',4.5,G);
  dot(55,64,3.7);
 }else if(action==='swap'){
  shade(50,93,27);
  path('M5 68 H18 M11 76 H25 M13 59 H19','none',2.6,B);
  path('M57 40 L43 60 Q33 71 19 67 L19 60 M43 60 L68 54 L88 74 L95 71','none',5.3);
  path('M52 45 Q37 39 21 49 M52 45 Q79 56 90 29','none',4.7);
  dot(21,49,3.2);dot(90,29,3.2);
  head(66,22,1,-15,'smile');cloth(55,37,25,B,'#81BEEB');
  path('M14 24 L23 27 M8 33 L17 35','none',2.6,B);
 }else if(action==='check'||action==='fail'){
  const ok=action==='check',c=ok?G:'#A03B34',light=ok?'#78CCAA':'#F3A384';
  shade(44,94,34);
  path('M30 40 L33 66 L22 90 H16 M33 66 L47 90 H54','none',5);
  path(ok?'M31 50 Q13 53 7 32 M31 45 L54 38':'M31 49 Q18 51 13 67 M31 47 L54 42','none',4.7);
  dot(ok?7:13,ok?32:67,3.2);head(30,22,1.01,ok?-8:8,ok?'yay':'oops');
  cloth(29,42,ok?-7:2,c,light);
  group('translate(70 '+(ok?41:48)+') rotate('+(ok?6:-5)+')');
  path('M-21 -29 H10 L21 -18 V28 H-21Z',ok?'#F0FFF4':'#FFF5EB',3.5);
  path('M10 -29 V-18 H21Z',light,2.5);
  path('M-13 -19 H2 M-12 19 H11','none',2.6);
  path(ok?'M-12 1 L-4 9 L13 -9':'M-9 -9 L9 9 M-9 9 L9 -9','none',6,c);dot(-21,0,4);
  end();
  if(ok)path('M54 9 L50 4 M63 6 L64 2 M85 12 L91 6','none',2.6,G);
  else path('M55 11 L59 6 M61 17 L71 13','none',2.7,c);
 }else throw new Error('Unknown figure: '+action);
 end();
};
