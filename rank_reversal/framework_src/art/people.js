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
 if(action==='exchange'||action==='shift'){
  // Hands touch the first time record. Both drawings share the same counter.
  const change=action==='exchange',base=change?B:'#6E4D88',hi=change?'#8EC8EE':'#D4B9E7';
  shade(42,95,37);
  path('M40 42L34 68L12 90H5M34 68L58 73L66 92H74','none',5.4);
  path(change?'M40 49Q57 69 76 47 M40 49L58 40L91 35':'M40 52L63 61L94 60 M43 48L60 43L94 44','none',4.7);
  head(41,26,1.14,change?-12:11,'study');
  cloth(39,47,9,base,hi);
  if(change){
   // The point touches the source of the curved swap arrow.
   path('M68 61 L99 7 L106 11 L75 65Z','#FFCA69',2.5);
   path('M99 7 L107 1 L106 11Z','#FFF1CF',2.1);
   path('M104 4L107 1L106 6Z',K,1.5);
   path('M68 61 L75 65 L72 70 L65 66Z','#F39172',2);
   dot(90,34,4.2,K);dot(77,49,4.3,K);dot(90,34,1.8,W);dot(77,49,1.8,W);
  }else{
   path('M92 38V50 M92 54V67','none',5.6);
   path('M12 59H1M18 67H7M12 76H3','none',2.8,base);
  }
 }else if(action==='measure'){
  // A measuring rule fixes the length K, not the identity of the records.
  shade(55,94,35);
  path('M46 38L46 64L28 88H19M46 64L62 89H72','none',5);
  head(46,22,1.04,-9,'smile');cloth(45,42,4,G,'#98DCC4');
  path('M45 48L14 61M45 48L83 61','none',4.5);
  path('M5 49H95V72H5Z','#FFDA80',3.1);
  for(let i=0;i<11;i++)path('M'+(10+i*8)+' 50v'+(i%2===0?10:5),'none',2.2);
  dot(16,65,4.2);dot(84,65,4.2);dot(16,65,1.8,W);dot(84,65,1.8,W);
 }else if(action==='podiumA'||action==='podiumB'||action==='lowerA'||action==='lowerB'){
  const a=action.endsWith('A'),win=action.startsWith('podium'),base=a?B:O,hi=a?'#96cff0':'#ffb170';
  path('M48 43L48 70L34 92H27 M48 70L64 92H71','none',5.5);
  path(win?'M48 54 Q16 54 13 25 M48 54 Q76 56 82 26':'M48 52 Q23 60 25 75 M48 52 Q76 50 76 69','none',4.8);
  head(48,27,1.19,win?-8:10,win?'yay':'smile');
  cloth(48,49,-1,base,hi);
  if(win){
    path('M9 18 L4 13 M18 15 L16 7 M80 15 L86 7 M89 20 L97 16','none',3.5,'#b47b20');dot(13,25,3);dot(82,26,3)
  }
 }else if(action==='archivist'){
  // A curator chooses one time slip from the full record stack.
  shade(51,93,48);
  path('M29 37L26 67L9 91H3 M26 67L42 75L41 92H48','none',5);
  path('M29 49L47 58L64 44 M29 50L49 38L63 40','none',4.7);
  head(27,24,1.07,9,'study');cloth(27,43,4,G,'#94D6BF');
  path('M57 13L86 5L95 41L66 49Z','#FEFEFA',3);
  dot(75,23,10,K);dot(75,23,7.5,'#caebfc');path('M75 17V23L80 25M69 39L84 35','none',2.4);
  dot(64,42,3.9);
  path('M50 65H96V91H50Z','#D4AF67',3);
  path('M54 53H90V75H54Z M58 59H94V76H58Z',W,2.5);
  path('M48 66H98L95 92H51Z','#FFDF9C',3);
  path('M67 76H80V81H67Z',W,2);
 }else if(action==='ledger'){
  // Dual clocked log columns under a shared lens.
  path('M4 13H65V89H4Z','#b5c8e1',3.5);
  path('M10 19H60V82H10Z',W,2.1);
  path('M23 8H46V26H23Z','#ffd68e',3);
  for(let j=0;j<3;j++){
    for(let i=0;i<2;i++)path('M'+(15+i*22)+' '+(33+j*16)+'h16v11h-16Z',i?'#f2b48c':'#98c9ea',2);
  }
  path('M73 66L93 88','none',14);path('M73 66L93 88','none',7,'#ffcc77');
  dot(61,54,28);dot(61,54,24,'#a4d7e9');dot(61,54,19,W);
  path('M61 38V42 M61 66V70 M45 54H49 M73 54H77 M51 49L61 54L69 44','none',3.1,K);dot(61,54,3.8);
 }else if(action==='finish'){
  // A chequered flag and a stopwatch identify the competition data.
  path('M18 91L8 8','none',5);
  group('translate(10 10) rotate(-7)');
  path('M0 0H63V42H0Z',W,3.1);
  for(let j=0;j<3;j++)for(let i=0;i<5;i++)if((i+j)%2==0)path('M'+i*12.6+' '+j*14+'h12.6v14h-12.6Z',K,0);
  end();
  path('M54 26H71V35H54Z M62 34V42 M82 44L89 37','#FEBF6D',3.6);
  dot(62,65,32);dot(62,65,28,'#f6c46f');dot(62,65,23,K);dot(62,65,20,W);
  path('M62 48V51 M62 79V82 M45 65H48 M76 65H79 M51 60L62 65L72 52','none',3.8);dot(62,65,3);
 }else
 if(action==='solvers'){
  // The two colours are the same as the A and B records in the diagram.
  shade(52,92,49);
  for(const side of [0,1]){
   group('translate('+(side?50:0)+' 0)');
   const base=side?O:B,hi=side?'#F6AB63':'#89C6E6';
   path('M24 41 V67 M24 50 L5 68 M24 50 L45 68','none',4.7);
   head(25,28,1.04,side?5:-5,'smile');cloth(23,47,-6,base,hi);
   path('M4 57 H47 L43 84 H9 Z',base,3);
   path('M9 61 H42 L40 79 H13Z','#263D51',0);
   path('M16 65 L21 70 L16 75 M26 75 H34','none',2.7,'#ecfff7');
   path('M3 83 H48 V89 H3Z',hi,2.7);end();
  }
 }else if(action==='verification'){
  // The reader inspects timing records. No Boolean assignment or proof is checked.
  shade(47,92,46);
  path('M29 39 L32 69 L19 89 H10 M32 69 L43 80 L42 91 H51','none',5);
  path('M31 50 Q18 48 11 68 M31 49 L55 67','none',4.7);
  head(30,26,1.09,7,'study');cloth(30,46,12,G,'#95dbbe');
  group('translate(69 52) rotate(8)');
  path('M-19 -27 H16 L25 -17 V32 H-19Z','#FFF7D9',3.5);
  path('M16 -27 V-17 H25Z','#ffce72',2.2);
  path('M-11 -14H5 M-10 -5H16 M-11 4H14 M-11 13H12 M-11 22H17','none',2.7,'#8f7855');end();
  path('M51 65 L67 48','none',8);path('M51 65 L67 48','none',3,'#e3a45c');
  dot(75,37,20,K);dot(75,37,16.6,'#C5EAF4');dot(75,37,12,W);
  path('M68 34 L75 39 L81 29','none',3,K);dot(75,38,2,K);
  path('M75 24V27 M75 47V50 M62 37H65 M85 37H88','none',2,K);
  dot(51,65,3.2,K);
 }else if(action==='sheets'){
  shade(49,93,46);
  path('M27 6 H89 V74 H27Z','#f1cd91',3);
  path('M17 14 H80 V82 H17Z','#86adc6',3);
  path('M7 22 H54 L71 39 V91 H7Z','#fffefa',3.3);
  path('M54 22 V39 H71Z','#aed1ec',2.8);
  path('M16 34 H40','none',4,K);
  // Each strip represents a clause on the input sheet.
  for(let z=0;z<3;z++){
   let h=49+14*z;
   path('M18 '+(h-5)+'q-6 5 0 10 M59 '+(h-5)+'q6 5 0 10','none',2.7,K);
   [26,38,50].forEach((x,i)=>dot(x,h,4.3,[[B,O,G],[O,B,B],[G,G,O]][z][i]));
  }
 }else if(action==='runlog'){
  shade(50,94,44);
  path('M12 15 H72 V91 H12Z','#97b7ce',3);
  path('M18 22 H66 V84 H18Z',W,2);
  path('M29 9H55V25H29Z','#F8D186',3);
  path('M26 37H57 M26 51H43 M26 66H39','none',4,B);
  path('M63 38H76V47H63Z M71 47V53 M83 53L89 47','#F4BD70',3);
  dot(70,69,25,K);dot(70,69,21,'#f4c477');dot(70,69,16,W);
  path('M62 64 L70 70 L78 59','none',3.6,K);dot(70,70,2.4,K);
  path('M70 54V57 M70 81V84 M55 69H58 M82 69H85','none',2.5,K);
 }else if(action==='slide'){
   shade(50,93,42);
   path('M29 40 L37 62 L26 86 H20 M37 62 L63 87 H72 M32 45 L55 48 M32 47 L60 60','none',4.8);
   head(27,24,.99,13,'smile');cloth(27,41,12,'#75588d','#d6b5e7');
   path('M52 33H92V68H52Z','#a5dfc9',3);path('M71 34V67','none',3);
   path('M52 20H91 M82 12L92 20L82 28','none',3.5,'#65447a');
   dot(52,49,3,K);dot(53,58,3,K);
 }else if(action==='blue'||action==='orange'){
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
