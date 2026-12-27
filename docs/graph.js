// Orthographic camera. X is the measured share, Y the call depth.
// Z gives the blocks relief and never carries a performance metric.
const {nodes,totals}=evidence.tree
const stage=$('#layers')
const detail={
 buildReport:['Sales report','Report','Each report reads 180 orders, calculates prices and returns a table of totals.'],
 readOrders:['Prepare orders','Prepare','Load the orders and check the items before calculating prices.'],
 decodeOrders:['Read orders','Read','Turn the saved orders into a list the program can use.'],
 checkOrder:['Check order','Check','Check the order number, customer name and items.'],
 cleanName:['Clean names','Names','Remove extra spaces from customer names.'],
 matchSpaces:['Find spaces','Spaces','Find repeated spaces in the customer name.'],
 checkLine:['Check item','Item','Make sure every item has a product number and a valid quantity.'],
 billOrders:['Price orders','Prices','Calculate a bill for each order. Most of the original work went into finding prices.'],
 buildIndex:['Price index','Index','Build one price index per report. All 900 items can now get their prices directly.'],
 invoice:['Create invoice','Invoice','Add the tax to the cost of the items in one order.'],
 subtotal:['Add up items','Sum','Add the cost of each item in the order before tax.'],
 lineTotal:['Item total','Total','Multiply an item’s price by the quantity ordered.'],
 unitPrice:['Unit price','Price','Check the price for one unit of this product.'],
 findProduct:['Find product','Find','Use the product number to find its entry in the catalogue.'],
 scanProducts:['Product search','Search','The report searches the price list again for each of 900 items. One shared index removes the repeated searches.'],
 salesTax:['Calculate tax','Tax','Calculate the tax for each order.'],
 writeCSV:['Format report','Format','Combine the finished rows into one CSV table.'],
 formatRow:['Format row','Row','Put the customer name and totals into a single row.'],
 escapeName:['Customer name','Name','Protect names that contain commas or quotation marks.'],
 matchQuotes:['Check punctuation','Check','Look for punctuation that could split a name across columns.'],
 quoteField:['Quote name','Quote','Wrap each name in quotes so it stays in one column.'],
 amountColumns:['Write amounts','Amounts','Prepare the subtotal, tax and total for each row.'],
 formatMoney:['Format prices','Money','Show prices with two decimal places.']
}
// From the base to the tip. Each row shades the front, top, end and rim.
const theme=[
 ['#cd2021','#a50d19','#ff5440','#e62e24','#790d1a','#ff7059'],
 ['#d73410','#be1e0c','#ff7140','#f24917','#94180d','#ff8253'],
 ['#ff6822','#fa4c14','#ff9443','#ff6519','#b12e0b','#ff9d62'],
 ['#ff8724','#ff6613','#ffae4c','#ff7b1b','#c54308','#ffb665'],
 ['#ffa726','#ff8517','#ffc45a','#ff9523','#d35b09','#ffcc73'],
 ['#ffc432','#ffa31d','#ffdc6a','#ffb52a','#df760b','#ffe181'],
 ['#ffdd56','#ffc032','#fff096','#ffd250','#eb930e','#fff2a3'],
 ['#fff3ae','#ffe277','#fffbd6','#ffed8b','#eeaf2e','#fff9c9']
]
const gradient=(name,start,end,reverse=false)=>'<linearGradient id="'+name+'" x1="0" x2="'+(reverse?'.78':'.15')+'" y1="0" y2="1"><stop stop-color="'+start+'"/><stop offset="1" stop-color="'+end+'"/></linearGradient>'
stage.innerHTML='<svg role="img" aria-label="Sales report flame graph" viewBox="0 0 820 540"><defs>'+
 theme.map((colors,i)=>gradient('face'+i,colors[0],colors[1])+gradient('cap'+i,colors[2],colors[3],true)).join('')+
 '<radialGradient id="glow"><stop stop-color="#ff5019" stop-opacity=".22"/><stop offset="1" stop-color="#ec2312" stop-opacity="0"/></radialGradient>'+
 '<pattern id="lines" width="34" height="28" patternUnits="userSpaceOnUse"><path d="M0 28V0H34" fill="none" stroke="#fff7cf" stroke-opacity=".25" stroke-width="1"/></pattern></defs>'+
 '<ellipse cx="410" cy="365" rx="410" ry="224" fill="url(#glow)"/><g class="blocks"></g></svg><div id="tip" hidden></div>'
const scene=$('#layers svg'),holder=$('.blocks'),tip=$('#tip')
// Identify the sampled work itself, without charging a caller twice.
const hottest=[0,1].map(side=>{
 const self=nodes.map(n=>n.samples[side])
 for(const n of nodes)if(n.parent>=0)self[n.parent]-=n.samples[side]
 return self.indexOf(Math.max(...self))
})
const hot=n=>n.id===hottest[mode]
let mode=0,fraction=0,intro=reduce.matches?1:0,selected=-1,hovered=-1
const initialYaw=.44,initialPitch=.37
let yaw=initialYaw,pitch=initialPitch,sideOrder,orbit,morph,opening,drag,raf
const clamp=(v,min,max)=>Math.min(max,Math.max(min,v))
const blend=(a,b,k)=>a+(b-a)*k
const mix=pair=>blend(pair[0],pair[1],fraction)
const set=(el,k,v)=>el.setAttribute(k,v)
const weight=n=>n.width[mode]*100
function percent(n){
 const share=weight(n)
 return (share===100?'100':share<.1?'<0.1':share.toFixed(1))+'%'
}
const meshes=nodes.map(n=>{
 const g=document.createElementNS('http://www.w3.org/2000/svg','g')
 g.dataset.node=n.id;g.dataset.depth=n.depth;g.dataset.label=n.label
 const palette=Math.min(n.depth,theme.length-1)
 const c=theme[palette]
 g.innerHTML='<path class="end" fill="'+c[4]+'"/><path class="cap" fill="url(#cap'+palette+')"/><path class="grid" fill="url(#lines)"/><path class="front" fill="url(#face'+palette+')"/><path class="lip" fill="none"/><text></text>'
 g.style.setProperty('--edge-color',c[5])
 holder.append(g)
 const [end,cap,grid,front,lip,text]=g.children
 return {g,end,cap,grid,front,lip,text}
})
function reorder(){
 const side=yaw>=0?1:-1
 if(side===sideOrder)return
 sideOrder=side
 // Back faces first. The left-to-right order of sibling calls never changes.
 const order=nodes.slice().sort((a,b)=>a.depth-b.depth||side*(a.id-b.id))
 for(const n of order)holder.append(meshes[n.id].g)
}
function draw(){
 reorder()
 const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch)
 const X=365,Z=68,gap=6,step=49,H=step*8-gap
 const scale=Math.min(1,394/(X*cy+Z*Math.abs(sy)),256/(H/2*cp+(X*Math.abs(sy)+Z*cy)*sp))
 const u=cy*scale,v=sy*sp*scale,w=cp*scale,backX=sy*scale,backY=cy*sp*scale
 set($('#lines'),'patternTransform','matrix('+[u,v,-backX,backY,410,270].join(' ')+')')
 const size=clamp(14.5*820/Math.max(250,stage.clientWidth),16,27)
 const position=(x,y,z)=>[410+u*x-backX*z,270+v*x+backY*z-w*(y-H/2)]
 const point=p=>p[0].toFixed(2)+' '+p[1].toFixed(2)
 const face=(a,b,c,d)=>'M'+point(a)+'L'+point(b)+'L'+point(c)+'L'+point(d)+'Z'
 set(scene,'data-yaw',yaw.toFixed(3));set(scene,'data-pitch',pitch.toFixed(3))
 set(scene,'data-mix',fraction.toFixed(4))
 for(const n of nodes){
   const m=meshes[n.id],width=2*X*mix(n.width),rise=clamp(intro*1.73-n.depth*.103,0,1)
   const invisible=width<.05||rise<=.002
   m.g.style.display=invisible?'none':''
   if(invisible)continue
   const inset=Math.min(2,width*.1)
   const x1=-X+2*X*mix(n.left)+inset,x2=x1+width-2*inset
   const base=n.depth*step*rise,top=base+(step-gap)*rise
   const a=position(x1,base,Z),b=position(x2,base,Z),c=position(x2,top,Z),d=position(x1,top,Z)
   const e=position(x1,top,-Z),f=position(x2,top,-Z)
   const cap=face(d,c,f,e)
   set(m.front,'d',face(a,b,c,d));set(m.cap,'d',cap)
   set(m.grid,'d',cap)
   set(m.lip,'d','M'+point(d)+'L'+point(c))
   set(m.end,'d',sy>0?face(c,b,position(x2,base,-Z),f):face(d,a,position(x1,base,-Z),e))
   m.g.style.opacity=String(Math.min(1,width/1.9)*rise)
   const [long,short]=detail[n.label]
   const label=width>long.length*size*.57+23?long:width>short.length*size*.57+13?short:''
   if(m.text.textContent!==label)m.text.textContent=label
   if(label){
     const center=position((x1+x2)/2,(base+top)/2,Z)
     set(m.text,'transform','matrix('+[u,v,0,w,...center].join(' ')+')')
     set(m.text,'font-size',size)
     m.text.style.opacity=String(clamp((rise-.68)/.32,0,1))
   }
 }
}
function emphasize(id){
 const ancestry=new Set()
 for(let key=id;key>=0;key=nodes[key].parent)ancestry.add(key)
 for(const n of nodes){
   const g=meshes[n.id].g
   g.classList.toggle('chosen',id===n.id)
   g.classList.toggle('ancestor',id!==n.id&&ancestry.has(n.id))
 }
}
function describe(id){
 const n=nodes[id]
 if(!n.samples[mode])return
 selected=id
 $('#frame').value=String(id)
 $('#share').textContent=percent(n)+' of samples'
 $('#reason').textContent=mode===1&&hot(n)?'One price index replaced 900 scans. On its own, the order reader now does more work than any other single step.':detail[n.label][2]
 $('#finding').dataset.focus=hot(n)?'hot':'other'
 emphasize(id)
}
function updatePicker(){
 const select=$('#frame')
 const choices=nodes.filter(n=>n.samples[mode]>0)
 select.replaceChildren()
 for(const n of choices){
   const same=choices.filter(other=>other.label===n.label)
   const label=detail[n.label][0]+(same.length>1&&same[0]!==n?' · '+detail[nodes[n.parent].label][0]:'')
   select.add(new Option(label,String(n.id)))
 }
 for(const n of nodes)meshes[n.id].g.classList.toggle('hot',hot(n))
 describe(hottest[mode])
}
function clearHover(){
 if(hovered!==-1)emphasize(selected)
 hovered=-1;tip.hidden=true
}
function reveal(id){
 if(!nodes[id].samples[mode])return
 describe(id)
 enter($('#reason'),0,4)
}
$('#frame').onchange=()=>reveal(Number($('#frame').value))
$('#gain').innerHTML='<strong>'+((totals[0]-totals[1]).toFixed(2))+' s saved</strong> over 10,000 sales reports'
$('#rawBefore').textContent=seconds(totals[0])
$('#rawAfter').textContent=seconds(totals[1])
function switchMode(next){
 if(mode===next)return
 clearHover()
 morph?.stop()
 mode=next
 stage.dataset.view=next?'after':'before'
 $$('[data-mode]').forEach((b,i)=>set(b,'aria-pressed',i===next))
 updatePicker()
 enter($('#reason'),0,5)
 if(reduce.matches){fraction=next;draw();return}
 morph=Motion.animate(fraction,next,{duration:.82,ease:[.42,.04,.12,1],onUpdate:x=>{fraction=x;draw()},onComplete:()=>{fraction=next;draw()}})
}
$$('[data-mode]').forEach((b,i)=>b.onclick=()=>switchMode(i))
function camera(a,b){
 clearHover()
 orbit?.stop()
 const fromYaw=yaw,fromPitch=pitch
 const move=k=>{yaw=blend(fromYaw,a,k);pitch=blend(fromPitch,b,k);draw()}
 if(reduce.matches)move(1)
 else orbit=Motion.animate(0,1,{duration:.46,ease,onUpdate:move})
}
const limit=a=>clamp(a,-1.01,1.01)
stage.onkeydown=e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||drag)return
 if(e.key==='ArrowLeft')camera(limit(yaw-initialYaw),pitch)
 else if(e.key==='ArrowRight')camera(limit(yaw+initialYaw),pitch)
 else if(e.key==='Home')camera(initialYaw,initialPitch)
 else return
 e.preventDefault()
}
const frameAt=e=>{
 const g=e.target.closest('[data-node]')
 return g?Number(g.dataset.node):-1
}
function onMouse(e){
 const id=frameAt(e)
 if(id<0||!nodes[id].samples[mode]){clearHover();return}
 const n=nodes[id]
 if(id!==hovered){
   emphasize(id)
   hovered=id
   tip.textContent=detail[n.label][0]+' · '+percent(n)
   tip.hidden=false
 }
 const rect=stage.getBoundingClientRect()
 tip.style.left=clamp(e.clientX-rect.left+12,0,rect.width-tip.offsetWidth)+'px'
 tip.style.top=Math.max(2,e.clientY-rect.top-44)+'px'
}
function stopOpening(){
 opening?.stop()
 if(intro<1){intro=1;draw()}
}
stage.onpointerdown=e=>{
 if(!e.isPrimary||e.button!==0)return
 clearHover();stopOpening();orbit?.stop()
 drag={pointer:e.pointerId,x:e.clientX,y:e.clientY,yaw,pitch,id:frameAt(e),moved:false}
 stage.setPointerCapture(e.pointerId)
}
stage.onpointermove=e=>{
 if(!drag){if(e.pointerType==='mouse')onMouse(e);return}
 if(e.pointerId!==drag.pointer)return
 const dx=e.clientX-drag.x,dy=e.clientY-drag.y
 if(!drag.moved&&Math.hypot(dx,dy)<5)return
 drag.moved=true
 stage.classList.add('turning')
 yaw=limit(drag.yaw+dx*2.5/stage.clientWidth)
 pitch=clamp(drag.pitch-dy*1.15/stage.clientHeight,.08,.67)
 if(!raf)raf=requestAnimationFrame(()=>{raf=0;draw()})
}
function finishDrag(e){
 if(!drag||drag.pointer!==e.pointerId)return
 const {moved,id}=drag
 drag=null
 stage.classList.remove('turning')
 if(!moved&&id>=0&&e.type==='pointerup')reveal(id)
}
stage.onpointerup=stage.onpointercancel=stage.onlostpointercapture=finishDrag
stage.onpointerleave=clearHover
document.addEventListener('keydown',e=>{if(e.key==='Escape')clearHover()})
stage.dataset.view='before'
updatePicker()
draw()
if(!reduce.matches)opening=Motion.animate(0,1,{duration:1.06,ease:[.32,.16,.18,1],onUpdate:n=>{intro=n;draw()}})
new ResizeObserver(draw).observe(stage)
reduce.addEventListener('change',()=>{
 if(reduce.matches){opening?.stop();morph?.stop();orbit?.stop();intro=1;fraction=mode;draw()}
})
