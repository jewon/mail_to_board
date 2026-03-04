# Mail to Notion

이메일을 읽어 할 일을 자동 추출하고 Notion 데이터베이스에 등록하는 파이프라인.

## 동작 흐름

1. IMAP으로 메일 수신
2. Claude API로 메일 본문에서 할 일 추출
3. Notion API로 데이터베이스에 할 일 등록
4. 처리된 메일을 읽음 표시

## 설치

```bash
pip install -r requirements.txt
```

## 환경 변수 설정

`.env.example`을 복사하여 `.env` 파일을 생성하고 값을 채운다.

```bash
cp .env.example .env
```

### IMAP 설정

| 변수 | 필수 | 설명 | 기본값 |
|------|------|------|--------|
| `IMAP_SERVER` | O | IMAP 서버 주소 | - |
| `IMAP_PORT` | | IMAP 포트 | `993` |
| `IMAP_USER` | O | 이메일 계정 | - |
| `IMAP_AUTH_METHOD` | | 인증 방식 (`basic` 또는 `oauth2`) | `basic` |
| `IMAP_PASSWORD` | | basic 인증 시 비밀번호 | - |

### OAuth2 설정 (IMAP_AUTH_METHOD=oauth2 시)

| 변수 | 설명 | 기본값 |
|------|------|--------|
| `IMAP_OAUTH2_CLIENT_ID` | OAuth2 클라이언트 ID | - |
| `IMAP_OAUTH2_CLIENT_SECRET` | OAuth2 클라이언트 시크릿 | - |
| `IMAP_OAUTH2_TENANT_ID` | Azure AD 테넌트 ID | `common` |
| `IMAP_OAUTH2_TOKEN_FILE` | 토큰 저장 파일 경로 | `oauth2_token.json` |

### API 키

| 변수 | 필수 | 설명 |
|------|------|------|
| `ANTHROPIC_API_KEY` | O | Anthropic API 키 |
| `NOTION_API_KEY` | O | Notion Integration 토큰 |
| `NOTION_DATABASE_ID` | | Notion 데이터베이스 ID (`--create-db`로 생성 가능) |

### 스케줄

| 변수 | 설명 | 기본값 |
|------|------|--------|
| `SCHEDULE_INTERVAL_MINUTES` | 자동 실행 간격(분) | `30` |

## 사용법

### Notion 데이터베이스 생성

처음 사용 시 Notion에 데이터베이스를 생성한다.

```bash
python main.py --create-db <부모_페이지_ID>
```

출력된 `NOTION_DATABASE_ID` 값을 `.env`에 추가한다.

### 1회 실행

```bash
# 읽지 않은(UNSEEN) 메일 처리
python main.py --once

# 특정 날짜 이후 메일 처리 (해당 날짜 포함)
python main.py --once --since 2026-03-04
```

### 스케줄러 실행

```bash
# 기본 간격(30분)으로 반복 실행
python main.py

# 10분 간격으로 반복 실행
python main.py --interval 10

# 날짜 기준 + 스케줄러
python main.py --since 2026-03-01 --interval 15
```

### CLI 옵션 정리

| 옵션 | 설명 |
|------|------|
| `--once` | 1회만 실행하고 종료 |
| `--interval N` | 스케줄 간격을 N분으로 설정 (기본: 30) |
| `--since YYYY-MM-DD` | 해당 날짜 이후 메일 대상 (미지정 시 UNSEEN 기준) |
| `--create-db PAGE_ID` | Notion 데이터베이스 생성 |

## 사용자 규칙 설정

`rules.txt` 파일에 자신의 역할이나 할 일 판단 기준을 자유롭게 작성할 수 있다. `#`으로 시작하는 줄은 주석으로 무시된다.

```text
# 내 역할
나는 데이터팀 소속 백엔드 개발자이다.

# 무시할 메일
전체 공지 메일은 할 일이 아니다.
"배포 완료", "점검 안내" 같은 알림성 메일은 무시한다.
디자인, 마케팅 관련 업무는 내 할 일이 아니다.

# 판단 기준
나에게 직접 요청하거나 내 이름이 언급된 경우만 할 일로 추출한다.
```
