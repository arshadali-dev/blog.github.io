---
layout: post
title: "A Prioritization Meeting Should End with a Decision, Not Just a Score"
seo_title: "A Practical PM Prioritization Workflow | Arshad Ali"
date: 2026-11-21
published: false
description: "A practical PM workflow for making priorities, trade-offs, and review criteria explicit when a team cannot do everything."
excerpt: "A practical PM workflow for making priorities, trade-offs, and review criteria explicit when a team cannot do everything."
author: Arshad Ali
categories:
  - Product-Management
tags:
  - product-management
  - prioritization
  - pm-workflows
feature-title: ""
---

# A Prioritization Meeting Should End with a Decision, Not Just a Score

A ranked backlog is useful, but it does not explain what a team is choosing
to delay or what evidence would change its mind. I recommend treating
prioritization as a decision workflow rather than a scoring ceremony.

> This is a hypothetical example for learning. It does not describe the
> author's team, customers, or measured results.

## Start with the outcome

Imagine a PM for a self-service reporting product. The team can fund one
substantial improvement this cycle. Stakeholders want a new dashboard,
additional export formats, and a simpler first-run setup.

The agreed outcome is helping new users complete their first useful report.
That outcome does not automatically make onboarding the winner. It tells the
team which questions to investigate before choosing.

## Put evidence and uncertainty beside each option

| Option | Potential contribution | Evidence to gather | Trade-off |
| --- | --- | --- | --- |
| New dashboard | Makes report interpretation easier | Can new users reach a report but struggle to understand it? | Does not address setup friction |
| More export formats | Helps users share an initial result | Is sharing necessary for the first useful outcome? | Adds maintenance and testing scope |
| Simpler setup | Helps users reach their first report | Where do users abandon setup, and why? | May not help users whose blocker is data quality |

This table is not proof of demand. It exposes the research needed to make a
defensible choice. A scoring framework can summarize the evidence later, but
precise numbers should not disguise uncertain inputs.

## Run the meeting as a sequence of decisions

1. **Before the meeting:** The PM assembles relevant funnel observations and
   interview findings. Engineering checks feasibility; design identifies
   usability questions. Missing evidence stays visible.
2. **Confirm the objective:** Agree on what "first useful report" means and
   which users are in scope.
3. **Compare alternatives:** Discuss evidence, effort, dependencies, and risks.
   Record disagreements rather than averaging them away.
4. **Choose the next action:** The accountable decision owner selects an
   investment or a time-boxed investigation if uncertainty is too high.
5. **Close the loop:** Name the owner, deferred options, and review trigger.

Suppose the team chooses to test a simpler setup. The decision record should
say why this is the best current hypothesis, not claim that its impact is
already established.

## Measure learning, not just delivery

Shipping a new setup flow is an output. A higher proportion of eligible new
users completing a useful report would be an outcome.

Before the test, define the cohort, baseline window, completion event, and
evaluation period. Monitor support requests and report correctness as
guardrails. Where feasible, compare against a control group; a before-and-after
change alone may reflect seasonality or a different user mix.

No improvement is claimed here. These are the measurements the hypothetical
team would need before deciding whether to expand the change.

## Know when this workflow needs an exception

A security incident or a binding accessibility obligation may need immediate
action rather than competitive scoring. Likewise, a strategic investment may
have a longer learning horizon than a short activation experiment.

Make those constraints explicit. The goal is transparent judgment, not forcing
every decision into the same formula.

## Take this decision record into your next meeting

- **Problem and target user:**
- **Intended outcome:**
- **Options considered:**
- **Evidence and unresolved assumptions:**
- **Decision and accountable owner:**
- **What is deferred and why:**
- **Success measures and guardrails:**
- **Review date or evidence that would change the decision:**

Try completing this record for one backlog decision. If the team cannot explain
the trade-off without pointing to a score, revisit the reasoning before treating
the ranking as a commitment.

## References and further reading

Start with discovery and outcomes, then explore scoring and measurement. These
are complementary readings, not evidence of results in the hypothetical example.

1. **[Teresa Torres / Product Talk: Opportunity Solution Trees](https://www.producttalk.org/opportunity-solution-trees/).**
   Connects desired outcomes, customer opportunities, and possible solutions.
   Useful for framing the decision before scoring a backlog.
2. **[Sean McBride / Intercom: RICE Prioritization](https://www.intercom.com/blog/rice-simple-prioritization-for-product-managers).**
   Explains reach, impact, confidence, and effort as inputs to prioritization.
   Use it alongside explicit constraints and judgment, not as a substitute for them.
3. **[Microsoft Research: Experimentation Platform](https://www.microsoft.com/en-us/research/group/experimentation-platform-exp/).**
   Provides research and practical resources on trustworthy experimentation.
   Useful for planning how to test an investment's impact rather than assuming it.

> *Note: This blog post was written with assistance from AI*
