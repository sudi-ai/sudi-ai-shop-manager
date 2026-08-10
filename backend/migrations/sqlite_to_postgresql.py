"""Copy all commercial data from SQLite to an initialized PostgreSQL database."""

import argparse
import json
from backend.database import create_database

TABLES=("users","products","product_assets","model_profiles","generation_tasks","generation_outputs","ai_call_logs","point_transactions","ai_providers","app_metadata","auth_sessions","login_attempts","audit_logs")
JSON_COLUMNS={"products":{"analysis_data","legacy_data"},"product_assets":{"legacy_data"},"model_profiles":{"legacy_data"},"generation_tasks":{"result"},"generation_outputs":{"legacy_data"},"ai_call_logs":{"legacy_data"},"ai_providers":{"config_data"},"app_metadata":{"value"}}

def migrate(source_url,target_url):
    source=create_database(source_url);target=create_database(target_url)
    if source.dialect!="sqlite" or target.dialect!="postgresql": raise ValueError("source must be SQLite and target must be PostgreSQL")
    from psycopg.types.json import Jsonb
    copied={}
    with target.connection() as connection:
        connection.execute("SET CONSTRAINTS ALL DEFERRED")
        for table in reversed(TABLES): connection.execute(f"DELETE FROM {table}")
        for table in TABLES:
            rows=source.query(f"SELECT * FROM {table}")
            for row in rows:
                row.pop("created_seq",None)
                for column in JSON_COLUMNS.get(table,set()):
                    if column in row and not isinstance(row[column],(dict,list)): row[column]=Jsonb(json.loads(row[column]))
                columns=list(row);placeholders=",".join(["%s"]*len(columns))
                connection.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})",tuple(row[column] for column in columns))
            copied[table]=len(rows)
    return copied

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("source");parser.add_argument("target");parser.add_argument("--confirm",action="store_true");args=parser.parse_args()
    if not args.confirm: raise SystemExit("This replaces target table data. Re-run with --confirm.")
    print(json.dumps(migrate(args.source,args.target),ensure_ascii=False,indent=2))
