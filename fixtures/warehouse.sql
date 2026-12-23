PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, warehouse TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS orders(
    warehouse TEXT, order_id TEXT, status TEXT DEFAULT 'open',
    PRIMARY KEY(warehouse,order_id)
);
CREATE TABLE IF NOT EXISTS lines(
    warehouse TEXT, order_id TEXT, sku TEXT, authorized INTEGER, received INTEGER DEFAULT 0,
    PRIMARY KEY(warehouse,order_id,sku)
);
CREATE TABLE IF NOT EXISTS forecasts(
    warehouse TEXT, order_id TEXT, package TEXT, carrier TEXT, eta TEXT, arrived INTEGER,
    sku TEXT, qty INTEGER
);
CREATE TABLE IF NOT EXISTS stock(
    warehouse TEXT, sku TEXT, opening INTEGER, available INTEGER,
    PRIMARY KEY(warehouse,sku)
);
CREATE TABLE IF NOT EXISTS ledger(
    id INTEGER PRIMARY KEY, warehouse TEXT, order_id TEXT, sku TEXT,
    at TEXT, actor TEXT, kind TEXT, delta INTEGER,
    item_id TEXT, package TEXT, reason TEXT
);
INSERT INTO users SELECT warehouse || '-' || suffix,warehouse,role
FROM (SELECT 'east' warehouse UNION ALL SELECT 'west')
CROSS JOIN (SELECT 'receiver' suffix,'receiver' role UNION ALL SELECT 'receiver2','receiver'
            UNION ALL SELECT 'qc','qc' UNION ALL SELECT 'qc2','qc' UNION ALL SELECT 'support','support');
INSERT INTO orders VALUES ('east','R17','open'),('west','R17','open'),('east','R02','closed');
INSERT INTO lines VALUES ('east','R17','B',4,0),('east','R17','R',1,0),
                         ('west','R17','B',2,0),('east','R02','C',1,1);
INSERT INTO forecasts VALUES
('east','R17','P1','飞羽','2026-01-05T08:00:00Z',0,'B',3),
('east','R17','P1','飞羽','2026-01-05T08:00:00Z',0,'R',2),
('east','R17','P10','飞羽','2026-01-06T00:00:00Z',0,'B',1),
('east','R17','P2','林间','2026-01-05T08:00:00Z',1,'R',1),
('west','R17','P1','飞羽','2026-01-05T08:00:00Z',0,'B',2);
INSERT INTO stock VALUES ('east','B',10,10),('east','R',6,6),('east','C',4,5),('west','B',8,8);
INSERT INTO ledger VALUES (1,'east','R02','C','2025-12-10T08:00:00Z','east-receiver','line',1,NULL,'P0','');
