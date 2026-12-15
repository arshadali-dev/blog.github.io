---
layout: post
title: "Local PySpark, Remote Fabric: Introducing Fabric Spark Livy Connect"
date: 2026-12-14
published: true
description: "Run Spark SQL and batch DataFrame workloads on Microsoft Fabric from your local Python app. Explore a Spark Connect-like experience for querying, transforming, and writing data with familiar PySpark APIs."
excerpt: "Run Spark SQL and batch DataFrame workloads on Microsoft Fabric from your local Python app. Explore a Spark Connect-like experience for querying, transforming, and writing data with familiar PySpark APIs."
author: Arshad Ali
categories: [Microsoft-Fabric]
tags: [microsoft-fabric, apache-spark, data-engineering]
feature-img: assets/images/fabric-spark-livy-connect/banner.png
feature-title: ""
---

# Local PySpark, Remote Fabric: Introducing Fabric Spark Livy Connect

Suppose your Python application needs one number from a lakehouse: how many orders
are ready to ship? You want Spark to filter and count the rows where the data lives.
You want your local debugger to stop on the *next* line, where your application
decides what to do with that number. Neither step requires copying the orders to
your laptop. Nor should a one-line count require your application to manage a
remote session, submit a statement, poll it, and decode its output.

I built [Fabric Spark Livy Connect](https://github.com/arshadali-dev/fabric-spark-livy-connect)
for that workflow. You write a supported PySpark DataFrame transformation or SQL
query in a local Python program. The connector runs the Spark work on Microsoft
Fabric through Livy and returns the result to your program. You need neither a local
Spark cluster nor a Java installation.

**This is my personal community project, not a Microsoft release or a
Microsoft-supported connector.** This walkthrough covers the
[preview](https://github.com/arshadali-dev/fabric-spark-livy-connect).
It supports a documented subset of SQL and batch DataFrame operations. Use a
Fabric runtime supported by your connector release; the
[installation guide](https://github.com/arshadali-dev/fabric-spark-livy-connect/blob/main/docs/installation.md)
maintains the current Python, Spark client, and Fabric runtime requirements.

## Keep your Spark logic; change how you connect

The goal is to keep the Spark vocabulary you already know, not to introduce
another DataFrame API. If you have an existing Spark Connect application, the
first changes to examine are its **session import and session creation**.
Supported transformations can remain the same; the connector changes how their
plans reach Fabric.

For example, an application using an existing OSS Spark Connect server starts with:

```python
from pyspark.sql.connect.session import SparkSession
spark = SparkSession.builder.remote("sc://server:15002").getOrCreate()
```

With this connector, those two entry-point lines become:

```python
from fabric.spark.livy.connect import FabricSparkSession as SparkSession
spark = SparkSession(**fabric_options)
```

Here, `fabric_options` is a dictionary containing your workspace and lakehouse IDs,
authentication settings, and optionally a published Environment ID. It must already
be configured; the two lines do not replace that setup. The alias keeps the familiar
`SparkSession` name, and supported DataFrame logic below it can stay the same.
Close the session when finished, as shown with a `with` block later in this article.

| What stays familiar | What you configure for Fabric |
|---|---|
| DataFrame filters, joins, grouping, and expressions within the supported subset | A `FabricSparkSession` instead of a connection to a remote Spark Connect server |
| Python files, your editor, source control, and local application debugging | Authentication, workspace, lakehouse, and optionally a published Fabric Environment |
| Spark processing close to the data | A classic or high-concurrency Livy session on Fabric capacity |

These two entry-point changes are a starting point, not a guarantee of application
compatibility. Your APIs, table names, remote paths, and dependencies still need checking.
The useful distinction is **a new client experience, not another server tier**:
you install the connector and SDK locally rather than deploying and operating a
separate Spark Connect server.

## What “Spark Connect-like” means here

[Apache Spark Connect](https://spark.apache.org/docs/latest/spark-connect-overview.html)
separates the application from the Spark driver. The client describes the computation
as a *plan*: read these rows, apply this filter, compute this count. In native Spark
Connect, a remote Connect server receives the plan. **With this project, the Connect
client is real, but its immediate destination is a bridge on your own machine.**
You don't point it at a Fabric-hosted Spark Connect endpoint.

<figure class="centered-figure">
<a href="{{ '/assets/images/fabric-spark-livy-connect/query-path.svg' | relative_url }}"><img src="{{ '/assets/images/fabric-spark-livy-connect/query-path.svg' | relative_url }}" width="600" height="744" loading="lazy" alt="Four steps from familiar PySpark to Fabric execution: the OSS Spark Connect client builds a plan locally; the local bridge and SDK translate and submit supported plans; existing Fabric Livy APIs receive the statements; Fabric Spark processes lakehouse data. Bounded results return through Livy and the bridge."></a>
<figcaption>Figure 1. Keep the Spark programming experience; change how the work reaches Fabric. The Connect client and bridge run locally, while existing Fabric services run Spark. No separate Spark Connect server is needed.</figcaption>
</figure>

The connector starts and manages the authenticated local bridge. That bridge accepts
plans from the connector's compatible OSS PySpark Connect client, checks whether it can translate them,
and compiles supported plans into ordinary PySpark for a Fabric Livy session. By
default it talks to Livy through the **Microsoft Fabric Livy SDK**. There's no bridge to deploy in your
tenant. Your Fabric identity still needs permission to run the work and access the data.

The payoff is a shorter path from an idea to a testable application, **not a faster
Spark query engine**. A local breakpoint lets you inspect the returned count and
your application's branching logic. It doesn't pause Spark executors in Fabric.
If you want to manage statements and sessions directly instead, see the earlier
[Fabric Spark Livy API walkthrough]({% post_url 2026/2026-10-15-fabric-spark-livy-api %}).

## Run a first query without creating a table

Here is what the experience looks like once your client is configured. The
[GitHub getting-started guide](https://github.com/arshadali-dev/fabric-spark-livy-connect#get-started)
covers installation, authentication, and Fabric prerequisites; this example focuses
on the code you write.

Use generated IDs to stand in for order IDs, so no existing table is needed.
Here the rule is simply “IDs 3 and above are ready.”

```python
from fabric.spark.livy.connect import FabricSparkSession

with FabricSparkSession(
    workspace_id="<workspace-id>",
    lakehouse_id="<lakehouse-id>",
    authentication="azure-cli",
) as spark:
    orders = spark.range(1, 6)
    ready = orders.filter(orders.id >= 3)
    ready_count = ready.count()
    print(f"Orders ready: {ready_count}")
    
    spark.sql("SELECT 1 AS example_value").show()
```

The expected count is **3**: `range(1, 6)` includes 1 through 5, and the filter
keeps 3, 4, and 5. The DataFrame `count()` runs in Fabric; `print()` runs locally.
The SQL statement demonstrates the other familiar entry point and should display
one row containing `1`.

The `with` block manages the session lifecycle and requests cleanup of the owned
classic session when it exits. Even this read-only example uses **Fabric capacity**.

### From a connection check to familiar batch logic

Once connected, the transformation should look like Spark, not like a sequence
of HTTP requests. For example, suppose your lakehouse has a `dbo.fact_orders`
table with `status` and numeric `order_amount` columns. Inside the same `with`
block, this read-only query summarizes qualifying orders:

```python
from pyspark.sql.connect import functions as F

summary = (
    spark.table("dbo.fact_orders")
    .filter(F.col("order_amount") > 100)
    .groupBy("status")
    .agg(F.sum("order_amount").alias("total_amount"))
    .orderBy("status")
)
summary.show()
```

Use your actual table and columns; unlike the range example, this requires
existing data. The filter, aggregation, and sort run in Fabric. `show()` brings
back a preview. This is the kind of supported batch logic you can keep when
changing the application's connection setup.

## Decide what should cross the network

For the order count, `ready.count()` returns one integer. `len(ready.collect())`
would ask for every matching row just to count it locally. The two expressions
can answer the same business question, but only the second can fail because the
*result* is too large to bring home.

| What your application needs | What to do |
|---|---|
| An aggregate, join, or small preview | Filter, join, aggregate, or limit in Spark first. Use `collect()`, `toPandas()`, or `toArrow()` for the bounded result. |
| A list of available tables | Use `spark.catalog.listTables()` or SQL `SHOW TABLES`. Discovery runs through Spark, so even listing tables can start a session. |
| A lookup with a few local rows | Use `createDataFrame` with an explicit schema. Those rows travel **to** Fabric; paths passed to a remote file reader must be accessible **from** Fabric. |
| A durable batch output | Use a supported DataFrame writer or SQL write against a destination you can modify. Keep the write in Fabric instead of collecting the data and sending it back. |

The preview defaults distinguish **local input** (10,000 rows and 1,048,576
serialized Arrow bytes) from **typed results** (10,000 rows and 1,000,000 bytes).
Whichever limit you reach first matters. A few rows containing long strings can hit
the byte bound. A typed collection that exceeds its limit fails rather than silently
returning a partial dataset. Usually the right fix is to aggregate remotely or
write a large output to a table rather than collect it locally. Defaults may change
between releases; check the configuration guide below for your connector release.

**These are configurable per-session safeguards, not fixed Fabric service limits.**
Pass `max_local_rows` and `max_local_bytes` to `FabricSparkSession` to adjust local
input bounds, or `max_result_rows` and `max_result_bytes` for typed results. For
example, `max_result_rows=100_000` and `max_result_bytes=16 * 1024 * 1024` allow
larger bounded collections, subject to both caps. These settings do not change
the separate display limits or the size of tables Spark can process remotely.
Increase them deliberately with local memory and serialization overhead in mind;
the byte budget is not all usable as raw table data. See the
[configuration guide](https://github.com/arshadali-dev/fabric-spark-livy-connect/blob/main/docs/installation.md#adjusting-result-limits-and-execution-timeout)
for details.

## Choose who owns the session

Start with classic mode until you can name the wait you are trying to reduce.
Reusing yesterday's execution state and sharing today's compute are different things.
Think **“keep my workbench for the next run”** for classic warm reuse and
**“give each client a separate workbench in a shared workshop”** for high concurrency.
Here, REPL means the client's interactive execution context: its variables and
temporary views, not a separate Spark cluster.

| Your workflow | Option | What happens when the client closes |
|---|---|---|
| One script, one run | **Classic** (default) | The client requests deletion of its owned Livy session. This is the simplest baseline for correctness and cost. |
| Repeated local runs with compatible settings | **Classic with `livy_session_reuse=True`** | After a healthy close the connector can retain a session for a later process. An exclusive lease lets one matching client use it at a time. |
| Several compatible clients active together | **`high_concurrency=True`** | Each client owns a separate execution context (REPL). Closing releases its allocation, not the underlying shared Spark session. |

Warm reuse matches identity and configuration, including workspace, lakehouse,
Environment, and default schema. Retained sessions can keep consuming capacity.
Check Fabric monitoring when you finish. Reuse isn't recovery of an interrupted
operation; a failed or uncertain session isn't retained for reuse.

With high concurrency, an optional `session_tag` requests grouping; matching tags
do not guarantee that Fabric places two clients on the same compute. Clients may
work concurrently, but actions within one client are serialized. Do not combine
high concurrency with classic reuse. The [session guide](https://github.com/arshadali-dev/fabric-spark-livy-connect/blob/main/docs/sessions.md)
also explains how to check the session and REPL IDs instead of inferring sharing
from a fast start.

## Know when to use a different tool

This preview supports a subset of Spark, not every API your editor suggests.

- **A good fit:** Query, transform, and write batch data in Fabric from your local
  Python application using supported SQL and DataFrame operations.
- **Use another execution path:** For streaming, JDBC connections, or operations
  outside the supported subset, use a Fabric notebook or another tool that supports
  your workload.
- **Check before adopting:** Review the [supported APIs](https://github.com/arshadali-dev/fabric-spark-livy-connect/blob/main/docs/api-guide.md).
  For custom Python functions or ML operations, also check the
  [advanced workload requirements](https://github.com/arshadali-dev/fabric-spark-livy-connect/blob/main/docs/advanced-usage.md).

**If a connection drops during a write, check the destination before retrying.**
The write may have succeeded even though your application did not receive the
response; retrying an append could duplicate rows. Fabric permissions still
control what your application can read or change.

## Start a local project with one agent prompt

You can also ask a coding agent, such as **GitHub Copilot in VS Code agent mode**,
to prepare your client application. I included
[agent instructions](https://github.com/arshadali-dev/fabric-spark-livy-connect/blob/main/AGENTS.md)
and a [setup skill](https://github.com/arshadali-dev/fabric-spark-livy-connect/blob/main/.github/skills/setup-fabric-spark-client/SKILL.md)
so the agent can follow the project's workflow instead of guessing the installation
and configuration steps.

Open your intended application folder and give the agent this prompt:

```text
Set up a new client application using
https://github.com/arshadali-dev/fabric-spark-livy-connect.
Read its AGENTS.md and follow the setup-fabric-spark-client skill.
Preserve existing files, guide me through authentication, and
obtain approval before running a billable Fabric test.
```

The workflow prepares a minimal starter app, installs and checks both wheels from
the same pinned public commit, and verifies their checksums. It does not require
cloning or building the connector.

Append **either, both, or neither** of the following options to the base prompt.

**Optional: Create a local `.env` file**

```text
Create a local .env file in my application folder with these values:
FABRIC_WORKSPACE_ID=<workspace-id>
FABRIC_LAKEHOUSE_ID=<lakehouse-id>
FABRIC_ENVIRONMENT_ID=<environment-id>
Preserve any existing file and ask before changing it.
Keep .env out of version control. Do not include tokens or secrets.
```

Replace the placeholders before sending. The Environment ID is optional; leave
its value blank to use the target's default. The application must explicitly load
the `.env` file; the connector does not load it automatically.

**Optional: Include the example files**

```text
Copy the public repository's entire examples folder, including SQL
and companion files, into my application's examples folder.
Use the same pinned public commit as the wheels and retain the license.
Do not overwrite existing files or run examples without my approval.
Do not create a populated .env unless I also requested that option.
```

Copying examples does not run them; some write data or retain compute. See the
[agentic workflow guide](https://github.com/arshadali-dev/fabric-spark-livy-connect#agentic-workflow)
for the complete options and prerequisites.

**One prompt starts the workflow; it does not bypass sign-in, permissions, or your
approval.** The agent needs file, shell, and network access. The URL does not
automatically install a skill; if the agent cannot load it as a skill, it can read
the linked Markdown instructions. Local setup alone does not verify a Fabric
connection: a live test still needs authorized access and uses capacity.

## Final takeaway

Fabric Spark Livy Connect brings a **Spark Connect-like experience to local Python
development with Fabric**: familiar SQL and DataFrame APIs, your own editor and
application debugger, and Spark execution on Fabric capacity. Supported batch logic
can stay familiar without deploying a separate Spark Connect server.

The value is in the developer workflow, not a new query engine or full Spark
Connect compatibility. Underneath, the connector uses existing Fabric Livy services;
you choose fresh classic sessions, warm reuse, or high concurrency to fit how your
application works.

Start with one representative batch query from the
[project examples](https://github.com/arshadali-dev/fabric-spark-livy-connect/tree/main/examples),
or use the agent prompt above to prepare a local project. If this preview helps
your workflow, I'd welcome your feedback,
[issues](https://github.com/arshadali-dev/fabric-spark-livy-connect/issues), and
contributions. It remains a personal community project with best-effort maintenance,
not a Microsoft-supported connector.

For a slide-by-slide visual recap of the code, architecture, and session choices,
see the [project presentation](https://github.com/arshadali-dev/fabric-spark-livy-connect/blob/main/presentations/fabric-spark-livy-connect/Fabric-Spark-Livy-Connect.pdf).

> *Note: This blog post was written with assistance from AI*
