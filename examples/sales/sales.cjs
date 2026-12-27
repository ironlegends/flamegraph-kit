'use strict'
const fs=require('node:fs'),assert=require('node:assert/strict')
const header='order,customer,subtotal,tax,total'
function fixture(){
 const prices=Array.from({length:768},(_,sku)=>({sku,cents:100+(sku*313%1799)}))
 const orders=[],out=[header]
 const asCash=cents=>Math.floor(cents/100)+'.'+String(cents%100).padStart(2,'0')
 for(let i=0;i<180;i++){
   const lines=[]
   let sum=0
   for(let j=0;j<5;j++){
     const sku=(i*79+j*47)%prices.length,qty=1+(i+j)%7
     lines.push([sku,qty])
     sum+=qty*prices[sku].cents
   }
   const tax=Math.floor((sum+5)/10)
   orders.push({id:i+1,name:'  Store   '+i+', North  ',lines})
   out.push([i+1,'"Store '+i+', North"',asCash(sum),asCash(tax),asCash(sum+tax)].join(','))
 }
 return {rows:JSON.stringify(orders),prices,want:out.join('\n')}
}
function decodeOrders(rows){return JSON.parse(rows)}
function cleanName(text){return text.trim().replace(/\s+/g,' ')}
function checkLine(line){
 if(!Array.isArray(line)||line.length!==2||!Number.isSafeInteger(line[0])||!Number.isSafeInteger(line[1])||line[1]<=0)throw Error('Invalid item')
}
function checkOrder(order){
 if(!Number.isSafeInteger(order.id)||typeof order.name!=='string')throw Error('Unknown order')
 for(const line of order.lines)checkLine(line)
 order.name=cleanName(order.name)
}
function readOrders(rows){
 const orders=decodeOrders(rows)
 for(const order of orders)checkOrder(order)
 return orders
}
function buildIndex(products){
 const result=new Map()
 for(const item of products)result.set(item.sku,item)
 return result
}
function scanProducts(products,id){
 for(let i=0;i<products.length;i++)if(products[i].sku===id)return products[i]
}
function findProduct(catalogue,id){
 const item=catalogue.index?catalogue.index.get(id):scanProducts(catalogue.prices,id)
 if(!item)throw Error('Missing product')
 return item
}
function unitPrice(line,catalogue){
 const item=findProduct(catalogue,line[0])
 if(!Number.isSafeInteger(item.cents)||item.cents<0)throw Error('Invalid price')
 return item.cents
}
function lineTotal(line,catalogue){return line[1]*unitPrice(line,catalogue)}
function subtotal(lines,catalogue){
 let total=0
 for(const line of lines)total+=lineTotal(line,catalogue)
 return total
}
function salesTax(value){return Math.round(value/10)}
function invoice(order,catalogue){
 const net=subtotal(order.lines,catalogue),tax=salesTax(net)
 return {id:order.id,name:order.name,subtotal:net,tax,total:net+tax}
}
function billOrders(orders,products,indexed){
 const catalogue={prices:products,index:indexed?buildIndex(products):null}
 const output=[]
 for(const order of orders)output.push(invoice(order,catalogue))
 return output
}
function formatMoney(cents){return (cents/100).toFixed(2)}
function quoteField(field){return '"'+field.replaceAll('"','""')+'"'}
function escapeName(name){return /[",\r\n]/.test(name)?quoteField(name):name}
function amountColumns(row){
 return [formatMoney(row.subtotal),formatMoney(row.tax),formatMoney(row.total)].join(',')
}
function formatRow(row){
 return [String(row.id),escapeName(row.name),amountColumns(row)].join(',')
}
function writeCSV(totals){
 const parts=[header]
 for(const row of totals)parts.push(formatRow(row))
 return parts.join('\n')
}
function buildReport(rows,prices,indexed){
 const orders=readOrders(rows)
 const totals=billOrders(orders,prices,indexed)
 return writeCSV(totals)
}
module.exports={buildReport,fixture}
function trial(mode,file){
 const {rows,prices,want}=fixture()
 const run=indexed=>{
   const start=process.hrtime.bigint()
   const csv=buildReport(rows,prices,indexed)
   const elapsed=Number(process.hrtime.bigint()-start)
   assert.equal(csv,want)
   assert(elapsed>0)
   return elapsed
 }
 if(mode==='before'||mode==='after'){
   for(let i=0;i<12000;i++)run(mode==='after')
   return
 }
 assert(mode==='timing' && file, 'Expected timing <output prefix>, before or after')
 for(let i=0;i<100;i++){run(false);run(true)}
 function collect(n,aa){
   const result=[]
   for(let i=0;i<n;i++){
     const pair={id:String(i),order:i%2?'BA':'AB'}
     for(const side of pair.order.toLowerCase())pair[side]=Array.from({length:100},()=>run(side==='b'&&!aa))
     result.push(pair)
   }
   return result
 }
 const ctx={scenario:'sales-180-orders-900-lines-768-products',mode:'warm',metric:'latency',unit:'ns',better:'lower',platform:[process.platform,process.arch,process.version].join(' ')}
 const aa=collect(10,true),pairs=collect(100,false)
 const output={before:{...ctx,revision:'scan'},after:{...ctx,revision:'index'},pairs}
 fs.writeFileSync(file+'.json',JSON.stringify(output),{flag:'wx'})
 fs.writeFileSync(file+'-aa.json',JSON.stringify({...output,after:output.before,pairs:aa}),{flag:'wx'})
 for(const blocks of [aa,pairs]){
   const times=['a','b'].map(k=>blocks.flatMap(b=>b[k]).reduce((x,y)=>x+y)/1e9)
   console.log(blocks.length*100,'runs per method',times,'s')
 }
}
if(require.main===module)trial(process.argv[2],process.argv[3])
