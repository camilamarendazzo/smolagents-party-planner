from typing import NamedTuple


class Scenario(NamedTuple):
    description: str
    prompt: str
    code_only: bool = False  # Needs Python execution: hidden for ToolCallingAgent


# Single-agent scenarios grouped by the tool concept they exercise
SCENARIOS = {
    "Suggest playlist - web search tool with Tool class (KeylessWebSearchTool)": [
        Scenario(
            "Search the web for dinner party songs",
            "Search the web for the best 10 songs for an elegant dinner party and "
            "list their titles and artists.",
        ),
    ],
    "Playlist length - custom tool with @tool decorator": [
        Scenario(
            "Songs for a cocktail party",
            "How many songs should I include in a playlist for a cocktail party?",
        ),
        Scenario(
            "Party end time (uses calendar import)",
            "We're throwing a birthday party on the last Saturday of December 2026, "
            "starting at 21:00. Each song is 3 minutes long and we play the ideal "
            "number of songs for a birthday party. On what date, and at what time, "
            "will the party finish?",
            code_only=True,
        ),
    ],
    "Party budget - retriever tool with Tool class": [
        Scenario(
            "Max plate price (budget + guests)",
            "Check the party budgeting knowledge base for how to work out the maximum "
            "plate price, then apply it: I have a budget of 500 for food and 20 guests.",
        ),
        Scenario(
            "Max guests (budget + plate price)",
            "Check the party budgeting knowledge base for how to work out the maximum "
            "number of guests, then apply it: my budget is 600 and each plate costs 35.",
        ),
        Scenario(
            "Budget needed (guests + plate price)",
            "Check the party budgeting knowledge base for how to work out the total "
            "budget needed, then apply it: I'm inviting 40 guests and each plate "
            "costs 18.5.",
        ),
        Scenario(
            "Tips to reduce costs",
            "What does the party budgeting knowledge base recommend to reduce food "
            "costs and stay within budget?",
        ),
    ],
}

# Manager + helper agents: each scenario checks a different delegation pattern
MULTI_AGENT_SCENARIOS = [
    Scenario(
        "Full dinner plan (both agents + web search)",
        "I'm hosting an elegant dinner party for 20 guests with a food budget of 500. "
        "What is the maximum price per plate, how many songs should the playlist "
        "have, and which songs do you suggest?",
    ),
    Scenario(
        "Guests and playlist size (both agents, no song list)",
        "I am throwing a cocktail party. My food budget is 600 and each plate costs "
        "35. How many guests can I invite, and how many songs should the playlist "
        "have?",
    ),
    Scenario(
        "Songs only (should call just the music agent)",
        "Suggest songs for an elegant dinner party.",
    ),
]

# Agent types offered by the web demo, labelled as in the console menu: {key: label}
AGENT_TYPES = {
    "code": "CodeAgent (writes Python code)",
    "tool": "ToolCallingAgent (JSON tool calls)",
    "multi": "Multi-Agent System (manager + music and budget agents)",
}


def scenarios_for(agent: str) -> dict[str, tuple[str, Scenario]]:
    """Scenarios an agent type can run, keyed by a stable id: {id: (group, scenario)}."""
    if agent == "multi":
        return {str(i): ("Multi-agent", s) for i, s in enumerate(MULTI_AGENT_SCENARIOS)}
    return {
        f"{g}-{i}": (group, scenario)
        for g, (group, items) in enumerate(SCENARIOS.items())
        for i, scenario in enumerate(items)
        if agent == "code" or not scenario.code_only
    }
