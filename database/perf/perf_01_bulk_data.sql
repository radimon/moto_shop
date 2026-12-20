-- =====================================================================
-- Moto Shop｜04 效能分析 Step 1：灌入大量測試資料
-- ---------------------------------------------------------------------
-- 目的：種子資料只有 4 筆訂單，資料量太小，EXPLAIN 看不出索引的差別。
--       這支腳本產生 2,000 個測試會員與 100,000 筆訂單，模擬上線一段時間後的資料量。
-- 用法：在 HeidiSQL 選取 moto_shop 資料庫，開啟本檔，按 F9（執行全部）。
--       約 10～30 秒。測試完執行 perf_04_cleanup.sql 即可全部刪除。
-- 識別：所有測試會員的 email 都是 perf_xxxx@perf.test，不會影響原本的資料。
-- 需求：MariaDB 10.x（使用內建的 Sequence 引擎 seq_1_to_N 產生連續數字）。
-- =====================================================================

-- 避免重複執行：已經灌過就先停下來（重跑前請先執行 perf_04_cleanup.sql）
SELECT IF(COUNT(*) > 0,
          '已經有測試資料了，請先執行 perf_04_cleanup.sql 再重跑',
          'OK，開始產生測試資料') AS check_result
FROM Users WHERE email LIKE '%@perf.test';

-- ---------------------------------------------------------------------
-- 1) 2,000 個測試會員（密碼欄放不合法的雜湊，所以這些帳號無法登入）
-- ---------------------------------------------------------------------
INSERT INTO Users (user_name, email_verified, user_pwd_hash, email, phone, role, created_at)
SELECT CONCAT('測試會員', seq),
       1,
       'perf-test-account-cannot-login',
       CONCAT('perf_', LPAD(seq, 4, '0'), '@perf.test'),
       CONCAT('09', LPAD(seq, 8, '0')),
       'customer',
       NOW() - INTERVAL (730 - seq % 730) DAY
FROM seq_1_to_2000;

SELECT MIN(user_id), COUNT(*) INTO @u_min, @u_cnt
FROM Users WHERE email LIKE '%@perf.test';

-- ---------------------------------------------------------------------
-- 2) 每個測試會員一台車（車型平均分配到現有車型）
-- ---------------------------------------------------------------------
SELECT MIN(model_id), COUNT(*) INTO @m_min, @m_cnt FROM Motorcycle_models;

INSERT INTO User_vehicles (user_id, model_id, nickname, plate_number, purchase_date)
SELECT user_id,
       @m_min + (user_id % @m_cnt),
       '測試車',
       NULL,
       CURDATE() - INTERVAL (user_id % 1500) DAY
FROM Users WHERE email LIKE '%@perf.test';

-- ---------------------------------------------------------------------
-- 3) 100,000 筆訂單
--    狀態比例模擬真實情況：大部分是已完成的舊訂單，待處理的只有少數
--    completed 85%、shipped 6%、paid 4%、pending 3%、cancelled 2%
--    用 CRC32 雜湊產生「看起來隨機、但每次執行都一樣」的數字，方便重現結果
-- ---------------------------------------------------------------------
SELECT IFNULL(MAX(order_id), 0) INTO @o_before FROM Orders;

INSERT INTO Orders (user_id, order_status, total_amount, created_at)
SELECT @u_min + CRC32(CONCAT('user-', seq)) % @u_cnt,
       CASE
         WHEN r < 85 THEN 'completed'
         WHEN r < 91 THEN 'shipped'
         WHEN r < 95 THEN 'paid'
         WHEN r < 98 THEN 'pending'
         ELSE 'cancelled'
       END,
       0,
       NOW() - INTERVAL (CRC32(CONCAT('time-', seq)) % (730 * 24 * 60)) MINUTE
FROM (SELECT seq, CRC32(CONCAT('status-', seq)) % 100 AS r FROM seq_1_to_100000) AS t;

-- ---------------------------------------------------------------------
-- 4) 每筆訂單 1 個品項，單價取自 Parts 目前的價格，再回填訂單總額
-- ---------------------------------------------------------------------
SELECT MIN(part_id), COUNT(*) INTO @p_min, @p_cnt FROM Parts;

INSERT INTO Order_items (order_id, part_id, quantity, unit_price)
SELECT o.order_id, p.part_id, 1 + CRC32(CONCAT('qty-', o.order_id)) % 3, p.price
FROM Orders o
JOIN Parts p ON p.part_id = @p_min + CRC32(CONCAT('part-', o.order_id)) % @p_cnt
WHERE o.order_id > @o_before;

UPDATE Orders o
JOIN Order_items i ON i.order_id = o.order_id
SET o.total_amount = i.quantity * i.unit_price
WHERE o.order_id > @o_before;

-- ---------------------------------------------------------------------
-- 5) 更新統計資訊，讓查詢最佳化器知道最新的資料分布
-- ---------------------------------------------------------------------
ANALYZE TABLE Users, Orders, Order_items, User_vehicles;

-- 結果確認：應該看到約 100,004 筆訂單、pending 約 3,000 筆
SELECT COUNT(*) AS total_orders FROM Orders;
SELECT order_status, COUNT(*) AS cnt FROM Orders GROUP BY order_status ORDER BY cnt DESC;
