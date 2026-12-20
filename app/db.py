import os, time
import psycopg2, psycopg2.extras

def _connect():
    for _ in range(40):
        try:
            return psycopg2.connect(os.environ["DATABASE_URL"])
        except psycopg2.OperationalError:
            time.sleep(1.5)
    raise RuntimeError("Postgres not reachable")

def q(sql, args=None, fetch=False):
    c = _connect()
    try:
        with c, c.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, args)
            if fetch:
                return cur.fetchall()
    finally:
        c.close()

def init():
    q("""CREATE TABLE IF NOT EXISTS tasks(
        id SERIAL PRIMARY KEY, prompt TEXT NOT NULL,
        status TEXT DEFAULT 'queued', result TEXT, trace TEXT DEFAULT '',
        created TIMESTAMPTZ DEFAULT now())""")
    q("""CREATE TABLE IF NOT EXISTS escalations(
        id SERIAL PRIMARY KEY, task_id INT, reason TEXT, guidance TEXT,
        status TEXT DEFAULT 'pending', created TIMESTAMPTZ DEFAULT now())""")
