<script setup>
import {ref,computed,onMounted,onUnmounted} from 'vue'
import {X,ArrowRight,TriangleAlert,Check,ScanLine,ArrowDownToLine,ArrowUpFromLine} from 'lucide-vue-next'
import {money,signed,actions} from './ledger'
const props=defineProps({start:Object,list:Array,kind:String,post:Function})
const emit=defineEmits(['close','saved'])
const key=ref(props.start.key), qty=ref(props.kind==='COUNT'?props.start.qty:null)
const reason=ref({OUT:'机修一班',IN:'采购到货',COUNT:'货架复点'}[props.kind])
const item=computed(()=>props.list.find(b=>b.key===key.value))
const amount=computed(()=>qty.value===''||qty.value==null ? null : Number(qty.value))
const delta=computed(()=>amount.value==null?0:props.kind==='COUNT'?amount.value-item.value.qty:props.kind==='OUT'?-amount.value:amount.value)
const next=computed(()=>item.value.qty+delta.value)
const disabled=computed(()=>amount.value==null||!Number.isInteger(amount.value)||amount.value<(props.kind==='COUNT'?0:1)||amount.value>999999||next.value<0||next.value>999999||!reason.value.trim())
const waiting=ref(false),error=ref(''),input=ref()
let requestId=crypto.randomUUID()
function changed(){
  requestId=crypto.randomUUID(); error.value=''
}
function select(){
  qty.value=props.kind==='COUNT'?item.value.qty:null
  changed()
}
async function submit(){
  if (disabled.value||waiting.value)return
  waiting.value=true
  const b=item.value
  try {
    const f=await props.post({requestId,warehouseId:b.warehouseId,partId:b.partId,type:props.kind,quantity:amount.value,version:b.version,note:reason.value.trim()})
    emit('saved',f)
  } catch(e) {error.value=e.message}
  finally {waiting.value=false}
}
const esc=e=>{if(e.key==='Escape'&&!waiting.value)emit('close')}
onMounted(()=>{input.value.focus();input.value.select();window.addEventListener('keydown',esc)})
onUnmounted(()=>window.removeEventListener('keydown',esc))
</script>
<template>
<div class="scrim" @click.self="!waiting&&emit('close')">
  <form class="dialog" role="dialog" aria-modal="true" :aria-label="actions[kind]" @submit.prevent="submit">
    <div class="dialog-title"><span class="dialog-icon"><component :is="{OUT:ArrowUpFromLine,IN:ArrowDownToLine,COUNT:ScanLine}[kind]"/></span>
      <h2>{{actions[kind]}}</h2><button class="icon end" type="button" aria-label="关闭" @click="emit('close')" :disabled="waiting"><X/></button></div>
    <div class="dialog-body">
      <label>仓库及备件<select v-model="key" @change="select" :disabled="waiting">
        <option v-for="b in list" :key="b.key" :value="b.key">{{b.warehouse}}　{{b.info.name}}　{{b.info.spec}}</option>
      </select></label>
      <div class="hint">{{item.info.code}}　参考单价 ¥{{money(item.info.price)}} / {{item.info.unit}}　安全库存 {{item.safety}} {{item.info.unit}}</div>
      <div class="fields">
        <label>{{ {IN:'入库数量',OUT:'领用数量',COUNT:'实盘数量'}[kind] }}（{{item.info.unit}}）<input ref="input" data-testid="quantity" v-model.number="qty" type="number" step="1" max="999999" :min="kind==='COUNT'?0:1" @input="changed" required :disabled="waiting" placeholder="输入整数"></label>
        <label>{{kind==='OUT'?'领用班组':'业务说明'}}<input v-model="reason" maxlength="100" @input="changed" required :disabled="waiting"></label>
      </div>
      <div class="preview">
        <div><small>当前账面</small><strong>{{item.qty}}</strong></div><ArrowRight/>
        <div><small>{{kind==='COUNT'?'盘点差异':'本次变化'}}</small><strong :class="delta<0?'orange':'green'">{{amount==null?'—':signed(delta)}}</strong></div><ArrowRight/>
        <div><small>{{kind==='COUNT'?'调整后库存':'操作后库存'}}</small><strong :class="next<item.safety?'orange':'blue'">{{amount==null||next<0?'—':next}}</strong></div>
      </div>
      <div v-if="error" class="notice bad" role="alert"><TriangleAlert/>{{error}}</div>
      <div v-else-if="next<0" class="notice bad" role="alert"><TriangleAlert/>库存不足，最多可领用 {{item.qty}} {{item.info.unit}}，本次未记账。</div>
      <div v-else-if="amount!=null&&next<item.safety" class="notice warn"><TriangleAlert/>低于安全库存 {{item.safety}} {{item.info.unit}}，缺口为 {{item.safety-next}} {{item.info.unit}}。</div>
      <div v-else class="notice"><Check/>{{amount==null?'填写数量后可预览余额。':next===item.safety?'正好达到安全库存，无需预警。':'操作后库存满足安全库存要求。'}}</div>
      <div class="record-price"><span>{{kind==='COUNT'?'差异参考金额':'本次参考金额'}}</span><strong>¥ {{money(Math.abs(delta)*item.info.price)}}</strong></div>
    </div>
    <div class="dialog-foot"><button type="button" @click="emit('close')" :disabled="waiting">取消</button><button class="primary" data-testid="submit" :disabled="disabled||waiting">{{waiting?'正在记账…':kind==='COUNT'?'确认盘点':kind==='OUT'?'确认出库':'确认入库'}}</button></div>
  </form>
</div>
</template>
