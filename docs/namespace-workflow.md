# Back Office namespace and deployment workflow

The application uses one MetaTables namespace, `backoffice`. All eighteen business
tables and the provider's Alembic registry explicitly declare it. The physical
`backoffice__*` names and `backoffice__alembic_version` remain stable.

This procedure follows the installed MetaTables 0.1.93
[migration skill](../.agents/skills/metatables/metatables-migrations/SKILL.md) and its
[deployment guide](../.agents/skills/metatables/metatables-migrations/references/docs/client/deploy-application-migrations.md).

## Repository implementation

`.mainsequence/workflows/backoffice.yaml` uses workflow API 3.0.0 and the graph
`image → migrate → deploy_api`. The candidate image supplies the migration Job
and API. Both resources declare platform `reader` access to the MetaTables branch.
`scripts/migrate_backoffice.py` calls `upgrade_application` before publishing the
schema/policy catalog; a migration exception stops the Job and prevents rollout.
Neither importing nor starting the API performs migrations or role grants.

When registration encounters an absent namespace, MetaTables creates it. A local
human migration gives that human `owner`. A hosted migration Job receives `editor`
and is recorded as the namespace's creating workload. No administrator or manual
namespace creation is required for the normal first deployment. A namespace that
already exists is never silently taken over or recreated.

## Per-Environment access

The namespace `backoffice` belongs to this repository's code repository branch,
whose migration Job created it. The migration provider declares `branch_access`
(`BRANCH_ACCESS = {"backoffice": "editor"}` in `src.backoffice.migrations`, from the
same `BACKOFFICE_NAMESPACE` the tables declare): after each finalization the
migration Job gives every workload of the branch, the API and the Job itself,
`editor` on `backoffice`, on their first request and in every Environment,
recreated or renamed ones included.

Nobody grants a workload User a role on `backoffice`, and no workload User joins a
Team: a recreated Job or release gets a new User, and its branch does not change.
People get their own roles directly or through a Team; a person or a people-only
Team holds `owner`, so the namespace keeps a person who manages its access.

Another repository's workloads get a role when an owner of `backoffice` grants
their branch: `namespace.grant_role(<branch_uid>, "<role>", principal_kind="branch")`,
once per Environment. These are operator actions from an authorized **human**
session, not Job code or API startup behavior; MetaTables refuses role changes by
workload identities. A fresh hosted client process must not call
`configure_local_client()` or inherit a local `METATABLES_API_URL`; verify the
hosted runtime and Environment before making a grant.

Reviewer permission is a separate business configuration; a MetaTables grant does
not make someone a Back Office reviewer.

## Failure and recovery

`namespace_access_required` means the namespace exists and the migration caller
cannot create tables there. The error names the caller's branch
(`caller_branch_uid`); an owner of the namespace grants that branch `editor`, then
the same Job is rerun. Preserve the namespace and physical
table names. An older namespace from before namespace owners were implemented may
need a one-time owner assignment by an Organization admin.

`namespace_required` means a workload attempted registration outside a namespace;
keep every provider model, including the migration registry, scoped to `backoffice`.
`table_not_editable` is resolved by the appropriate table/namespace grant, not by
changing identifiers or running the Job as an admin. The installed client version
does not itself upgrade a separately deployed MetaTables API; verify the target
API supports this namespace lifecycle before deployment.

## Verification and skill refresh

The offline suite verifies every registration request uses `backoffice`, the
provider declares `editor` on it for the branch, every
consumer deployment depends on the migration Job, resources declare MetaTables
reader access, migration failure prevents catalog publication, and the Job
contains no namespace creation or role-grant calls. It also checks that the copied
skill bundle exactly matches the installed client and its version sentinel.

A fresh isolated MetaTables 0.1.49 local runtime was tested without any preliminary
namespace creation: the provider created `backoffice`, the human creator received
`owner`, all 17 table bindings used the verified local DataSource, and a repeated
upgrade retained the same namespace identity and migration head `backoffice_0002`.
This verifies the local registration lifecycle. Hosted workload grants and rollout
are checked separately after the real resources exist.

With MetaTables 0.1.93 (2026-12-20), a fresh isolated local runtime started by
`scripts/local_metatables.py` applied `backoffice_0001` to `backoffice_0008` with 22 tables
`active` under provider key `src.backoffice:backoffice` and none failed; a second upgrade
migrated nothing. `publish_catalog()` then wrote the 53 authored records and a second
publication succeeded unchanged. The 0.1.93 client moved `get_runtime_context` (now imported
from `metatables`) and the local-launcher helpers (`metatables.local.connection`,
`metatables.local.files`, `metatables.contracts.sdk`); the code uses the new locations.

After changing the dependency, refresh its five project skills explicitly:

```bash
uv sync --locked
uv run metatables copy-metatables-skills --path .
uv run pytest -q
```

The managed namespace is `.agents/skills/metatables/`, with version recorded in
`PINNED_FROM.txt`. Keep application-owned instructions outside that namespace;
the supported refresh replaces only the MetaTables bundle.

## Migration Job completion

The migration Job finishes only after both `upgrade_application` and
`publish_catalog` succeed. The MetaTables runner's final timing message covers
table migration and finalization; it is not the Job's completion signal.

Catalog publication reads the authored identities once per catalog table and
checks every stored immutable definition. Existing timestamps are preserved.
Missing records still use atomic insert-if-absent with read-back. Repeating an
unchanged publication takes four governed reads instead of two reads for each
of the 53 authored records. Deployment remains gated on the Job's `SUCCEEDED`
status.
