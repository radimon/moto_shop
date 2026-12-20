-- =====================================================================
-- Moto Shop｜04 效能分析 Step 4：刪除測試資料
-- ---------------------------------------------------------------------
-- 截圖都完成後執行。只刪除 perf_xxxx@perf.test 測試會員和他們的車、訂單，
-- 原本的種子資料、demo 帳號不受影響。
-- idx_orders_status_created 索引會保留（它是正式的優化成果）。
-- 匯出 03_database_dump.sql 之前一定要先執行這支，否則匯出檔會多 10 萬筆訂單。
-- =====================================================================

START TRANSACTION;

DELETE i FROM Order_items i
JOIN Orders o ON o.order_id = i.order_id
JOIN Users u ON u.user_id = o.user_id
WHERE u.email LIKE '%@perf.test';

DELETE o FROM Orders o
JOIN Users u ON u.user_id = o.user_id
WHERE u.email LIKE '%@perf.test';

DELETE v FROM User_vehicles v
JOIN Users u ON u.user_id = v.user_id
WHERE u.email LIKE '%@perf.test';

DELETE FROM Users WHERE email LIKE '%@perf.test';

COMMIT;

ANALYZE TABLE Users, Orders, Order_items, User_vehicles;

-- 確認：應該只剩原本的資料（測試會員 0 人）
SELECT COUNT(*) AS perf_users_left FROM Users WHERE email LIKE '%@perf.test';
SELECT COUNT(*) AS total_orders FROM Orders;
SHOW INDEX FROM Orders;
