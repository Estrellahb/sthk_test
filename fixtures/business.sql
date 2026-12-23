-- A1: synthetic RK orders; append after warehouse.sql in the same transaction.
-- Basket widths and quantities derived from Chen, D. (2012), Online Retail II.
-- https://doi.org/10.24432/C5CG6D · CC BY 4.0 · https://creativecommons.org/licenses/by/4.0/
-- See profile.json for aggregation. All orders, packages and stock events are fictional.

INSERT INTO orders VALUES ('east','RK01','open');
INSERT OR IGNORE INTO stock VALUES ('east','U01',15,15);
INSERT INTO lines VALUES ('east','RK01','U01',12,0);
INSERT INTO forecasts VALUES ('east','RK01','BX01A','青禾','2025-12-12T09:13:00Z',1,'U01',6);
INSERT INTO forecasts VALUES ('east','RK01','BX01B','青禾','2026-01-08T09:13:00Z',0,'U01',6);
INSERT OR IGNORE INTO stock VALUES ('east','U02',22,22);
INSERT INTO lines VALUES ('east','RK01','U02',6,0);
INSERT INTO forecasts VALUES ('east','RK01','BX01B','青禾','2026-01-08T09:13:00Z',0,'U02',6);
INSERT OR IGNORE INTO stock VALUES ('east','U03',6,6);
INSERT INTO lines VALUES ('east','RK01','U03',2,0);
INSERT INTO forecasts VALUES ('east','RK01','BX01A','青禾','2025-12-12T09:13:00Z',1,'U03',2);
INSERT OR IGNORE INTO stock VALUES ('east','U04',13,13);
INSERT INTO lines VALUES ('east','RK01','U04',1,0);
INSERT INTO forecasts VALUES ('east','RK01','BX01B','青禾','2026-01-08T09:13:00Z',0,'U04',1);

INSERT INTO orders VALUES ('west','RK02','open');
INSERT OR IGNORE INTO stock VALUES ('west','U01',11,11);
INSERT INTO lines VALUES ('west','RK02','U01',12,0);
INSERT INTO forecasts VALUES ('west','RK02','BX02A','青禾','2025-12-13T09:26:00Z',1,'U01',6);
INSERT INTO forecasts VALUES ('west','RK02','BX02B','青禾','2026-01-09T09:26:00Z',0,'U01',6);
INSERT OR IGNORE INTO stock VALUES ('west','U02',18,18);
INSERT INTO lines VALUES ('west','RK02','U02',4,0);
INSERT INTO forecasts VALUES ('west','RK02','BX02B','青禾','2026-01-09T09:26:00Z',0,'U02',4);
INSERT OR IGNORE INTO stock VALUES ('west','U03',2,2);
INSERT INTO lines VALUES ('west','RK02','U03',1,0);
INSERT INTO forecasts VALUES ('west','RK02','BX02A','青禾','2025-12-13T09:26:00Z',1,'U03',1);
INSERT OR IGNORE INTO stock VALUES ('west','U04',9,9);
INSERT INTO lines VALUES ('west','RK02','U04',1,0);
INSERT INTO forecasts VALUES ('west','RK02','BX02B','青禾','2026-01-09T09:26:00Z',0,'U04',1);

INSERT INTO orders VALUES ('east','RK03','open');
INSERT OR IGNORE INTO stock VALUES ('east','U02',22,22);
INSERT INTO lines VALUES ('east','RK03','U02',12,0);
INSERT INTO forecasts VALUES ('east','RK03','BX03A','迅舟','2025-12-14T09:39:00Z',1,'U02',6);
INSERT INTO forecasts VALUES ('east','RK03','BX03B','迅舟','2026-01-10T09:39:00Z',0,'U02',6);
INSERT OR IGNORE INTO stock VALUES ('east','U03',6,6);
INSERT INTO lines VALUES ('east','RK03','U03',2,0);
INSERT INTO forecasts VALUES ('east','RK03','BX03B','迅舟','2026-01-10T09:39:00Z',0,'U03',2);
INSERT OR IGNORE INTO stock VALUES ('east','U04',13,13);
INSERT INTO lines VALUES ('east','RK03','U04',1,0);
INSERT INTO forecasts VALUES ('east','RK03','BX03A','迅舟','2025-12-14T09:39:00Z',1,'U04',1);

INSERT INTO orders VALUES ('west','RK04','open');
INSERT OR IGNORE INTO stock VALUES ('west','U02',18,18);
INSERT INTO lines VALUES ('west','RK04','U02',3,0);
INSERT INTO forecasts VALUES ('west','RK04','BX04A','迅舟','2025-12-15T09:52:00Z',1,'U02',2);
INSERT INTO forecasts VALUES ('west','RK04','BX04B','迅舟','2026-01-11T09:52:00Z',0,'U02',1);
INSERT OR IGNORE INTO stock VALUES ('west','U03',2,2);
INSERT INTO lines VALUES ('west','RK04','U03',1,0);
INSERT INTO forecasts VALUES ('west','RK04','BX04B','迅舟','2026-01-11T09:52:00Z',0,'U03',1);
INSERT OR IGNORE INTO stock VALUES ('west','U04',9,9);
INSERT INTO lines VALUES ('west','RK04','U04',1,0);
INSERT INTO forecasts VALUES ('west','RK04','BX04A','迅舟','2025-12-15T09:52:00Z',1,'U04',1);

INSERT INTO orders VALUES ('east','RK05','open');
INSERT OR IGNORE INTO stock VALUES ('east','U03',6,6);
INSERT INTO lines VALUES ('east','RK05','U03',12,0);
INSERT INTO forecasts VALUES ('east','RK05','BX05A','青禾','2025-12-16T10:05:00Z',1,'U03',6);
INSERT INTO forecasts VALUES ('east','RK05','BX05B','青禾','2026-01-12T10:05:00Z',0,'U03',6);
INSERT OR IGNORE INTO stock VALUES ('east','U04',13,13);
INSERT INTO lines VALUES ('east','RK05','U04',1,0);
INSERT INTO forecasts VALUES ('east','RK05','BX05B','青禾','2026-01-12T10:05:00Z',0,'U04',1);

INSERT INTO orders VALUES ('west','RK06','open');
INSERT OR IGNORE INTO stock VALUES ('west','U03',2,2);
INSERT INTO lines VALUES ('west','RK06','U03',6,0);
INSERT INTO forecasts VALUES ('west','RK06','BX06A','青禾','2025-12-17T10:18:00Z',1,'U03',3);
INSERT INTO forecasts VALUES ('west','RK06','BX06B','青禾','2026-01-13T10:18:00Z',0,'U03',3);
INSERT OR IGNORE INTO stock VALUES ('west','U04',9,9);
INSERT INTO lines VALUES ('west','RK06','U04',1,0);
INSERT INTO forecasts VALUES ('west','RK06','BX06B','青禾','2026-01-13T10:18:00Z',0,'U04',1);

INSERT INTO orders VALUES ('east','RK07','closed');
INSERT OR IGNORE INTO stock VALUES ('east','U04',13,13);
INSERT INTO lines VALUES ('east','RK07','U04',3,3);
INSERT INTO forecasts VALUES ('east','RK07','BX07A','迅舟','2025-12-18T10:31:00Z',1,'U04',3);
INSERT INTO ledger (warehouse,order_id,sku,at,actor,kind,delta,package,reason) VALUES ('east','RK07','U04','2025-12-18T11:01:00Z','east-receiver','line',3,'BX07A','');
UPDATE stock SET available=available+3 WHERE warehouse='east' AND sku='U04';
INSERT OR IGNORE INTO stock VALUES ('east','U05',20,20);
INSERT INTO lines VALUES ('east','RK07','U05',1,1);
INSERT INTO forecasts VALUES ('east','RK07','BX07A','迅舟','2025-12-18T10:31:00Z',1,'U05',1);
INSERT INTO ledger (warehouse,order_id,sku,at,actor,kind,delta,package,reason) VALUES ('east','RK07','U05','2025-12-18T11:02:00Z','east-receiver','line',1,'BX07A','');
UPDATE stock SET available=available+1 WHERE warehouse='east' AND sku='U05';

INSERT INTO orders VALUES ('west','RK08','closed');
INSERT OR IGNORE INTO stock VALUES ('west','U04',9,9);
INSERT INTO lines VALUES ('west','RK08','U04',2,2);
INSERT INTO forecasts VALUES ('west','RK08','BX08A','迅舟','2025-12-19T10:44:00Z',1,'U04',2);
INSERT INTO ledger (warehouse,order_id,sku,at,actor,kind,delta,package,reason) VALUES ('west','RK08','U04','2025-12-19T11:14:00Z','west-receiver','line',2,'BX08A','');
UPDATE stock SET available=available+2 WHERE warehouse='west' AND sku='U04';
INSERT OR IGNORE INTO stock VALUES ('west','U05',16,16);
INSERT INTO lines VALUES ('west','RK08','U05',1,1);
INSERT INTO forecasts VALUES ('west','RK08','BX08A','迅舟','2025-12-19T10:44:00Z',1,'U05',1);
INSERT INTO ledger (warehouse,order_id,sku,at,actor,kind,delta,package,reason) VALUES ('west','RK08','U05','2025-12-19T11:15:00Z','west-receiver','line',1,'BX08A','');
UPDATE stock SET available=available+1 WHERE warehouse='west' AND sku='U05';

INSERT INTO orders VALUES ('east','RK09','open');
INSERT OR IGNORE INTO stock VALUES ('east','U05',20,20);
INSERT INTO lines VALUES ('east','RK09','U05',12,0);
INSERT INTO forecasts VALUES ('east','RK09','BX09A','青禾','2025-12-20T10:57:00Z',1,'U05',6);
INSERT INTO forecasts VALUES ('east','RK09','BX09B','青禾','2026-01-16T10:57:00Z',0,'U05',6);

INSERT INTO orders VALUES ('west','RK10','open');
INSERT OR IGNORE INTO stock VALUES ('west','U05',16,16);
INSERT INTO lines VALUES ('west','RK10','U05',11,0);
INSERT INTO forecasts VALUES ('west','RK10','BX10A','青禾','2025-12-21T11:10:00Z',1,'U05',6);
INSERT INTO forecasts VALUES ('west','RK10','BX10B','青禾','2026-01-17T11:10:00Z',0,'U05',5);

INSERT INTO orders VALUES ('east','RK11','closed');
INSERT OR IGNORE INTO stock VALUES ('east','U06',4,4);
INSERT INTO lines VALUES ('east','RK11','U06',5,5);
INSERT INTO forecasts VALUES ('east','RK11','BX11A','迅舟','2025-12-22T11:23:00Z',1,'U06',5);
INSERT INTO ledger (warehouse,order_id,sku,at,actor,kind,delta,package,reason) VALUES ('east','RK11','U06','2025-12-22T11:53:00Z','east-receiver','line',5,'BX11A','');
UPDATE stock SET available=available+5 WHERE warehouse='east' AND sku='U06';

INSERT INTO orders VALUES ('west','RK12','closed');
INSERT OR IGNORE INTO stock VALUES ('west','U06',0,0);
INSERT INTO lines VALUES ('west','RK12','U06',3,3);
INSERT INTO forecasts VALUES ('west','RK12','BX12A','迅舟','2025-12-23T11:36:00Z',1,'U06',3);
INSERT INTO ledger (warehouse,order_id,sku,at,actor,kind,delta,package,reason) VALUES ('west','RK12','U06','2025-12-23T12:06:00Z','west-receiver','line',3,'BX12A','');
UPDATE stock SET available=available+3 WHERE warehouse='west' AND sku='U06';

INSERT INTO orders VALUES ('east','RK13','open');
INSERT OR IGNORE INTO stock VALUES ('east','U01',15,15);
INSERT INTO lines VALUES ('east','RK13','U01',2,0);
INSERT INTO forecasts VALUES ('east','RK13','BX13A','青禾','2025-12-24T11:49:00Z',1,'U01',1);
INSERT INTO forecasts VALUES ('east','RK13','BX13B','青禾','2026-01-20T11:49:00Z',0,'U01',1);

INSERT INTO orders VALUES ('west','RK14','open');
INSERT OR IGNORE INTO stock VALUES ('west','U01',11,11);
INSERT INTO lines VALUES ('west','RK14','U01',1,0);
INSERT INTO forecasts VALUES ('west','RK14','BX14A','青禾','2025-12-25T12:02:00Z',1,'U01',1);

INSERT INTO orders VALUES ('east','RK15','closed');
INSERT OR IGNORE INTO stock VALUES ('east','U02',22,22);
INSERT INTO lines VALUES ('east','RK15','U02',1,1);
INSERT INTO forecasts VALUES ('east','RK15','BX15A','迅舟','2025-12-26T12:15:00Z',1,'U02',1);
INSERT INTO ledger (warehouse,order_id,sku,at,actor,kind,delta,package,reason) VALUES ('east','RK15','U02','2025-12-26T12:45:00Z','east-receiver','line',1,'BX15A','');
UPDATE stock SET available=available+1 WHERE warehouse='east' AND sku='U02';

INSERT INTO orders VALUES ('west','RK16','closed');
INSERT OR IGNORE INTO stock VALUES ('west','U02',18,18);
INSERT INTO lines VALUES ('west','RK16','U02',1,1);
INSERT INTO forecasts VALUES ('west','RK16','BX16A','迅舟','2025-12-27T12:28:00Z',1,'U02',1);
INSERT INTO ledger (warehouse,order_id,sku,at,actor,kind,delta,package,reason) VALUES ('west','RK16','U02','2025-12-27T12:58:00Z','west-receiver','line',1,'BX16A','');
UPDATE stock SET available=available+1 WHERE warehouse='west' AND sku='U02';
