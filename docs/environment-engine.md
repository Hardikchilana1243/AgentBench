# AgentBench AI — Core Environment Engine

> **Implementation Scope Notice:** This document describes the domain-independent core environment engine (`backend/app/environments/`) and the `InventoryCounterEnvironment` demonstration environment. Full enterprise environments (E-commerce, Customer Support, Project Management), LLM runners, and final benchmark evaluation predicates are **not** yet implemented.

---

## 1. Environment Architecture

The environment engine separates **orchestration & safety invariants** (`BaseEnvironment`) from **domain simulation logic** (concrete environment subclasses) and **RL framework compatibility** (`BaseGymAdapter`).

```mermaid
flowchart TD
    Agent["Agent / Benchmark Runner"] -->|"ActionRequest (JSON)"| BaseEnv["BaseEnvironment (Lifecycle, Validation, Isolation)"]
    RL["RL Library / Gymnasium Caller"] -->|"Discrete or Box Action"| GymAdapter["BaseGymAdapter (gymnasium.Env)"]
    GymAdapter -->|"Decoded ActionRequest"| BaseEnv
    BaseEnv -->|"Hooks: _define_actions, _initialize_state, _execute_action"| Concrete["Concrete Environment (e.g., InventoryCounterEnvironment)"]
    Concrete -->|"Internal StateT"| State["Isolated JSON-Safe State Snapshot"]
    Concrete -->|"Projected ObsT"| Obs["Agent-Authorized Observation"]
    BaseEnv -->|"Privileged Accessor Only"| EvalCtx["EvaluationContext (Hidden Expectations)"]
```

### Separation of Responsibilities

| Layer | Responsibilities |
| :--- | :--- |
| **`BaseEnvironment`** | Instance-local RNG (`np.random.default_rng`), episode lifecycle flags, step budget, action allowlisting, strict Pydantic validation, non-mutating invalid-action handling, deep-copy snapshot isolation. |
| **Concrete Subclass** | Declaring allowlisted `_define_actions()`, seeded `_initialize_state()`, authorized `_build_observation()`, optional `_validate_preconditions()`, domain transition `_execute_action()`, and `_is_terminal_state()`. |
| **`BaseGymAdapter`** | Bridges Gymnasium `action_space` and `observation_space` to `BaseEnvironment` via environment-specific `_decode_action()` and `_encode_observation()` without forcing all enterprise domains into one fixed space. |

---

## 2. State vs. Observation vs. Evaluation Context

AgentBench AI enforces a strict three-way boundary:

1. **Internal Environment State (`BaseEnvironmentState` / `StateT`):** Complete domain state needed for deterministic simulation (for example, `internal_audit_log`, `hidden_diagnostic_code`, entity tables). Exposed only via `get_state()` as a deep-copied JSON-safe snapshot for future trusted runners/persistence.
2. **Agent Observation (`BaseObservation` / `ObsT`):** Strictly authorized information returned by `reset()`, `step()`, and `get_observation()`. Hidden diagnostic fields and benchmark targets are excluded.
3. **Evaluation Context (`EvaluationContext`):** Hidden task expectations (`task_id`, `expected_state`, `constraints`) stored separately and accessible only via `get_evaluation_context()` for future evaluators—never injected into observations or step `info`.

---

## 3. Structured Action Contracts

Actions are submitted as `ActionRequest` objects (`{"name": str, "parameters": dict}`):

- **`StrictActionParams`:** Subclasses of Pydantic `BaseModel` configured with `ConfigDict(extra="forbid", strict=True)`.
  - Rejects missing required parameters.
  - Rejects unexpected parameters (`extra="forbid"`).
  - Rejects silent type coercion (`"5"`, `True`, or `5.0` are rejected for `StrictInt`).
- **`ActionSpec.to_llm_tool_definition()`:** Exports each allowlisted action's name, description, and JSON Schema so future LLM runners can expose environment actions directly as tool definitions without coupling the engine to any LLM SDK.

---

## 4. Action Validation & Execution Pipeline

Every `env.step(action)` call executes a controlled 11-step pipeline:

```mermaid
sequenceDiagram
    participant Caller
    participant BaseEnv as BaseEnvironment
    participant Subclass as Concrete Environment

    Caller->>BaseEnv: step(action)
    BaseEnv->>BaseEnv: 1-3. Check initialized, not finished, budget > 0
    BaseEnv->>BaseEnv: 4-5. Check allowlist & strict Pydantic schema
    BaseEnv->>Subclass: 6. _validate_preconditions(name, params)
    alt Invalid Action (unknown / schema / precondition)
        BaseEnv->>BaseEnv: Increment invalid_action_count & step_count
        BaseEnv->>BaseEnv: Check truncation (step_count >= max_steps)
        BaseEnv-->>Caller: (obs, 0.0, False, truncated, info with error_code)
    else Valid Action
        BaseEnv->>Subclass: 7. _execute_action(name, params)
        BaseEnv->>BaseEnv: 8-10. Update step_count, terminated, truncated
        BaseEnv-->>Caller: (obs, reward, terminated, truncated, info)
    end
```

### Expected Failures vs. Internal Bugs

- **Lifecycle Violations (`EnvironmentNotInitializedError`, `EpisodeAlreadyFinishedError`):** Raised immediately if `step()` is called before `reset()` or after an episode ends.
- **Expected Agent Errors (`UNKNOWN_ACTION`, `INVALID_PARAMETERS`, `PRECONDITION_FAILED`):** Never mutate domain state, increment `invalid_action_count`, consume `1` step toward `max_steps` (preventing infinite invalid-action loops), and return structured error details in `info["action_result"]`.
- **Unexpected Programming Errors:** Exceptions raised inside domain transition code (such as `RuntimeError`) are **not** caught or disguised as valid results.

---

## 5. Isolation & Seeded Reproducibility

- **State & Observation Isolation:** `clone_json_safe()` validates JSON serializability (`allow_nan=False`) and returns `copy.deepcopy(...)` on snapshots; `get_observation()` returns `model_copy(deep=True)`. Mutating returned dicts or observations never affects internal state.
- **Instance-Local RNG:** Each environment creates `self._rng = np.random.default_rng(seed)` inside `reset(seed)`. Global `random` / `np.random` seeds and peer environment instances cannot interfere with each other.
- **Important Caveat:** Deterministic environment initialization and transitions do **not** make external LLM agents deterministic. When LLM providers are integrated in later phases, model sampling variance remains outside the environment's control.

---

## 6. Episode Lifecycle: Termination vs. Truncation

```mermaid
stateDiagram-v2
    [*] --> Uninitialized
    Uninitialized --> Active: reset(seed, options)
    Active --> Active: step(action) [not terminal and step_count < max_steps]
    Active --> Terminated: step(action) [terminal and step_count < max_steps]
    Active --> Truncated: step(action) [not terminal and step_count >= max_steps]
    Active --> TerminatedAndTruncated: step(action) [terminal and step_count >= max_steps]
    Terminated --> Active: reset(seed, options)
    Truncated --> Active: reset(seed, options)
    TerminatedAndTruncated --> Active: reset(seed, options)
```

- **Termination (`terminated=True`):** A natural domain-defined completion state occurred (e.g., `finish` executed).
- **Truncation (`truncated=True`):** The step budget (`max_steps`) was exhausted.
- **Simultaneous Termination & Truncation:** If a terminal action executes on the exact `max_steps`-th step, **both** `terminated=True` and `truncated=True` are returned (`completion_reason="terminated_and_truncated"`).
- **Post-Completion Guard:** Any subsequent `step()` before `reset()` raises `EpisodeAlreadyFinishedError` and leaves state and counters untouched.

---

## 7. Step Rewards vs. Final Benchmark Evaluation

Concrete environments may return small step-level feedback (`+0.1`, `0.0`, `+0.5`), while invalid actions default to `0.0`.

- **No Double-Penalization:** The planned independent evaluation engine will calculate final benchmark reward as:
  `reward = correctness - 0.25 * constraint_violations - 0.05 * invalid_actions` (clamped to `[-1, +1]`).
  Keeping step rewards on invalid actions at `0.0` (while tracking `invalid_action_count`) avoids penalizing invalid actions twice.
- **Positive Step Reward != Task Success:** Terminating or accumulating positive step feedback never proves benchmark success; final correctness is determined solely by post-run state assertions in the future evaluation engine.

---

## 8. Structured Tool-Calling vs. Gymnasium Adapter

| Interface | Target Consumer | Action Shape | Observation Shape |
| :--- | :--- | :--- | :--- |
| **`BaseEnvironment`** | LLM agents & benchmark harness | JSON `ActionRequest` (`name` + typed `parameters`) | Structured Pydantic `BaseObservation` |
| **`BaseGymAdapter`** | RL algorithms & `check_env` | Concrete `gymnasium.spaces` (e.g., `Discrete(4)`) | Concrete `gymnasium.spaces` (e.g., `spaces.Dict`) |

Arbitrary JSON tool-calling schemas do not automatically fit a fixed RL tensor/discrete space. Instead, each enterprise environment may expose a dedicated `BaseGymAdapter` subclass (such as `InventoryCounterGymEnv`) that defines domain-appropriate spaces and decoding/encoding mappings.

---

## 9. Security Boundaries

- Explicit action allowlisting via `_define_actions()`.
- Strict Pydantic parameter schemas (`extra="forbid"`, `strict=True`).
- No `eval`, `exec`, shell commands, filesystem writes, or direct SQL/database access from agent actions.
- Untrusted action inputs and observation strings cannot dynamically register actions or alter permissions.

---

## 10. Implementing a New Enterprise Environment

1. Define a `StateT(BaseEnvironmentState)` model (internal domain state) and `ObsT(BaseObservation)` model (agent-authorized view).
2. Define parameter models inheriting `StrictActionParams` for each action.
3. Subclass `BaseEnvironment[StateT, ObsT]` and implement:
   - `_define_actions()`
   - `_initialize_state(rng, options)`
   - `_build_observation()`
   - `_validate_preconditions(action_name, params)` (non-mutating)
   - `_execute_action(action_name, params)`
   - `_is_terminal_state()`
4. Optionally subclass `BaseGymAdapter` if RL space compatibility is needed for that domain.

---

## 11. Running the Demonstration & Tests

```bash
cd backend
source .venv/bin/activate

# Run all environment engine unit & integration tests (no DB/network required)
pytest tests/environments -v

# Run Gymnasium environment checker and quick demo script
python -c "
from gymnasium.utils.env_checker import check_env
from app.environments.demo import InventoryCounterEnvironment, InventoryCounterGymEnv

check_env(InventoryCounterGymEnv(capacity=10, max_steps=15))
env = InventoryCounterEnvironment(capacity=10, max_steps=10)
obs, info = env.reset(seed=42)
print('Initial:', obs.model_dump())
print('Step 1:', env.step({'name': 'add_item', 'parameters': {'quantity': 2}}))
print('Finish:', env.step({'name': 'finish', 'parameters': {}}))
"
```

---

## 12. Known Limitations

- Wall-clock execution timeouts are intentionally omitted from `BaseEnvironment`; the future benchmark runner will enforce runtime deadlines.
- Only the minimal `InventoryCounterEnvironment` demonstration domain is implemented; E-commerce, Support, and Project Management simulations and PostgreSQL trajectory persistence are scheduled for subsequent phases.
