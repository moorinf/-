<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { money } from './ledger'
echarts.use([LineChart,GridComponent,TooltipComponent,LegendComponent,CanvasRenderer])
const props = defineProps({series:Array})
const plot = ref()
let chart, observer
const paint = () => {
  if (!chart) return
  chart.setOption({
    animation:false,
    grid:{left:58,top:16,right:21,bottom:31}, textStyle:{fontFamily:'Microsoft YaHei, sans-serif'},
    tooltip:{trigger:'axis',valueFormatter:n=>'¥'+money(n)},
    xAxis:{type:'category',data:props.series.map(d=>d.date),boundaryGap:false,
      axisLine:{show:false},axisTick:{show:false},axisLabel:{color:'#697d94',fontSize:11,margin:12}},
    yAxis:{type:'value',splitNumber:4,axisLabel:{color:'#697d94',fontSize:11,margin:14},
      splitLine:{lineStyle:{type:'dashed',color:'#dce5ee'}}},
    series:[['入库金额','inMoney','#3169e8','rgba(49,105,232,0.18)'],['领用金额','outMoney','#049781','rgba(4,151,129,0.12)']].map(([name,field,color,shade])=>({
      type:'line',name,smooth:0.2,symbol:'circle',symbolSize:6,showSymbol:true,
      itemStyle:{color,borderColor:'white',borderWidth:1.3}, lineStyle:{color,width:2.8},
      areaStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:shade},{offset:1,color:'#ffffff06'}])},
      data:props.series.map(d=>d[field])
    }))
  })
}
watch(()=>props.series,paint,{deep:true})
onMounted(()=>{chart=echarts.init(plot.value);paint();observer=new ResizeObserver(()=>chart.resize());observer.observe(plot.value)})
onBeforeUnmount(()=>{observer?.disconnect();chart?.dispose()})
</script>
<template><div ref="plot" class="plot" role="img" aria-label="按日统计的入库与领用金额折线图，单位为元"></div></template>
