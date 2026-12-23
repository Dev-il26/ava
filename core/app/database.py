import os
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


@contextmanager
def session(business: str, readonly=False):
    # One transaction and one bounded-lifetime connection per operation.
    with psycopg.connect(
        host=os.getenv("AVA_DB_HOST", "db"),
        port=int(os.getenv("AVA_DB_PORT", "5432")),
        user="ava_runtime",
        dbname="ava_core",
        password=os.environ["AVA_DB_PASSWORD"],
        connect_timeout=3,
        row_factory=dict_row,
        application_name="ava-api",
        options="-c statement_timeout=5000 -c lock_timeout=3000 -c timezone=UTC",
    ) as conn:
        if readonly:
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        conn.execute("SELECT set_config('ava.business',%s,true)", (business,))
        yield conn
