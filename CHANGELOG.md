# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- A field of a schema can list the values it may hold: `values: [pending, paid]`, for `string` and
  `integer` fields. Adding a value, or taking the list away, is a major change that breaks the
  pipelines that read the field, like making it nullable; removing a value, or declaring a list, is
  minor. `impact`, `diff` and `--fail-on-breaking` use it, the JSON has a new kind of change,
  `values_changed`, and a `values` key in `schema.fields`, and the page of `graph -F html` shows the
  values. A file without `values` gives the same levels, severities and exit codes as before.
- The SQL importer reads the values of the `Enum8` and `Enum16` of ClickHouse, which were lost.

### Changed

- `import` writes the values of an enum as `values`, and no longer in the description, for the
  three formats. A change in them used to be a patch, or nothing at all from the eleventh value on.
  The first import after upgrading shows the new list as a minor change that breaks nobody.
  RippleRack 0.2.7 and earlier refuse a file with `values`, so upgrade the GitHub Action along with
  the command. An `enum` of decimals, booleans, dates or values of several kinds stays in the
  description.
- The SQL importer refuses a column whose enum is changed by an `ALTER TYPE ... ADD VALUE` or
  `RENAME VALUE` in the same file, as it does with an `ALTER TABLE`, instead of giving values that
  are out of date. With `--lenient` it is a `json` field and a warning.

### Fixed

- `simulate` takes down a component named twice with `--fail` once: `failed` in the JSON lists it
  once, in the order first given, and an unknown id given twice is reported once.

## [0.2.7] - 2026-12-08

### Added

- `ripplerack graph FILE -F html -o datacenter.html` writes the graph as one page to explore in
  a browser. Selecting a component (a click, the list, or `#kafka` in the address) marks what goes
  down with it, with the distance and the path of each component, and what it depends on; a panel
  says what the component is. The list works with the keyboard, with a search by id and filters by
  kind. The page is self-contained: it needs no network and loads nothing from outside, and
  without JavaScript it lists every component with its direct neighbours. It is described in
  `docs/output-formats.md`.

### Fixed

- `simulate --load inf` no longer reports as `ok` a server whose running services ask for no CPU or
  no memory, or a rack with a server that draws no power. Zero times an infinite load was NaN, which
  no threshold catches; a demand of zero now stays zero under any load, as it already did for the
  pipelines, so those servers and racks are `overloaded`, and a server with nothing running uses
  nothing.
- The SQL importer reads the `HASHTYPE` of Exasol, a type that sqlglot adds in 30.35, as a
  `string`, like a `uuid`. The minimum sqlglot is now 30.35, and the lock is on 30.35.0.

### Changed

- The JSON documents are written with no `NaN` or `Infinity` in them, which are not JSON: a number
  like that raises an error instead. Every number they hold is already finite or `null`, so no
  output changes.
- The reference of the `simulate` JSON says in which order `racks`, `servers`, `failed` and
  `unavailable` come, that `failed` lists only what `--fail` names, and that `loadFactor` is `null`
  for `--load inf`.

## [0.2.6] - 2026-11-23

### Added

- `ripplerack simulate --format json` writes the simulation as a JSON document, with the same
  envelope as `impact` and `diff` (`command` is `simulate`) and the reference in
  `docs/output-formats.md`. `--fail-on-overloaded` exits with code 2 when a rack, a server or a
  pipeline is above its capacity, and a `--fail` that names no component is reported with the
  error code `unknown_component`.

### Changed

- The help of `simulate --load` says that it scales the arrival of the pipelines as well as the
  demand of the services.
- `simulate` writes the rates and the times of a million or more in digits (`2000000`) and not as
  `2e+06`.

### Fixed

- `simulate()` refuses a load factor that is NaN, as it refuses a negative one, instead of
  computing with it.

## [0.2.5] - 2026-11-19

### Added

- Pipelines can declare how much data flows through them: `arrival` (records per second entering
  from outside), `throughput` (records per second they can process), `latency` (seconds they add)
  and `output_ratio` (records out per record in). When they do, `ripplerack simulate` adds a table
  of the pipelines with what each is offered, its usage, its status and its latency, names the
  bottleneck and the slowest path, and applies `--load` and `--fail` to them. The example
  datacenter declares them.

### Changed

- The version badge of the README shows the version published on PyPI and links to the page of the
  package, instead of reading the version from `pyproject.toml` on `main`.
- `simulate` counts a pipeline offered more than it can process as overloaded, so the report is no
  longer healthy with one of them saturated. A datacenter whose pipelines declare none of those
  numbers prints what it printed before.
- The SQL importer refuses the `REF` type that sqlglot adds from 30.27 (a reference to a row of
  another table has no equivalent), like the other types with no equivalent. The minimum sqlglot is
  now 30.27, and the lock is on 30.30.0.

## [0.2.4] - 2026-10-25

### Added

- Python 3.14 is supported. The whole suite, the linter and the type checker pass on it, CI runs
  them on it next to 3.11, 3.12 and 3.13, and the package, the README and the contributing guide
  name it. A test keeps those lists equal, so a version cannot be declared without being tested.
- Dependabot opens a weekly pull request for the dependencies in `uv.lock` and for the actions that
  the workflows use. The development tools come in one pull request; each dependency that users
  install comes alone.
- A workflow to publish to PyPI (`.github/workflows/publish.yml`). It runs only when someone starts
  it by hand on the tag of a release, and stops unless that tag is `v` plus the version in
  `pyproject.toml`. It builds the wheel and the source distribution, checks them with
  `twine check --strict` and uploads them with Trusted Publishing, so the repository stores no
  token. When it is started it asks which index to upload to: PyPI (the default) or TestPyPI, to
  try an upload first. Each index has its own publisher and its own environment of the same name.

### Changed

- The CI guide, the README of the action and the workflow to copy use `actions/checkout@v7`, the
  version that the workflows of this repository run. The action was tried with it on a real pull
  request: with the shallow checkout that the workflow to copy makes, it still finds the base
  commit, updates the same comment and fails the check when a consumer breaks.
- The package page on PyPI also says that RippleRack is pure Python that runs on any operating
  system (`Operating System :: OS Independent`) and on Python 3 only. It adds no code.
- The README and the CI guide tell how to install RippleRack from PyPI (`pip install ripplerack`,
  `uv tool install ripplerack` or `uvx ripplerack`), and keep the checkout for working on the
  project or trying what is not released. The guide advises pinning the version, and the install
  from the repository is for a tag or a commit.

## [0.2.3] - 2026-10-20

### Fixed

- The page of the package on PyPI. `pyproject.toml` now names the home, documentation, source,
  issues and changelog of the project (`[project.urls]`), and every link and image of the README is
  an absolute address, so PyPI shows the four screenshots and the links to the guides instead of
  broken relative paths. The README is the only page that PyPI shows; the other guides keep their
  relative links. Nothing else changes from 0.2.2.

## [0.2.2] - 2026-10-19

### Added

- `ripplerack import FILE --from avro`: reads an Avro schema (an `.avsc` file) and writes one of
  its records as a RippleRack schema. A union with `null` is `nullable`, `int` and `long` are
  `integer`, the timestamp logical types are `timestamp`, `date` is `date`, and records, arrays and
  maps are `json` fields. An enum is a `string` that lists its symbols in the description, and a
  name that refers to a type defined elsewhere in the file is resolved with the namespace rules of
  Avro. A logical type that is unknown, or does not fit its type, is ignored, as the specification
  asks.
- `--select NAME` chooses the record to import when a file defines several, by its name or its full
  name. A list of types with a single record needs no `--select`. With `--from json-schema` it is a
  usage error.
- The error codes `invalid_avro_schema` and `unsupported_avro_schema`, with the same strictness as
  for JSON Schema: a union of several types, or `null` on its own, is an error, and with
  `--lenient` the field becomes a `json` one with a `degraded_to_json` warning. There is a guide,
  [docs/import-avro.md](docs/import-avro.md), and an example, `examples/schemas/orders_v2.avsc`,
  that gives the same schema as the JSON Schema one.
- `ripplerack import FILE --from sql`: reads the `CREATE TABLE` statements of a SQL file, such as
  a `pg_dump`, a `mysqldump` or a migration, and writes one table as a RippleRack schema. A
  column is `nullable` unless it is `NOT NULL`, part of the primary key (also when an
  `ALTER TABLE` adds it) or a counter (`SERIAL`, `IDENTITY`, `AUTO_INCREMENT`); a `DECIMAL`
  with a scale of 0 is an `integer`, other numbers with decimals a `float`, `TINYINT(1)` of MySQL
  and `BIT(1)` a `boolean`, dates and timestamps what they say, and arrays, `JSON` and structures
  `json` fields. The comment of a column, inline or `COMMENT ON COLUMN`, is its description, and
  an enum, in the column or created with `CREATE TYPE`, keeps its values there. The parser is
  [sqlglot](https://github.com/tobymao/sqlglot), a new dependency (MIT, pure Python) that is
  loaded only when a SQL file is read.
- `--dialect NAME` says which flavour of SQL a file is written in (`postgres`, `mysql`, `sqlite`,
  `snowflake`, `bigquery`, `tsql`...); without it the standard syntax is assumed and a file that
  is not standard SQL is refused with a hint. Using it with another format is a usage error.
  `--select TABLE` chooses the table when a file creates several, by its name or by schema and
  name.
- The error codes `invalid_sql` and `unsupported_sql`. A type with no equivalent (a geometry, a
  range) and a column with no type are errors, and with `--lenient` the column becomes a `json`
  field with a `degraded_to_json` warning. An `ALTER TABLE` that adds, drops, renames or changes
  a column of the table is an error in both modes: the import does not apply it. The place of a
  problem is the table and the column with the line of the file, such as
  `orders.status (line 57)`. There is a guide, [docs/import-sql.md](docs/import-sql.md), and an
  example, `examples/schemas/orders_v2.sql`, that gives the same schema as the JSON Schema and
  the Avro ones.
- `diff --format markdown` and `impact --format markdown` write a report in GitHub-flavoured
  Markdown, to paste in the comment of a pull request: the schema changes and the consumers that
  break in tables, what is at risk, the removed components that something still depends on, the
  warnings, and the components and dependencies that changed, folded. The impact is drawn as a
  Mermaid diagram of what the change reaches and the racks and servers that host it. `--max-items N`
  (25 by default, `0` for all) limits the rows of each table and `--no-diagram` leaves the diagram
  out; both are a usage error with another format. Names and descriptions from a file are always
  written as code, so `@team` or `</details>` mention nobody and cannot break the comment, and a
  report is shortened, diagrams first, to fit the 65,536 characters that GitHub allows. See
  [docs/output-formats.md](docs/output-formats.md#markdown).
- A GitHub Action, in the folder `action/` (`uses: IzanVil/RippleRack/action@<tag>`), that compares
  a datacenter file with the one in the commit a pull request is based on, writes the report in the
  summary of the job and posts it as one comment on the pull request, which every push updates
  instead of adding another (one comment for each file). With `fail-on-breaking` it fails the step,
  after commenting, when a consumer breaks. Its outputs are `severity`, `broken-count`,
  `at-risk-count` (the components at risk, without the consumers that another change breaks) and
  `report-path`. It installs the RippleRack it comes with, so a tag of this repository is the action
  and RippleRack at once and nothing has to be on PyPI, and it uses no other action. A pull request
  from a fork gets a warning instead of a comment, and a file that the pull request adds has
  nothing to compare. A new workflow, `.github/workflows/action-test.yml`, tries the action on the
  example datacenters, and its Python glue is tested against a copy of the GitHub API.
- A guide to RippleRack in CI, [docs/ci.md](docs/ci.md): the command as a gate with its exit
  codes, how to install it (also where PyPI cannot be reached), the Markdown report, and the
  GitHub Action with its inputs and outputs, an example of the comment, what happens in forks and
  with new files, how to gate a merge and how to try the action before trusting it. A workflow to
  copy is in `examples/ci/ripplerack.yml`. Tests compare the tables of inputs and outputs with
  `action.yml`, the example of the comment with what the command prints, and the version of the
  action that every file names.

### Changed

- The name of a schema taken from a title, an `$id` or a file name tells the words of a
  CamelCase name apart: `OrderEvent` becomes `order_event` and no longer `orderevent`. The
  `.sql` ending of a file name is dropped, like `.json`, `.schema` and `.avsc`.

### Fixed

- `graph --format dot` quotes the name of the datacenter, so a name with a quote or a backslash
  in it gives valid DOT. It used to end the string early.
- `graph --output` to a path that cannot be written ends with an error message, as
  `import --output` does, and no longer with a Python traceback.
- `validate`, `graph` and `simulate` print as they are the names that look like Rich markup, such
  as `x[/]` or `[red]`. A datacenter called `x[/][/]` made `validate` and `graph` crash, and one
  called `a[/]b [red]c` was drawn wrong.

## [0.2.1] - 2026-10-17

### Added

- `ripplerack import FILE --from json-schema`: reads a JSON Schema and writes the RippleRack
  schema it describes as YAML, a schema file that `impact --schema` reads as it is.
  Properties that `required` lists become required fields and the others `nullable`;
  references inside the file and a single-member `allOf` are followed, `allOf` at the root
  merges its members, and objects and arrays become `json` fields. `FILE` may be `-` for
  standard input and `-o FILE` writes a file, which is never overwritten without `--force`.
  `--name` and `--version` name and version the schema.
- Strict by default: a construct that decides which fields exist or what type they have, but
  has no equivalent (a `oneOf` of several types, a reference to another file...), is an error
  that says where. With `--lenient` a property that cannot be typed becomes a `json` field and a
  warning.
- Warnings on standard error as `warning[code] pointer: message`, with the stable codes
  `additional_properties_ignored` (for `additionalProperties: false` and
  `unevaluatedProperties: false`, in both modes),
  `degraded_to_json` and `undeclared_required`.
- Error codes `invalid_json`, `invalid_json_schema`, `unsupported_json_schema` and
  `output_exists`, listed in `docs/output-formats.md`.
- `docs/import.md`, with the translation rules and the known limitations of an imported
  schema, and `examples/schemas/orders_v2.schema.json`, a JSON Schema equivalent to
  `examples/changes/orders_v2.yaml`.
- Screenshots of `validate`, `graph`, `impact` and `simulate` in the README, drawn from the real
  output of the commands by `docs/images/generate.py`. A test fails when one is out of date.

### Changed

- `ripplerack import` refuses a root `oneOf`, `anyOf`, `then`, `else`, `dependentSchemas` or
  `dependencies` whose alternatives declare properties that the schema itself does not, in
  strict mode and with `--lenient`, instead of importing the schema without those fields. A
  schema that is a family of variants cannot be imported as one schema yet; alternatives that
  only constrain properties the schema declares are still ignored.
- The tests include properties checked with Hypothesis, now a development dependency.

## [0.2.0] - 2026-10-15

### Added

- `impact --format json` (`-F json`): machine-readable output with a versioned
  envelope (`schemaVersion`, `tool`, `command`), documented in
  `docs/output-formats.md`.
- With `--format json`, errors are reported as JSON documents on stderr with stable
  `error.code` values (`file_not_found`, `io_error`, `invalid_yaml`,
  `invalid_document`, `validation_failed`, `dependency_cycle`, `unknown_pipeline`).
- `docs/output-formats.md`: JSON conventions, stability policy, error codes, exit codes
  and the difference between `schemaVersion` and `dataSchemaVersion`.
- `ripplerack diff BASE HEAD`: compares two datacenter files and reports added,
  removed and modified components, changed dependencies, schema changes (through the
  SemVer and impact engines, evaluated against the head datacenter), possible renames,
  warnings and an overall severity. Supports `--format json` and `--fail-on-breaking`.
- `examples/mini_datacenter_v2.yaml`, a revised version of the mini datacenter to try
  `diff` with.
- `graph --format mermaid`: exports the dependency graph as a Mermaid flowchart with racks
  and servers as nested subgraphs and arrows labelled by relation.
- `impact --format mermaid`: the same diagram with the impact highlighted: the changed
  pipeline, broken consumers, components at risk and the arrows along the impact paths.
- Community files: a Code of Conduct (Contributor Covenant 2.1), a security policy, issue
  templates for bug reports and feature requests, and a pull request template.

### Changed

- **BREAKING:** `graph --format json` now uses camelCase keys like every other JSON
  document. The pipeline node attribute `schema_version` is now `dataSchemaVersion`, the
  version of the data schema the pipeline produces. It is not the JSON contract version
  `schemaVersion`, which versions the envelope (see `docs/output-formats.md`). Consumers
  must read `dataSchemaVersion` instead of `schema_version`. The in-memory NetworkX node
  attribute is renamed too, to `data_schema_version`.
- **BREAKING (Python API):** `ripplerack.parser.RippleRackError` now takes a second argument,
  `code`, one of the new `ripplerack.parser.ErrorCode` values. Code that only catches the
  exception keeps working; code that raises it must pass a code. The command line is not
  affected.
- CI runs on every push to any branch, not only `main`, and on pull requests from forks. A
  pull request from a branch of this repository is no longer run a second time, and runs
  made obsolete by a newer push to the same branch are cancelled (never on `main`).

### Fixed

- Infinite and NaN numbers (`.inf`, `.nan`) in a datacenter file are rejected instead of
  being accepted as capacities.
- Text-mode error messages no longer lose text that looks like Rich markup, such as
  `[abc]` in a file path.
- Files that cannot be read (permissions, invalid UTF-8) now produce a regular error
  instead of a traceback.

## [0.1.0] - 2026-10-11

### Added

- Pydantic v2 models for datacenters, racks, servers, services, pipelines,
  schemas, fields and dependencies, with validation of ids and cross-references.
- YAML parser with readable validation errors and dependency cycle detection.
- NetworkX dependency graph with DOT and JSON export.
- Semantic schema diff engine that classifies changes as patch, minor or major,
  suggests the next version and flags understated version bumps.
- Impact engine that computes the blast radius of a schema change, the direct
  consumers that break, the downstream components at risk and an overall severity.
- Capacity and failure simulation with load scaling and cascading outages.
- `ripplerack` CLI built with Typer and Rich: `validate`, `impact`, `simulate`
  and `graph`.
- `examples/mini_datacenter.yaml` and sample schema changes in `examples/changes/`.
- Documentation: README, file format reference and concepts guide.
- GitHub Actions CI running ruff, mypy and pytest on Python 3.11, 3.12 and 3.13.
- MIT license.
