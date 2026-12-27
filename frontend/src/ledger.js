export const actions = { OUT:'领用出库', IN:'采购入库', COUNT:'库存盘点' }
export const money = v => Number(v).toLocaleString('zh-CN', {minimumFractionDigits:2, maximumFractionDigits:2})
export const signed = v => v>0?'+'+v:String(v)
export const period = (days=14) => Array.from({length:days},(_,i)=>'2026-12-'+String(28-days+i).padStart(2,'0'))
export const total = (list, calc) => list.reduce((n,r)=>n+Math.round(calc(r)*100),0)/100

// 仅在低于阈值时建议补至安全库存加等待期用量。窗口固定为十四个自然日。
export function plan(stock,safety,out14,leadDays) {
  const gap=Math.max(0,safety-stock)
  const cover=Math.ceil(out14*leadDays/14)
  return {gap,cover,suggested:gap>0?gap+cover:0}
}

export function rows(data) {
  const byId=(list,id)=>list.find(x=>x.id===id)
  const part=(p)=>byId(data.parts,p)
  const group=(w,p)=>w+'-'+p
  const balances=data.balances.map(b=>{
    const info=part(b.partId)
    const history=data.flows.filter(f=>f.warehouseId===b.warehouseId && f.partId===b.partId)
    const out14=total(history.filter(f=>f.type==='OUT'&&period().includes(f.at.slice(0,10))),f=>f.quantity)
    return {...b,info,key:group(b.warehouseId,b.partId),warehouse:byId(data.warehouses,b.warehouseId).name,
      supplier:byId(data.suppliers,info.supplierId).name,low:b.qty<b.safety,out14,
      value:Math.round(b.qty*info.price*100)/100,history}
  })
  return {balances, flows:data.flows.map(f=>({...f,item:balances.find(b=>b.key===group(f.warehouseId,f.partId))})).reverse()}
}

export function dashboard(balances,flows,days) {
  const dates=period(days)
  const selected=flows.filter(f=>dates.includes(f.at.slice(0,10)))
  const inbound=selected.filter(f=>f.type==='IN'), outbound=selected.filter(f=>f.type==='OUT')
  const daily=dates.map(date=>({
    date:date.slice(5).replace('-','/'),
    inMoney:total(inbound.filter(f=>f.at.startsWith(date)),f=>f.amount),
    outMoney:total(outbound.filter(f=>f.at.startsWith(date)),f=>f.amount)
  }))
  const rank=[...new Set(balances.map(b=>b.partId))].map(id=>{
    const info=balances.find(b=>b.partId===id).info
    const matches=outbound.filter(f=>f.partId===id)
    return {info,amount:total(matches,f=>f.amount),qty:total(matches,f=>f.quantity)}
  }).filter(r=>r.qty>0).sort((a,b)=>b.amount-a.amount||a.info.id-b.info.id)
  return {value:total(balances,r=>r.value),low:balances.filter(b=>b.low).sort((a,b)=>(a.qty/a.safety)-(b.qty/b.safety)),
    inMoney:total(inbound,f=>f.amount),outMoney:total(outbound,f=>f.amount),
    inbound,outbound,daily,rank,parts:new Set(balances.map(b=>b.partId)).size}
}

// 与后端使用同一份模拟输入。仅双击 HTML 时走内存分支，不会发送业务请求。
export function offlinePost(data,cmd) {
  const {requestId,type,warehouseId,partId,quantity,version,note}=cmd
  const b=data.balances.find(r=>r.warehouseId===warehouseId && r.partId===partId)
  if(!b||!requestId||!Object.hasOwn(actions,type)||!note?.trim()||note.length>100) throw Error('请检查备件和业务说明')
  const old=data.flows.find(f=>f.requestId===requestId)
  if(old) {
    if(['type','warehouseId','partId','quantity','note'].every(k=>old[k]===cmd[k])) return old
    throw Error('单据编号冲突')
  }
  if(!Number.isInteger(quantity)||quantity<0||quantity>999999||(!quantity&&type!=='COUNT')) throw Error('请输入允许范围内的整数')
  if(type==='COUNT'&&version!==b.version) throw Error('账面数已改变，请重新盘点')
  const delta=type==='COUNT'?quantity-b.qty:type==='OUT'?-quantity:quantity
  if(b.qty+delta<0 || b.qty+delta>999999) throw Error('余额超出允许范围')
  const unitPrice=data.parts.find(p=>p.id===partId).price
  const current=data.flows.filter(f=>f.at>='2026-12-27T14:00:00').length
  const at=new Date(Date.UTC(2026,11,27,14,0,current)).toISOString().slice(0,19)
  const flow={id:(data.flows.at(-1)?.id||0)+1,requestId,warehouseId,partId,type,quantity,delta,
    beforeQty:b.qty,afterQty:b.qty+delta,unitPrice,amount:Math.round(Math.abs(delta)*unitPrice*100)/100,note:note.trim(),at}
  data.flows.push(flow)
  b.qty=flow.afterQty
  b.version+=1
  return flow
}
