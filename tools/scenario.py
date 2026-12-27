"""Replay the small verification case on an untouched, local classroom instance."""
import argparse
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4


def run(port):
    base = f'http://127.0.0.1:{port}/api'

    def api(command=None):
        req = Request(base + ('/movements' if command else '/state'),
                      data=json.dumps(command).encode() if command else None,
                      headers={'Content-Type': 'application/json'})
        try:
            with urlopen(req, timeout=10) as resp:
                return resp.status, json.load(resp)
        except HTTPError as exc:
            return exc.code, json.load(exc)

    data = api()[1]
    target = lambda s, w: next(b for b in s['balances'] if b['warehouseId']==w and b['partId']==1)
    assert target(data,1)['qty']==18 and target(data,1)['version']==0 and len(data['flows'])==52, \
        '请对新建的演示库执行一次。为保护已有操作，已中止。'
    steps = []
    before = data
    ref = {}
    for name, typ, n, ver, code, qty, count in [
        ('领用至阈值','OUT',6,0,200,12,1), ('重复同一单','OUT',6,0,200,12,1),
        ('再次领用','OUT',2,1,200,10,2), ('超额领用','OUT',11,2,409,10,2),
        ('过期盘点','COUNT',9,1,409,10,2), ('仓内复点','COUNT',9,2,200,9,3),
        ('采购到货','IN',8,3,200,17,4)
    ]:
        key = ref.setdefault((typ,n,ver),str(uuid4()))
        command = dict(requestId=key, type=typ, quantity=n, version=ver, partId=1, warehouseId=1,
                       note={'OUT':'机修一班','COUNT':'货架复点','IN':'采购到货'}[typ])
        actual, reply = api(command)
        data = api()[1]
        b = target(data,1)
        assert (actual,b['qty'],b['version'],len(data['flows'])-52)==(code,qty,count,count), name
        assert target(data,2)==target(before,2), '非目标仓发生变化'
        steps.append(dict(action=name, request=command, http=actual, response=reply,
                          balance=b['qty'], belowSafety=b['qty']<b['safety'], addedRows=count))
    totals = Counter()
    balances = {(b['warehouseId'],b['partId']):b['opening'] for b in data['balances']}
    for f in data['flows']:
        k = f['warehouseId'],f['partId']
        assert balances[k]==f['beforeQty']
        assert f['delta']+balances[k]==f['afterQty']>=0
        assert Decimal(str(f['amount']))==Decimal(str(f['unitPrice']))*abs(f['delta'])
        balances[k]+=f['delta']
        totals[f['type']]+=Decimal(str(f['amount']))
    assert all(balances[b['warehouseId'],b['partId']]==b['qty'] for b in data['balances'])
    return dict(fixture='2026-12-14 / 2026-12-27', warehouse=1, part='SP-0001',
                initial=target(before,1), control=target(data,2), steps=steps,
                reconciliation=dict(balances=len(balances),flows=len(data['flows']),
                                    amounts={k:f'{v:.2f}' for k,v in totals.items()}))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8080)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        parser.error('请选择新的输出文件')
    result=run(args.port)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    for s in result['steps']:
        print(s['action'],s['http'],s['balance'],s['addedRows'])
    print(result['reconciliation'])
