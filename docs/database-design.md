# AgentBench AI — Database Architecture & Design

> **Implementation Scope Notice:** Only `environments` and `environment_versions` are currently implemented in SQLAlchemy models and Alembic migrations. All other tables described below (`benchmark_tasks`, `task_versions`, `agents`, `benchmark_runs`, `execution_steps`, `evaluation_results`, `evaluation_checks`, `datasets`) represent the planned target schema for upcoming phases and are **not** yet implemented.

---

## 1. Architecture Overview

AgentBench AI uses **PostgreSQL 17** as its single system of record for benchmark definitions, immutable environment and task snapshots, RL execution trajectories, deterministic state-based evaluations, and synthetic dataset lineage.

The schema is organized around three core invariants required by reproducible AI agent evaluation and reinforcement learning:

1. **Immutability of Definitions:** Once an `environment_version` or `task_version` is created and referenced by benchmark runs, its configuration and acceptance specification must never mutate in place.
2. **Traceability & Lineage:** Every `benchmark_run` records the exact `environment_version_id`, `task_version_id`, `agent_id`, RNG `seed`, `initial_state_snapshot`, and `final_state_snapshot`, enabling exact replay and fair cross-agent comparisons.
3. **Deterministic Evaluation:** Post-run validation compares actual final environment state against `expected_state_spec`, recording an `evaluation_result` and granular `evaluation_checks` rather than relying on opaque, non-reproducible scores.

---

## 2. Proposed Entity Relationship Diagram

```mermaid
erDiagram
    environments ||--o{ environment_versions : "has versions"
    environments ||--o{ benchmark_tasks : "scopes tasks"
    benchmark_tasks ||--o{ task_versions : "has immutable versions"
    environment_versions ||--o{ task_versions : "pins environment snapshot"
    environment_versions ||--o{ benchmark_runs : "instantiates"
    task_versions ||--o{ benchmark_runs : "executes"
    agents ||--o{ benchmark_runs : "evaluated in"
    benchmark_runs ||--o{ execution_steps : "records trajectory"
    benchmark_runs ||--o{ evaluation_results : "scored by"
    evaluation_results ||--o{ evaluation_checks : "contains assertions"
    environment_versions ||--o{ datasets : "optional source version"

    environments {
        int id PK
        varchar slug UK
        varchar name
        text description
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    environment_versions {
        int id PK
        int environment_id FK
        int version_number
        jsonb config
        varchar schema_version
        timestamptz created_at
    }

    benchmark_tasks {
        int id PK
        int environment_id FK
        varchar slug UK
        varchar title
        varchar category
        varchar difficulty
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    task_versions {
        int id PK
        int task_id FK
        int environment_version_id FK
        int version_number
        text instruction
        jsonb initial_state_snapshot
        jsonb expected_state_spec
        int max_steps
        int timeout_seconds
        jsonb reward_config
        timestamptz created_at
    }

    agents {
        int id PK
        varchar slug UK
        varchar name
        varchar agent_type
        varchar model_name
        jsonb config
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    benchmark_runs {
        bigint id PK
        int task_version_id FK
        int environment_version_id FK
        int agent_id FK
        varchar status
        bigint seed
        jsonb initial_state_snapshot
        jsonb final_state_snapshot
        int total_steps
        numeric total_reward
        text error_message
        timestamptz started_at
        timestamptz completed_at
        timestamptz created_at
    }

    execution_steps {
        bigint id PK
        bigint run_id FK
        int step_index
        varchar action_name
        jsonb action_input
        jsonb observation
        jsonb state_diff
        numeric reward
        boolean is_terminal
        int latency_ms
        timestamptz created_at
    }

    evaluation_results {
        bigint id PK
        bigint run_id FK
        varchar evaluator_version
        boolean passed
        numeric score
        numeric total_reward
        jsonb summary
        timestamptz evaluated_at
    }

    evaluation_checks {
        bigint id PK
        bigint evaluation_result_id FK
        varchar check_name
        boolean passed
        jsonb expected_value
        jsonb actual_value
        numeric weight
        text details
    }

    datasets {
        int id PK
        varchar slug UK
        varchar name
        text description
        varchar format
        jsonb filter_criteria
        int record_count
        varchar storage_uri
        varchar checksum_sha256
        int environment_version_id FK
        timestamptz created_at
    }
```

---

## 3. Table Descriptions

### Implemented in Phase 1

#### `environments`
Stores the logical registry of simulated enterprise environments (for example, `ecommerce-sandbox` or `crm-helpdesk`).

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY` (`environments_pkey`) | Internal surrogate key (`SERIAL` / `environments_id_seq`). |
| `slug` | `VARCHAR(100)` | `NOT NULL`, `UNIQUE` (`uq_environments_slug`), `CHECK (length(btrim(slug)) > 0)` | Stable, URL- and config-safe identifier. |
| `name` | `VARCHAR(100)` | `NOT NULL`, `CHECK (length(btrim(name)) > 0)` | Human-readable display name (mutable without breaking references). |
| `description` | `TEXT` | Nullable | Detailed summary of the simulated enterprise domain. |
| `is_active` | `BOOLEAN` | `NOT NULL`, `DEFAULT true` | Soft-deactivation flag to retire environments without breaking historical runs. |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT now()` | UTC creation timestamp. |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT now()` | UTC last-updated timestamp (`onupdate=func.now()`). |

- **Indexing:** PostgreSQL automatically maintains a unique B-tree index for `uq_environments_slug`. No index is placed on low-cardinality `is_active` or non-unique `name`.

#### `environment_versions`
Stores immutable point-in-time configuration snapshots for an `Environment`.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY` (`pk_environment_versions`) | Internal surrogate key. |
| `environment_id` | `INTEGER` | `NOT NULL`, `FK -> environments.id ON DELETE RESTRICT` | Parent logical environment. |
| `version_number` | `INTEGER` | `NOT NULL`, `CHECK (version_number > 0)` | Monotonically increasing version (`1, 2, 3...`) per environment. |
| `config` | `JSONB` | `NOT NULL`, `CHECK (jsonb_typeof(config) = 'object')` | Structured environment configuration snapshot (entities, rules, limits, tool schemas). |
| `schema_version` | `VARCHAR(50)` | Nullable, `CHECK (schema_version IS NULL OR length(btrim(schema_version)) > 0)` | Version tag of the JSON config schema itself (e.g., `"1.0"`). |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT now()` | UTC creation timestamp. Intentionally omits `updated_at`. |

- **Uniqueness & Indexing:** `UNIQUE (environment_id, version_number)` (`uq_environment_versions_env_version`) prevents duplicate version numbers within an environment. Because `environment_id` is the leftmost column of this composite B-tree index, PostgreSQL uses it for `WHERE environment_id = ?` queries as well, avoiding a redundant single-column index on `environment_id`.

---

### Planned for Future Phases (Not Yet Implemented)

- **`benchmark_tasks`:** Logical catalog of tasks scoped to an `environment_id`, with unique `slug`, `title`, `category`, `difficulty`, and `is_active`.
- **`task_versions`:** Immutable task specification pinned to both a `task_id` and a specific `environment_version_id`. Holds the prompt `instruction`, `initial_state_snapshot` (`JSONB`), `expected_state_spec` (`JSONB`), `max_steps`, `timeout_seconds`, and `reward_config` (`JSONB`), with `UNIQUE (task_id, version_number)`.
- **`agents`:** Registry of evaluated agents (`slug`, `name`, `agent_type` such as `llm` or `rule_based`, optional `model_name`, hyperparameter/prompt `config` `JSONB`, `is_active`).
- **`benchmark_runs`:** Execution header for one episode of `(task_version_id, environment_version_id, agent_id)`. Stores lifecycle `status`, RNG `seed`, `initial_state_snapshot` (`JSONB`), `final_state_snapshot` (`JSONB`), `total_steps`, `total_reward`, `error_message`, and timestamps (`started_at`, `completed_at`, `created_at`). Indexed on `(task_version_id, created_at)`, `(agent_id, status)`, and `(environment_version_id)`.
- **`execution_steps`:** High-volume RL trajectory table storing `(s_t, a_t, r_t, s_{t+1}, done)` tuples per run: `run_id`, `step_index`, `action_name`, `action_input` (`JSONB`), `observation` (`JSONB`), `state_diff` (`JSONB`), `reward`, `is_terminal`, `latency_ms`, and `created_at`, with `UNIQUE (run_id, step_index)`.
- **`evaluation_results`:** Deterministic evaluation summary for a `benchmark_run`, keyed uniquely on `(run_id, evaluator_version)` so runs can be re-scored cleanly if evaluator logic advances without overwriting historical evaluations. Stores `passed`, normalized `score`, `total_reward`, and `summary` (`JSONB`).
- **`evaluation_checks`:** Normalized per-assertion outcomes (`check_name`, `passed`, `expected_value`, `actual_value`, `weight`, `details`) linked to `evaluation_results.id`, enabling SQL analytics over which specific business invariants agents fail most often.
- **`datasets`:** Synthetic dataset artifact registry (`slug`, `format`, `filter_criteria` `JSONB`, `record_count`, `storage_uri`, `checksum_sha256`, optional `environment_version_id`) linking exported training/eval datasets back to their exact filtering criteria.

---

## 4. Relationship & Deletion Semantics

| Relationship | Cardinality | `ON DELETE` Policy | Rationale |
| :--- | :--- | :--- | :--- |
| `environments` → `environment_versions` | `1 : N` | `RESTRICT` | Prevents accidental cascading deletion of historical environment snapshots. Environments with version history should be soft-deactivated via `is_active = false`. |
| `environments` → `benchmark_tasks` | `1 : N` | `RESTRICT` | Prevents deleting an environment that still owns benchmark task definitions. |
| `environment_versions` → `task_versions` | `1 : N` | `RESTRICT` | Tasks depend on a pinned environment configuration snapshot; deleting that snapshot would invalidate task semantics. |
| `environment_versions` / `task_versions` / `agents` → `benchmark_runs` | `1 : N` | `RESTRICT` | Preserves full auditability and historical benchmark results. |
| `benchmark_runs` → `execution_steps` | `1 : N` | `CASCADE` | Trajectory steps have no independent existence outside their parent run; cleaning up an aborted/scratch run cleanly removes its steps. |
| `benchmark_runs` → `evaluation_results` | `1 : N` | `CASCADE` | Evaluation records are strictly derived from a specific run. |
| `evaluation_results` → `evaluation_checks` | `1 : N` | `CASCADE` | Individual assertion checks are owned parts of a single evaluation result. |

---

## 5. Identifier Strategy

- **Internal Primary Keys (`INTEGER` / `BIGINT`):** All tables use integer surrogate primary keys (`INTEGER` for low/medium-cardinality registries like `environments` and `environment_versions`; `BIGINT` for high-volume operational tables like `benchmark_runs`, `execution_steps`, `evaluation_results`, and `evaluation_checks`).
  - *Why not UUIDv4 primary keys?* Sequential integer keys are 4–8 bytes (vs. 16 bytes for UUID), avoid B-tree page splits and cache bloat in `execution_steps`, and preserve compatibility with the initial `environments` sequence (`environments_id_seq`).
- **External Stable Slugs (`VARCHAR(100)`):** Registry tables (`environments`, `benchmark_tasks`, `agents`, `datasets`) expose a unique `slug` for human-readable API routes, CLI commands, and YAML/JSON configs without coupling external clients to database sequence IDs.

---

## 6. Environment & Task Versioning Strategy

1. **Append-Only Snapshots:** `environment_versions` (and later `task_versions`) represent immutable snapshots. Changes to simulation rules, tool schemas, or seed templates always create a new row with `version_number = current_max + 1`.
2. **Schema-Level Signals:** `EnvironmentVersion` intentionally omits `updated_at` and enforces `version_number > 0` and `(environment_id, version_number)` uniqueness.
3. **Future Service-Layer Enforcement:**
   - Expose create and read service methods/endpoints only—no `update` or `PATCH` mutation path for `EnvironmentVersion`.
   - Allocate the next `version_number` inside a transaction that locks the parent `environments` row (`SELECT ... FROM environments WHERE id = :id FOR UPDATE`) before computing `COALESCE(MAX(version_number), 0) + 1`, eliminating concurrent version-number race conditions.
   - Optionally attach a SQLAlchemy `before_update` event hook or PostgreSQL trigger in a later hardening pass to fail loudly if any code attempts an in-place update.

---

## 7. JSONB Usage Decisions

PostgreSQL `JSONB` is used **only** for heterogeneous, versioned payloads whose internal structure varies by simulated domain or task:
- `environment_versions.config` (domain-specific settings, catalog size, initial entity generators, feature flags)
- `task_versions.initial_state_snapshot`, `expected_state_spec`, `reward_config`
- `benchmark_runs.initial_state_snapshot`, `final_state_snapshot`
- `execution_steps.action_input`, `observation`, `state_diff`
- `evaluation_checks.expected_value`, `actual_value`
- `datasets.filter_criteria`

Relational columns are strictly preserved for every attribute used in joins, uniqueness constraints, sorting, filtering, or SQL aggregations (`slug`, `is_active`, `version_number`, `status`, `step_index`, `reward`, `passed`, `score`, timestamps).

---

## 8. Migration Workflow

Alembic is configured in `backend/alembic.ini` and `backend/alembic/env.py`:
- **No hardcoded credentials:** `env.py` imports `engine` from `app.db.session`, which builds the `URL` from `app.core.config.Settings` (`.env` at repository root).
- **Safe offline mode:** `run_migrations_offline()` passes `str(engine.url)`, where SQLAlchemy automatically masks the password (`***`), preventing secret leakage in generated SQL or logs.
- **Deterministic constraint names:** `app.db.base.Base` configures `MetaData(naming_convention=...)` so `ix_`, `uq_`, `ck_`, `fk_`, and `pk_` constraints receive predictable names across environments.
- **Standard migration lifecycle:**
  1. Edit or add SQLAlchemy models under `backend/app/models/` and export them in `backend/app/models/__init__.py`.
  2. Generate a migration: `alembic revision --autogenerate -m "<description>"`.
  3. **Manually inspect** the generated revision (autogenerate does not always detect `CheckConstraint` additions on existing tables—for example, `ck_environments_*` was added explicitly to revision `1d937c02df8d`).
  4. Preview SQL if needed: `alembic upgrade <prev>:<next> --sql`.
  5. Apply locally: `alembic upgrade head`.
  6. Verify zero schema drift: `alembic check`.

---

## 9. Architectural Trade-offs

- **Monolithic PostgreSQL vs. External Object Store / Redis:** Storing `JSONB` configs and snapshots directly in PostgreSQL keeps transactions ACID-compliant and avoids premature infrastructure (Redis, S3, Celery). If `final_state_snapshot` or `observation` payloads later exceed several megabytes per step, large blobs can be offloaded to object storage with a URI column while keeping relational metadata in PostgreSQL.
- **`ON DELETE RESTRICT` vs. `ON DELETE CASCADE` on Registries:** `RESTRICT` requires explicit cleanup or soft-deactivation (`is_active = false`), trading minor administrative friction for strong protection against accidentally wiping historical benchmark data.
- **Incremental Migration History:** Repository inspection found revision `5fa19c99c389` already applied to `agentbench_db` with a minimal `environments` table. Preserving `5fa19c99c389` and layering `1d937c02df8d` on top avoids destructive volume resets and mirrors real production schema evolution.
