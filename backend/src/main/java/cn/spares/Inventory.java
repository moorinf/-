package cn.spares;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;
import java.util.Objects;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;

/** 仅供回环演示。固定业务日使图表和现场操作可复现，生产环境需替换时钟与身份来源。 */
@Service
public class Inventory {
    public record Label(int id, String name) {}
    public record Part(int id, String code, String name, String spec, String category,
                       String unit, BigDecimal price, int supplierId) {}
    public record Balance(int warehouseId, int partId, int opening, int qty, int safety, int version) {}
    public record Flow(long id, String requestId, int warehouseId, int partId, String type,
                       int quantity, int delta, int beforeQty, int afterQty,
                       BigDecimal unitPrice, BigDecimal amount, String note, LocalDateTime at) {}
    public record State(List<Label> warehouses, List<Label> suppliers, List<Part> parts,
                        List<Balance> balances, List<Flow> flows) {}
    public record Command(UUID requestId, int warehouseId, int partId, String type,
                          Integer quantity, Integer version, String note) {}
    public static class Problem extends RuntimeException {
        final int status;
        Problem(int status, String error) { super(error); this.status = status; }
    }

    private final JdbcTemplate db;
    public Inventory(JdbcTemplate db) { this.db = db; }

    private static final RowMapper<Label> LABEL = (r,i) -> new Label(r.getInt("id"), r.getString("name"));
    private static final RowMapper<Balance> BALANCE = (r,i) -> new Balance(r.getInt("warehouse_id"),
        r.getInt("part_id"), r.getInt("opening"), r.getInt("qty"), r.getInt("safety"), r.getInt("version"));
    private static final RowMapper<Flow> FLOW = (r,i) -> new Flow(r.getLong("id"), r.getString("request_id"),
        r.getInt("warehouse_id"), r.getInt("part_id"), r.getString("kind"), r.getInt("quantity"),
        r.getInt("delta"), r.getInt("before_qty"), r.getInt("after_qty"), r.getBigDecimal("unit_price"),
        r.getBigDecimal("amount"), r.getString("note"), r.getTimestamp("occurred_at").toLocalDateTime());

    @Transactional
    public void seed(State s) {
        if (db.queryForObject("SELECT COUNT(*) FROM warehouse", Integer.class) != 0) return;
        for (Label w : s.warehouses) db.update("INSERT INTO warehouse VALUES (?,?)", w.id, w.name);
        for (Label v : s.suppliers) db.update("INSERT INTO supplier VALUES (?,?)", v.id, v.name);
        for (Part p : s.parts) db.update("INSERT INTO part VALUES (?,?,?,?,?,?,?,?)",
            p.id, p.code, p.name, p.spec, p.category, p.unit, p.price, p.supplierId);
        for (Balance b : s.balances) db.update("INSERT INTO balance VALUES (?,?,?,?,?,?)",
            b.warehouseId, b.partId, b.opening, b.qty, b.safety, b.version);
        s.flows.forEach(this::append);
    }
    private void append(Flow f) {
        db.update("""
            INSERT INTO movement(request_id,warehouse_id,part_id,kind,quantity,delta,before_qty,
            after_qty,unit_price,amount,note,occurred_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, f.requestId, f.warehouseId, f.partId, f.type, f.quantity, f.delta, f.beforeQty,
            f.afterQty, f.unitPrice, f.amount, f.note, f.at);
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ)
    public State read() {
        return new State(db.query("SELECT * FROM warehouse ORDER BY id",LABEL),
            db.query("SELECT * FROM supplier ORDER BY id", LABEL),
            db.query("SELECT * FROM part ORDER BY id", (r,i) -> new Part(r.getInt("id"),
                r.getString("code"), r.getString("name"), r.getString("spec"), r.getString("category"),
                r.getString("unit"), r.getBigDecimal("price"),r.getInt("supplier_id"))),
            db.query("SELECT * FROM balance ORDER BY part_id,warehouse_id",BALANCE),
            db.query("SELECT * FROM movement ORDER BY id",FLOW));
    }

    static int change(String type, int current, Integer qty) {
        if (qty == null || qty<0 || qty>999999 || (qty==0 && !"COUNT".equals(type)))
            throw new Problem(400,"数量超过允许范围，只有盘点可以填零");
        int delta = switch (Objects.toString(type,"")) {
            case "IN" -> qty;
            case "OUT" -> -qty;
            case "COUNT" -> qty-current;
            default -> throw new Problem(400,"未知业务类型");
        };
        if (current+delta<0) throw new Problem(409,"库存不足，最多可领用 "+current+"，本次未记账");
        if (current+delta>999999) throw new Problem(409,"超过原型单项库存上限");
        return delta;
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public Flow post(Command c) {
        if (c.requestId==null || c.quantity==null || c.note==null || c.note.isBlank() || c.note.length()>100)
            throw new Problem(400,"请求编号、数量和业务说明必填，说明最多 100 字");
        var rows = db.query("SELECT * FROM balance WHERE warehouse_id=? AND part_id=? FOR UPDATE",
                            BALANCE, c.warehouseId, c.partId);
        if (rows.isEmpty()) throw new Problem(404,"该仓库没有对应备件");
        Balance b = rows.getFirst();
        String key = c.requestId.toString();
        var existing = db.query("SELECT * FROM movement WHERE request_id=?",FLOW,key);
        if (!existing.isEmpty()) {
            Flow f = existing.getFirst();
            if (f.warehouseId==c.warehouseId && f.partId==c.partId && f.quantity==c.quantity
                    && f.type.equals(c.type) && f.note.equals(c.note.strip())) return f;
            throw new Problem(409,"该请求编号已用于其他单据");
        }
        if ("COUNT".equals(c.type) && !Objects.equals(b.version,c.version))
            throw new Problem(409,"账面数已更新，请刷新后重新盘点");
        int delta = change(c.type,b.qty,c.quantity);
        BigDecimal price=db.queryForObject("SELECT price FROM part WHERE id=?", BigDecimal.class,c.partId);
        db.update("UPDATE balance SET qty=?,version=version+1 WHERE warehouse_id=? AND part_id=?",
                  b.qty+delta,c.warehouseId,c.partId);
        var time=LocalDateTime.of(2026,12,27,14,0).plusSeconds(
            db.queryForObject("SELECT COUNT(*) FROM movement WHERE occurred_at>=?", Long.class,
                              LocalDateTime.of(2026,12,27,14,0)));
        try {
            append(new Flow(0,key,c.warehouseId,c.partId,c.type,c.quantity,delta,b.qty,b.qty+delta,
                price,price.multiply(BigDecimal.valueOf(Math.abs(delta))),c.note.strip(),time));
        } catch (DuplicateKeyException e) {
            throw new Problem(409,"请求编号冲突，本次未记账");
        }
        return db.queryForObject("SELECT * FROM movement WHERE request_id=?",FLOW,key);
    }
}
