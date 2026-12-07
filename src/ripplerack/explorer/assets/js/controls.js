// controls.js: the list of components, which is the way in from the keyboard, the search by id,
// the filters by kind and the two zoom buttons. The list and the graph show the same components:
// a filter hides a kind in both, and the search narrows the list.

const LIST_TITLES = { rack: "Racks", server: "Servers", service: "Services", pipeline: "Pipelines" };

function setupControls(page, model, graph, onPick) {
  const list = createList(page.list, model, onPick);
  const shown = { query: "", hidden: new Set() };

  // Show what the search and the filters let through, and say so when that is nothing.
  function refresh() {
    const visible = list.filter((index) => isShown(model.nodes[index], shown));
    page.noMatch.hidden = visible.length > 0;
    graph.hideKinds(shown.hidden);
    return visible;
  }

  page.search.addEventListener("input", () => {
    shown.query = page.search.value.trim().toLowerCase();
    refresh();
  });
  // Enter picks the first component that matches, so typing part of an id and Enter is enough.
  page.search.addEventListener("keydown", (event) => {
    if (event.key !== "Enter") return;
    event.preventDefault();
    const [first] = refresh();
    if (first !== undefined) onPick(first);
  });
  page.filters.addEventListener("change", () => {
    const unchecked = page.filters.querySelectorAll("input[type=checkbox]:not(:checked)");
    shown.hidden = new Set(Array.from(unchecked, (box) => box.value));
    refresh();
  });
  page.zoomIn.addEventListener("click", () => graph.zoomBy(1.25));
  page.zoomOut.addEventListener("click", () => graph.zoomBy(0.8));

  return { mark: list.mark };
}

function isShown(node, shown) {
  return !shown.hidden.has(node.kind) && node.id.toLowerCase().includes(shown.query);
}

// One group per kind, in the order of KINDS, with a button per component.
function createList(container, model, onPick) {
  const buttons = [];
  const groups = [];
  for (const kind of KINDS) {
    const members = model.nodes.flatMap((node, index) => (node.kind === kind ? [index] : []));
    if (!members.length) continue;
    const items = element("ul", "component-items");
    for (const index of members) {
      buttons[index] = listButton(model.nodes[index], index);
      const item = element("li");
      item.append(buttons[index]);
      items.append(item);
    }
    const group = element("div", "component-group");
    group.append(element("h3", "", LIST_TITLES[kind]), items);
    container.append(group);
    groups.push({ group, members });
  }
  container.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-index]");
    if (button) onPick(Number(button.dataset.index));
  });

  let marked = null;
  function mark(index) {
    if (marked !== null) buttons[marked].removeAttribute("aria-current");
    marked = index;
    if (index !== null) buttons[index].setAttribute("aria-current", "true");
  }

  // Hide the components that do not pass, and a group left empty; the rest, in the list's order.
  function filter(passes) {
    const visible = [];
    for (const { group, members } of groups) {
      const kept = members.filter(passes);
      for (const index of members) buttons[index].parentElement.hidden = !kept.includes(index);
      group.hidden = !kept.length;
      visible.push(...kept);
    }
    return visible;
  }

  return { mark, filter };
}

function listButton(node, index) {
  const button = element("button", "component");
  button.type = "button";
  button.dataset.index = String(index);
  button.append(element("span", `swatch swatch-${node.kind}`), element("span", "component-id", node.id));
  return button;
}
