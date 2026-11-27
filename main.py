from agents import build_agent, build_manager
from menu import MULTI_AGENT, select_agent_type, select_scenario
from models import build_model

# Provider and model are configured in .env (see models.py)
model = build_model()


if __name__ == "__main__":
    agent_cls = select_agent_type()
    prompt = select_scenario(agent_cls) if agent_cls else None
    if not prompt:
        print("Nothing selected. Bye!")
    elif agent_cls == MULTI_AGENT:
        build_manager(model).run(prompt)
    else:
        build_agent(agent_cls, model).run(prompt)
