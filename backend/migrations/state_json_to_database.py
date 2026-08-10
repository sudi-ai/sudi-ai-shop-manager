"""Import the legacy state.json into the configured database without deleting it."""

import argparse
import json
import shutil
from datetime import datetime

from backend.config import DATA, STATE_FILE
from backend.database import database, normalize_state


def migrate(source=STATE_FILE, target=database, create_backup=True, force=False):
    if not source.is_file():
        raise FileNotFoundError(f"迁移源不存在：{source}")
    state = normalize_state(json.loads(source.read_text(encoding="utf-8")))
    if getattr(target, "dialect", "") == "sqlite" and not target.is_empty() and not force:
        snapshot = target.read()
        return migration_stats(snapshot, skipped=True)
    backup = None
    if create_backup:
        backup_dir = DATA / "backups"
        backup_dir.mkdir(exist_ok=True)
        backup = backup_dir / f"state-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
        shutil.copy2(source, backup)
    target.write(state)
    stats = migration_stats(target.read(), skipped=False)
    stats["backup"] = str(backup) if backup else None
    return stats


def migration_stats(state, skipped=False):
    return {
        "products": len(state["products"]),
        "tasks": len(state["tasks"]),
        "generation_records": sum(len(task.get("outputs", [])) for task in state["tasks"]),
        "assets": sum(len(product.get("assets", [])) for product in state["products"]),
        "models": len(state["models"]),
        "usage": len(state["usage"]),
        "skipped": skipped,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate data/state.json to the configured database")
    parser.add_argument("--force", action="store_true", help="replace existing database content")
    args = parser.parse_args()
    print(json.dumps(migrate(force=args.force), ensure_ascii=False, indent=2))
