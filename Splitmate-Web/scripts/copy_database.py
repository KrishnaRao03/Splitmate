"""Copy every Splitmate table from one PostgreSQL database to another.

Used to move the data off an expiring Render database onto a new one (for example Neon):

    python scripts/copy_database.py --from "<old database URL>" --to "<new database URL>"

The new database must be empty; the app's tables are created there first.
"""
import argparse
import os
import sys
from pathlib import Path

from sqlalchemy import MetaData, create_engine, func, select, text

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def postgres_url(url):
    if url.startswith('postgres://'):
        url = url.replace('postgres://', 'postgresql://', 1)
    if not url.startswith('postgresql://'):
        raise SystemExit(f'Not a PostgreSQL URL: {url.split(":", 1)[0]}://...')
    return url


def reset_sequence(connection, table):
    if 'id' not in table.columns:
        return
    quoted = connection.dialect.identifier_preparer.quote(table.name)
    connection.execute(text(f"""
        SELECT setval(
            pg_get_serial_sequence('{quoted}', 'id'),
            COALESCE((SELECT MAX(id) FROM {quoted}), 1),
            (SELECT MAX(id) IS NOT NULL FROM {quoted})
        )
        WHERE pg_get_serial_sequence('{quoted}', 'id') IS NOT NULL
    """))


def main():
    parser = argparse.ArgumentParser(description='Copy Splitmate data between PostgreSQL databases.')
    parser.add_argument('--from', dest='source', required=True, help='URL of the database to copy from.')
    parser.add_argument('--to', dest='target', required=True, help='URL of the empty database to copy into.')
    args = parser.parse_args()
    source_url = postgres_url(args.source)
    target_url = postgres_url(args.target)

    # Let the app create its tables (and run its schema fixes) in the new database.
    os.environ['DATABASE_URL'] = target_url
    from app import create_app, db

    app = create_app()
    with app.app_context():
        db.engine.dispose()

    source_engine = create_engine(source_url)
    target_engine = create_engine(target_url)
    source_meta = MetaData()
    target_meta = MetaData()
    source_meta.reflect(source_engine)
    target_meta.reflect(target_engine)

    with source_engine.connect() as source, target_engine.begin() as target:
        for table in target_meta.sorted_tables:
            if table.name == 'alembic_version':
                continue
            if target.execute(select(func.count()).select_from(table)).scalar_one():
                raise SystemExit(f'The new database already has rows in "{table.name}". Nothing was copied.')

        for table in target_meta.sorted_tables:
            if table.name not in source_meta.tables or table.name == 'alembic_version':
                continue
            source_table = source_meta.tables[table.name]
            columns = [c.name for c in table.columns if c.name in source_table.columns]
            rows = [dict(row._mapping) for row in source.execute(select(*(source_table.c[c] for c in columns)))]
            if rows:
                target.execute(table.insert(), rows)
            reset_sequence(target, table)
            print(f'{table.name}: copied {len(rows)} rows')

    print('Done. All rows were copied in one transaction.')


if __name__ == '__main__':
    main()
