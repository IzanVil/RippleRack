// graph.js: draws the graph from the layer and row Python gave each component, and marks a
// selection on it. Layer is the column, row the height; edges run left to right, in the direction
// an impact travels. The drawing is aria-hidden: the list and the panel say the same in text.

const GEOMETRY = {
  column: 216,
  row: 58,
  width: 168,
  height: 36,
  margin: 28,
  labelChars: 20,
  minScale: 0.35,
  maxScale: 2,
  // The first scale fits the width, but not below this, where the labels stop being readable.
  readableScale: 0.85,
};

// Relations that come from the infrastructure; the explicit dependencies are drawn dashed.
const STRUCTURAL = new Set(["hosts", "runs", "feeds"]);

function drawGraph(svg, viewport, model, onPick) {
  const make = (tag, attributes = {}) => {
    const element = document.createElementNS(svg.namespaceURI, tag);
    for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, String(value));
    return element;
  };

  const spots = placeNodes(model);
  const size = canvasSize(spots);
  svg.setAttribute("viewBox", `0 0 ${size.width} ${size.height}`);

  const edgeLayer = make("g", { class: "edges" });
  const nodeLayer = make("g", { class: "nodes" });
  svg.append(edgeLayer, nodeLayer);
  const edgeEls = model.edges.map((edge) => edgeLayer.appendChild(drawEdge(make, model, spots, edge)));
  const nodeEls = model.nodes.map((node, index) => nodeLayer.appendChild(drawNode(make, node, index, spots[index])));
  const badges = nodeEls.map((element) => element.querySelector(".distance"));

  svg.addEventListener("click", (event) => {
    const node = event.target.closest("g.node");
    if (node) onPick(Number(node.dataset.index));
  });

  let scale = Math.min(1, Math.max(GEOMETRY.readableScale, viewport.clientWidth / size.width));
  applyScale();

  function applyScale() {
    svg.setAttribute("width", Math.round(size.width * scale));
    svg.setAttribute("height", Math.round(size.height * scale));
  }

  function highlight(index) {
    for (const element of nodeEls) element.classList.remove("is-selected", "is-affected", "is-upstream");
    for (const element of edgeEls) element.classList.remove("is-ripple", "is-upstream");
    svg.classList.toggle("has-selection", index !== null);
    if (index === null) return;
    nodeEls[index].classList.add("is-selected");
    const reached = new Set([index]);
    for (const hit of model.impactOf(index)) {
      nodeEls[hit.index].classList.add("is-affected");
      badges[hit.index].textContent = String(hit.distance);
      reached.add(hit.index);
    }
    model.edges.forEach(([source, target], edge) => {
      if (reached.has(source) && reached.has(target) && target !== index) edgeEls[edge].classList.add("is-ripple");
    });
    for (const above of model.dependsOn(index)) {
      nodeEls[above.index].classList.add("is-upstream");
      edgeEls[above.edge].classList.add("is-upstream");
    }
  }

  // Scroll the viewport just enough to show the component, without moving the page.
  function reveal(index) {
    const spot = spots[index];
    const box = {
      left: spot.x * scale,
      top: spot.y * scale,
      right: (spot.x + GEOMETRY.width) * scale,
      bottom: (spot.y + GEOMETRY.height) * scale,
    };
    if (box.left < viewport.scrollLeft || box.right > viewport.scrollLeft + viewport.clientWidth) {
      viewport.scrollLeft = (box.left + box.right - viewport.clientWidth) / 2;
    }
    if (box.top < viewport.scrollTop || box.bottom > viewport.scrollTop + viewport.clientHeight) {
      viewport.scrollTop = (box.top + box.bottom - viewport.clientHeight) / 2;
    }
  }

  // Zoom around the centre of what is on screen.
  function zoomBy(factor) {
    const centreX = (viewport.scrollLeft + viewport.clientWidth / 2) / scale;
    const centreY = (viewport.scrollTop + viewport.clientHeight / 2) / scale;
    scale = Math.min(GEOMETRY.maxScale, Math.max(GEOMETRY.minScale, scale * factor));
    applyScale();
    viewport.scrollLeft = centreX * scale - viewport.clientWidth / 2;
    viewport.scrollTop = centreY * scale - viewport.clientHeight / 2;
  }

  function hideKinds(hidden) {
    for (const kind of KINDS) svg.classList.toggle(`hide-${kind}`, hidden.has(kind));
  }

  return { highlight, reveal, zoomBy, hideKinds };
}

// Where each component goes, in drawing units. Short columns are centred on the tallest one.
function placeNodes(model) {
  const rowsPerLayer = new Map();
  for (const node of model.nodes) rowsPerLayer.set(node.layer, (rowsPerLayer.get(node.layer) || 0) + 1);
  const tallest = Math.max(1, ...rowsPerLayer.values());
  return model.nodes.map((node) => ({
    x: GEOMETRY.margin + node.layer * GEOMETRY.column,
    y: GEOMETRY.margin + (node.row + (tallest - rowsPerLayer.get(node.layer)) / 2) * GEOMETRY.row,
  }));
}

function canvasSize(spots) {
  const right = Math.max(0, ...spots.map((spot) => spot.x));
  const bottom = Math.max(0, ...spots.map((spot) => spot.y));
  return {
    width: right + GEOMETRY.width + GEOMETRY.margin,
    height: bottom + GEOMETRY.height + GEOMETRY.margin,
  };
}

function drawNode(make, node, index, spot) {
  const { width, height } = GEOMETRY;
  const group = make("g", { class: `node kind-${node.kind}`, "data-index": index });
  const title = make("title");
  title.textContent = `${node.id} (${node.kind})`;
  const label = make("text", { class: "label", x: spot.x + width / 2, y: spot.y + height / 2 });
  label.textContent = shortLabel(node.id);
  const badge = make("circle", { class: "distance-dot", cx: spot.x + width - 2, cy: spot.y + 2, r: 9 });
  const distance = make("text", { class: "distance", x: spot.x + width - 2, y: spot.y + 2 });
  group.append(title, shape(make, node.kind, spot.x, spot.y, width, height), label, badge, distance);
  return group;
}

// One outline per kind, so the kind reads without colour: racks square, servers rounded,
// services as pills, pipelines as hexagons.
function shape(make, kind, x, y, width, height) {
  if (kind === "pipeline") {
    const cut = 12;
    const points = [
      [x + cut, y], [x + width - cut, y], [x + width, y + height / 2],
      [x + width - cut, y + height], [x + cut, y + height], [x, y + height / 2],
    ];
    return make("polygon", { class: "shape", points: points.map((point) => point.join(",")).join(" ") });
  }
  const radius = { rack: 2, server: 7, service: height / 2 }[kind] ?? 7;
  return make("rect", { class: "shape", x, y, width, height, rx: radius });
}

function drawEdge(make, model, spots, [source, target, relation]) {
  const from = spots[source];
  const to = spots[target];
  const x1 = from.x + GEOMETRY.width;
  const y1 = from.y + GEOMETRY.height / 2;
  const x2 = to.x;
  const y2 = to.y + GEOMETRY.height / 2;
  const bend = Math.max(24, (x2 - x1) / 2);
  const kinds = `from-${model.nodes[source].kind} to-${model.nodes[target].kind}`;
  const style = STRUCTURAL.has(relation) ? "" : " is-explicit";
  const group = make("g", { class: `edge ${kinds}${style}` });
  const title = make("title");
  title.textContent = `${model.nodes[source].id} to ${model.nodes[target].id} (${relation})`;
  const line = make("path", { class: "line", d: `M${x1} ${y1} C${x1 + bend} ${y1} ${x2 - bend} ${y2} ${x2} ${y2}` });
  const head = make("path", { class: "head", d: `M${x2} ${y2} L${x2 - 8} ${y2 - 4.5} L${x2 - 8} ${y2 + 4.5} Z` });
  group.append(title, line, head);
  return group;
}

function shortLabel(id) {
  return id.length > GEOMETRY.labelChars ? `${id.slice(0, GEOMETRY.labelChars - 1)}…` : id;
}
