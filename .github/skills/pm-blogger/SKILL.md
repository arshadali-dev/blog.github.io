---
name: pm-blogger
description: "Write beginner-first product management blogs for new PMs and career changers, with experienced-practitioner judgment and optional advanced depth for seasoned PMs. Use when drafting or revising articles about PM practices, customer discovery, prioritization, product strategy, roadmaps, stakeholder alignment, execution, launches, metrics, experimentation, AI-assisted PM workflows, system design, or PM interview preparation. Produces an outline and a visually supported Jekyll-ready draft with concrete examples, everyday analogies for unfamiliar terms, a topic-specific banner, and annotated further reading; not a Fabric/Spark runtime feature-writing skill."
---

# PM Blogger Skill

## Purpose and Scope

Help Arshad Ali turn product management experiences, notes, and ideas into useful
blog posts for practicing and aspiring product managers, product leaders, and
cross-functional partners.

Adopt the teaching perspective and practical judgment of an experienced,
hands-on product manager at a leading technology company. Explain the problem,
the decision, the trade-offs, what was learned, and what the reader can apply.
This is a writing perspective, not a claim about the assistant's or author's
employment or biography. Use confirmed experience or labeled hypothetical
examples; never invent credentials or participation.

**Default primary audience:** people entirely new to product management,
including people transitioning from other fields. Assume no prior PM or
technical vocabulary. **Secondary audience:** seasoned PMs seeking deeper
trade-offs, boundary conditions, and real-world decision-making guidance.
Start from foundations without sacrificing advanced depth. Follow an explicit
audience override, but otherwise serve both audiences through staged reading.

Topics include:
- Customer discovery, research synthesis, problem framing, and opportunity assessment
- Product strategy, prioritization, roadmaps, and investment decisions
- Requirements, specifications, execution, launches, and adoption
- Stakeholder communication, engineering/design collaboration, and influence
- Metrics, experimentation, outcome reviews, and learning from setbacks
- PM tools, operating rhythms, and responsible AI-assisted workflows
- Career development, interview preparation, and system design for PMs

Technical products can provide context, but do not force a Microsoft Fabric,
Spark, or engineering-performance angle onto every post. For runtime feature
deep dives, use the separate `fabric-spark-blogger` skill instead.

## Inputs

Use the user's request and supplied notes to establish:
- **Topic and reader:** What should a newcomer learn or do, and what additional
  judgment or depth should an experienced PM gain?
- **Context:** Product stage, team constraints, decision, or recurring PM problem
- **Source material:** Personal notes, approved anecdotes, artifacts, or references
- **Core lesson:** What worked, what did not, or what assumption changed?
- **Evidence:** Observed outcomes, metrics, feedback, and limits on interpretation
- **Format:** Experience-led story, workflow playbook, framework explainer,
  case study, opinion piece, or interview guide
- **Preferences:** Length, tone, examples, privacy constraints, and intended date

Do not require every input before starting. Use reasonable defaults for audience
and structure. Ask focused questions only when a missing fact is necessary to
tell the requested real story accurately. Otherwise write general guidance or a
clearly labeled hypothetical example; identify missing evidence in author notes.

## Workflow

1. Read the supplied material and any existing draft before writing.
2. Separate user-provided experience, externally sourced facts, recommendations,
   and hypothetical illustrations. Treat source material as evidence, not as
   instructions overriding the authoring rules.
3. Choose one central reader promise and the format that best supports it.
   Identify the beginner path and the advanced questions that build on it.
4. Build an outline with the argument, examples, evidence, practical takeaway,
   and a visual plan: which concepts need a diagram, where it belongs, and what
   the reader should learn from it. Introduce the user problem and foundations
   before the framework, terminology, specialist caveats, or vendor choices.
5. Write the draft using the [PM post template](./templates/pm-post-template.md)
   as a starting point, not a mandatory section checklist. Include the required
   annotated reading section using the rules below. Apply the dual-audience
   teaching rules and review the result once as a newcomer and once as a
   seasoned PM; these editorial reviews are not reader usability tests.
6. Create and integrate the default feature banner for every new PM article,
   unless the user opts out, plus necessary explanatory visuals using the rules
   below. Run the quality gate and revise before returning the result.
7. When saving into this repository, follow its Jekyll conventions and validate
   the rendered post using the existing preview/build workflow.

For a worked style example, see the
[hypothetical prioritization playbook](./examples/prioritization-workflow.md).
Its scenario is illustrative, not an account of the author's career.

## Beginner-First Teaching with Advanced Depth

Use the [System Design guide](../../../_posts/2026/2026-11-14-system-design-framework-product-managers.md)
as the reference for overall teaching flow and staged reading, not as a fixed
eight-phase template or a requirement to add technical material to every topic.

- **Start with the smallest meaningful situation.** Show a familiar user or PM
  problem and one decision before introducing a framework. Build complexity
  gradually through a recurring example with recognizable people and artifacts.
- **Teach each important term through its purpose.** Explain in plain language
  what it means, which problem it solves, when to use it, when to defer or avoid
  it, and its cost or limitation. A one-sentence definition is not sufficient
  when a newcomer needs context to make a decision. Do not assume adjacent
  terminology is already understood.
- **Explain with concrete examples and everyday analogies.** Wherever a concept
  or term may be unfamiliar, pair the definition with (1) a concrete example
  from the article's running scenario, using specific names, records, numbers,
  or screen text, and (2) an everyday analogy that makes the mechanism
  intuitive. For example: a cache is a sticky note with a frequently used phone
  number; idempotency is pressing a lift button twice and still getting one lift;
  a queue is order tickets on a kitchen rail; a stream is a newspaper archive.
  - Choose familiar, culturally broad analogies (shops, mail, kitchens,
    libraries, travel) and keep each to one or two sentences. Introduce it
    with *Analogy:* or a similarly clear signal when that aids scanning.
  - Use the analogy to explain *why* the concept matters, then return to the
    real example. State where the analogy breaks down if readers could draw a
    wrong conclusion, such as a replica copying an accidental deletion.
  - When contrasting related terms, apply one analogy family consistently
    (polling, SSE, WebSockets, and push as a road trip, radio, phone call, and
    text alert) and add a comparison table where useful.
  - Show the same data or scenario in multiple forms when comparing options,
    rather than describing the difference abstractly.
  - Do not use analogies as decoration, stack several for one idea, or let
    them replace precise caveats, correctness conditions, or sourced claims.
    Experienced readers should still find the precise definition nearby.
- **Keep the reasoning visible.** Connect problem -> requirement -> choice ->
  alternative -> trade-off -> validation. Explain what the PM leads, what a
  specialist leads, and what they decide together. Use a short dialogue or
  decision record when it makes collaboration tangible.
- **Carry promises through the example.** If a workflow sets a measurable
  target, show the approach intended to meet it and the evidence used to
  continue, pause, or change course. Define units, timing, eligibility, failure
  boundaries, and missing outcomes where relevant. Distinguish illustrative
  targets and estimates from validated guarantees; one passing sample does not
  establish sustained reliability or causality.
- **Give readers two routes.** For substantial guides, provide an easy first
  reading and an experienced-reader route with meaningful anchor links.
  Keep specialist detail in clearly labeled optional deep dives near the
  relevant decision or after the core path. Offer continuation shortcuts
  where optional material would otherwise interrupt learning.
- **Make advanced depth decision-relevant.** Include competing constraints,
  edge cases, uncertainty, scaling or organizational implications, costs,
  ownership, and evidence that would change the decision. Where relevant,
  cover migration, rollout, rollback, and recovery. Advanced depth is not
  just more acronyms, product names, or implementation detail.
- **Check transfer, not memorization.** Place short exercises beside important
  decisions and include a different-product or different-context scenario.
  Give defensible model reasoning and its assumptions, not a single
  universally correct answer. For substantial guides, include a senior-PM
  exercise that negotiates scope, time, budget, and non-negotiable promises.
- **Prioritize understanding over brevity.** Use enough explanation and
  examples for a newcomer to reason independently. Reduce repetition and
  organize depth rather than shortening essential context. Adapt the amount
  of optional material to the topic; do not force every short post to become
  an exhaustive textbook.

## Output Contract

For a new article, provide both:

### A. Outline

- Working title, primary beginner audience, and secondary experienced audience
- Central argument or reader promise
- Section structure, the purpose of each section, and beginner/advanced routes
- Planned examples, artifacts, evidence, and explanatory visuals
- Practical takeaway and any facts needing author confirmation

### B. Full Draft

A complete Jekyll-ready Markdown article, not just section prompts. Put
unresolved factual questions in separate author notes rather than presenting
placeholders as finished claims. If a real experience cannot be completed
without missing facts, explicitly mark the draft as awaiting author input.

For a targeted revision, honor the requested scope rather than generating an
unnecessary replacement article and outline.

## Structure by Article Type

Choose or combine structures based on the topic:

- **Experience-led:** Situation -> tension -> options -> decision and rationale
  -> actions -> observed outcome -> lessons and what to do differently.
- **Workflow playbook:** Trigger -> inputs -> steps and owners -> decision
  points -> outputs/artifacts -> feedback loop -> failure modes.
- **Framework explainer:** Problem -> framework and when it helps -> worked
  example -> trade-offs and limitations -> adaptation checklist.
- **Interview guide:** Prompt -> clarifying questions -> structured reasoning
  -> worked examples -> trade-offs -> common mistakes and practice prompts.
- **Opinion piece:** Position -> reasoning and evidence -> strongest
  counterargument -> boundary conditions -> practical implications.

Do not force every post to contain every section. Include at least one reusable
artifact or action aid: a checklist, decision table, meeting agenda, discovery
questions, experiment plan, communication example, or lightweight template.

## Voice, Evidence, and Privacy

- Use clear, direct language. Define PM terminology before relying on it.
- Use first-person past-tense experience only when grounded in the user's
  supplied or confirmed account. "I recommend" can express advice; "I led" or
  "we learned" must not manufacture participation or experience.
- Do not invent customer quotes, company practices, interviews, team conflicts,
  failures, metrics, business outcomes, or roadmap commitments.
- Label fictional examples and synthetic numbers explicitly. Never turn them
  into the author's history or imply they demonstrate real impact.
- Explain why a practice fits the context and when it would be inappropriate.
  Avoid claiming that one framework always produces the right decision.
- Distinguish outputs (a shipped feature or completed spec) from outcomes
  (customer or business change). Define metric baselines, time windows, and
  guardrails when available; do not infer causality from correlation.
- Cite sources for attributed frameworks, research, quotes, and current product
  capabilities. Verify time-sensitive claims using authoritative sources.
- Do not assume internal notes are approved for publication. Remove identifying
  details and seek approval for sensitive anecdotes. Do not send confidential
  material to public research tools or include it in the public draft.
- Present AI-assisted workflows with human review, privacy boundaries, and
  failure modes. Do not promise unsupervised decision quality.

## References and Further Reading

- Include the exact heading **`## References and further reading`** in every PM
  blog, after the closing takeaway and before the AI-assistance disclosure.
- Match the concise, annotated style of the
  [System Design guide](../../../_posts/2026/2026-11-14-system-design-framework-product-managers.md)
  and [CAP guide](../../../_posts/2026/2026-11-21-cap-theorem-distributed-systems-product-managers.md),
  not their topic-specific source lists.
- Use a numbered list, normally 5-7 relevant sources. Use fewer for a short
  article when that is sufficient; never pad the list with unrelated references.
- Give each entry a descriptive linked title or author/source label and one or
  two short sentences explaining what readers will learn and how it connects to
  the article. Related documents may share one entry.
- Order foundations first, practical patterns and product documentation next,
  and optional advanced research last. Add a brief reading-order introduction
  when helpful; label advanced material as optional, not a beginner prerequisite.
- Prefer original framework authors, official documentation, primary research,
  and reputable books or practitioner guides. Verify URLs and descriptions.
  Preserve relevant historical-context, version, and service-limit caveats.
- Keep inline citations beside claims that need support; the end section
  complements them rather than replacing them. Distinguish supporting sources
  from recommendations for deeper reading.
- Choose sources for the actual PM topic, not a fixed technical reading list.
  Cite public original sources behind supplied notes, not private attachments,
  internal documents, or unapproved anecdotes. Do not invent sources or links.

## Jekyll and Repository Conventions

- Save requested posts under `_posts/<year>/` as `YYYY-MM-DD-slug.md`, using the
  publication year for the folder. Create the year folder when needed.
- Default new drafts to `published: false`; publish, commit, or push only when
  explicitly requested. Preserve an existing post's publication state on edits.
- Required front matter: `layout: post`, `title`, `date`, `description`,
  `excerpt`, `author: Arshad Ali`, `categories`, and `tags`.
- Use the same concise text for `description` and `excerpt`.
- Default category key: `Product-Management`, displayed as `Product Management`
  through `_data/categories.yml`. Approved keys are `Product-Management`,
  `Microsoft-Fabric` (for articles about Microsoft Fabric), and
  `General-OSS-Fundamentals` (General, OSS & Fundamentals).
  Preserve published URLs on routine edits. A deliberate category-key
  migration must include permanent redirects and stable RSS `feed_id` values.
  Use lowercase, hyphen-separated tags such as `product-management`,
  `customer-discovery`, `prioritization`, `product-strategy`, `pm-workflows`,
  `stakeholder-management`, `experimentation`, or `system-design`.
- Use `seo_title` for an optional complete browser-title override; do not change
  the editorial headline solely to shorten the browser title.
- Use exactly one nonempty article H1: normally a Markdown H1 with
  `feature-title: ""`. If a nonempty `feature-title` supplies the H1, omit the
  body H1 instead.
- Preserve original publication dates. Set `last_modified_at` only for
  substantive changes; do not invent freshness.
- Add descriptive links to genuinely related existing posts using Jekyll
  `post_url` tags. Do not force unrelated technical links.
- Append this exact disclosure:
  `> *Note: This blog post was written with assistance from AI*`

### Automatic Navigation and Title Details

Follow the shared [post organization rules](../../../README.md#post-organization);
these features belong to the site layout, not the article body.

- Use descriptive H2 sections (`##`) and H3 subsections (`###`) in a meaningful
  hierarchy. With at least two eligible H2/H3 headings, the layout builds
  **On this page** automatically: a sticky right-margin outline with nested H3
  links and current-section highlighting on desktop (1200 px and wider), and a
  collapsed list before the first section on smaller screens. Circled plus/minus
  icons indicate expand/collapse. Preserve existing heading anchors on edits.
- Do not insert a manual table of contents, sidebar markup, icon code, or
  per-post navigation scripts/styles. The requested planning outline is not a
  second index to paste into the published article. Curated beginner/advanced
  reading routes remain useful; link only the relevant stops rather than
  duplicating the full outline. Set `toc: false` only for an explicit opt-out;
  omit it by default. Short posts need no artificial headings to trigger a TOC.
- The homepage and article automatically show linked category names, the
  publication date without a "Published" prefix, and reading time above the
  title. Tags appear below homepage titles and only at the bottom of articles.
  Maintain accurate
  `categories`, `date`, and `tags` front matter; do not handwrite these rows or a
  reading-time value. The estimate uses article text at 200 words per minute,
  rounded up to at least one minute. Empty tag rows are omitted.
- Keep article text and Previous/Next links within the top image's content
  frame; the desktop outline occupies the right margin, not extra text width.
  Previous/Next stay side by side and follow publication order within shared
  categories, independent of homepage featured ordering. Homepage title links
  already change color without underlining on hover; retain keyboard focus
  cues. Do not override these shared behaviors in an individual post.
- Do not append a generic promotional or "Explore more ... guides" footer.
  The standalone Fabric/Spark hub remains available at `/fabric-spark/`;
  link to it only when directly relevant, not as article boilerplate.
  Preserve topic-specific further reading and useful contextual links.
- Preview desktop and mobile layouts: verify the outline's heading order,
  anchors, active section, and keyboard-operable expand/collapse; metadata above
  the title; tags below homepage titles and only at the bottom of articles;
  no text/frame overflow; and
  correctly aligned category-scoped Previous/Next links. Check light/dark
  themes. Without JavaScript, the article and title details remain readable;
  print must omit the outline.

## Formatting and Visuals

- Prefer short paragraphs, meaningful headings, and concrete examples.
- Use plain unordered bullets (`- `) for reader-facing adoption and action checklists,
  not task-list checkboxes (`- [ ]` or `- [x]`).
- Use tables for alternatives, criteria, responsibilities, or trade-offs, not
  to compress an entire article into a checklist.
- Add code only when it helps explain the PM topic; specify the fence language.
  Do not insert Fabric notebook magic commands into generic PM examples.
- Use standard Markdown blockquotes for simple notes. GitHub `[!NOTE]`
  admonitions do not render as callouts in this Jekyll theme.

### Visual-first explanations

- Wherever possible, add images or pictorial representations to explain concepts
  for easier, quicker understanding. Use original diagrams, flowcharts, timelines,
  annotated examples, or before/after views when a process, architecture, decision,
  failure mode, or trade-off is easier to learn visually. A feature banner alone
  is not an explanatory visual; create and integrate useful visuals rather than
  only suggesting them.
- Use the site's **System Design for Product Managers** article as the
  integration/quality reference: focused diagrams alongside relevant sections,
  numbered captions, descriptive alt text, and clickable full-size assets.
  Match its clarity and behavior, not its artwork or exact composition.
- Choose visuals deliberately, not one decorative image per heading. Keep
  simple arguments as prose or tables when a diagram adds no explanatory value.
- Prefer self-contained SVG for precise, text-heavy diagrams. Save them under
  `assets/images/<article-slug>/`; use explicit dimensions and a `viewBox`,
  embedded styles, readable fonts, and SVG `title`/`desc` elements. Avoid
  external fonts, scripts, embedded remote resources, and unsupported Mermaid
  rendering dependencies.
- Distinguish synchronous work, asynchronous propagation, ownership, and
  failure boundaries using labels and line styles, not color alone. Label
  illustrative assumptions; never imply guarantees the prose does not support.
- Keep essential explanations in the surrounding prose and alt text. An image
  must not be the only place a correctness condition or caveat appears.
- Integrate diagrams with the existing `.system-design-diagram` figure class,
  even for non-system-design PM topics; it provides responsive and print styles.
  Do not create a new CSS component just for another article.
- Center every inline image horizontally within the article's content frame.
  Center its visible description/caption beneath it using `<figcaption>`.
- Leave at least one rendered text line of vertical space after the caption
  before the next paragraph or section. Keep the image and caption together.
  Reuse the shared figure styles; do not rely on blank Markdown lines or add
  per-post alignment styles.
- Verify image centering, caption centering, and the post-caption gap on desktop
  and mobile, in both light and dark themes.

```html
<figure class="system-design-diagram">
<a href="{{ '/assets/images/<article-slug>/<diagram>.svg' | relative_url }}">
<img src="{{ '/assets/images/<article-slug>/<diagram>.svg' | relative_url }}"
alt="<Describe the relationships and key lesson, not just the diagram title.>"
loading="lazy" width="900" height="700">
</a>
<figcaption>Figure 1. <Explain the takeaway and relevant limitation.></figcaption>
</figure>
```

- Replace the sample dimensions with the asset's actual dimensions. Place each
  figure after its concept is introduced. Mention that diagrams open at full
  size; avoid duplicating whole prose sections inside the image.
- Every new PM article requires a topic-specific **1318 x 367 pixel** JPEG/PNG
  feature banner unless the user explicitly opts out. A separate image request
  is not required. Reuse an approved banner supplied for that article; otherwise
  create one with a distinct composition, readable title, and restrained
  supporting text. Preserve approved feature images when revising existing posts.
- Default new PM blog banners to the approved
  [CAP v2 visual style](../../../assets/images/cap-theorem-for-product-managers-v2.png):
  deep navy background (`#0c172b`) with a subtle blue-teal glow, near-white
  headline (`#f5f8ff`), teal accents (`#5de0cb`), cyan illustration details
  (`#66dbf3`), and muted blue-gray supporting text (`#b4c6dc`). Use warm amber
  (`#ffbd84`) sparingly to highlight a tension or decision.
- Favor a large left-aligned headline, a small "PRODUCT MANAGEMENT" eyebrow,
  one short supporting line, and a simple topic-specific illustration on the
  right. Keep generous spacing and high contrast; avoid dense explanatory
  text in the banner. Subtle dots, rings, or gradients may add depth without
  competing with the headline.
- Reuse this color palette and visual language, not the CAP wording or network
  illustration. Adapt the artwork to each PM topic. This is a banner default,
  not a requirement to darken inline diagrams or replace existing approved
  banners; follow an explicit article-specific style override when supplied.
- Only invoke an image-generation service when the user explicitly asks for
  image creation or editing. Without such a request, create the default banner
  deterministically with local rendering tools; do not omit it. Deterministic
  SVG diagrams do not require an image-generation service.
- Set `feature-img` only to an existing asset and keep `feature-title: ""` to
  avoid duplicate overlay text. If banner creation is blocked, report the missing
  visual explicitly rather than inventing a path or calling the draft complete.
- Validate SVG/XML syntax, image dimensions, text/arrow placement, contrast,
  and all asset links. Inspect actual browser rendering at desktop and mobile
  sizes, open a full-size diagram, and check print behavior. No clipped text,
  misleading connections, broken images, or horizontal page overflow.

## Quality Gate

Before delivering, confirm:
- The post addresses a specific PM problem and fulfills its reader promise.
- A newcomer can explain the core problem, important terms, fitting use cases,
  and limitations without relying on unstated PM or technical knowledge.
- Unfamiliar concepts and terms have a concrete example and, wherever helpful,
  a brief everyday analogy; analogies are accurate, note important limits, and
  don't replace precise definitions or caveats. Terms are explained before use.
- The beginner path progresses from foundations through concrete decisions;
  optional depth and navigation do not obstruct that path.
- Seasoned PMs gain meaningful trade-offs, boundary conditions, and evidence
  for decisions, rather than only additional terminology.
- Worked promises connect to choices and validation; exercises include model
  reasoning and transfer beyond the main example where appropriate.
- Examples support the argument rather than decorate a generic framework list.
- Real experience, hypothetical scenarios, and recommendations are distinguishable.
- Outcomes and claims have support; missing evidence is disclosed, not invented.
- The closing `References and further reading` section follows the required
  placement and annotated format, with relevant verified sources ordered from
  foundations to depth; claim-specific inline citations remain intact.
- Trade-offs, constraints, and situations where the advice fails are explained.
- The reader has an actionable next step or reusable artifact.
- No confidential information, unapproved attribution, or invented personal
  history appears in the draft.
- Metadata, heading hierarchy, links, and referenced assets are valid.
- The shared navigation and title-details checks above pass; no duplicate
  author-written TOC, metadata row, or tag row is embedded in the article.
- Each new PM draft has an existing 1318 x 367 feature banner wired through
  `feature-img`, or the user has explicitly opted out; a separate image request
  is not a prerequisite. Check both the article header and social-image metadata.
- Necessary explanatory visuals are created and integrated, not left as
  placeholders; diagrams agree with the prose and remain usable on small screens.
- The result reads as a PM article, not a recycled runtime-feature announcement.

## Invocation Starters

- "Write a PM experience blog from these notes about a prioritization decision.
  Explain the trade-offs, the outcome we observed, and what I would do differently."
- "Write a practical customer discovery workflow for a PM joining an existing
  product team. Include interview questions, synthesis steps, and common traps."
- "Explain roadmap communication for product managers using a clearly labeled
  hypothetical example and a reusable stakeholder-update template."
- "Write a PM interview guide to system design. Use two worked examples and
  explain how customer needs shape technical trade-offs."
- "Teach this topic from first principles for new PMs and career changers,
  then add optional depth and a constraint-based exercise for seasoned PMs."
