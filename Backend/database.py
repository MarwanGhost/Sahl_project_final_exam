import threading
import time
from contextlib import contextmanager

import psycopg2
from psycopg2 import pool as pg_pool
from psycopg2.extras import RealDictCursor

from config import DATABASE_URL

# Opening a connection to a remote database (Neon) is slow, so the web server keeps a
# few connections open and reuses them instead of connecting again for every query.
POOL_MAX = 10
IDLE_PING_SECONDS = 20  # a connection idle for longer is tested before it is reused

_pool = None
_pool_lock = threading.Lock()
_last_used = {}  # id(connection) -> time it was last handed back


def _require_url():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not set. Add it to your .env file.")


def get_connection():
    """A separate, un-pooled connection. Used by the one-off scripts (init_db, seed_demo)."""
    _require_url()
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


def _get_pool():
    global _pool
    if _pool is None:
        with _pool_lock:
            if _pool is None:
                _require_url()
                _pool = pg_pool.ThreadedConnectionPool(
                    1,
                    POOL_MAX,
                    DATABASE_URL,
                    cursor_factory=RealDictCursor,
                    keepalives=1,
                    keepalives_idle=30,
                    keepalives_interval=10,
                    keepalives_count=3,
                )
    return _pool


def _forget(conn, pooled):
    _last_used.pop(id(conn), None)
    if pooled:
        _get_pool().putconn(conn, close=True)
    else:
        conn.close()


def _checkout():
    """Return (connection, pooled). Skips connections the server has closed."""
    for _ in range(3):
        try:
            conn = _get_pool().getconn()
        except pg_pool.PoolError:  # every pooled connection is busy: use a temporary one
            return get_connection(), False
        if conn.closed:
            _forget(conn, True)
            continue
        last = _last_used.get(id(conn))
        if last is not None and time.monotonic() - last > IDLE_PING_SECONDS:
            try:  # the database may have gone to sleep while the connection was idle
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                conn.rollback()
            except psycopg2.Error:
                _forget(conn, True)
                continue
        return conn, True
    return get_connection(), False


@contextmanager
def get_cursor(commit=False):
    """Borrow a connection + cursor; commit on success, roll back on error."""
    conn, pooled = _checkout()
    healthy = True
    try:
        with conn.cursor() as cur:
            yield cur
        if commit:
            conn.commit()
        else:
            conn.rollback()  # ends the read transaction so the connection is clean for reuse
    except Exception:
        healthy = False
        try:
            conn.rollback()
            healthy = not conn.closed
        except Exception:
            pass
        raise
    finally:
        if healthy:
            _last_used[id(conn)] = time.monotonic()
            if pooled:
                _get_pool().putconn(conn)
            else:
                conn.close()
        else:
            _forget(conn, pooled)


def _read(run):
    """Run a read-only query; if the server dropped the connection, try once more."""
    try:
        with get_cursor() as cur:
            return run(cur)
    except (psycopg2.OperationalError, psycopg2.InterfaceError):
        with get_cursor() as cur:
            return run(cur)


def _query(cur, query, params, fetch):
    cur.execute(query, params)
    return fetch(cur)


def fetch_all(query, params=None):
    return _read(lambda cur: _query(cur, query, params, lambda c: c.fetchall()))


def fetch_one(query, params=None, commit=False):
    if not commit:
        return _read(lambda cur: _query(cur, query, params, lambda c: c.fetchone()))
    with get_cursor(commit=True) as cur:
        cur.execute(query, params)
        return cur.fetchone()


def execute(query, params=None):
    with get_cursor(commit=True) as cur:
        cur.execute(query, params)
