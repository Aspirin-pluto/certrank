// Shared renderer for the editable scientific figure and the original F5 illustrations.
const fs=require('fs'), items=[];
const add=s=>items.push(s);
const save=(w,h,title,desc)=>fs.writeFileSync('framework.svg',
'<svg xmlns="http://www.w3.org/2000/svg" width="177mm" height="'+(177*h/w)+'mm" viewBox="0 0 '+w+' '+h+'" role="img" aria-labelledby="title desc" stroke-linejoin="round" stroke-linecap="round"><title id="title">'+title+'</title><desc id="desc">'+desc+'</desc>\n'+items.join('\n')+'\n</svg>\n');
module.exports={add,save};
