-- =====================================================================
-- Moto Shop｜04 效能分析 Step 3：建立索引，並查看建立「後」的查詢計畫
-- ---------------------------------------------------------------------
-- 先執行 perf_02_explain_before.sql 並截圖。
-- 用法：在 HeidiSQL 開啟本檔，按 F9（執行全部），每個結果分頁截圖。
-- =====================================================================

-- ---------------------------------------------------------------------
-- 建立索引：B-Tree 複合索引 (order_status, created_at)
--   第 1 欄 order_status：WHERE 篩選狀態，直接跳到 pending 那一段
--   第 2 欄 created_at：同一個狀態內已經依時間排好，ORDER BY 不用再排序
-- 這個索引會保留在正式資料庫，不會被 cleanup 刪掉
-- ---------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_orders_status_created ON Orders (order_status, created_at);
ANALYZE TABLE Orders;

-- 確認索引已建立（Index_type 應為 BTREE）
SHOW INDEX FROM Orders;

SELECT user_id INTO @uid FROM Users WHERE email = 'perf_0100@perf.test';

SET profiling = 1;

-- ---------------------------------------------------------------------
-- 案例 1（後）預期：Orders 為 ref（使用 idx_orders_status_created），rows ≈ 3000
--                    Users 為 eq_ref，Using temporary / Using filesort 消失
-- ---------------------------------------------------------------------
EXPLAIN
SELECT o.order_id, o.user_id, u.user_name, u.email, o.order_status, o.total_amount, o.created_at
FROM Orders o JOIN Users u ON o.user_id = u.user_id
WHERE o.order_status = 'pending'
ORDER BY o.created_at DESC;

SELECT o.order_id, o.user_id, u.user_name, u.email, o.order_status, o.total_amount, o.created_at
FROM Orders o JOIN Users u ON o.user_id = u.user_id
WHERE o.order_status = 'pending'
ORDER BY o.created_at DESC;

-- ---------------------------------------------------------------------
-- 案例 2（後）預期：type = const，rows = 1（UNIQUE 索引直接定位到一筆）
-- ---------------------------------------------------------------------
EXPLAIN
SELECT user_id, user_name, user_pwd_hash, role, email_verified
FROM Users
WHERE email = 'perf_1234@perf.test';

SELECT user_id, user_name, user_pwd_hash, role, email_verified
FROM Users
WHERE email = 'perf_1234@perf.test';

-- ---------------------------------------------------------------------
-- 案例 3（後）預期：Orders 為 ref（使用 users_orders_fk），rows ≈ 50
-- ---------------------------------------------------------------------
EXPLAIN
SELECT o.order_id, o.order_status, o.total_amount, o.created_at, COUNT(i.part_id) AS item_count
FROM Orders o
JOIN Order_items i ON o.order_id = i.order_id
WHERE o.user_id = @uid
GROUP BY o.order_id, o.order_status, o.total_amount, o.created_at
ORDER BY o.created_at DESC;

SELECT o.order_id, o.order_status, o.total_amount, o.created_at, COUNT(i.part_id) AS item_count
FROM Orders o
JOIN Order_items i ON o.order_id = i.order_id
WHERE o.user_id = @uid
GROUP BY o.order_id, o.order_status, o.total_amount, o.created_at
ORDER BY o.created_at DESC;

SHOW PROFILES;
SET profiling = 0;
