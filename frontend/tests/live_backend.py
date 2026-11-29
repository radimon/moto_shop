"""Real integration checks against the isolated environment from tools/start_local.py.

Creates a new test account, vehicle, orders, review and maintenance record.
No API mocks. Never run this against a shared database.
"""
import json
import re
import time
import urllib.error
import urllib.request
import uuid
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / 'frontend' / '.runtime'
BASE = 'http://127.0.0.1:8000/api'
FRONT = 'http://127.0.0.1:5500/'
PASSWORD = 'Rider@2026'
checks = 0


def call(method, path, body=None, token=None, expected=200):
    global checks
    headers = {'Content-Type': 'application/json'}
    if token: headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            status, content = response.status, response.read()
    except urllib.error.HTTPError as err:
        status, content = err.code, err.read()
    data = json.loads(content) if content else None
    assert status == expected, (method, path, status, expected, data)
    checks += 1
    return data


def main():
    assert (RUNTIME / 'local-settings.json').exists(), 'Start the isolated local environment first'
    # Confirm the API really uses our isolated database before creating records.
    import pymysql
    settings = json.loads((RUNTIME / 'local-settings.json').read_text())
    conn = pymysql.connect(host='127.0.0.1', port=3307, user='moto_local', password=settings['app_password'], database='moto_shop_local_test')
    conn.close()
    health = call('GET', '/health'); assert health['database'] == 'connected' and health['tables'] == 16
    admin = call('POST', '/auth/login', {'email': 'admin@example.com', 'password': 'Admin@1234'})['access_token']
    other = call('POST', '/auth/login', {'email': 'edwin@example.com', 'password': 'Edwin@2026'})['access_token']
    email = f'frontend-test-{uuid.uuid4().hex[:10]}@example.com'
    user = call('POST', '/auth/register', dict(user_name='前端整合測試', email=email, phone='0912345678', password=PASSWORD), expected=201)
    call('POST', '/auth/login', dict(email=email, password=PASSWORD), expected=403)
    call('POST', '/auth/resend-code', dict(email=email), expected=429)
    deadline = time.monotonic() + 5
    code = None
    while time.monotonic() < deadline:
        match = re.search(r'Verification code for ' + re.escape(email) + r': (\d{6})', (RUNTIME / 'backend.log').read_text(encoding='utf-8'))
        if match: code = match.group(1); break
        time.sleep(0.1)
    assert code, 'Development code was not written to backend.log'
    call('POST', '/auth/verify-email', dict(email=email, code=code))
    token = call('POST', '/auth/login', dict(email=email, password=PASSWORD))['access_token']
    assert call('GET', '/vehicles', token=token) == []
    assert len(call('GET', '/brands')) == 3
    call('GET', '/brands/3/models'); call('GET', '/categories'); call('GET', '/manufacturers')
    call('POST', '/vehicles', dict(model_id=7, nickname='整合測試愛車', plate_number='TST-1234', purchase_date=(date.today()+timedelta(days=1)).isoformat()), token, 400)
    vehicle = call('POST', '/vehicles', dict(model_id=7, nickname='整合測試愛車', plate_number='TST-1234', purchase_date='2022-03-15'), token, 201)
    vehicle_id = vehicle['vehicle_id']
    parts = call('GET', '/parts?model_id=7&page_size=100'); assert any(p['part_id']==12 for p in parts['items'])
    part = call('GET', '/parts/12'); assert any(m['model_id']==7 for m in part['fits_models'])
    initial_stock = part['stock_quantity']
    call('POST', '/orders', {'items': [{'part_id': 12, 'quantity': min(99, initial_stock+1)}]}, token, 400)
    order = call('POST', '/orders', {'items': [{'part_id': 12, 'quantity': 2}]}, token, 201)
    order_id = order['order_id']; assert order['total_amount'] == part['price'] * 2
    assert order['items'][0]['unit_price'] == part['price']
    assert call('GET', '/parts/12')['stock_quantity'] == initial_stock - 2
    call('GET', f'/orders/{order_id}', token=other, expected=404)
    call('GET', '/admin/orders', token=token, expected=403)
    for status in ('paid', 'shipped'):
        changed = call('PATCH', f'/orders/{order_id}/status', {'order_status': status}, admin); assert changed['order_status'] == status
    call('PATCH', f'/orders/{order_id}/status', {'order_status': 'paid'}, admin, 400)
    assert call('GET', f'/orders/{order_id}', token=token)['order_status'] == 'shipped'
    cancelled = call('POST', '/orders', {'items': [{'part_id': 12, 'quantity': 1}]}, token, 201)
    call('PATCH', f'/orders/{cancelled["order_id"]}/status', {'order_status': 'cancelled'}, admin)
    assert call('GET', '/parts/12')['stock_quantity'] == initial_stock - 2
    call('POST', '/favorites', dict(part_id=12), token, 201)
    assert any(p['part_id']==12 for p in call('GET', '/favorites', token=token))
    call('DELETE', '/favorites/12', token=token, expected=204)
    call('POST', '/parts/12/reviews', dict(rating=4.2, review_text='測試'), token, 422)
    call('POST', '/parts/12/reviews', dict(rating=4.5, review_text='真實後端整合測試'), token, 201)
    call('POST', '/parts/12/reviews', dict(rating=5, review_text='重複評論'), token, 409)
    call('GET', '/parts/12/reviews')
    call('GET', '/service-types')
    maintenance = dict(service_date=date.today().isoformat(), mileage=1000, items=[dict(service_type_id=5, part_id=12, cost=1800), dict(service_type_id=5, part_id=12, cost=200)])
    record = call('POST', f'/vehicles/{vehicle_id}/maintenance', maintenance, token, 201); assert record['total_price'] == 2000
    call('POST', f'/vehicles/{vehicle_id}/maintenance', {**maintenance, 'mileage': 999}, token, 400)
    call('POST', f'/vehicles/{vehicle_id}/maintenance', {**maintenance, 'service_date': (date.today()+timedelta(days=1)).isoformat()}, token, 400)
    compatible = {p['part_id'] for p in parts['items']}
    incompatible = next((p['part_id'] for p in call('GET', '/parts?page_size=100')['items'] if p['part_id'] not in compatible), None)
    if incompatible:
        call('POST', f'/vehicles/{vehicle_id}/maintenance', {**maintenance, 'items': [dict(service_type_id=5, part_id=incompatible, cost=0)]}, token, 400)
    call('DELETE', f'/vehicles/{vehicle_id}', token=token, expected=409)
    call('DELETE', '/parts/12', token=admin, expected=409)
    call('PUT', '/users/me', dict(user_name='前端整合測試完成'), token)
    assert call('GET', '/users/me', token=token)['user_name'] == '前端整合測試完成'
    call('GET', '/orders', token=token); call('GET', '/admin/orders?order_status=shipped', token=admin)
    call('GET', f'/vehicles/{vehicle_id}/maintenance', token=token)
    call('GET', '/orders', token='invalid', expected=401)
    print(f'PASS: {checks} real API checks: auth, garage, fitment, stock, checkout, order permissions/status, cancellation, favorites, reviews, maintenance, profile.', flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe', headless=True)
        context = browser.new_context(viewport={'width': 1440, 'height': 1000})
        page = context.new_page(); errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(FRONT + 'login.html', wait_until='networkidle')
        page.locator('#email').fill(email); page.locator('#password').fill(PASSWORD); page.get_by_role('button', name='登入', exact=True).click()
        page.wait_for_url('**/index.html'); expect(page.locator('.product-card').first).to_be_visible()
        page.locator('#my-vehicle').select_option('7'); expect(page.locator('#result-count')).to_contain_text('已套用車型篩選')
        page.goto(FRONT + 'part.html?id=12', wait_until='networkidle')
        page.get_by_role('button', name='加入購物車 ＋').click(); expect(page.locator('#cart-count')).to_have_text('1')
        page.goto(FRONT + 'cart.html', wait_until='networkidle'); page.get_by_role('button', name='確認下單 →').click()
        page.wait_for_url(re.compile(r'.*/order.html\?id=\d+')); expect(page.locator('#order')).to_contain_text('待付款')
        page.goto(FRONT + f'maintenance.html?vehicle_id={vehicle_id}', wait_until='networkidle')
        expect(page.locator('#records')).to_contain_text('2,000'); expect(page.locator('#save-maintenance')).to_be_enabled()
        page.goto(FRONT, wait_until='networkidle'); page.screenshot(path=str(RUNTIME / 'live-desktop.png'), full_page=True)
        page.set_viewport_size({'width':390, 'height':844}); page.screenshot(path=str(RUNTIME / 'live-mobile.png'), full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors
        browser.close()
    print('PASS: real browser login -> my vehicle -> part -> cart -> checkout -> order detail; maintenance display; desktop/mobile.')
    print(f'Test account: {email} / {PASSWORD}')
    print(f'Test vehicle: {vehicle_id}; shipped order: {order_id}; screenshots in frontend/.runtime/')


if __name__ == '__main__':
    main()
