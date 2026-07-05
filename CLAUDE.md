# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Robotouille is a Gym-based benchmark environment for testing LLM agent planning (synchronous, asynchronous, and multi-agent long-horizon cooking tasks). Under the hood it's a custom PDDL-like STRIPS planner (`backend/`) driving a Pygame-rendered kitchen simulation, exposed as a `gym.Env` with a text observation/action space so LLM agents can play it.

Paper: https://arxiv.org/pdf/2502.05227

## Setup

```sh
pip install -e .
pip install -e agents/prompt_builder/gpt-cost-estimator
```

API keys for LLM agents (OpenAI/Gemini/Anthropic) are loaded via `direnv` from an `.envrc` based on `.envrctemplate`.

## Running

Entry point is `main.py`, driven by Hydra config (`conf/config.yaml` composes `game`, `llm`, `evaluation` groups; `conf/experiments/` holds full experiment configs). Overrides use `++key=value` (existing key) or `+key=value` (new key).

```sh
# Play as a human in an existing environment (JSON files under environments/env_generator/examples/)
python main.py ++game.environment_name=high_level_lettuce_burger

# Procedurally generate a variant of that environment from a seed
python main.py ++game.environment_name=high_level_lettuce_burger ++game.seed=42

# Run a registered LLM agent experiment (agent names are in agents/__init__.py NAME_TO_AGENT)
python main.py +experiments=ReAct/synchronous/last-reasoning-action-mpc

# Override the LLM model for an experiment
python main.py +experiments=IO/synchronous/io ++llm.llm_model=gemini-1.5-flash
```

Human play controls: click to move/pick up/place/stack/unstack, `e` to cut/cook at the relevant station, `space` to no-op/wait.

Programmatic use:
```python
from robotouille import run_robotouille
run_robotouille("original", "human", max_steps=10)
```

## Tests

There is no pytest/CI harness — tests are standalone scripts run as modules from the repo root, asserting invariants and printing state as they go:

```sh
python -m backend.tests.pred_test
python -m backend.tests.action_test
python -m backend.tests.delayed_sfx_test
python -m backend.tests.rep_sfx_test
```

`backend/tests/test_envs.py` and `backend/tests/test_procedural.py` are smoke tests that shell out to `python main.py ++game.environment_name=<name>` for every example/procedural environment to check nothing crashes on load — run them directly with `python -m backend.tests.test_envs` (they don't take individual test selectors; edit the `ALL_TESTS` dict in the file to narrow scope).

## Architecture

### Backend planning engine (`backend/`)
A STRIPS-like domain/state engine, independent of Gym/Pygame:
- `Domain` — object types, predicate definitions, action definitions (loaded from `domain/robotouille.json` via `domain/domain_builder.py`).
- `Predicate` / `Object` — typed ground facts and typed entities.
- `Action` — preconditions + immediate effects + `special_effects`.
- `SpecialEffect` (`backend/special_effect.py`, subclasses in `backend/special_effects/`) — effects that don't fit simple immediate STRIPS effects: `delayed_effect` (e.g. cooking takes N steps), `repetitive_effect` (action must be repeated, e.g. cutting), `creation_effect`/`deletion_effect` (spawn/remove objects, e.g. soup ingredients merging into a new object), `conditional_effect`.
- `State` — holds the full predicate table (all ground predicates, most false), objects, goal (a disjunction of conjunctions — see below), and applies actions via `state.step(...)`, resolving special effects each tick.

Goals are stored as `List[List[Predicate]]`: the outer list is a disjunction (any one satisfies the goal), letting e.g. "use either patty" be expressed without picking a specific object ahead of time.

### Environment construction (`environments/`, `domain/`)
- `domain/robotouille.json` — the actual PDDL-equivalent domain definition (predicates/actions available in the game); `domain/input_json` /`domain/domain_builder.py` compiles it into `Domain`/`Action`/`Predicate` objects.
- `environments/env_generator/examples/*.json` — hand-authored environment/problem definitions (stations, items, players, goal) organized under `synchronous/`, `asynchronous/`, `multi_agent/`, plus standalone examples like `original`, `kitchen`. This JSON format is documented in `environments/env_generator/README.md`.
- `environments/env_generator/builder.py` — turns an environment JSON into a fully-specified problem (assigns unique object names/IDs, builds initial predicates) consumed by `domain/domain_builder.build_state` (in `robotouille/env.py`).
- `environments/env_generator/procedural_generator.py` — given an environment JSON + seed, randomizes item/station placement (and player positions) while guaranteeing solvability; `noisy_randomization` mode preserves the original JSON's object states/stacking so a known solution plan still works, only object names shift.
- `environments/env_generator/object_enums.py` — canonical item/station names; JSON files can use the literal words `item`/`station` as wildcards.

### Gym environment (`robotouille/`)
- `robotouille/env.py` — `RobotouilleEnv(gym.Env)`. Builds the `State` from domain+environment JSON, exposes a `LanguageSpace` (subclass of `gym.spaces.Text`) as both observation and action space: observations are natural-language descriptions of the state (object-by-object predicate descriptions + valid actions + goal text), generated via `LanguageSpace.state_to_language_description`.
- `robotouille/robotouille_env.py` — `create_robotouille_env(...)`: loads the environment JSON, optionally procedurally generates it, builds the renderer layout, loads `domain/robotouille.json`, and constructs `RobotouilleEnv`.
- `robotouille/robotouille_simulator.py` — `run_robotouille(environment_name, agent_name, **kwargs)`, the main game loop used by both human play and agent evaluation (handles action queuing for multi-step agent proposals, video recording, stochastic perturbation, retry/reset logic for agents that signal failure).

### Rendering (`renderer/`)
`RobotouilleRenderer`/`RobotouilleCanvas` read `renderer/configuration/robotouille_config.json` (documented in `renderer/configuration/README.md`) to map game objects/predicates to Pygame sprites/tilesets — this is the layer to touch when adding new visual assets or item states, not the backend logic.

### Agents (`agents/`)
`agents/__init__.py`'s `NAME_TO_AGENT` dict registers agents by name (used by `game.agent_name` in Hydra configs and referenced by the `human` special-case in the simulator). Includes `human` (Pygame input), LLM baselines (`IO_agent`, `IOCoT_agent`, `ReAct_agent`, `Reflexion_agent`) driven by prompts under `agents/prompt_builder/` and `agents/in_context_examples/`, and `bfs_agent` (classical search — currently slow, see issue #38). New agents should be added to this dict.

`agents/prompt_builder/` version-controls prompts as YAML under `sandbox/` → compiled into `prompts/` via `builder_script.py`; `prompt_script.py` lets you interactively test a compiled prompt. See `agents/prompt_builder/README.md` and `PROMPTS.md`.

### Hydra config (`conf/`)
`conf/config.yaml` composes `game` (agent/environment/seed/render/recording options — see `conf/game/base_game.yaml` for all fields and defaults), `llm` (model, prompt, in-context example settings), and `evaluation` (batch-running multiple environments/seeds, used by `main.py`'s `evaluate()` path vs. its default `play()` path). `conf/experiments/` holds full override sets for reproducing paper experiments.

### PDDLGym (`pddlgym/`)
A vendored PDDLGym fork used to translate Robotouille into PDDL domain/problem files. Currently broken (see issue #37) — don't assume it's wired up to the main simulation loop.
