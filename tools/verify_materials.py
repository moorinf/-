"""Verify the documented stock example and report files. Standard library only."""
from collections import defaultdict
from csv import DictReader
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]
E = ROOT/'evidence'
FILES = ROOT/'初期成果'
SOURCE = ROOT/'文稿'


def read(path):
    return json.loads(path.read_text('utf-8'),parse_float=Decimal)


def key(row):
    return row['warehouseId'],row['partId']


def bookkeeping():
    sample = read(ROOT/'backend/src/main/resources/sample.json')
    trace = read(E/'mysql-trace.json')
    balances = {key(b):b['opening'] for b in sample['balances']}
    initial = dict(balances)
    price = {p['id']:p['price'] for p in sample['parts']}
    sums = defaultdict(Decimal)
    daily = defaultdict(Decimal)

    def apply(f):
        k = key(f)
        assert f['beforeQty']==balances[k], f['id']
        delta = dict(OUT=-f['quantity'], IN=f['quantity'], COUNT=f['quantity']-balances[k])
        assert f['delta']==delta[f['type']] and f['unitPrice']==price[k[1]]
        balances[k] += f['delta']
        assert balances[k]==f['afterQty']>=0
        assert f['amount']==abs(f['delta'])*f['unitPrice']
        sums[f['type']] += f['amount']
        daily[f['at'][5:10].replace('-','/'),f['type']] += f['amount']

    for f in sample['flows']:
        apply(f)
    assert all(balances[key(b)]==b['qty'] for b in sample['balances'])
    assert len(sample['flows'])==52 and len(balances)==24 and len(price)==12
    rows = trace['steps']
    assert [r['http'] for r in rows]==[200,200,200,409,409,200,200]
    successes = {}
    for r in rows:
        if r['http']==200:
            f = r['response']
            rid = r['request']['requestId']
            assert rid==f['requestId']
            if rid in successes:
                assert successes[rid]==f
            else:
                apply(f)
                successes[rid]=f
        assert (r['balance'], r['addedRows'])==(balances[1,1],len(successes))
        assert r['belowSafety']==(balances[1,1]<12)
        assert balances[2,1]==7
    movements = list(successes.values())
    assert [q['afterQty'] for q in movements]==[12,10,9,17]
    assert len(movements)==4 and len(sample['flows'])+len(movements)==trace['reconciliation']['flows']
    assert {k:f'{v:.2f}' for k,v in sums.items()}==trace['reconciliation']['amounts']
    stock_value = lambda state:sum(q*price[p] for (_,p),q in state.items())
    closing = stock_value(initial)+sums['IN']-sums['OUT']-sums['COUNT']
    assert closing==stock_value(balances)==Decimal('17125.50')
    with (E/'mysql-check.tsv').open(encoding='utf-8-sig') as tsv:
        body=tsv.read().strip().splitlines()
        assert len(body)==8
        for line,f in zip(body[1:5],movements):
            fid,kind,qty,d,before,after,amount,date=line.split('\t')
            assert [int(fid),kind,int(qty),int(d),int(before),int(after),Decimal(amount),date]==[
                f['id'],f['type'],f['quantity'],f['delta'],f['beforeQty'],f['afterQty'],f['amount'],f['at'].replace('T',' ')]
        assert body[-2:]==['1\t1\t17\t12\t0','2\t1\t7\t6\t0']
    with (E/'daily.csv').open(encoding='utf-8-sig',newline='') as stream:
        data=list(DictReader(stream))
    assert [r['日期'] for r in data]==[f'12/{i}' for i in range(14,28)]
    for r in data:
        for col,kind in [('入库金额','IN'),('领用金额','OUT')]:
            assert Decimal(r[col])==daily[r['日期'],kind],(r,col)
    print('两仓期末分别为 17 只和 7 只。56 笔流水、24 条库存和 28 个日报金额复核通过。')
    return movements


def purchasing(moves):
    trial = read(E/'model-trial.json')
    fact = trial['facts']
    stock = moves[2]['afterQty']
    used = sum(f['quantity'] for f in moves if f['type']=='OUT')
    loss = -moves[2]['delta']
    assert used==8 and loss/used==0.125 and fact['issued14d']==used
    assert fact['stock']==stock and fact['safety']-stock==fact['gap']==3
    order = lambda n,days:fact['gap']+math.ceil(n*days/14)
    assert [order(used,c['leadDays']) for c in fact['cases']]==[c['suggested'] for c in fact['cases']]==[3,7,11]
    assert order(used+loss,7)==8
    assert len(trial['answer'])==170 and len(re.findall('[一-鿿]',trial['answer']))==141
    print('盘亏另记时建议 7 只。误作领用时建议 8 只。单次模型答复共 170 个字符。')


def documents():
    talks = read(SOURCE/'讲稿.json')
    questions = read(SOURCE/'排练题.json')
    assert len(talks)==len(questions)==10
    assert [sum(i['seconds'] for i in seq) for seq in (talks,questions)]==[300,180]
    with ZipFile(FILES/'初期报告.docx') as doc:
        assert not doc.testzip()
        root=ET.fromstring(doc.read('word/document.xml'))
        assert len(root.findall('.//{*}tbl'))==8
        assert len(root.findall('.//{*}drawing'))==16  # 含校徽
        assert len([n for n in root.findall('.//{*}instrText') if 'PAGEREF' in (n.text or '')])==25
        text=''.join(root.itertext()).replace(' ','')
        for term in ['17,125.50','12.5%','7只增至8只','170个字符','第1至8周']:
            assert term in text,term
    with ZipFile(FILES/'初期汇报.pptx') as deck:
        assert not deck.testzip()
        assert len([n for n in deck.namelist() if n.endswith('.xlsx')])==2
        for idx,cue in enumerate(talks,1):
            notes=ET.fromstring(deck.read(f'ppt/notesSlides/notesSlide{idx}.xml'))
            assert all(c in ''.join(notes.itertext()) for c in cue['cues'])
        for idx,expected in [(1,[[18,12,10,9]]),(2,[[3,3,3],[3,7,11]])]:
            chart=ET.fromstring(deck.read(f'ppt/slides/charts/chart{idx}.xml'))
            assert chart.find('.//{*}externalData') is not None
            assert [[Decimal(n.text) for n in s.findall('.//{*}val//{*}pt/{*}v')]
                    for s in chart.findall('.//{*}ser')]==expected
    with ZipFile(FILES/'库存原型.jar') as jar:
        assert not jar.testzip()
        assert jar.read('BOOT-INF/classes/static/index.html')==(FILES/'库存原型.html').read_bytes()
    assert (FILES/'汇报排练.html').read_text('utf-8').count('data:image/png;base64,')==10
    print('报告、PPT 备注和图表、双时长排练及离线原型通过一致性检查。')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('请使用默认 Python 模式运行，勿关闭断言。')
    purchasing(bookkeeping())
    documents()
