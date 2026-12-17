-- Silver: keep customer_id for joins and customer_unique_id for repeat buyers.
CREATE TABLE dim_customer AS
SELECT customer_id, customer_unique_id, customer_city, customer_state FROM raw_customers;
CREATE UNIQUE INDEX customer_pk ON dim_customer(customer_id);
CREATE TABLE dim_product AS
SELECT product_id, coalesce(nullif(trim(product_category_name),''),'unknown') category FROM raw_products;
CREATE UNIQUE INDEX product_pk ON dim_product(product_id);
CREATE TABLE dim_seller AS SELECT seller_id,seller_city,seller_state FROM raw_sellers;
CREATE UNIQUE INDEX seller_pk ON dim_seller(seller_id);
CREATE TABLE dim_date AS
SELECT DISTINCT date(order_purchase_timestamp) day, substr(order_purchase_timestamp,1,7) month FROM raw_orders;
CREATE UNIQUE INDEX day_pk ON dim_date(day);

-- Grain: one line per (order_id, order_item_id). Money in centavos.
CREATE TABLE fact_order_items(
 order_id TEXT NOT NULL REFERENCES fact_orders(order_id) DEFERRABLE INITIALLY DEFERRED,
 item_no INTEGER NOT NULL CHECK(item_no>0),
 product_id TEXT NOT NULL REFERENCES dim_product(product_id),
 seller_id TEXT NOT NULL REFERENCES dim_seller(seller_id),
 price_cents INTEGER NOT NULL CHECK(price_cents>=0),
 freight_cents INTEGER NOT NULL CHECK(freight_cents>=0),
 PRIMARY KEY(order_id,item_no)
);
CREATE TABLE fact_orders(
 order_id TEXT PRIMARY KEY NOT NULL,
 customer_id TEXT NOT NULL REFERENCES dim_customer(customer_id),
 day TEXT NOT NULL REFERENCES dim_date(day), status TEXT NOT NULL,
 delivered_day TEXT, due_day TEXT, items INTEGER NOT NULL, goods_cents INTEGER NOT NULL
);
INSERT INTO fact_order_items
SELECT order_id,positive_id(order_item_id),product_id,seller_id,cents(price),cents(freight_value)
FROM raw_order_items;
-- Aggregate before joining. Keep orders with no lines, including cancellations.
WITH totals AS (
 SELECT order_id,count(*) n,sum(price_cents) amount FROM fact_order_items GROUP BY order_id
)
INSERT INTO fact_orders
SELECT order_id,customer_id,date(order_purchase_timestamp),lower(trim(order_status)),
 date(order_delivered_customer_date),date(order_estimated_delivery_date),
 coalesce(n,0),coalesce(amount,0)
FROM raw_orders LEFT JOIN totals USING(order_id);

-- Gold: customer geography is defined at purchase, never by seller location.
CREATE TABLE mart_state_month AS
SELECT month, customer_state AS state, count(*) orders,
 sum(status='canceled') canceled, sum(status='delivered') delivered,
 sum(CASE WHEN status='delivered' THEN goods_cents ELSE 0 END) sales_cents,
 sum(status='delivered' AND delivered_day IS NOT NULL AND due_day IS NOT NULL) measured,
 sum(CASE WHEN status='delivered' AND delivered_day>due_day THEN 1 ELSE 0 END) late
FROM fact_orders JOIN dim_date USING(day) JOIN dim_customer USING(customer_id)
GROUP BY month,customer_state;
CREATE UNIQUE INDEX state_month_pk ON mart_state_month(month,state);

CREATE TABLE mart_category_state_month AS
SELECT month, customer_state AS state, category, count(*) units,
 count(DISTINCT order_id) orders, sum(price_cents) sales_cents
FROM fact_order_items JOIN fact_orders USING(order_id) JOIN dim_product USING(product_id)
 JOIN dim_date USING(day) JOIN dim_customer USING(customer_id)
WHERE status='delivered'
GROUP BY month,customer_state,category;
CREATE UNIQUE INDEX category_state_month_pk ON mart_category_state_month(month,state,category);

-- Each order has exactly one state and month. Never sum order counts across categories.
CREATE TABLE mart_monthly AS
SELECT month, sum(orders) orders, sum(canceled) canceled, sum(delivered) delivered,
 sum(sales_cents) sales_cents, sum(measured) measured, sum(late) late
FROM mart_state_month GROUP BY month;

CREATE TABLE mart_category AS
SELECT category, sum(units) units, sum(orders) orders, sum(sales_cents) sales_cents
FROM mart_category_state_month GROUP BY category;

-- All purchases including later cancellations. Only observed days are stored here.
CREATE INDEX order_day ON fact_orders(day);
CREATE TABLE mart_daily AS SELECT day, count(*) orders FROM fact_orders GROUP BY day;
