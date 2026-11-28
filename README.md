# CraftRelay

CraftRelay coordinates teams of language-model agents in a shared crafting world. Agents plan from local observations and memory. A shared board tracks team progress, and a repair controller can reassign work when plans stall. The default task is to mine a diamond.

## System components

- **Multi-Agent Crafter (MAC)**: a shared, partially observable Crafter environment with configurable agent counts.
- **LLM agents**: agents generate structured plans and actions from their observations and memory. Agents are built on the [AgentScope](https://github.com/agentscope-ai/agentscope) framework.
- **Adaptive knowledge-graph memory**: agents maintain episodic, semantic, procedural, and long-term memory.
- **Structured cooperation**: agents coordinate resource collection, crafting, and resource sharing.
- **Experiment tooling**: CSV statistics, visual observations, multi-view GUI, plots, and optional video generation.

The default task is to collect a diamond. This requires the usual dependency chain: wood, workbench, wooden pickaxe, stone, stone pickaxe, coal/iron, furnace, iron pickaxe, and finally diamond.

## Project layout

```text
.
|-- crafter/                   # Multi-Agent Crafter environment and rendering
|-- memory_system/             # AgentScope agent, LLM integration, memory, knowledge graph, planning
|-- GUI/                       # Standalone HumanAgent GUI variants
|-- scripts/                   # Environment / LLM smoke checks and Qwen helper scripts
|-- descriptions/              # Prompts and environment descriptions
|-- icons/                     # Plot and GUI assets
|-- run.py                     # Main headless experiment entry point
|-- run_cube.py                # COOP2 CUBE runner using the same review controller
|-- third_party/coop2_cube/     # Pinned upstream CUBE rules and MIT license
|-- run_gui_multi_view.py      # Multi-view interactive GUI entry point
|-- plot.py                    # Experiment-statistics plotting helpers
|-- make_video_from_results.py # Video generation from saved agent frames
|-- requirements.txt           # Windows-friendly Python dependencies
|-- environment-win.yml        # Recommended minimal Conda environment definition
`-- environment.yml            # Full exported Conda environment specification
```

## Requirements

- Windows, Linux, or macOS with Conda (tested workflow uses Windows)
- Python 3.10
- An LLM provider account: Azure OpenAI, OpenAI, or Qwen/DashScope
- A display environment for GUI mode (`pygame`)

## Installation

The recommended setup is the small, platform-friendly environment definition:

```powershell
conda env create -f environment-win.yml
conda activate mcrafter
```

If `mcrafter` already exists, update its Python dependencies after pulling changes:

```powershell
conda run -n mcrafter python -m pip install -r requirements.txt
conda run -n mcrafter python -m pip check
conda run -n mcrafter python scripts\smoke_agentscope.py
```

Alternatively, use the full exported environment when it matches your platform:

```powershell
conda env create -f environment.yml
conda activate mcrafter
```

## Configure an LLM provider

Copy the template and set one provider's credentials. Never commit `.env` or API-key files.

```powershell
Copy-Item .env.example .env
```

The runtime reads environment variables. If your shell does not automatically load `.env`, set the variables in the shell/session that starts Python.

### Qwen / DashScope example

```dotenv
LLM_PROVIDER=qwen
QWEN_API_KEY=your-api-key
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_CHAT_MODEL=qwen3.7-plus
QWEN_EMBEDDING_MODEL=text-embedding-v4
```

Azure OpenAI and OpenAI examples are provided in [.env.example](.env.example).

Validate the provider configuration before launching a full experiment:

```powershell
python scripts\check_llm_config.py
python scripts\smoke_llm.py --mode both
```

`smoke_llm.py` makes real provider requests when configuration is present, so it may incur API usage.

If your Qwen credentials are in the local CSV supported by the Windows launcher, it loads them into the child process automatically:

```powershell
.\scripts\run_with_qwen.ps1 -PythonArgs @("scripts\smoke_llm.py", "--mode", "both", "--strict")
.\scripts\run_with_qwen.ps1 -PythonArgs @("run.py", "--agent_num", "2", "--step_num", "2", "--results_dir", "results\agentscope_smoke", "--no_plot")
```

The launcher runs from the project directory, streams progress, and returns Python's exit code.

### Other vendors and named model profiles

`LLM_PROVIDER=compatible` targets any OpenAI-compatible chat endpoint (DeepSeek, Kimi, GLM, OpenAI) with `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_CHAT_MODEL`. Such endpoints return JSON that is validated locally and retried with the error (`LLM_JSON_MODE=json_object`). `EMBEDDING_API_KEY`, `EMBEDDING_BASE_URL` and `EMBEDDING_MODEL` send embedding calls to a separate endpoint, so chat models can change while the embedding model stays fixed. `LLM_GENERATE_KWARGS` adds JSON request fields such as temperature to every chat call.

For experiments, use the named profiles in [config/model_profiles.json](config/model_profiles.json) instead of setting variables by hand. The file holds model names, endpoints and prices; keys stay in environment variables, `local_config/api_keys.json`, or the existing Qwen CSV.

```powershell
python scripts\run_with_model.py --profile qwen        # print the resolved configuration, no keys
python scripts\run_with_model.py --profile kimi run.py --condition A --step_num 20 --results_dir results\trial_kimi --no_plot
python scripts\run_experiments.py --model_profiles qwen deepseek --conditions A B C --seeds 4 --dry_run
```

## Run a crafting experiment

Start with a short run and a dedicated output directory:

```powershell
python run.py --agent_num 1 --step_num 10 --results_dir results\smoke --no_plot
```

Run a six-agent crafting experiment:

```powershell
python run.py --agent_num 6 --step_num 350 --results_dir results\craftrelay_6_agents
```

This defaults to condition C: legality repair, automatic progress repair, prestaging, and the shared team board. Use `--condition A` for the per-agent planning baseline with the common execution guard. A configured LLM provider is required because the agents call the selected model during planning and communication. For a quick demonstration or debugging run, reduce `--step_num` and use `--no_plot`.

Useful command-line options:

| Option | Default | Description |
| --- | ---: | --- |
| `--agent_num` | `6` | Number of agents in the shared environment. |
| `--step_num` | `350` | Maximum number of environment steps per round. |
| `--num_of_turn` | `1` | Number of simulation rounds. |
| `--coordination_mode` | `repair` | `off`: original planning; `diagnose`: report checks; `repair`: targeted replanning and holding unresolved immediate operations. |
| `--repair_rounds` | `2` | Maximum extra targeted replanning rounds per cycle: `0`, `1`, or `2`. |
| `--condition` | `C` | Current presets: A (baseline planning), B (legality repair), C (automatic progress repair and board), H (human review). |
| `--scope_mode` | `auto` | Verified legality repair: `off`, `auto`, or `human`; set by the condition. |
| `--scope_max_agents` | none | Cap K on AI agents a repair may change. Default: no cap; the search deepens by agent count and keeps the scope that covers the most targets with the fewest agents. Separate from repair rounds and review capacity. |
| `--review_max_agents` | `2` | Most agents one human review may open. A smallest sufficient repair above this skips review and uses the automatic fallback. |
| `--results_dir` | `results` | Directory for CSV statistics and observations. Use a unique directory per experiment. |
| `--save_global_maps` | off | Save complete world-map screenshots under `<results_dir>/global_maps`. |
| `--global_map_start` | `0` | First step to save when `--save_global_maps` is enabled. |
| `--global_map_unit` | `8` | Pixels per map cell in saved complete world-map screenshots. |
| `--no_plot` | off | Skip the plot displayed after a run. Useful for headless runs. |
| `--human_agents` | empty | Comma-separated IDs of human-controlled agents, such as `0,2`. |

Each run writes per-round statistics and appends combined statistics to `all_rounds_stats.csv` within the chosen results directory. Use a new `--results_dir` for each experiment to avoid combining independent runs.

Agent observations and knowledge graphs are also saved under `<results_dir>/agent_<id>`. Runs with multiple rounds put these agent folders under `<results_dir>/round_<n>`.

### Save the complete map near the final mining steps

The normal observations are each agent's local view plus inventory. To save the full 64×64 world map, including terrain, resources, players, and other objects, enable global-map capture. For the previously successful 150-step run, save from step 130 onward:

```powershell
python run.py --agent_num 6 --step_num 150 --num_of_turn 1 --results_dir results\qwen37_plus_20260526_agent_6a_150s_with_global_map --save_global_maps --global_map_start 130 --global_map_unit 8 --no_plot
```

The generated files are named `global_map_step_0130.png`, `global_map_step_0131.png`, and so on, under `<results_dir>/global_maps`. Because the LLM can produce nondeterministic responses, a rerun may complete at a different step; saving from step 130 captures the actual final phase of that rerun.

## Run the multi-view GUI

```powershell
python run_gui_multi_view.py --agent_num 4 --step_num 150 --fps 5
```

To control selected agents manually:

```powershell
python run_gui_multi_view.py --human_agents 0,2 --agent_num 4 --step_num 150
```

Controls:

- `v`: switch between single-agent, multi-agent, and overview modes
- `l`: switch multi-view layout (horizontal, vertical, grid)
- `0`-`9`: select the followed agent in single-view mode
- `h`: enter HumanAgent action input mode when HumanAgents are enabled
- `p`: pause or resume the simulation
- `Esc`: quit

## AgentScope integration

The agent layer runs on [AgentScope](https://github.com/agentscope-ai/agentscope) 1.0:

- The tested dependency set pins `agentscope==1.0.21`, `mcp==1.30.0`, and `openai==1.109.1`. Older OpenAI SDK versions such as 1.66.3 lack the stable `chat.completions.parse` method used by AgentScope for structured output.
- `memory_system/agent.py`: `Agent` subclasses AgentScope's `AgentBase`. Its async `reply` is one planning step: it receives the step context as a `Msg` and returns a `Msg` whose `metadata` holds the structured plan (`ResponseEvent`).
- Both synchronous planning and the multi-agent scheduler validate the returned message's metadata, including any changes made by AgentScope reply hooks.
- `memory_system/llm_api.py`: chat and embedding calls go through AgentScope's `OpenAIChatModel` and `OpenAITextEmbedding` for all three providers (Azure OpenAI, OpenAI, Qwen/DashScope OpenAI-compatible endpoint). Prompts are AgentScope `Msg` objects with text and image blocks, formatted by `OpenAIChatFormatter`.
- `utils.py`: all agents that need a new plan in a step reply concurrently with `asyncio.gather`. The simulation loop and GUI stay synchronous and call into AgentScope through `run_async`.
- `run_async` rejects synchronous calls from its own event loop to prevent deadlocks. Async AgentScope code should use `await aget_completion(...)` directly. `LLM_MAX_RETRIES` must be at least 1.

Crafter, agent memory and knowledge-graph logic, and collaboration-context construction remain project components. AgentScope supplies the agent lifecycle, messages, formatters, and model adapters; provider environment variables remain the same.

## Cooperation checks and targeted repair

`memory_system/coordination.py` checks each agent's submitted plan against submitted observations and inventories. Recipes come directly from `crafter/data.yaml`. The current MA-Crafter implementation covers:

- Crafting materials and facilities in the actual 3x3 neighborhood, including diagonals.
- Placement materials, target terrain, and occupancy.
- Collection tool requirements and valid `do` targets.
- Share recipients and stock, with valid planned transfers applied in execution order before checking primitive-action prerequisites. Sharing has no distance requirement in this environment.
- Future collection-tool dependencies for `Navigator`. Missing a tool does not make movement illegal. Choosing the same material as another agent is not itself a conflict.

Checks return `satisfied`, `violated`, or `unknown`. Missing observations stay unknown. A teammate's planned facility is not treated as already built. The checker reads the provided observations near each agent and does not query additional simulator state. It does not predict complete future trajectories or implement CUBE constraints.

In `repair` mode, concrete violations are sent to affected AI agents and inventory holders who could help. They replan concurrently from the same observation snapshot, for at most two extra rounds. Rules do not rewrite plans directly. Existing valid navigation is not repeatedly replanned on every movement step just because a future tool is missing.

After the limit, operations with verified unmet immediate prerequisites are held as `noop`, and the agent replans on the next step. Future navigation dependencies and unknown checks do not hold movement. Held candidates are not added to execution memory/history; only the final accepted planning response is consolidated. The shared thinking processor also supplies these checks to the existing GUI callers.

A failed repair reply keeps the last valid candidate; the error is logged and included in the next repair round if budget remains. It does not add extra repair rounds or interrupt other agents.

```powershell
python scripts\smoke_coordination.py
python run.py --agent_num 2 --step_num 10 --coordination_mode repair --repair_rounds 2 --results_dir results\repair_smoke --no_plot
```

Use `--condition A` for planning with common execution protection, or `--condition B` to add at most two targeted replanning rounds. The headless runner applies the same immediate-prerequisite guard in every condition, including A (diagnosis only). The lower-level coordination API retains its opt-in guard parameter for existing GUI callers.

Each headless run saves `coordination.jsonl` under its round's output directory, with plans, per-rule checks, replanned agents, and held agents. Its `step` follows the runner's existing zero-based observation index. Repair rounds count planning revisions; provider/API retry settings are separate. Terminal headless steps do not request new plans or repairs.

### Verified legality fallback

After targeted replanning, `memory_system/repair_scopes.py` searches finite one-step joint edits. A witness must produce the target event and preserve verified work outside the edited scope. Selection maximizes target coverage, then minimizes edited agents and fields. Sharing is projected before primitive actions, with stock consumed in execution order.

The search uses submitted observations. Missing facts remain unknown; future trajectories, survival and later autonomous-object effects are outside the one-step guarantee. `--scope_mode auto` verifies and commits a witness; `human` asks at critical moments and otherwise uses the same fallback. The execution guard remains common to all conditions.

## Current mechanisms and results

The four running conditions are A, B, C and H. **A-1 is a saved result label within condition A**, not another runtime preset. The retained results table contains A-1 and the latest completed B, C and H records: [latest results](docs/experiment_tables_2026-11-17.md).

| Condition | Behavior |
| --- | --- |
| A | Per-agent planning with common execution protection; records problems without extra repair |
| B | A plus up to two targeted replanning rounds and verified legality fallback S |
| C | B plus automatic progress repair, locked tasks, prestaging and the shared team board |
| H | C plus human review at critical moments; otherwise the automatic behavior of C |

Progress options use fixed templates for supply, reassignment, gathering and building nearby. Same-step options are verified exactly; walking options carry estimates and run as locked tasks without LLM calls until release. The latest implementation protects critical materials, counts incoming supplies once, ignores stale goals of locked agents, and does not charge an executor already doing the milestone as a diverted agent.

Prestaging sends a free agent to distant materials before its tool exists, using actual routes to avoid duplicate dispatch. When H asks who collects, a prestaged agent already at the material keeps waiting there until the answer; the rest of the team continues working.

The shared team board broadcasts each agent's own status, inventory, local sightings and work, plus the team's milestone ledger. It adds no global-map observations. `--team_board auto` enables it in C and H.

Human review uses `choice`, `unknown` and `stalled` signals. Progress choices ask only when the top two options change different agents and are nearly tied. The default stall window is 10% of the step limit, and the same problem has a 10-step review cooldown. `--review_trigger all` is available for practice. There is no per-episode request budget.

Legality reviews hold only their edit scope and dependencies, show deletion-minimal evidence, and always recheck replies against the current state, reusing an unchanged sufficient certificate when possible. Progress reviews leave the team running, recompute the chosen option on reply, and close if the milestone is reached first. Scope size and review size remain separate: search is uncapped by default; one legality review opens at most two agents.

```powershell
# Default full automatic system
python run.py --condition C --agent_num 6 --step_num 350 --seed 4 --results_dir results\auto --no_plot

# Current human-review system
python run.py --condition H --review_max_agents 2 --results_dir results\human --no_plot

# Preview all four conditions without model calls
python scripts\run_experiments.py --conditions A B C H --seeds 4 5 6 --dry_run

# Pipeline check; replies are labelled scripted
python scripts\run_experiments.py --conditions B C H --seeds 4 --step_num 10 --reviewer scripted --results_dir results\pipeline

# Replay saved failures with the current joint verifier
python scripts\evaluate_frozen_scopes.py --input results\pipeline
```

Every episode records its configuration, mechanism version, source hashes, model usage and execution events. The batch runner exports episode metrics and retains failed runs. Existing result directories and their original condition labels are preserved. Old review strategies and experiment variants have been removed from the current entry points; earlier planning notes are in `docs/archive/`.

The [experiment design](docs/experiment_design_2026-11-19.md) defines both tables. The main suite runs A, B, C and H. The ablation suite runs four variants of C, disabling legality repair, prestaging, the shared board or the LLM. Table 2 reuses condition B for the comparison with both progress repair and the board disabled.

Implementation: [current framework](docs/implementation_2026-11-16.md), [progress repair](docs/progress_repair_design_2026-11-18.md), [review protocol](docs/review_protocol_2026-11-18.md).

### CUBE transfer check

`third_party/coop2_cube` contains the actual [COOP2 environment source](https://github.com/HappyEureka/coop2-llm-mas), pinned in `UPSTREAM.json`, with its MIT license. The package entry point is trimmed; the environment and task rules are unchanged. The adapter reconstructs its transition model from public agent/block observations and checks simultaneous force, collision and delivery using those rules.

```powershell
python run_cube.py --condition B --agent_num 3 --grid_size 9 --block_specs 2:1 --step_num 30 --results_dir results\cube --no_plot
python scripts\run_experiments.py --environment cube --conditions A B C H --agent_num 3 --grid_size 9 --block_specs 2:1 --seeds 4 5 6 --step_num 30 --dry_run
```

The CUBE planner is an AgentScope agent with a small action schema. It uses the common bounded review/commit protocol and CUBE-specific push diagnostics; it does not import Crafter's crafting goals. Neither environment adapter promises general multi-step planning or future unobserved outcomes.

Implementation and validation details: [completed framework](docs/implementation_2026-11-16.md).

## Verification without an LLM

Run the complete mechanism suite without provider calls:

```powershell
python -B -m unittest discover -s scripts -p "smoke_*.py"
```

Check the AgentScope integration without credentials or LLM API requests. The check uses local mock HTTP responses with the real AgentScope model adapters, message formatter, and agents:

```powershell
python scripts\smoke_agentscope.py
```

It checks OpenAI/Azure/Qwen chat and embeddings, multimodal messages, reply hooks, concurrent planning, skipped agents, failure isolation, JSON correction, and the async bridge. It does not check provider connectivity or model availability; use `smoke_llm.py --mode both --strict` for those checks.

Use the environment smoke test to verify Crafter, rendering dependencies, and multi-agent stepping without sending an API request:

```powershell
python scripts\smoke_env.py --agent_num 2 --step_num 5 --results_dir results\env_smoke
```

## Results, plots, and videos

The main runner produces CSV statistics in the supplied output directory. It opens a comparison plot unless `--no_plot` is supplied.

To make a video from saved `agent_<id>` frame folders:

```powershell
python make_video_from_results.py --results_dir results\your_run --output_dir videos --multi_panel --fps 5
```

`plot.py` contains reusable plotting functions. The main runner invokes `Plotter` automatically after a run unless disabled with `--no_plot`.

## Troubleshooting

| Symptom | Resolution |
| --- | --- |
| `LLMConfigurationError` or authentication failure | Check the provider variables in `.env` / the active shell, then run `python scripts\check_llm_config.py`. |
| GUI does not open | Activate `mcrafter`, install dependencies from `requirements.txt`, and run in a desktop session with `pygame` support. |
| Slow or costly runs | Test with `--agent_num 1 --step_num 10 --no_plot` first. LLM calls can take time and incur provider charges. |
| Mixed or unexpected CSV results | Use a fresh `--results_dir` for each experiment. |
| `ModuleNotFoundError: No module named 'agentscope'` | Run `conda run -n mcrafter python -m pip install -r requirements.txt` and launch the project with the `mcrafter` interpreter. |
| `ImportError: cannot import name 'streamablehttp_client'` when importing `agentscope` | Install the pinned MCP 1.x dependency with `python -m pip install -r requirements.txt`. |
| `AttributeError: 'AsyncCompletions' object has no attribute 'parse'` | Update the OpenAI SDK using `python -m pip install -r requirements.txt`, then run `python scripts\smoke_agentscope.py`. |
| No model response | Check network access, API quota, selected model/deployment name, and provider timeout/retry settings. |

## Source credits

The Crafter environment and agent code are adapted from [13RENDA/Mcrafter_LLM_Agent](https://github.com/13RENDA/Mcrafter_LLM_Agent). See the [source checkout notes](DOWNLOAD_NOTES.md) for included components. The CUBE environment is distributed with its [upstream source record](third_party/coop2_cube/UPSTREAM.json) and [MIT license](third_party/coop2_cube/LICENSE).
