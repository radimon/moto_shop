"""Start the isolated local integration environment without changing backend code.

Run using frontend/.runtime/venv/Scripts/python.exe frontend/tools/start_local.py
Requires the official MariaDB 11.4.14 Windows ZIP unpacked in frontend/.runtime/.
"""
import json
import os
import secrets
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / 'frontend' / '.runtime'
BIN = RUNTIME / 'mariadb-11.4.14-winx64' / 'bin'
DATA = RUNTIME / 'data'
DATABASE = 'moto_shop_local_test'
PYTHON = RUNTIME / 'venv' / 'Scripts' / 'python.exe'
CREATION_FLAGS = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0


def listening(port):
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex(('127.0.0.1', port)) == 0


def launch(command, log_name, env=None, cwd=ROOT):
    with (RUNTIME / log_name).open('ab', buffering=0) as log:
        proc = subprocess.Popen([str(x) for x in command], cwd=cwd, env=env,
                                stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                creationflags=CREATION_FLAGS)
    return proc


def wait_for(check, label, process=None):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process and process.poll() is not None:
            raise RuntimeError(f'{label} exited; inspect frontend/.runtime/ logs')
        try:
            if check(): return
        except (OSError, pymysql.Error):
            pass
        time.sleep(0.25)
    raise RuntimeError(f'{label} did not become ready; inspect frontend/.runtime/ logs')


def main():
    RUNTIME.mkdir(exist_ok=True)
    config_file = RUNTIME / 'local-settings.json'
    if config_file.exists():
        config = json.loads(config_file.read_text(encoding='utf-8'))
    else:
        config = dict(root_password=secrets.token_urlsafe(32), app_password=secrets.token_urlsafe(32), jwt_secret=secrets.token_urlsafe(48))
        config_file.write_text(json.dumps(config), encoding='utf-8')
    assert BIN.is_dir(), 'Unpack the official MariaDB ZIP under frontend/.runtime/ first'
    processes = {}
    if not DATA.exists():
        print('Initializing isolated MariaDB data directory...', flush=True)
        with (RUNTIME / 'database-init.log').open('wb') as log:
            result = subprocess.run([str(BIN / 'mariadb-install-db.exe'), f'--datadir={DATA}',
                                     f'--password={config["root_password"]}', '--port=3307'],
                                    cwd=BIN.parent, stdout=log, stderr=log, creationflags=CREATION_FLAGS)
        if result.returncode: raise RuntimeError('Database initialization failed; inspect .runtime/database-init.log')
    if not listening(3307):
        proc = launch([BIN / 'mariadbd.exe', f'--defaults-file={DATA / "my.ini"}',
                       '--bind-address=127.0.0.1', '--port=3307', '--console'], 'database.log')
        processes['database'] = proc.pid
        wait_for(lambda: listening(3307), 'MariaDB', proc)
    conn = pymysql.connect(host='127.0.0.1', port=3307, user='root', password=config['root_password'],
                           charset='utf8mb4', autocommit=True, client_flag=CLIENT.MULTI_STATEMENTS)
    with conn.cursor() as cur:
        cur.execute(f'CREATE DATABASE IF NOT EXISTS {DATABASE} CHARACTER SET utf8mb4')
        cur.execute(f'USE {DATABASE}')
        cur.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s', (DATABASE,))
        if cur.fetchone()[0] == 0:
            for filename in ('schema.sql', 'seed.sql'):
                print(f'Importing {filename}...', flush=True)
                cur.execute((ROOT / 'database' / filename).read_text(encoding='utf-8'))
                while cur.nextset(): pass
        for host in ('localhost', '127.0.0.1'):
            cur.execute('CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s', ('moto_local', host, config['app_password']))
            cur.execute(f'GRANT ALL PRIVILEGES ON {DATABASE}.* TO %s@%s', ('moto_local', host))
    conn.close()
    if not listening(8000):
        env = {**os.environ, 'DB_HOST': '127.0.0.1', 'DB_PORT': '3307', 'DB_NAME': DATABASE,
               'DB_USER': 'moto_local', 'DB_PASSWORD': config['app_password'], 'JWT_SECRET': config['jwt_secret'],
               'SMTP_USER': '', 'SMTP_PASSWORD': '', 'PYTHONIOENCODING': 'utf-8'}
        proc = launch([PYTHON, '-m', 'uvicorn', 'main:app', '--host', '127.0.0.1', '--port', '8000'],
                      'backend.log', env=env, cwd=ROOT / 'backend')
        processes['backend'] = proc.pid
        wait_for(lambda: listening(8000), 'FastAPI', proc)
    with urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=5) as response:
        health = json.load(response)
    assert health.get('database') == 'connected', health
    if not listening(5500):
        proc = launch([PYTHON, '-m', 'http.server', '5500', '--bind', '127.0.0.1', '--directory', ROOT / 'frontend'], 'frontend.log')
        processes['frontend'] = proc.pid
        wait_for(lambda: listening(5500), 'Frontend', proc)
    pid_file = RUNTIME / 'processes.json'
    previous = json.loads(pid_file.read_text()) if pid_file.exists() else {}
    pid_file.write_text(json.dumps({**previous, **processes}), encoding='utf-8')
    print(json.dumps(health, ensure_ascii=False))
    print('Frontend: http://127.0.0.1:5500')
    print('API docs: http://127.0.0.1:8000/docs')
    print('Database: 127.0.0.1:3307 / moto_shop_local_test')
    print('Development verification codes: frontend/.runtime/backend.log')


if __name__ == '__main__':
    main()
