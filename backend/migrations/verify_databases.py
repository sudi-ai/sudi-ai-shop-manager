"""Compare SQLite and PostgreSQL snapshots/counts after production migration."""

import argparse
import hashlib
import json
from backend.database import create_database

TABLES=("users","products","product_assets","generation_tasks","generation_outputs","ai_call_logs","point_transactions","model_profiles")
def canonical(state): return hashlib.sha256(json.dumps(state,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def verify(source_url,target_url):
    source=create_database(source_url);target=create_database(target_url)
    source_counts={t:source.scalar(f"SELECT COUNT(*) count FROM {t}") for t in TABLES};target_counts={t:target.scalar(f"SELECT COUNT(*) count FROM {t}") for t in TABLES}
    source_hash=canonical(source.read());target_hash=canonical(target.read())
    return {"source":source_counts,"target":target_counts,"counts_match":source_counts==target_counts,"snapshot_match":source_hash==target_hash,"source_hash":source_hash,"target_hash":target_hash}
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("source");parser.add_argument("target");args=parser.parse_args();result=verify(args.source,args.target);print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(0 if result["counts_match"] and result["snapshot_match"] else 1)
