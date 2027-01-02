# Datacenter file format

A RippleRack datacenter is a single YAML document. Infrastructure is nested
(racks → servers → services) while pipelines and explicit dependencies live at
the top level and reference components by `id`.

Unknown keys are rejected, so typos are caught by `ripplerack validate`.

```yaml
name: my-datacenter          # required
description: optional text

racks:
  - id: rack-a               # ids must be unique across the whole document
    power_capacity_kw: 6.0
    servers:
      - id: srv-1
        cpu_cores: 32
        memory_gb: 128
        power_kw: 1.2        # draw at nominal load (scales with --load)
        services:
          - id: kafka
            cpu_cores: 8     # resources requested by the service
            memory_gb: 32
            description: optional

pipelines:
  - id: orders-ingest
    runs_on: kafka           # must be a service id
    schema:
      name: orders
      version: 1.2.0         # MAJOR.MINOR.PATCH
      fields:
        - name: order_id
          type: integer      # string | integer | float | boolean | timestamp | date | json
          nullable: false    # default; true means the field may be null (optional)
          description: optional

  - id: orders-enriched
    runs_on: spark
    inputs:
      - pipeline: orders-ingest
        fields: [order_id, amount]   # optional: fields actually read
    schema: { ... }

  - id: customer-360
    runs_on: postgres
    inputs: [orders-ingest]  # shorthand: reads every field

dependencies:
  - source: api              # `source` depends on `target`
    target: postgres
    kind: runtime            # runtime | data | network
```

## Schema fields

| key           | meaning |
|---------------|---------|
| `name`        | The field name; unique within its schema. |
| `type`        | One of `string`, `integer`, `float`, `boolean`, `timestamp`, `date` or `json`. |
| `values`      | Every value the field may hold, for a field that holds one of a closed list. Only for `string` and `integer`; without it, any value of the type will do. |
| `nullable`    | `false` (the default) makes the field *required*: it holds a value of type `T`. `true` makes it *optional*: it holds either a `T` value or `None`. |
| `description` | Free text. |

`nullable` is the only way a schema says that a field is optional, and `values` the only way it
says that a list is closed. Changing either, like every other change to a schema, is classified
by the [SemVer rules](concepts.md#schema-semver-rules).

```yaml
      fields:
        - {name: status, type: string, values: [pending, paid, 'no']}
        - {name: priority, type: integer, values: [1, 2, 3], nullable: true}
```

A list has at least one value and none twice. Write in quotes the text that YAML reads as
something else, such as `no`, `on` or a date. `null` is never listed: that is what `nullable`
says.

## Pipeline flow

A pipeline can say how much data flows through it. The four numbers are optional, and
[`ripplerack simulate`](concepts.md#throughput-and-latency) uses them.

| key            | meaning |
|----------------|---------|
| `arrival`      | Records per second entering from outside. Zero or more, and only on a pipeline that reads no other pipeline. |
| `throughput`   | Records per second the pipeline can process. Greater than zero. Without it the pipeline has no limit. |
| `latency`      | Seconds the pipeline adds between a record entering and leaving. Zero or more; 0 when not given. |
| `output_ratio` | Records that leave for every record that enters. Zero or more; 1 when not given, and below 1 for a pipeline that aggregates. |

```yaml
  - id: orders-ingest
    runs_on: kafka
    arrival: 400        # records per second
    throughput: 500
    latency: 2          # seconds
    schema: { ... }
```

## Validation rules

* All ids (racks, servers, services, pipelines) are unique.
* `runs_on` references an existing service.
* `inputs[].pipeline` references an existing pipeline and every listed field
  exists in that pipeline's schema.
* Dependencies reference existing components and are not self-referencing.
* The resulting graph has no cycles.
* `arrival` appears only on a pipeline that reads no other pipeline, and none of the
  [flow numbers](#pipeline-flow) is negative (`throughput` is greater than zero).

## Standalone schema files

`ripplerack impact --schema` takes a file containing just a schema
(`name`, `version`, `fields`), or a document with a top-level `schema:` key.

You do not have to write one by hand: `ripplerack import` generates it from a JSON Schema or an
Avro schema (see [import.md](import.md) and [import-avro.md](import-avro.md)).
