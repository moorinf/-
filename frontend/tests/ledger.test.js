import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {dashboard,offlinePost,plan,rows} from '../src/ledger.js'
import {toCsv} from '../src/csv.js'
const sample=()=>JSON.parse(readFileSync(new URL('../../backend/src/main/resources/sample.json',import.meta.url),'utf8'))

test('盘亏与领用分别统计，二号仓不变',()=>{
  const s=sample()
  const go=(requestId,type,quantity,version)=>offlinePost(s,{requestId,type,warehouseId:1,partId:1,quantity,version,note:'验收'})
  go('a','OUT',6,0)
  go('a','OUT',6,0)
  assert.equal(rows(s).balances[0].low,false)
  go('b','OUT',2,1)
  assert.throws(()=>go('c','OUT',11,2))
  assert.throws(()=>go('d','COUNT',9,1))
  go('e','COUNT',9,2)
  const b=rows(s).balances[0]
  assert.deepEqual([b.qty,b.low,b.out14],[9,true,8])
  assert.deepEqual([0,7,14].map(x=>plan(9,12,8,x).suggested),[3,7,11])
  go('f','IN',8,3)
  const result=rows(s)
  const d=dashboard(result.balances,result.flows,14)
  assert.equal(result.flows.length,56)
  assert.deepEqual([result.balances[0].qty,result.balances[1].qty],[17,7])
  assert.deepEqual([d.inMoney,d.outMoney],[2740.30,9203.10])
})
test('零实盘与非法输入',()=>{
  const data=sample()
  const cmd={requestId:'e',type:'COUNT',warehouseId:1,partId:1,quantity:0,version:0,note:'货架复点'}
  for (const n of [null,0.5,1000000,-1]) assert.throws(()=>offlinePost(data,{...cmd,quantity:n}))
  assert.equal(offlinePost(data,cmd).delta,-18)
  assert.equal(plan(12,12,8,7).suggested,0)
})
test('导出保留数字，防止内容被当成公式',()=>{
  const csv=toCsv([{label:'差额',key:'v'}],[{v:-1},{v:'=1+1'},{v:'甲,乙'}])
  assert.ok(csv.startsWith('\ufeff差额\r\n-1\r\n'))
  assert.ok(csv.includes("'=1+1"))
  assert.ok(csv.includes('"甲,乙"'))
})
