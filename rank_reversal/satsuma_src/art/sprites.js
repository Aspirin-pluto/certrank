const {sprite,rect,cut,path,label,points,line,group,end,nail,big,strip}=require('./base');
const pal={'#':'ink',b:'blue',a:'ocean',s:'sky',e:'lightblue',d:'deep',t:'teal',l:'leaf',m:'lightleaf',i:'sage',r:'rust',o:'persimmon',c:'coral',y:'gold',g:'honey',h:'wheat',k:'umber',w:'milk',u:'line',q:'wheat',z:'brown',p:'plum',v:'orchid',x:'lilac',f:'cream',j:'oak',n:'redwood',k:'chestnut'};
function stamp(p,x,y,s,c=pal){sprite(p.split('/'),x,y,s,c)}
function owl(x,y,s){
 stamp('..##..............##../..#a##...####...##a#../..#esa###sees###asa#../...#aesesssasssaab#.../...#baaaasasssaaaab#.../..#ba###aabbaa###ab#../..#a#www##aa##www#a#../..#awwhww#bb#wwhwwa#../..#aw###w#bb#w###wa#../..#aw#w#w#yy#w#w#wa#../..#sw###w#go#w###ws#../..#sewwwenggnewwwes#../...#seeeesnaseeees#.../..#abbseshwhhssbbb#.../.#aasbnwwhhwwhhnbba#../.#sasbnwhwhhwhwnbaab#./.#sabbnhhwwhhwwnbabb#./.#abb#nhhwhwhhwn#abb#./..###.#ughwhhgu#.###../.......##uuuu##......./......#yg#bb#gy#....../......####..####......',x,y,s)
}
function fox(x,y,s){
 stamp('...##............##.../...#c#..........#c#.../...#cc#........#cc#.../...#ghc##....##chg#.../...#gppog####goppg#.../...#owvoorooroovwo#.../...#owvogoggogovwo#.../...#crooyhhhyooorc#.../..#cooocgghhggcoooc#../..#goccccooocccccoog#./.#cgw###coggooc###wg#./.#oww#w#ogffgooww#wo#./.#gww###owffwo###wwg#./#ogwwwwwwwhhwwwwwwwgo#/##ohwwwwwh##hwwwwwho##/..#ochhwww##wwwhhco#../...#orgwhwwwwhwgro#.../....#oo#ffffff#oo#..../....#coojwhhwjooc#..../.....#ro#whhw#or#...../.....##n######n##...../.....###......###.....',x,y,s)
}
function sand(x,y,s){stamp('.##############./.#hhygyyygyyyg#./.##############./..#seeeeeeees#../..#swshhhhssb#../...#swhgggss#.../....#swggss#..../.....#sogs#...../......#wg#....../......#ws#....../.....#swss#...../....#swygas#..../...#swygygsb#.../..#swyggygggs#../..#sygyyyyyyb#../.##############./.#hygyyygyyyyg#./.##############.',x,y,s)}
function clock(x,y,s,alt=false){
 stamp('.......####......./......#gyyg#....../.......#gn#......./....###gggg###.##./...#yyyhhhhyyg#yg#/..#yy########yg##./.#yy#wwwwwwww#yg#./.#y#wwwf#fwwww#y#./#yy#wwww#wwwww#yg#/#y#wwwww#wwwwww#g#/#y#w#www##oww#w#g#/#y#wwwwwwwowwww#g#/#gy#wwwwwwwwww#gg#/.#g#wwww#wwwww#g#./.#gy#wwwwwwww#gg#./..#gg########gg#../...#oggggggggo#.../....###oooo###..../.......####.......',x,y,s,alt?{...pal,y:'coral',g:'persimmon',o:'rust'}:{...pal,y:'lightblue',g:'sky',o:'blue'})
}
function diamond(x,y,s){stamp('...##.../..#wy#../.#whyg#./#whyygg#/#hyygoo#/.#ygoo#./..#oo#../...##...',x,y,s)}
function leaf(x,y,s){stamp('........####/...##..#eme#../..#i##.#ieem#/.#mml##eell#/.#ilml#lll#/..#lllt#d#.../...####t#..../......#d#..../......#d#....',x,y,s,{...pal,e:'sage'})}
function tick(x,y,s,bad=false){
 stamp(bad?'##.....##/###...###/.###.###./..#####../...###.../..#####../.###.###./###...###/##.....##':'........##/.......###/......###./.....###../##..###.../######..../.####...../..##......',x,y,s,{'#':bad?'rust':'teal'})
}
function page(x,y,s,shade='h',alt=false){
 stamp('..##########../.#wwwwwwwwww#./.#wggggggggw#./.#wwwwwwwwww#./..#ffffffgg#../..#fkkkkffg#../..#ffffffgg#../..#fkkkkffg#../..#ffffffgg#../..#fkkkffgg#../..#ffffffgg#../.#########gg#./.#wyyyyyyy#g#./.#wfffffff#g#./..##########..',x,y,s,shade==='h'?pal:shade==='b'?{...pal,g:'sky',y:'lightblue',k:'blue',f:'ice'}:{...pal,g:'lightleaf',k:'deep',f:'mint',y:'sage'});
}
function key(x,y,s){
 stamp('..####........../.#wyyg#........./#wy##yg#......../#yg##gg########./#hg##gyyyyyyyyh#/#gy##gooooooygg#/.#yggy########g#/..####.....#y#g#/...........##.##',x,y,s)
}
function lens(x,y,s){stamp('....######....../..##wwwwhh##..../.#wwssssesss#.../.#wsseeeeses#.../#wsweeseeeess#../#hsweeeeeeess#../#hseeewweeeas#../#gseeeweeeaas#../#gsaeeeeaaabs#../.#hsaeaaaabs#.../.#ggsabbbsog##../..##hggggg#gy##./....######.#gy##/............#gy#/.............#g#/..............##',x,y,s)}
function seal(x,y,s){
 stamp('.....######...../...##yyyyyy##.../..#yhwwhgggyy#../.#yhyggggggggy#./.#yggggggggggg#./#ygggggggggwggg#/#yggggggggwwggg#/#ygwwggggwwggoo#/#gggwwggwwgggoo#/.#gggwwwwgggoo#./.#ogggwwgggoo#../..#oogggoooo#.../...##oooooo##..../...#rt####tr#.../..#ro#....#or#../..#ro#....#or#../..###......###..',x,y,s,{...pal,g:'teal',o:'deep',w:'cream',r:'rust'})
}
function basket(x,y,s){stamp('.............#i#......../......###..##il#...##.../.....#cll##lll#..##ml#../..###.##ll#tl####mll#.../.#eelm#g##tg#ll##ll#..../..##mm#hyy##ag#yg##...../....##ghooo#ss#gggg#..../....#l#roo#eaa#yogg##.../..####################../.#ywwyghhhhyghhhhygygg#./.#goyyyggggyyyggggygoo#./..#oooooooooooooooooo#../..#yggooyyggooyyggooo#../...#oyoogoyoooyooogo#.../...#yggooyyggooyygoo#.../....#oooooooooooooo#..../.....##############.....',x,y,s)}
function plus(x,y,s){stamp('..##../..##../######/######/..##../..##..',x,y,s,{'#':'dusk'})}
function book(x,y,s){stamp('..#############/##wwwwwwwwwww##/#whhhhhhhhhh#o#/#aaaaaaaaaaaa##/#weesaaasesssa#/#seessaaasessa#/#saa######aasa#/#saa#whhh#aasa#/#saa#hggg#aasa#/#saa######aasa#/#saabbbbbbbaaa#/#saaaaaaaaaaaa#/#bbbbbbbbbbbbb#/#wwwwwwwwwwww##/#hhhhhhhhhhhho#/###############',x,y,s)}
module.exports={owl,fox,clock,sand,diamond,leaf,tick,page,key,lens,seal,basket,plus,book};

