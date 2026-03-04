import base64
import imaplib
import email
from email.header import decode_header
from email.utils import parsedate_to_datetime
import logging

import config

logger = logging.getLogger(__name__)


def _decode_header_value(value):
    """이메일 헤더 값을 디코딩한다."""
    if value is None:
        return ""
    decoded_parts = decode_header(value)
    result = []
    for part, charset in decoded_parts:
        if isinstance(part, bytes):
            result.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            result.append(part)
    return "".join(result)


def _get_body(msg):
    """이메일 본문을 텍스트로 추출한다."""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                charset = part.get_content_charset() or "utf-8"
                return part.get_payload(decode=True).decode(charset, errors="replace")
            if content_type == "text/html":
                charset = part.get_content_charset() or "utf-8"
                return part.get_payload(decode=True).decode(charset, errors="replace")
    else:
        charset = msg.get_content_charset() or "utf-8"
        return msg.get_payload(decode=True).decode(charset, errors="replace")
    return ""


def _build_oauth2_string(user, access_token):
    """XOAUTH2 인증 문자열을 생성한다."""
    auth_string = f"user={user}\x01auth=Bearer {access_token}\x01\x01"
    return base64.b64encode(auth_string.encode()).decode()


def _connect():
    """IMAP 서버에 접속하고 인증한다."""
    logger.info("IMAP 서버 접속 중: %s:%s (auth=%s)",
                config.IMAP_SERVER, config.IMAP_PORT, config.IMAP_AUTH_METHOD)
    mail = imaplib.IMAP4_SSL(config.IMAP_SERVER, config.IMAP_PORT)

    if config.IMAP_AUTH_METHOD == "oauth2":
        from oauth2_helper import get_access_token
        access_token = get_access_token()
        auth_string = _build_oauth2_string(config.IMAP_USER, access_token)
        mail.authenticate("XOAUTH2", lambda x: auth_string.encode())
    else:
        # KT Biz Office 등 AUTH=PLAIN만 지원하는 서버 대응
        mail.authenticate("PLAIN", lambda x: f"\x00{config.IMAP_USER}\x00{config.IMAP_PASSWORD}".encode())

    return mail


def fetch_unseen_emails(since=None):
    """IMAP 서버에서 읽지 않은 메일을 가져온다.

    Args:
        since: 해당 날짜 이후 메일만 가져온다 (YYYY-MM-DD 문자열).
               지정 시 UNSEEN 조건 없이 해당 날짜 포함 이후 메일 전체를 가져온다.

    Returns:
        list[dict]: 메일 정보 딕셔너리 리스트
            - subject: 제목
            - from: 발신자
            - date: 날짜 문자열
            - body: 본문
            - uid: 메일 UID
    """
    mail = _connect()
    mail.select("INBOX")

    if since:
        from datetime import datetime
        since_date = datetime.strptime(since, "%Y-%m-%d")
        imap_date = since_date.strftime("%d-%b-%Y")
        criteria = f'(SINCE {imap_date})'
        logger.info("SINCE %s 조건으로 메일 검색", since)
    else:
        criteria = "(UNSEEN)"

    status, data = mail.uid("search", None, criteria)
    if status != "OK" or not data[0]:
        logger.info("조건에 맞는 메일 없음")
        mail.logout()
        return []

    uids = data[0].split()
    logger.info("조건에 맞는 메일 %d건 발견", len(uids))

    emails = []
    for uid in uids:
        status, msg_data = mail.uid("fetch", uid, "(RFC822)")
        if status != "OK":
            continue
        raw = msg_data[0][1]
        msg = email.message_from_bytes(raw)

        date_str = msg.get("Date", "")
        try:
            date_parsed = parsedate_to_datetime(date_str).strftime("%Y-%m-%d")
        except Exception:
            date_parsed = date_str

        emails.append({
            "subject": _decode_header_value(msg.get("Subject")),
            "from": _decode_header_value(msg.get("From")),
            "date": date_parsed,
            "body": _get_body(msg),
            "uid": uid.decode(),
        })

    mail.logout()
    return emails


def mark_as_seen(uids):
    """메일을 읽음 처리한다."""
    if not uids:
        return
    mail = _connect()
    mail.select("INBOX")
    for uid in uids:
        mail.uid("store", uid.encode() if isinstance(uid, str) else uid, "+FLAGS", "\\Seen")
    mail.logout()
    logger.info("%d건 메일 읽음 처리 완료", len(uids))
