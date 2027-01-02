# Output formats

RippleRack prints human-friendly tables by default. For CI and other tooling, the
commands below can emit **JSON** instead. This page is the reference for that JSON:
its conventions, its stability guarantees, the error documents and the exit codes. The
graph can also be drawn as a [Mermaid diagram](#mermaid), with or without the impact of
a change highlighted, or written as an [HTML page](#html-page) to explore in a browser, and
`diff` and `impact` can write a [Markdown report](#markdown) to paste in the comment of a
pull request. [RippleRack in CI](ci.md) puts them to work.

| command                                   | JSON                               |
|-------------------------------------------|------------------------------------|
| `ripplerack impact ... --format json`     | [impact document](#impact)         |
| `ripplerack diff BASE HEAD --format json` | [diff document](#diff)             |
| `ripplerack simulate ... --format json`   | [simulate document](#simulate)     |
| `ripplerack graph ... -F json`            | [graph export](#graph-json-export) |

`ripplerack import` writes YAML, not JSON: see [import.md](import.md).

## Conventions

These rules apply to **every** JSON document RippleRack produces.

1. **Keys are camelCase**, always: `schemaVersion`, `brokenConsumers`,
   `dataSchemaVersion`. There is no mixed style. A test walks every document and
   fails on any other spelling.
2. **Enumerated values are lowercase**: single words (`critical`, `major`,
   `pipeline`) or snake_case (`field_removed`, `at_risk`, `file_not_found`).
   Values that *name something from your YAML file*, such as a field or component
   id, keep the exact spelling used in the file.
3. **Every document has an envelope** (below), so a consumer can identify what it
   is reading and which contract it follows.
4. **Output is deterministic.** Equal inputs produce byte-identical output: lists
   have a documented order, objects have a fixed key order, the text is indented
   with two spaces, is pure ASCII (non-ASCII characters are escaped as `\uXXXX`)
   and ends with a newline.
5. **`message` fields are for humans.** Their wording can change at any time. Branch
   on `code`, `kind`, `level`, `severity` and `status`, never on `message`.
6. **`null` means "not applicable"**, for example `field` on a change that is not
   tied to a single field.

### Envelope

| key             | type    | description |
|-----------------|---------|-------------|
| `schemaVersion` | integer | Version of **this JSON contract** (currently `1`). Not the version of any data schema. |
| `tool`          | object  | `{"name": "ripplerack", "version": "<release>"}` |
| `command`       | string  | The command that produced the document: `impact`, `diff` or `simulate`. |

### Stability policy

`schemaVersion` only changes when the contract changes in a way that can break a
consumer:

* **Does not bump it:** adding a key to an object, adding a new `error.code`,
  `warnings[].code` or `changes[].kind`. Consumers must **ignore unknown keys** and
  treat unknown codes and kinds generically.
* **Bumps it:** removing or renaming a key, changing a type or the meaning of a
  value, changing the order guarantees, or adding a value to a *closed*
  enumeration: `severity`, `level`, `status`, component `kind` and dependency `kind`.

The `version` inside `tool` changes with every release and carries no contract
meaning.

> Data schema versions are always called `version`, `oldVersion`, `newVersion`,
> `suggestedVersion` or `dataSchemaVersion`. The name `schemaVersion` is reserved for the
> contract version in the envelope. The next section explains the difference.

## `schemaVersion` and `dataSchemaVersion`

Two version numbers in the output have similar names but version different things. They
are set by different parties, change for different reasons and never influence each other.

| | `schemaVersion` | `dataSchemaVersion` |
|---|---|---|
| **What it versions** | The JSON contract: the shape of the documents RippleRack prints (keys, types, what the values mean, ordering). | Your data: the version of the schema that a pipeline produces. |
| **Who sets it** | RippleRack. It is fixed by the release you run. | You, as `schema.version` of the pipeline in the datacenter file. RippleRack only reads and reports it. |
| **Format** | Integer: `1`. | String `MAJOR.MINOR.PATCH`: `"1.2.0"`. |
| **Where it appears** | At the root of every [envelope](#envelope) document. | On pipeline nodes of the [graph export](#graph-json-export). |
| **Goes up when** | RippleRack changes the JSON contract in a way that can break a consumer (see the [stability policy](#stability-policy)). | You change what a pipeline produces and bump its version. The [SemVer rules](concepts.md#schema-semver-rules) say how far: patch, minor or major. |
| **Does not change when** | Your datacenter or your schemas change, or RippleRack only adds a key or an error code. | RippleRack's JSON contract changes. |

The impact document reports data versions too, under other names: `schema.oldVersion`,
`schema.newVersion` and `schema.suggestedVersion`. They are data versions, not contract
versions. A third number, `tool.version`, is the release of RippleRack itself; it changes
with every release and has no contract meaning.

### They are independent

| What happens | `schemaVersion` | Data versions |
|---|---|---|
| You rename a field and bump the pipeline from `1.2.0` to `2.0.0` | stays `1` | `dataSchemaVersion` is `"2.0.0"` once the file is updated; an impact run reports `oldVersion` `1.2.0` and `newVersion` `2.0.0` |
| You propose a schema that removes a field but still declares `1.2.1` | stays `1` | `newVersion` is `1.2.1`, as declared; `versionConsistent` is `false` and `suggestedVersion` is `2.0.0` |
| You upgrade RippleRack to a release that only adds keys or error codes | stays `1` | unchanged |
| A release renames or removes a key, or changes what a value means | becomes `2` | unchanged: they still come from your file |

The names never overlap either: `schemaVersion` appears only at the root of a document and
`dataSchemaVersion` only on graph nodes, and the test suite checks all of this
(`tests/test_versions.py`).

### Reading them in a script

```bash
# Refuse a JSON contract this script was not written for
jq -e '.schemaVersion == 1' impact.json > /dev/null || { echo "unsupported contract" >&2; exit 1; }

# The data versions: before, after, and the version the change requires
jq -r '.schema | "\(.oldVersion) -> \(.newVersion) (required: \(.suggestedVersion))"' impact.json

# The version of the schema each pipeline produces today
ripplerack graph dc.yaml -F json | jq -r '.nodes[] | select(.kind == "pipeline") | "\(.id) \(.dataSchemaVersion)"'
```

## Impact

`ripplerack impact FILE --pipeline ID --schema NEW_SCHEMA --format json`

```json
{
  "schemaVersion": 1,
  "tool": { "name": "ripplerack", "version": "0.2.7" },
  "command": "impact",
  "datacenter": "mini-datacenter",
  "pipeline": "orders-ingest",
  "severity": "critical",
  "schema": {
    "name": "orders",
    "oldVersion": "1.2.0",
    "newVersion": "2.0.0",
    "level": "major",
    "suggestedVersion": "2.0.0",
    "versionConsistent": true,
    "changes": [
      {
        "kind": "field_removed",
        "level": "major",
        "field": "amount",
        "message": "field 'amount' removed",
        "breaksReaders": true
      }
    ]
  },
  "brokenConsumers": [
    {
      "pipeline": "customer-360",
      "fields": ["amount"],
      "changes": [{ "kind": "field_removed", "field": "amount" }]
    }
  ],
  "atRisk": ["api", "dashboard", "revenue-daily"],
  "affected": [
    {
      "id": "customer-360",
      "kind": "pipeline",
      "distance": 1,
      "path": ["orders-ingest", "customer-360"],
      "status": "broken"
    }
  ],
  "summary": { "affected": 5, "broken": 2, "atRisk": 3, "breakingChanges": 2 }
}
```

(Abbreviated; see [`tests/golden/`](../tests/golden) for complete documents.)

### Top-level keys

| key               | type    | description |
|-------------------|---------|-------------|
| `datacenter`      | string  | `name` of the datacenter file. |
| `pipeline`        | string  | The pipeline whose schema changes. |
| `severity`        | string  | Overall severity: `none`, `low`, `medium`, `high` or `critical` (ascending). |
| `schema`          | object  | The schema comparison, below. |
| `brokenConsumers` | array   | Direct consumers that read a field broken by the change. Sorted by `pipeline`. |
| `atRisk`          | array   | Ids of components downstream of a broken consumer. Sorted. |
| `affected`        | array   | Every component reachable from the pipeline. Sorted by `distance`, then `id`. |
| `summary`         | object  | Counts: `affected`, `broken`, `atRisk`, `breakingChanges`. |

How severity is derived is explained in [concepts.md](concepts.md#impact-severity).

### `schema`

| key                 | type    | description |
|---------------------|---------|-------------|
| `name`              | string  | Name of the current schema. |
| `oldVersion`        | string  | Version in the datacenter file. |
| `newVersion`        | string  | Version declared by the new schema. |
| `level`             | string  | Required bump: `none`, `patch`, `minor` or `major`. |
| `suggestedVersion`  | string  | `oldVersion` bumped by `level`. |
| `versionConsistent` | boolean | `false` when `newVersion` is lower than `suggestedVersion`, for example a breaking change shipped as a patch. |
| `changes`           | array   | Sorted by `level` (major first), then `field`, then `kind`. |

Each entry of `changes`:

| key            | type           | description |
|----------------|----------------|-------------|
| `kind`         | string         | `field_added`, `field_removed`, `type_changed`, `nullability_changed`, `values_changed`, `description_changed` or `fields_reordered`. |
| `level`        | string         | `patch`, `minor` or `major`. |
| `field`        | string \| null | The field concerned; `null` for `fields_reordered`. |
| `message`      | string         | Human-readable description. |
| `breaksReaders`| boolean        | Whether consumers that read this field break. |

### `brokenConsumers[]` and `affected[]`

| key        | type     | description |
|------------|----------|-------------|
| `pipeline` | string   | The broken consumer. |
| `fields`   | string[] | Fields it reads that the change breaks. Sorted. |
| `changes`  | object[] | `{kind, field}` pairs responsible. |

| key        | type     | description |
|------------|----------|-------------|
| `id`       | string   | Component id. |
| `kind`     | string   | `rack`, `server`, `service` or `pipeline`. |
| `distance` | integer  | Hops from the changed pipeline. |
| `path`     | string[] | Shortest path from the pipeline to this component, both ends included. |
| `status`   | string   | `broken` (a direct consumer that breaks), `at_risk` (downstream of a broken consumer) or `affected` (reachable, but not known to break). |

## Diff

`ripplerack diff BASE HEAD --format json` compares two datacenter files. `BASE` is the
"before" and `HEAD` the "after".

```json
{
  "schemaVersion": 1,
  "tool": { "name": "ripplerack", "version": "0.2.7" },
  "command": "diff",
  "base": { "name": "mini-datacenter" },
  "head": { "name": "mini-datacenter" },
  "severity": "high",
  "summary": {
    "added": 2, "removed": 0, "modified": 3,
    "dependenciesAdded": 1, "dependenciesRemoved": 0, "dependenciesModified": 1,
    "schemaChanges": 1, "brokenConsumers": 1, "warnings": 0
  },
  "metadata": [],
  "components": {
    "added": [{ "id": "redis", "kind": "service", "parent": "srv-b1" }],
    "removed": [],
    "modified": [
      {
        "id": "srv-b1",
        "kind": "server",
        "changes": [{ "attribute": "memory_gb", "before": 96.0, "after": 64.0 }]
      }
    ]
  },
  "dependencies": {
    "added": [{ "source": "api", "target": "redis", "kind": "runtime" }],
    "removed": [],
    "modified": [{ "source": "spark", "target": "kafka", "before": "network", "after": "data" }]
  },
  "schemaChanges": [ { "pipeline": "orders-ingest", "severity": "high", "...": "..." } ],
  "removedWithDependents": [],
  "possibleRenames": [],
  "warnings": []
}
```

(Abbreviated; see [`tests/golden/`](../tests/golden) for complete documents, including
one that exercises every section.)

### Top-level keys

| key                     | type   | description |
|-------------------------|--------|-------------|
| `base`, `head`          | object | `{"name": ...}`: the `name` of each datacenter file. |
| `severity`              | string | Overall severity, `none` to `critical`; see [concepts.md](concepts.md#comparing-two-datacenters). |
| `summary`               | object | Counts of the lists below. `brokenConsumers` counts **distinct** pipelines. |
| `metadata`              | array  | Changes to the datacenter itself: `{attribute, before, after}` for `name` and `description`. |
| `components`            | object | `added`, `removed` and `modified` components. |
| `dependencies`          | object | `added`, `removed` and `modified` explicit dependencies. |
| `schemaChanges`         | array  | One entry per pipeline whose schema **fields** changed, sorted by `pipeline`. |
| `removedWithDependents` | array  | Removed components that something still present in head used to depend on. |
| `possibleRenames`       | array  | Hints: a removed and an added component that are identical apart from their id. |
| `warnings`              | array  | Findings that deserve a reviewer's attention. |

### `components`

Components are matched by `id`; an id that changes is a removal plus an addition.

| list         | entry keys                       | notes |
|--------------|----------------------------------|-------|
| `added`, `removed` | `id`, `kind`, `parent`     | `parent` is `null` for racks, the rack for servers, the server for services and the service a pipeline runs on. |
| `modified`   | `id`, `kind`, `changes`          | `changes` is a list of `{attribute, before, after}`. |

Components are sorted by `kind` (rack, server, service, pipeline), then `id`. The
attributes that are compared:

| kind     | `attribute` values |
|----------|--------------------|
| rack     | `power_capacity_kw` |
| server   | `rack`, `cpu_cores`, `memory_gb`, `power_kw` |
| service  | `server`, `cpu_cores`, `memory_gb`, `description` |
| pipeline | `runs_on`, `inputs`, `schema.name`, `schema.version`, `schema.fields` |

`attribute` names a YAML key exactly as written in the file, except `rack` and `server`
(the parent in the nested layout, so moving a server between racks is a
modification) and the dotted `schema.*` paths. `before` and `after` are numbers or
strings, with two exceptions:

* `inputs` is a list of `{pipeline, fields}` sorted by `pipeline`; `fields` is a sorted
  list of field names, or `null` when the consumer reads every field.
* `schema.fields` is a list of `{name, type, values, nullable, description}` in declaration
  order; `values` is a list, or `null` for a field that lists none. The field-by-field analysis
  is in `schemaChanges`.

The order in which things are listed in the YAML files never matters.

### `dependencies`

`added` and `removed` hold `{source, target, kind}`; `modified` holds
`{source, target, before, after}` where `before` and `after` are the dependency kinds
(`runtime`, `data` or `network`). A dependency is identified by `(source, target)`.
Lists are sorted by `source`, then `target`.

### `schemaChanges`, `removedWithDependents`, `possibleRenames`, `warnings`

* **`schemaChanges[]`** has the same shape as an [impact document](#impact) without the
  envelope and `datacenter` keys: `pipeline`, `severity`, `schema`, `brokenConsumers`,
  `atRisk`, `affected`, `summary`. Impact is evaluated against the **head** datacenter:
  a consumer is broken when, in head, it still reads a field that the change breaks.
  A consumer that was adapted in the same change is fine, and a consumer that only
  exists in head is never reported.
* **`removedWithDependents[]`** is `{id, kind, dependents}`, ordered like `components`.
  `dependents` lists the *direct* dependents that still exist in head, sorted.
  Components removed together with everything that depended on them do not appear.
* **`possibleRenames[]`** is `{kind, from, to}`, ordered by `kind` (rack, server,
  service, pipeline), then `from`. Only unambiguous one-to-one matches are reported, and
  the comparison still treats them as a removal plus an addition.
* **`warnings[]`** is `{code, message}`:

  | `code`                    | meaning |
  |---------------------------|---------|
  | `datacenter_name_changed` | The two files have different `name`s. Are you comparing different datacenters? |
  | `component_kind_changed`  | An id exists in both files but as a different kind of component. |
  | `schema_version_too_low`  | A pipeline's declared schema version is lower than the change requires (or went backwards). |

  Warnings come in this order: name, then kind changes by `id`, then versions by
  `pipeline`. New codes may be added without bumping `schemaVersion`.

## Simulate

`ripplerack simulate FILE --format json` runs the capacity and failure simulation and writes what
it finds, with the same `--load` and `--fail` as the text output. [Exit codes](#exit-codes) tells
how `--fail-on-overloaded` turns it into a gate.

```json
{
  "schemaVersion": 1,
  "tool": { "name": "ripplerack", "version": "0.2.7" },
  "command": "simulate",
  "datacenter": "mini-datacenter",
  "loadFactor": 1.5,
  "healthy": false,
  "overloaded": ["rack-a", "srv-a2", "orders-ingest", "orders-enriched"],
  "failed": [],
  "unavailable": [],
  "racks": [
    {
      "id": "rack-a",
      "power": { "used": 3.0, "capacity": 2.8, "ratio": 1.0714285714285714 },
      "status": "overloaded"
    }
  ],
  "servers": [
    {
      "id": "srv-a1",
      "rack": "rack-a",
      "cpu": { "used": 30.0, "capacity": 32.0, "ratio": 0.9375 },
      "memory": { "used": 120.0, "capacity": 128.0, "ratio": 0.9375 },
      "status": "warning"
    }
  ],
  "pipelines": {
    "items": [
      {
        "id": "orders-ingest",
        "offered": 600.0, "processed": 500.0, "capacity": 500.0,
        "utilization": 1.2, "status": "overloaded", "latency": 2.0
      }
    ],
    "bottleneck": { "id": "orders-ingest", "utilization": 1.2, "offered": 600.0, "capacity": 500.0 },
    "slowestPath": { "pipelines": ["orders-ingest", "orders-enriched", "revenue-daily"], "seconds": 332.0 }
  }
}
```

(Abbreviated; see [`tests/golden/`](../tests/golden) for complete documents.)

### Top-level keys

| key          | type            | description |
|--------------|-----------------|-------------|
| `datacenter` | string          | The `name` of the datacenter file. |
| `loadFactor` | number or null  | The `--load` that was used, or `null` when it is `inf`. |
| `healthy`    | boolean         | `true` when nothing is overloaded and nothing is failed. |
| `overloaded` | array of string | Ids of the racks, servers and pipelines above their capacity (more than 100%): racks first, then servers, then pipelines. |
| `failed`     | array of string | The components named with `--fail`, each once, in the order first given. What goes down with them is in `unavailable`. |
| `unavailable`| array           | What goes down with them: `{id, kind, distance, path}`, as in `affected` of [impact](#brokenconsumers-and-affected), counted from the closest failed component and sorted by `distance`, then by `id`. |
| `racks`      | array           | One entry per rack, in the order of the file: `{id, power, status}`. |
| `servers`    | array           | One entry per server, in the order of the file, rack by rack: `{id, rack, cpu, memory, status}`. |
| `pipelines`  | object or null  | `null` when no pipeline declares how much data flows through it (see [the YAML format](yaml-format.md#pipeline-flow)). |

### Usage, status and pipelines

* `power`, `cpu` and `memory` are `{used, capacity, ratio}`, where `ratio` is `used` divided by
  `capacity`.
* `status` is `ok` (below 80%), `warning` (80% to 100%), `overloaded` (above 100%) or `failed`.
  `failed` is for everything that is down: what `--fail` names and what goes down with it.
* `pipelines.items` has one entry per pipeline, in the order the data flows:
  `{id, offered, processed, capacity, utilization, status, latency}`. What is not known is `null`:
  a pipeline that is failed has `status: "failed"` and `null` for everything but `capacity`.
* `pipelines.bottleneck` is `{id, utilization, offered, capacity}` for the busiest pipeline when it
  uses 80% or more of its capacity, as the text output names it, and `null` otherwise.
* `pipelines.slowestPath` is `{pipelines, seconds}`, or `null` when nothing adds any latency.
* JSON has no infinity: a number that is not finite (with `--load inf`) is written as `null`, and
  `status` still says `overloaded`. A demand of zero stays `0` under any load, `inf` included.

## Errors

When `--format json` is requested and the command fails, **stdout stays empty**
and stderr receives one JSON document with the same envelope plus an `error`
object:

```json
{
  "schemaVersion": 1,
  "tool": { "name": "ripplerack", "version": "0.2.7" },
  "command": "impact",
  "error": {
    "code": "unknown_pipeline",
    "message": "unknown pipeline 'ghost'"
  }
}
```

| `error.code`        | meaning |
|---------------------|---------|
| `file_not_found`    | An input file does not exist. |
| `io_error`          | A file exists but cannot be read (permissions, invalid UTF-8...). |
| `invalid_yaml`      | A file is not valid YAML. |
| `invalid_document`  | The datacenter file is valid YAML but its top level is not a mapping. |
| `validation_failed` | A datacenter or schema file does not satisfy the model: unknown keys, wrong types, duplicate ids, references to missing components or fields. |
| `dependency_cycle`  | The dependency graph contains a cycle. |
| `unknown_pipeline`  | `--pipeline` names a pipeline that does not exist. |
| `unknown_component` | `simulate`: `--fail` names a component that does not exist. |
| `invalid_json`      | `import`: the input file is not valid JSON. |
| `invalid_json_schema` | `import`: the input is JSON, but not a well-formed JSON Schema. |
| `unsupported_json_schema` | `import`: the input is a JSON Schema that cannot be imported as it is. |
| `invalid_avro_schema` | `import`: the input is JSON, but not a well-formed Avro schema. |
| `unsupported_avro_schema` | `import`: the input is an Avro schema that cannot be imported as it is, or has no record to import. |
| `invalid_sql`       | `import`: the input is not SQL that the dialect understands, or creates a table twice or a column twice. |
| `unsupported_sql`   | `import`: the input is SQL that cannot be imported as it is, or has no table to import. |
| `output_exists`     | `import`: the output file exists, or it is the input file. |

For file-related codes `error.message` names the offending file, and for
`validation_failed` it lists every problem found. `diff` reads two files, so its
message tells you whether `BASE` or `HEAD` was the problem. `unknown_pipeline` only
applies to `impact` and `unknown_component` only to `simulate`.

The last eight codes come from `ripplerack import`. It writes YAML and has no
`--format json`, so for now they are not printed in a JSON document; they identify the error
in the Python API (`RippleRackError.code`) and are explained in [import.md](import.md#errors).

Two situations are **not** reported as JSON:

* **Usage errors**, such as an unknown `--format` value or a missing required
  option, are rejected by the argument parser before the output format is known.
  They are plain text on stderr and exit with status `2`.
* **Bugs.** An unexpected internal error prints a Python traceback and exits with
  status `1`. Please report it as an issue.

Without `--format json`, errors are a single human-readable line on stderr.

## Exit codes

| code | meaning |
|------|---------|
| `0`  | Success. |
| `1`  | The command failed: unreadable or invalid input, unknown pipeline or component. |
| `2`  | `--fail-on-breaking` was given and at least one consumer breaks (for `diff`: `summary.brokenConsumers` is greater than zero), **or** `simulate` was given `--fail-on-overloaded` and `overloaded` is not empty, **or** the command line was invalid. |

Status `2` has two meanings. To tell them apart in a script, look at stdout: with
`--format json` a breaking-change or overloaded result always leaves a JSON document there,
whereas a usage error leaves it empty. The same goes for `--format markdown`.

```bash
ripplerack impact dc.yaml -p orders-ingest -s new.yaml --format json --fail-on-breaking > impact.json
status=$?
if [ "$status" -eq 2 ] && [ -s impact.json ]; then
  jq -r '.brokenConsumers[].pipeline' impact.json   # which consumers break
fi
```

## Graph JSON export

`ripplerack graph FILE -F json` prints the dependency graph. It predates the
envelope, so it has **no** `schemaVersion`, and it follows the same key style:

```json
{
  "name": "mini-datacenter",
  "nodes": [
    { "id": "kafka", "kind": "service" },
    { "id": "orders-ingest", "kind": "pipeline", "dataSchemaVersion": "1.2.0" }
  ],
  "edges": [
    { "source": "kafka", "target": "orders-ingest", "relation": "runs" }
  ]
}
```

* `nodes[].kind` is `rack`, `server`, `service` or `pipeline`; only pipelines have
  `dataSchemaVersion`, the version of the schema they produce. It is a data version, not
  the contract version: see [`schemaVersion` and `dataSchemaVersion`](#schemaversion-and-dataschemaversion).
* `edges[].relation` is `hosts`, `runs`, `feeds`, `runtime`, `data` or `network`.
  Edges point in the direction an impact propagates.
* Attribute values are strings.

## HTML page

`ripplerack graph FILE -F html -o datacenter.html` writes the graph as one page to open in a
browser. Without `-o` it prints the page, like the other formats of `graph`.

* **What it shows.** The graph by layers, with one outline per kind: racks square, servers
  rounded, services as pills and pipelines as hexagons. Arrows point the way an impact
  travels, and the explicit `dependencies` of the file are dashed.
* **Selecting a component**, with a click, from the list or with its id at the end of the
  address (`datacenter.html#kafka`), marks what goes down with it, with the distance of each
  component, and what it depends on; the rest steps back. The panel says what the component
  is, where it runs, its numbers or its schema, what it depends on, and what goes down with
  it by distance, each with the path from the component. That blast radius is the one
  `impact` computes: it is written into the page, which does not compute its own.
* **The keyboard.** The list of components is the way in: Tab reaches it, Enter selects and
  Escape clears the selection. The search by id narrows the list (Enter picks the first
  match), and the filters hide a kind in the list and in the graph.
* **Self-contained.** The data, the style and the program are inside the file, and its
  Content-Security-Policy allows nothing else: it opens without a network, from disk or as an
  artifact of a CI run, and loads no fonts, scripts or analytics. Light and dark follow the
  system.
* **Without JavaScript** the page lists every component by kind, with what it depends on and
  what uses it directly.
* **Not a contract.** The page is meant for people, and the data inside it is not a versioned
  document like the JSON ones: a script should read [`-F json`](#graph-json-export) or
  [`impact --format json`](#impact).

## Mermaid

`ripplerack graph FILE -F mermaid` and `ripplerack impact ... -F mermaid` print a
[Mermaid](https://mermaid.js.org) `flowchart LR` as plain text. It is meant to be read by
people, so unlike the JSON documents it has no envelope and no `schemaVersion`. Output
is deterministic and ends with a newline. Errors are reported as plain text, as with
`--format text`, and the exit codes are the same as for `impact`.

### Reading the diagram

| element  | drawn as |
|----------|----------|
| rack     | the outermost box (a `subgraph`) |
| server   | a box inside its rack |
| service  | a rounded node inside its server |
| pipeline | a hexagon in the `pipelines` group, labelled with the version of its schema |
| arrow    | from a provider to what depends on it, the direction an impact travels, labelled `runs`, `feeds`, `runtime`, `data` or `network` |

Hosting is expressed by nesting, so there are no `hosts` arrows. A rack without servers or
a server without services is drawn as a plain node instead of an empty box. The label of
every node is the original id from your file.

### Impact highlight

With `impact -F mermaid` each node that the change reaches gets one of these classes, the
same statuses as `affected[].status` in the [impact document](#impact):

| class      | meaning | colour |
|------------|---------|--------|
| `changed`  | the pipeline whose schema changes | purple, thick border |
| `broken`   | a direct consumer that breaks | red |
| `atRisk`   | downstream of a broken consumer | orange |
| `affected` | reachable, but not known to break | yellow |

Arrows along the shortest impact paths are coloured by the status of the node they lead
to. A comment line states the severity: `%% impact of changing orders-ingest: critical`.
Components the change does not reach keep the colour of their kind.

### Using the output

````bash
# Markdown that GitHub renders as a diagram
{ echo '```mermaid'; ripplerack graph dc.yaml -F mermaid; echo '```'; } > graph.md

# An SVG with the Mermaid command line tool
ripplerack impact dc.yaml -p orders-ingest -s new.yaml -F mermaid > impact.mmd
mmdc -i impact.mmd -o impact.svg
````

### Notes

* **Diagram ids are generated.** Component ids such as `end`, `graph` or `a.b` are valid in
  a datacenter file but would break Mermaid, so nodes are named `rack_...`, `srv_...`,
  `svc_...` and `pl_...` after their sanitized id (with a numeric suffix if two ids
  collapse to the same text). Treat these ids as an implementation detail.
* **No statement ends with `;`.** Mermaid reads `#`, word characters and `;` as an HTML
  entity, so `fill:#f00;` would be corrupted.
* **Validation.** RippleRack has no Mermaid dependency, so its tests check the structure of
  the output (balanced boxes, declared ids, one class per node, valid arrow indexes) and
  compare it with the golden files in [`tests/golden/`](../tests/golden). Those files
  were also accepted by the Mermaid 11 parser, but the project does not check rendering.

## Markdown

`ripplerack diff BASE HEAD --format markdown` and `ripplerack impact ... --format markdown` print
a report in GitHub-flavoured Markdown, to paste in the comment of a pull request. Like the
[Mermaid diagram](#mermaid) it is meant to be read by people, so unlike the JSON documents it has
no envelope and no `schemaVersion`, and its wording can change in any release: read the JSON when
a script needs the facts. Output is deterministic and ends with a newline. Errors are plain text
on standard error with an empty standard output, and the exit codes are those of the same command
with any other format.

The report is the one that a reviewer needs first: what the schema change is, who breaks, what is
at risk. The long lists that follow are folded. Complete reports are in
[`tests/golden/`](../tests/golden), in the files called `markdown_*.md`.

| section | `diff` | `impact` |
|---------|--------|----------|
| Heading with the [severity](#severities-and-statuses) | always | always |
| One line with the counts | the names of the two datacenters and how much differs | what the change reaches and how much of it breaks |
| Schema change: the versions, a warning if the version is too low, the table of changes | one section for each pipeline whose schema changed | the pipeline |
| Broken consumers, and what is at risk | in each schema section | yes |
| Diagram of the impact | folded, for each schema change that breaks a consumer | open if a consumer breaks, folded if not |
| Downstream components | no | open if a consumer breaks, folded if not |
| Removed components that something still depends on, warnings and hints about renames | yes | no |
| Components and dependencies that were added, removed or modified | folded | no |

A schema change that breaks no consumer says `✅ No consumer breaks.`, and a comparison of two equal
files says `No differences.`: there is always a report, so a comment that was written before can
be replaced by the new one. `impact` with a schema that changes nothing says so and stops there.

### Severities and statuses

The words are always written, because a colour alone is not read by everyone.

| word | written as |
|------|------------|
| `none` | ⚪ NONE |
| `low` | 🟢 LOW |
| `medium` | 🟡 MEDIUM |
| `high` | 🟠 HIGH |
| `critical` | 🔴 CRITICAL |
| `broken` | ❌ broken |
| `at_risk` | ⚠️ at risk |
| `affected` | affected |

The first five are the `severity` of the [impact](#impact) and [diff](#diff) documents, the last
three the `status` of a component.

### Options

| option | default | meaning |
|--------|---------|---------|
| `--max-items N` | `25` | How many rows each table or list shows. The rest are counted in a line (`_… and 15 more_`), and the counts at the top are always the real ones. `0` shows every row. |
| `--diagram`, `--no-diagram` | `--diagram` | Whether to draw the diagram of the impact. |

Both are usage errors (exit code `2`) with any other format. The diagram is also left out, with a
note, when the change reaches more components than `--max-items`; `--max-items 0` draws it.

### The diagram

The diagram of a report draws the pipeline that changes, everything it reaches and the racks and
servers that host those components, not the whole datacenter: a large datacenter would drown what
the reviewer needs to see. It is the same Mermaid diagram as `impact -F mermaid`, with the same
[colours](#impact-highlight). GitHub draws it inside a comment. For the whole datacenter use
`impact -F mermaid` or `graph -F mermaid`.

### Text from your files

Names and descriptions come from your files and a Markdown comment can do things with them: `@team`
mentions a team, `#12` links an issue and `</details>` closes a section. So everything that comes
from a file is written as code, where none of that happens. A `|` in a table cell is escaped, a
code span is one backtick longer than any run of backticks it holds, and a text of more than 200
characters is cut with `…`. The tests run reports with names made of the characters that mean
something in Markdown and check that the structure of the report does not change.

### How long a report can be

GitHub refuses a comment of more than 65,536 characters. A report that is longer than 60,000 loses,
one step after another, until it fits: first its diagrams, then the tables of components and
dependencies, and as a last resort the lines that do not fit are cut. Each step adds a line that
says so.

### Using the output

```bash
ripplerack diff base.yaml head.yaml -F markdown > report.md
gh pr comment 123 --body-file report.md          # a comment on a pull request
cat report.md >> "$GITHUB_STEP_SUMMARY"          # the summary of a GitHub Actions job
```

The [GitHub Action](ci.md#the-github-action) does this for a pull request, and keeps one comment
up to date instead of adding one for every push.
