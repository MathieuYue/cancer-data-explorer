"""Database connection pool"""
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool

from .config import settings

_pool: ThreadedConnectionPool | None = None

def get_pool() -> ThreadedConnectionPool:
    """Create the pool on first use"""
    global _pool
    if _pool is None:
        _pool = ThreadedConnectionPool(
            minconn=1,
            maxconn=10,
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            dbname=settings.DB_NAME,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            sslmode=settings.DB_SSLMODE,
            connect_timeout=5,
        )
    return _pool

def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.closeall()
        _pool = None

def query(sql: str, params: dict | tuple | None = None) -> list[dict]:
    """
        Run a SELECT and return rows as a list of dicts (FastAPI turns that into JSON).
        Always pass user input through `params`
    """
    pool = get_pool()
    conn = pool.getconn()

    try:
        with conn: 
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, params)
                return cur.fetchall() if cur.description else []
    finally:
        pool.putconn(conn)