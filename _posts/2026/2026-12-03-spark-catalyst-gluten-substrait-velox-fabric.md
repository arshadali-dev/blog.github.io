---
layout: post
title: "Inside the Spark Brain: How Spark Plans a Query and Fabric Runs Eligible Operators in Velox"
date: 2026-12-03
last_modified_at: 2026-12-08T15:41:56-08:00
published: true
description: "Explore Spark's Catalyst Optimizer and Fabric's Native Execution Engine, from query plans and Substrait to Velox, native readers, UDFs and complex types."
excerpt: "Explore Spark's Catalyst Optimizer and Fabric's Native Execution Engine, from query plans and Substrait to Velox, native readers, UDFs and complex types."
author: Arshad Ali
categories: [Microsoft-Fabric]
tags: [microsoft-fabric, apache-spark, fabric-runtime, data-engineering, performance]
feature-img: assets/images/fabric-catalyst-velox/banner.png
feature-title: ""
---

# Inside the Spark Brain: How Spark Plans a Query and Fabric Runs Eligible Operators in Velox
{: id="inside-the-spark-brain-how-the-catalyst-optimizer-works-and-what-changes-when-the-native-execution-engine-takes-over"}

Whether you write Spark SQL or use built-in DataFrame expressions, Spark uses the same
Catalyst framework to plan your query. With Fabric's **Native Execution Engine (NEE)** enabled,
Spark still schedules the work. Gluten identifies which operators Velox can execute in C++;
unsupported work can stay on Spark's standard execution path.

Once you understand this pipeline, a lot of everyday tasks get easier:

- Reading `explain()` output and spotting the expensive step
- Seeing why one filter gets pushed down to storage and another does not
- Telling whether your query actually ran natively or quietly **fell back** to the JVM
- Writing code that the optimizer, and the native engine, can do something useful with

The native execution engine has also grown well beyond its original scope. It now
covers **CSV** and **JSON** sources, **Python and Scala UDFs**, and
**complex data types** (arrays, maps and structs). Each of those used to be a classic reason a
query fell back to the JVM.

This article covers it in five parts:

1. **Catalyst**: how Spark turns a query into an optimized physical plan
2. **The NEE**: what changes when native execution is turned on
3. **Practical validation**: execute one report, compare answers and identify JVM/native work
4. **Wider native coverage**: CSV and JSON readers, Python and Scala UDFs, and complex data types
5. **Optional advanced depth**: Apache Gluten, Substrait and Velox internals

## Start with the report and the execution model

Our report asks: **How much revenue did US customers generate in each customer segment
from January 1, 2026 onward?** We join orders to customers, filter the rows and sum amounts
by segment. Keep that calculation in mind as the plans become more detailed.

| Term | Plain-English meaning |
|---|---|
| **Logical plan** | What to calculate: read, join, filter and aggregate |
| **Physical plan** | How to calculate it: specific operators and required data movement |
| **Driver** | The process that plans and coordinates the Spark application |
| **Executors** | Worker processes that run tasks on portions of the data |
| **Partition and task** | A partition is a portion of the data; a task processes a partition within a stage |
| **Action** | A request to produce a result, such as collecting output or writing files |

Building a DataFrame is **lazy**: it describes work rather than immediately producing the
report. `explain()` prints its plans; it does not execute the report. An action starts the
work needed to produce the result. Spark organizes that work into stages and tasks. A
**shuffle** redistributes data between tasks, commonly creating a boundary between stages.

With NEE enabled, this coordination stays in Spark. **Velox runs eligible computation
inside Spark executors**, not in a separate cluster. A single report can use both native
and standard execution paths.

---

## Part 1: The Catalyst Optimizer

### 1.1 What Catalyst is

Catalyst is Spark SQL's extensible query optimization framework, written in Scala. Every
DataFrame, Dataset or SQL query, whether it comes from PySpark, Scala, R or SQL, gets turned
into the same internal representation: a **tree of plan nodes**. Catalyst then applies
**rules** to rewrite that tree as part of producing an optimized executable plan.

Two ideas sit at the center of Catalyst:

| Concept | What it means |
|---|---|
| **Trees** | Queries are immutable trees of nodes (for example `Filter`, `Project`, `Join`, `Aggregate`). Expressions such as `col("a") + 1` are trees too. |
| **Rules** | Functions that pattern-match on a tree and return a transformed tree. Rules are grouped into **batches**. Some batches run once; others repeat until the tree stops changing (a *fixed point*) or an iteration limit is hit. |

Equivalent built-in DataFrame expressions and Spark SQL use the **same Catalyst-based
planning and optimization framework**. Choosing the PySpark DataFrame API does not, by
itself, move those calculations into Python workers or bypass optimization. This is not a
promise that every differently expressed query has an identical plan. Python UDFs are a
separate case, covered in Part 4.

### 1.2 The four phases

<figure class="centered-figure">
<a href="{{ '/assets/images/fabric-catalyst-velox/catalyst-planning-workflow.svg' | relative_url }}"><img src="{{ '/assets/images/fabric-catalyst-velox/catalyst-planning-workflow.svg' | relative_url }}" alt="Four phases of Spark query planning: unresolved logical plan, analyzed logical plan, optimized logical plan and physical plan, followed by standard JVM execution." width="900" height="1160" loading="lazy"></a>
<figcaption>Figure 1. SQL, DataFrame and Dataset queries share the same planning framework. Select the image to view it at full size.</figcaption>
</figure>
<br>
Here is the report we'll follow through each phase. Read the function now; if you're
running the [lab](#part-5-practical-guidance-for-spark-developers), configure the session
first and use this function as **cell 2**. `orders` needs `customer_id`, a date-typed
`order_date` and numeric `amount`; `customers` needs `customer_id`, `country` and `segment`.

```python
from pyspark.sql import functions as F

def build_report(orders, customers):
    return (
        orders.join(customers, "customer_id")
              .filter("order_date >= DATE '2026-01-01' AND country = 'US'")
              .groupBy("segment")
              .agg(F.sum("amount").alias("revenue"))
              .select("segment", "revenue")
    )
```

The function describes the calculation. Calling it creates a report DataFrame; calling
`report.explain("extended")` inspects its plans. Neither step computes the report's rows.

### 1.3 Phase 1: Parsing → Unresolved Logical Plan

For SQL, the ANTLR-based parser turns text into an **unresolved logical plan**. For DataFrames,
each API call adds a node to the plan directly.

At this stage Spark knows the *shape* of the query but not what the names refer to.
`customer_id`, `segment` and `amount` are still just strings. In `explain` output you'll see
them shown as `'customer_id` with a leading apostrophe, which means "unresolved."

### 1.4 Phase 2: Analysis → Resolved Logical Plan

The **Analyzer** uses the **Catalog** (Hive Metastore, a lakehouse catalog, or file metadata) to:

- Resolve table and view names to real relations
- Bind column references to specific attributes with unique IDs (for example `amount#12`)
- Resolve functions (`sum`, `upper`, UDFs)
- Apply **type coercion**, such as inserting casts when comparing a `date` column to a string
  literal
- Validate the query: missing columns and ambiguous references fail here as `AnalysisException`

> **Tip:** If you get an `AnalysisException`, your query never reached the optimizer. It's a
> naming or typing issue, not a performance issue.

### 1.5 Phase 3: Logical Optimization → Optimized Logical Plan

This is where most of the magic happens. The **Optimizer** applies dozens of rules grouped into
batches. The ones that matter most day to day:

| Rule family | What it does | Effect on our example |
|---|---|---|
| **Predicate pushdown** (`PushDownPredicates`, `PushPredicateThroughJoin`) | Moves filters as close to the data source as possible | `order_date >= ...` is pushed below the join to the `orders` scan; `country = 'US'` is pushed to the `customers` scan |
| **Column pruning** (`ColumnPruning`) | Removes columns no one downstream needs | Only `customer_id`, `order_date`, `amount`, `country`, `segment` are read |
| **Constant folding** (`ConstantFolding`) | Evaluates constant expressions at plan time | `1 + 2` becomes `3` |
| **Boolean simplification** | Simplifies `true AND x`, `NOT(NOT x)`, etc. | Cleaner predicates |
| **Combine / collapse rules** (`CollapseProject`, `CombineFilters`) | Merges adjacent projects or filters | Fewer operators |
| **Null propagation / filter inference** (`InferFiltersFromConstraints`) | Derives new predicates, such as `isnotnull(customer_id)` on both join sides | Fewer rows reach the join |
| **Subquery rewrites** | Turns correlated subqueries into joins | Avoids per-row execution |

**Cost-Based Optimization (CBO)** uses available table and column statistics to improve
estimates and, with the relevant optimizer settings enabled, supports:

- **Join reordering** for multi-way joins
- Better **build-side selection** and size estimates

Statistics collection has distinct levels:

- `ANALYZE TABLE ... COMPUTE STATISTICS` collects **row count and size in bytes**.
- Adding `NOSCAN` collects **size only**, without scanning the table for a row count.
- Use `COMPUTE STATISTICS FOR COLUMNS col1, col2` or `COMPUTE STATISTICS FOR ALL COLUMNS`
  to collect **column statistics as well as table statistics**.

See the [Spark `ANALYZE TABLE` reference](https://spark.apache.org/docs/4.1.0/sql-ref-syntax-aux-analyze-table.html).
Collecting statistics does not, by itself, enable every CBO feature.

### 1.6 Phase 4: Physical Planning → Physical Plan

The **SparkPlanner** applies **strategies** that map each logical operator to one or more
physical operators:

| Logical | Possible physical operators |
|---|---|
| `Join` | `BroadcastHashJoinExec`, `SortMergeJoinExec`, `ShuffledHashJoinExec`, `BroadcastNestedLoopJoinExec` |
| `Aggregate` | `HashAggregateExec`, `ObjectHashAggregateExec`, `SortAggregateExec` |
| `Relation` | `FileSourceScanExec` (with pushed filters, partition filters, selected columns) |

After the strategy picks operators, **preparation rules** finish the plan:

- **EnsureRequirements** inserts `Exchange` (shuffle) and `Sort` nodes wherever an operator's
  required data distribution or ordering isn't already met
- **Whole-stage code generation** fuses compatible operators into generated code so they
  can pass values directly to each other. The `*(n)` markers in a physical plan identify
  codegen regions, not Spark scheduling-stage IDs.
- **Adaptive Query Execution (AQE)** wraps the plan in `AdaptiveSparkPlanExec` so Spark can
  re-optimize *at runtime*, using real shuffle statistics. It can coalesce shuffle partitions,
  switch sort-merge joins to broadcast joins, and split skewed partitions.

A simplified physical plan for our example might look like this:

**Read operator trees from the scan leaves upward**, following data into filters, the join
and aggregations. The workflow figures show planning phases from top to bottom instead.
This plan is illustrative and simplified for readability; join choices and partition counts depend on the input and settings.

```text
AdaptiveSparkPlan isFinalPlan=false
+- HashAggregate(keys=[segment], functions=[sum(amount)])
   +- Exchange hashpartitioning(segment, 200)
      +- HashAggregate(keys=[segment], functions=[partial_sum(amount)])
         +- Project [amount, segment]
            +- BroadcastHashJoin [customer_id], [customer_id], Inner, BuildRight
               :- Project [customer_id, amount]
               :  +- Filter (isnotnull(order_date) AND order_date >= 2026-01-01 AND isnotnull(customer_id))
               :     +- FileScan parquet [customer_id, order_date, amount]
               :          PushedFilters: [IsNotNull(order_date), GreaterThanOrEqual(order_date, 2026-01-01), ...]
               +- BroadcastExchange HashedRelationBroadcastMode
                  +- Project [customer_id, segment]
                     +- Filter (isnotnull(country) AND country = US AND isnotnull(customer_id))
                        +- FileScan parquet [customer_id, country, segment]
                             PushedFilters: [IsNotNull(country), EqualTo(country, US), ...]
```

Things to notice:

- `PushedFilters` shows predicates passed to the Parquet reader. It does not prove that
  particular row groups were skipped; that depends on their metadata and values.
- Only the needed columns are read
- The aggregation is split into **partial** (before the shuffle) and **final** (after the shuffle)
- The small `customers` side is broadcast, so no shuffle is needed for the join

### 1.7 Execution in standard Spark
{: id="17-execution-in-vanilla-spark-row-at-a-time-on-the-jvm"}

Standard Spark already uses an optimized **JVM** execution path. It can read Parquet into
columnar batches and fuse supported operators through whole-stage code generation.
Generated code can pass values in local variables without creating an intermediate row
object for every operator. Row-oriented operators and `ColumnarToRow` boundaries still
appear where required.

NEE adds another implementation for eligible work: native columnar operators, optimized
memory layouts and batch-oriented computation. Its opportunity is to reduce overhead in
that work, not to rescue an otherwise unoptimized Spark engine. Whether it helps depends
on the workload, conversions and resource costs.

---

## Part 2: What changes when the Native Execution Engine is enabled

### 2.1 The core idea

A **Native Execution Engine** keeps Spark's APIs, planning framework, scheduling and cluster
model. Through Gluten, it replaces **eligible physical computation** with native,
**columnar, vectorized** execution in Velox. It does not replace the entire physical plan
or require every operator to run natively.

> **Key point:** Catalyst still does all the logical optimization. The NEE doesn't replace the
> optimizer. Gluten integrates with physical planning to prepare supported work for native
> execution. Spark can still adapt eligible remaining work through AQE during execution.

AQE, eligible cost-based rewrites, column pruning and predicate pushdown remain available
when operators are offloaded.

In Microsoft Fabric, the Native Execution Engine is built on two open-source projects:

- **Apache Gluten :** the "glue" layer, originally introduced by Intel, that plugs
  into Spark, rewrites the physical plan and hands work to a native backend
- **Velox:** a C++ vectorized execution library introduced by Meta, which does the actual
  computation

The NEE is supported on **Runtime 1.3 (Apache Spark 3.5, Delta Lake 3.2)** and **Runtime 2.0
(Apache Spark 4.1, Delta Lake 4.2)**. It works with data across OneLake, including data accessed
through shortcuts. **I recommend Runtime 2.0** for its expanded native coverage and execution
improvements.

### 2.2 Enabling it

In Microsoft Fabric there are three levels of control:

**Environment level (recommended).** Open the environment, go to **Spark compute →
Acceleration**, select **Enable native execution engine**, then save and publish. Every notebook
and Spark job definition that uses the environment inherits the setting.

**Notebook level.** Set `spark.native.enabled` in a `%%configure` cell before the session
starts. If it has already started, restart it and run that cell first. Part 3 shows the
complete first cell for the lab.

**Spark job definition level.** Under **Spark Compute**, add the Spark property
`spark.native.enabled` with value `true`, then save before running the job. Do not put
`%%configure` in its execution script; that command is notebook-only.

**Temporarily controlling subsequent queries.** `spark.conf.set` changes a **shared session
setting**, not a setting isolated to one cell or query. The hands-on comparison below saves
the original value, builds and executes a fresh report under each setting, and restores
the original value in `finally`. Do not run other notebook work concurrently while switching
this setting. Changing it does not recompute cached results.

> **No extra settings needed:** native CSV reading, Python and Scala UDF support, and complex
> data type support need no separate feature switches once NEE is enabled. Individual
> operations must still meet the support requirements, including compatible ANSI settings.

### 2.3 Where the NEE plugs into the pipeline

**Gluten** checks whether physical work is eligible for offload. It describes supported
groups using **Substrait**, a format for query-plan instructions, and **Velox** executes
them on the executors. Substrait describes the calculation; it is not the stream of input
rows. The optional advanced section explains this handoff in detail.

Unsupported work can stay on the standard JVM path, so a report can mix both paths.
This **fallback** is a compatibility choice, not a promise to recover from every native
runtime error. Spark still needs sufficient memory, working storage access and valid input.
An unsupported native operator does not, by itself, require a different query, but neither
native execution nor fallback guarantees a performance improvement.

<figure class="centered-figure">
<a href="{{ '/assets/images/fabric-catalyst-velox/native-execution-workflow.svg' | relative_url }}"><img src="{{ '/assets/images/fabric-catalyst-velox/native-execution-workflow.svg' | relative_url }}" alt="Fabric native execution workflow: Catalyst planning, Gluten validation and Transformer rewriting, Substrait plans passed through JNI, and Velox columnar execution on Spark executors, with Python or JVM evaluation where required." width="900" height="1358" loading="lazy"></a>
<figcaption>Figure 2. Gluten bridges Spark planning and Velox execution; Spark still coordinates both native and JVM paths. Select the image to view it at full size.</figcaption>
</figure>
<br>
Spark still schedules stages and tasks, handles retries and owns the cluster. **Inside each
task**, the work is done by Velox instead of JVM-generated code wherever possible.

### 2.4 What the Fabric native engine supports
{: id="24-what-runs-natively-in-fabric-today"}

| Area | Native support | Notes |
|---|---|---|
| **Parquet and Delta** | Yes | The original sweet spot. Includes parallel Delta snapshot loading and acceleration for Z-ordered and Liquid Clustered tables |
| **CSV** | Yes | Purpose-built Velox CSV reader with SIMD-optimized parsing |
| **JSON** | Yes | Reading and parsing run in the Velox-based native layer |
| **XML** | No | Falls back to the JVM engine |
| **Python UDFs** | Supported integration | Scalar and Pandas UDF bodies run in Python workers, not Velox. NEE can optimize data transfer. |
| **Scala UDFs** | Supported integration | The UDF body runs on the JVM. Eligible operators around it can run in Velox. |
| **Complex types** | Yes | Arrays, maps, structs and common nested combinations |
| **Operators** | Broad | Includes rollup hash aggregate, broadcast nested loop join and precise timestamp formats |
| **Structured Streaming** | No | Falls back to the JVM engine |
| **ANSI SQL mode** | No | Unsupported in Runtime 1.3 and Runtime 2.0; use the standard JVM engine |

We'll come back to the new areas (CSV, JSON, UDFs and complex types) in Part 4, once the core
mechanics are clear.

---

## Part 3: Practical guidance for Spark developers
{: id="part-5-practical-guidance-for-spark-developers"}

### 3.1 Run the same report with NEE off and on

Use a disposable Runtime 2.0 notebook with a default lakehouse attached. Run the four
cells in order, without concurrent work or cached report results.

**Cell 1 — configure the test session.** Run this before any PySpark code. If a session
is already running, restart it first. ANSI mode is off **for this comparison only**:
if your workload requires ANSI semantics, keep it on the standard engine.

```python
%%configure
{
  "conf": {
    "spark.native.enabled": "true",
    "spark.sql.ansi.enabled": "false"
  }
}
```

**Cell 2 — define the report.** Run the [Part 1 function and its import](#12-the-four-phases)
in the configured session. Rerun this cell if you restart the session.

**Cell 3 — create two small Parquet inputs.** Unique paths avoid overwriting existing files:

```python
from datetime import date, datetime
from uuid import uuid4

if spark.conf.get("spark.sql.ansi.enabled").lower() == "true":
    raise ValueError("Use a non-ANSI test session for this NEE comparison.")

lab_root = f"Files/catalyst_nee_guide/{uuid4().hex}"
orders_path = f"{lab_root}/orders"
customers_path = f"{lab_root}/customers"
print(f"Lab files (delete only this unique directory after testing): {lab_root}")

spark.createDataFrame(
    [
        (1, date(2026, 1, 2), 120.0, 0.10),
        (1, date(2026, 1, 3), 80.0, 0.10),
        (2, date(2026, 1, 4), 200.0, 0.20),
        (3, date(2026, 1, 5), 50.0, 0.05),
        (1, date(2025, 12, 31), 999.0, 0.10),
    ],
    "customer_id LONG, order_date DATE, amount DOUBLE, tax_rate DOUBLE",
).write.mode("errorifexists").parquet(orders_path)

spark.createDataFrame(
    [(1, "US", "consumer"), (2, "CA", "business"), (3, "US", "business")],
    "customer_id LONG, country STRING, segment STRING",
).write.mode("errorifexists").parquet(customers_path)
```

**Cell 4 — rebuild and execute the report under each setting.** The `finally` block restores
the original session setting even if either run fails:

```python
original_native = spark.conf.get("spark.native.enabled", None)
expected = [("business", 50.0), ("consumer", 200.0)]

try:
    for label, enabled in [("NEE off", "false"), ("NEE on", "true")]:
        spark.conf.set("spark.native.enabled", enabled)
        orders = spark.read.parquet(orders_path)
        customers = spark.read.parquet(customers_path)
        report = build_report(orders, customers)

        print(f"{label}: report action starts {datetime.now().isoformat(timespec='seconds')}")
        rows = report.collect()  # Safe here because this fixture has only two output rows.
        actual = sorted((row.segment, row.revenue) for row in rows)
        if actual != expected:
            raise AssertionError(f"{label}: expected {expected}, got {actual}")
        print(label, actual)
        report.explain(mode="formatted")
finally:
    if original_native is None:
        spark.conf.unset("spark.native.enabled")
    else:
        spark.conf.set("spark.native.enabled", original_native)
```

Both runs should return **business: $50** and **consumer: $200**. The Canadian customer's
order is excluded, as is the order before 2026. Ordering is normalized in Python because
the report does not request a sort. Do not copy `collect()` onto a large production result;
use an appropriate output action and bounded correctness checks instead.

This tiny fixture is **not a benchmark**. Enabling NEE does not prove that every operator
was offloaded. Use the timestamps to locate the report actions, rather than the earlier
fixture writes, in the Spark UI. Inspect the completed plans as follows. After testing,
delete only the printed unique lab directory through the lakehouse explorer.

### 3.2 How to check whether your query runs natively
{: id="51-how-to-check-whether-your-query-runs-natively"}

1. **Identify planned native work.** Look for `Transformer` or `NativeFileScan` in the
   plan. `explain()` prints a plan; the lab's `collect()` is what executes the report.
2. **Spark UI → Gluten SQL / DataFrame tab**: shows the Gluten build information and, for each
   query, **native and JVM node counts**. Select the completed report action and inspect
   its fallback details. Native coverage is not a percentage of time saved.
3. **Query execution graph**: in the Spark UI plan view, **green** nodes ran on the Native
   Execution Engine and **light blue** nodes ran on the JVM engine.
4. **Fabric Spark Advisor**: shows fallback alerts **directly in the notebook cell output**
   while the cell runs, so you can spot unsupported operators without leaving the notebook.

**Is this fallback?** The NEE-off run is a baseline, not a fallback. For the NEE-on run,
match the operator to the evidence. These examples are illustrative, not captured lab output:

| What you see in the completed execution | What you can conclude |
|---|---|
| A green native aggregate feeds `VeloxColumnarToRow` at the output of `collect()`. | Spark needs rows to return the result. That conversion alone is **not evidence of fallback**. |
| In a different NEE-on query, the XML scan is light blue and Spark Advisor identifies the unsupported input format as the reason. | **The scan fell back.** The reason explains why that operator used the JVM. Check downstream nodes separately; an eligible aggregate can still run in Velox. |

Neither a green node nor a fallback alert measures speed. Compare answers first, then time
repeated runs on representative data with comparable cache state and compute resources.

### 3.3 Writing NEE-friendly code
{: id="52-writing-nee-friendly-code"}

| Do | Avoid |
|---|---|
| Use **built-in Spark SQL functions** first (`F.when`, `F.regexp_extract`, `F.date_trunc`, etc.) | Writing UDFs for logic that built-ins can express |
| When you need a Python UDF, use a **Pandas UDF** (`@pandas_udf`) | Scalar `udf()` for hot paths: supported, but gains are small |
| Read **Parquet, Delta, CSV or JSON** natively and check the plan | XML in hot paths; convert it to Delta early |
| Give CSV/JSON reads an **explicit schema** | Relying on schema inference for large or frequent reads |
| Keep **nested data nested** and use array/map/struct functions | Flattening just for performance, or very deep nesting |
| Keep filters **simple and type-matched** so they can be pushed to the scan | Comparing date columns with strings, or wrapping filter columns in UDFs (blocks pushdown) |
| Select only the columns the result needs; check Catalyst's column pruning in the plan | Materializing or passing unnecessary columns through an opaque processing boundary |
| Check `explain()`, the Gluten tab and Advisor alerts after changes | Assuming "NEE on" means "everything is native" |

Within one optimizable lazy query, `select("*")` followed by a narrower projection can
produce the same optimized plan as selecting those columns immediately. Earlier selection
matters when a boundary would otherwise force unnecessary columns to be processed, such as
writing a wide intermediate result or passing a whole row into an opaque UDF. Assigning a
DataFrame to a variable is not such a boundary.

### 3.4 Where the NEE helps most, and least
{: id="53-where-the-nee-helps-most-and-least"}

| Typically big wins | Typically smaller wins |
|---|---|
| Scan-heavy queries on Parquet/Delta | Very small datasets (fixed overheads dominate) |
| CSV ingestion and CSV-to-Delta ETL | Pipelines dominated by scalar Python UDFs |
| Filters, projections, aggregations, hash joins | Pipelines with frequent fallbacks / transitions |
| Pandas UDF-heavy feature engineering | I/O-bound or network-bound jobs |
| Nested telemetry, event and JSON workloads | Structured Streaming and XML (not accelerated) |
| CPU-bound analytical (TPC-H / TPC-DS-like) workloads | |

---

## Part 4: Wider native coverage: file formats, UDFs and complex types

The same Spark/Gluten/Velox pipeline applies to different formats, user functions and nested
data. Wider support changes **how much of a real-world query can stay native**. Historically,
these features often introduced boundaries near the start or middle of a pipeline:

```text
BEFORE (typical semi-structured pipeline)
  JSON/CSV scan (JVM, rows) → RowToVeloxColumnar → native filter/project
       → VeloxColumnarToRow → Python UDF (JVM ↔ Python) → RowToVeloxColumnar
       → native aggregate → ...

NOW
  NativeFileScan json/csv → native filter/project (nested types stay native)
       → UDF evaluated with minimal conversion → native aggregate → ...
```

### 4.1 Native file readers: CSV and JSON

#### CSV

Previously, when the NEE met a CSV source, it used **Spark's default CSV reader**. The data was
parsed on the JVM as rows and then converted to columnar format, so CSV workloads missed out on
the vectorized execution that Parquet and Delta got.

Fabric's NEE now includes a **purpose-built CSV reader powered by Velox**:

- **SIMD-optimized parsing.** The parser uses CPU vector instructions to process multiple bytes
  at once, speeding up field parsing, delimiter detection and type conversion.
- **Structural indexing (Mison-based).** For compatible workloads, the engine first finds field
  boundaries in a single pass, then parses. This lowers CPU use on large files.
- **Common Spark CSV options are supported**, including custom delimiters, quote and escape
  characters, header inference, explicit schemas, null value handling, multi-line records and
  encoding settings.

In the plan, a CSV scan now appears as a native file scan or Transformer node, just like Parquet
and Delta. The CSV data flows straight into native filters, joins and aggregations. A CSV source
joined with a Delta table, for example, can run entirely in the native path.

#### JSON

JSON is everywhere in lakehouse pipelines: application events, API payloads, telemetry,
configuration and control files for metadata-driven frameworks, and even Delta Lake transaction
metadata.

Before native JSON support, a JSON source was read and parsed on the JVM. Even when every
operator after the scan could run natively, the data had to go through row-based processing
first and then be converted. With native JSON support, **JSON reading and
parsing run in the Velox-based native layer**, and parsed values come out as **columnar
batches** that feed directly into native operators.

Standard Spark APIs work as before. This illustration assumes JSON files at the stated
path with `event_type` and timestamp-typed `event_ts` fields:

```python
from pyspark.sql import functions as F

event_schema = "event_type STRING, event_ts TIMESTAMP"
events = spark.read.schema(event_schema).json("Files/landing/events/")

hourly = (
    events.filter(F.col("event_type").isNotNull())
          .groupBy(F.date_trunc("hour", "event_ts").alias("hour"), "event_type")
          .count()
)
```

If every operation in the plan is supported, the JSON read and everything after it can run in
the native columnar path.

The gain is about more than parse speed. It's about **where native execution starts**. A native
reader at the very start of the plan means the whole pipeline (filters, projections, joins,
aggregations) can stay columnar, with no early stop on the JVM.

> **Status note:** Native JSON reading and parsing are **supported**. **XML still
> falls back.** Check `explain()` for a native scan on your JSON source.

> **Tip:** Give JSON and CSV reads an **explicit schema** where you can. It avoids a separate
> schema-inference pass and gives Catalyst exact types to plan with, which also helps with the
> type-matching guidance in 4.4.

### 4.2 Python and Scala UDFs

UDFs were the textbook reason to tell developers "this will fall back." That's no longer true in
Fabric.

#### Why Python UDFs were expensive

In the conventional Spark model, running a Python UDF involves:

1. Converting data from Spark's internal format
2. Serializing it and sending it to Python worker processes
3. Running the Python function
4. Serializing the results back into the JVM
5. Resuming Spark execution

Each step adds serialization cost and CPU overhead, and the round trip **breaks the columnar
pipeline**. With an NEE that didn't support UDFs, it was worse: native columnar → JVM rows →
Python → JVM rows → native columnar.

#### What the NEE does now

Fabric's NEE **reduces this overhead by optimizing the data transfer path and keeping vectorized
processing where possible**. It supports both kinds of Python UDF:

| UDF type | How it's defined | Fit with the native engine |
|---|---|---|
| **Scalar UDF** | `udf()`: one row at a time | Overhead reduced, but the function itself still runs row by row in Python |
| **Vectorized (Pandas) UDF** | `@pandas_udf`: works on batches through Apache Arrow | Natural fit: Arrow batches line up with the engine's columnar model |

Conceptually, a Pandas UDF in a native plan looks like this:

<figure class="centered-figure">
<a href="{{ '/assets/images/fabric-catalyst-velox/pandas-udf-workflow.svg' | relative_url }}"><img src="{{ '/assets/images/fabric-catalyst-velox/pandas-udf-workflow.svg' | relative_url }}" alt="Conceptual Pandas UDF flow: Velox columnar batch, Arrow batch, Python worker processing pandas Series, Arrow results, and a Velox columnar batch for further native work." width="900" height="1030" loading="lazy"></a>
<figcaption>Figure 3. Arrow batches connect native processing with Python UDF execution. Implementation details vary. Select the image to view it at full size.</figcaption>
</figure>
<br>
Arrow batches align with vectorized processing and can reduce row conversions. Treat the
drawing as a conceptual transfer path, not a guarantee of zero-copy execution or the absence
of every intermediate row object. Python UDF code still executes in Python workers, not Velox.

This example uses the numeric `amount` and `tax_rate` columns supplied by the hands-on
setup. It defines a new DataFrame; an action is still required to execute it:

```python
import pandas as pd
from pyspark.sql.functions import pandas_udf
from pyspark.sql.types import DoubleType

@pandas_udf(DoubleType())
def net_amount(amount: pd.Series, tax_rate: pd.Series) -> pd.Series:
    return amount / (1 + tax_rate)

result = orders.withColumn("net_amount", net_amount("amount", "tax_rate"))
```

Supported UDF integrations need no separate feature switch beyond enabling NEE. Existing
code can benefit, but the improvement depends on the function, types and transfer costs.

#### Scala UDFs

Scala UDFs already run in the JVM, so there's no Python process to cross into. With the NEE, the
engine **offloads the supported operations around the UDF to the vectorized C++ path** and keeps
the UDF's own evaluation efficient in the JVM. Scala UDFs that work on supported data types are
accelerated without code changes.

```scala
%%spark
import org.apache.spark.sql.functions.udf
import spark.implicits._

val normalizeSku = udf((s: String) => s.trim.toUpperCase)
val result = spark.table("sales.products").withColumn("sku_norm", normalizeSku($"sku"))
```

This Scala illustration assumes an existing `sales.products` table with a non-null string
`sku` column. The UDF's body is still JVM code.

> **How it works internally (open-source Gluten):** Gluten includes a "partial project"
> approach. Only the columns a JVM UDF needs are converted for the UDF, and the rest of the
> batch stays columnar and native. Fabric doesn't document its internal operator names, so treat
> this as the general idea rather than the exact Fabric implementation.

#### Where UDFs still fall short

- **Prefer built-in functions when they express the rule.** Catalyst can inspect expressions
  such as `F.when`, and eligible implementations can run in Velox. Support still depends on
  arguments, types and configuration; a built-in name alone does not guarantee offload.
- **Not every Python library works in the vectorized path.** Libraries that need arbitrary
  Python object serialization may still cause a fallback.

### 4.3 Complex data types: arrays, maps and structs

Modern lakehouses depend on nested and semi-structured data. Flattening it just to keep a fast
engine happy costs time, storage and readability. Fabric's NEE now gives optimized support for:

| Data type | Description | Typical use |
|---|---|---|
| **Array** | Ordered collection of elements | Event tags, product categories |
| **Map** | Key-value pairs | Configuration properties, metadata |
| **Struct** | Named fields of different types | Nested customer records, addresses |

Accelerated operations include:

- **Array functions:** `explode`, `array_contains`, `size`, `flatten`, `transform`
- **Map functions:** `map_keys`, `map_values`, `element_at`
- **Struct access:** dot notation (`metadata.source`) and `getField`
- **Nested combinations:** arrays of structs, maps with array values

#### How nested data is represented natively

This is where the Catalyst → Substrait → Velox chain carries through cleanly:

| Layer | Array | Map | Struct |
|---|---|---|---|
| **Spark (Catalyst)** | `ArrayType` | `MapType` | `StructType` |
| **Substrait** | `list` type | `map` type | `struct` type; fields addressed by nested field references |
| **Velox** | `ArrayVector`: offsets + sizes over one flat child vector of elements | `MapVector`: offsets + sizes over flat key and value child vectors | `RowVector`: one child vector per field |

Because the children are ordinary flat vectors, nested data gets the same benefits as flat
columns: SIMD-friendly loops, encodings and lazy loading. Reading `metadata.source` means
touching one child vector, not unpacking whole objects row by row. Catalyst's **nested column
pruning** works well with this: when only one field of a struct is selected, only that field
needs to be read.

#### Example

This illustration assumes an existing `events.telemetry` table with `event_id`, an array
of string `tags`, and a struct `metadata` containing a string `source` field.

```python
from pyspark.sql import functions as F

telemetry = spark.table("events.telemetry")   # tags: array<string>, metadata: struct<source:string, ...>

per_tag = (
    telemetry
      .filter(F.size("tags") > 0)
      .select("event_id",
              F.col("metadata.source").alias("source"),   # struct field access
              F.explode("tags").alias("tag"))             # array explode
      .groupBy("source", "tag")
      .count()
)
```

You don't need to flatten the stored data first. Here `explode` deliberately produces one
logical row per tag so the aggregation can count tags. That change in the *number* of rows
doesn't require row-at-a-time execution: eligible operators can process those values in
columnar batches.

#### Why it matters beyond speed

Microsoft reports up to **2.35× faster end-to-end TPC-DS** with complex types. Complex type
support also helps with:

- **Z-ORDER:** nested columns can take part in optimized data layout
- **Liquid clustering:** eligible complex-type columns can be clustering keys without
  flattening, starting in Runtime 2.0 with
  `spark.microsoft.delta.clusteredTable.complexTypes.enabled` enabled
- **Semi-structured analytics:** JSON payloads and event streams stay nested and natural to query
- **Telemetry and IoT:** hierarchical structure is kept

Complex-type **clustering keys** have additional restrictions: a struct's leaf fields must
all be eligible types, an array's element type must be eligible, and a map's key and value
types must be both orderable and eligible. `BinaryType`, `BooleanType` and `NullType` are
not eligible clustering-key types. See [liquid clustering supported column types](https://learn.microsoft.com/en-us/fabric/data-engineering/liquid-clustering#supported-column-types).
These clustering requirements are separate from NEE's ability to query nested data; the
clustering switch is not required for ordinary array, map or struct queries.

**Limitation:** very deeply nested types (for example arrays of maps of structs) may still fall
back to the JVM for certain operations.

### 4.4 What still falls back

| Scenario | Behavior | What to do |
|---|---|---|
| **Structured Streaming** | Not supported; runs on the JVM engine | Expect JVM performance for streaming jobs |
| **XML sources** | Not accelerated | Convert to Delta/Parquet early in the pipeline |
| **Very deeply nested types** | Some operations fall back | Simplify the nesting where it's practical |
| **Python libraries needing arbitrary object serialization** | May fall back | Use built-ins, or Pandas UDFs on Arrow-friendly types |
| **ANSI SQL mode** | Not supported by NEE on Runtime 1.3 or Runtime 2.0; uses the JVM path | Keep the JVM engine if ANSI SQL semantics are required |
| **Date comparisons with mismatched types** | Can prevent acceleration | Use matching types, for example `CAST(order_date AS DATE) = DATE '2024-05-20'` |
| **Unsupported functions or expressions** | Fall back | Check the Gluten docs; rewrite with supported built-ins |

**Runtime 1.3 behavior differences.** On Runtime 1.3 there are known differences between native
and JVM results for decimal-to-float casts, `round()`, duplicate-key checks in `map()`, element
order in `collect_list()` with `DISTRIBUTE BY`/`SORT BY`, and timezone handling. These documented
native/JVM discrepancies are fixed in Runtime 2.0; use it for the compatibility fixes.

**Collection ordering still needs an explicit rule.** Runtime 2.0's compatibility fixes do
not make `collect_list()` ordering deterministic. [Spark documents nondeterministic element
ordering after shuffles](https://spark.apache.org/docs/4.1.0/api/python/reference/pyspark.sql/api/pyspark.sql.functions.collect_list.html).
If order matters, explicitly sort the collected array: for value order, use
`sort_array(collect_list(...))`. For chronological or another business-defined order,
collect the ordering keys alongside each value in a struct, sort the array by those keys
with a deterministic tie-breaker, then extract the values. Sorting input rows before
aggregation is not a general guarantee of the final array order.

**Networking.** NEE currently does **not support storage access through managed private
endpoints** on either Runtime 1.3 or Runtime 2.0. Use the **standard Spark JVM engine** for
workloads requiring this access; do not rely on automatic operator fallback to resolve the
networking limitation. Creating separate Blob and DFS endpoints does not make this a
supported NEE configuration. See the [NEE limitations](https://learn.microsoft.com/en-us/fabric/data-engineering/native-execution-engine-overview#existing-limitations).

---

## Part 5: Optional advanced depth: Gluten, Substrait and Velox
{: id="part-3-apache-gluten-substrait-and-velox-step-by-step"}

### 5.1 Gluten's role: the bridge
{: id="31-glutens-role-the-bridge"}

Gluten uses Spark's own extension points rather than forking Spark:

- **`SparkPlugin`** (driver and executor plugins) initializes the native backend and loads the
  native libraries
- **`SparkSessionExtensions` / columnar rules** inject rules that run on the **physical plan**
  produced by Catalyst
- **Columnar shuffle manager** keeps data columnar across shuffle boundaries
- **Off-heap memory integration** lets native allocations take part in Spark's memory management
  and spilling

So Gluten sits *between* Catalyst's physical planning and execution.

### 5.2 Step 1: Validation (can this run natively?)
{: id="32-step-1-validation-can-this-run-natively"}

Not every Spark operator, expression, data type or function is supported natively. Before
swapping anything, Gluten **validates** each physical operator:

1. **JVM-side checks:** Is the operator type supported? Are the expressions, data types and
   configs supported?
2. **Native-side validation:** Gluten can build a small Substrait fragment for the operator and
   ask the backend (Velox) whether it can execute it.

Each node is tagged as **offload** or **fallback**.

If validation fails, Gluten can leave the operator or a larger region on the standard path.
See [§4.4](#44-what-still-falls-back) for examples and workarounds.

### 5.3 Step 2: Rewriting the physical plan into Transformers
{: id="33-step-2-rewriting-the-physical-plan-into-transformers"}

Supported Spark operators are represented by Gluten **Transformer** operators. These are
**JVM-side plan objects** that describe eligible computation in Substrait and arrange its
offload. The supported computation executes in Velox's C++ operators; the Transformer
objects themselves do not become C++ code.

| Vanilla Spark physical operator | Gluten replacement (Velox backend) |
|---|---|
| `FileSourceScanExec` | `FileSourceScanExecTransformer` (shown in Fabric as a `*NativeFileScan` node) |
| `FilterExec` | `FilterExecTransformer` |
| `ProjectExec` | `ProjectExecTransformer` |
| `HashAggregateExec` | `HashAggregateExecTransformer` (for example `RollUpHashAggregateTransformer` for rollups) |
| `BroadcastHashJoinExec` | `BroadcastHashJoinExecTransformer` |
| `ShuffledHashJoinExec` / `SortMergeJoinExec` | `ShuffledHashJoinExecTransformer` / `SortMergeJoinExecTransformer` |
| `BroadcastNestedLoopJoinExec` | `BroadcastNestedLoopJoinExecTransformer` |
| `SortExec` | `SortExecTransformer` |
| `ShuffleExchangeExec` | `ColumnarShuffleExchangeExec` |

Spark whole-stage codegen groups compatible operators into generated Java code. Gluten
instead groups eligible operators into a native pipeline described by a Substrait plan.
Neither grouping is a Spark scheduling stage.

### 5.4 Step 3: Inserting transitions for fallbacks
{: id="34-step-3-inserting-transitions-for-fallbacks"}

Neighboring operators can require different data representations. Velox produces native
**columnar batches**; a standard Spark consumer might require **rows**. Gluten inserts
transition operators where those boundaries require them:

- **`VeloxColumnarToRow`** (native columnar → Spark rows)
- **`RowToVeloxColumnar`** (Spark rows → native columnar)

Gluten also has heuristics to avoid "ping-pong" plans. If offloading a small piece would cause
expensive back-and-forth transitions, it may choose to fall back a larger section of the plan
instead.

> **Performance rule of thumb:** Check correctness and end-to-end benefit, not just native
> coverage. Frequent conversions in a hot pipeline can offset native gains. A final
> conversion to return Spark rows is not, by itself, unsupported-operator fallback, and its
> cost depends on the output volume. Native readers and supported UDF integrations can
> reduce boundaries, but neither eliminates every conversion in every query.

### 5.5 Step 4: Building the Substrait plan
{: id="35-step-4-building-the-substrait-plan"}

**Substrait** is an open, cross-language specification for relational query plans, serialized as
**Protocol Buffers**. It gives Gluten an engine-neutral way to say "here is a pipeline of
relational operations" without tying Spark to Velox internals. That's why Gluten can support
more than one backend: Velox, and ClickHouse in other deployments.

For each native pipeline, Gluten walks its Transformer nodes and builds a Substrait plan:

| Spark / Gluten concept | Substrait representation |
|---|---|
| Scan (files, format, columns, pushed filters) | `ReadRel` (with local files / split info, file format, base schema, filter) |
| Filter | `FilterRel` |
| Project | `ProjectRel` |
| Aggregate (partial/final) | `AggregateRel` (with grouping expressions and measures, plus phase) |
| Join | `JoinRel` (join type, keys, post-join filter) |
| Sort | `SortRel` |
| Columns | Field references by **ordinal** (position), not by name |
| Nested fields (`metadata.source`) | Nested field references into struct types |
| Functions (`sum`, `>=`, `size`, `element_at`) | **Function extensions** referenced by anchor IDs, with signatures |
| Literals and types | Substrait `Literal` and `Type` messages, including `list`, `map` and `struct` types |

Conceptually, the native stage from our example turns into something like this (illustrative,
simplified):

```text
Plan
└─ AggregateRel (phase: partial, groupings: [field 1], measures: [sum(field 0)])
   └─ ProjectRel (expressions: [field amount, field segment])
      └─ JoinRel (type: INNER, condition: equal(field customer_id_l, field customer_id_r))
         ├─ FilterRel (condition: and(is_not_null(order_date), gte(order_date, date '2026-01-01')))
         │  └─ ReadRel (parquet, columns: [customer_id, order_date, amount], splits: [...])
         └─ ReadRel (broadcast/iterator input: customers build side)
```

A few practical details:

- **Splits** (which files or row groups this task reads) are attached per task, so one plan can
  be reused across many tasks with different input splits.
- **Iterator inputs:** when a native stage reads data produced elsewhere (for example a shuffle
  read or broadcast), Gluten represents that input as a stream fed in from the JVM side, so
  Velox can consume batches from it.
- The serialized Substrait bytes are passed to the native library through **JNI** when the task
  starts.

### 5.6 Step 5: Velox converts Substrait into its own plan
{: id="36-step-5-velox-converts-substrait-into-its-own-plan"}

On the native side, Gluten's C++ layer receives the Substrait protobuf and uses a
**Substrait-to-Velox converter** to build a tree of **Velox `PlanNode`s**:

| Substrait | Velox PlanNode |
|---|---|
| `ReadRel` | `TableScanNode` (with the file connector, the format-specific reader, column handles and subfield filters) |
| `FilterRel` | `FilterNode` |
| `ProjectRel` | `ProjectNode` |
| `AggregateRel` | `AggregationNode` (partial / final / intermediate step) |
| `JoinRel` | `HashJoinNode` / `MergeJoinNode` / `NestedLoopJoinNode` |
| `SortRel` | `OrderByNode` |
| Iterator input | `ValueStreamNode` (pulls batches fed from Spark) |

Velox then:

1. Compiles expressions into vectorized **expression trees**, with common-subexpression handling
   and fast paths for simple cases
2. Breaks the plan into **pipelines** of **operators**, run by **Drivers** inside a Velox **Task**
3. Pushes filters into the scan as **subfield filters**, so the reader can skip non-matching
   data as early as possible

These are **Velox-internal** task and driver abstractions. A Velox Driver runs an operator
pipeline; it is not the Spark application's coordinating driver process.

### 5.7 Step 6: Vectorized execution in Velox
{: id="37-step-6-vectorized-execution-in-velox"}

This is where the speedup comes from. Velox processes data in **columnar vectors** (batches of
values per column), not one row at a time.

| Technique | Why it's faster |
|---|---|
| **Columnar vectors** | Values of one column are contiguous in memory, which is cache-friendly |
| **SIMD-friendly loops** | Tight loops over primitive arrays let the CPU process several values per instruction |
| **Encodings** (flat, constant, dictionary, lazy) | Avoids materializing or decoding data that isn't needed. Dictionary vectors let filters and projections work on indices instead of copying values |
| **Nested vectors** | Arrays, maps and structs are stored as columnar child vectors (see Part 4.3), so nested data is vectorized too |
| **Lazy loading** | Columns are decoded only if a downstream operator actually touches them, for example after a selective filter |
| **Native buffer management** | Native buffers are outside JVM garbage collection; the Spark application still has JVM objects and memory costs |
| **Optimized hash tables** | For joins and aggregations, with spilling when memory is tight |

Results stay in columnar form. If the next step is a **columnar shuffle**, the data is written
in columnar format without ever turning into Spark rows. If the next consumer is a JVM operator,
`VeloxColumnarToRow` converts it at that boundary.

### 5.8 Putting it together: the native physical plan
{: id="38-putting-it-together-the-native-physical-plan"}

After an action executes the report, a completed native plan can contain Transformer nodes
in place of standard operators. The following is **illustrative, not captured output from
the lab**. `isFinalPlan=true` represents a finalized adaptive plan; `explain()` alone does
not make the query execute or its adaptive plan become final.

```text
AdaptiveSparkPlan isFinalPlan=true
+- VeloxColumnarToRowExec
   +- ^(3) HashAggregateTransformer(keys=[segment], functions=[sum(amount)])
      +- AQEShuffleRead coalesced
         +- ShuffleQueryStage
            +- ColumnarExchange hashpartitioning(segment, 200)
               +- ^(2) HashAggregateTransformer(keys=[segment], functions=[partial_sum(amount)])
                  +- ^(2) ProjectExecTransformer [amount, segment]
                     +- ^(2) BroadcastHashJoinExecTransformer [customer_id], [customer_id], Inner, BuildRight
                        :- ^(2) FilterExecTransformer (... order_date >= 2026-01-01 ...)
                        :  +- ^(2) NativeFileScan parquet [customer_id, order_date, amount]
                        +- ColumnarBroadcastExchange
                           +- ^(1) FilterExecTransformer (... country = US ...)
                              +- ^(1) NativeFileScan parquet [customer_id, country, segment]
```

How to read it:

- **`^(n)`** identifies native whole-stage regions in this illustration. Operators in a
  region form a native pipeline up to its boundaries; do not treat an entire descendant
  subtree across exchanges as one region. These IDs are not Spark scheduling-stage IDs.
- **`Transformer`** suffixes and **`NativeFileScan`** scans mean the operator was offloaded.
- **`ColumnarExchange` / `ColumnarBroadcastExchange`** mean shuffle and broadcast stay columnar.
- **`VeloxColumnarToRowExec`** at the top converts native output to Spark rows for the
  consumer in this illustration. It does not, by itself, identify unsupported work.
  Conversion cost depends on the output volume.
- Catalyst's work is still visible: pushed filters, pruned columns, partial/final aggregation
  and the broadcast join choice all carried over.

Exact operator names vary slightly between Gluten versions and Fabric runtime builds. Look for
the patterns rather than exact strings.

---

## Summary

| Layer | Responsibility | Vanilla Spark | With NEE (Gluten + Velox) |
|---|---|---|---|
| **API** | Express the query | DataFrame / SQL | *Unchanged* |
| **Catalyst: analysis** | Resolve names, types, functions | Analyzer + Catalog | *Unchanged* |
| **Catalyst: optimization** | Logical rewrites, including eligible cost-based choices | Optimizer | Same optimization framework |
| **Spark physical planning** | Choose physical operators and required exchanges | SparkPlanner and preparation rules | Spark planning with Gluten integration |
| **Adaptive execution** | Revise eligible remaining work using runtime statistics | Spark AQE | Spark AQE remains available |
| **Plan rewriting** | Replace operators with native equivalents | — | **Gluten** validation + Transformers + transitions |
| **Plan representation** | Describe executable work | SparkPlan, including code-generated regions | SparkPlan with **Substrait** fragments for native regions |
| **File reading** | Turn files into data | JVM readers, including vectorized readers | **Native readers** for eligible Parquet, Delta, CSV and JSON scans |
| **Data types** | Represent values in memory | Optimized binary rows and columnar batches | **Velox vectors** for eligible operators, including nested types |
| **UDFs** | Run user code | JVM functions or Python workers; Arrow for Pandas UDFs | Same user-code languages, with optimized transfers where supported |
| **Execution** | Process the data | Optimized JVM operators, with codegen where supported | **Velox** C++ for eligible computation, with standard paths where needed |
| **Shuffle** | Move data between stages | Row-based sort shuffle | **Columnar** shuffle |

**The main takeaway:** the Native Execution Engine doesn't replace the Catalyst Optimizer. It
builds on it. Catalyst decides *what* the most efficient plan is. Gluten translates that plan
into the engine-neutral language of Substrait, and Velox decides *how* to run it as fast as the
hardware allows. With native CSV and JSON readers, UDF support and complex types, far more
real-world pipelines now stay native **from the first byte read to the last aggregate**. As a
Spark developer, your job is the same as always: write declarative, optimizer-friendly code.
Then check `explain()` so you know whether you're getting the full native benefit.

---

## Further reading

- Microsoft Learn: [Native execution engine for Fabric Data Engineering](https://learn.microsoft.com/en-us/fabric/data-engineering/native-execution-engine-overview)
- Microsoft Learn: [Python UDFs, Scala UDFs, and complex data types in native execution engine](https://learn.microsoft.com/en-us/fabric/data-engineering/native-execution-engine-udf-complex-types)
- Fabric Updates Blog: [Native Execution Engine now accelerates CSV workloads in Microsoft Fabric Spark](https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/native-execution-engine-now-accelerates-csv-workloads-in-microsoft-fabric-spark/5311861)
- Fabric Updates Blog: [Accelerate JSON workloads with the Native Execution Engine in Microsoft Fabric](https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/accelerate-json-workloads-with-the-native-execution-engine-in-microsoft-fabric/5364366)
- Apache Spark 4.1: [Inspecting query plans with `EXPLAIN EXTENDED`](https://spark.apache.org/docs/4.1.0/sql-ref-syntax-qry-explain.html)
- The Internals of Spark SQL (community guide): [How the Catalyst optimizer applies rules to a logical plan](https://books.japila.pl/spark-sql-internals/catalyst/Optimizer/)
- Apache Gluten: [Project documentation](https://gluten.apache.org/) and [GitHub repository](https://github.com/apache/gluten)
- Velox: [Project overview and architecture](https://velox-lib.io/)

> *Note: This blog post was written with assistance from AI*
