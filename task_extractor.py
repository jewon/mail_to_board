import json
import logging
import os

import anthropic

import config

logger = logging.getLogger(__name__)

client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

RULES_FILE = os.path.join(os.path.dirname(__file__), "rules.txt")

BASE_SYSTEM_PROMPT = """\
당신은 업무 메일에서 할 일(Task)을 추출하는 어시스턴트입니다.
메일 내용을 분석하여 할 일 목록을 JSON 배열로 반환하세요.

규칙:
- 할 일이 없으면 빈 배열 []을 반환
- 각 할 일은 다음 필드를 포함:
  - title: 할 일 제목 (간결하게)
  - due_date: 마감일 (YYYY-MM-DD 형식, 없으면 null)
  - priority: "높음", "중간", "낮음" 중 하나
  - description: 상세 내용
- 반드시 JSON 배열만 반환 (마크다운 코드블록 없이)
"""


def _load_user_rules():
    """rules.txt에서 사용자 규칙을 읽어온다."""
    if not os.path.exists(RULES_FILE):
        return ""
    with open(RULES_FILE, encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    return "\n".join(lines)


def _build_system_prompt():
    """시스템 프롬프트를 생성한다. 사용자 규칙이 있으면 포함한다."""
    user_rules = _load_user_rules()
    if not user_rules:
        return BASE_SYSTEM_PROMPT
    return BASE_SYSTEM_PROMPT + f"\n사용자 지정 규칙 (반드시 따를 것):\n{user_rules}\n"


def extract_tasks(email_data):
    """메일에서 할 일을 추출한다.

    Args:
        email_data: dict with keys subject, from, date, body

    Returns:
        list[dict]: 추출된 할 일 목록. 각 항목에 from_email, original_subject 포함.
    """
    user_message = (
        f"발신자: {email_data['from']}\n"
        f"날짜: {email_data['date']}\n"
        f"제목: {email_data['subject']}\n"
        f"본문:\n{email_data['body'][:3000]}"
    )

    logger.info("Claude API 호출 - 메일: %s", email_data["subject"])

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=_build_system_prompt(),
        messages=[{"role": "user", "content": user_message}],
    )

    raw = response.content[0].text.strip()
    try:
        tasks = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("JSON 파싱 실패: %s", raw[:200])
        return []

    if not isinstance(tasks, list):
        return []

    for task in tasks:
        task["from_email"] = email_data["from"]
        task["original_subject"] = email_data["subject"]

    logger.info("%d건 할 일 추출됨", len(tasks))
    return tasks
