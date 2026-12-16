"""Run from a development shell with the bundled demo files."""
from pathlib import Path
import os, sys, tempfile, io, csv, re, zipfile, hashlib
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
if os.getenv('HUB_ENV') == 'production':
    raise SystemExit('请使用独立开发环境')
tmp = tempfile.TemporaryDirectory()
os.environ['HUB_INSTANCE'] = tmp.name
for key in ('SESSION_COOKIE_SECURE', 'REQUIRE_ACTIVATION', 'DATABASE_URL', 'UPLOAD_ROOT', 'TRASH_ROOT', 'TMP_ROOT', 'HUB_ENV'):
    os.environ.pop(key, None)
from app import create_app
app = create_app()
result = app.test_cli_runner().invoke(args=['seed-demo'])
assert not result.exception, result.exception
c = app.test_client()

def get(url):
    r = c.get(url)
    assert r.status_code == 200, (url, r.status_code)
    return r

def post(url, ref, **kw):
    csrf = re.search('name="csrf_token"[^>]*value="([^"]+)"', get(ref).text)
    assert csrf, ref
    r = c.post(url, data=dict(kw, csrf_token=csrf[1]))
    assert r.status_code == 302, (url, r.status_code)

def login(user, pwd):
    global c
    c = app.test_client()
    post('/login', '/login', username=user, password=pwd)

def upload():
    login('202301003', 'Student@2026')
    url = '/student/assignments/1'
    post(url + '/submit', url, files=[(io.BytesIO(data), name) for name, data in docs.items()])
    assert '提交成功' in get(url).text

def collect(mode):
    z = zipfile.ZipFile(io.BytesIO(get(base + '/download?mode=' + mode).data))
    rows = list(csv.DictReader(io.StringIO(z.read('manifest.csv').decode('utf-8-sig'))))
    for r in rows:
        file = next((n for n in z.namelist() if n.endswith('/' + r['最终文件名'])))
        assert hashlib.sha256(z.read(file)).hexdigest() == r['SHA-256']
    print(mode, len(rows), [(r['学号'], r['版本']) for r in rows])
    return rows
docs = {f.name: f.read_bytes() for f in (root / 'demo_files').glob('示例*')}
assert len(docs) == 2
base = '/teacher/assignments/1'
upload()
login('t001', 'Teacher@2026')
assert len(collect('all')) == 3
url = re.search('action="([^"]+/received/[^"]+)"', get(base).text)[1]
post(url, base)
assert c.get(base + '/download?mode=new').status_code == 302
upload()
login('t001', 'Teacher@2026')
rows = collect('new')
assert len(rows) == 2 and all((r['学号'] == '202301003' and r['版本'] == 'v2' for r in rows))
for name in ['export', 'missing']:
    assert get(base + '/' + name + '.xlsx').data.startswith(b'PK')
print('CSRF enabled, verified all hashes and both XLSX responses')
with app.app_context():
    from app.extensions import db
    db.engine.dispose()
tmp.cleanup()
