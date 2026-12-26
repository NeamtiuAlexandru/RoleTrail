from pathlib import Path

from db import get_connection


def migrate() -> None:
    sql = Path(__file__).with_name("migrations") / "001_applications_qa_bank.sql"
    with get_connection() as conn:
        conn.execute(sql.read_text(encoding="utf-8"))


if __name__ == "__main__":
    migrate()
