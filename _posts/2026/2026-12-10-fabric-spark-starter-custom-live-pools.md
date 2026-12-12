---
layout: post
title: "Fabric Spark Pools Explained: Choose the Right Compute, Understand the Wait"
date: 2026-12-10
last_modified_at: 2026-12-12T12:24:35-08:00
published: true
description: "Choose the right Fabric Spark pool, understand starter-pool misses, verify the session source, and balance startup latency, customization, and warm-cluster cost."
excerpt: "Choose the right Fabric Spark pool, understand starter-pool misses, verify the session source, and balance startup latency, customization, and warm-cluster cost."
author: Arshad Ali
categories: [Microsoft-Fabric]
tags: [microsoft-fabric, data-engineering, apache-spark, performance]
feature-img: assets/images/fabric-spark-pools/banner.png
feature-title: ""
---

# Fabric Spark Pools Explained: Choose the Right Compute, Understand the Wait
{: id="why-did-my-fabric-spark-session-take-minutes"}

You open a notebook, run a cell, and Spark is ready in seconds. Tomorrow, the same
notebook sits at **Starting session** for several minutes. Did the code change?
Did the capacity get smaller? Did something break?

Not necessarily. **The pool selected in your settings and the way Fabric acquires
compute for a particular run are related, but they are different decisions.**
A workspace configured for starter pools can still need an on-demand cluster.
A notebook can use prewarmed compute and still wait for libraries. Some customizations
instead require Fabric to provision a new cluster.

**For a first notebook, start with the starter pool** if its default Medium nodes meet
your needs and your workspace networking supports it. An occasional slow start is a
reason to check that run's [Session Details](#notebooks-start-with-session-details),
not by itself a reason to pay to keep a cluster warm.

## 1. Start with the mental model: configuration versus readiness

Before comparing pools, place them in the Fabric hierarchy:

| Concept | What it means for your work |
|---|---|
| **Capacity** | The shared compute budget assigned to workspaces. Its size, or SKU, affects limits. In the capacity model, **one capacity unit (CU) maps to two Spark vCores**. |
| **Workspace** | The container for notebooks, jobs, environments, and workspace-level Spark defaults. |
| **Environment** | A reusable workspace item that packages runtime, libraries, and compute settings. Publishing makes its configuration available to new sessions. |
| **Pool configuration** | The requested node sizes and scaling limits. Configuration alone reserves no running compute; a **custom live pool** adds scheduled, allocated, billable clusters. |
| **Cluster and nodes** | The machines that supply compute. A node is one machine; the driver coordinates work, and executors process data. |
| **Spark session** | The running context in which your notebook or job uses that compute. |

A **notebook** combines code cells and explanations. A **Spark job definition
(SJD)** configures a Spark application for batch execution. A **pipeline**
orchestrates activities, such as running notebooks.

People sometimes call a pool they configure a "customer pool." The Fabric product
term is **custom Spark pool**, shortened to **custom pool** here.

There are two decisions:

1. **What compute do I need?** The Microsoft-managed starter configuration, or
   custom node sizes and scaling settings?
2. **How will it become ready?** Use available prewarmed compute, provision it
   on demand, or keep compatible custom clusters warm on a schedule?

| Term | What it means |
|---|---|
| **Starter pool** | Microsoft-managed, best-effort prewarmed compute using Medium nodes |
| **On-demand startup** | Provisioning a cluster when needed; a startup path rather than a fourth pool type |
| **Custom pool** | Your workspace's compute configuration; normally provisioned on demand |
| **Custom live pool** | Scheduled prewarming for an existing custom pool, attached to a published environment |

Think of a starter pool as taking an available ready-to-go vehicle. A custom pool
specifies the vehicle you need. On-demand provisioning prepares it when you ask.
A custom live pool prepares vehicles for your planned working hours, with a cost
for keeping them ready.

<figure class="centered-figure" id="figure-1">
<a href="{{ '/assets/images/fabric-spark-pools/session-paths.svg' | relative_url }}"><img src="{{ '/assets/images/fabric-spark-pools/session-paths.svg' | relative_url }}" alt="The same notebook requests a new session with eligible starter settings on two days. On Monday, Fabric assigns an available warm cluster in seconds. On Tuesday, none is available, so Fabric provisions one on demand, typically taking minutes." width="520" height="465" loading="lazy"></a>
<figcaption>Figure 1. Two example runs, not two pool choices. Only warm-cluster availability changes. These waits are for compute; library setup can still add time in either run.</figcaption>
</figure>

## 2. Understand the options and the separate reuse lever

### Starter pools: the fast default
{: id="3-starter-pools-use-the-fast-default-but-understand-the-conditions"}

Starter pools hand your session compute that is already running. With eligible
default settings and available regional supply, compute can be ready in about
**5-10 seconds**. This makes them a good starting point for exploration,
development, and batch jobs that can accommodate occasional on-demand starts.

Even on a confirmed starter hit, libraries can add preparation time. Quick-mode
dependencies typically add **30 seconds to 5 minutes**; a Full-mode environment
snapshot typically adds **1-3 minutes**. Library preparation and a starter-pool
hit can occur in the same session.

#### Medium nodes, flexible cluster size
{: id="medium-nodes-do-not-mean-one-fixed-cluster-size"}

Starter pools use **Medium nodes: 8 Spark vCores and 64 GB of memory per node**.
Workspace admins can change **Autoscale** and **Dynamically allocate executors**
under **Workspace settings > Data Engineering/Science > Spark settings > Pool**.

- **Pool autoscale** changes the number of nodes within the configured range.
- **Dynamic executor allocation** lets the application request and release
  executors within available pool resources.
- **Live-pool scheduling** prepares clusters before sessions arrive.
- **On-demand billing for Spark** changes the resource and billing model,
  explained in the cost section.

For sizing, use the allowed range in your workspace and the
[full starter-pool SKU table](https://learn.microsoft.com/en-us/fabric/data-engineering/configure-starter-pools).

### Custom pools and on-demand startup: control the compute shape
{: id="4-on-demand-startup-and-custom-pools-control-without-a-standing-warm-fleet"}

A workspace admin creates a **custom pool** to select node family, node size,
autoscale range, and dynamic executor allocation. Use one for memory-heavy joins,
wide shuffles, or networking requirements that exclude starter pools.

Creating the configuration is free. Sessions normally acquire compute on demand:
plan for **2-5 minutes for provisioning**, plus applicable library preparation.
An existing usable session can avoid another startup through reuse.

Size against observed memory pressure, parallelism, and resource use. If a
long-running batch has plenty of deadline slack, a few minutes of startup may
be a sensible trade-off for avoiding allocated warm inventory.

The default session **inactivity timeout** is 20 minutes. This measures idle
time rather than maximum session lifetime; stop sessions when finished.

### Custom live pools: prepare custom compute before notebooks need it
{: id="5-custom-live-pools-prepare-custom-compute-before-notebooks-need-it"}

A custom live pool combines an **existing custom Spark pool**, a **published
environment**, and an **active schedule**. Fabric *hydrates* clusters: provisions
them, applies the environment, and makes them ready for notebook sessions.

Evaluate this for predictable, time-sensitive notebook demand, such as a morning
analytics team or the first notebook in an 8 AM reporting pipeline.

#### Schedule for readiness, then check availability
{: id="a-schedule-is-necessary-but-it-is-not-proof-of-readiness"}

A notebook receives a warm session when a **compatible hydrated cluster is
available**. Outside the schedule, during hydration, or when all warm clusters
are busy, it can use standard provisioning.

For an 8 AM notebook, Microsoft's
[configuration guidance](https://learn.microsoft.com/en-us/fabric/data-engineering/custom-live-pools-configure#understand-the-schedule-window)
recommends starting the schedule **60-90 minutes earlier** and confirming
**Available clusters > 0** before the run.

Size the pool for **simultaneous sessions**, rather than daily notebook count.
The maximum cluster count is the ceiling on hydrated clusters; cluster size
counts executor instances. Idle timeout and reactivation settings affect how
long clusters stay allocated and when they become ready again.

#### Choose library mode deliberately
{: id="library-mode-changes-what-ready-means"}

| Environment mode | Ordinary session | Hydrated custom live cluster |
|---|---|---|
| **Full** | A prebuilt snapshot deploys at startup, typically adding 1-3 minutes | The snapshot can already be present before the session arrives |
| **Quick** | Libraries install at session start or first code execution | Compute is warm; library installation still happens |

Use **Full mode for stable dependencies** and Quick mode for rapid dependency
iteration. Inline `%pip install` and notebook Resources-folder setup remain
per-session work in either case.

After an environment change, **republish and refresh hydrated clusters**, or
wait for the applicable scheduled hydration, to apply the updated environment.

#### Setup and support
{: id="setup-and-release-considerations"}

1. Have a workspace admin create the underlying custom pool.
2. In the Fabric environment, select **Compute** and choose that pool.
3. Enable **Live pool**; configure schedule, time zone, cluster count, size,
   idle timeout, and reactivation.
4. Save, **publish**, attach the environment to notebooks, and confirm hydration
   in Monitoring hub.

Custom live pools currently support **interactive, scheduled, and
pipeline-triggered notebooks** on **paid capacity**.

Workspace Members can configure live compute on an existing custom pool when an
admin enables **Customize compute configuration for items**. Creating the
underlying custom pool remains an admin task. See the
[feature-specific overview](https://learn.microsoft.com/en-us/fabric/data-engineering/custom-live-pools-overview#supported-workloads)
for current support.

### High concurrency: reduce repeated session starts
{: id="8-high-concurrency-reduce-how-often-you-need-a-new-session"}

High concurrency is a **separate reuse lever**, usable alongside your compute
choice. Compatible notebooks share one Spark application with separate execution
contexts, so their local variables stay separate while compute resources are shared.

Sharing requires a **single-user boundary**, the same workspace and default
lakehouse configuration, and matching compute settings and environment libraries.
For pipelines, enable **Workspace settings > Data Engineering/Science >
Spark settings > High concurrency > For pipeline running multiple notebooks**.
Use notebook activity **session tags** to group compatible activities.

The default sharing limit is five notebooks; `spark.highConcurrency.max` can
raise it to 50. Only the initiating item is billed separately for the shared
application; joiners' work consumes that application's resources. Monitor
contention as well as startup savings. See the
[overview](https://learn.microsoft.com/en-us/fabric/data-engineering/high-concurrency-overview)
and [pipeline guide](https://learn.microsoft.com/en-us/fabric/data-engineering/configure-high-concurrency-session-notebooks-in-pipelines).

## 3. Understand the cost before paying for readiness
{: id="9-cost-pay-for-useful-execution-or-pay-to-have-compute-ready"}

For ordinary **starter and custom pools**, Spark billing applies to active
session runtime. Unassigned starter inventory, custom cluster acquisition, and
Spark context initialization are outside that billed session runtime. An active
session left idle still holds resources.

For **custom live pools**, allocated warm clusters are billable even while
waiting for a notebook. Billing follows actual allocation: deallocation stops
that allocation cost, but also removes ready compute.

<div class="note-callout" markdown="1">
<div class="note-title">On-demand billing and on-demand startup answer different questions</div>

**On-demand startup** means provisioning a cluster when needed.
**[On-demand billing for Spark](https://learn.microsoft.com/en-us/fabric/data-engineering/autoscale-billing-for-spark-overview)**
is an opt-in, per-capacity billing model, formerly called Autoscale Billing for Spark.
Spark jobs use separately billed serverless resources instead of consuming
compute from the Fabric capacity.<br><br>
The capacity admin sets a maximum Spark CU limit. A limit of **128 CU** sets a
**total ceiling of 256 Spark vCores** across Spark workloads on that capacity
(two vCores per CU). It does not reserve 256 vCores for one notebook: the resources
a run can use depend on other active jobs and its pool and node limits. This model
does not use bursting or smoothing, or fall back to the Fabric capacity.<br><br>
Check the billing model before sizing a pool or estimating cost. Enabling this
model changes how resources are budgeted and billed; it does not prewarm a cluster.

</div>

For a simple **capacity-based allocation estimate**, assume:

- Two clusters, each with one Medium driver and four Medium executors.
- Five nodes at eight vCores each: **40 vCores per cluster**.
- Two Spark vCores per CU: **20 CU per cluster**.
- Both clusters remain allocated for nine hours:
  **2 x 20 x 9 = 360 CU-hours**.

**360 CU-hours is capacity consumed, not an additional Azure charge for this run.**
On purchased capacity, keeping those clusters allocated leaves less compute for other
workloads, even while the clusters are idle. To isolate the cost of readiness,
measure how much of the allocation was spent waiting for sessions. Use the
**Capacity Metrics app** for consumption and **Azure Cost Analysis** for actual charges.

The practical trade-off is simple: pay for readiness where the saved wait has
value. A narrow morning schedule may be more useful than keeping clusters warm
all day.

## 4. Compare and choose in one place
{: id="2-compare-the-options-before-changing-settings"}

| Consideration | Starter pool | Custom pool, on demand | Custom live pool |
|---|---|---|---|
| **Compute readiness** | About 5-10 seconds when eligible warm compute is available | Plan for 2-5 minutes to provision | About 5-10 seconds with a compatible hydrated cluster |
| **Compute choice** | Medium nodes; workspace/SKU limits | Supported node families, sizes, and scaling limits | Existing custom pool plus environment |
| **Library preparation** | Can add time on a starter hit; some customizations require on-demand compute instead | Adds time when dependencies need setup | Full snapshot can be ready; Quick libraries still install |
| **Who sets it up** | Available by default; workspace admin changes pool settings | Workspace admin creates the pool, subject to capacity permissions | Admin, or Member with delegated item-compute customization, on an existing custom pool |
| **Private Link / Managed VNet** | Unsupported | On-demand path for the workspace's isolated compute | Validate support for your workspace's networking configuration |
| **When warm compute is unavailable** | Uses on-demand provisioning | On-demand is the normal path | Uses standard provisioning |
| **Workloads** | Notebooks and SJDs | Notebooks and SJDs | Notebooks only: interactive, scheduled, pipeline-triggered |
| **When compute counts toward usage** | While the session is active | While the session is active | While warm clusters are allocated, including idle time |
| **Best fit** | Default exploration and flexible-start jobs | Compute control or required isolation | Predictable, time-sensitive notebook demand |
{: .system-design-table }

<div class="note-callout" markdown="1">
<div class="note-title">Set startup expectations once</div>

These are documented planning ranges, rather than measurements from this
article or startup SLAs. Library preparation adds roughly **30 seconds-5 minutes
in Quick mode** or **1-3 minutes in Full mode** on ordinary sessions.
Warm allocation speeds up compute acquisition; the first useful result also
depends on preparation and code execution.<br><br>
</div>

### Choose the compute first, then address the wait
{: id="a-quick-decision-ladder"}

Start with a **starter pool** when Medium nodes and workspace networking fit. Choose
a **custom pool** for different sizing or required network isolation, and allow time
for on-demand startup. If startup matters to your workload, ask *which* wait matters:

- **Is the first notebook slow at a predictable time?** If the wait is for compute
  or a Full-mode snapshot, evaluate a **custom live pool**. Weigh the time saved
  against the capacity consumed by keeping a compatible cluster ready.
- **Does each subsequent notebook start a new session?** Check whether the notebooks
  run as the same user with compatible settings. If so, **high concurrency** can let
  them share the session the first notebook already started.

You can use both: a live pool can shorten the first start, and session sharing can
avoid later starts.

### Match the choice to the workload
{: id="10-choose-by-workload-then-validate-with-evidence"}

| Workload | Start here | Validate |
|---|---|---|
| Ad hoc exploration | Starter pool | Dependency time and tolerance for occasional on-demand starts |
| Memory-heavy transforms | Custom pool | Memory pressure, utilization, and end-to-end job time |
| Nightly SJD | Starter or custom, based on sizing | Queue time and deadline slack |
| Predictable morning notebooks | Custom live pool, stable Full-mode environment | Available clusters, simultaneous demand, and allocation cost |
| Pipeline of compatible notebooks | High concurrency on suitable compute | Actual sharing, identity/settings compatibility, and contention |
| Private-networked workspace | Custom/on-demand baseline | Exact topology and data access; validate live-pool support separately |

For an SJD, choose compute around its batch deadline and resource needs. Changing
it into a notebook deserves a wider operational assessment than startup time alone.

### A practical adoption checklist

- Name the goal: faster first result, fewer starts, different sizing, or scheduled readiness.
- Record the effective pool, environment, networking, billing model, and reuse settings.
- Sample representative runs at normal and peak times; compare typical and slower-tail latency.
- Separate admission, preparation, and execution where diagnostics expose them.
- Confirm starter hits from source evidence, keeping an **unconfirmed** category where needed.
- For live pools, test outside the window, after updates, and while warm clusters are busy.
- Compare startup savings with allocated warm time; tune schedule, cluster count, and idle timeout.

## 5. Why a session misses the starter-pool fast path
{: id="6-why-a-session-misses-the-starter-pool-fast-path"}

- **Queued or rejected before a session started?** Check admission: did the run
  have enough available compute under your capacity's billing model?
- **The session started, but you waited?** Open that notebook run's
  [Session Details](#notebooks-start-with-session-details). Read the source, then
  the delay reason and timing. Use the [configuration checks](#6-check-which-configuration-your-notebook-actually-uses)
  to explain the result; today's workspace default cannot establish what served yesterday's run.

### Where the waiting actually happens

Think of a new run as:

**Admission → compute acquisition → environment preparation → code execution
→ first useful result**

Admission means Fabric accepts the workload within its resource limits.
Starter/live pools target acquisition; library mode targets preparation; node
sizing mainly targets execution. These conceptual stages help choose the right
lever even when the product reports combined timings.

| Condition | What changes | Suggested action |
|---|---|---|
| Non-Medium nodes or item-level custom compute | Standard starter compute cannot serve that shape | Keep required sizing; optimize reuse or evaluate notebook live pools |
| Libraries or custom Spark properties | Preparation adds work; some settings prevent warm reuse | Inspect the reported source and delay reason |
| Tenant Private Link or Managed VNet | Isolated compute provisions on demand | Plan for provisioning; preserve required security |
| Regional warm supply is exhausted | An eligible starter request uses on-demand provisioning | Track recurrence; assess live pools if predictable notebook latency matters |
| Available resources are fully used | Admission waits or rejects work | Review demand and resource limits before changing pool choice |

Under the **capacity-based model**, queue-enabled pipeline, scheduled, and SJD
runs can wait for resources; interactive notebooks and notebook public API
requests are outside that queue. A throttled capacity can reject new Spark jobs.
Under **On-demand billing for Spark**, the configured Spark CU ceiling governs
admission; the billing overview describes interactive throttling and background
queueing. Use the rules for the model your capacity admin enabled.

See [capacity concurrency and queueing](https://learn.microsoft.com/en-us/fabric/data-engineering/spark-job-concurrency-and-queueing)
and the [on-demand billing overview](https://learn.microsoft.com/en-us/fabric/data-engineering/autoscale-billing-for-spark-overview#job-concurrency-and-queuing-behavior).

## 6. Check which configuration your notebook actually uses

Before changing pools, trace the notebook's effective configuration:

1. Check its **Environment** selector: **Workspace default** or a named environment?
2. For **Workspace default**, open **Workspace settings > Data Engineering/Science >
   Spark settings > Environment**. With **Set default environment** off, workspace
   Spark settings apply; with it on, inspect the selected environment.
3. Inspect the attached environment's published runtime, libraries, and **Compute** settings.
4. Check **Spark settings > Pool > Customize compute configuration for items**.
   When disabled, items use the workspace default pool instead of environment
   compute overrides; the environment can still supply libraries.
5. After publishing or switching environments, **start a new session** to test.
   An existing session keeps the compute it already acquired.

For a cross-workspace environment, the current workspace's pool/compute settings
apply instead of the source environment's compute configuration. Capacity and
network compatibility also apply. See
[environment attachment](https://learn.microsoft.com/en-us/fabric/data-engineering/create-and-use-environment)
and [compute management](https://learn.microsoft.com/en-us/fabric/data-engineering/environment-manage-compute).

The same reporting notebook can therefore start differently after an environment
change, even when its application code stays identical.

## 7. Check whether the starter pool was actually hit
{: id="7-how-to-check-whether-the-starter-pool-was-actually-hit"}

A **starter-pool hit** means the session used prewarmed starter compute.
**Check source, not just the stopwatch.** Timing reveals a symptom; the reported
source identifies the acquisition path.

### Notebooks: start with Session Details

1. Open the notebook's **session status or monitoring pane**.
2. Select **Session Details** for the active or recent session.
3. Read **session source**, **delay reason**, library publishing mode, and the
   time breakdown exposed by
   [Session start insights](https://learn.microsoft.com/en-us/fabric/data-engineering/session-start-insights).

<figure class="centered-figure">
<a href="{{ '/assets/images/fabric-spark-pools/session-details-guide.svg' | relative_url }}"><img src="{{ '/assets/images/fabric-spark-pools/session-details-guide.svg' | relative_url }}" alt="Session Details reading guide: first check session source to identify starter or on-demand compute, then delay reason and library mode to explain preparation, then time breakdown to choose what to optimize. This is a reading guide rather than a product screenshot." width="600" height="490" loading="lazy"></a>
<figcaption>Figure 2. Read source, reason, then timing. This is an illustrated reading guide, not a product screenshot or measured run. Select the image to enlarge it.</figcaption>
</figure>

| Evidence | Interpretation | Next action |
|---|---|---|
| Source reports **starter pool** | A starter hit, including cases with preparation time | Inspect libraries/configuration if the start felt slow |
| Source reports **on demand**, with custom compute or networking reason | The request needed another compute path | Keep the requirement if needed; plan around its startup cost |
| Source reports **on demand**, with regional-demand reason | Warm supply was unavailable | Track recurrence |
| Full-mode snapshot deployment dominates | Environment delivery is the bottleneck | Evaluate a hydrated live pool for stable notebook demand |
| Quick-mode installation dominates | Dependency installation is on the critical path | Evaluate Full mode for stable dependencies |

Inline installations and Resources-folder work happen in the active session,
outside environment-related delay reasons. Include them when measuring first result.

For live pools, open **Monitoring hub > environment > ... > View details >
Live pool status**. Check **Available clusters**, **Busy clusters**, hydration,
and the next schedule. Capture status near submission to investigate intermittent
misses; the current count describes current readiness.

### One reporting notebook, three different waits

| Illustrative observation | Diagnosis | Useful response |
|---|---|---|
| Source is starter; snapshot deployment dominates | Compute was warm, environment preparation took time | Assess whether a Full-mode live pool is worth the allocation |
| Source is on demand; networking is the reason | Required isolation excluded the starter path | Keep security requirements; plan provisioning or validate live-pool support |
| Scheduled run queues; interactive request is rejected for capacity | Admission is the bottleneck | Review concurrent demand and resource limits |

Investigate **admission first, then source and preparation, then execution**.
A confirmed starter hit with a slow query calls for different action from
on-demand acquisition followed by a fast query.

### Spark job definitions and Livy: use run snapshots and logs
{: id="spark-job-definitions-and-livy-distinguish-configuration-from-proof"}

The documented Session Details source workflow is notebook-specific. For an
SJD or Livy batch, use the application's **Item snapshots** to inspect settings
at submission, then check **Livy**, **Prelaunch**, and **Driver** logs and queue
duration. Capture the run ID, timestamps, pool/environment configuration, and
relevant diagnostics for comparison or a support investigation.

Where run diagnostics lack explicit source evidence, keep the source
**unconfirmed** and track end-to-end latency and queueing meanwhile. A useful
performance baseline is still possible without classifying every run as a
starter hit or miss.

## Final takeaway

**Starter pools optimize the default. Custom pools specify the compute.
On-demand startup prepares it when needed. Custom live pools prepare it ahead
of predictable notebook demand. High concurrency reduces repeated starts.**

Start with starter pools, change compute for a clear requirement, and pay for
warm readiness when it has measurable value. When a notebook starts slowly,
check **Session Details** before changing size: the useful fix depends on
whether the wait came from admission, provisioning, libraries, or execution.

## Further reading

- [Apache Spark compute in Fabric](https://learn.microsoft.com/en-us/fabric/data-engineering/spark-compute) - startup paths, library preparation, and custom sizing.
- [Configure starter pools](https://learn.microsoft.com/en-us/fabric/data-engineering/configure-starter-pools) - admin controls and the full SKU table.
- [Custom live pools overview](https://learn.microsoft.com/en-us/fabric/data-engineering/custom-live-pools-overview) and [configuration guide](https://learn.microsoft.com/en-us/fabric/data-engineering/custom-live-pools-configure) - workload support, hydration, schedules, and permissions.
- [On-demand billing for Spark](https://learn.microsoft.com/en-us/fabric/data-engineering/autoscale-billing-for-spark-overview) - separate serverless billing, CU ceilings, and admission behavior.
- [Spark billing and utilization](https://learn.microsoft.com/en-us/fabric/data-engineering/billing-capacity-management-for-spark) - active-session billing and usage reporting.
- [Session start insights](https://learn.microsoft.com/en-us/fabric/data-engineering/session-start-insights) and [application monitoring](https://learn.microsoft.com/en-us/fabric/data-engineering/spark-detail-monitoring) - notebook source evidence, delay reasons, snapshots, and logs.

> *Note: This blog post was written with assistance from AI*
