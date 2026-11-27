from smolagents import CodeAgent, Model

from agents.budget import build_budget_agent
from agents.music import build_music_agent

# Extra rules appended to the manager's system prompt
INSTRUCTIONS = (
    "You are a party planner leading a team. Delegate music questions to "
    "music_agent and budgeting rules to budget_agent. Only call a team member if "
    "the request needs it, and call each one only once, asking for everything you "
    "need in a single task. Team members do not see the user's request, so give "
    "each one a clear, self-contained task. Never use time.sleep. "
    "Do the arithmetic yourself in Python using the rule budget_agent returns. "
    "Finish with final_answer: one combined plan that answers every part of the "
    "request. Keep any caveat a team member gives (e.g. songs suggested from its "
    "own knowledge instead of the web)."
)

# Replaces smolagents' default prompt for team members, which asks for a detailed
# three-part report: too many output tokens for free-tier rate limits
CONCISE_REPORT_TEMPLATE = """You're a helpful agent named '{{name}}'.
Your manager gave you this task:
---
{{task}}
---
Call final_answer with a short, factual answer to exactly this task (a few lines
at most). Include only what was asked. If you could not complete it, say briefly
what is missing so your manager can act on it."""


def build_manager(model: Model) -> CodeAgent:
    """Manager agent that delegates to the music and budget agents."""
    team = [build_music_agent(model), build_budget_agent(model)]
    for agent in team:
        agent.prompt_templates["managed_agent"]["task"] = CONCISE_REPORT_TEMPLATE
    return CodeAgent(
        tools=[],  # Works only through its team
        model=model,
        managed_agents=team,
        max_steps=8,
        instructions=INSTRUCTIONS,
        # Team members run inside the manager's code: allow more than the 30s default
        executor_kwargs={"timeout_seconds": 300},
    )
