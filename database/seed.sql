-- moto_shop seed data (fake data for development and demo)
-- Run AFTER schema.sql, on empty tables.
-- Demo accounts: admin@motoshop.test / Admin@1234 (admin); edwin@example.com / Edwin@2026 (customer)
-- New accounts are created live through the sign-up page during the demo.

SET NAMES utf8mb4;
START TRANSACTION;

-- Reference data
INSERT INTO Brands (brand_id, brand_name, country) VALUES
  (1, 'KYMCO', '台灣'),
  (2, 'SYM', '台灣'),
  (3, 'YAMAHA', '日本');

INSERT INTO Motorcycle_models (model_id, brand_id, model_name, released_yr) VALUES
  (1, 1, '雷霆S 125', 2014),
  (2, 1, 'Many 110', 2017),
  (3, 1, 'KRV 180', 2019),
  (4, 2, 'JET SL 125', 2020),
  (5, 2, 'DRG 158', 2018),
  (6, 2, '迪爵 125', 2019),
  (7, 3, '勁戰六代 125', 2021),
  (8, 3, 'BWS 125', 2017),
  (9, 3, 'FORCE 2.0 155', 2021);

INSERT INTO Manufacturers (manufacturer_id, manufacturer_name, country) VALUES
  (1, 'Motul', '法國'),
  (2, 'Castrol', '英國'),
  (3, 'Shell', '英國'),
  (4, 'NGK', '日本'),
  (5, 'Brembo', '義大利'),
  (6, 'Michelin', '法國'),
  (7, 'Pirelli', '義大利'),
  (8, 'Yuasa', '日本'),
  (9, 'Bando', '日本');

INSERT INTO Categories (category_id, category_name) VALUES
  (1, '機油'),
  (2, '齒輪油'),
  (3, '火星塞'),
  (4, '煞車系統'),
  (5, '輪胎'),
  (6, '電瓶'),
  (7, '傳動系統');

INSERT INTO Service_types (service_type_id, service_name) VALUES
  (1, '更換機油'),
  (2, '更換齒輪油'),
  (3, '更換火星塞'),
  (4, '更換煞車皮'),
  (5, '更換輪胎'),
  (6, '更換電瓶'),
  (7, '更換傳動皮帶');

-- Parts and fitments
INSERT INTO Parts (part_id, manufacturer_id, category_id, part_name, price, image_url, stock_quantity) VALUES
  (1, 1, 1, 'Motul 7100 4T 10W40 全合成機油 1L', 380, 'https://placehold.co/400x300?text=Part+1', 40),
  (2, 1, 1, 'Motul 300V 10W40 酯類全合成機油 1L', 650, 'https://placehold.co/400x300?text=Part+2', 15),
  (3, 2, 1, 'Castrol Power1 Scooter 10W40 機油 0.8L', 260, 'https://placehold.co/400x300?text=Part+3', 50),
  (4, 3, 1, 'Shell Advance AX7 Scooter 10W40 機油 0.8L', 230, 'https://placehold.co/400x300?text=Part+4', 50),
  (5, 1, 2, 'Motul Scooter Gear 80W90 齒輪油 120ml', 120, 'https://placehold.co/400x300?text=Part+5', 60),
  (6, 2, 2, 'Castrol 80W90 齒輪油 120ml', 110, 'https://placehold.co/400x300?text=Part+6', 40),
  (7, 4, 3, 'NGK CR7HSA 火星塞', 120, 'https://placehold.co/400x300?text=Part+7', 80),
  (8, 4, 3, 'NGK CR8E 火星塞', 180, 'https://placehold.co/400x300?text=Part+8', 60),
  (9, 4, 3, 'NGK CR8EIX 銥合金火星塞', 450, 'https://placehold.co/400x300?text=Part+9', 25),
  (10, 5, 4, 'Brembo 陶瓷煞車皮（前輪）', 850, 'https://placehold.co/400x300?text=Part+10', 20),
  (11, 5, 4, 'Brembo DOT4 煞車油 250ml', 280, 'https://placehold.co/400x300?text=Part+11', 30),
  (12, 6, 5, 'Michelin City Grip 2 110/70-12 輪胎', 1800, 'https://placehold.co/400x300?text=Part+12', 12),
  (13, 6, 5, 'Michelin City Grip 2 120/70-12 輪胎', 1950, 'https://placehold.co/400x300?text=Part+13', 12),
  (14, 7, 5, 'Pirelli Diablo Rosso Scooter 120/70-12 輪胎', 2300, 'https://placehold.co/400x300?text=Part+14', 8),
  (15, 7, 5, 'Pirelli Angel Scooter 110/70-13 輪胎', 2100, 'https://placehold.co/400x300?text=Part+15', 8),
  (16, 8, 6, 'Yuasa YTX7A-BS 電瓶', 1450, 'https://placehold.co/400x300?text=Part+16', 15),
  (17, 8, 6, 'Yuasa YTZ7V 電瓶', 1650, 'https://placehold.co/400x300?text=Part+17', 10),
  (18, 9, 7, 'Bando 傳動皮帶（125cc 適用）', 650, 'https://placehold.co/400x300?text=Part+18', 20),
  (19, 9, 7, 'Bando 傳動皮帶（155–180cc 適用）', 780, 'https://placehold.co/400x300?text=Part+19', 15);

INSERT INTO Part_fitments (part_id, model_id) VALUES
  (1, 1),
  (1, 2),
  (1, 3),
  (1, 4),
  (1, 5),
  (1, 6),
  (1, 7),
  (1, 8),
  (1, 9),
  (2, 1),
  (2, 2),
  (2, 3),
  (2, 4),
  (2, 5),
  (2, 6),
  (2, 7),
  (2, 8),
  (2, 9),
  (3, 1),
  (3, 2),
  (3, 3),
  (3, 4),
  (3, 5),
  (3, 6),
  (3, 7),
  (3, 8),
  (3, 9),
  (4, 1),
  (4, 2),
  (4, 3),
  (4, 4),
  (4, 5),
  (4, 6),
  (4, 7),
  (4, 8),
  (4, 9),
  (5, 1),
  (5, 2),
  (5, 3),
  (5, 4),
  (5, 5),
  (5, 6),
  (5, 7),
  (5, 8),
  (5, 9),
  (6, 1),
  (6, 2),
  (6, 3),
  (6, 4),
  (6, 5),
  (6, 6),
  (6, 7),
  (6, 8),
  (6, 9),
  (7, 1),
  (7, 2),
  (7, 6),
  (8, 3),
  (8, 4),
  (8, 5),
  (8, 7),
  (8, 8),
  (8, 9),
  (9, 3),
  (9, 5),
  (9, 7),
  (9, 9),
  (10, 1),
  (10, 3),
  (10, 4),
  (10, 5),
  (10, 7),
  (10, 9),
  (11, 1),
  (11, 2),
  (11, 3),
  (11, 4),
  (11, 5),
  (11, 6),
  (11, 7),
  (11, 8),
  (11, 9),
  (12, 1),
  (12, 4),
  (12, 6),
  (12, 7),
  (12, 8),
  (13, 1),
  (13, 4),
  (13, 7),
  (13, 8),
  (14, 1),
  (14, 4),
  (14, 7),
  (15, 3),
  (15, 5),
  (15, 9),
  (16, 1),
  (16, 2),
  (16, 4),
  (16, 6),
  (16, 7),
  (16, 8),
  (17, 3),
  (17, 5),
  (17, 9),
  (18, 1),
  (18, 2),
  (18, 4),
  (18, 6),
  (18, 7),
  (18, 8),
  (19, 3),
  (19, 5),
  (19, 9);

-- Users (passwords are bcrypt hashes; demo accounts are pre-verified)
INSERT INTO Users (user_id, user_name, email_verified, user_pwd_hash, email, phone, role, created_at) VALUES
  (1, '系統管理員', 1, '$2b$12$FDtKXXfutAJjzhH5RqG8IOCSxP43kS3PKJ4LslbntGteRs.pdtxDO', 'admin@motoshop.test', '0900000000', 'admin', '2026-10-01 09:00:00'),
  (2, 'Edwin', 1, '$2b$12$7UOwU8Q7B.bHKAc2tX1cVu9p.oyZazXqfDHuQHQ2EZO0GzXaYqK8.', 'edwin@example.com', '0912345678', 'customer', '2026-10-05 20:15:00');

INSERT INTO User_vehicles (vehicle_id, user_id, model_id, nickname, plate_number, purchase_date) VALUES
  (1, 2, 7, '小藍', 'ABC-1234', '2022-03-15'),
  (2, 2, 5, '通勤車', 'MKD-5678', '2019-08-01'),
  (3, 2, 2, NULL, NULL, '2016-07-07');

INSERT INTO Favorites (user_id, part_id, created_at) VALUES
  (2, 2, '2026-10-06 21:00:00'),
  (2, 12, '2026-11-18 22:10:00'),
  (2, 14, '2026-11-20 19:00:00'),
  (2, 16, '2026-10-25 08:32:00');

INSERT INTO Reviews (review_id, user_id, part_id, rating, review_text, created_at) VALUES
  (1, 2, 1, 4.5, '好換好加，換完引擎聲音變安靜', '2026-10-20 21:00:00'),
  (2, 2, 17, 5.0, '冬天早上發車也很順', '2026-11-05 07:40:00'),
  (3, 2, 12, 4.0, '雨天抓地力不錯，價格稍高', '2026-11-24 20:00:00');

-- Orders (order 1 shows the price snapshot: part 1 was NT$350 at checkout, now NT$380)
INSERT INTO Orders (order_id, user_id, order_status, total_amount, created_at) VALUES
  (1, 2, 'completed', 820, '2026-10-15 14:20:00'),
  (2, 2, 'completed', 1650, '2026-10-28 16:40:00'),
  (3, 2, 'shipped', 1800, '2026-11-20 11:05:00'),
  (4, 2, 'pending', 640, '2026-11-27 09:50:00');

INSERT INTO Order_items (order_id, part_id, quantity, unit_price) VALUES
  (1, 1, 2, 350),
  (1, 5, 1, 120),
  (2, 17, 1, 1650),
  (3, 12, 1, 1800),
  (4, 3, 2, 260),
  (4, 7, 1, 120);

-- Maintenance
INSERT INTO Maintenance_records (record_id, vehicle_id, service_date, total_price, mileage) VALUES
  (1, 2, '2026-09-10', 2080, 15500),
  (2, 1, '2026-10-18', 500, 8500),
  (3, 2, '2026-10-30', 2030, 16800),
  (4, 1, '2026-11-22', 1800, 9200);

INSERT INTO Maintenance_items (item_id, record_id, service_type_id, cost, part_id) VALUES
  (1, 1, 4, 850, 10),
  (2, 1, 7, 780, 19),
  (3, 1, 3, 450, 9),
  (4, 2, 1, 380, 1),
  (5, 2, 2, 120, 5),
  (6, 3, 1, 380, 1),
  (7, 3, 6, 1650, 17),
  (8, 4, 5, 1800, 12);

COMMIT;