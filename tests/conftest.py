import os
import pytest
from config import ROOT


@pytest.fixture
def conn():
    if not os.getenv("TEST_DATABASE_URL"):
        pytest.skip("Set TEST_DATABASE_URL for pgvector integration")
    import psycopg
    from psycopg.rows import dict_row
    from pgvector.psycopg import register_vector
    with psycopg.connect(os.environ["TEST_DATABASE_URL"], row_factory=dict_row) as db:
        with db.transaction(force_rollback=True):
            register_vector(db)
            db.execute("CREATE SCHEMA pipeline_test")
            db.execute("SET LOCAL search_path TO pipeline_test, public")
            db.execute("CREATE TABLE jobs (id serial PRIMARY KEY, title text, company text, location text, raw_description text)")
            db.execute("INSERT INTO jobs(title,company,location) VALUES ('Dev','Co','Cluj'),('Dev','Co','Cluj')")
            sql = (ROOT / "migrations/001_applications_qa_bank.sql").read_text()
            db.execute(sql)
            db.execute(sql)
            yield db
