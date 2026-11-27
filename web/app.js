import { ask, pressEnter } from "./menu.js";
import { Renderer } from "./render.js";

const consoleEl = document.getElementById("console");
const renderer = new Renderer(consoleEl, document.getElementById("status"));
let catalog = {};

function line(className, text) {
  const node = Object.assign(document.createElement("p"), { className, textContent: text });
  consoleEl.append(node);
  return node;
}

const toOptions = (items, label, value) => items.map((item) => ({ label: label(item), value: value(item) }));

// The same steps as the console app's menu (menu.py); Esc goes back one step
async function chooseScenario() {
  const answers = [];
  const back = () => answers.pop()?.line.remove();
  for (;;) {
    if (answers.length === 0) {
      const agents = toOptions(Object.entries(catalog), ([, info]) => info.label, ([key]) => key);
      answers.push(await ask(consoleEl, "Step 1 - Select an agent type:", agents, false));
      continue;
    }
    const agent = answers[0].value;
    const scenarios = catalog[agent].scenarios;
    if (agent === "multi") {
      const options = toOptions(scenarios, (s) => s.description, (s) => s.id);
      const pick = await ask(consoleEl, "Step 2 - Select a scenario:", options, true);
      if (pick) return { agent, scenario: pick.value };
      back();
      continue;
    }
    if (answers.length === 1) {
      const groups = [...new Set(scenarios.map((s) => s.group))];
      const pick = await ask(consoleEl, "Step 2 - Select a tool type:", toOptions(groups, (g) => g, (g) => g), true);
      if (pick) answers.push(pick);
      else back();
      continue;
    }
    const inGroup = scenarios.filter((s) => s.group === answers[1].value);
    if (inGroup.length === 1) return { agent, scenario: inGroup[0].id }; // Nothing to choose: skip step 3
    const options = toOptions(inGroup, (s) => s.description, (s) => s.id);
    const pick = await ask(consoleEl, "Step 3 - Select a scenario:", options, true);
    if (pick) return { agent, scenario: pick.value };
    back();
  }
}

// The server sends one JSON event per line, as each step happens
async function* readEvents(response) {
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const text of lines) if (text.trim()) yield JSON.parse(text);
  }
}

async function run({ agent, scenario }) {
  const output = Object.assign(document.createElement("div"), { className: "run" });
  consoleEl.append(output);
  renderer.reset(output, agent, catalog[agent].label);
  try {
    const response = await fetch(`/api/run?${new URLSearchParams({ agent, scenario })}`);
    if (!response.ok) throw new Error(`the server answered ${response.status}`);
    for await (const event of readEvents(response)) renderer.handle(event);
  } catch (error) {
    renderer.handle({ type: "fatal", text: `The run stopped (${error.message}). Try again later.` });
  } finally {
    renderer.done();
  }
}

async function start() {
  line("command", "python main.py");
  try {
    const response = await fetch("/api/scenarios");
    if (!response.ok) throw new Error(response.statusText);
    catalog = await response.json();
  } catch {
    line("fatal", "The scenarios could not be loaded. Reload the page to try again.");
    return;
  }
  for (;;) {
    await run(await chooseScenario());
    await pressEnter(consoleEl, "Press Enter to run another scenario");
    line("command", "python main.py");
  }
}

// Clicking anywhere in the console returns focus to the active prompt, like a terminal
consoleEl.addEventListener("click", (event) => {
  if (event.target === consoleEl) consoleEl.querySelector("[role=listbox], .again")?.focus();
});

start();
