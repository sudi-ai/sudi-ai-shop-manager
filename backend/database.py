"""Versioned database layer: SQLite for development, PostgreSQL reserved for production."""

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path

from .config import DATABASE_URL, DATA, OUTPUTS, STATE_FILE, UPLOADS


LEGACY_USER_ID = "local-owner"
SCHEMA_VERSION = 6


def default_state():
    return {"workspace": {"name": "杭州苏迪服饰有限公司", "plan": "内测版", "credits": 120}, "products": [], "models": [], "tasks": [], "usage": []}


def normalize_state(state):
    state = deepcopy(state)
    state.setdefault("workspace", default_state()["workspace"])
    for key in ("products", "models", "tasks", "usage"):
        state.setdefault(key, [])
    return state


class SQLiteDatabase:
    dialect = "sqlite"

    def __init__(self, path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self.initialize()

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        UPLOADS.mkdir(exist_ok=True); OUTPUTS.mkdir(exist_ok=True)
        with self.connection() as connection:
            connection.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_time TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT NOT NULL, email TEXT, phone TEXT, password_hash TEXT NOT NULL DEFAULT '', role TEXT NOT NULL DEFAULT 'owner', points INTEGER NOT NULL DEFAULT 0, created_time TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS products(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), name TEXT NOT NULL, color TEXT, fabric TEXT, analysis_data TEXT NOT NULL DEFAULT '{}', created_time TEXT NOT NULL, sku TEXT, legacy_data TEXT NOT NULL DEFAULT '{}');
            CREATE TABLE IF NOT EXISTS product_assets(id TEXT PRIMARY KEY, product_id TEXT REFERENCES products(id) ON DELETE CASCADE, type TEXT NOT NULL, file_path TEXT NOT NULL, created_time TEXT NOT NULL, name TEXT, url TEXT, legacy_data TEXT NOT NULL DEFAULT '{}');
            CREATE TABLE IF NOT EXISTS generation_tasks(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), product_id TEXT REFERENCES products(id), provider TEXT, model TEXT, prompt TEXT, status TEXT NOT NULL, result TEXT NOT NULL DEFAULT '{}', cost REAL NOT NULL DEFAULT 0, created_time TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS generation_outputs(id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES generation_tasks(id) ON DELETE CASCADE, file_path TEXT NOT NULL, url TEXT, name TEXT, approved INTEGER NOT NULL DEFAULT 0, legacy_data TEXT NOT NULL DEFAULT '{}');
            CREATE TABLE IF NOT EXISTS ai_providers(id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE, model TEXT, enabled INTEGER NOT NULL DEFAULT 0, config_data TEXT NOT NULL DEFAULT '{}', created_time TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS ai_call_logs(id TEXT PRIMARY KEY, task_id TEXT REFERENCES generation_tasks(id), user_id TEXT REFERENCES users(id), provider TEXT NOT NULL, model TEXT, duration REAL NOT NULL DEFAULT 0, success INTEGER NOT NULL DEFAULT 1, cost REAL NOT NULL DEFAULT 0, created_time TEXT NOT NULL, legacy_data TEXT NOT NULL DEFAULT '{}');
            CREATE TABLE IF NOT EXISTS point_transactions(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), amount INTEGER NOT NULL, type TEXT NOT NULL, description TEXT, created_time TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reference_analysis_templates(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), name TEXT NOT NULL, analysis_type TEXT NOT NULL, model TEXT, analysis_data TEXT NOT NULL DEFAULT '{}', is_default INTEGER NOT NULL DEFAULT 0, created_time TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS model_profiles(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), name TEXT NOT NULL, file_path TEXT NOT NULL, created_time TEXT NOT NULL, legacy_data TEXT NOT NULL DEFAULT '{}');
            CREATE TABLE IF NOT EXISTS app_metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS auth_sessions(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, token_hash TEXT NOT NULL UNIQUE, created_time TEXT NOT NULL, expires_time TEXT NOT NULL, last_seen_time TEXT NOT NULL, ip_address TEXT, user_agent TEXT, revoked INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS login_attempts(id INTEGER PRIMARY KEY AUTOINCREMENT, identity TEXT NOT NULL, ip_address TEXT NOT NULL, success INTEGER NOT NULL DEFAULT 0, created_time TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audit_logs(id TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id), action TEXT NOT NULL, resource_type TEXT, resource_id TEXT, ip_address TEXT, success INTEGER NOT NULL DEFAULT 1, detail TEXT, created_time TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_products_user ON products(user_id);
            CREATE INDEX IF NOT EXISTS idx_assets_product ON product_assets(product_id);
            CREATE INDEX IF NOT EXISTS idx_tasks_product ON generation_tasks(product_id);
            CREATE INDEX IF NOT EXISTS idx_ai_logs_task ON ai_call_logs(task_id);
            CREATE INDEX IF NOT EXISTS idx_points_user ON point_transactions(user_id);
            CREATE INDEX IF NOT EXISTS idx_reference_templates_user ON reference_analysis_templates(user_id,is_default);
            CREATE INDEX IF NOT EXISTS idx_sessions_token ON auth_sessions(token_hash);
            CREATE INDEX IF NOT EXISTS idx_sessions_user ON auth_sessions(user_id);
            CREATE INDEX IF NOT EXISTS idx_login_identity_time ON login_attempts(identity,created_time);
            CREATE INDEX IF NOT EXISTS idx_audit_user_time ON audit_logs(user_id,created_time);
            CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_nocase ON users(username COLLATE NOCASE);
            CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_nocase ON users(email COLLATE NOCASE) WHERE email IS NOT NULL AND email <> '';
            CREATE UNIQUE INDEX IF NOT EXISTS uq_users_phone ON users(phone) WHERE phone IS NOT NULL AND phone <> '';
            """)
            connection.execute("INSERT OR IGNORE INTO schema_migrations(version) VALUES (1)")
            columns={row[1] for row in connection.execute("PRAGMA table_info(ai_call_logs)")}
            if "user_id" not in columns: connection.execute("ALTER TABLE ai_call_logs ADD COLUMN user_id TEXT REFERENCES users(id)")
            connection.execute("UPDATE ai_call_logs SET user_id=? WHERE user_id IS NULL", (LEGACY_USER_ID,))
            connection.execute("UPDATE ai_call_logs SET cost=0 WHERE task_id IS NULL")
            connection.execute("INSERT OR IGNORE INTO schema_migrations(version) VALUES (?)", (SCHEMA_VERSION,))
            for name in ("aliyun", "seedream", "tencent", "nano_banana"):
                connection.execute("INSERT OR IGNORE INTO ai_providers(id,name,enabled) VALUES (?,?,?)", (name, name, int(name == "aliyun")))

    def is_empty(self):
        return self.scalar("SELECT COUNT(*) FROM products") == 0 and self.scalar("SELECT COUNT(*) FROM generation_tasks") == 0

    def scalar(self, sql, parameters=()):
        with self.connection() as connection:
            row = connection.execute(sql, parameters).fetchone()
            return row[0] if row else None

    def query(self, sql, parameters=()):
        with self.connection() as connection:
            return [dict(row) for row in connection.execute(sql, parameters).fetchall()]

    def execute(self, sql, parameters=()):
        with self.connection() as connection:
            cursor = connection.execute(sql, parameters)
            return cursor.rowcount

    def read(self, user_id=LEGACY_USER_ID):
        """Return the unchanged legacy /api/state shape from normalized tables."""
        with self._lock, self.connection() as connection:
            workspace_row = connection.execute("SELECT value FROM app_metadata WHERE key='workspace'").fetchone()
            user = connection.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
            workspace = json.loads(workspace_row[0]) if workspace_row and user_id == LEGACY_USER_ID else {"name": user["username"] if user else "用户工作区", "plan": "内测版", "credits": 0}
            if user:
                workspace["credits"] = user["points"]
            products = []
            for row in connection.execute("SELECT legacy_data FROM products WHERE user_id=? ORDER BY rowid DESC", (user_id,)):
                product = json.loads(row[0]); product["assets"] = []
                for asset in connection.execute("SELECT legacy_data FROM product_assets WHERE product_id=? ORDER BY rowid", (product["id"],)):
                    product["assets"].append(json.loads(asset[0]))
                products.append(product)
            models = [json.loads(row[0]) for row in connection.execute("SELECT legacy_data FROM model_profiles WHERE user_id=? ORDER BY rowid DESC", (user_id,))]
            tasks = []
            for row in connection.execute("SELECT result FROM generation_tasks WHERE user_id=? ORDER BY rowid DESC", (user_id,)):
                task = json.loads(row[0]); task["outputs"] = []
                for output in connection.execute("SELECT legacy_data FROM generation_outputs WHERE task_id=? ORDER BY rowid", (task["id"],)):
                    task["outputs"].append(json.loads(output[0]))
                tasks.append(task)
            usage_sql = "SELECT l.legacy_data FROM ai_call_logs l LEFT JOIN generation_tasks t ON t.id=l.task_id WHERE l.legacy_data != '{}' AND (t.user_id=? OR (l.task_id IS NULL AND ?=?)) ORDER BY l.rowid DESC"
            usage = [json.loads(row[0]) for row in connection.execute(usage_sql, (user_id, user_id, LEGACY_USER_ID))]
            return normalize_state({"workspace": workspace, "products": products, "models": models, "tasks": tasks, "usage": usage})

    def user_owns_file(self, relative, user_id):
        sql = """SELECT 1 FROM product_assets a JOIN products p ON p.id=a.product_id WHERE a.file_path=? AND p.user_id=?
                 UNION SELECT 1 FROM model_profiles m WHERE m.file_path=? AND m.user_id=?
                 UNION SELECT 1 FROM generation_outputs o JOIN generation_tasks t ON t.id=o.task_id WHERE o.file_path=? AND t.user_id=? LIMIT 1"""
        return bool(self.query(sql, (relative,user_id,relative,user_id,relative,user_id)))

    def write(self, state):
        """Synchronize a legacy state snapshot into normalized tables atomically."""
        state = normalize_state(state)
        with self._lock, self.connection() as connection:
            for table in ("auth_sessions", "login_attempts", "audit_logs", "generation_outputs", "ai_call_logs", "point_transactions", "generation_tasks", "product_assets", "model_profiles", "products", "users"):
                connection.execute(f"DELETE FROM {table}")
            workspace = state["workspace"]
            connection.execute("INSERT INTO users(id,username,role,points,created_time) VALUES (?,?,?,?,?)", (LEGACY_USER_ID, workspace.get("name", "本地用户"), "owner", int(workspace.get("credits", 0)), "legacy"))
            connection.execute("INSERT OR REPLACE INTO app_metadata(key,value) VALUES ('workspace',?)", (json.dumps(workspace, ensure_ascii=False),))
            for product in reversed(state["products"]):
                connection.execute("INSERT INTO products(id,user_id,name,color,fabric,analysis_data,created_time,sku,legacy_data) VALUES (?,?,?,?,?,?,?,?,?)", (product["id"], LEGACY_USER_ID, product.get("name", ""), product.get("color", ""), product.get("fabric", ""), json.dumps(product.get("analysis", {}), ensure_ascii=False), product.get("created_at", ""), product.get("sku", ""), json.dumps({k:v for k,v in product.items() if k != "assets"}, ensure_ascii=False)))
                for asset in product.get("assets", []):
                    connection.execute("INSERT INTO product_assets(id,product_id,type,file_path,created_time,name,url,legacy_data) VALUES (?,?,?,?,?,?,?,?)", (asset["id"], product["id"], asset.get("kind", "原始商品图"), asset.get("file", ""), asset.get("created_at", ""), asset.get("name", ""), asset.get("url", ""), json.dumps(asset, ensure_ascii=False)))
            for model in reversed(state["models"]):
                connection.execute("INSERT INTO model_profiles(id,user_id,name,file_path,created_time,legacy_data) VALUES (?,?,?,?,?,?)", (model["id"], LEGACY_USER_ID, model.get("name", ""), model.get("file", ""), model.get("created_at", ""), json.dumps(model, ensure_ascii=False)))
            for task in reversed(state["tasks"]):
                status_map = {"待审核": "success", "已审核": "success", "pending": "pending", "running": "running", "failed": "failed", "success": "success"}
                normalized_status = status_map.get(task.get("status"), "success")
                connection.execute("INSERT INTO generation_tasks(id,user_id,product_id,provider,model,prompt,status,result,cost,created_time) VALUES (?,?,?,?,?,?,?,?,?,?)", (task["id"], LEGACY_USER_ID, task.get("product_id"), task.get("provider", ""), task.get("model_name", ""), task.get("final_prompt", ""), normalized_status, json.dumps({k:v for k,v in task.items() if k != "outputs"}, ensure_ascii=False), float(len(task.get("outputs", []))), task.get("created_at", "")))
                for output in task.get("outputs", []):
                    connection.execute("INSERT INTO generation_outputs(id,task_id,file_path,url,name,approved,legacy_data) VALUES (?,?,?,?,?,?,?)", (output["id"], task["id"], output.get("file", ""), output.get("url", ""), output.get("name", ""), int(bool(output.get("approved"))), json.dumps(output, ensure_ascii=False)))
            for index, item in enumerate(reversed(state["usage"])):
                identifier = f"legacy-usage-{index}-{uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(item, ensure_ascii=False)).hex[:12]}"
                connection.execute("INSERT INTO ai_call_logs(id,task_id,user_id,provider,model,duration,success,cost,created_time,legacy_data) VALUES (?,?,?,?,?,?,?,?,?,?)", (identifier, None, LEGACY_USER_ID, item.get("type", "legacy"), "", 0, 1, 0, item.get("at", ""), json.dumps(item, ensure_ascii=False)))
                connection.execute("INSERT INTO point_transactions(id,user_id,amount,type,description,created_time) VALUES (?,?,?,?,?,?)", ("points-" + identifier, LEGACY_USER_ID, -int(item.get("credits", 0)), "consume", item.get("type", "AI生成消耗"), item.get("at", "")))

    def update(self, callback):
        with self._lock:
            state = self.read()
            result = callback(state)
            self.write(state)
            return result

    def migration_versions(self):
        return [row["version"] for row in self.query("SELECT version FROM schema_migrations ORDER BY version")]


class PostgreSQLDatabase:
    """Production adapter backed by psycopg 3 and the versioned PostgreSQL schema."""
    dialect = "postgresql"
    def __init__(self, url):
        self.url = url
        self._lock=threading.RLock()
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError("PostgreSQL 需要安装 psycopg[binary]") from exc
        self.psycopg=psycopg;self.dict_row=dict_row;self.initialize()

    @contextmanager
    def connection(self):
        with self.psycopg.connect(self.url,row_factory=self.dict_row) as connection:
            yield connection

    @staticmethod
    def _sql(sql): return sql.replace("rowid","created_seq").replace("?","%s")
    def initialize(self):
        schema=(Path(__file__).parent/"migrations"/"postgresql_schema.sql").read_text(encoding="utf-8")
        with self.connection() as connection: connection.execute(schema)
    def query(self,sql,parameters=()):
        with self.connection() as connection: return [dict(row) for row in connection.execute(self._sql(sql),parameters).fetchall()]
    def execute(self,sql,parameters=()):
        with self.connection() as connection: return connection.execute(self._sql(sql),parameters).rowcount
    def scalar(self,sql,parameters=()):
        rows=self.query(sql,parameters);return next(iter(rows[0].values())) if rows else None
    def is_empty(self): return self.scalar("SELECT COUNT(*) count FROM products")==0 and self.scalar("SELECT COUNT(*) count FROM generation_tasks")==0
    def migration_versions(self): return [row["version"] for row in self.query("SELECT version FROM schema_migrations ORDER BY version")]
    def read(self,user_id=LEGACY_USER_ID): return relational_snapshot(self,user_id)
    def user_owns_file(self,relative,user_id):
        sql="SELECT 1 ok FROM product_assets a JOIN products p ON p.id=a.product_id WHERE a.file_path=? AND p.user_id=? UNION SELECT 1 FROM model_profiles WHERE file_path=? AND user_id=? UNION SELECT 1 FROM generation_outputs o JOIN generation_tasks t ON t.id=o.task_id WHERE o.file_path=? AND t.user_id=? LIMIT 1"
        return bool(self.query(sql,(relative,user_id,relative,user_id,relative,user_id)))


def _json_value(value): return value if isinstance(value,(dict,list)) else json.loads(value)


def relational_snapshot(db,user_id=LEGACY_USER_ID):
    users=db.query("SELECT * FROM users WHERE id=?",(user_id,));user=users[0] if users else None
    metadata=db.query("SELECT value FROM app_metadata WHERE key='workspace'")
    workspace=_json_value(metadata[0]["value"]) if metadata and user_id==LEGACY_USER_ID else {"name":user["username"] if user else "用户工作区","plan":"内测版","credits":0}
    if user: workspace["credits"]=user["points"]
    products=[]
    for row in db.query("SELECT legacy_data FROM products WHERE user_id=? ORDER BY rowid DESC",(user_id,)):
        product=_json_value(row["legacy_data"]);product["assets"]=[_json_value(a["legacy_data"]) for a in db.query("SELECT legacy_data FROM product_assets WHERE product_id=? ORDER BY rowid",(product["id"],))];products.append(product)
    models=[_json_value(row["legacy_data"]) for row in db.query("SELECT legacy_data FROM model_profiles WHERE user_id=? ORDER BY rowid DESC",(user_id,))]
    tasks=[]
    for row in db.query("SELECT result FROM generation_tasks WHERE user_id=? ORDER BY rowid DESC",(user_id,)):
        task=_json_value(row["result"]);task["outputs"]=[_json_value(o["legacy_data"]) for o in db.query("SELECT legacy_data FROM generation_outputs WHERE task_id=? ORDER BY rowid",(task["id"],))];tasks.append(task)
    logs=db.query("SELECT l.legacy_data FROM ai_call_logs l LEFT JOIN generation_tasks t ON t.id=l.task_id WHERE l.legacy_data != '{}' AND (t.user_id=? OR (l.task_id IS NULL AND ?=?)) ORDER BY l.rowid DESC",(user_id,user_id,LEGACY_USER_ID))
    return normalize_state({"workspace":workspace,"products":products,"models":models,"tasks":tasks,"usage":[_json_value(row["legacy_data"]) for row in logs]})


class JSONDatabase:
    """Legacy adapter retained for rollback and isolated compatibility tests."""
    dialect = "json"
    def __init__(self, path=STATE_FILE): self.path=Path(path); self._lock=threading.RLock()
    def read(self):
        with self._lock: return normalize_state(json.loads(self.path.read_text(encoding="utf-8"))) if self.path.exists() else default_state()
    def write(self, state):
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True); temporary=self.path.with_suffix(".json.tmp"); temporary.write_text(json.dumps(normalize_state(state),ensure_ascii=False,indent=2),encoding="utf-8"); temporary.replace(self.path)
    def update(self, callback):
        with self._lock: state=self.read(); result=callback(state); self.write(state); return result


def sqlite_path_from_url(url):
    raw = url.removeprefix("sqlite:///")
    path = Path(raw)
    return path if path.is_absolute() else DATA.parent / path


def create_database(url=DATABASE_URL):
    if url.startswith("sqlite:///"):
        return SQLiteDatabase(sqlite_path_from_url(url))
    if url.startswith(("postgresql://", "postgres://")):
        return PostgreSQLDatabase(url)
    if url.startswith("json:///"):
        return JSONDatabase(DATA.parent / url.removeprefix("json:///"))
    raise ValueError(f"不支持的 DATABASE_URL：{url.split(':',1)[0]}")


database = create_database()
