-- =====================================================================
-- Moto Shop｜04 效能分析 Step 2：建立索引「前」的查詢計畫
-- ---------------------------------------------------------------------
-- 先執行 perf_01_bulk_data.sql。
-- 用法：在 HeidiSQL 開啟本檔，按 F9（執行全部）。
--       HeidiSQL 下方會出現多個結果分頁，每個分頁對應一個查詢，請逐一截圖。
--       截圖建議：結果分頁標籤要入鏡，才看得出是哪一個查詢。
--
-- 三個測試案例（都是系統實際在跑的查詢）：
--   案例 1  管理員依狀態篩選訂單      GET /api/admin/orders?order_status=pending
--   案例 2  登入時用 email 找會員      POST /api/auth/login
--   案例 3  會員查看自己的訂單列表    GET /api/orders
-- =====================================================================

-- 確保案例 1 的索引還不存在（讓「建立前」的結果是真的沒有索引）
DROP INDEX IF EXISTS idx_orders_status_created ON Orders;
ANALYZE TABLE Orders;

SELECT user_id INTO @uid FROM Users WHERE email = 'perf_0100@perf.test';

SET profiling = 1;

-- ---------------------------------------------------------------------
-- 案例 1（前）管理員依狀態篩選訂單：order_status 沒有索引
-- 預期：Users 為 ALL（全表掃描 2002 列），並出現 Using temporary; Using filesort
-- ---------------------------------------------------------------------
EXPLAIN
SELECT o.order_id, o.user_id, u.user_name, u.email, o.order_status, o.total_amount, o.created_at
FROM Orders o JOIN Users u ON o.user_id = u.user_id
WHERE o.order_status = 'pending'
ORDER BY o.created_at DESC;

-- 實際執行一次並記錄時間（結果有 3000 列，HeidiSQL 只會顯示前面幾百列，正常）
SELECT o.order_id, o.user_id, u.user_name, u.email, o.order_status, o.total_amount, o.created_at
FROM Orders o JOIN Users u ON o.user_id = u.user_id
WHERE o.order_status = 'pending'
ORDER BY o.created_at DESC;

-- ---------------------------------------------------------------------
-- 案例 2（前）登入查 email：用 IGNORE INDEX 模擬「email 沒有索引」
-- （email 的 UNIQUE 索引是建表時就有的，這裡不刪除它，只要求這次查詢不用）
-- 預期：type = ALL，rows ≈ 2002
-- ---------------------------------------------------------------------
EXPLAIN
SELECT user_id, user_name, user_pwd_hash, role, email_verified
FROM Users IGNORE INDEX (users_idx)
WHERE email = 'perf_1234@perf.test';

SELECT user_id, user_name, user_pwd_hash, role, email_verified
FROM Users IGNORE INDEX (users_idx)
WHERE email = 'perf_1234@perf.test';

-- ---------------------------------------------------------------------
-- 案例 3（前）會員的訂單列表：用 IGNORE INDEX 模擬「user_id 沒有索引」
-- （InnoDB 建外鍵時會自動在 user_id 建索引 users_orders_fk，有外鍵就不能刪，所以用 IGNORE INDEX）
-- 預期：Orders 為 ALL，rows ≈ 100,000
-- ---------------------------------------------------------------------
EXPLAIN
SELECT o.order_id, o.order_status, o.total_amount, o.created_at, COUNT(i.part_id) AS item_count
FROM Orders o IGNORE INDEX (users_orders_fk)
JOIN Order_items i ON o.order_id = i.order_id
WHERE o.user_id = @uid
GROUP BY o.order_id, o.order_status, o.total_amount, o.created_at
ORDER BY o.created_at DESC;

SELECT o.order_id, o.order_status, o.total_amount, o.created_at, COUNT(i.part_id) AS item_count
FROM Orders o IGNORE INDEX (users_orders_fk)
JOIN Order_items i ON o.order_id = i.order_id
WHERE o.user_id = @uid
GROUP BY o.order_id, o.order_status, o.total_amount, o.created_at
ORDER BY o.created_at DESC;

-- ---------------------------------------------------------------------
-- 執行時間：Duration 欄位單位是秒
-- 請截圖這個結果，記下 3 個 SELECT（非 EXPLAIN）的 Duration
-- ---------------------------------------------------------------------
SHOW PROFILES;
SET profiling = 0;
