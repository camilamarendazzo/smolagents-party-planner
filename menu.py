import questionary
from smolagents import CodeAgent, ToolCallingAgent

from scenarios import MULTI_AGENT_SCENARIOS, SCENARIOS

MULTI_AGENT = "multi_agent"  # Menu value for the manager option (not an agent class)


def _select(message: str, options: list[tuple[str, object]]):
    """Arrow-key menu over (title, value) pairs plus Exit; returns the value or None."""
    choices = [questionary.Choice(title=title, value=value) for title, value in options]
    # Empty-string value: questionary falls back to the title when value is None
    choices.append(questionary.Choice(title="Exit", value=""))
    # .ask() returns None if the user presses Ctrl+C
    return questionary.select(message, choices=choices).ask() or None


def select_agent_type() -> type | str | None:
    """Step 1: choose the agent class, or the multi-agent system."""
    return _select(
        "Step 1 - Select an agent type:",
        [
            ("CodeAgent (writes Python code)", CodeAgent),
            ("ToolCallingAgent (JSON tool calls)", ToolCallingAgent),
            ("Multi-Agent System (manager + music and budget agents)", MULTI_AGENT),
        ],
    )


def select_scenario(agent_cls: type | str) -> str | None:
    """Steps 2 and 3: choose the tool type, then one of its prompts for this agent."""
    if agent_cls == MULTI_AGENT:
        # The team uses every tool, so skip the tool type step
        options = [(s.description, s.prompt) for s in MULTI_AGENT_SCENARIOS]
        return _select("Step 2 - Select a scenario:", options)
    tool_title = _select(
        "Step 2 - Select a tool type:", [(title, title) for title in SCENARIOS]
    )
    if not tool_title:
        return None
    prompts = [
        (scenario.description, scenario.prompt)
        for scenario in SCENARIOS[tool_title]
        if agent_cls is CodeAgent or not scenario.code_only
    ]
    if len(prompts) == 1:
        return prompts[0][1]  # Nothing to choose: skip step 3
    return _select("Step 3 - Select a scenario:", prompts)
