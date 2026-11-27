from smolagents import CodeAgent, ToolCallingAgent

from agents import build_manager
from menu import MULTI_AGENT, select_agent_type, select_scenario
from models import build_model
from tools import (
    KeylessWebSearchTool,
    PartyBudgetRetrieverTool,
    calculate_playlist_length,
)

# Provider and model are configured in .env (see models.py)
model = build_model()

TOOLS = [KeylessWebSearchTool(), calculate_playlist_length, PartyBudgetRetrieverTool()]


def build_agent(agent_type: type) -> CodeAgent | ToolCallingAgent:
    """Instantiate the chosen agent class with the shared tools and model."""
    if agent_type is CodeAgent:
        # Only CodeAgent runs Python; calendar is not in smolagents' default imports
        return CodeAgent(
            tools=TOOLS, model=model, additional_authorized_imports=["calendar"]
        )
    return ToolCallingAgent(tools=TOOLS, model=model)


if __name__ == "__main__":
    agent_cls = select_agent_type()
    prompt = select_scenario(agent_cls) if agent_cls else None
    if not prompt:
        print("Nothing selected. Bye!")
    elif agent_cls == MULTI_AGENT:
        build_manager(model).run(prompt)
    else:
        build_agent(agent_cls).run(prompt)
