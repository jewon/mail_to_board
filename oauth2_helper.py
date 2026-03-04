"""OAuth2 토큰 획득 및 갱신 헬퍼.

Microsoft 365 / Exchange Online 기반 IMAP OAuth2 인증을 지원한다.
최초 실행 시 브라우저로 인증 → 토큰을 파일에 저장 → 이후 자동 갱신.
"""

import json
import logging
import time
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlencode, urlparse, parse_qs

import requests

import config

logger = logging.getLogger(__name__)

AUTHORITY = f"https://login.microsoftonline.com/{config.IMAP_OAUTH2_TENANT_ID}"
TOKEN_URL = f"{AUTHORITY}/oauth2/v2.0/token"
AUTH_URL = f"{AUTHORITY}/oauth2/v2.0/authorize"
SCOPES = "https://outlook.office365.com/IMAP.AccessAsUser.All offline_access"
REDIRECT_URI = "http://localhost:5000/callback"


def _save_token(token_data):
    token_data["obtained_at"] = int(time.time())
    with open(config.IMAP_OAUTH2_TOKEN_FILE, "w") as f:
        json.dump(token_data, f, indent=2)
    logger.info("토큰 저장 완료: %s", config.IMAP_OAUTH2_TOKEN_FILE)


def _load_token():
    try:
        with open(config.IMAP_OAUTH2_TOKEN_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def _token_expired(token_data):
    obtained_at = token_data.get("obtained_at", 0)
    expires_in = token_data.get("expires_in", 3600)
    return time.time() > obtained_at + expires_in - 60


def _refresh_token(token_data):
    logger.info("토큰 갱신 중...")
    resp = requests.post(TOKEN_URL, data={
        "client_id": config.IMAP_OAUTH2_CLIENT_ID,
        "client_secret": config.IMAP_OAUTH2_CLIENT_SECRET,
        "grant_type": "refresh_token",
        "refresh_token": token_data["refresh_token"],
        "scope": SCOPES,
    })
    resp.raise_for_status()
    new_token = resp.json()
    _save_token(new_token)
    return new_token


def _authorize_interactive():
    """브라우저로 OAuth2 인증을 수행하고 토큰을 반환한다."""
    auth_code = None

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            nonlocal auth_code
            qs = parse_qs(urlparse(self.path).query)
            auth_code = qs.get("code", [None])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("인증 완료! 이 창을 닫아도 됩니다.".encode("utf-8"))

        def log_message(self, format, *args):
            pass  # 로그 억제

    params = urlencode({
        "client_id": config.IMAP_OAUTH2_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "response_mode": "query",
        "login_hint": config.IMAP_USER,
    })
    url = f"{AUTH_URL}?{params}"
    print(f"\n브라우저에서 인증을 진행하세요.\n자동으로 열리지 않으면 아래 URL을 직접 여세요:\n{url}\n")
    webbrowser.open(url)

    server = HTTPServer(("localhost", 5000), CallbackHandler)
    server.handle_request()  # 콜백 1회 대기

    if not auth_code:
        raise RuntimeError("인증 코드를 받지 못했습니다.")

    # code → token 교환
    resp = requests.post(TOKEN_URL, data={
        "client_id": config.IMAP_OAUTH2_CLIENT_ID,
        "client_secret": config.IMAP_OAUTH2_CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": auth_code,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
    })
    resp.raise_for_status()
    token_data = resp.json()
    _save_token(token_data)
    return token_data


def get_access_token():
    """유효한 access_token을 반환한다. 필요하면 갱신하거나 브라우저 인증을 시작한다."""
    token_data = _load_token()

    if token_data is None:
        logger.info("저장된 토큰 없음. 브라우저 인증 시작...")
        token_data = _authorize_interactive()
        return token_data["access_token"]

    if _token_expired(token_data):
        if "refresh_token" in token_data:
            token_data = _refresh_token(token_data)
        else:
            logger.info("refresh_token 없음. 재인증 필요...")
            token_data = _authorize_interactive()
        return token_data["access_token"]

    return token_data["access_token"]
