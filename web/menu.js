// A questionary-style menu: arrow keys move the ❯, Enter selects, Esc goes back.

let menuCount = 0;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

/**
 * Ask one question inside the console.
 * Resolves with { value, label, line } (line is the answered summary node),
 * or with null when the visitor presses Esc to go back.
 */
export function ask(host, question, options, canGoBack) {
  return new Promise((resolve) => {
    const id = `menu-${++menuCount}`;
    const block = el("div", "menu");
    const title = el("p", "question", question);
    const list = el("ul");
    const keys = el("p", "keys", `↑/↓ move   Enter select${canGoBack ? "   Esc back" : ""}`);
    let active = 0;

    title.id = `${id}-question`;
    Object.assign(list, { tabIndex: 0 });
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-labelledby", title.id);

    const items = options.map((option, index) => {
      const item = el("li", "", option.label);
      item.id = `${id}-${index}`;
      item.setAttribute("role", "option");
      item.addEventListener("click", () => finish(option));
      list.append(item);
      return item;
    });

    function highlight(index) {
      active = (index + items.length) % items.length;
      items.forEach((item, i) => item.setAttribute("aria-selected", String(i === active)));
      list.setAttribute("aria-activedescendant", items[active].id);
      items[active].scrollIntoView({ block: "nearest" });
    }

    function finish(option) {
      if (!option) {
        block.remove();
        return resolve(null);
      }
      const line = el("p", "answered", `${question} `);
      line.append(el("span", "answer", option.label));
      block.replaceWith(line);
      resolve({ ...option, line });
    }

    list.addEventListener("keydown", (event) => {
      const moves = { ArrowDown: active + 1, ArrowUp: active - 1, Home: 0, End: items.length - 1 };
      if (event.key in moves) highlight(moves[event.key]);
      else if (event.key === "Enter") finish(options[active]);
      else if (event.key === "Escape" && canGoBack) finish(null);
      else return;
      event.preventDefault();
    });

    block.append(title, list, keys);
    host.append(block);
    highlight(0);
    list.focus({ preventScroll: true });
    block.scrollIntoView({ block: "end" });
  });
}

// A "Press Enter to ..." line: a real button, so Enter, Space, click and tap all work
export function pressEnter(host, text) {
  return new Promise((resolve) => {
    const button = el("button", "again", text);
    button.type = "button";
    button.append(el("span", "cursor"));
    button.addEventListener("click", () => {
      button.remove();
      resolve();
    });
    host.append(button);
    button.focus({ preventScroll: true });
    button.scrollIntoView({ block: "end" });
  });
}
