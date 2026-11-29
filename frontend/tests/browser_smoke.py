"""Browser contract tests. Fixtures are intercepted here, never used by the app.

Run: python frontend/tests/browser_smoke.py [--browser C:/path/to/chrome.exe]
Requires Python playwright and a Chromium browser. No running backend required.
"""
import argparse
import copy
import json
import re
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PART = dict(part_id=12, part_name='測試輪胎 <script>alert(1)</script>', price=1800,
            stock_quantity=12, image_url='https://placehold.co/400x300?text=Part+12',
            category_id=5, category_name='輪胎', manufacturer_id=6,
            manufacturer_name='Michelin', manufacturer_country='法國',
            fits_models=[dict(model_id=7, model_name='勁戰六代 125', released_yr=2021, brand_name='YAMAHA')],
            avg_rating=None, review_count=0)
VEHICLE = dict(vehicle_id=1, model_id=7, model_name='勁戰六代 125', released_yr=2021,
               brand_id=3, brand_name='YAMAHA', nickname='小藍', plate_number='ABC-1234', purchase_date='2022-03-15')


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


class FixtureAPI:
    def __init__(self):
        self.calls = []
        self.orders = []
        self.vehicles = []
        self.records = []
        self.favorites = []
        self.reviews = []
        self.profile = dict(user_id=2, user_name='測試會員', email='rider@example.com', phone='0912345678', role='customer')
        self.failure = None
        self.parts = [copy.deepcopy(PART)]

    def route(self, route):
        request = route.request
        url = urlsplit(request.url)
        path, query, method = url.path.removeprefix('/api'), parse_qs(url.query), request.method
        body = request.post_data_json if request.post_data else None
        if method == 'OPTIONS':
            self.respond(route, {})
            return
        self.calls.append((method, path, query, body, request.headers))
        if self.failure and self.failure[:2] == (method, path):
            _, _, status, detail = self.failure
            self.respond(route, dict(detail=detail), status)
            return
        status, result = 200, None
        if path == '/brands': result = [dict(brand_id=3, brand_name='YAMAHA')]
        elif path == '/brands/3/models': result = [dict(model_id=7, model_name='勁戰六代 125', released_yr=2021)]
        elif path == '/categories': result = [dict(category_id=5, category_name='輪胎')]
        elif path == '/manufacturers': result = [dict(manufacturer_id=6, manufacturer_name='Michelin')]
        elif path == '/auth/register':
            assert set(body) == {'user_name', 'email', 'password', 'phone'}
            result = dict(email_sent=True)
        elif path == '/auth/verify-email':
            assert body['code'] == '123456'
            result = dict(message='verified')
        elif path == '/auth/resend-code': result = dict(message='sent')
        elif path == '/auth/login':
            role = 'admin' if body['email'] == 'admin@example.com' else 'customer'
            result = dict(access_token='fixture-token', user=dict(user_id=2, user_name='測試會員', role=role))
        elif path == '/users/me':
            if method == 'PUT': self.profile.update(body)
            result = self.profile
        elif path == '/vehicles':
            if method == 'POST':
                assert set(body) == {'model_id', 'nickname', 'plate_number', 'purchase_date'}
                self.vehicles.append({**VEHICLE, **body})
                result = self.vehicles[-1]
            else: result = self.vehicles
        elif path == '/vehicles/1' and method == 'DELETE': status, result = 204, None
        elif path == '/service-types': result = [dict(service_type_id=5, service_name='更換輪胎')]
        elif path == '/vehicles/1/maintenance':
            if method == 'POST':
                assert set(body) == {'service_date', 'mileage', 'items'}
                assert all(i['part_id'] == 12 for i in body['items'])
                self.records.append({**body, 'record_id': 1, 'total_price': sum(i['cost'] for i in body['items']),
                                     'items': [{**i, 'service_name': '更換輪胎', 'part_name': PART['part_name']} for i in body['items']]})
                result = self.records[-1]
            else: result = self.records
        elif path == '/favorites':
            if method == 'POST': self.favorites = [copy.deepcopy(PART)]; result = dict(favorited=True)
            else: result = self.favorites
        elif path == '/favorites/12': self.favorites = []; status = 204
        elif path == '/parts/12/reviews':
            if method == 'POST':
                self.reviews.append({**body, 'user_name': '測試會員', 'created_at': '2026-11-29T10:00:00'})
            result = self.reviews
        elif path == '/parts':
            if method == 'GET':
                page = int(query.get('page', ['1'])[0]); size = int(query.get('page_size', ['20'])[0])
                result = dict(total=len(self.parts), page=page, page_size=size, items=self.parts[(page-1)*size:page*size])
            else: result = {**PART, **body}
        elif path == '/parts/12':
            result = copy.deepcopy(PART)
            if method == 'PUT': result.update(body)
            elif method == 'DELETE': status, result = 204, None
        elif path == '/orders' and method == 'POST':
            assert body == {'items': [{'part_id': 12, 'quantity': 2}]}
            self.orders.append(dict(order_id=1, user_id=2, user_name='測試會員', email='rider@example.com', order_status='pending',
                                    created_at='2026-11-29T12:00:00', total_amount=3600, item_count=1,
                                    items=[{**PART, 'quantity': 2, 'unit_price': 1800, 'subtotal': 3600}]))
            result = self.orders[-1]
        elif path in ('/orders', '/admin/orders'):
            result = [o for o in self.orders if not query.get('order_status') or o['order_status'] == query['order_status'][0]]
        elif path == '/orders/1/status':
            self.orders[0]['order_status'] = body['order_status']; result = self.orders[0]
        elif path == '/orders/1': result = self.orders[0]
        else: raise AssertionError(f'Unexpected API: {method} {path} {body}')
        if path.startswith(('/vehicles', '/orders', '/admin', '/users', '/favorites')):
            assert request.headers.get('authorization') == 'Bearer fixture-token'
        self.respond(route, result, status)

    @staticmethod
    def respond(route, result, status=200):
        route.fulfill(status=status, content_type='application/json', body='' if status == 204 else json.dumps(result),
                      headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': '*'})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--browser', default='C:/Program Files/Google/Chrome/Application/chrome.exe')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.browser, headless=True)
        context = browser.new_context(viewport={'width': 1440, 'height': 1000})
        fixture = FixtureAPI()
        context.route('http://127.0.0.1:8000/api/**', fixture.route)
        context.route('https://placehold.co/**', lambda route: route.abort())
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('dialog', lambda dialog: dialog.accept())

        def visit(path):
            page.goto(base + path, wait_until='networkidle')

        visit('index.html')
        expect(page.locator('.product-card')).to_have_count(1)
        expect(page.locator('#guest-garage')).to_be_visible()
        assert page.locator('#products script').count() == 0, 'API strings must remain escaped'
        visit('register.html')
        for field, value in [('user-name', '新會員'), ('email', 'rider@example.com'), ('phone', '0912345678'), ('password', 'Rider@2026'), ('confirm-password', 'Rider@2026')]: page.locator('#' + field).fill(value)
        expect(page.locator('.rule.met')).to_have_count(4)
        page.get_by_role('button', name='註冊並驗證 Email').click()
        page.wait_for_url('**/verify.html?*')
        expect(page.locator('#resend')).to_be_disabled()
        page.locator('#code').fill('123456'); page.get_by_role('button', name='完成驗證').click()
        page.wait_for_url('**/login.html?*')
        page.locator('#password').fill('Rider@2026'); page.get_by_role('button', name='登入', exact=True).click()
        page.wait_for_url('**/index.html')
        visit('garage.html')
        page.locator('#brand').select_option('3'); expect(page.locator('#model')).to_be_enabled(); page.locator('#model').select_option('7')
        page.locator('#nickname').fill('小藍'); page.locator('#plate').fill('ABC-1234'); page.locator('#purchase-date').fill('2022-03-15')
        page.get_by_role('button', name='加入車庫').click(); expect(page.locator('.vehicle-card')).to_have_count(1)
        page.get_by_role('link', name='看適用零件 ↗').click()
        expect(page.locator('#model')).to_have_value('7')
        expect(page.locator('#result-count')).to_contain_text('已套用車型篩選')
        assert any(c[1] == '/parts' and c[2].get('model_id') == ['7'] for c in fixture.calls)
        page.locator('.product-card h2 a').click(); expect(page.locator('#part h1')).to_contain_text('測試輪胎')
        page.locator('#quantity').fill('2'); page.get_by_role('button', name='加入購物車 ＋').click()
        expect(page.locator('#cart-count')).to_have_text('2')
        visit('cart.html'); expect(page.locator('#cart-content')).to_contain_text('3,600')
        fixture.failure = ('POST', '/orders', 400, '庫存不足')
        page.get_by_role('button', name='確認下單 →').click(); expect(page.locator('#notice')).to_have_text('庫存不足')
        assert json.loads(page.evaluate("localStorage.getItem('cart')"))[0]['quantity'] == 2
        fixture.failure = None
        page.get_by_role('button', name='確認下單 →').click(); page.wait_for_url('**/order.html?id=1')
        expect(page.locator('#order')).to_contain_text('待付款'); assert page.evaluate("localStorage.getItem('cart')") is None
        visit('maintenance.html?vehicle_id=1')
        expect(page.locator('[data-part] option')).to_have_count(2)
        page.locator('[data-service]').select_option('5'); page.locator('[data-part]').select_option('12'); page.locator('[data-cost]').fill('1800'); page.locator('#mileage').fill('1000')
        page.get_by_role('button', name='儲存保養紀錄').click(); expect(page.locator('#records')).to_contain_text('1,000 公里')
        expect(page.locator('#mileage')).to_have_attribute('min', '1000')
        visit('part.html?id=12'); page.locator('#favorite').click(); expect(page.locator('#favorite')).to_contain_text('已收藏')
        page.locator('#rating').fill('4.5'); page.locator('#review-text').fill('好用 <img onerror=alert(1)>'); page.get_by_role('button', name='送出評論').click()
        expect(page.locator('#reviews')).to_contain_text('好用 <img onerror=alert(1)>'); assert page.locator('#reviews img').count() == 0
        visit('favorites.html'); page.get_by_role('button', name='取消收藏').click(); expect(page.locator('#favorites')).to_contain_text('還沒有收藏')
        visit('me.html'); page.locator('#user-name').fill('更新姓名'); page.get_by_role('button', name='儲存修改').click()
        expect(page.locator('#notice')).to_have_text('會員資料已更新')
        assert next(c[3] for c in reversed(fixture.calls) if c[:2] == ('PUT', '/users/me')) == {'user_name': '更新姓名'}
        page.evaluate("localStorage.setItem('user', JSON.stringify({user_id:2,user_name:'管理員',role:'admin'}))")
        visit('admin-orders.html'); page.get_by_role('button', name='標記已付款').click(); expect(page.locator('#orders')).to_contain_text('已付款')
        page.get_by_role('button', name='標記已出貨').click(); expect(page.locator('#orders')).to_contain_text('已出貨')
        expect(page.get_by_role('button', name='取消', exact=True)).to_have_count(0)
        visit('order.html?id=1'); expect(page.locator('#status-actions button')).to_have_count(1)
        visit('orders.html'); expect(page.locator('#orders')).to_contain_text('已出貨')
        visit('admin-parts.html'); page.get_by_role('button', name='編輯', exact=True).click(); expect(page.locator('#editor')).to_be_visible()
        page.locator('#stock').fill('0'); page.get_by_role('button', name='儲存零件').click(); expect(page.locator('#notice')).to_have_text('零件已儲存')
        assert next(c[3] for c in reversed(fixture.calls) if c[:2] == ('PUT', '/parts/12')) == {'stock_quantity': 0}
        fixture.failure = ('GET', '/parts/12', 404, 'Part not found'); visit('part.html?id=12'); expect(page.locator('#notice')).to_have_text('找不到這個零件'); fixture.failure = None
        fixture.parts = [dict(PART, part_id=i) for i in range(1, 15)]
        visit('index.html'); expect(page.locator('.product-card')).to_have_count(12)
        page.locator('[data-page="2"]').click(); expect(page.locator('.product-card')).to_have_count(2)
        page.set_viewport_size({'width': 390, 'height': 844}); visit('index.html')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile horizontal overflow'
        expect(page.locator('.navbar-toggler')).to_be_visible()
        screenshot = Path(tempfile.gettempdir()) / 'moto-shop-mobile.png'; page.screenshot(path=str(screenshot), full_page=True)
        page.set_viewport_size({'width': 1440, 'height': 1000}); page.screenshot(path=str(Path(tempfile.gettempdir()) / 'moto-shop-desktop.png'), full_page=True)
        fixture.failure = ('GET', '/orders', 401, 'expired'); visit('orders.html'); page.wait_for_url('**/login.html?*')
        assert page.evaluate("localStorage.getItem('token')") is None
        assert not errors, errors
        print(f'PASS: 14 pages, demo flow, API bodies, stock failure, XSS, pagination, mobile layout, token expiry. {len(fixture.calls)} API requests.')
        print(f'Screenshots: {screenshot.parent / "moto-shop-desktop.png"}, {screenshot}')
        browser.close()
    server.shutdown()


if __name__ == '__main__':
    main()
