"""Copy a stopped SmartHire SQLite database into a new, empty PostgreSQL database."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from app.database import create_connection, create_tables
from app.postgres import table_info

TABLES = (
    'users', 'candidates', 'job_descriptions', 'questions', 'applications',
    'assessments', 'assessment_answers', 'interviews', 'anti_cheat_events',
    'audit_logs', 'application_resumes', 'notification_outbox',
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sqlite_file', type=Path)
    args = parser.parse_args()
    if not os.getenv('DATABASE_URL', '').startswith(('postgresql://', 'postgres://')):
        raise SystemExit('Set DATABASE_URL to the empty destination PostgreSQL database first.')
    if not args.sqlite_file.is_file():
        raise SystemExit('Source SQLite database does not exist.')
    create_tables()
    with closing(sqlite3.connect(args.sqlite_file.resolve().as_uri() + '?mode=ro', uri=True)) as source:
        source.row_factory = sqlite3.Row
        if source.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise SystemExit('Source integrity check failed.')
        with closing(create_connection()) as target, target:
            for table in TABLES:
                if target.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone():
                    raise SystemExit(f'Target table {table} is not empty; nothing copied.')
            for table in TABLES:
                source_columns = [r['name'] for r in source.execute(f'PRAGMA table_info({table})')]
                if not source_columns:
                    if table in ('application_resumes', 'notification_outbox'):
                        continue
                    raise SystemExit(f'Unsupported source schema; missing {table}.')
                allowed = {r['name'] for r in table_info(target, table)}
                if not set(source_columns) <= allowed:
                    raise SystemExit(f'Unsupported source columns in {table}.')
                cols = ', '.join('"'+c+'"' for c in source_columns)
                marks = ', '.join('?' for _ in source_columns)
                count = 0
                for row in source.execute(f'SELECT {cols} FROM {table}'):
                    values = list(row)
                    # Do not send historical queued mail after a data migration.
                    if table == 'notification_outbox' and 'status' in source_columns:
                        index = source_columns.index('status')
                        if values[index] == 'PENDING':
                            values[index] = 'CANCELLED'
                    target.execute(f'INSERT INTO {table} ({cols}) VALUES ({marks})', tuple(values))
                    count += 1
                print(f'{table}: {count} rows copied')
    print('Migration complete. Verify the destination before switching the application.')


if __name__ == '__main__':
    main()
