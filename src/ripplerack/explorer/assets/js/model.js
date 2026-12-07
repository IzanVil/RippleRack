// model.js: reads the data Python wrote into the page. It rebuilds paths from the stored parents
// and indexes the edges; it never searches the graph, so it can only say what the CLI says. It also
// says how counts are written, so that the list, the panel and the status say them alike.

const KINDS = ["rack", "server", "service", "pipeline"];

function createModel(raw) {
  const nodes = raw.nodes;
  const byId = new Map(nodes.map((node, index) => [node.id, index]));
  const incoming = nodes.map(() => []);
  const outgoing = nodes.map(() => []);
  raw.edges.forEach(([source, target, relation], edge) => {
    incoming[target].push({ index: source, relation, edge });
    outgoing[source].push({ index: target, relation, edge });
  });

  // The blast radius of a component, closest first, each with its whole path from it.
  function impactOf(index) {
    const paths = new Map([[index, [index]]]);
    return raw.impact[index].map(([target, distance, parent]) => {
      const path = [...paths.get(parent), target];
      paths.set(target, path);
      return { index: target, distance, path };
    });
  }

  return {
    datacenter: raw.datacenter,
    tool: raw.tool,
    nodes,
    edges: raw.edges,
    indexOf: (id) => (byId.has(id) ? byId.get(id) : null),
    impactOf,
    dependsOn: (index) => incoming[index],
    usedBy: (index) => outgoing[index],
  };
}

// "2 racks, 3 servers, 5 services and 4 pipelines": how many of each kind there are.
function countByKind(model) {
  const parts = KINDS.map((kind) => {
    const count = model.nodes.filter((node) => node.kind === kind).length;
    return count ? counted(count, kind) : null;
  }).filter(Boolean);
  return parts.length > 1 ? `${parts.slice(0, -1).join(", ")} and ${parts.at(-1)}` : parts.join("");
}

// How the page writes a number: at most two decimals, and no trailing zeros.
function number(value) {
  return String(Math.round(value * 100) / 100);
}

// "1 core", "8 cores": a count and the word, in the singular only for one.
function counted(value, word) {
  return `${number(value)} ${word}${value === 1 ? "" : "s"}`;
}

function goDown(count) {
  return count === 1 ? "goes down" : "go down";
}
