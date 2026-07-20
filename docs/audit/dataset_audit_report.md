# Dataset Audit Report

Raw data folder: `C:\Users\HP\Documents\Agent\Enterprise_Customer_Analytics_Forecasting\data\raw`
Tables found: `19` of `19` expected
Total rows found: `1,800,825`

## Structural Summary

| Table | File | Rows | Columns | PK Duplicates | Duplicate Rows | Size MB | Processing |
|---|---:|---:|---:|---:|---:|---:|---|
| Customers | dim_customers.csv | 60,136 | 13 | 136 | 136 | 6.99 | Pandas ok; PySpark still acceptable |
| Categories | dim_categories.csv | 11 | 4 | 0 | 0 | 0.0 | Pandas ok; PySpark still acceptable |
| Date | dim_date.csv | 1,277 | 10 | 0 | 0 | 0.06 | Pandas ok; PySpark still acceptable |
| Suppliers | dim_suppliers.csv | 150 | 5 | 0 | 0 | 0.01 | Pandas ok; PySpark still acceptable |
| Products | dim_products.csv | 4,000 | 11 | 0 | 0 | 0.42 | Pandas ok; PySpark still acceptable |
| Locations | dim_locations.csv | 20 | 5 | 0 | 0 | 0.0 | Pandas ok; PySpark still acceptable |
| Marketing Campaigns | dim_marketing_campaigns.csv | 120 | 8 | 0 | 0 | 0.01 | Pandas ok; PySpark still acceptable |
| Payment Methods | dim_payment_methods.csv | 6 | 3 | 0 | 0 | 0.0 | Pandas ok; PySpark still acceptable |
| Shipping Methods | dim_shipping_methods.csv | 5 | 4 | 0 | 0 | 0.0 | Pandas ok; PySpark still acceptable |
| Devices | dim_devices.csv | 4 | 3 | 0 | 0 | 0.0 | Pandas ok; PySpark still acceptable |
| Orders | fact_orders.csv | 200,312 | 13 | 312 | 312 | 19.88 | PySpark recommended |
| Order Items | fact_order_items.csv | 353,499 | 8 | 0 | 0 | 21.32 | PySpark recommended |
| Payments | fact_payments.csv | 200,000 | 7 | 0 | 0 | 11.94 | PySpark recommended |
| Shipping | fact_shipping.csv | 200,000 | 8 | 0 | 0 | 15.94 | PySpark recommended |
| Returns | fact_returns.csv | 8,922 | 9 | 0 | 0 | 0.86 | Pandas ok; PySpark still acceptable |
| Inventory | fact_inventory.csv | 120,000 | 8 | 0 | 0 | 6.31 | PySpark recommended |
| Website Clickstream | fact_website_clicks.csv | 500,000 | 11 | 0 | 0 | 52.71 | PySpark recommended |
| Product Reviews | fact_product_reviews.csv | 77,363 | 9 | 0 | 0 | 9.54 | Pandas ok; PySpark still acceptable |
| Customer Support | fact_customer_support.csv | 75,000 | 12 | 0 | 0 | 7.17 | Pandas ok; PySpark still acceptable |

## Business Rule Results

| Status | Severity | Rule | Table | Failures | Checked | Failure Rate | Notes |
|---|---|---|---|---:|---:|---:|---|
| PASS | Critical | location_id must exist in dim_locations.csv.location_id | dim_customers.csv | 0 | 60,136 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | category_id must exist in dim_categories.csv.category_id | dim_products.csv | 0 | 4,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | supplier_id must exist in dim_suppliers.csv.supplier_id | dim_products.csv | 0 | 4,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | customer_id must exist in dim_customers.csv.customer_id | fact_orders.csv | 0 | 200,312 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | campaign_id must exist in dim_marketing_campaigns.csv.campaign_id | fact_orders.csv | 0 | 64,250 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | device_id must exist in dim_devices.csv.device_id | fact_orders.csv | 0 | 200,312 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | location_id must exist in dim_locations.csv.location_id | fact_orders.csv | 0 | 200,312 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | order_id must exist in fact_orders.csv.order_id | fact_order_items.csv | 0 | 353,499 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | product_id must exist in dim_products.csv.product_id | fact_order_items.csv | 0 | 353,499 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | category_id must exist in dim_categories.csv.category_id | fact_order_items.csv | 0 | 353,499 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | order_id must exist in fact_orders.csv.order_id | fact_payments.csv | 0 | 200,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | payment_method_id must exist in dim_payment_methods.csv.payment_method_id | fact_payments.csv | 0 | 200,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | order_id must exist in fact_orders.csv.order_id | fact_shipping.csv | 0 | 200,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | shipping_method_id must exist in dim_shipping_methods.csv.shipping_method_id | fact_shipping.csv | 0 | 200,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | order_item_id must exist in fact_order_items.csv.order_item_id | fact_returns.csv | 0 | 8,922 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | order_id must exist in fact_orders.csv.order_id | fact_returns.csv | 0 | 8,922 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | customer_id must exist in dim_customers.csv.customer_id | fact_returns.csv | 0 | 8,922 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | product_id must exist in dim_products.csv.product_id | fact_returns.csv | 0 | 8,922 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | product_id must exist in dim_products.csv.product_id | fact_inventory.csv | 0 | 120,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | warehouse_location_id must exist in dim_locations.csv.location_id | fact_inventory.csv | 0 | 120,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | customer_id must exist in dim_customers.csv.customer_id | fact_website_clicks.csv | 0 | 360,130 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | product_id must exist in dim_products.csv.product_id | fact_website_clicks.csv | 0 | 200,538 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | device_id must exist in dim_devices.csv.device_id | fact_website_clicks.csv | 0 | 500,000 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | campaign_id must exist in dim_marketing_campaigns.csv.campaign_id | fact_website_clicks.csv | 0 | 90,043 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | order_item_id must exist in fact_order_items.csv.order_item_id | fact_product_reviews.csv | 0 | 77,363 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | customer_id must exist in dim_customers.csv.customer_id | fact_product_reviews.csv | 0 | 77,363 | 0.0% | Foreign-key coverage check. |
| PASS | Critical | product_id must exist in dim_products.csv.product_id | fact_product_reviews.csv | 0 | 77,363 | 0.0% | Foreign-key coverage check. |
| PASS | High | Selling_Price must be greater than zero | dim_products.csv | 0 | 4,000 | 0.0% | Product price validity. |
| FAIL | High | Quantity must be greater than zero | fact_order_items.csv | 3,438 | 353,499 | 0.9726% | Invalid quantities were intentionally injected. |
| PASS | High | Discount_Percentage must be between 0 and 100 | fact_order_items.csv | 0 | 353,499 | 0.0% | Discount range validity. |
| PASS | High | Payment_Amount must not be negative | fact_payments.csv | 0 | 200,000 | 0.0% | Payment amount sign check. |
| FAIL | Medium | Payment_Amount should equal Order total | fact_payments.csv | 1,172 | 200,000 | 0.586% | Mismatches are expected dirty-data records for cleaning practice. |
| PASS | High | Shipping_Date must be on or after Order_Date | fact_shipping.csv | 0 | 200,000 | 0.0% | Cross-table date consistency. |
| FAIL | High | Delivery_Date must be on or after Shipping_Date | fact_shipping.csv | 1,437 | 200,000 | 0.7185% | Intentional invalid delivery dates exist. |
| FAIL | High | Return_Date must be on or after Delivery_Date | fact_returns.csv | 767 | 8,922 | 8.5967% | Returns should occur after delivered orders. |
| PASS | Low | Return_Quantity must not exceed purchased quantity | fact_returns.csv | 0 | 8,922 | 0.0% | No return quantity column exists; each return is generated at order-item grain. |
| FAIL | High | Inventory_Quantity must not be negative | fact_inventory.csv | 1,860 | 120,000 | 1.55% | Negative stock was intentionally injected. |
| FAIL | High | Review_Rating must be between 1 and 5 | fact_product_reviews.csv | 368 | 77,363 | 0.4757% | Invalid ratings were intentionally injected. |
| PASS | High | Campaign_Start_Date must be before Campaign_End_Date | dim_marketing_campaigns.csv | 0 | 120 | 0.0% | Campaign period validity. |

## Conclusion

The generated dataset is structurally suitable for a PySpark cleaning and ETL phase because it contains more than one million rows, multiple large fact tables, and relational dependencies across dimensions and facts.

Several failed checks are expected because the generator intentionally injects dirty records for cleaning, validation, and data-quality storytelling. The missing customer support file is a scope gap and should be generated if that table remains part of the portfolio architecture.