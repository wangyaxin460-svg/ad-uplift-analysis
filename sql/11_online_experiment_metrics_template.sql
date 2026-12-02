-- TEMPLATE ONLY: requires actual enterprise tables; no Criteo order data assumed.
-- Contract:
-- assignments(experiment_id,user_id,arm,assigned_at,conversion_end,refund_end)
-- one row per (experiment_id,user_id); refunds fully mature at :as_of.
-- orders(order_id,user_id,paid_at,contribution_before_refund) one row per order.
-- refunds(order_id,refunded_at,contribution_adjustment) one row per refund event.
-- ad_costs(experiment_id,user_id,event_at,cost) one row per settled cost event.
-- timestamps use the same timezone and lexicographically sortable ISO format.
WITH eligible AS (
 SELECT * FROM assignments
 WHERE experiment_id=:experiment_id AND refund_end<=:as_of
), refunds_per_order AS (
 SELECT a.user_id,o.order_id,COALESCE(SUM(r.contribution_adjustment),0) AS refund_adjustment
 FROM eligible a JOIN orders o ON a.user_id=o.user_id
 AND o.paid_at>=a.assigned_at AND o.paid_at<a.conversion_end
 LEFT JOIN refunds r ON o.order_id=r.order_id
 AND r.refunded_at>=o.paid_at AND r.refunded_at<a.refund_end
 GROUP BY a.user_id,o.order_id
), orders_per_user AS (
 SELECT a.user_id,COUNT(*) AS paid_orders,
 SUM(o.contribution_before_refund-r.refund_adjustment) AS net_contribution
 FROM eligible a JOIN orders o ON a.user_id=o.user_id
 AND o.paid_at>=a.assigned_at AND o.paid_at<a.conversion_end
 JOIN refunds_per_order r ON o.order_id=r.order_id AND a.user_id=r.user_id
 GROUP BY a.user_id
), costs_per_user AS (
 SELECT a.user_id,SUM(c.cost) AS ad_cost
 FROM eligible a JOIN ad_costs c ON a.user_id=c.user_id
 AND a.experiment_id=c.experiment_id
 AND c.event_at>=a.assigned_at AND c.event_at<a.conversion_end
 GROUP BY a.user_id
), user_metrics AS (
 SELECT a.user_id,a.arm,COALESCE(o.paid_orders,0) AS paid_orders,
 COALESCE(o.net_contribution,0)-COALESCE(c.ad_cost,0) AS net_profit,
 COALESCE(c.ad_cost,0) AS ad_cost
 FROM eligible a LEFT JOIN orders_per_user o ON a.user_id=o.user_id
 LEFT JOIN costs_per_user c ON a.user_id=c.user_id
)
SELECT arm,COUNT(*) AS randomized_mature_users,
 AVG(CASE WHEN paid_orders>0 THEN 1.0 ELSE 0.0 END) AS paid_conversion_rate,
 AVG(net_profit) AS profit_per_randomized_user,
 AVG(ad_cost) AS cost_per_randomized_user
FROM user_metrics GROUP BY arm;
