-- Example SQL mart definitions for a warehouse implementation.
-- The Python pipeline emits the same marts as CSV for local reproducibility.

CREATE OR REPLACE VIEW mart_monthly_revenue AS
SELECT
  DATE_TRUNC('month', order_date) AS order_month,
  COUNT(DISTINCT order_id) AS orders,
  SUM(net_amount) AS revenue,
  COUNT(DISTINCT customer_id) AS customers,
  AVG(net_amount) AS avg_order_value
FROM fact_orders
WHERE order_status IN ('Completed', 'Fulfilled Late')
GROUP BY 1;

CREATE OR REPLACE VIEW mart_category_performance AS
SELECT
  DATE_TRUNC('month', o.order_date) AS order_month,
  p.category,
  SUM(i.quantity) AS units,
  SUM(i.line_total) AS sales,
  SUM((i.unit_price - i.unit_cost) * i.quantity - i.discount_amount) AS margin
FROM fact_order_items i
JOIN fact_orders o ON i.order_id = o.order_id
JOIN dim_product p ON i.sku = p.sku
GROUP BY 1, 2;

CREATE OR REPLACE VIEW mart_inventory_exceptions AS
SELECT
  snapshot_date,
  store_id,
  sku,
  on_hand_qty,
  reorder_point,
  CASE
    WHEN on_hand_qty < 0 THEN 'INVALID_NEGATIVE_STOCK'
    WHEN on_hand_qty <= reorder_point THEN 'REORDER'
    ELSE 'HEALTHY'
  END AS inventory_status
FROM fact_inventory;
