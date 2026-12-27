// UI rehearsal: run against a disposable sample or the built, offline HTML.
// Node.js 22+, Chromium via Playwright or set BROWSER_PATH to a local browser.
import {chromium} from '@playwright/test'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdir,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
const [dest,input='dist/index.html']=process.argv.slice(2)
if(!dest) throw Error('Supply a fresh screenshot directory')
const url=input.startsWith('http://127.0.0.1:')?input:pathToFileURL(resolve(input)).href
await mkdir(dest,{recursive:false})
const browser=await chromium.launch({executablePath:process.env.BROWSER_PATH,headless:true})
const page=await browser.newPage({viewport:{width:1440,height:950},deviceScaleFactor:1.5,locale:'zh-CN'})
const errors=[], trace=[]
page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)})
page.on('response',r=>{if(r.url().includes('/api/'))trace.push([r.request().method(),r.status()])})
page.setDefaultTimeout(6500)
async function snap(name,element){
  await page.mouse.move(1,1)
  await page.evaluate(()=>document.activeElement?.blur())
  await page.evaluate(()=>document.fonts.ready)
  await page.waitForTimeout(260)
  await (element||page).screenshot({path:join(dest,name+'.png'),animations:'disabled'})
  console.log(name)
}
const nav=key=>page.locator('[data-page="'+key+'"]').click()
const find=code=>page.getByLabel('搜索备件').fill(code)
const row=()=>page.locator('[data-item="1-1"]')
const form=()=>page.getByRole('dialog')
const button=(name)=>page.getByRole('button',{name,exact:true})
const write=n=>page.getByTestId('quantity').fill(String(n))
async function done(){
  await page.getByTestId('submit').click()
  await form().waitFor({state:'hidden'})
  await page.locator('.toast').waitFor({state:'hidden'})
}
try{
  await page.goto(url)
  await page.locator('.metric').first().waitFor()
  await snap('01-overview')
  await snap('01-trend',page.locator('.charts'))
  await nav('inventory')
  await snap('02-balances')
  await find('6204')
  assert.match(await row().innerText(),/18\s*只/)
  await button('领用出库').click();await write(6)
  assert.match(await form().innerText(),/正好达到/)
  await snap('03-limit',form());await done()
  await button('领用出库').click();await write(2)
  await snap('04-warning',form());await done()
  await snap('05-compare',page.locator('.box'))
  await button('领用出库').click();await write(11)
  assert.ok(await page.getByTestId('submit').isDisabled())
  await snap('06-rejected',form())
  await button('取消').click()
  await nav('counts');await find('6204')
  await row().getByText('盘点',{exact:true}).click();await write(9)
  await snap('07-count',form());await done()
  await snap('08-variance',page.locator('.box'))
  await nav('plan')
  assert.match(await page.locator('.result b').innerText(),/7\s*只/)
  await snap('09-plan')
  await snap('09-calc',page.locator('.analysis'))
  await nav('inventory');await find('6204')
  await button('采购入库').click();await write(8);await done()
  assert.match(await row().innerText(),/17\s*只/)
  await nav('flows');await find('6204')
  assert.equal(await page.locator('tbody tr').count(),4)
  await snap('10-ledger',page.locator('.box'))
  await find('');await snap('10-all')
  await nav('stats');await snap('11-report')
  // Print view of the original page: stop before the independently scrollable daily table.
  const top = await page.locator('.heading').boundingBox()
  const charts = await page.locator('.charts').boundingBox()
  await page.screenshot({path:join(dest,'11-summary.png'),clip:{
    x:top.x-4, y:top.y-4, width:top.width+8, height:charts.y+charts.height-top.y+8
  }})
  const met=await page.locator('.metric').allInnerTexts()
  assert.ok(met[1].includes('2,740.30')&&met[2].includes('9,203.10'))
  const download=page.waitForEvent('download')
  await button('导出日报').click()
  const csv=await download
  assert.match(csv.suggestedFilename(),/\.csv$/)
  await csv.saveAs(join(dest,'daily.csv'))
  await page.setViewportSize({width:390,height:844})
  await nav('overview');await page.waitForTimeout(250)
  const size=await page.evaluate(()=>[document.documentElement.scrollWidth,window.innerWidth])
  await snap('12-mobile')
  assert.equal(size[0],size[1])
  assert.deepEqual(errors,[])
  if(url.startsWith('file:')) assert.equal(trace.length,0)
  else assert.equal(trace.filter(([m,s])=>m==='POST'&&s===200).length,4)
  await writeFile(join(dest,'walk.json'),JSON.stringify({mode:url.startsWith('file:')?'offline':'http',trace,met,size,errors},null,2)+'\n')
} catch(e) {
  await page.screenshot({path:join(dest,'error.png')})
  console.error(errors);throw e
} finally{await browser.close()}
