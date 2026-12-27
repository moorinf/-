"""Generate a deterministic classroom dataset. No company data are used."""
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
output = ROOT / 'backend/src/main/resources/sample.json'
warehouses = ['一号仓', '二号仓']
suppliers = ['远川传动（示例）', '恒源电气（示例）', '东岭工业（示例）']
# 品名、规格、分类、单位、参考价、供应商序号、一号仓余额与安全量、二号仓余额与安全量
catalog = [
    ('深沟球轴承', '6204-2RS', '传动件', '只', '24.50', 1, 18, 12, 7, 6),
    ('骨架油封', '35 × 52 × 7 mm', '密封件', '只', '8.60', 3, 4, 10, 16, 10),
    ('交流接触器', 'CJX2-1810', '电气件', '只', '86.00', 2, 6, 8, 5, 4),
    ('同步带', 'HTD 5M-600', '传动件', '条', '56.00', 1, 11, 6, 3, 5),
    ('接近开关', 'M12 / NPN', '电气件', '只', '42.50', 2, 15, 8, 6, 3),
    ('气动接头', 'PC8-02', '气动件', '只', '5.20', 3, 42, 20, 26, 12),
    ('直线滑块', 'HGH20CA', '传动件', '只', '168.00', 1, 10, 4, 8, 4),
    ('滤芯', '10 μm / 250 mm', '耗材', '支', '32.00', 3, 7, 10, 13, 8),
    ('光电传感器', 'E3Z-D61', '电气件', '只', '138.00', 2, 19, 5, 11, 5),
    ('电磁阀', '4V210-08', '气动件', '只', '76.00', 3, 20, 6, 9, 4),
    ('联轴器', 'L-090', '传动件', '套', '115.00', 1, 14, 5, 12, 5),
    ('熔断器', 'RT18-32 / 6A', '电气件', '只', '3.80', 2, 65, 20, 38, 15)
]
parts, balances, flows = [], [], []
for j, (name, spec, cat, unit, price, supplier, *quantities) in enumerate(catalog, 1):
    parts.append(dict(id=j, code=f'SP-{j:04d}', name=name, spec=spec, category=cat,
                      unit=unit, price=float(price), supplierId=supplier))
    for w in [1, 2]:
        qty, safety = quantities[2*w-2:2*w]
        balances.append(dict(warehouseId=w, partId=j, opening=qty, qty=qty,
                             safety=safety, version=0))

# 先给定期末余量，倒序推导期初。6204 在样例期内不预置流水，留给现场操作。
events = []
for day in range(14):
    at = (date(2026, 12, 14) + timedelta(days=day)).isoformat()
    for pos, quantity in enumerate([3 + day * 5 % 7, 2 + day * 7 % 9, 1 + day * 3 % 5]):
        part = [2 + day % 11, [12, 6, 12, 2, 6, 8, 12][day % 7], 2 + (day * 3 + 5) % 11][pos]
        wh = 2 if (day + pos) % 3 == 0 else 1
        events.append([at + f'T{9+pos:02}:20:00', wh, part, -quantity, ['机修一班', '设备保障组', '机修二班'][pos]])
    if day in (0, 2, 3, 5, 6, 8, 9, 10, 12, 13):
        part = [6, 0, 12, 2, 0, 12, 8, 0, 5, 6, 2, 0, 12, 10][day]
        events.append([at+'T13:15:00', 1 if day % 3 else 2, part, 8 + day*7 % 17, '批次到货'])
by_key = {(b['warehouseId'], b['partId']): b for b in balances}
for at, w, p, delta, note in reversed(events):
    b = by_key[w, p]
    if delta > 0:
        delta = min(delta, max(0, b['opening']-1))
        if not delta:
            continue
    price = Decimal(catalog[p-1][4])
    flows.append(dict(warehouseId=w, partId=p, type='IN' if delta > 0 else 'OUT', at=at, note=note,
                      quantity=abs(delta), delta=delta, beforeQty=b['opening']-delta,
                      afterQty=b['opening'], unitPrice=float(price), amount=float(abs(delta)*price)))
    b['opening'] -= delta
    b['version'] += 1
flows.reverse()
for n, f in enumerate(flows, 1):
    f.update(id=n, requestId=str(UUID(int=n)))
sample = dict(warehouses=[dict(id=i, name=s) for i, s in enumerate(warehouses, 1)],
              suppliers=[dict(id=i, name=s) for i, s in enumerate(suppliers, 1)],
              parts=parts, balances=balances, flows=flows)
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(sample, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
print(f"{len(parts)} parts, {len(balances)} balances, {len(flows)} events")
