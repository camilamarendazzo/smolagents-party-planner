// Turns streamed agent events into readable Thought -> Action -> Observation output.

const EMPTY_THOUGHT = {
  tool: "None. A ToolCallingAgent replies with a tool call only.",
  code: "Not written for this step.",
};

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function row(kind, label, text) {
  const node = el("div", `row ${kind}`);
  node.append(el("span", "label", label), el("pre", "", text));
  return node;
}

function formatTool(tool, args) {
  const parts = Object.entries(args || {}).map(([key, value]) => `${key}=${JSON.stringify(value)}`);
  return `${tool}(${parts.join(", ")})`;
}

export class Renderer {
  constructor(scroller, status) {
    this.scroller = scroller;
    this.status = status;
    this.nests = {};
    this.thinking = el("p", "thinking");
  }

  // Each run writes into its own container inside the console
  reset(root, agentType, agentLabel) {
    const shortName = agentLabel.split(" (")[0];
    Object.assign(this, { root, agentType, shortName, nests: {}, start: performance.now() });
    this.working(agentType === "multi" ? "manager" : "agent");
    this.status.textContent = "Run started.";
  }

  name(agent) {
    return agent === "agent" ? this.shortName : agent;
  }

  // Keeps the console pinned to the newest line unless the reader scrolled up
  add(node, agent) {
    const { scrollHeight, scrollTop, clientHeight } = this.scroller;
    const atBottom = scrollHeight - scrollTop - clientHeight < 80;
    (this.nests[agent] || this.root).append(node);
    if (this.thinking.isConnected) this.root.append(this.thinking);
    if (atBottom) this.scroller.scrollTop = this.scroller.scrollHeight;
  }

  working(agent) {
    this.thinking.textContent = `${this.name(agent)} is working`;
    this.thinking.append(el("span", "cursor"));
    this.root.append(this.thinking);
  }

  finish(node, message) {
    this.thinking.remove();
    this.add(node);
    this.status.textContent = message;
  }

  handle(event) {
    const { type, agent, text } = event;
    if (type === "task") {
      this.add(row("task", "Task", text));
    } else if (type === "step") {
      const header = el("p", "step", `${this.name(agent)}, step ${event.number}`);
      const seconds = Math.round((performance.now() - this.start) / 1000);
      header.append(el("span", "time", `${seconds}s`));
      this.add(header, agent);
      this.working(agent);
    } else if (type === "thought") {
      const usesToolCalls = this.agentType === "tool" || agent in this.nests;
      const node = row("thought", "Thought", text || EMPTY_THOUGHT[usesToolCalls ? "tool" : "code"]);
      if (!text) node.classList.add("empty");
      this.add(node, agent);
    } else if (type === "action") {
      this.add(row("action", "Action", event.kind === "code" ? text : formatTool(event.tool, event.args)), agent);
      if (event.tool === "final_answer" && agent in this.nests) this.working("manager");
    } else if (type === "observation") {
      this.add(row("observation", "Observation", text), agent);
    } else if (type === "error") {
      this.add(row("error", "Error", text), agent);
    } else if (type === "delegate") {
      const block = el("div", "handoff");
      block.append(el("p", "handoff-title", `manager hands off to ${agent}`), el("p", "handoff-task", `Task: ${event.task}`));
      this.add(block);
      this.nests[agent] = block;
      this.working(agent);
      this.status.textContent = `${agent} started.`;
    } else if (type === "final") {
      const box = el("div", "final");
      box.append(el("p", "final-label", "Final answer"), el("p", "", text));
      this.finish(box, "Final answer ready.");
    } else if (type === "fatal") {
      this.finish(el("p", "fatal", text), text);
    }
  }

  done() {
    this.thinking.remove();
  }
}
