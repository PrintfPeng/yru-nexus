"""Preview server สำหรับ YRU Nexus (frontend อย่างเดียว ไม่ต้องติดตั้ง backend)

เสิร์ฟไฟล์จาก open-webui/build/ พร้อม mock API ขั้นต่ำที่หน้า login ต้องใช้
ใช้ดูตัวอย่าง branding/หน้า login เท่านั้น — login จริงยังทำไม่ได้ในโหมดนี้
"""
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = 8788
BUILD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'open-webui', 'build')

CONFIG = {
    'status': True,
    'name': 'YRU Nexus',
    'version': '0.10.2',
    'default_locale': 'th-TH',
    'oauth': {
        'providers': {'yru_passport': 'YRU Passport'},
        'auto_redirect': False,
    },
    'features': {
        'auth': True,
        'auth_trusted_header': False,
        'enable_ldap': False,
        'enable_api_key': True,
        'enable_signup': False,
        'enable_login_form': True,
        'enable_websocket': False,
    },
    'onboarding': False,
}

OAUTH_PREVIEW_PAGE = """<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<title>YRU Nexus — Preview Mode</title>
<style>
  body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #111827; color: #f9fafb;
         display: flex; align-items: center; justify-content: center; min-height: 100vh; margin: 0; }
  .card { background: #1f2937; border-radius: 1rem; padding: 2.5rem 3rem; max-width: 34rem;
          box-shadow: 0 10px 30px rgba(0,0,0,.4); }
  h1 { font-size: 1.25rem; margin: 0 0 1rem; }
  p { color: #d1d5db; line-height: 1.7; margin: .5rem 0; }
  code { background: #374151; padding: .15rem .45rem; border-radius: .35rem; font-size: .85em; }
  a { color: #93c5fd; }
</style>
</head>
<body>
<div class="card">
  <h1>🎓 โหมดพรีวิว — ยังไม่ได้เชื่อม YRU Passport จริง</h1>
  <p>ในระบบจริง ปุ่มนี้จะพาไปหน้า login ของมหาวิทยาลัยที่</p>
  <p><code>https://passport.yru.ac.th/oauth/authorize?client_id=…&redirect_uri=…/oauth/yru_passport/callback&response_type=code&scope=openid profile email&state=…</code></p>
  <p>เมื่อรัน backend พร้อมตั้งค่า <code>YRU_PASSPORT_CLIENT_ID</code> / <code>YRU_PASSPORT_CLIENT_SECRET</code> ใน <code>.env</code> แล้ว flow นี้จะทำงานอัตโนมัติ</p>
  <p><a href="/auth">← กลับไปหน้า login</a></p>
</div>
</body>
</html>"""


class PreviewHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BUILD_DIR, **kwargs)

    def log_message(self, fmt, *args):
        # ตัด log ที่ไม่จำเป็น (socket.io retry ยิงซ้ำตลอด)
        if '/ws/socket.io' in self.path:
            return
        super().log_message(fmt, *args)

    def _send_json(self, obj, status=200):
        body = json.dumps(obj).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html, status=200):
        body = html.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split('?', 1)[0]

        if path == '/api/config':
            return self._send_json(CONFIG)
        if path == '/api/version':
            return self._send_json({'version': CONFIG['version']})
        if path == '/api/v1/auths/':
            return self._send_json({'detail': 'Not authenticated'}, status=401)
        if path.startswith('/oauth/yru_passport/'):
            return self._send_html(OAUTH_PREVIEW_PAGE)
        if path.startswith('/ws/socket.io'):
            return self._send_json({'detail': 'preview mode: no socket'}, status=404)
        if path.startswith('/api/'):
            return self._send_json({'detail': 'preview mode: endpoint not mocked'}, status=404)

        # ไฟล์ static จาก build/ — ถ้าไม่พบไฟล์ ให้ fallback ไป index.html (SPA)
        if not os.path.isfile(self.translate_path(path)):
            self.path = '/index.html'
        return super().do_GET()

    def do_POST(self):
        path = self.path.split('?', 1)[0]
        if path == '/api/v1/auths/signin':
            return self._send_json(
                {'detail': 'โหมดพรีวิว: ต้องรัน backend จริงจึงจะ login ได้'}, status=400
            )
        return self._send_json({'detail': 'preview mode: endpoint not mocked'}, status=404)


if __name__ == '__main__':
    if not os.path.isdir(BUILD_DIR):
        raise SystemExit(f'ไม่พบโฟลเดอร์ build: {BUILD_DIR} — รัน `npm run build` ใน open-webui ก่อน')
    print(f'YRU Nexus preview: http://localhost:{PORT} (serving {os.path.abspath(BUILD_DIR)})')
    ThreadingHTTPServer(('127.0.0.1', PORT), PreviewHandler).serve_forever()
