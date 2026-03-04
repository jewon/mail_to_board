import argparse
import logging
import time

import schedule

import config
from mail_reader import fetch_unseen_emails, mark_as_seen
from task_extractor import extract_tasks
from notion_writer import add_task

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def run_pipeline(since=None):
    """메일 → 할 일 추출 → Notion 등록 파이프라인을 실행한다."""
    logger.info("=== 파이프라인 시작 ===")

    # 1. 메일 읽기
    emails = fetch_unseen_emails(since=since)
    if not emails:
        logger.info("처리할 메일 없음. 종료.")
        return

    processed_uids = []
    total_tasks = 0

    for email_data in emails:
        # 2. 할 일 추출
        tasks = extract_tasks(email_data)

        # 3. Notion 등록
        for task in tasks:
            try:
                add_task(task)
                total_tasks += 1
            except Exception:
                logger.exception("Notion 등록 실패: %s", task.get("title"))

        processed_uids.append(email_data["uid"])

    # 4. 처리 완료 메일 읽음 표시
    mark_as_seen(processed_uids)

    logger.info("=== 파이프라인 완료: 메일 %d건, 할 일 %d건 ===", len(emails), total_tasks)


def main():
    parser = argparse.ArgumentParser(description="메일 → Notion 할 일 파이프라인")
    parser.add_argument("--once", action="store_true", help="1회만 실행")
    parser.add_argument(
        "--interval",
        type=int,
        default=config.SCHEDULE_INTERVAL_MINUTES,
        help="스케줄 간격(분)",
    )
    parser.add_argument(
        "--since",
        metavar="YYYY-MM-DD",
        help="해당 날짜 이후 메일을 가져온다 (UNSEEN 대신 날짜 기준 검색)",
    )
    parser.add_argument(
        "--create-db",
        metavar="PAGE_ID",
        help="Notion 데이터베이스 생성 (부모 페이지 ID 필요)",
    )
    args = parser.parse_args()

    if args.create_db:
        from notion_writer import create_database
        db_id = create_database(args.create_db)
        print(f"데이터베이스 생성 완료! .env에 추가하세요:\nNOTION_DATABASE_ID={db_id}")
        return

    if args.once:
        run_pipeline(since=args.since)
        return

    logger.info("스케줄러 시작: %d분 간격", args.interval)
    schedule.every(args.interval).minutes.do(run_pipeline, since=args.since)
    run_pipeline(since=args.since)  # 즉시 1회 실행

    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == "__main__":
    main()
