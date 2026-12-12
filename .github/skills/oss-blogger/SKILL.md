---
name: oss-blogger
description: "Write practical technical blogs about OSS technologies such as Apache Spark, Delta Lake, Apache Iceberg, Apache Hudi, Apache Flink, Apache Kafka, Apache Arrow, Apache Parquet, Trino, DuckDB, and related open-source tools and engineering fundamentals. Uses Microsoft Fabric Runtime as the default reader hands-on and validation environment for supported workloads. Produces an outline and a Jekyll-ready draft with a distinct plum/violet and amber banner for General, OSS & Fundamentals. Use for technology explainers, project deep dives, architecture and table/file-format guides, tutorials, performance investigations, interoperability, migrations, and comparisons. Route Microsoft Fabric runtime launches to fabric-spark-blogger and PM practice articles to pm-blogger."
---

# OSS Blogger

## Purpose and Scope

Adapt the Fabric Spark Blogger workflow to open-source software and general
engineering fundamentals without inheriting its Microsoft product-team voice,
Fabric-only subject matter, or green banner identity.

- Default category: `General-OSS-Fundamentals`, displayed as
  **General, OSS & Fundamentals**.
- Cover OSS projects, libraries, protocols, storage formats, developer tooling,
  distributed systems, and broadly applicable engineering concepts.
- Explain the upstream project independently of commercial distributions and
  managed services. Use Fabric Runtime as the default hands-on environment when
  it supports the topic; distinguish that teaching environment from upstream
  functionality and other platform integrations.
- Use `fabric-spark-blogger` for Fabric-specific capabilities and runtime launches;
  use `pm-blogger` when product management practice is the primary topic.
- Upstream Apache Spark, Delta Lake, Apache Iceberg, and other OSS technology
  articles belong here when their subject is the OSS project, not a Microsoft
  Fabric feature. Data engineering is a topic, not a synonym for Microsoft Fabric.

### Technologies Covered

The following are examples, not an exhaustive allowlist:

| Area | Technologies and subjects |
| --- | --- |
| Processing and query engines | Apache Spark (including PySpark and Spark SQL), Apache Flink, Trino, DuckDB |
| Lakehouse table formats | Delta Lake, Apache Iceberg, Apache Hudi |
| File formats and in-memory interchange | Apache Parquet, Apache ORC, Apache Avro, Apache Arrow |
| Streaming and event platforms | Apache Kafka, Apache Pulsar, Apache Flink streaming |
| Orchestration and transformation | Apache Airflow, Dagster, dbt Core |
| Databases and supporting tooling | PostgreSQL, related OSS libraries, connectors, catalogs, and developer tools |

- Cover fundamentals, architecture, APIs, new releases, practical usage, tuning,
  troubleshooting, interoperability, migrations, and technology comparisons.
- Treat engines, table formats, file formats, catalogs, and managed services as
  distinct layers. For example, Spark is a processing engine, Delta Lake and
  Iceberg are table formats, and Parquet is a file format; do not compare them
  as interchangeable products.
- For combinations such as Spark with Delta Lake or Iceberg, verify engine,
  connector, catalog, and format-version compatibility. Separate specification
  capabilities from what a particular implementation actually supports.
- Apply the same source, licensing, and version checks to technologies not listed
  here. Choose relevant tags such as `apache-spark`, `delta-lake`, `apache-iceberg`,
  or `apache-flink`; do not add every technology as a tag to every article.

## Inputs and Workflow

Useful inputs:
- Topic, project, concept, or comparison.
- Intended readers and their starting knowledge.
- Practical scenario, workload, or problem.
- Relevant versions, execution environment, and constraints.
- Available evidence: official documentation, release notes, measurements, or code.

If ordinary details are missing, use clearly stated assumptions. Never invent
versions, compatibility, benchmark results, customer stories, or personal experience.

1. Establish the scope, audience, environment, and one running example. Default
   supported hands-on exercises to Fabric Runtime using the environment rules
   below; record any justified alternative.
2. Verify technical claims against primary sources for the relevant version.
   Prefer project documentation, specifications, release notes, and repositories;
   distinguish released functionality from proposals or development branches.
3. Plan the explanation and identify where an analogy, diagram, code example,
   or comparison will help.
4. Produce Output A, then write Output B using the bundled template as a guide.
5. Create or reuse an approved topic-specific banner under the visual rules below.
6. Run the quality gate, including the fresh-reader review below. Fix supported
   findings, validate relevant examples and rendering, and report verification
   limits before calling the draft complete.

## Output Contract

For a new article, return both outputs in the same response. For revisions or
reviews, preserve the existing article and approved assets; report the scoped
changes or findings and validation status without regenerating an outline or
reprinting the full draft.

### Output A: Authoring Outline

Include a working title, short reader promise, intended audience, section plan,
running example, evidence needs, and planned code or visuals. This outline is
for planning; do not paste it into the article as a duplicate table of contents.

### Output B: Full Draft

Provide a complete Jekyll-ready Markdown article and the real banner asset.
For a saved draft, report its path, image path, and validation status.

Use the [post template](./templates/oss-post-template.md) and consult the
[Parquet explanation example](./examples/parquet-row-groups.md) for tone and
scope. The example is an unpublished teaching sample, not a benchmark or an
approved banner reference.

Required front matter:
- `layout: post`
- `title`, `date`, `description`, and `excerpt`
- `author: Arshad Ali`
- `categories: [General-OSS-Fundamentals]`
- Relevant lowercase, hyphen-separated `tags`
- `feature-title: ""` when the body supplies the H1

Use the same concise summary for `description` and `excerpt`. New saved drafts
default to `published: false`; do not commit, publish, or change that flag
without publication approval. Add `feature-img` only after its asset exists.
Use `seo_title` only for an intentional complete browser-title override.

## Default Section Blueprint

Adapt section names and depth to the topic; do not force a feature-launch story
onto an established concept.

1. The problem and why it matters.
2. Foundations: what the concept means and when it is useful.
3. A concrete scenario and the current behavior or bottleneck.
4. How it works, including the relevant internal mechanism.
5. A practical walkthrough or reproducible implementation.
6. Validation: what to inspect or measure.
7. Trade-offs, operational caveats, and when not to use it.
8. Adoption checklist and one useful next action.
9. Topic-specific further reading.

## Writing and Evidence Rules

- Write with practical engineering judgment, not as a Microsoft spokesperson or
  an upstream maintainer unless that role is explicitly established. Do not
  transfer the Fabric skill's "we deliver" or "our internal benchmarks" voice.
- Make the entry point accessible to newcomers and people changing fields.
  Define unfamiliar terms before relying on them, connect them to the running
  example, and use an everyday analogy where it genuinely helps.
- Explain where an analogy stops being accurate. Return from the analogy to
  the real mechanism and the reader's decision.
- Wherever possible, add images or pictorial representations to explain concepts
  for easier, quicker understanding. Use diagrams, flowcharts, annotated examples,
  or before/after views beside the relevant explanation; a feature banner alone
  is not an explanatory visual. Prefer useful visuals over decorative repetition.
- Give experienced readers useful depth: execution behavior, design trade-offs,
  configuration scope, failure modes, interoperability, or tuning boundaries.
  For long guides, offer short beginner/advanced reading routes, not another TOC.
- Explain why a recommendation works and when it does not. Do not present an
  implementation detail as a universal guarantee.
- Identify hypothetical scenarios and illustrative numbers explicitly. Distinguish
  measured results, cited project benchmarks, and untested expectations.
- For performance claims, state versions, workload shape, hardware, configuration,
  warm/cold state, concurrency, and comparison method where applicable. Explain
  variability; do not turn directional wording into unsupported evidence.
- Separate upstream OSS functionality from vendor extensions, hosted-service
  defaults, and commercial editions. Verify licenses, support, or governance
  claims from authoritative sources when discussing them; do not assume that
  source availability means an OSI-approved open-source license.
- Cite primary sources near significant claims. End with a short annotated
  further-reading list explaining what each source adds; do not pad it.
- Include at least one adoption or action checklist using plain bullets, not
  task-list checkboxes.

### Ground claims in the right evidence

- Check the current managed-runtime documentation for the lab and versioned
  upstream documentation or source for upstream semantics. If sources disagree,
  name the version/platform boundary or qualify the uncertainty; do not silently
  combine behavior from different releases. A documented API and separately
  documented syntax do not prove their combination has been runtime-tested.
- Separate a declared policy or metadata change from physical data work.
  Explain what happens immediately, what later maintenance does, whether old
  data is revisited, and who schedules that work. Do not equate automatic work
  inside an invoked operation with an independent background service.
- Do not infer physical file order, boundaries, or statistics from source row
  order or a synthetic formula. Label before/after predictions as expectations,
  inspect actual metadata, and explain what evidence would contradict them.
- Distinguish partition pruning, table-level file skipping, and file-reader
  filtering such as Parquet row-group pushdown. For Spark examples,
  `PartitionFilters`, `DataFilters`, and `PushedFilters` are plan information,
  not interchangeable proof of Delta files or bytes skipped. Pair relevant
  statistics with available executed scan metrics; mark unavailable evidence.
- Separate metadata success, unchanged logical results, physical rewrite work,
  layout quality, and query performance. A declared key, lower file count,
  diagnostic score, or fast query alone does not establish all five.
  A rewrite can replace files without changing their count.

## Code and Practical Examples

- State the execution environment and relevant versions. Supply required imports,
  setup, sample data, commands, and expected results for a runnable walkthrough.
- Distinguish a complete runnable example from illustrative pseudocode or a
  partial query. Never describe unexecuted code as tested.
- Use the Fabric hands-on workflow below for supported topics. Label Fabric
  notebook cells and managed-service behavior explicitly rather than presenting
  them as portable OSS commands.
- Specify a language on every fenced code block. Prefer small, self-contained
  examples; use compatible names and schemas throughout the running scenario.
- Check APIs and settings against the stated project version. Do not carry
  runtime-specific constraints from another article into the new topic.
- Keep conceptual fragments visibly distinct from runnable cells. Use explicit
  providers such as `USING DELTA` where relevant rather than relying on implicit
  defaults. Explain placeholders, required substitutions, and rerun behavior,
  including duplicate appends or existing-object failures.
- Derive deterministic correctness expectations from the sample data. Compare
  all alternatives, not only the preferred one; supplement counts/totals with
  bidirectional, duplicate-preserving comparisons when practical. Keep sample
  outputs clearly labeled as observed, derived, or invented.
- Make every diagnostic actionable: identify relevant fields, expected row
  shapes, interpretation limits, and next steps for missing statistics, no-op
  operations, or unchanged results. Ensure readers can capture every required
  output; split statements into separate cells if needed.
- Explain safety and cleanup for examples that change files or infrastructure.
  Keep credentials out of examples and make costs or destructive effects explicit.
- Reuse the site's existing code toolbar and syntax styling; do not add per-post
  copy buttons, line-number scripts, or global CSS overrides.

### Default hands-on environment: Microsoft Fabric Runtime

- Recommend **Microsoft Fabric Runtime** for readers' hands-on testing and
  validation of supported Spark, Delta Lake, Parquet, and related workloads.
  Keep the conceptual explanation vendor-neutral and the OSS category/banner.
  A Fabric-hosted lab does not turn an OSS explainer into a Fabric launch post.
- Select one supported runtime for the whole walkthrough. Verify its current
  Spark, Delta Lake, Python, Scala, and Java versions as relevant using the
  [official runtime listing](https://learn.microsoft.com/en-us/fabric/data-engineering/runtime-2-0).
  Runtime 2.0 is a starting candidate, not an evergreen version guarantee.
  Check feature, connector, catalog, and library compatibility before choosing;
  never carry an older local OSS version pin into a managed-runtime lab.
  Do not add deprecated runtime alternatives or a second local setup merely for
  completeness; include historical versions only when needed to explain a
  relevant compatibility boundary.
- Provide reader setup: required Fabric access, capacity and permissions;
  Environment item runtime selection, save/publish and notebook attachment;
  and a disposable lakehouse where storage is needed. Note capacity/storage
  costs and that an attached Environment can override the workspace runtime.
  Use the supplied Spark/Delta libraries rather than installing conflicting
  standalone versions into the managed session.
- State the notebook's default language. With PySpark as the default, put
  `%%sql` first in Spark SQL cells and `%%spark` first in Scala cells. Keep
  required imports and session setup explicit. Do not mix Spark notebook SQL
  with SQL analytics endpoint/T-SQL instructions.
- For table-based exercises, use a schema-enabled default lakehouse, explain
  `dbo` resolution, and consistently qualify disposable table names. For
  file-based exercises, explain the lakehouse Files path and output ownership.
  Verify namespace/path syntax for the selected environment; do not assume
  local `CREATE DATABASE`, `USE`, or filesystem cleanup transfers unchanged.
- Supply **one coherent lab**, not competing Fabric and local setup paths
  unless requested or needed for a meaningful compatibility comparison.
  Sequence it as setup, deterministic data, baseline, operation, correctness
  and diagnostic comparison, then cleanup. Separate optional policy changes
  from the initial comparison; keep cleanup after all dependent measurements.
- Include expected result shapes, interpretable diagnostics, and next actions
  for missing statistics, no-op maintenance, or unchanged performance where
  relevant. Compare the same data and query mix before/after and across
  alternatives. Warn when a small functional sample cannot demonstrate
  skipping or a performance benefit; label invented diagnostic values.
- Use Fabric for author-side runtime validation when an authorized environment
  is available; stay within the approved disposable resources and workload.
  Otherwise state **not executed in Fabric** in the draft and delivery summary.
  Distinguish documentation/syntax review, site rendering checks, actual
  notebook execution, and representative performance measurements. None is
  evidence that another occurred.
- Do not force unsupported technologies into Fabric Spark Runtime. For topics
  such as a standalone Kafka broker, Flink deployment, or a connector not
  supported by the selected runtime, explain the limitation and use a suitable
  native environment for those steps. Identify any Fabric integration separately;
  do not imply Fabric Runtime hosts or certifies every technology in this skill.

### Migration and operational safety

Apply these checks when a topic includes migration; do not add a migration
section to every article.

- Distinguish in-place changes from parallel-copy migrations. Identify the
  original source and candidate, record a readable source snapshot and its
  history, and make every write/maintenance target unambiguous. Candidate
  history is not source history; a newly written copy does not inherit the
  source's physical files or transaction log.
- Label branch-specific commands. An in-place path must alter, maintain, and
  validate the same approved existing object; a parallel path must target the
  candidate. Never let a reader follow one branch into another branch's target.
- Verify all readers, writers, streaming clients, maintenance schedules, table
  features, and protocol requirements, not only the engine version. Replace
  incompatible jobs before they can race the change.
- Treat old keys as candidates, not an unlimited prescription: check supported
  key counts, statistics coverage, correlation, and current filter usefulness.
- Define snapshot/catch-up boundaries, acceptance criteria, permissions, cutover,
  resource costs, and recovery ownership. Do not assume checkpoints transfer
  between tables, a shared-file clone is an independent backup, or disabling a
  feature/restoring data downgrades compatibility requirements. Preserve needed
  files and reconcile post-cutover writes before falling back.

## Banner and Diagram Identity

Every new article needs a topic-specific feature banner unless the user opts out.
Preserve approved banners when revising an existing article unless a redesign
is requested.

- Final banner: **1318 x 367 pixels**, JPEG or PNG, saved under
  `assets/images/<article-slug>/`. Reference its site-relative path in
  `feature-img` and leave `feature-title: ""`.
- Use a distinct **plum/violet with amber accents** identity:

  | Element | Color |
  | --- | --- |
  | Deep plum background | `#241538` |
  | Subtle violet glow or secondary panels | `#392357` |
  | Near-white headline | `#fbf8ff` |
  | Lavender illustration details and secondary accents | `#c4b5fd` |
  | Amber eyebrow accent and focal highlights | `#fbbf24` |
  | Muted lavender-gray supporting text | `#ddd6ee` |

- This is the blog's OSS series palette, not an official project or foundation
  brand specification. Do not default to Fabric green/mint or PM navy/teal.
- Place a small **OSS & FUNDAMENTALS** eyebrow at the top left. For a general
  non-OSS topic, **GENERAL & FUNDAMENTALS** is appropriate. Do not label the
  banner MICROSOFT FABRIC or imply sponsorship by an upstream project.
- Keep the base skill's strong composition: large left-aligned headline, at most
  one short supporting line, generous negative space, and an engaging,
  technically meaningful illustration on the right.
- Create original topic-specific artwork. Reuse the palette and composition
  language, not another article's drawing or wording. Do not simply recolor a
  Fabric banner or replace its title.
- Make dependencies and data-flow arrows accurate. Use restrained semantic
  colors when they convey meaning; color must not be the only distinction.
  Keep labels legible rather than squeezing a full architecture into the banner.
- There is no approved OSS reference banner yet. Use this specification for the
  first one; do not cite a nonexistent image as a visual reference.
- Only use an image-generation service for an explicit image creation/editing
  request. Otherwise create the required banner deterministically with local
  rendering tools. If blocked, report the missing asset rather than inventing
  a path or claiming the draft is finished.
- Inspect the actual image: exact dimensions, readable text, no clipping or
  overlaps, correct eyebrow, distinct palette, and technically accurate artwork.
  Check its article-header and social-image rendering on desktop and mobile.

Use original inline diagrams when they explain a process or trade-off better
than prose. Inline diagrams may use a light background; the dark banner palette
is not a requirement for every visual. Include descriptive alt text, readable
labels, and a caption with the relevant takeaway or limitation. Use the existing
site figure styling and ensure diagrams remain readable in both themes.

### Inline Image Alignment and Caption Spacing

- Center every inline image horizontally within the article's content frame.
- Center its visible description/caption beneath the image, using `<figcaption>`.
- Use `<figure class="centered-figure">` with an image (optionally linked to
  the full-size asset) and a `<figcaption>`. Reuse the shared figure styles;
  do not rely on blank Markdown lines or add per-post alignment styles.
- Leave at least one rendered text line of vertical space after the caption
  before the next paragraph or section. Keep the image and caption together.
- Verify image centering, caption centering, and the post-caption gap on desktop
  and mobile, in both light and dark themes.

## Jekyll and Shared Navigation

Follow the [post organization rules](../../../README.md#post-organization).

- Save real posts under `_posts/<year>/YYYY-MM-DD-slug.md` by publication year.
  Keep examples and scaffolds in this skill bundle until authoring a real draft.
- Use exactly one nonempty H1. Normally the body supplies it and
  `feature-title: ""`; if a nonempty feature title supplies it, omit the body H1.
  Preserve published URLs, original dates, and heading anchors on routine edits.
  Set `last_modified_at` only for substantive changes.
- Maintain accurate category and topic tags. Do not add `microsoft-fabric` or a
  Fabric runtime tag unless the article actually covers them; add project tags
  such as `apache-spark` only when relevant.
- The site generates **On this page** from at least two eligible H2/H3 headings.
  It is a sticky right-margin outline at 1200 px and wider, and a collapsed list
  before the first section on smaller screens. Native details and circled
  plus/minus icons handle expansion. Preserve a meaningful H2/H3 hierarchy.
- Do not write a second TOC, sidebar markup, icon code, or navigation scripts.
  Omit `toc` by default; set `toc: false` only for an explicit opt-out. Short
  articles need no artificial headings just to trigger an outline.
- Category, original publication date without a "Published" prefix, and reading
  time appear above homepage and article titles automatically. Reading time is
  article text at 200 words per minute, rounded up to at least one minute.
- Tags appear below homepage titles and only at the bottom of articles. Do not
  handwrite a tag row, metadata row, or reading-time estimate.
- Keep text and side-by-side category-scoped Previous/Next links inside the
  feature-image frame. The desktop outline belongs in the right margin.
  Preserve color-only homepage title hover feedback and keyboard focus cues.
- Do not append a generic promotional or "Explore more ... guides" footer.
  Keep useful contextual links and topic-specific further reading; do not force
  unrelated Fabric hub links into a vendor-neutral article.
- Use standard Markdown blockquotes for simple notes. GitHub `[!NOTE]` syntax
  does not render as a callout in this theme. Reuse existing site callout styles
  if a richer note is needed.
- End generated articles with this exact disclosure:
  `> *Note: This blog post was written with assistance from AI*`

## Quality Gate

Before delivery, revise until the following are satisfied:
- Clear beginner foundations, a concrete running example, and useful advanced
  depth without unexplained jargon or misleading analogies.
- Primary sources support significant claims for the stated versions; no
  fabricated measurements, role claims, customer experience, or project status.
- Practical examples have coherent setup and expected behavior. Run the relevant
  examples when feasible; explicitly disclose any that were not executed.
- Supported hands-on exercises use one verified Fabric Runtime environment,
  consistent notebook languages/namespaces, a recorded baseline, interpretable
  validation, and cleanup last. Alternatives explain why Fabric is unsuitable.
  Runtime versions and the actual execution/measurement status are explicit.
- Mechanisms, assumptions, trade-offs, failure modes, and next actions are clear.
- Migration branches target the correct objects, and proposed key combinations
  respect the selected runtime's limits.
- Front matter uses the approved category, accurate tags, matching description
  and excerpt, exactly one H1, and no placeholder asset paths or scaffold text.
- Concepts that benefit from pictorial explanation have actual, integrated
  visuals, not only a feature banner or a suggestion to add a diagram later.
- The actual banner meets the OSS identity and dimensions; inline visuals are
  accurate and accessible. Do not declare a missing required visual complete.
- Desktop/mobile and light/dark previews preserve outline behavior, metadata,
  homepage tags, footer-only article tags, and content/navigation alignment.
  Without JavaScript the article remains readable; print omits the outline.
- Use the repository's existing build and relevant checks for real post changes.
  Do not claim a site build, code execution, or visual inspection that was not run.

### Fresh-reader and redundancy review

- Read as a new engineer: can the reader explain the concept, predict the
  operation, run the sequence, interpret an unexpected result, and choose a
  next action without unstated knowledge? Retain useful advanced trade-offs
  without making beginners traverse implementation history first.
- Put layout/technology selection guidance before the lab when it helps readers
  understand why they are testing the alternatives. Keep one scenario and
  consistent names, schemas, query predicates, and notebook context throughout.
- Remove repeated warnings, competing setups, low-value tuning knobs,
  parser/history detours, and standalone compatibility appendices unless needed
  for the reader's decision. Keep essential safety and compatibility guidance
  next to the operation it governs.
- Check Markdown table column counts, code fences, heading links, asset paths,
  and consistent figure numbering. Label conceptual drawings as conceptual;
  do not imply an illustrative grid is an exact algorithm or measured layout.
- Resolve concrete findings rather than manufacturing another expansion pass.
  Report conceptual confidence separately from execution and production
  readiness. If the remaining gap is runtime evidence, say so and prioritize
  an authorized clean run over adding more theory; never invent benchmark
  evidence or a numerical confidence rating.

## Invocation Starter

`/oss-blogger Write a practical guide to <topic> for <audience>. Use <scenario>
as the running example, explain the foundations with relatable analogies, and
include advanced trade-offs and a reproducible walkthrough for <environment>.
Use a supported Fabric Runtime as the default hands-on testing and validation
environment, or explain why the topic requires another environment.
Return an outline and a Jekyll draft for General, OSS & Fundamentals, with an
original plum/violet-and-amber banner.`
