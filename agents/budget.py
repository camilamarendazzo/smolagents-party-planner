from smolagents import Model, ToolCallingAgent

from tools import PartyBudgetRetrieverTool

# Read by the manager to decide when to call this agent
DESCRIPTION = (
    "Party budget specialist. Ask it for the rule to work out the maximum plate "
    "price, the maximum number of guests, or the total budget needed, or for tips "
    "to reduce food costs. It returns the rule from the knowledge base; it does "
    "not do the calculation for you."
)

# Extra rules appended to this agent's system prompt
INSTRUCTIONS = (
    "Search the party budgeting knowledge base and return the exact rule (with its "
    "example) that answers the task. Do not invent rules or do the calculation."
)


def build_budget_agent(model: Model) -> ToolCallingAgent:
    """Helper agent that looks up budgeting rules."""
    return ToolCallingAgent(
        tools=[PartyBudgetRetrieverTool()],
        model=model,
        max_steps=4,
        name="budget_agent",
        description=DESCRIPTION,
        instructions=INSTRUCTIONS,
    )
