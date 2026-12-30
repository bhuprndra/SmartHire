"""Small DB-API compatibility layer for the existing parameterized SQL."""
import re


class Row(dict):
    def __getitem__(self, key):
        return tuple(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


def row_factory(cursor):
    names = [column.name for column in cursor.description] if cursor.description else []
    return lambda values: Row(zip(names, values))


def sql_for_postgres(sql):
    sql = re.sub(r'\b(a\.)?rowid\b', lambda m: (m.group(1) or '') + 'id', sql, flags=re.I)
    sql = re.sub(r'\bBLOB\b', 'BYTEA', sql, flags=re.I)
    sql = re.sub(r'\bCURRENT_TIMESTAMP\b', "(CURRENT_TIMESTAMP AT TIME ZONE 'UTC')::text", sql, flags=re.I)
    return sql.replace('?', '%s')


class Cursor:
    def __init__(self, cursor):
        self.raw = cursor

    def execute(self, sql, params=()):
        if sql.strip().upper() == 'BEGIN IMMEDIATE':
            # Serialize workflow mutations, including check-then-write transitions.
            self.raw.execute('SELECT pg_advisory_xact_lock(724631)')
        else:
            self.raw.execute(sql_for_postgres(sql), params)
        return self

    def fetchone(self):
        return self.raw.fetchone()

    def fetchall(self):
        return self.raw.fetchall()

    @property
    def rowcount(self):
        return self.raw.rowcount

    def __iter__(self):
        return iter(self.raw)


class Connection:
    is_postgres = True

    def __init__(self, url):
        import psycopg
        self.raw = psycopg.connect(url, row_factory=row_factory)

    def cursor(self):
        return Cursor(self.raw.cursor())

    def execute(self, sql, params=()):
        return self.cursor().execute(sql, params)

    def commit(self):
        self.raw.commit()

    def rollback(self):
        self.raw.rollback()

    def close(self):
        self.raw.close()

    def __enter__(self):
        self.execute('BEGIN IMMEDIATE')
        return self

    def __exit__(self, kind, value, traceback):
        if kind:
            self.rollback()
        else:
            self.commit()


def table_info(db, table):
    if not getattr(db, 'is_postgres', False):
        return db.execute(f'PRAGMA table_info({table})').fetchall()
    return db.execute('''
        SELECT c.column_name AS name,
               EXISTS (SELECT 1 FROM information_schema.key_column_usage k
                 JOIN information_schema.table_constraints t
                 ON t.constraint_name=k.constraint_name AND t.table_schema=k.table_schema
                 WHERE t.constraint_type='PRIMARY KEY' AND k.table_schema=c.table_schema
                 AND k.table_name=c.table_name AND k.column_name=c.column_name) AS pk
        FROM information_schema.columns c
        WHERE c.table_schema=current_schema() AND c.table_name=?
    ''', (table,)).fetchall()
