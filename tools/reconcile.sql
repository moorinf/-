-- 先看四笔实际业务，再独立查账。MySQL 8.4，两条差异查询预期均为空集。
SELECT id,kind,quantity,delta,before_qty,after_qty,amount,occurred_at
FROM movement WHERE warehouse_id=1 AND part_id=1 ORDER BY id;

SELECT b.warehouse_id,b.part_id,b.opening,b.qty,
       b.opening+COALESCE(SUM(m.delta),0) AS computed_qty
FROM balance b LEFT JOIN movement m
  ON m.warehouse_id=b.warehouse_id AND m.part_id=b.part_id
GROUP BY b.warehouse_id,b.part_id,b.opening,b.qty
HAVING computed_qty<>b.qty;

WITH chain AS (
 SELECT m.*,LAG(after_qty) OVER (PARTITION BY warehouse_id,part_id ORDER BY id) AS prev
 FROM movement m
)
SELECT c.id FROM chain c JOIN balance b USING (warehouse_id,part_id)
WHERE c.before_qty<>COALESCE(c.prev,b.opening)
   OR c.before_qty+c.delta<>c.after_qty OR c.amount<>ABS(c.delta)*c.unit_price;

SELECT warehouse_id,part_id,qty,safety,qty<safety AS warning
FROM balance WHERE part_id=1 ORDER BY warehouse_id;
