from __future__ import annotations

from metatables.migrations import (
    build_alembic_version_metatable,
    build_metatable_migration_provider,
)

from src.backoffice.tables import BACKOFFICE_NAMESPACE, Base, metatable_models

# Every workload of the branch holds editor on the Back Office namespace. The migration Job
# declares it after finalization; nobody grants a workload User a role or adds it to a Team.
BRANCH_ACCESS = {BACKOFFICE_NAMESPACE: "editor"}

BackofficeAlembicVersion = build_alembic_version_metatable(
    class_name="BackofficeAlembicVersion",
    namespace=BACKOFFICE_NAMESPACE,
    identifier="backoffice.alembic_version",
    schema="public",
    table_name="backoffice__alembic_version",
)

migration = build_metatable_migration_provider(
    package="src.backoffice",
    migration_namespace=BACKOFFICE_NAMESPACE,
    script_location="src.backoffice.migrations:",
    version_location_prefix="src.backoffice.migrations:versions",
    target_metadata=Base.metadata,
    alembic_registry=BackofficeAlembicVersion,
    metatable_models=metatable_models(),
    branch_access=BRANCH_ACCESS,
)


__all__ = ["BRANCH_ACCESS", "BackofficeAlembicVersion", "migration"]
