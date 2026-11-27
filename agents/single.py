from smolagents import CodeAgent, Model, ToolCallingAgent

from tools import KeylessWebSearchTool, PartyBudgetRetrieverTool, calculate_playlist_length


def build_agent(agent_type: type, model: Model) -> CodeAgent | ToolCallingAgent:
    """Single agent of the chosen class, with every tool."""
    tools = [KeylessWebSearchTool(), calculate_playlist_length, PartyBudgetRetrieverTool()]
    if agent_type is CodeAgent:
        # Only CodeAgent runs Python; calendar is not in smolagents' default imports
        return CodeAgent(
            tools=tools, model=model, additional_authorized_imports=["calendar"]
        )
    return ToolCallingAgent(tools=tools, model=model)
