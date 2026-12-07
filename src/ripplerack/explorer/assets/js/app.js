// app.js: puts the parts together. It keeps which component is selected, mirrors it in the address
// (#kafka) so that a link can open the page on it, and tells screen readers what changed. If
// anything fails the explorer is hidden again and the list for readers without JavaScript stays.

const page = {
  explorer: document.getElementById("explorer"),
  summary: document.getElementById("summary"),
  list: document.getElementById("component-list"),
  search: document.getElementById("search"),
  noMatch: document.getElementById("no-match"),
  filters: document.getElementById("filters"),
  zoomIn: document.getElementById("zoom-in"),
  zoomOut: document.getElementById("zoom-out"),
  viewport: document.getElementById("viewport"),
  svg: document.getElementById("graph"),
  panel: document.getElementById("panel"),
  status: document.getElementById("status"),
};

try {
  start(createModel(JSON.parse(document.getElementById("page-data").textContent)));
  document.documentElement.classList.add("js-ready");
} catch (error) {
  page.explorer.hidden = true;
  throw error;
}

function start(model) {
  // Shown before drawing: the graph takes its first scale from the width of its viewport.
  page.explorer.hidden = false;
  page.summary.textContent = summaryLine(model);
  const graph = drawGraph(page.svg, page.viewport, model, (index) => select(index));
  const controls = setupControls(page, model, graph, (index) => select(index));

  function select(index, updateAddress = true) {
    graph.highlight(index);
    controls.mark(index);
    if (index === null) {
      showOverview(page.panel, model);
      page.status.textContent = "No component selected.";
    } else {
      showComponent(page.panel, model, index, (other) => select(other));
      graph.reveal(index);
      page.status.textContent = statusLine(model, index);
    }
    if (updateAddress) writeAddress(index === null ? null : model.nodes[index].id);
  }

  window.addEventListener("hashchange", () => select(model.indexOf(readAddress()), false));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !event.target.closest("input")) select(null);
  });
  select(model.indexOf(readAddress()), false);
}

function summaryLine(model) {
  return `${counted(model.nodes.length, "component")} and ${counted(model.edges.length, "edge")}.`;
}

function statusLine(model, index) {
  const count = model.impactOf(index).length;
  const id = model.nodes[index].id;
  if (!count) return `${id} selected: nothing else goes down.`;
  return `${id} selected: ${counted(count, "component")} ${goDown(count)} with it.`;
}

// The id in the address, or null when there is none or it is not valid percent-encoding.
function readAddress() {
  const hash = window.location.hash.slice(1);
  if (!hash) return null;
  try {
    return decodeURIComponent(hash);
  } catch {
    return null;
  }
}

function writeAddress(id) {
  const { pathname, search } = window.location;
  const address = id === null ? pathname + search : `#${encodeURIComponent(id)}`;
  try {
    window.history.replaceState(null, "", address);
  } catch {
    // Some browsers refuse it for a file opened from disk; the selection works all the same.
  }
}
