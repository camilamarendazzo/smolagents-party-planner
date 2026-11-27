# Party Planner Agents

A showcase project built with [smolagents](https://github.com/huggingface/smolagents). It
combines different types of agents, custom tools and a multi-agent system, all around a
simple party-planning domain. The domain is only an excuse to show the concepts.

## Try it online

**[smolagents-party-planner.vercel.app](https://smolagents-party-planner.vercel.app/)**

![Web console asking to select an agent type: CodeAgent, ToolCallingAgent or Multi-Agent System](docs/screenshot.jpg)

A web console with the same menu as the console app: pick an agent and a scenario, then
watch each Thought, Action and Observation stream in live. It runs on a free model tier
shared by all visitors, so it may ask you to try again later.

## How it fits together

**Single agent:** one agent with all the tools.

```mermaid
flowchart LR
    U([User prompt]) --> A{{"CodeAgent<br/>or ToolCallingAgent"}}
    A --> T1["web_search<br/><i>Tool class</i>"]
    A --> T2["calculate_playlist_length<br/><i>@tool function</i>"]
    A --> T3["party_budget_retriever<br/><i>Tool class + BM25</i>"]
    T3 -.-> D[("data/party_budget/*.txt")]
```

**Multi-agent system:** a manager that delegates to specialised agents.

```mermaid
flowchart LR
    U([User prompt]) --> M{{"Manager<br/><i>CodeAgent</i>"}}
    M -->|task| MA{{"music_agent<br/><i>ToolCallingAgent</i>"}}
    M -->|task| BA{{"budget_agent<br/><i>ToolCallingAgent</i>"}}
    MA --> T1["web_search"]
    MA --> T2["calculate_playlist_length"]
    BA --> T3["party_budget_retriever"]
    T3 -.-> D[("data/party_budget/*.txt")]
```

## Key concepts

| This | vs | That |
|---|---|---|
| **`CodeAgent`**: writes Python code to call tools, so it can compute, loop and combine results in one step | ≠ | **`ToolCallingAgent`**: emits one JSON tool call at a time and cannot run code |
| **`@tool` decorator**: turns a plain function into a tool; its docstring becomes the description (`tools/playlist_length.py`) | ≠ | **`Tool` class**: a subclass with `name`, `description`, `inputs` and `forward()`; useful when the tool needs setup or state (`tools/web_search.py`, `tools/party_budget.py`) |
| **Single agent**: one agent holds every tool and does all the work | ≠ | **Orchestrator**: a manager delegates to agents with their own tools and sees them as tools, picked by `name` and `description` (`agents/`) |
| **Retriever tool**: searches local documents with BM25 keyword matching (`tools/party_budget.py`) | ≠ | **Web search tool**: searches the live web, no API key needed (`tools/web_search.py`) |
| **Default imports**: a `CodeAgent` may only import safe modules such as `math` or `datetime` | ≠ | **`additional_authorized_imports`**: allows extra modules, here `calendar` (`agents/single.py`) |

## Project structure

```
main.py        Console app entry point: menu → build agent → run
menu.py        Interactive console menu
scenarios.py   Test prompts for each concept
models.py      Model provider configuration (Groq or Ollama)
agents/        Single agents, plus the manager with its music and budget agents
tools/         Custom tools
data/          Documents searched by the retriever tool
api/           Web demo backend (Vercel Python functions)
web/           Web demo page (HTML, CSS, JavaScript)
vercel.json    Vercel configuration
```

## Setup

Requires Python 3.11+.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and choose a model provider:

- **Groq** (default, free tier): create a key at https://console.groq.com/keys and set `GROQ_API_KEY`.
- **Ollama** (local): install [Ollama](https://ollama.com), run `ollama pull qwen2.5-coder:7b`
  and set `MODEL_PROVIDER=ollama`.

## Run and test

```bash
python main.py
```

Use the arrow keys to pick an agent type, then a scenario. The console shows each step:
the agent's reasoning, the code or tool calls it makes, and the final answer.

Suggested tests:

| Pick | Scenario | What to look for |
|---|---|---|
| `CodeAgent` | Playlist length → Party end time | The agent imports `calendar` in its own code |
| `ToolCallingAgent` | Party budget → Max guests | JSON tool calls to the retriever, then the answer |
| `CodeAgent` | Party budget → Max guests | Same task, solved by writing Python instead |
| Multi-Agent System | Full dinner plan | The manager calls both agents and combines the results |
| Multi-Agent System | Songs only | The manager calls only `music_agent` |

The free Groq tier limits tokens per minute and per day (200,000), so multi-agent runs
can take a minute or two, and a few dozen runs can use up the day's allowance.

## Web demo

The online version reuses the same agents and tools:

- `api/scenarios.py` lists the agent types and scenarios from `scenarios.py`.
- `api/run.py` runs one of them and streams each step as a JSON line. Helper agents report
  through smolagents step callbacks, so their steps appear inside the manager's.
- `web/` renders the stream as a console, with a keyboard menu that mirrors `menu.py`.

To deploy your own copy, import the repository into [Vercel](https://vercel.com), choose
the "Other" framework preset and add `GROQ_API_KEY` as an environment variable.
