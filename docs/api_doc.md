# 02 API 規格書（RESTful API Specification）

Moto Shop 機車零件商城與保養管理平台・第五組

本文件列出後端全部 32 支 API。所有範例皆為實際呼叫後端取得的回應（僅將較長的陣列截短、token 簽章省略）。
後端啟動後，也可以在 `http://localhost:8000/docs` 的互動式文件（Swagger UI，由 FastAPI 自動產生）直接測試每一支 API。

## 1. 通用規範

| 項目 | 說明 |
| --- | --- |
| Base URL | `http://localhost:8000/api`（對外 demo 時為 Cloudflare Tunnel 網址 + `/api`） |
| 資料格式 | Request 與 Response 皆為 JSON，編碼 UTF-8 |
| 認證方式 | JWT（HS256）。登入後取得 `access_token`，之後在 Header 帶 `Authorization: Bearer <access_token>` |
| Token 有效期限 | 120 分鐘（`.env` 的 `JWT_EXPIRE_MINUTES`），過期需重新登入 |
| 時間格式 | 日期 `YYYY-MM-DD`，時間 `YYYY-MM-DDTHH:MM:SS` |
| 金額 | 整數，單位新台幣元 |

### 1.1 權限等級

| 等級 | 說明 |
| --- | --- |
| 公開 | 不需登入，訪客也可呼叫（例如瀏覽零件、評論） |
| 會員 | 需帶 Bearer Token，任何已登入且已驗證 Email 的使用者 |
| 管理員 | 需帶 Bearer Token，且 token 內 role 為 `admin` |

### 1.2 Request Header 範例

```http
GET /api/orders HTTP/1.1
Host: localhost:8000
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json
```

### 1.3 狀態碼

| 狀態碼 | 意義 | 本系統的使用情況 |
| --- | --- | --- |
| 200 OK | 成功 | 查詢、修改成功 |
| 201 Created | 已建立 | 註冊、新增車輛、下單、新增保養紀錄等 |
| 204 No Content | 成功且無內容 | 刪除成功 |
| 400 Bad Request | 違反商業規則 | 庫存不足、訂單狀態不能跳步驟、保養里程倒退等 |
| 401 Unauthorized | 未登入或 token 無效 | 未帶 token、token 偽造或過期、帳密錯誤 |
| 403 Forbidden | 權限不足 | 一般會員呼叫管理員 API、Email 尚未驗證就登入 |
| 404 Not Found | 資料不存在 | 查無零件、訂單、車輛，或不是自己的資料 |
| 409 Conflict | 資料衝突 | Email 已註冊、重複評論、有關聯紀錄不能刪除 |
| 422 Unprocessable Entity | 格式錯誤 | 欄位型態不對、缺必填欄位、不符格式（由 FastAPI 自動檢查） |
| 429 Too Many Requests | 請求太頻繁 | 60 秒內重複要求寄送驗證碼 |
| 502 Bad Gateway | 外部服務失敗 | Gmail 寄信失敗 |

### 1.4 錯誤回應格式

一般錯誤統一回傳 `detail` 字串：

```json
{
  "detail": "Admin only"
}
```

格式錯誤（422）由 FastAPI 自動產生，`loc` 指出出錯的欄位：

```json
{
  "detail": [
    {
      "type": "int_parsing",
      "loc": [
        "body",
        "items",
        0,
        "part_id"
      ],
      "msg": "Input should be a valid integer, unable to parse string as an integer",
      "input": "abc"
    }
  ]
}
```

### 1.5 API 總覽

| # | 方法 | 路徑 | 權限 | 說明 |
| --- | --- | --- | --- | --- |
| 1 | POST | `/api/auth/register` | 公開 | 註冊並寄送驗證碼 |
| 2 | POST | `/api/auth/verify-email` | 公開 | 輸入驗證碼完成驗證 |
| 3 | POST | `/api/auth/resend-code` | 公開 | 重寄驗證碼 |
| 4 | POST | `/api/auth/login` | 公開 | 登入取得 JWT |
| 5 | GET | `/api/users/me` | 會員 | 取得個人資料 |
| 6 | PUT | `/api/users/me` | 會員 | 修改姓名、電話 |
| 7 | GET | `/api/brands` | 公開 | 機車品牌列表 |
| 8 | GET | `/api/brands/{brand_id}/models` | 公開 | 某品牌的車型 |
| 9 | GET | `/api/categories` | 公開 | 零件分類 |
| 10 | GET | `/api/manufacturers` | 公開 | 零件製造商 |
| 11 | GET | `/api/parts` | 公開 | 查詢零件（篩選＋分頁） |
| 12 | GET | `/api/parts/{part_id}` | 公開 | 零件詳情 |
| 13 | POST | `/api/parts` | 管理員 | 新增零件 |
| 14 | PUT | `/api/parts/{part_id}` | 管理員 | 修改零件 |
| 15 | DELETE | `/api/parts/{part_id}` | 管理員 | 刪除零件 |
| 16 | GET | `/api/vehicles` | 會員 | 我的車庫 |
| 17 | POST | `/api/vehicles` | 會員 | 新增車輛 |
| 18 | DELETE | `/api/vehicles/{vehicle_id}` | 會員 | 刪除車輛 |
| 19 | GET | `/api/favorites` | 會員 | 我的收藏 |
| 20 | POST | `/api/favorites` | 會員 | 加入收藏 |
| 21 | DELETE | `/api/favorites/{part_id}` | 會員 | 取消收藏 |
| 22 | GET | `/api/parts/{part_id}/reviews` | 公開 | 零件評論 |
| 23 | POST | `/api/parts/{part_id}/reviews` | 會員 | 新增評論 |
| 24 | GET | `/api/orders` | 會員 | 我的訂單 |
| 25 | POST | `/api/orders` | 會員 | 下單 |
| 26 | GET | `/api/orders/{order_id}` | 會員 | 訂單詳情 |
| 27 | GET | `/api/admin/orders` | 管理員 | 所有訂單 |
| 28 | PATCH | `/api/orders/{order_id}/status` | 管理員 | 更新訂單狀態 |
| 29 | GET | `/api/service-types` | 公開 | 保養項目 |
| 30 | GET | `/api/vehicles/{vehicle_id}/maintenance` | 會員 | 某車的保養紀錄 |
| 31 | POST | `/api/vehicles/{vehicle_id}/maintenance` | 會員 | 新增保養紀錄 |
| 32 | GET | `/api/health` | 公開 | 系統健康檢查 |

## 2. 會員 Auth（6 支）

### `POST /api/auth/register`

註冊新會員。密碼以 bcrypt 雜湊後儲存，並寄出 6 位數驗證碼到 Email（有效 10 分鐘）。驗證前不能登入。

- 權限：公開

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| user_name | string | 是 | 1～30 字 |
| email | string | 是 | Email 格式，最多 50 字，不可重複 |
| password | string | 是 | 至少 8 字，且大寫、小寫、數字、特殊符號至少包含三種 |
| phone | string | 是 | 台灣手機號碼，格式 `09` 開頭共 10 碼 |


**Request body**

```json
{
  "user_name": "王小明",
  "email": "ming@example.com",
  "password": "Ming@2026",
  "phone": "0912000111"
}
```

**回應 `201`**

```json
{
  "user_id": 3,
  "email": "ming@example.com",
  "email_sent": true,
  "message": "Registered. Please enter the 6-digit code sent to your email."
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 409 | `Email already registered` | Email 已被註冊 |
| 422 | `密碼需包含大寫、小寫、數字、特殊符號其中至少三種` | 密碼強度不足（見下方範例） |
| 422 | `（欄位錯誤）` | Email、電話格式錯誤 |


密碼強度不足的回應：

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": [
        "body",
        "password"
      ],
      "msg": "Value error, 密碼需包含大寫、小寫、數字、特殊符號其中至少三種",
      "input": "abc12345",
      "ctx": {
        "error": {}
      }
    }
  ]
}
```

### `POST /api/auth/verify-email`

輸入 Email 收到的驗證碼。輸錯 5 次或超過 10 分鐘，驗證碼作廢，需重新寄送。

- 權限：公開

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| email | string | 是 | 註冊的 Email |
| code | string | 是 | 6 位數字 |


**Request body**

```json
{
  "email": "ming@example.com",
  "code": "583274"
}
```

**回應 `200`**

```json
{
  "message": "Email verified. You can now log in."
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 400 | `Wrong code (4 attempts left)` | 驗證碼錯誤，顯示剩餘次數 |
| 400 | `Code expired. Please request a new one.` | 超過 10 分鐘 |
| 400 | `Too many wrong attempts. Please request a new code.` | 錯誤達 5 次 |
| 400 | `Invalid code` | Email 未註冊 |


### `POST /api/auth/resend-code`

重新寄送驗證碼。為避免被試出哪些 Email 已註冊，不論 Email 是否存在都回傳相同訊息。

- 權限：公開

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| email | string | 是 | 註冊的 Email |


**Request body**

```json
{
  "email": "ming@example.com"
}
```

**回應 `200`**

```json
{
  "message": "If the email is registered and not yet verified, a new code has been sent."
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 429 | `Please wait 60 seconds before requesting another code` | 60 秒內重複要求 |
| 502 | `Failed to send email. Please try again later.` | Gmail 寄信失敗 |


### `POST /api/auth/login`

登入，成功回傳 JWT 與使用者基本資料。帳號不存在與密碼錯誤回傳相同訊息，避免被試出哪些 Email 有註冊。

- 權限：公開

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| email | string | 是 |  |
| password | string | 是 |  |


**Request body**

```json
{
  "email": "ming@example.com",
  "password": "Ming@2026"
}
```

**回應 `200`**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwicm9sZSI6ImN1c3RvbWVyIiwiZXhwIjoxNzk3Nzc1Mjg4fQ.（簽章略）",
  "token_type": "bearer",
  "user": {
    "user_id": 3,
    "user_name": "王小明",
    "role": "customer"
  }
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 401 | `Incorrect email or password` | 帳號不存在或密碼錯誤 |
| 403 | `Email not verified` | 尚未完成 Email 驗證 |


### `GET /api/users/me`

取得目前登入者的個人資料。

- 權限：會員（Bearer Token）

**回應 `200`**

```json
{
  "user_id": 3,
  "user_name": "王小明",
  "email": "ming@example.com",
  "phone": "0912000111",
  "role": "customer",
  "email_verified": 1,
  "created_at": "2026-12-20T20:01:26"
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 401 | `Not logged in` | 未帶 token |
| 401 | `Invalid token / Token expired` | token 偽造或過期 |


### `PUT /api/users/me`

修改姓名或電話，只需傳要改的欄位。Email 與角色不可修改。

- 權限：會員（Bearer Token）

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| user_name | string | 否 | 1～30 字 |
| phone | string | 否 | `09` 開頭共 10 碼 |


**Request body**

```json
{
  "phone": "0912333444"
}
```

**回應 `200`**

```json
{
  "user_id": 3,
  "user_name": "王小明",
  "email": "ming@example.com",
  "phone": "0912333444",
  "role": "customer",
  "email_verified": 1,
  "created_at": "2026-12-20T20:01:26"
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 400 | `Nothing to update` | 沒有傳任何欄位 |


## 3. 型錄 Catalog（6 支）

### `GET /api/brands`

機車品牌列表。

- 權限：公開

**回應 `200`**

```json
[
  {
    "brand_id": 1,
    "brand_name": "KYMCO",
    "country": "台灣"
  },
  {
    "brand_id": 2,
    "brand_name": "SYM",
    "country": "台灣"
  },
  {
    "brand_id": 3,
    "brand_name": "YAMAHA",
    "country": "日本"
  }
]
```

### `GET /api/brands/{brand_id}/models`

某品牌的所有車型，新車型在前。用於車庫新增車輛時的下拉選單。

- 權限：公開

| 參數 | 位置 | 必填 | 說明 |
| --- | --- | --- | --- |
| brand_id | path int | 是 | 品牌編號 |


範例：`GET /api/brands/1/models`

**回應 `200`**

```json
[
  {
    "model_id": 3,
    "model_name": "KRV 180",
    "released_yr": 2019
  },
  {
    "model_id": 2,
    "model_name": "Many 110",
    "released_yr": 2017
  },
  {
    "model_id": 1,
    "model_name": "雷霆S 125",
    "released_yr": 2014
  }
]
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Brand not found` | 品牌不存在 |


### `GET /api/categories`

零件分類列表。

- 權限：公開

**回應 `200`**

```json
[
  {
    "category_id": 1,
    "category_name": "機油"
  },
  {
    "category_id": 2,
    "category_name": "齒輪油"
  },
  {
    "category_id": 3,
    "category_name": "火星塞"
  }
]
```

### `GET /api/manufacturers`

零件製造商列表。

- 權限：公開

**回應 `200`**

```json
[
  {
    "manufacturer_id": 9,
    "manufacturer_name": "Bando",
    "country": "日本"
  },
  {
    "manufacturer_id": 5,
    "manufacturer_name": "Brembo",
    "country": "義大利"
  }
]
```

### `GET /api/parts`

查詢零件，條件可任意組合，結果分頁回傳。帶 `model_id` 時只回傳適用該車型的零件（透過中介表 Part_fitments）。

- 權限：公開

| 參數 | 位置 | 必填 | 說明 |
| --- | --- | --- | --- |
| category_id | query int | 否 | 依分類篩選 |
| manufacturer_id | query int | 否 | 依製造商篩選 |
| model_id | query int | 否 | 只顯示適用此車型的零件 |
| keyword | query string | 否 | 零件名稱關鍵字 |
| page | query int | 否 | 頁碼，預設 1 |
| page_size | query int | 否 | 每頁筆數，預設 20，最多 100 |


範例：`GET /api/parts?model_id=3&category_id=1&page=1&page_size=2`

**回應 `200`**（total 為符合條件的總筆數）

```json
{
  "total": 6,
  "page": 1,
  "page_size": 2,
  "items": [
    {
      "part_id": 1,
      "part_name": "Motul 7100 4T 10W40 全合成機油 1L",
      "price": 380,
      "stock_quantity": 40,
      "image_url": "images/parts/1.jpg",
      "category_id": 1,
      "category_name": "機油",
      "manufacturer_id": 1,
      "manufacturer_name": "Motul"
    },
    {
      "part_id": 2,
      "part_name": "Motul 300V 10W40 酯類全合成機油 1L",
      "price": 650,
      "stock_quantity": 15,
      "image_url": "images/parts/2.jpg",
      "category_id": 1,
      "category_name": "機油",
      "manufacturer_id": 1,
      "manufacturer_name": "Motul"
    }
  ]
}
```

### `GET /api/parts/{part_id}`

零件詳情，包含適用車型與平均評分。

- 權限：公開

**回應 `200`**（fits_models 截短為 2 筆）

```json
{
  "part_id": 1,
  "part_name": "Motul 7100 4T 10W40 全合成機油 1L",
  "price": 380,
  "stock_quantity": 40,
  "image_url": "images/parts/1.jpg",
  "category_id": 1,
  "category_name": "機油",
  "manufacturer_id": 1,
  "manufacturer_name": "Motul",
  "manufacturer_country": "法國",
  "fits_models": [
    {
      "model_id": 3,
      "model_name": "KRV 180",
      "released_yr": 2019,
      "brand_name": "KYMCO"
    },
    {
      "model_id": 2,
      "model_name": "Many 110",
      "released_yr": 2017,
      "brand_name": "KYMCO"
    }
  ],
  "avg_rating": 4.5,
  "review_count": 1
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Part not found` | 零件不存在 |


## 4. 管理員 Admin：零件管理（3 支）

### `POST /api/parts`

新增零件，可同時設定適用車型。

- 權限：管理員（Bearer Token，role = admin）

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| manufacturer_id | int | 是 | 製造商編號 |
| category_id | int | 是 | 分類編號 |
| part_name | string | 是 | 1～100 字 |
| price | int | 是 | ≥ 0 |
| image_url | string | 是 | 圖片路徑或網址 |
| stock_quantity | int | 否 | 預設 0，≥ 0 |
| model_ids | int[] | 否 | 適用車型編號 |


**Request body**

```json
{
  "manufacturer_id": 1,
  "category_id": 1,
  "part_name": "測試機油 10W-40",
  "price": 350,
  "image_url": "images/parts/1.jpg",
  "stock_quantity": 20,
  "model_ids": [
    1,
    2
  ]
}
```

**回應 `201`**

```json
{
  "part_id": 46,
  "part_name": "測試機油 10W-40",
  "price": 350,
  "stock_quantity": 20,
  "image_url": "images/parts/1.jpg",
  "category_id": 1,
  "category_name": "機油",
  "manufacturer_id": 1,
  "manufacturer_name": "Motul",
  "manufacturer_country": "法國",
  "fits_models": [
    {
      "model_id": 2,
      "model_name": "Many 110",
      "released_yr": 2017,
      "brand_name": "KYMCO"
    },
    {
      "model_id": 1,
      "model_name": "雷霆S 125",
      "released_yr": 2014,
      "brand_name": "KYMCO"
    }
  ],
  "avg_rating": null,
  "review_count": 0
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 400 | `Manufacturer not found / Category not found` | 製造商或分類不存在 |
| 400 | `Motorcycle model {id} not found` | 車型不存在 |
| 403 | `Admin only` | 非管理員 |


### `PUT /api/parts/{part_id}`

修改零件，只需傳要改的欄位。傳 `model_ids` 時會整個取代原本的適用車型。

- 權限：管理員（Bearer Token，role = admin）

**Request body**

```json
{
  "price": 380,
  "stock_quantity": 15
}
```

**回應 `200`**

```json
{
  "part_id": 46,
  "part_name": "測試機油 10W-40",
  "price": 380,
  "stock_quantity": 15,
  "image_url": "images/parts/1.jpg",
  "category_id": 1,
  "category_name": "機油",
  "manufacturer_id": 1,
  "manufacturer_name": "Motul",
  "manufacturer_country": "法國",
  "fits_models": [
    {
      "model_id": 2,
      "model_name": "Many 110",
      "released_yr": 2017,
      "brand_name": "KYMCO"
    },
    {
      "model_id": 1,
      "model_name": "雷霆S 125",
      "released_yr": 2014,
      "brand_name": "KYMCO"
    }
  ],
  "avg_rating": null,
  "review_count": 0
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Part not found` | 零件不存在 |
| 400 | `Nothing to update` | 沒有傳任何欄位 |


### `DELETE /api/parts/{part_id}`

刪除零件。若零件已出現在訂單或保養紀錄中則不能刪除，以保留歷史紀錄，應改為把庫存設為 0（下架）。

- 權限：管理員（Bearer Token，role = admin）

**回應 `204`**

（無內容）

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Part not found` | 零件不存在 |
| 409 | `This part appears in orders or maintenance records. Set stock to 0 instead.` | 有關聯紀錄 |


## 5. 車庫 Garage（3 支）

### `GET /api/vehicles`

我的車輛列表（只會看到自己的車）。

- 權限：會員（Bearer Token）

**回應 `200`**

```json
[
  {
    "vehicle_id": 4,
    "nickname": "通勤車",
    "plate_number": "ABC-1234",
    "purchase_date": "2024-03-15",
    "model_id": 3,
    "model_name": "KRV 180",
    "released_yr": 2019,
    "brand_id": 1,
    "brand_name": "KYMCO"
  }
]
```

### `POST /api/vehicles`

新增車輛，一位會員可登錄多台車。

- 權限：會員（Bearer Token）

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| model_id | int | 是 | 車型編號 |
| purchase_date | date | 是 | 購車日期，不可晚於今天 |
| nickname | string | 否 | 最多 30 字 |
| plate_number | string | 否 | 車牌，格式如 `ABC-1234`（大寫英數，2～4 碼-2～4 碼） |


**Request body**

```json
{
  "model_id": 3,
  "nickname": "通勤車",
  "plate_number": "ABC-1234",
  "purchase_date": "2024-03-15"
}
```

**回應 `201`**

```json
{
  "vehicle_id": 4,
  "nickname": "通勤車",
  "plate_number": "ABC-1234",
  "purchase_date": "2024-03-15",
  "model_id": 3,
  "model_name": "KRV 180",
  "released_yr": 2019,
  "brand_id": 1,
  "brand_name": "KYMCO"
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 400 | `Purchase date cannot be in the future` | 購車日期晚於今天 |
| 404 | `Motorcycle model not found` | 車型不存在 |


### `DELETE /api/vehicles/{vehicle_id}`

刪除自己的車輛。已有保養紀錄的車不能刪除，避免紀錄遺失。

- 權限：會員（Bearer Token）

**回應 `204`**（無內容）

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Vehicle not found` | 車輛不存在或不是自己的 |
| 409 | `This vehicle has maintenance records and cannot be deleted` | 有保養紀錄 |


## 6. 收藏 Favorites（3 支）

### `GET /api/favorites`

我的收藏列表。

- 權限：會員（Bearer Token）

**回應 `200`**

```json
[
  {
    "part_id": 1,
    "favorited_at": "2026-12-20T20:01:29",
    "part_name": "Motul 7100 4T 10W40 全合成機油 1L",
    "price": 380,
    "stock_quantity": 40,
    "image_url": "images/parts/1.jpg"
  }
]
```

### `POST /api/favorites`

加入收藏。重複收藏同一零件不會報錯（Favorites 以 user_id + part_id 為複合主鍵）。

- 權限：會員（Bearer Token）

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| part_id | int | 是 | 零件編號 |


**Request body**

```json
{
  "part_id": 1
}
```

**回應 `201`**

```json
{
  "part_id": 1,
  "favorited": true
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Part not found` | 零件不存在 |


### `DELETE /api/favorites/{part_id}`

取消收藏。

- 權限：會員（Bearer Token）

**回應 `204`**

（無內容）

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Not in favorites` | 本來就沒有收藏 |


## 7. 評論 Reviews（2 支）

### `GET /api/parts/{part_id}/reviews`

某零件的評論，新的在前。

- 權限：公開

**回應 `200`**

```json
[
  {
    "review_id": 4,
    "rating": 4.5,
    "review_text": "換上後引擎聲音變安靜，很滿意",
    "created_at": "2026-12-20T20:01:29",
    "user_id": 3,
    "user_name": "王小明"
  },
  {
    "review_id": 1,
    "rating": 4.5,
    "review_text": "好換好加，換完引擎聲音變安靜",
    "created_at": "2026-10-20T21:00:00",
    "user_id": 2,
    "user_name": "Edwin"
  }
]
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Part not found` | 零件不存在 |


### `POST /api/parts/{part_id}/reviews`

新增評論。每位會員對同一零件只能評論一次（資料庫 UNIQUE(user_id, part_id)）。

- 權限：會員（Bearer Token）

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| rating | number | 是 | 1.0～5.0，以 0.5 為單位 |
| review_text | string | 是 | 評論內容 |


**Request body**

```json
{
  "rating": 4.5,
  "review_text": "換上後引擎聲音變安靜，很滿意"
}
```

**回應 `201`**

```json
{
  "review_id": 4,
  "part_id": 1,
  "rating": 4.5,
  "review_text": "換上後引擎聲音變安靜，很滿意"
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Part not found` | 零件不存在 |
| 409 | `You have already reviewed this part` | 已評論過 |


## 8. 訂單 Orders（5 支）

### `GET /api/orders`

我的訂單列表，新的在前。

- 權限：會員（Bearer Token）

**回應 `200`**

```json
[
  {
    "order_id": 5,
    "order_status": "pending",
    "total_amount": 880,
    "created_at": "2026-12-20T20:01:29",
    "item_count": 2
  }
]
```

### `POST /api/orders`

下單。整個過程在一個資料庫交易內完成：以 `SELECT … FOR UPDATE` 鎖定零件 → 檢查庫存 → 寫入訂單與明細 → 扣庫存；任一步失敗即 ROLLBACK。單價取自下單當下的 Parts.price 並存入明細（價格快照），總金額由後端計算，不採用前端傳入的金額。

- 權限：會員（Bearer Token）

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| items | array | 是 | 至少 1 項 |
| items[].part_id | int | 是 | 零件編號 |
| items[].quantity | int | 是 | 1～99 |


**Request body**

```json
{
  "items": [
    {
      "part_id": 1,
      "quantity": 2
    },
    {
      "part_id": 5,
      "quantity": 1
    }
  ]
}
```

**回應 `201`**

```json
{
  "order_id": 5,
  "user_id": 3,
  "user_name": "王小明",
  "order_status": "pending",
  "total_amount": 880,
  "created_at": "2026-12-20T20:01:29",
  "items": [
    {
      "part_id": 1,
      "part_name": "Motul 7100 4T 10W40 全合成機油 1L",
      "image_url": "images/parts/1.jpg",
      "quantity": 2,
      "unit_price": 380,
      "subtotal": 760
    },
    {
      "part_id": 5,
      "part_name": "Motul Scooter Gear 80W90 齒輪油 120ml",
      "image_url": "images/parts/5.jpg",
      "quantity": 1,
      "unit_price": 120,
      "subtotal": 120
    }
  ]
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 400 | `Not enough stock for '零件名稱' (requested 50, available 38)` | 庫存不足，整筆訂單不成立 |
| 404 | `Part not found: [id]` | 零件不存在 |


### `GET /api/orders/{order_id}`

訂單詳情（含明細）。管理員可查看任何訂單，一般會員只能查自己的。

- 權限：會員（Bearer Token）

**回應 `200`**

```json
{
  "order_id": 5,
  "user_id": 3,
  "user_name": "王小明",
  "order_status": "pending",
  "total_amount": 880,
  "created_at": "2026-12-20T20:01:29",
  "items": [
    {
      "part_id": 1,
      "part_name": "Motul 7100 4T 10W40 全合成機油 1L",
      "image_url": "images/parts/1.jpg",
      "quantity": 2,
      "unit_price": 380,
      "subtotal": 760
    },
    {
      "part_id": 5,
      "part_name": "Motul Scooter Gear 80W90 齒輪油 120ml",
      "image_url": "images/parts/5.jpg",
      "quantity": 1,
      "unit_price": 120,
      "subtotal": 120
    }
  ]
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Order not found` | 訂單不存在或不是自己的 |


### `GET /api/admin/orders`

所有訂單，可依狀態篩選，新的在前。

- 權限：管理員（Bearer Token，role = admin）

| 參數 | 位置 | 必填 | 說明 |
| --- | --- | --- | --- |
| order_status | query string | 否 | pending / paid / shipped / completed / cancelled |


範例：`GET /api/admin/orders?order_status=pending`

**回應 `200`**

```json
[
  {
    "order_id": 5,
    "user_id": 3,
    "user_name": "王小明",
    "email": "ming@example.com",
    "order_status": "pending",
    "total_amount": 880,
    "created_at": "2026-12-20T20:01:29"
  },
  {
    "order_id": 4,
    "user_id": 2,
    "user_name": "Edwin",
    "email": "edwin@example.com",
    "order_status": "pending",
    "total_amount": 640,
    "created_at": "2026-11-27T09:50:00"
  }
]
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 403 | `Admin only` | 非管理員 |


### `PATCH /api/orders/{order_id}/status`

更新訂單狀態。狀態只能依下表前進，不能跳步驟或倒退；取消訂單時自動把庫存加回去。

- 權限：管理員（Bearer Token，role = admin）

| 目前狀態 | 可以改成 |
| --- | --- |
| pending（待付款） | paid、cancelled |
| paid（已付款） | shipped、cancelled |
| shipped（已出貨） | completed |
| completed（已完成） | （不可再變更） |
| cancelled（已取消） | （不可再變更） |


| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| order_status | string | 是 | 新狀態 |


**Request body**

```json
{
  "order_status": "paid"
}
```

**回應 `200`**

```json
{
  "order_id": 5,
  "user_id": 3,
  "user_name": "王小明",
  "order_status": "paid",
  "total_amount": 880,
  "created_at": "2026-12-20T20:01:29",
  "items": [
    {
      "part_id": 1,
      "part_name": "Motul 7100 4T 10W40 全合成機油 1L",
      "image_url": "images/parts/1.jpg",
      "quantity": 2,
      "unit_price": 380,
      "subtotal": 760
    },
    {
      "part_id": 5,
      "part_name": "Motul Scooter Gear 80W90 齒輪油 120ml",
      "image_url": "images/parts/5.jpg",
      "quantity": 1,
      "unit_price": 120,
      "subtotal": 120
    }
  ]
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 400 | `Cannot change status from 'pending' to 'completed'` | 跳步驟或倒退 |
| 400 | `Unknown status 'xxx'` | 狀態名稱錯誤 |
| 404 | `Order not found` | 訂單不存在 |


## 9. 保養 Maintenance（3 支）

### `GET /api/service-types`

保養項目列表（更換機油、更換煞車皮等）。

- 權限：公開

**回應 `200`**

```json
[
  {
    "service_type_id": 1,
    "service_name": "更換機油"
  },
  {
    "service_type_id": 2,
    "service_name": "更換齒輪油"
  },
  {
    "service_type_id": 3,
    "service_name": "更換火星塞"
  }
]
```

### `GET /api/vehicles/{vehicle_id}/maintenance`

某台車的保養紀錄（含明細），新的在前。只能查自己的車。

- 權限：會員（Bearer Token）

**回應 `200`**

```json
[
  {
    "record_id": 5,
    "vehicle_id": 4,
    "service_date": "2026-12-01",
    "mileage": 12500,
    "total_price": 450,
    "items": [
      {
        "item_id": 9,
        "service_type_id": 1,
        "service_name": "更換機油",
        "part_id": 1,
        "part_name": "Motul 7100 4T 10W40 全合成機油 1L",
        "cost": 450
      }
    ]
  }
]
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 404 | `Vehicle not found` | 車輛不存在或不是自己的 |


### `POST /api/vehicles/{vehicle_id}/maintenance`

新增一筆保養紀錄與明細。後端會檢查：日期不能是未來、里程不能比上一次少、每個更換的零件必須適用這台車的車型；總金額由後端加總明細計算。

- 權限：會員（Bearer Token）

| 欄位 | 型態 | 必填 | 說明 |
| --- | --- | --- | --- |
| service_date | date | 是 | 保養日期，不可晚於今天 |
| mileage | int | 是 | 里程數（公里），0～999999 |
| items | array | 是 | 保養明細 |
| items[].service_type_id | int | 是 | 保養項目 |
| items[].part_id | int | 是 | 更換的零件，須適用該車型 |
| items[].cost | int | 是 | 費用，≥ 0 |


**Request body**

```json
{
  "service_date": "2026-12-01",
  "mileage": 12500,
  "items": [
    {
      "service_type_id": 1,
      "part_id": 1,
      "cost": 450
    }
  ]
}
```

**回應 `201`**

```json
{
  "record_id": 5,
  "vehicle_id": 4,
  "service_date": "2026-12-01",
  "mileage": 12500,
  "total_price": 450,
  "items": [
    {
      "item_id": 9,
      "service_type_id": 1,
      "service_name": "更換機油",
      "part_id": 1,
      "part_name": "Motul 7100 4T 10W40 全合成機油 1L",
      "cost": 450
    }
  ]
}
```

**錯誤回應**

| 狀態碼 | detail | 情況 |
| --- | --- | --- |
| 400 | `Service date cannot be in the future` | 日期晚於今天 |
| 400 | `Mileage cannot be lower than the last record (12500 km)` | 里程倒退 |
| 400 | `Part {id} does not fit this vehicle's model` | 零件不適用此車型 |
| 400 | `Service type {id} not found / Part {id} not found` | 項目或零件不存在 |
| 404 | `Vehicle not found` | 車輛不存在或不是自己的 |


## 10. 系統 System（1 支）

### `GET /api/health`

健康檢查：確認後端與資料庫連線正常，並回傳資料表數量。

- 權限：公開

**回應 `200`**

```json
{
  "status": "ok",
  "database": "connected",
  "tables": 16,
  "server_time": "2026-12-20T20:01:26"
}
```
