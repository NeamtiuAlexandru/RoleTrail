import psycopg
import pytest
from applications.service import shortlist, transition
from applications.models import Status


def test_application(conn):
    app = shortlist(conn, 1)
    assert app["status"] == "SHORTLISTED"
    assert shortlist(conn, 1)["id"] == app["id"]
    with pytest.raises(psycopg.errors.UniqueViolation):
        shortlist(conn, 2)
    with pytest.raises(ValueError):
        transition(conn, 1, Status.CV_GENERATED)
    with pytest.raises(psycopg.errors.RaiseException), conn.transaction():
        conn.execute("UPDATE applications SET status='APPLIED'")
