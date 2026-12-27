-- 仅在独立演示库建表，不清空已有表。数量以备件自己的计量单位存储。
CREATE TABLE IF NOT EXISTS warehouse (
 id INT PRIMARY KEY, name VARCHAR(64) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS supplier (
 id INT PRIMARY KEY, name VARCHAR(80) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS part (
 id INT PRIMARY KEY, code VARCHAR(32) NOT NULL UNIQUE, name VARCHAR(64) NOT NULL,
 spec VARCHAR(64) NOT NULL, category VARCHAR(32) NOT NULL, unit VARCHAR(8) NOT NULL,
 price DECIMAL(12,2) NOT NULL CHECK(price >= 0), supplier_id INT NOT NULL,
 FOREIGN KEY(supplier_id) REFERENCES supplier(id)
);
CREATE TABLE IF NOT EXISTS balance (
 warehouse_id INT NOT NULL, part_id INT NOT NULL, opening INT NOT NULL CHECK(opening>=0),
 qty INT NOT NULL CHECK(qty>=0), safety INT NOT NULL CHECK(safety>=0),
 version INT NOT NULL DEFAULT 0, PRIMARY KEY(warehouse_id,part_id),
 FOREIGN KEY(warehouse_id) REFERENCES warehouse(id), FOREIGN KEY(part_id) REFERENCES part(id)
);
CREATE TABLE IF NOT EXISTS movement (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, request_id VARCHAR(36) NOT NULL UNIQUE,
 warehouse_id INT NOT NULL, part_id INT NOT NULL, kind VARCHAR(5) NOT NULL,
 quantity INT NOT NULL CHECK(quantity>=0), delta INT NOT NULL,
 before_qty INT NOT NULL CHECK(before_qty>=0), after_qty INT NOT NULL CHECK(after_qty>=0),
 unit_price DECIMAL(12,2) NOT NULL CHECK(unit_price>=0), amount DECIMAL(18,2) NOT NULL,
 note VARCHAR(100) NOT NULL, occurred_at DATETIME NOT NULL,
 FOREIGN KEY(warehouse_id,part_id) REFERENCES balance(warehouse_id,part_id),
 CHECK(before_qty+delta=after_qty), CHECK(amount=ABS(delta)*unit_price),
 CHECK((kind='IN' AND quantity>0 AND delta=quantity) OR
       (kind='OUT' AND quantity>0 AND delta=-quantity) OR
       (kind='COUNT' AND quantity=after_qty))
);
