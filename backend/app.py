"""Backend dependency assembly. server.py remains the compatible entry point."""

from types import SimpleNamespace

from .api.generation import GenerationAPI
from .api.products import ProductsAPI
from .api.providers import ProviderRegistry
from .config import ADMIN_PASSWORD, DATA, GENERATION_WORKERS, PROTECTION_VERSION, PUBLIC, REQUIRE_AUTH, provider_status
from .database import database
from .migrations.state_json_to_database import migrate
from .config import STATE_FILE
from .repositories import AILogsRepository, AuditRepository, ProductsRepository, TasksRepository, UsersRepository, PointsRepository
from .services import AuthService, GenerationService, GenerationTaskQueue, ProductService, StorageService, build_generation_prompt
from .services.reference_analysis_service import ReferenceAnalysisService
from .security import hash_password
from .database import LEGACY_USER_ID
from .state import now


def create_backend(prompt_builder=build_generation_prompt):
    if getattr(database, "dialect", "") == "sqlite" and database.is_empty() and STATE_FILE.is_file():
        migrate(target=database)
    product_repository = ProductsRepository(database)
    task_repository = TasksRepository(database)
    users_repository = UsersRepository(database)
    audit_repository = AuditRepository(database)
    ai_logs_repository = AILogsRepository(database)
    points_repository = PointsRepository(database)
    local_user = users_repository.get(LEGACY_USER_ID)
    if ADMIN_PASSWORD and local_user and not local_user.get("password_hash"):
        # Preserve the owner's chosen local bootstrap password. Public user
        # registration still uses hash_password's default 10-character rule.
        users_repository.update_password(LEGACY_USER_ID, hash_password(ADMIN_PASSWORD, minimum_length=1))
    storage = StorageService()
    providers = ProviderRegistry()
    reference_analysis = ReferenceAnalysisService(providers.get("seedream"), points_repository, database)
    product_service = ProductService(product_repository, storage, providers, now)
    generation_service = GenerationService(product_repository, task_repository, storage, providers, prompt_builder, now, PROTECTION_VERSION)
    generation_queue = GenerationTaskQueue(generation_service.process, GENERATION_WORKERS)
    generation_service.set_queue(generation_queue)
    generation_service.recover()
    auth_service = AuthService(users_repository, audit_repository)
    def current_provider_status():
        statuses = providers.statuses()
        active = next(
            (name for name in ("seedream", "aliyun", "nano_banana", "tencent")
             if statuses.get(name, {}).get("connected") or statuses.get(name, {}).get("ok")),
            "unconfigured",
        )
        return {"active_generation": active, **statuses}
    return SimpleNamespace(
        DATA=DATA, PUBLIC=PUBLIC, database=database,
        products=ProductsAPI(product_service), storage=storage,
        generation=GenerationAPI(generation_service),
        auth=auth_service, audit=audit_repository, ai_logs=ai_logs_repository,
        reference_analysis=reference_analysis,
        generation_queue=generation_queue,
        require_auth=REQUIRE_AUTH, legacy_user_id=LEGACY_USER_ID,
        providers=providers,
        provider_status=current_provider_status,
    )
