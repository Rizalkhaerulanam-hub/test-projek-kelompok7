"""Setiap tes integrasi memakai skema unik di database PostgreSQL pengujian."""
import os
import uuid

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo


def database_uji(test):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        test.skipTest("Atur TEST_DATABASE_URL untuk uji integrasi PostgreSQL.")
    skema = "uji_" + uuid.uuid4().hex
    with psycopg.connect(url) as con:
        con.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(skema)))

    def bersihkan():
        with psycopg.connect(url) as con:
            con.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(skema)))

    test.addCleanup(bersihkan)
    return make_conninfo(url, options="-c search_path=" + skema)
