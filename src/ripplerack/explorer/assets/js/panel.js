// panel.js: what the page says about the selected component, or about the datacenter when nothing
// is selected. Every text of the YAML goes in with textContent, never as markup.

function element(tag, className, text) {
  const made = document.createElement(tag);
  if (className) made.className = className;
  if (text !== undefined) made.textContent = text;
  return made;
}

function showOverview(panel, model) {
  const description = model.datacenter.description;
  panel.replaceChildren(
    element("h2", "panel-title", "Pick a component"),
    element("p", "lead", "Select one in the graph or in the list to see what it depends on and what goes down with it."),
    ...(description ? [element("p", "description", description)] : []),
    element("p", "muted", `${countByKind(model)}.`),
  );
}

function showComponent(panel, model, index, onPick) {
  const node = model.nodes[index];
  const title = element("h2", "panel-title", node.id);
  title.tabIndex = -1;
  const pick = (target) => {
    onPick(target);
    panel.querySelector(".panel-title").focus();
  };
  panel.replaceChildren(
    title,
    element("p", "kind-line", whereItLives(node)),
    ...(node.details.description ? [element("p", "description", node.details.description)] : []),
    facts(node),
    ...(node.kind === "pipeline" ? [schemaDetails(node.details.schema)] : []),
    dependsOnSection(model, index, pick),
    impactSection(model, index, pick),
  );
}

function whereItLives(node) {
  const details = node.details;
  switch (node.kind) {
    case "server":
      return `Server in ${details.rack}`;
    case "service":
      return `Service on ${details.server}, in ${details.rack}`;
    case "pipeline":
      return `Pipeline running on ${details.runsOn}`;
    default:
      return "Rack";
  }
}

// The facts of each kind, as [name, value] rows.
const FACTS = {
  rack: (details) => [["Power capacity", `${number(details.powerCapacityKw)} kW`]],
  server: (details) => [
    ["CPU", counted(details.cpuCores, "core")],
    ["Memory", `${number(details.memoryGb)} GB`],
    ["Power", `${number(details.powerKw)} kW`],
  ],
  service: (details) => [
    ["CPU", counted(details.cpuCores, "core")],
    ["Memory", `${number(details.memoryGb)} GB`],
  ],
  pipeline: (details) => pipelineFacts(details),
};

function facts(node) {
  const list = element("dl", "facts");
  for (const [name, value] of FACTS[node.kind](node.details)) {
    list.append(element("dt", "", name), element("dd", "", value));
  }
  return list;
}

function pipelineFacts(details) {
  const rows = details.inputs.map((input) => [
    "Reads",
    `${input.pipeline} (${input.fields === null ? "every field" : counted(input.fields.length, "field")})`,
  ]);
  const flow = details.flow;
  if (flow.arrival !== null) rows.push(["Arrival", `${number(flow.arrival)} records/s`]);
  if (flow.throughput !== null) rows.push(["Throughput", `${number(flow.throughput)} records/s`]);
  if (flow.latency !== null) rows.push(["Latency", `${number(flow.latency)} s`]);
  if (flow.outputRatio !== null) rows.push(["Output ratio", number(flow.outputRatio)]);
  return rows;
}

function schemaDetails(schema) {
  const box = element("details", "schema");
  box.append(element("summary", "", `Schema ${schema.name} ${schema.version}, ${counted(schema.fields.length, "field")}`));
  const list = element("ul", "fields");
  for (const field of schema.fields) {
    const item = element("li");
    item.append(element("code", "", field.name), ` ${field.type}${field.nullable ? ", nullable" : ""}`);
    if (field.values) item.append(` (${field.values.map((value) => JSON.stringify(value)).join(", ")})`);
    if (field.description) item.append(element("span", "muted", ` ${field.description}`));
    list.append(item);
  }
  box.append(list);
  return box;
}

function dependsOnSection(model, index, pick) {
  const above = model.dependsOn(index);
  const section = element("section", "relations");
  section.append(element("h3", "", "Depends on"));
  if (!above.length) {
    section.append(element("p", "muted", "Nothing: it is at the top of the graph."));
    return section;
  }
  const list = element("ul", "links");
  for (const { index: other, relation } of above) {
    const item = element("li");
    item.append(componentButton(model, other, pick), element("span", "muted", ` ${relation}`));
    list.append(item);
  }
  section.append(list);
  return section;
}

function impactSection(model, index, pick) {
  const hits = model.impactOf(index);
  const section = element("section", "impact");
  section.append(element("h3", "", "If it changes or fails"));
  if (!hits.length) {
    section.append(element("p", "muted", "Nothing else goes down."));
    return section;
  }
  section.append(element("p", "impact-count", `${counted(hits.length, "component")} ${goDown(hits.length)}.`));
  const byDistance = new Map();
  for (const hit of hits) byDistance.set(hit.distance, [...(byDistance.get(hit.distance) || []), hit]);
  for (const [distance, group] of byDistance) {
    section.append(element("h4", "", `${counted(distance, "step")} away`));
    const list = element("ul", "links");
    for (const hit of group) {
      const item = element("li");
      const path = hit.path.map((step) => model.nodes[step].id).join(" → ");
      item.append(componentButton(model, hit.index, pick), element("span", "path", path));
      list.append(item);
    }
    section.append(list);
  }
  return section;
}

function componentButton(model, index, pick) {
  const button = element("button", "component-link", model.nodes[index].id);
  button.type = "button";
  button.addEventListener("click", () => pick(index));
  return button;
}
