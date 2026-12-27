"""One offline-friendly experiment. Only synthetic, aggregated numbers leave this process."""
from urllib.request import urlopen, Request
import json
import argparse
import math
from pathlib import Path

def post(url, body=None):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
    with urlopen(Request(url, data=data, headers={'Content-Type':'application/json'}),timeout=150) as r:
        return json.load(r)

def trial(port):
    url = f'http://127.0.0.1:{port}/v1'
    model = post(url+'/models')['data'][0]['id']
    trace = json.loads((Path(__file__).resolve().parents[1]/'evidence/mysql-trace.json').read_text('utf-8'))
    step = trace['steps'][5]
    assert step['response']['type']=='COUNT'
    qty, safety = step['balance'], trace['initial']['safety']
    issued = sum({s['response']['id']:s['response']['quantity'] for s in trace['steps'][:6]
                  if s['http']==200 and s['response']['type']=='OUT'}.values())
    gap = max(0,safety-qty)
    cases = [dict(leadDays=days, cover=math.ceil(issued*days/14),
                  suggested=gap+math.ceil(issued*days/14)) for days in (0,7,14)]
    facts = dict(unit='只',stock=qty,safety=safety,issued14d=issued,
                 countDelta=step['response']['delta'],gap=gap,cases=cases)
    messages=[
        dict(role='system',content='你是仓管员的分析助手。只用给定汇总。不要编造原因、销量、供应商、订单或执行采购。'),
        dict(role='user',content='下面是模拟数据。stock 是复点后的实存，safety 是安全库存，issued14d 是14天的领用，countDelta 是单独的盘点差异，gap 是安全库存缺口。cases 中 leadDays 为到货天数，cover 为等待期预计消耗，suggested 是规则算出的建议量。用一段自然中文，120字以内，解释缺口与7天到货情形的建议量为什么不同，说明盘亏不能算领用及下单前要核实的事项。不要标题、列表或推理过程。'+json.dumps(facts,ensure_ascii=False))
    ]
    payload=dict(model=model,messages=messages,temperature=0,max_tokens=1500,
                 chat_template_kwargs={'enable_thinking':False})
    response=post(url+'/chat/completions',payload)
    choice=response['choices'][0]
    answer=choice['message']['content'].split('</think>')[-1].strip()
    if not answer or choice['finish_reason']=='length':
        raise ValueError('模型未给出完整可见回答')
    return dict(model=model,facts=facts,messages=messages,temperature=0,max_tokens=1500,
                finish=choice['finish_reason'],answer=answer,usage=response.get('usage',{}))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8081)
    parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args()
    if a.out.exists(): parser.error('请选择新的输出文件')
    result=trial(a.port)
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(result['facts']); print(result['answer'])
