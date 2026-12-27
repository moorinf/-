<script setup>
import { ref,computed,onMounted,watch } from 'vue'
import {
  Layers3,Boxes,LayoutDashboard,ClipboardList,ArrowUpFromLine,ArrowDownToLine,
  ScanLine,ChartNoAxesCombined,ChevronRight,ChevronsUpDown,CalendarDays,
  Warehouse,TriangleAlert,Search,Download,ArrowRight,RotateCcw,CheckCircle2,
  Sparkles,ShieldCheck,Database,Landmark,Info
} from 'lucide-vue-next'
import seed from '../../backend/src/main/resources/sample.json'
import trial from '../../evidence/model-trial.json'
import { rows, dashboard, money, signed, plan, actions } from './ledger'
import { offlinePost } from './ledger'
import { downloadCsv } from './csv'
import Operation from './Operation.vue'
import Chart from './Chart.vue'

const offline=location.protocol==='file:'
const data=ref(null),error=ref(''),toast=ref(''),page=ref('overview'),wh=ref(0),days=ref(14)
const search=ref(''),onlyLow=ref(false),filter=ref(''),op=ref(null),lead=ref(7),chosen=ref('1-1')
const nav=[['overview','库存总览',LayoutDashboard],['inventory','库存台账',Boxes],['flows','出入库流水',ClipboardList],
           ['counts','库存盘点',ScanLine],['stats','统计报表',ChartNoAxesCombined],['plan','补货分析',Sparkles]]
const title=computed(()=>nav.find(t=>t[0]===page.value)[1])
const calculated=computed(()=>data.value?rows(data.value):{balances:[],flows:[]})
const all=computed(()=>calculated.value.balances)
const scoped=computed(()=>all.value.filter(b=>!wh.value||b.warehouseId===wh.value))
const transactions=computed(()=>calculated.value.flows.filter(f=>!wh.value||f.warehouseId===wh.value))
const report=computed(()=>dashboard(scoped.value,transactions.value,days.value))
const matches=b=>[b.info.name,b.info.code,b.info.spec,b.info.category,b.warehouse].join(' ').toLowerCase().includes(search.value.trim().toLowerCase())
const list=computed(()=>scoped.value.filter(b=>matches(b)&&(!onlyLow.value||b.low)))
const records=computed(()=>transactions.value.filter(f=>matches(f.item)&&(!filter.value||filter.value===f.type)))
const selected=computed(()=>scoped.value.find(b=>b.key===chosen.value)||scoped.value[0])
const estimate=computed(()=>plan(selected.value.qty,selected.value.safety,selected.value.out14,lead.value))
const cards=computed(()=>[
 ['库存参考价值','¥ '+money(report.value.value),Landmark,'blue',report.value.parts+' 种备件 · '+scoped.value.length+' 条库存'],
 ['入库金额','¥ '+money(report.value.inMoney),ArrowDownToLine,'mint',report.value.inbound.length+' 笔采购入库'],
 ['领用金额','¥ '+money(report.value.outMoney),ArrowUpFromLine,'purple',report.value.outbound.length+' 笔领用出库'],
 ['低库存预警',report.value.low.length,TriangleAlert,'amber','低于各仓安全库存']
])
let timer
function flash(msg){toast.value=msg;clearTimeout(timer);timer=setTimeout(()=>toast.value='',2600)}
async function api(path,init) {
  const response=await fetch('/api/'+path,init)
  const body=await response.json()
  if(!response.ok) throw Error(body.message||'服务端未能完成操作')
  return body
}
async function init(){
  error.value=''
  try { data.value=offline?structuredClone(seed):await api('state') }
  catch { error.value='暂时无法读取库存。请确认本机服务已启动，再重试。' }
}
onMounted(init)
async function send(cmd) {
  if(offline) return offlinePost(data.value,cmd)
  const f=await api('movements',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(cmd)})
  data.value=await api('state')
  return f
}
function saved(f){
  op.value=null
  const b=all.value.find(z=>z.key===f.warehouseId+'-'+f.partId)
  flash(actions[f.type]+'已记录，'+b.warehouse+'结余 '+f.afterQty+' '+b.info.unit)
}
function open(kind,b){op.value={kind,start:b||list.value[0]||scoped.value[0]}}
function go(p,q='',low=false){
  page.value=p;search.value=q;onlyLow.value=low;filter.value='';window.scrollTo(0,0)
}
watch(wh,()=>{search.value='';onlyLow.value=false;chosen.value=(wh.value||1)+'-1'},{flush:'sync'})
function analyze(b){chosen.value=b.key;go('plan')}
function reset(){
  if(!confirm('将清除本页的模拟操作并恢复最初的样例。确定继续？'))return
  init();wh.value=0;days.value=14;chosen.value='1-1';lead.value=7;go('overview');flash('已恢复初始样例')
}
function exportRows(){
  const flows=page.value==='flows', stats=page.value==='stats'
  const names=flows?['业务时间','备件','仓库','类型','变动','变动前','结余','参考金额','说明']:stats?['日期','入库金额','领用金额']:['编码','备件','规格','单位','仓库','现存','安全库存','参考价值']
  const body=flows?records.value.map(f=>[f.at,f.item.info.name,f.item.warehouse,actions[f.type],f.delta,f.beforeQty,f.afterQty,f.amount,f.note]):
    stats?report.value.daily.map(r=>[r.date,r.inMoney,r.outMoney]):list.value.map(b=>[b.info.code,b.info.name,b.info.spec,b.info.unit,b.warehouse,b.qty,b.safety,b.value])
  downloadCsv(title.value+'.csv',names.map((label,key)=>({label,key})),body)
}
</script>

<template>
<aside>
  <div class="brand"><div class="mark"><Layers3 :size="26" stroke-width="2.5"/></div><b>知仓</b><span>备件管理</span></div>
  <div class="subnav">仓库工作台</div>
  <template v-for="[key,name,icon] in nav" :key="key">
    <div v-if="key==='stats'" class="subnav lower">数据分析</div>
    <button :data-page="key" :class="{active:page===key}" @click="go(key)">
      <component :is="icon" :size="19"/>{{name}}
    </button>
  </template>
  <div class="rail-end"><div><Database :size="16"/>{{offline?'离线演示':'本机服务'}}</div><span>模拟数据 · 初期原型</span></div>
</aside>
<main>
  <header><div class="crumb">仓库工作台 <ChevronRight :size="15"/> <b>{{title}}</b></div>
    <div class="tools">
      <button v-if="offline" class="flat" @click="reset"><RotateCcw :size="15"/>恢复样例</button>
      <span class="date"><CalendarDays :size="16"/>业务日　2026.12.27</span>
      <span class="avatar">仓</span><b>仓库管理员</b>
    </div>
  </header>
  <div v-if="error" class="empty">{{error}} <button @click="init">重试</button></div>
  <div v-else-if="!data" class="empty">正在读取样例…</div>
  <div v-else class="workspace">
    <div class="heading">
      <h1>{{title}}</h1>
      <label class="warehouse">
        <Warehouse :size="16"/><select aria-label="选择仓库" v-model="wh">
          <option :value="0">全部仓库</option><option v-for="w in data.warehouses" :value="w.id" :key="w.id">{{w.name}}</option>
        </select><ChevronsUpDown :size="14"/>
      </label>
      <div class="spacer"></div>
      <template v-if="['overview','inventory','flows'].includes(page)">
        <button class="secondary" @click="open('IN')"><ArrowDownToLine :size="16"/>采购入库</button>
        <button class="primary" @click="open('OUT')"><ArrowUpFromLine :size="16"/>领用出库</button>
      </template>
      <button v-else-if="page==='counts'" class="primary" @click="open('COUNT')"><ScanLine :size="16"/>开始盘点</button>
      <button v-else-if="page==='stats'" @click="exportRows"><Download :size="16"/>导出日报</button>
    </div>
    <template v-if="page==='overview'||page==='stats'">
      <div class="cards">
        <article class="kpi" v-for="([label,value,icon,tone,desc],i) in cards" :key="label" :class="tone">
          <div class="k-head"><span>{{label}}</span><span class="k-icon"><component :is="icon" :size="18"/></span></div>
          <div class="metric">{{value}}<small v-if="i===3"> 条</small></div>
          <div class="k-desc">{{desc}}<button v-if="i===3" class="link" @click="go('inventory','',true)">查看 <ChevronRight :size="14"/></button></div>
        </article>
      </div>
      <div class="charts">
        <article><div class="panel-title"><h2>出入库趋势</h2><span class="muted">金额 / 元</span>
          <div class="spacer"></div><div class="key"><i></i>入库<i></i>领用</div>
          <select aria-label="统计时段" v-model="days"><option :value="14">近 14 天</option><option :value="7">近 7 天</option></select>
        </div><Chart :series="report.daily"/></article>
        <article><div class="panel-title"><h2>备件消耗排行</h2><div class="spacer"></div><span class="muted">近 {{days}} 天 · 元</span></div>
          <div class="ranks">
            <button v-for="(r,i) in report.rank.slice(0,5)" :key="r.info.id" class="rank" @click="go('flows',r.info.code);filter='OUT'">
              <b>{{i+1}}</b><span>{{r.info.name}}</span>
              <div class="track"><div :style="{width:r.amount/report.rank[0].amount*100+'%'}"></div></div><strong>{{money(r.amount)}}</strong>
            </button>
          </div>
        </article>
      </div>
      <article v-if="page==='overview'" class="box">
        <div class="panel-title"><h2>低库存预警</h2><span class="counter">{{report.low.length}}</span><div class="spacer"></div>
          <button class="link" @click="go('inventory','',true)">查看全部 <ArrowRight :size="15"/></button></div>
        <div class="table-wrap"><table><thead><tr><th>备件名称</th><th>规格型号</th><th>仓库</th><th>现存 / 安全库存</th><th>缺口</th><th>操作</th></tr></thead>
          <tbody><tr v-for="b in report.low.slice(0,5)" :key="b.key">
            <td><b>{{b.info.name}}</b></td><td>{{b.info.spec}}</td><td>{{b.warehouse}}</td>
            <td><div class="capacity"><span>{{b.qty}} / {{b.safety}}</span><div class="track"><div :style="{width:b.qty/b.safety*100+'%'}"></div></div></div></td>
            <td><span class="pill danger">缺 {{b.safety-b.qty}} {{b.info.unit}}</span></td>
            <td><button class="link" @click="analyze(b)">补货分析</button></td></tr></tbody></table></div>
        <div class="empty" v-if="!report.low.length">当前仓库没有低于安全库存的备件</div>
      </article>
      <article v-else class="box"><div class="panel-title"><h2>每日收发明细</h2><span class="muted">不含盘点差异</span></div>
        <div class="table-wrap"><table><thead><tr><th>日期</th><th>入库笔数</th><th>入库金额（元）</th><th>领用笔数</th><th>领用金额（元）</th></tr></thead>
          <tbody><tr v-for="r in [...report.daily].reverse()" :key="r.date"><td>{{r.date}}</td><td>{{report.inbound.filter(f=>f.at.slice(5,10).replace('-','/')===r.date).length}}</td><td>{{money(r.inMoney)}}</td><td>{{report.outbound.filter(f=>f.at.slice(5,10).replace('-','/')===r.date).length}}</td><td>{{money(r.outMoney)}}</td></tr></tbody>
        </table></div>
      </article>
    </template>
    <template v-else-if="['inventory','counts','flows'].includes(page)">
      <div v-if="page==='counts'" class="tip"><Info :size="17"/>输入货架实盘数量，系统自动计算与账面数的差额。盘盈盘亏单列，不计入领用。</div>
      <article class="box">
        <div class="filters">
          <label class="search"><Search :size="17"/><input aria-label="搜索备件" v-model="search" placeholder="搜索名称、编码或规格"></label>
          <select aria-label="库存状态" v-if="page!=='flows'" v-model="onlyLow"><option :value="false">全部状态</option><option :value="true">低于安全库存</option></select>
          <select aria-label="业务类型" v-else v-model="filter"><option value="">全部业务</option><option v-for="(v,k) in actions" :key="k" :value="k">{{v}}</option></select>
          <span class="muted">共 {{page==='flows'?records.length:list.length}} 条</span>
          <div class="spacer"></div><button @click="exportRows"><Download :size="15"/>导出 CSV</button>
        </div>
        <div class="table-wrap">
          <table class="roomy" v-if="page!=='flows'">
            <thead><tr><th>备件名称 / 编码</th><th>规格型号</th><th>仓库</th><th>账面数量</th><th>安全库存</th><th v-if="page==='inventory'">参考单价</th><th v-else>最近盘点差异</th><th>库存状态</th><th>操作</th></tr></thead>
            <tbody><tr v-for="b in list" :key="b.key" :data-item="b.key">
              <td><b>{{b.info.name}}</b><small>{{b.info.code}}</small></td><td>{{b.info.spec}}</td><td>{{b.warehouse}}</td>
              <td><strong>{{b.qty}}</strong> {{b.info.unit}}</td><td>{{b.safety}} {{b.info.unit}}</td>
              <td v-if="page==='inventory'">¥ {{money(b.info.price)}}</td><td v-else>{{b.history.some(f=>f.type==='COUNT')?signed(b.history.filter(f=>f.type==='COUNT').at(-1).delta)+' '+b.info.unit:'尚未盘点'}}</td>
              <td><span class="pill" :class="{danger:b.low}"><i></i>{{b.low?'库存偏低':'库存正常'}}</span></td>
              <td><div class="row-actions"><button class="link" @click="open('COUNT',b)">盘点</button><button class="link" @click="go('flows',b.info.code);wh=b.warehouseId;search=b.info.code">流水</button><button class="link" v-if="page==='inventory'" @click="analyze(b)">分析</button></div></td>
            </tr></tbody>
          </table>
          <table class="roomy" v-else>
            <thead><tr><th>单号 / 时间</th><th>业务类型</th><th>备件名称</th><th>仓库</th><th>数量变化</th><th>变动前 → 结余</th><th>参考金额</th><th>业务说明</th></tr></thead>
            <tbody><tr v-for="f in records" :key="f.id">
              <td><b>{{ {IN:'RK',OUT:'CK',COUNT:'PD'}[f.type] }}-{{String(f.id).padStart(4,'0')}}</b><small>{{f.at.slice(5,19).replace('T',' ')}}</small></td>
              <td><span class="pill" :class="f.type">{{actions[f.type]}}</span></td>
              <td><b>{{f.item.info.name}}</b><small>{{f.item.info.spec}}</small></td><td>{{f.item.warehouse}}</td>
              <td><strong :class="f.delta<0?'orange':'green'">{{signed(f.delta)}}</strong> {{f.item.info.unit}}</td>
              <td>{{f.beforeQty}} <span class="arr">→</span> <strong>{{f.afterQty}}</strong></td>
              <td>¥ {{money(f.amount)}}</td><td class="note">{{f.note}}</td></tr></tbody>
          </table>
        </div>
        <div v-if="!(page==='flows'?records.length:list.length)" class="empty">没有匹配的记录。<button class="link" @click="go(page)">清除筛选</button></div>
      </article>
    </template>
    <template v-else-if="page==='plan'">
      <article class="analysis">
        <div class="panel-title"><h2>补货试算</h2>
          <select aria-label="分析对象" v-model="chosen"><option v-for="b in scoped" :key="b.key" :value="b.key">{{b.warehouse}}　{{b.info.name}}　{{b.info.spec}}</option></select><div class="spacer"></div>
          <span class="muted">预计到货</span><select aria-label="预计到货天数" v-model="lead"><option v-for="d in [0,3,7,14]" :key="d" :value="d">{{d}} 天</option></select>
        </div>
        <div class="formula">
          <div><span>现存数量</span><b>{{selected.qty}} <small>{{selected.info.unit}}</small></b><small>安全库存 {{selected.safety}} {{selected.info.unit}}</small></div>
          <ChevronRight/><div><span>安全库存缺口</span><b>{{estimate.gap}}</b><small>只取正差额</small></div>
          <b>＋</b><div><span>等待期预计领用</span><b>{{estimate.cover}}</b><small>{{selected.out14}} ÷ 14 × {{lead}}，向上取整</small></div>
          <ChevronRight/><div class="result"><span>建议补货量</span><b>{{estimate.suggested}} <small>{{selected.info.unit}}</small></b><small>参考金额 ¥ {{money(estimate.suggested*selected.info.price)}}</small></div>
        </div>
        <p class="tip"><ShieldCheck :size="18"/>仅低于安全库存时触发。请先核对在途订单、实际交期和包装规格，再决定是否采购。</p>
      </article>
      <div class="split">
        <article><div class="panel-title"><h2>不同交期的影响</h2></div>
          <div class="table-wrap"><table><thead><tr><th>到货时间</th><th>预计领用</th><th>建议补货</th><th>参考金额</th></tr></thead>
          <tbody><tr v-for="n in [0,3,7,14]" :class="{chosen:n===lead}" :key="n">
            <td>{{n}} 天</td><td>{{plan(selected.qty,selected.safety,selected.out14,n).cover}} {{selected.info.unit}}</td>
            <td><b>{{plan(selected.qty,selected.safety,selected.out14,n).suggested}} {{selected.info.unit}}</b></td>
            <td>¥ {{money(plan(selected.qty,selected.safety,selected.out14,n).suggested*selected.info.price)}}</td>
          </tr></tbody></table></div>
          <p class="explain">仅按近 14 天的实际领用估算。盘点差异不计入消耗，未考虑预留、在途和突发大额需求。</p>
        </article>
        <article><div class="panel-title"><Sparkles class="blue" :size="19"/><h2>模型案例回放</h2><div class="spacer"></div><span class="muted">固定样例 · 非实时</span></div>
          <p class="case">一号仓 6204 轴承，复点后 9 只，假设 7 天到货</p>
          <p class="quote">{{trial.answer}}</p>
          <p class="review">复核意见　数字与规则一致，回复超出要求的 120 字。仅作解释，不自动生成订单。</p>
        </article>
      </div>
    </template>
    <footer>统计区间为模拟业务日。金额按固定参考单价计算，仅供方案验证。</footer>
    <Operation v-if="op" v-bind="op" :list="scoped" :post="send" @saved="saved" @close="op=null"/>
  </div>
  <div class="toast" v-if="toast" role="status"><CheckCircle2 :size="18"/>{{toast}}</div>
</main>
</template>
