import logging

import httpx
from notion_client import Client

import config

logger = logging.getLogger(__name__)

notion = Client(auth=config.NOTION_API_KEY)

NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_HEADERS = {
    "Authorization": f"Bearer {config.NOTION_API_KEY}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}

PRIORITY_COLORS = {
    "높음": "red",
    "중간": "yellow",
    "낮음": "green",
}


def create_database(parent_page_id):
    """Notion에 할 일 데이터베이스를 생성한다.

    Args:
        parent_page_id: 부모 페이지 ID

    Returns:
        str: 생성된 데이터베이스 ID
    """
    body = {
        "parent": {"type": "page_id", "page_id": parent_page_id},
        "title": [{"type": "text", "text": {"content": "메일 할 일 보드"}}],
        "properties": {
            "제목": {"type": "title", "title": {}},
            "상태": {
                "type": "select",
                "select": {
                    "options": [
                        {"name": "할 일", "color": "red"},
                        {"name": "진행중", "color": "yellow"},
                        {"name": "완료", "color": "green"},
                    ]
                },
            },
            "마감일": {"type": "date", "date": {}},
            "우선순위": {
                "type": "select",
                "select": {
                    "options": [
                        {"name": "높음", "color": "red"},
                        {"name": "중간", "color": "yellow"},
                        {"name": "낮음", "color": "green"},
                    ]
                },
            },
            "요청자": {"type": "rich_text", "rich_text": {}},
            "원본메일제목": {"type": "rich_text", "rich_text": {}},
        },
    }
    resp = httpx.post(f"{NOTION_API_BASE}/databases", headers=NOTION_HEADERS, json=body)
    resp.raise_for_status()
    db = resp.json()
    db_id = db["id"]
    created_props = list(db.get("properties", {}).keys())
    logger.info("데이터베이스 생성 완료: %s", db_id)
    logger.info("생성된 속성: %s", created_props)
    return db_id


def add_task(task):
    """Notion 데이터베이스에 할 일을 추가한다.

    Args:
        task: dict with keys title, due_date, priority, description,
              from_email, original_subject
    """
    properties = {
        "제목": {"title": [{"text": {"content": task["title"]}}]},
        "상태": {"select": {"name": "할 일"}},
        "우선순위": {"select": {"name": task.get("priority", "중간")}},
        "요청자": {
            "rich_text": [{"text": {"content": task.get("from_email", "")}}]
        },
        "원본메일제목": {
            "rich_text": [{"text": {"content": task.get("original_subject", "")}}]
        },
    }

    if task.get("due_date"):
        properties["마감일"] = {"date": {"start": task["due_date"]}}

    children = []
    if task.get("description"):
        children.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{"text": {"content": task["description"][:2000]}}]
            },
        })

    notion.pages.create(
        parent={"database_id": config.NOTION_DATABASE_ID},
        properties=properties,
        children=children,
    )
    logger.info("할 일 등록: %s", task["title"])
