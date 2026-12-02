"""Technical fixture checks only, NOT simulated business/experiment evidence."""
from pathlib import Path
import sqlite3
R=Path(__file__).resolve().parents[1]
with sqlite3.connect(':memory:') as c:
 c.executescript('''
 CREATE TABLE assignments(experiment_id,user_id,arm,assigned_at,conversion_end,refund_end);
 CREATE TABLE orders(order_id,user_id,paid_at,contribution_before_refund);
 CREATE TABLE refunds(order_id,refunded_at,contribution_adjustment);
 CREATE TABLE ad_costs(experiment_id,user_id,event_at,cost);
 INSERT INTO assignments VALUES ('x',1,'A','2026-01-01','2026-01-08','2026-01-22'),('x',2,'A','2026-01-01','2026-01-08','2026-01-22'),('x',3,'B','2026-01-01','2026-01-08','2026-01-22');
 INSERT INTO orders VALUES (1,1,'2026-01-02',30),(2,1,'2026-01-03',20),(3,3,'2026-01-02',10),(4,1,'2026-02-02',999);
 INSERT INTO refunds VALUES (1,'2026-01-04',3),(1,'2026-01-05',2);
 INSERT INTO ad_costs VALUES ('x',1,'2026-01-02',3),('x',1,'2026-01-03',2),('x',3,'2026-01-02',2),('other',1,'2026-01-02',999);
 ''')
 result=c.execute((R/'sql'/'11_online_experiment_metrics_template.sql').read_text(),{'experiment_id':'x','as_of':'2026-02-01'}).fetchall()
 assert result==[('A',2,.5,20.,2.5),('B',1,1.,8.,2.)],result
print('PASS: multi-order/refund/cost joins, zero-order users, windows, experiment costs')
