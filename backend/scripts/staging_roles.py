"""Provision least-privilege staging roles after migration, before API startup."""
import os
import re

import psycopg
from psycopg import sql

ROLE_GRANTS = {
    "nex_app": (
        'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "user", item TO nex_app',
        "GRANT SELECT ON TABLE lottery_draw, lottery_sync_status TO nex_app",
    ),
    "nex_sync": (
        "GRANT SELECT, INSERT ON TABLE lottery_draw TO nex_sync",
        "GRANT SELECT, INSERT, UPDATE ON TABLE lottery_sync_status TO nex_sync",
    ),
}


def configure(dsn: str, passwords: dict[str, str]) -> None:
    if any(not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", passwords[role]) for role in ROLE_GRANTS):
        raise ValueError("Use credenciais de staging aleatórias e seguras para URL")
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database(), current_user")
            if cur.fetchone() != ("nex_staging", "nex_owner"):
                raise ValueError("Este provisionador é exclusivo para o banco dedicado de staging")
            cur.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
            for role, grants in ROLE_GRANTS.items():
                cur.execute("SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=%s)", (role,))
                if not cur.fetchone()[0]:
                    cur.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(role)))
                cur.execute(sql.SQL("ALTER ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT PASSWORD {}").format(
                    sql.Identifier(role), sql.Literal(passwords[role])))
                cur.execute(sql.SQL("GRANT CONNECT ON DATABASE nex_staging TO {}").format(sql.Identifier(role)))
                cur.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(role)))
                for statement in grants:
                    cur.execute(statement)


if __name__ == "__main__":
    configure(os.environ["DATABASE_URL"], {
        "nex_app": os.environ["NEX_STAGING_APP_PASSWORD"],
        "nex_sync": os.environ["NEX_STAGING_SYNC_PASSWORD"],
    })
