---
layout: post
title: "System Design for Product Managers: A Framework You Can Defend"
seo_title: "System Design for Product Managers | Arshad Ali"
date: 2026-11-14
last_modified_at: 2026-11-28
description: "Learn system design from first principles with everyday analogies: follow Calendar and messaging examples, understand when technologies fit, use an eight-phase framework, and practice a PM interview."
excerpt: "Learn system design from first principles with everyday analogies: follow Calendar and messaging examples, understand when technologies fit, use an eight-phase framework, and practice a PM interview."
author: Arshad Ali
categories:
  - Product-Management
tags:
  - product-management
  - software-architecture
feature-img: assets/images/system-design-for-product-managers-v2.png
feature-title: ""
---

# System Design for Product Managers: A Framework You Can Defend

Maya creates a meeting and presses **Save**. Her calendar shows it immediately.
Leo opens his calendar on another phone. Will he see the same meeting? What if
Maya loses her connection just after saving? What if they both change the time?

These are not only engineering questions. Each one changes the experience we
promise customers.

**System design is deciding how software components, data, and operating rules
work together to deliver that promise.** It connects "people can schedule a meeting"
to what must happen behind the screen for scheduling to be dependable.

You do not need to be a programmer to follow this guide. We will introduce the
vocabulary through two hypothetical products:

- **Calendar, resembling a Google Calendar workflow:** begin with Maya creating
  one meeting that Leo can retrieve. Later, add shared edits, reminders, and recurrence.
- **Messaging, resembling a WhatsApp workflow:** begin with Maya sending a message
  while Leo is connected. Later, let Leo go offline and add delivery receipts,
  linked devices, and larger traffic.

These are design exercises, not claims about either company's private
infrastructure. All numerical targets, scale estimates, and retention policies
are illustrative. Named technologies are candidates, not equivalent guarantees.

## How to use this guide

This is a long guide because it explains each idea with an example, not just a
definition. You do not need to read it in one sitting. Three natural stops:

1. **Session 1 (about 30 minutes):** the foundations through Phase 2. You'll
   learn what happens when Maya presses Save and how to describe a good experience.
2. **Session 2 (about 40 minutes):** Phases 3–5. You'll estimate the work, design
   the data, and assemble the pieces.
3. **Session 3 (about 40 minutes):** Phases 6–8 and
   [the interview walkthrough](#use-the-framework-in-a-pm-interview).

Everything after that—practice, deep dives, the technology reference, and the
[glossary](#glossary-return-to-the-explanation)—is for looking things up later,
not homework. **Experienced PMs** can jump to the
[decision record](#write-an-annotated-decision-record), the
[senior-PM trade-off exercise](#optional-senior-pm-decision-exercise), and the
[optional deep dives](#optional-deep-dives).

An architecture is a map of responsibilities and their relationships, not a list
of products to buy. A useful design explains **why each component is there**.

### What the PM contributes

Product and engineering collaborate, but they do not have identical responsibilities.

| Responsibility | What it looks like in practice |
|---|---|
| PM leads the user promise and priorities | Does "saved" mean other people can retrieve it? Is offline creation required? What can wait? |
| Engineering leads implementation and feasibility | How should data be stored? Which concurrency mechanism is safe? What capacity has been tested? |
| Shared decision | Is a faster response worth weaker freshness? Does a recovery requirement change cost or launch scope? |
{: .system-design-table }

You should be able to explain the consequence of a design choice and ask a useful
question. You do not need to independently invent an encryption protocol or choose
every database setting. For an example, [listen to the PM and engineer decide
what “Saved” should mean](#write-an-annotated-decision-record).

## First, understand the smallest working system

### Follow one Calendar save

Imagine Maya creates "Planning meeting, Tuesday at 10" and invites Leo.

1. **The app collects her input.** The browser or phone application is the
   **client**: software acting on the user's behalf.
2. **The client sends a request.** A request is a message asking the product's
   remote software to do something, such as create an event.
3. **The application checks the request.** The **backend** is the software behind
   the interface. It checks Maya's identity, permission to edit this calendar,
   and whether the meeting details are valid.
4. **The backend saves the shared record.** A **database** organizes data so it
   can be retrieved and changed. Here, it stores the event and invitation.
5. **The database commits the change.** A **commit** makes the change official
   within the database's guarantees. The backend can now respond "Saved."
6. **Leo retrieves the event.** His app asks the backend for events he is allowed
   to see. It does not read Maya's phone directly.

A **server** is a computer or running program that provides a service to other
programs. In this example, the application server applies product rules; the
database server stores records. They are different responsibilities even if a
small deployment puts them on the same machine.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/system-basics.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/system-basics.svg' | relative_url }}"
alt="A Calendar client requests a save; the backend checks access and rules, then the database commits the event before Saved is returned. Messaging uses the same path but returns Accepted, not Delivered."
width="900" height="550">
</a>
<figcaption>Figure 1. Follow the arrows to distinguish asking, saving, and confirming.
Recipient notification is separate from confirming the sender's change. Diagrams
open at full size when selected.</figcaption>
</figure>

Why not keep everything on the phones? A phone can lose power, go offline, or
disagree with another device. Shared storage gives the product a place to settle
which event is current. We call that **authoritative state**: the record used to
decide what is true for the shared product.

The phone can still keep **local state**, such as an unsent edit or a downloaded
agenda. Showing an edit locally before confirmation can make the interface feel
responsive, but it must not mislead Maya into thinking it is already shared.

**Durable data** is intended to survive specified failures. Working memory is
temporary; a process restart can erase it. A database usually stores data beyond
one process's lifetime, but the exact promise still depends on storage,
replication, configuration, and the failure we are discussing.

### Why messaging needs another step

For a message, saving at the server is not the same as reaching Leo:

- **Pending:** Maya's device has work that the server has not confirmed.
- **Accepted:** the server has safely stored the message, so losing a server
  machine we planned for won't lose it.
- **Delivered:** an authorized Leo device reports that it stored the message.
- **Read:** Leo's app reports it was read, subject to privacy settings.

**Analogy:** think of mailing a parcel. *Pending* is the parcel still on your
kitchen table. *Accepted* is the post office giving you a receipt. *Delivered*
is the parcel reaching Leo's mailbox. *Read* is Leo opening it. A receipt from
the post office is real progress, but it is not proof that Leo has the parcel.

We'll follow one message, **M7**: Maya's “Running 5 minutes late,” sent to Leo,
who has the app on both his phone and laptop. It plays the same role for
messaging that meeting E42 plays for Calendar.

If Leo is offline, the system can accept the message but cannot immediately
deliver it. Those separate states help us tell the truth in the interface.

An **acknowledgment**, often shortened to **ACK**, is a reply confirming a
specified step. Always ask *which step*: receiving network bytes is not the same
as storing a message or a person reading it. A courier's “picked up” scan and a
signature at the door are both acknowledgments, of very different things.

### Work the user waits for versus work that can continue

Maya waits for the database commit before the product confirms the save. That is
**synchronous work** in this request: the response depends on it.

Sending an email invitation can happen independently after the save. That is
**asynchronous work**: the request's response does not wait for its completion.
Asynchronous does not necessarily mean "much later"; background work may finish
very quickly or race with the response.

**Analogy:** at a coffee shop, you wait at the register until your payment
goes through and you get a receipt—that's synchronous. Then you sit down while
the barista makes your drink—that's asynchronous. Nobody makes you stand at
the register until the coffee is ready, but the café must not lose your order.

Use this separation when the core action should not wait for slower secondary
work. Do not move required correctness checks into the background just to make
the response faster.

**Your first design decision:** Maya presses Save. The meeting reaches the
database, but the reply never makes it back to her phone. Should the screen
say *Saved*, *Failed*, or *Checking whether your meeting was saved*?

Choose **Checking**. We, the readers, know the meeting exists; the phone
doesn't. Keep the edit and check the outcome before creating anything again.
If you can explain why *Failed* would also be misleading, you've made a
system design decision without choosing a technology.

### Where the software actually runs, in plain words

Later sections talk about losing a “node” or a “region.” These words describe
physical places where software and data live. Picture a chain of bakeries.

- A **machine**, often called a **node** or **server**, is one computer running
  part of the system. *Analogy: one bakery's oven.* If it breaks, whatever was
  only inside that oven is lost.
- A **replica** is a copy of the data kept on another machine. *Analogy: a copy
  of the recipe book in a second kitchen.* If one kitchen floods, the recipes
  survive. But if someone tears out a page, the change can be copied too.
- A **zone** (availability zone) is a separate data-center location with its
  own power and network inside one cloud area. *Analogy: two bakeries on
  opposite sides of town.* A power cut in one usually doesn't affect the other.
- A **region** is a larger geographic area containing such locations, such as
  West US or North Europe. *Analogy: the bakeries in a different city.* A
  regional problem is rarer but affects everything in that area.
- A **backup** is a saved copy kept separately so data can be restored later,
  including after a mistake. *Analogy: a photo of the recipe book taken each
  night and locked in a safe.* Unlike a replica, it isn't updated the moment a
  bad change happens.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/failure-boundaries.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/failure-boundaries.svg' | relative_url }}"
alt="Nested boxes show machines inside zones inside a region. A replica on another machine or zone protects against a machine or zone failure; a copy in another region protects against regional loss; only a separate backup helps after an accidental deletion that replicas would copy."
loading="lazy" width="900" height="640">
</a>
<figcaption>Figure 2. Each protection covers a specific failure. A replica in the
same region does not protect against regional loss, and no replica protects
against a mistake it faithfully copies.</figcaption>
</figure>

A **cloud provider** is a company such as Microsoft Azure, Amazon Web Services
(AWS), or Google Cloud that rents out machines, storage, and services.
A **managed service** means the provider operates something for you, such as
patching a database and replacing failed machines. *Analogy: renting an
apartment where the building fixes the boiler.* You still decide who gets a key,
what you store, and what happens if you lose something. Managed doesn't mean
every product promise is handled automatically.

**Why a PM cares:** “We store it in three copies” sounds safe. The right
follow-up is *“Which failure does that cover?”* Three copies in one building
protect against a broken machine, not a building outage, and none of them
protects against a bug that deletes data everywhere.

## The reusable eight-phase framework

The phases are questions we answer while designing. The **layers** are the
responsibilities the design contains, from what people touch to what runs
behind it:

- **Interface:** the app or website Maya uses.
- **Communication:** how the app and servers exchange requests and updates.
- **Application logic:** the backend rules, such as who may edit E42.
- **Storage:** databases, files, and caches that remember things.
- **Background work:** queues and workers that finish tasks later.
- **Supporting operations:** identity, monitoring, and security around everything.

The [technology reference](#technology-reference-choose-a-coherent-subset)
lists example technologies for each layer.

A database is a layer. Choosing what it must preserve involves several phases.
We can revisit any phase when we learn something new; this is not a waterfall.

| Phase | Decision | Useful output |
|---|---|---|
| 1. Clarify the product | Who does what, and what is excluded? | Workflows and boundaries |
| 2. Define quality and correctness | What does success promise? | Targets and rules that must hold |
| 3. Estimate scale | How much work will the system perform? | Capacity assumptions to validate |
| 4. Design contracts and data | How do components communicate and represent the work? | API behavior and data model |
| 5. Assemble the architecture | Which responsibilities belong where? | A trace of a complete workflow |
| 6. Relieve bottlenecks | What measured constraint needs attention? | A justified improvement |
| 7. Design for failure and trust | What happens when something breaks or access changes? | Recovery and protection behavior |
| 8. Defend and evolve | What should launch now, and what would justify changing it? | Decision record and rollout plan |
{: .system-design-table }

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/framework.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/framework.svg' | relative_url }}"
alt="Eight design phases connect product scope, quality, scale, contracts and data, architecture, bottlenecks, failure and trust, and evolution."
loading="lazy" width="900" height="820">
</a>
<figcaption>Figure 3. Use the framework to structure a discussion, not to avoid
iteration. Privacy, cost, and reliability can change decisions throughout.</figcaption>
</figure>

Jump to: [1. Scope](#phase-1-clarify-the-product) ·
[2. Quality](#phase-2-define-quality-and-correctness) ·
[3. Scale](#phase-3-estimate-scale) ·
[4. APIs and data](#phase-4-design-contracts-and-data) ·
[5. Architecture](#phase-5-assemble-the-architecture) ·
[6. Bottlenecks](#phase-6-find-and-relieve-bottlenecks) ·
[7. Failure and trust](#phase-7-design-for-failure-and-trust) ·
[8. Evolution](#phase-8-defend-and-evolve).

## Phase 1: Clarify the product

Before selecting technology, describe a few actions the product must support.
A **workflow** is the sequence a user follows to accomplish something, not just
a feature name.

"Calendar" could mean a personal diary, hospital appointments, or exclusive room
booking. A room cannot be reserved by two people at once; a personal diary may
allow overlapping events. The name alone does not tell engineering which rules
to implement.

### Establish a small baseline

**Calendar's launch promise:** Maya can save one non-recurring meeting and
Leo, if invited, can see it and respond. Give that meeting an identifier, **E42**,
so we can follow it even if Maya renames it. For chat, we'll start the exercise
with both phones connected, then disconnect Leo. **Offline delivery is part of
the chat launch promise**, not a feature we'll leave for a future release.

| Decision | Calendar baseline | Messaging baseline |
|---|---|---|
| User journey | Maya creates a non-recurring event; Leo retrieves it and responds | Maya sends text to Leo; he receives it while connected |
| Required protection | Only permitted people can view or edit the event | Only authorized sender and recipient devices can decrypt content |
| Next complication to design for | An edit overlaps another edit, or its confirmation is lost | Leo disconnects; Maya needs an honest delivery status |
| Later extension | Reminders, recurrence, richer calendar sharing | Small groups and linked devices |
| Excluded initially | Video calls, payments, automatic room allocation | Voice/video calls, public broadcasts, payments |
{: .system-design-table }

**RSVP** means the attendee's response: accepted, declined, or tentative.
**Free/busy** access exposes whether time is occupied without necessarily exposing
the meeting title. These are different permission levels, not just interface options.

In messaging, **presence** is an indication that someone may be online; a
**typing indicator** reports temporary activity. Neither proves that a message
has reached the person. These can be optional while durable messaging is required.

Record budget, deadline, staffing, existing infrastructure, and restrictions on
where data may be stored. A team that already operates a database and identity
service may sensibly reuse them. A team without round-the-clock operations should
consider [managed services](#where-the-software-actually-runs-in-plain-words),
which delegate some operating work to a provider.

Also set limits: attendee count, message size, group size, date-range requests,
and linked devices. Limits bound both cost and abuse; they are part of the
product contract.

**PM question:** "Which promise is essential at launch, and which attractive
capability can wait without making the core journey unsafe or misleading?"

**Example decision:** Launch simple Calendar events before recurrence, but do
not defer permission checks or reliable saving. For messaging, M7 must reach
Leo even if he is offline when Maya sends it; group chats can wait.

**Phase recap:** We now know the users, workflows, exclusions, constraints, and
unresolved decisions. If the underlying need is unclear, use
[Product Sense]({% post_url 2026-11-25-product-sense-product-framework %})
before building an elaborate technical solution.

## Phase 2: Define quality and correctness

Two systems can offer the same features but very different experiences.
One may respond slowly; another may respond quickly and occasionally lose work.
We need to describe both the experience and the rules it must preserve.

Listen to three complaints about E42. **“Save took too long”** calls for timing
from the tap to the confirmation Maya sees. **“It said Saved, then the meeting
disappeared after a restart”** calls for a test: save, restart, and retrieve E42.
**“Maya changed the time, but Leo still sees 10:00”** calls for timing how long
the old time stays visible on Leo's connected device. Faster saves would not
necessarily fix either of the last two complaints.

### Separate speed, capacity, availability, and preservation

- **Latency** is the time for one operation. Maya presses Save and waits
  200 milliseconds, or one-fifth of a second, for confirmation.
- **Throughput** is completed work per unit of time, such as 100 saves per
  second. Many operations can overlap, so throughput is not simply the inverse
  of one operation's latency.
- **Availability** measures whether eligible work succeeds. An app can be
  reachable yet unavailable for saving if its database is down.
- **Durability** concerns preserving committed data through agreed failures.
  It does not mean "nothing can ever be lost."
- **Freshness** is how current a view is. Maya's saved edit may be correct in
  the database while Leo's downloaded agenda still shows an older version.

When a user says "the app is slow," investigate which experience they mean:
opening a screen, saving, or seeing another person's change.

For the engineering version of these measurements, see [percentiles and service targets](#understand-percentiles-with-a-small-example).

### Define what must never be silently wrong

An **invariant** is a rule that must remain true, such as "only authorized
devices can receive new message content." It is not a performance target that
we routinely accept breaking for a small percentage of users.

| Concern | Calendar example | Messaging example |
|---|---|---|
| Correctness rule | Do not silently overwrite someone else's newer edit | Retrying one send must not create another visible message |
| Freshness promise | Maya sees her confirmed edit immediately. In the shared-agenda pilot, measure how soon Leo sees the new time. | Measure delivery to connected recipients separately from catch-up after reconnecting |
| What to count | Of the valid requests to open a calendar, how many succeed? | Of the valid sends, how many does the service accept? |
| Where to time it | From Leo opening this week to the events appearing | From Maya tapping Send to seeing Accepted; measure delivery separately |
| What must survive | Confirmed saves remain retrievable after loss of one database node | Accepted messages still waiting for delivery survive that same single-node failure |
{: .system-design-table }

**An illustrative target for the shared-agenda pilot:** At least 99 of every
100 saved time changes should appear on Leo's screen within five seconds.
Start the clock when Maya gets her save confirmation; stop it when Leo's screen
shows the new time. Count a change if Leo was signed in, connected, and had
the shared agenda open at confirmation. If his phone disconnects afterward or
the update never appears, the change still counts as a miss if it isn't shown
by the deadline. This target is for a shared agenda in use, not a closed app.
The pilot extends retrieval-on-open with [updates while the agenda stays open](#websockets-when-an-open-connection-helps).

**An illustrative durability boundary:** Losing one database
[node](#where-the-software-actually-runs-in-plain-words) must not lose
a confirmed Calendar save or an accepted message. Engineering must choose and
validate a storage configuration that keeps committed data on a surviving
copy before confirming success. Having a replica alone does not establish this:
an update may reach the copy a moment too late. *Analogy: before the cashier
hands you a receipt, the sale must be in the store's books, not just on a
sticky note at one till.*
Test by confirming E42, taking the database node handling writes out of service,
then retrieving E42 through the replacement. Also test M7 while it is accepted
but still waiting for Leo. Verify the records and pending work, not merely
whether the replacement starts.

This is a data-preservation promise, not uninterrupted availability: record how
long recovery takes and agree a separate restoration target. It does not cover
losing the whole region or an accidental deletion. Those require separate
recovery and backup decisions; don't imply they are covered by the node test.

A **cohort** is the group being measured. *Analogy: a teacher grading a test
counts every student who sat it, including those who left questions blank.*
Apply the same idea to messaging:
for connected delivery, count recipients who are signed in, connected, and
have the app open when Maya sends. Don't drop them later because a delivery
acknowledgment is missing.

Do not hide failures by charting latency only for the messages that arrived.
Track success, delay, and oldest pending work together. Count overload failures
as failures, even if the request was valid.

**PM question:** "What would customers consider a broken promise even if our
dashboard reported excellent average speed?"

**Example decision:** Messaging can show Accepted while Leo is offline, but it
must not show Delivered until an authorized recipient device acknowledges storage.
For M7, time “Send to Accepted” on Maya's phone and “Accepted to Delivered” for
Leo's connected devices as two separate measurements.

**Phase recap:** We have measurable targets, correctness rules, and definitions
of success. [Product success metrics]({% post_url 2026-11-25-product-success-metrics %})
explains how to connect these to outcomes and guardrails.

## Phase 3: Estimate scale

Scale estimates are not a test of arithmetic speed. Their purpose is to uncover
which resources may become limiting and which assumptions need measurement.

### Start with launch demand

Suppose Calendar has **1,000 daily active users**, each reading their agenda
20 times and changing events twice per day.

- Reads: `1,000 x 20 = 20,000` per day.
- Changes: `1,000 x 2 = 2,000` per day.
- There are `24 x 60 x 60 = 86,400` seconds in a day.
- Average reads: `20,000 / 86,400`, about **0.23 per second**.

That small average does not mean there are no bursts. Users may all open their
agendas at the start of the working day. An assumed peak multiplier is a planning
aid until real traffic or a load test supplies evidence.

For messaging, 1,000 users sending 40 messages each produce 40,000 submissions
per day, or about 0.46 per second on average. But one submission may create
several deliveries.

**Fan-out** is the extra work one action creates for multiple recipients.
*Analogy: one wedding invitation is easy; the same card for 200 guests means
200 envelopes, stamps, and deliveries.*
A Calendar edit sent to ten attendees creates more work than one private edit.
M7 for Leo's phone and laptop creates two deliveries from one send; in a
20-person group where everyone has two devices, one message becomes about 40.

### Estimate more than request count

| Resource | Why it matters | What to ask |
|---|---|---|
| Application processing | Checks and transformations consume computing time | How many requests can an instance handle with the required response time? |
| Database reads and writes | One API operation may perform several queries | Which user actions create the most storage work? |
| Storage | Records, copies, indexes, and backups occupy space | What is retained, how large is it, and when is it deleted? |
| Network bandwidth | Bytes must enter and leave the service | Does group/device fan-out multiply outbound traffic? |
| Open connections | A connected but quiet user still consumes resources | How many live connections fit safely on each connection server (a *gateway*, explained in Phase 5)? |
{: .system-design-table }

An **instance** is one running copy of an application. **CPU** performs
computation; **memory** holds actively used data; **I/O**, or input/output,
includes moving data to storage or networks. **Bandwidth** describes data
transfer capacity. These resources can run out independently.

*Analogy: a restaurant can run out of cooks (CPU), counter space (memory),
trips to the storeroom (I/O), or doorway space for waiters (bandwidth).
Hiring more cooks doesn't help if the doorway is jammed.* Open connections are
like tables occupied by guests who haven't ordered: they still take space.

At an assumed 1 KB per text message, 40,000 messages are roughly 40 MB of logical
data per day, using decimal units. That is not a full storage bill: add device
copies, indexes, replication, and backups. Attachments change the estimate substantially.

For a growth stress test rather than a launch forecast, see [the large messaging scenario](#use-a-larger-scenario-only-to-challenge-the-design).

**PM question:** "Which assumption changes the launch decision, and how will we
validate it before committing to more complexity?"

**Decision for E42:** Suppose 600 people open their agendas in the same minute
at 9 a.m. That's 10 agenda reads per second on average *during that minute*,
not 0.23. Test that burst (and shorter spikes) against Leo's screen-load target
before buying more capacity. We don't need a global design to run that test.

**Decision for M7:** Estimate deliveries, not just sends. At launch, 40,000
messages a day with two devices each is about 80,000 delivery attempts. Also
count quiet open connections: people with the app open but not typing still
use connection capacity.

**Phase recap:** We have a worksheet with units, peaks, fan-out, retention, and
measurements to validate. A useful estimate ends in a decision, not just a number.

## Phase 4: Design contracts and data

### Begin with an API and ordinary requests

**Lesson 1 — Ask for a change.** Maya's phone asks: “Create my Tuesday meeting
and invite Leo.” A useful reply is “Saved as E42”; a useful rejection is “You
can view this calendar but can't add meetings.” Those outcomes tell the app what
to display. Returning “OK” for both would make the interface impossible to trust.

An **API**, or application programming interface, is a contract through which
one program asks another to do something. It specifies operations, required
inputs, responses, and errors. *Analogy: a restaurant menu and the waiter.
You don't walk into the kitchen; you order from a defined list, in a defined
way, and get either your dish or a clear “sorry, we're out of that.”*

For Calendar, the contract might say: "Create an event with a title, time, and
calendar ID; return its ID and saved version, or explain why creation failed."

**HTTP** is a protocol for requests and responses. **HTTPS** protects HTTP
communication using **TLS**, or Transport Layer Security. Encryption protects
the connection; it does not prove the application saved a record. *Analogy:
a sealed envelope keeps the letter private in the mail; it doesn't prove the
recipient filed it.*

You may see these operation names:

- `GET`: retrieve information, such as this week's events.
- `POST`: submit work, such as creating an event.
- `PATCH`: change selected fields, such as a meeting's title.
- `DELETE`: request removal, subject to the application's rules.

**Why a PM hears these:** repeating a `GET` just reads again, so it's usually
harmless. Repeating a `POST` after a lost reply can create a *second* meeting
unless the product deliberately prevents it. When engineers say “POST isn't
safe to retry,” this is the risk they mean.

Responses carry a **status code**, a short number describing the outcome.
You don't need to memorize them, but these appear in design discussions:

| Code | Plain meaning | What Maya might see |
|---|---|---|
| `200` / `201` | Done / created | “Saved” |
| `400` | The request was malformed or invalid | “The end time must be after the start time” |
| `401` | We don't know who you are | “Please sign in again” |
| `403` | We know who you are, but you aren't allowed | “You can view this calendar but can't add meetings” |
| `404` | That thing doesn't exist (or you can't see it) | “This meeting was deleted” |
| `409` / `412` | Conflict: someone changed it first | “Leo updated this meeting. Review his change?” |
| `429` | Too many requests; slow down | “You're sending too quickly. Try again shortly.” |
| `500` / `503` | Something broke or is overloaded on our side | “We couldn't save right now. Your change is kept; we'll retry.” |
{: .system-design-table }

The PM decision is the right-hand column: each outcome needs honest wording
and a next step for the user.

An error is part of the contract, not an inconvenience to ignore. **Authentication**
checks who is calling. **Authorization** checks what that identity may do.
Logging in does not authorize reading every person's calendar. *Analogy: an
office badge proves who you are (authentication); it opens only the doors your
role allows (authorization).*

Our Calendar app needs a way to create E42 and retrieve it by its ID. Simple request/response operations suffice. If different screens later need different combinations of fields, compare [REST and GraphQL](#rest-and-graphql-how-an-api-presents-information).

### WebSockets: when an open connection helps

**Lesson 2 — Decide who needs to hear about a change.** For Leo's personal
agenda, start with a request when he opens the screen. If nobody is looking
between visits, keeping a live connection buys him nothing. Chat changes that
requirement.

Maya sends Leo a message while both have the app open. Leo expects it to appear
without pressing Refresh.

With ordinary request/response interaction, his app can repeatedly ask,
"Any new messages?" This is **polling**. Checking every 30 seconds is simple,
but a new message may wait almost 30 seconds to appear. Checking every second
reduces delay while creating many empty requests.

A **WebSocket** establishes a connection that stays open while usable. Both
the client and server can send information over it without starting a new HTTP
request for each update. This is what *persistent* and *bidirectional* mean.
The server can send a message update to Leo; his app can send an acknowledgment
or typing event back.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/live-update-choices.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/live-update-choices.svg' | relative_url }}"
alt="Polling repeatedly asks whether anything changed; a WebSocket keeps a usable two-way connection for updates. An offline phone has no live path, so retained messages and reconnect recovery are still necessary."
loading="lazy" width="900" height="650">
</a>
<figcaption>Figure 4. Choose a communication pattern from the required interaction,
not the word real-time. A live connection does not replace durable storage.</figcaption>
</figure>

**Use WebSockets when** frequent, low-delay, two-way interaction matters:
connected chat, active collaborative editing, or multiplayer interactions.
**Defer them when** occasional refresh or polling satisfies the experience.
A Calendar page viewed a few times a day does not automatically need a live channel.

The cost is connection management: detecting breaks, reconnecting, handling
slow clients, and recovering missed updates. A phone's operating system may
suspend a background app; do not assume a mobile socket stays usable indefinitely.

**Make the choice in a design review.** Imagine the agenda is now a schedule
board at a conference. Organizers change rooms; attendees just watch. If a
30-second delay is fine, keep polling. If people need to see a change promptly,
consider **server-sent events (SSE)**: the server sends updates down a one-way
feed, and the organizer still edits with an ordinary request. The viewers don't
need to talk back continuously.

Now put Maya and Leo in an active chat. Both phones send and receive updates.
If 1,000 open chats each check once per second, that's 1,000 checks a second
even when nobody speaks. A WebSocket lets a connected phone receive an update
when there is one. That arithmetic illustrates why to consider it, not a cutoff
that makes it mandatory. When Leo locks his phone and loses connectivity, the
decision changes again: keep the message, show Maya *Accepted*, and let Leo
catch up later. Choosing a faster live connection cannot solve that last problem.

| Approach | A fitting use case | Main limitation or cost |
|---|---|---|
| Refresh or periodic polling | Occasional Calendar updates where some delay is acceptable | Updates wait for another check; frequent checks add traffic |
| Long polling | Client waits for a change or timeout, then starts another request | Fewer empty checks, but requests still need lifecycle management |
| Server-sent events (SSE) | Server-to-client status feed or dashboard updates | One-way event stream; client actions use separate requests |
| WebSockets | Frequent two-way chat or collaboration updates | What if the connection breaks or the phone receives updates faster than it can process them? |
| Mobile push | Notify or wake an app when a live path may be unavailable | Platform-controlled delivery; not proof the app stored the message |
{: .system-design-table }

**Five ways to hear about a change, as a road trip:**

- **Polling** is a child asking “Are we there yet?” every 30 seconds. Simple, but
  most answers are “no,” and you might arrive just after they asked.
- **Long polling** is the child asking once while the driver stays quiet until
  arriving—or until a minute passes, when the child asks again. Fewer wasted
  questions, but each wait is still a separate request to manage.
- **Server-sent events (SSE)** are the car radio announcing traffic updates.
  Information flows one way; to request a song, you'd phone the station
  separately.
- **A WebSocket** is an open phone call. Either side can speak at any moment,
  which suits a conversation, but somebody has to notice when the call drops.
- **Mobile push** (through Apple's or Google's notification services) is a text
  message to a phone that is locked: “You have something waiting.” It nudges
  the app to check in; it doesn't prove the app downloaded anything.

**Real-time** is a product expectation, not a universal number. Chat may need a
sub-second connected update; an agenda may tolerate seconds; a report may
refresh hourly. Agree the acceptable delay before choosing the mechanism.

A WebSocket is not a database or an offline-delivery system. If Leo disconnects,
there is no usable live path. The server still needs stored pending work and a
way for his app to recover it.

Leo’s screen and a partner’s scheduling service are different audiences. If a partner needs change notifications, see [webhooks](#webhooks-notify-another-backend); Leo’s phone does not need one.

**PM question:** "Who needs to learn about a change, how quickly, and what must
happen if they are disconnected?"

**Example decision:** Start Calendar with ordinary retrieval; add live updates
only where collaboration needs them. Use a WebSocket-capable path for connected
chat, with durable offline delivery separately.

**Extend Calendar for the shared-agenda pilot.** Leo's personal agenda still
loads when opened. For the pilot where he keeps a shared agenda open, start
with polling every two seconds while the app is connected and in use. Each
check retrieves the current authorized agenda and updates his screen. Stagger
checks across clients—like spreading out lunch breaks—rather than making every
phone check at the same instant.

Two seconds is a proposed interval, not a five-second freshness guarantee.
A change just after a check may wait nearly two seconds for the next check;
the request, database read, and screen update must fit within the remaining
time. Test the [99-of-100, five-second target](#phase-2-define-quality-and-correctness)
under the expected burst and network conditions, counting late and missing
updates. Check the cost of empty requests too. If polling cannot meet the
promise at acceptable cost, compare SSE for server-to-screen updates before
adding a two-way channel by default.

On a broken connection, label the agenda as potentially out of date and fetch
current state when reconnecting. A later disconnect still counts as a miss
under the original measurement rules; it does not erase the observation.

### Model the data using actual examples

**Lesson 3 — Decide what the system remembers.** Before choosing a database,
write down the question Leo's screen must answer: “When is E42, and have I said
I'll attend?” Those two facts have different owners.

An **entity** is something with an identity: an event, attendee, or conversation.
A **record** stores facts about it. A **schema** describes the data's structure
and rules, such as required fields and field types.

Calendar might store:

| Event record | Invitation record |
|---|---|
| Event ID: E42 | Event ID: E42 |
| Calendar ID: C7 | Attendee ID: Leo |
| Title: Planning meeting | Response: accepted |
| Start time: Tuesday 10:00 | Personal reminder: 10 minutes before |
| Version: 1 | |
{: .system-design-table }

Keeping invitations separate avoids copying all event details for every
attendee. Maya owns shared event changes; Leo owns his response and reminder.
When Leo taps **Accept**, his invitation for E42 changes from “awaiting reply”
to “accepted,” as shown above. The meeting's time doesn't change, and neither
does Priya's response. Later Maya can move E42 without rewriting its title
and time on every invitation.
One attendee's stale copy must not undo the organizer's cancellation.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/data-record-example.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/data-record-example.svg' | relative_url }}"
alt="Event E42 has its own record. Invitation records reference E42 and distinguish Leo's response from Priya's. The event ID connects records without duplicating the shared meeting title."
loading="lazy" width="900" height="550">
</a>
<figcaption>Figure 5. Relationships become easier to understand with a few records.
The repeated event ID links an invitation to the shared meeting.</figcaption>
</figure>

A **primary key** uniquely identifies a record: E42 identifies this event.
A **foreign key** references another record's key; in a relational database it
can enforce that an invitation refers to an existing event. The pair
`(event_id, attendee_id)` can uniquely identify one attendee's invitation.

A **query** asks the database for data. A **join** combines related records,
such as events and their attendee responses, using the linking keys.
An **access pattern** is a recurring retrieval or update need: "show this
calendar's events for a week" or "retrieve messages after my last acknowledgment."
Design around those needs, not only the shape of a diagram.

### Relational databases and NoSQL: choose from the work

A **database** is software that stores records and answers questions about
them. The main families differ in *how they arrange data*, which decides
which questions are easy, which are hard, and which changes can be made safely
together. Let's store the same meeting four ways.

**Relational databases** organize records in tables with relationships.
**SQL**, or Structured Query Language, is used to query and change them.
**Azure SQL Database, PostgreSQL, MySQL, and Amazon Aurora** are examples.

*Analogy: a set of linked spreadsheets.* One tab lists meetings, another lists
invitations, and the event ID connects the rows:

| event_id | title | start |
|---|---|---|
| E42 | Planning meeting | Tue 10:00 |
{: .system-design-table }

| event_id | attendee | response |
|---|---|---|
| E42 | Leo | accepted |
| E42 | Priya | awaiting reply |
{: .system-design-table }

Questions such as “Which meetings has Leo accepted this month?” or “Who hasn't
replied to E42?” are natural: the database can combine and filter the tabs.
It can also enforce rules such as “an invitation must point to a real meeting.”

Consider them when relationships, constraints, joins, and coordinated changes
matter. Calendar events, invitations, and permissions are a natural fit.
PostgreSQL can also support the initial messaging example; messaging does not
automatically require NoSQL.

**NoSQL** (“not only SQL”) is a broad family, not one model. Three common types:

**Document databases** store each item as a self-contained document, often
with nested details. **MongoDB** and **Azure Cosmos DB** are examples.
*Analogy: one folder per meeting with everything about it inside.*

```json
{
  "id": "E42",
  "title": "Planning meeting",
  "start": "Tue 10:00",
  "attendees": [
    { "name": "Leo", "response": "accepted" },
    { "name": "Priya", "response": "awaiting reply" }
  ]
}
```

“Show me everything about E42” is one quick read. But “Which meetings has Leo
accepted across all calendars?” means looking inside many folders unless the
team planned an extra lookup for it. Use documents when an item is usually
read and changed as a whole, such as a user profile or a product listing.

**Key-value databases** fetch a value by its exact key. **Amazon DynamoDB**
and **Redis** are examples (DynamoDB also supports some additional query
patterns). *Analogy: a coat check.* Hand over ticket 42, get coat 42—very fast,
at any scale. But you can't ask the attendant “find all the blue coats” unless
the system was designed for that question in advance.

For messaging, a key such as `conversation: Maya–Leo` can return that
conversation's pending messages, including M7, quickly. That's a good fit when
the questions are predictable.

**Wide-column databases**, such as **Apache Cassandra** and **ScyllaDB**, group
data under a key and keep many entries sorted inside it. *Analogy: a ledger with
one page per conversation, entries written in time order.* Reading “the last 50
messages in this conversation” is efficient even with billions of messages
overall. They're designed for very high write volume spread across many
machines. The trade-off: you design the data around the exact questions in
advance, and running them well requires specialist skill.

| Question | Relational | Document | Key-value | Wide-column |
|---|---|---|---|---|
| Everything about E42 | Combine two tables | One read | One read, if keyed by E42 | One read, if keyed by E42 |
| Meetings Leo accepted | Natural | Hard unless planned | Hard unless planned | Hard unless planned |
| Last 50 messages in a chat | Fine with an index | Possible | Possible with a careful design | Designed for this |
| Change a meeting and its invitations together | Natural | Easy if in one document | Limited; check transaction support | Limited |
{: .system-design-table }

Do not replace SQL merely because "the product will scale." Both families can
scale and support transactions, but their boundaries and query capabilities
differ. A NoSQL design that makes one lookup efficient can make an unplanned
cross-record query difficult—like a filing system organized by date that you
suddenly need to search by customer name.

**PM question:** "Which records must be read or changed together, and which
queries will customers actually need?"

**Example decision:** Use a relational database at launch; revisit partitioned
storage only after measured traffic and access patterns justify it.

### Transactions, retries, and conflicting edits

Three concepts solve different problems:

**A transaction** groups database work into one unit. **Atomicity** means its
changes commit together or none do. If creating an event requires an invitation,
we do not want half the required change to survive. *Analogy: a bank transfer.
Money leaves one account and arrives in the other, or neither happens—never
just the first half.*

**Idempotency** means repeating the same logical operation does not repeat its
effect. Suppose the database saves Maya's event but the confirmation is lost.
A timeout only means her app did not receive an answer in time; it does not
prove saving failed. Retrying with the same operation ID lets the backend find
and return the original result instead of creating a second meeting. *Analogy:
pressing a lift's call button five times still brings one lift. Or an order
number: if you phone the restaurant twice about order 118, they don't cook it
twice.*

**Concurrency** is overlapping work. Maya and Leo can both read event version 1.
Maya saves a change, creating version 2. If Leo submits an edit based on version 1,
blindly accepting it can overwrite Maya's work. **Optimistic concurrency**
checks the version before saving and rejects a stale edit so the user can
review or merge it. *Analogy: two people editing printed copies of the same
document. Before you retype your changes into the master, you check whether
someone else updated it since you printed yours.*

Atomicity prevents partial changes. Idempotency prevents repeated effects.
Version checks prevent silent stale overwrites. None replaces the others.

For messaging, preserve a stable client message ID across retries, commit the
message before Accepted, and deduplicate recipient processing too. For Calendar,
use stable operation IDs and version checks. Detailed retry ordering appears in
the [optional deep dives](#optional-deep-dives).

**Try it: Maya presses Send twice after a timeout**

**Scenario:** M7 committed, but the response was lost.

**Reasoning:** The client reuses M7's stable message ID; the backend finds the
original result. It must not create a second visible message. If she intentionally
sends another message, that is a new logical operation with a new ID.

**Decision for E42:** Create the event and invitations together; let Leo change
only his response. Fetch the agenda when opened. We need safe retries, not a
live connection or a new database just to record an RSVP.

**Decision for M7:** Give each message an ID created on Maya's phone, store it
before showing Accepted, and use a live connection only for Leo's devices that
are open. A relational database is enough at launch.

**Phase recap:**

- **What you learned:** how apps ask for work (APIs), how they hear about
  changes (polling through push), how data is arranged (tables, documents,
  keys), and how to make saves safe (transactions, idempotency, versions).
- **What changed:** E42 now has a defined request, records, and retry rule;
  M7 has an ID that makes retries harmless.
- **A question you can now ask an engineer:** “If this request is retried after
  a timeout, what stops it from happening twice?”

## Phase 5: Assemble the architecture

An architecture shows where responsibilities live and how one complete action
passes through them. Start from the basic path; add a component only when a
requirement explains its purpose.

Start with the three boxes you already know: Maya’s phone, the Calendar application, and the database holding E42. Keep event and invitation logic together for now. Hosting can get the request to the application; [the routing map](#getting-a-request-to-the-right-application) explains how when you need that detail.

Now suppose E42 exists, but Leo’s invitation never went out. Saving the meeting was one job; telling Leo was another. What if the application stopped between the two?

### Queues, workers, and streams

Saving an event should not wait indefinitely for an email provider.
A **queue** holds work until a **worker**, a background processor, takes it.
The worker can retry if the provider is temporarily unavailable.

*Analogy: a restaurant's order rail.* The waiter clips the ticket (“send E42's
invitation to Leo”) and goes back to customers. A cook takes the next ticket,
prepares it, and removes it. If the cook is busy, tickets wait; if one dish
fails, the cook can redo it. Each ticket is handled by one cook; once it's
done, it's gone.

Use a queue when work can happen outside the immediate response, needs retry,
or arrives in bursts that workers can process within an acceptable delay.
**Azure Service Bus, Amazon SQS, and RabbitMQ** are options with differing features.

A **stream** is different: it keeps an ordered history that many readers can
read independently and even re-read. The program writing to it is a
**publisher** (or producer); each program reading it is a **consumer**.

*Analogy: a newspaper archive, not a ticket rail.* Each day's paper is added
to the end. The sports desk, the finance desk, and a researcher can each read
the same pages at their own pace. Reading doesn't remove anything, and a new
reader can start from last month.

Here *event* has two meanings. E42 is the Calendar event: the meeting record.
“E42 moved to 11:00” is a change notice. Engineers also call that notice an
**event**; it's the notice that readers find in the stream.

For example, the notice “E42 moved to 11:00” could be read by one consumer that
updates attendees' agendas and another that counts how often meetings are
rescheduled. Neither has to know the other exists. With a queue, whichever
worker took the ticket would be the only one to see it.
**Kafka, Azure Event Hubs, and Amazon Kinesis** are stream options.

Large streams are divided into **partitions**, separate lanes that can be
processed in parallel. Order is reliable *within* a lane, not across lanes.
*Analogy: several supermarket checkout lines—each line is served in order,
but the line beside you may move faster.* That's why teams often put all
notices about one meeting, or one conversation, in the same lane.

| | Queue | Stream |
|---|---|---|
| Analogy | Order tickets on a rail | Newspaper archive |
| After processing | Item is removed | History stays for a set retention period |
| Who reads it | One worker per item | Many independent consumers |
| Good for | “Send this invitation”; “resize this photo” | “Tell every interested system this changed”; replaying history |
{: .system-design-table }

For a simple reminder job, a queue may be enough. Consider a retained stream
when independent consumers or replay are genuine requirements. Retention,
ordering, and duplicate processing still need explicit rules.

### Why the transactional outbox exists

Suppose the backend saves an event and then crashes before adding its invitation
to the queue. The meeting exists, but nobody knows to send the invitation.

A **transactional outbox** stores a "work to publish" record in the same database
transaction as the business change. A publisher later reads that record and
sends it to the queue. If it crashes, the durable record lets it try again.

*Analogy: writing “mail the invitation” on the same receipt the cashier
stamps when you pay.* If the cashier faints right after, the receipt still says
both things happened, and whoever takes over finds the task. A separate
sticky note could be lost.

This solves the gap between saving and publishing. It does **not** promise
exactly-once notification: the publisher may send twice after an uncertain
response. Workers need duplicate-safe processing.

Use this pattern when losing the follow-up work would break a promise.
Do not assume every optional analytics event requires the same reliability
level as a required invitation or message delivery.

### Put Calendar together

At launch, the responsibilities are:

1. The app sends an authorized create request with a stable operation ID.
2. The backend validates input and permission.
3. One transaction commits the event, required invitation records, retry result,
   and outbox work.
4. The backend confirms the save.
5. A publisher and worker process notifications independently.
6. Leo retrieves the current event; his response is stored separately.

When reminders are added, schedule them durably rather than relying on a timer
inside one process. A restart must not silently erase tomorrow's reminders.
Before sending, recheck whether the meeting was changed or cancelled.

### Put messaging together in three stages

The sender encrypts content on the device; the server handles ciphertext,
which is the encrypted representation. Endpoint devices decrypt it.
The [trust section](#protect-users-and-access) explains the product implications.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/message-lifecycle.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/message-lifecycle.svg' | relative_url }}"
alt="Stage one commits the sender's message before Accepted. Stage two attempts delivery and waits for a recipient storage acknowledgment. Stage three lets an offline recipient reconnect and recover retained messages."
loading="lazy" width="900" height="760">
</a>
<figcaption>Figure 6. Follow acceptance, delivery, and reconnect recovery separately.
The server stores ciphertext, not plaintext message content.</figcaption>
</figure>

**Acceptance:** Maya's app sends encrypted content with a stable message ID.
The backend checks membership, assigns a conversation sequence, and commits
the message, retry result, and delivery work. Only then does it return Accepted.
A **sequence** is an ordered position, such as message 41 followed by 42.
It reflects the server's accepted order, not necessarily the order people typed.

**Delivery:** a worker finds Leo's active connection, if one exists, and sends
the message. Leo's app stores it and acknowledges that step. The server updates
the delivery receipt. A **gateway** here is a connection server: it holds
open connections to devices, like a switchboard operator keeping many phone
lines open. It is different from the shared HTTP API-policy role, though
infrastructure may overlap.

**Recovery:** if Leo is offline, retained pending work remains. On reconnect,
his device authenticates and retrieves authorized messages it missed.
The connection's memory is never the only copy of an accepted message.

**PM question:** "Can we trace what the product does after a successful save,
a lost response, an unavailable recipient, and a worker restart?"

**Example decision:** Keep a simple application and relational database at
launch, with recoverable follow-up work. Separate deployments only where their
operating needs justify it.

**Decision for E42:** Add a durable instruction to send the invitation. Maya
can now get *Saved* without waiting for email, and a restart won't quietly
erase that instruction. For the shared-agenda pilot, Leo's periodic checks
read the current authorized state; email delivery is not what refreshes his
open screen. Keep one application for now; the
[full architecture maps](#optional-ownership-and-complete-architectures) are optional.

**Decision for M7:** Store M7 and a “deliver to Leo's phone and laptop” task
together before showing Accepted. A worker delivers to whichever device is
connected; the other copy waits. One application can still do all of this.

**Phase recap:**

- **What you learned:** queues hand work to one worker; streams let many
  readers share a history; the outbox prevents “saved but forgotten” work.
- **What changed:** E42's invitation and M7's deliveries now survive a crash
  between saving and sending.
- **A question you can now ask an engineer:** “If the server restarts right
  after saving, what makes sure the follow-up work still happens—and what
  stops it from happening twice?”

## Phase 6: Find and relieve bottlenecks

A **bottleneck** is the resource or step limiting the system. Adding application
instances will not necessarily help if every instance waits on the same overloaded
database. Measure the symptom and its cause before choosing a technique.

### Start with the problem, not the scaling vocabulary

Suppose Leo says, “Tuesday takes forever to load.” Follow one request before
choosing a fix. If the database reads thousands of unrelated events to find
E42, an **index** helps it find the right records directly. If finding E42 is
already cheap but hundreds of screens repeat the *same safely reusable lookup*,
a **cache** could save repeated work. If Tuesday loads promptly and it's the
email invitation that takes minutes, neither is the first fix: measure the
wait for the email provider. All three reports might reach the PM as
“Calendar is slow.” They lead to different investments.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/slow-diagnosis.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/slow-diagnosis.svg' | relative_url }}"
alt="One complaint, Calendar is slow, branches into three measured causes: the database searches too many records, so add an index; many screens repeat the same safe lookup, so consider a cache; background email waits in a queue, so investigate workers and the provider."
loading="lazy" width="900" height="620">
</a>
<figcaption>Figure 7. Measure where the time goes before choosing a fix. The
same complaint can need an index, a cache, or more background capacity.</figcaption>
</figure>

| Observed problem | Candidate change | What the change does not solve |
|---|---|---|
| Slow event lookup scans many records | Add an index for that question | Does not fix incorrect range logic or all query shapes |
| Many clients repeat the same safe read | Cache the reusable result | Does not make stale data correct |
| One application instance is at capacity | Add resources or more copies of the application | Does not remove a shared database bottleneck |
| Database reads dominate | Improve the query, or add read-only database copies (*read replicas*) | Copies can lag; they can't safely answer every permission or just-saved read |
| Data or writes exceed what one database machine can hold | Split the data across machines (*sharding*) | Does not automatically spread one extremely busy conversation |
| Large attachments consume serving resources | Store files separately and deliver them from nearby locations | Does not replace access control or encryption |
{: .system-design-table }

### Indexing: avoid searching everything

An **index** is an extra lookup structure, like a book's index. Without an
appropriate index, finding a calendar's events may require inspecting many
records. A calendar/time index can narrow the search. *Analogy: finding
“photosynthesis” in a 600-page textbook. Without the index at the back, you
flip every page; with it, you go straight to pages 212–215.*

Use indexes for frequent queries that otherwise do excessive work. They consume
storage and must be updated on writes, so indexing every field is not free—just
as a book with an index for every word would be twice as thick and slower to
revise.
Calendar range logic must still include long events that started before the
requested window but overlap it.

If the query is efficient and the system still cannot handle the measured burst, ask *which resource* is full. More application copies help distribute independent requests; they won't make one slow database lookup fast. *Analogy: opening more checkout lanes helps a busy supermarket, but not if every cashier must call the same manager for a price check.* See [replicas, partitions, and shards](#bigger-machines-more-copies-and-divided-data) when ordinary tuning no longer meets the target.

**Try it: Engineering proposes sharding before launch**

**Scenario:** The product has 1,000 users, no measured bottleneck, and a small team.

**Reasoning:** Ask which requirement cannot be met with the simpler design.
Good indexing and ordinary managed capacity may suffice. Define a load test and
review trigger rather than accepting complexity as insurance without evidence.

### Caching: trade repeated work for freshness obligations

A **cache** stores reusable results closer to the application or user.
**Redis, Azure Managed Redis, Amazon ElastiCache, and Memcached** are options.
*Analogy: a sticky note with a colleague's phone number on your monitor.* It's
faster than looking them up in the company directory each time, but if they
change numbers, your note is wrong until you update it.

In **cache-aside**, the application checks the cache first. On a miss, it
queries the database and stores the result for later requests.
A **TTL**, or time to live, limits how long a cache entry remains eligible—like
writing “check again after Friday” on the sticky note.

For Calendar, a repeated free/busy query might be cacheable if some delay is
acceptable. An exclusive room reservation still requires an authoritative
check; a cached "free" result is a suggestion, not a reservation guarantee.

For messaging, approximate presence and device-to-gateway routing are candidates.
Accepted messages must not exist only in a disposable cache.

Use a cache when repeated work is expensive and the freshness rules permit it.
Avoid caching blindly for every read: updates and permission revocations require
safe invalidation or bypass. A short TTL is not enough if a former attendee
must lose access immediately.

A **cache stampede** occurs when many misses trigger the same expensive fetch.
*Example:* 500 employees open the company all-hands calendar at 8:59. The cached
copy expired at 8:58, so all 500 requests miss and hit the database at once.
*Analogy: a shop opening its doors to a queue—everyone rushes the same shelf.*
Engineering can let the first request fetch while the other 499 wait for its
answer (combining identical requests), stagger expiry times so copies don't all
expire together, and cap how many requests reach the database at once.
The [optional cache race](#optional-cache-correctness)
shows why invalidation needs more than a slogan.

**Try it: The cache says a meeting room is free**

**Scenario:** Another user booked it moments ago.

**Reasoning:** The cache can support a suggestion, not an exclusive reservation.
Confirm the booking through an authoritative coordinated check. Decide how
to explain the conflict. Faster stale reads do not justify double-booking.

**First time through?** [Continue to failure and recovery](#phase-7-design-for-failure-and-trust).
The rest of this phase is useful when large files load slowly or background jobs pile up.

### Object storage and CDNs: different responsibilities

**Object/blob storage** holds large files, such as images and attachments.
**Azure Blob Storage, Amazon S3, and Google Cloud Storage** are examples.
The database can hold an attachment reference instead of the whole file.
*Analogy: a library catalog card says “shelf 7B”; the book itself sits on the
shelf.* The database is the catalog; object storage is the shelving.

A **CDN**, or content delivery network, keeps copies of suitable content in
many locations near users. It can reduce delay and the load on the **origin**,
the main place the content comes from. **Azure Front Door, Amazon CloudFront,
and Cloudflare** offer relevant capabilities. *Analogy: a publisher prints books
centrally (the origin) but stocks popular titles in local bookstores, so
readers don't wait for shipping.*

The distinction matters for privacy. The Calendar logo can be copied to every
location freely. A photo Maya sends Leo with M7 must not be readable by anyone
who guesses its address. Object storage keeps the file; a CDN accelerates
permitted delivery. Private files still need scoped authorization and cache
rules. Messaging attachments should be encrypted on the client, with the
reference and decryption key carried inside the encrypted message. Remove
abandoned uploads.

### Queues cannot absorb unlimited demand

A **backlog** is unfinished work. Queue length tells us how much is waiting;
queue age tells us how long users have waited. A thousand slow jobs may be
worse than ten thousand quick ones.

**Backpressure** slows or rejects new work when downstream capacity is exhausted.
If delivery workers can process 100 jobs per second and 200 arrive continuously,
the queue grows until a limit is reached. A queue buys time for a burst; it
cannot solve sustained overload. *Analogy: a waiting room absorbs a morning
rush at a clinic, but if patients arrive twice as fast as doctors see them all
day, the room overflows. Eventually the clinic must say “come back later.”*

Delay Calendar invitations or drop optional typing updates before sacrificing
core saving. If durable acceptance is unavailable, return a retryable failure
rather than false success.

**Try it: Notifications are slow, but saves are fast**

**Scenario:** A worker processes 100 jobs/second while 200 arrive continuously.

**Reasoning:** The backlog grows. Adding API instances alone does not solve
worker capacity. Inspect queue age, provider limits, and processing time.
Scale the right work, bound the backlog, and expose notification delay honestly.

**PM question:** "Which user journey is affected, what resource is limiting it,
and what new cost or failure mode will this proposed fix introduce?"

**Example decision:** Index the measured slow query before adding a cache;
separate connection capacity from message-processing capacity before adding gateways.

**Decision for E42:** If tracing the slow agenda shows a scan of unrelated
meetings, test an index with the same users and query. Leave caching and
splitting the database out unless a bottleneck remains.

**Decision for M7:** If photo messages slow delivery, store photos separately
and send Leo a small encrypted reference. Don't put accepted messages only in
a cache.

**Phase recap:**

- **What you learned:** an index speeds a search, a cache reuses answers, a
  CDN delivers files from nearby, and a queue only buys time.
- **What changed:** each “it's slow” complaint now leads to a measurement
  before a purchase.
- **A question you can now ask an engineer:** “Which resource is actually full,
  and what new risk does the proposed fix introduce—especially stale data?”

## Phase 7: Design for failure and trust

Failure is ordinary: devices lose signal, processes restart, dependencies slow
down, and data can be corrupted. Good design explains what customers see and
how the product recovers.

### Three failure stories to understand first

**1. The application fails before saving.** No commit occurred. The client
keeps pending work and can retry. Do not show confirmed success.

**2. Saving succeeds, but the reply is lost.** The client sees a timeout and
does not know the result. It retries with the same operation ID. The backend
returns the stored outcome rather than repeating the effect.

**3. The recipient is offline.** Messaging can preserve accepted work while
delivery waits. Calendar can preserve a saved event while notifications lag.
The interface should explain the distinction.

A **single point of failure** is a component whose failure alone stops a
required journey. *Analogy: a house with one door—if the lock jams, nobody
gets in or out.* **Failover** transfers responsibility to a replacement, like
a backup generator starting when the power fails.
Several application instances help only if storage, configuration, and other
shared dependencies are also protected.

**Graceful degradation** preserves a safe subset of the product. *Analogy: during
a power cut, emergency lighting keeps the stairs lit even though the elevators
stop.* Losing typing indicators is preferable to losing accepted messages.
Showing last-downloaded Calendar events can help offline, provided the app
labels them appropriately.

### Retries need limits

A **timeout** sets how long a caller waits. A **retry** repeats an attempt after
an uncertain or temporary failure. Idempotency makes the logical effect safe;
retry timing prevents the recovery attempt from overwhelming the system.

Picture calling a restaurant that's swamped on a Friday night.

- **Exponential backoff:** wait progressively longer between attempts—1 second,
  then 2, 4, 8. *Calling back every five seconds keeps the line busy for everyone;
  waiting longer each time gives the staff breathing room.* If an invitation
  provider is temporarily overloaded, immediate repeated requests can worsen
  the problem.
- **Jitter:** add a small random variation to those waits. *If a radio station
  says “call at exactly 9:00,” the switchboard melts. If everyone calls
  sometime between 9:00 and 9:05, it copes.* After an outage, jitter stops
  thousands of phones retrying in the same instant. It addresses synchronized
  traffic, not duplicate effects; operation IDs address those.
- **Circuit breaker:** temporarily stop calling a dependency that keeps failing,
  then test occasionally whether it has recovered. *Like the breaker in your
  home's electrical panel, it cuts off a faulty circuit so the rest of the
  house keeps working.* If the invitation provider repeatedly fails, hold its
  work while Calendar saves remain available.
- **Bulkhead:** isolate resource pools so one failing workflow does not exhaust
  everything. *Ships are divided into sealed compartments so one leak doesn't
  sink the vessel.* Reminder workers should not consume all capacity for saving events.
- **Dead-letter queue:** hold repeatedly failing jobs for investigation and
  controlled replay rather than looping forever. *Like a post office's
  undeliverable-mail desk.* A malformed invitation may never succeed just by
  retrying; alert an owner to correct or resolve it instead of letting it block
  healthy work.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/retry-timing.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/retry-timing.svg' | relative_url }}"
alt="Three timelines of many clients retrying after an outage. Immediate retries arrive in tall synchronized spikes. Exponential backoff spaces attempts further apart but clients remain synchronized. Backoff with jitter spreads attempts into a low, even flow the recovering service can handle."
loading="lazy" width="900" height="620">
</a>
<figcaption>Figure 8. Backoff reduces how often each client retries; jitter stops
clients retrying together. Neither prevents duplicate effects—operation IDs do.</figcaption>
</figure>

These patterns fit recurring dependency failures and overload risks. They do
not justify silently abandoning required work. Define retry limits, ownership,
alerts, and the user-visible state when progress stops.

### Reconnect without losing or inventing history

A **cursor** is a marker of synchronization progress: "I have applied changes
through position 40." **Replay** retrieves retained work after that position.
A **snapshot** is a current view used as a starting point or full refresh.

*Analogy: reading a novel.* The cursor is your bookmark. Replay is reading the
chapters after the bookmark. A snapshot is getting a fresh copy of the whole
book when the old one is lost—or when the library no longer keeps the pages
you missed.

**Example:** Leo's phone goes offline on Friday with its bookmark at message 40
in his chat with Maya. Over the weekend, messages 41–58 arrive, including M7.
On Monday his phone reconnects and asks, “Send me everything after 40.” It
saves 41–58, then moves its bookmark to 58. If the connection drops after
saving 41–50, it asks again from 50—and safely ignores any message it already has.

Leo's messaging device reconnects and asks for authorized messages after its
stored progress. It stores each message safely before advancing its cursor.
Duplicates are possible during recovery, so it recognizes IDs it already processed.

Calendar similarly needs changes since its last progress marker, including
deletions. Otherwise a cancelled meeting can remain on an offline agenda forever.
If the server no longer retains the required history, the client performs a
full resync while preserving its unsent local edits separately.

**APNs** (Apple Push Notification service) and **FCM** (Firebase Cloud Messaging)
can notify or wake supported mobile apps. Their notification is not proof that
the app retrieved or stored the actual update. Use application acknowledgments
for that promise.

Keep a recovery copy and test restoring E42. A running replica can take over if a machine fails, but it can also copy an accidental deletion; it isn't a substitute for a backup (see [Figure 2](#where-the-software-actually-runs-in-plain-words)). Set [regional recovery objectives](#distinguish-levels-of-failure) when deciding how much downtime or data loss customers can tolerate.

### Protect users and access

Start with whose data it is and who may act on it:

- Calendar needs owner, editor, reader, and free/busy-only roles.
- Messaging needs authorized conversation members and devices.
- **Least privilege** gives each identity only the permissions it needs. *A
  cleaner's key opens the offices, not the safe.*
- **Tenant isolation** prevents one organization's users from accessing another's
  data. A **tenant** is one customer organization. *Like apartments in one
  building: shared walls and plumbing, but your key doesn't open a neighbor's door.*
- **Revocation** removes access, such as when a device is lost or an attendee
  is removed. *Like collecting an employee's badge on their last day.*

Permissions must remain valid at the operation's authoritative boundary.
A stale cached membership list must not authorize a new send.
**Credential rotation** replaces secrets or keys according to a defined process,
like changing the office locks on a schedule; it is not simply telling users
to choose stronger passwords.

Three encryption terms protect different things:

| Term | What it protects | Where that protection stops | Analogy |
|---|---|---|---|
| In transit | Data travelling across a protected connection, such as HTTPS | Receiving systems may still read it | An armored truck between banks |
| At rest | A stolen storage disk should not reveal readable records without the keys | An application with permission to decrypt the records may still read them | A locked filing cabinet |
| End-to-end encryption (E2EE) | Only authorized endpoint devices can decrypt the content | Metadata can remain visible; devices and backups still need protection | A letter only the recipient can unlock |
{: .system-design-table }

**Metadata** is data *about* the content rather than the content itself: who
messaged whom, when, how often, and the message size. *Analogy: a sealed
envelope still shows the sender, recipient, and postmark.* With E2EE, the server
can't read M7's words, but it may still know that Maya messaged Leo at 9:58.
That is why privacy reviews ask about metadata, not only content.

For our messaging example, E2EE is a product requirement from the start.
It changes search, moderation, attachments, backups, device recovery, and
membership removal. Do not promise ordinary server-side plaintext search
while also promising the server cannot decrypt content.

Use reviewed protocols and specialist security review, not a custom PM-designed
cryptographic mechanism. A removed member cannot be made to forget plaintext
already received; future access and keys are the enforceable boundary.

**Rate limiting** bounds activity, such as sends per minute or expensive queries.
*Analogy: a theme-park ride lets a fixed number of people on per run.* When a
client exceeds the limit, HTTP APIs return `429 Too Many Requests`, which
means “slow down and try again later,” often with a suggested wait.

*Example:* a hijacked account starts sending 500 messages a minute. A limit of,
say, 60 per minute (illustrative) slows the damage; Maya's normal chatting never
comes close. The product decision is the wording: “You're sending messages very
quickly. Please wait a moment,” rather than a silent failure. Persistent
channels such as WebSockets need equivalent behavior. Limits should reflect
work: a broad free/busy query across 50 people costs more than retrieving one
meeting. Add block/report flows and abuse investigation; a rate limit alone
does not prevent harmful behavior.

**Try it: The product promises private messaging and server-side search**

**Scenario:** The server is not supposed to have content-decryption keys.

**Reasoning:** Ordinary server-side plaintext indexing contradicts that promise.
Consider client-side search or a separately reviewed privacy design, explain
limitations, and involve security specialists. Do not quietly weaken E2EE.

**PM question:** "What does the user see during failure, what survives, and
which privacy promises constrain features we might otherwise build?"

**Example decision:** Preserve Calendar pending edits offline; never silently
confirm unsaved work. Keep messaging acceptance and recipient delivery separate,
and include device revocation in the initial privacy design.

**Decision for E42:** On a missing reply, keep Maya's edit pending and check
the original save; don't create another meeting. If Leo loses access while
offline, recheck permission before sending him new changes. We don't need to
promise that removing access erases a copy he already received.

**Decision for M7:** If Leo's laptop is reported lost while M7 is still waiting
for it, revoke the laptop and stop delivering to it; his phone still receives
M7. If Maya's retry arrives after a dropped connection, the stable ID means Leo
sees M7 once.

**Phase recap:**

- **What you learned:** failures are normal; retries need spacing and limits;
  reconnecting devices resume from a bookmark; security separates identity,
  permission, encryption, and metadata.
- **What changed:** E42 and M7 now have defined behavior after a lost reply,
  an outage, a disconnect, and lost access.
- **A question you can now ask an engineer:** “What does the user see while this
  is failing, what is guaranteed to survive, and who gets alerted?”

## Phase 8: Defend and evolve

Explain a choice as **need -> requirement -> choice -> alternative -> cost ->
validation**. This turns a diagram into a defensible product decision.

### Write an annotated decision record

**PM:** “For the pilot, Maya needs to know her meeting is saved, and Leo must
be able to retrieve it. Does Save have to wait for the email invitation?”

**Engineer:** “No. We can save the event and the instruction to send the
invitation together. A worker can send it later. If email is delayed, E42
will still be there when Leo opens his agenda.”

**PM:** “Let's do that. Confirm the save, but don't say Leo has been notified.
Test a restart between saving and sending before we expand. If invitations
arrive too late to be useful, investigate the delivery delay—not the Save button.”

Here is a hypothetical Calendar launch decision:

| Field | Example reasoning |
|---|---|
| User need | Maya and Leo need dependable shared scheduling |
| Scope | Non-recurring events, invitations, retrieval, and attendee responses |
| Required promise | Confirm only committed saves that survive the defined single-node loss; enforce access; do not silently overwrite stale edits |
| Choice | One modular application, relational storage, stable operation IDs, version checks, and recoverable notification work |
| Alternative | Independent event, invitation, and permission services |
| Why not now | Extra network coordination and operating work are not justified by launch scale or team structure |
| Cost accepted | Notification delay is separate from saving; conflict handling adds a user interaction |
| Validation | Test lost replies, duplicate retries, conflicting edits, permission removal, worker restarts, and retrieval of confirmed saves after loss of the database node handling writes |
| Shared-agenda pilot extension | Poll every two seconds while open; validate that at least 99 of 100 eligible changes appear within five seconds of save confirmation |
| Review trigger | Measured query bottlenecks, different team ownership, or unmet reliability targets |
{: .system-design-table }

For messaging, a corresponding record might choose a WebSocket-capable connected
path, encrypted content, durable acceptance, offline replay, and separate delivery
receipts. It should not promise voice/video or unlimited groups just because text
delivery works.

### Roll out with reasons to continue or stop

A **pilot** exposes a limited, representative group to the product.
A **release gate** is evidence required before broader exposure.
A **rollback** returns to earlier code; it is safe only if that code can still
handle the data already written. *Analogy: you can return to last year's form,
but only if it still has boxes for the information people have started
providing.* Otherwise disabling a feature and reconciling data may be safer.

Test more than the happy path:

- Save succeeds but the response disappears.
- A client repeats the same operation.
- A recipient disconnects and reconnects.
- A permission changes while work is pending.
- A worker or application instance restarts.
- Traffic reaches the expected peak.
- The storage failure named in the durability promise occurs.

Stop for confirmed unauthorized exposure or acknowledged-write loss.
For the shared-agenda pilot, use the [freshness target from Phase 2](#phase-2-define-quality-and-correctness).
Suppose 98 of 100 eligible changes appeared within five seconds of save
confirmation, one appeared after eight seconds, and one never appeared.
That's **98 out of 100**, below the target of 99. Pause expansion and trace
the two misses before inviting more users. Dropping the missing update would
hide precisely the experience the pilot is meant to catch.

A passing batch of 100 is evidence, not proof of sustained 99% reliability.
Before expansion, agree an observation period and sufficient volume with
engineering and include representative devices, networks, peak periods, and
failure conditions. Continue monitoring after release. Passing the freshness
check does not waive the access, retry, or data-preservation tests.

**Observability** is the ability to understand a running system from evidence.
Three kinds of evidence answer different questions. Take one complaint: **“Leo
never got the invitation to E42.”**

- A **metric** is a number tracked over time, such as “invitations sent per
  minute” or “oldest waiting invitation.” *Analogy: a car's dashboard.* It shows
  that something changed: invitation delays jumped at 9:05 for everyone.
- A **log** is a timestamped note written when something happens. *Analogy:
  a ship's logbook.* It explains a specific case: “9:06:12, E42 invitation to Leo
  rejected by email provider: mailbox full.”
- A **trace** follows one request through every component, with timings.
  *Analogy: a parcel's tracking history.* It shows where the time went: E42 saved
  in 80 milliseconds, then waited four minutes in the queue before a worker took it.

A PM typically asks for **metrics** to know whether customers are affected and
how widely, and asks engineering to use **logs and traces** to find out why.
Agree which metrics define a healthy launch *before* the pilot starts.

Measure user outcomes too: successful scheduling without corrective rework,
or reliable message delivery. Do not log private payloads to make debugging easier.
See [product success metrics]({% post_url 2026-11-25-product-success-metrics %})
for outcomes and guardrails, and
[Agile and Scrum]({% post_url 2026-11-22-agile-scrum-execution-product-managers %})
for turning the decision into delivery slices and release ownership.

### Grow from evidence

| Stage | Calendar | Messaging |
|---|---|---|
| Initial coherent product | Simple events, relational storage, safe retries, permissions | Connected text, encrypted content, durable acceptance, offline recovery |
| Measured growth | Targeted indexes/cache, reminder workers, bounded recurrence | More connection capacity, delivery workers, justified partitioning |
| Regional expansion | Explicit data ownership and cross-region recovery | Conversation ownership, cross-region durability, controlled failover |
{: .system-design-table }

Price the actual work. Messaging cost per recipient-device delivery reveals
fan-out hidden by cost per send. Include storage, extra copies, network egress
(outbound transfer), support, and always-on capacity.

If latency improves 30% while cost doubles, ask whether the customer outcome
improved enough to justify the investment. Beating an already adequate target
is not automatically product progress.

**PM question:** "What evidence justifies this design today, and what new
evidence would make us choose differently?"

**Phase recap:** We have an owned decision record, pilot, stop conditions, and
review triggers. You have completed the beginner path. Next, see how the same
reasoning sounds in an interview.

## Use the framework in a PM interview

In a PM system design interview, you are usually asked to design a familiar
product—“Design a calendar,” “Design a chat app,” “Design a food-delivery
tracker”—in 45 to 60 minutes. You are **not** expected to produce an engineer's
blueprint. Interviewers typically want to see whether you can:

- **Structure an ambiguous problem** instead of jumping to technology.
- **Keep the user at the center** of each decision.
- **Make and explain trade-offs**, including what you'd defer.
- **Collaborate credibly with engineering**: know what to ask, and admit what
  a specialist would decide.
- **Name the risks** that would break customer trust.

Expectations vary by company and role; a technical PM role may probe deeper.
The approach below is a practical structure, not an official rubric.

### A time plan for 45 minutes

| Minutes | Phase | What you do |
|---|---|---|
| 0–5 | 1. Clarify | Ask who the users are, the core journeys, and what's out of scope |
| 5–10 | 2. Quality | State two or three promises and what must never be wrong |
| 10–15 | 3. Scale | A rough estimate that changes a decision, with stated assumptions |
| 15–30 | 4–5. Contracts, data, architecture | Draw the simple path; trace one action end to end |
| 30–40 | 6–7. Bottlenecks and failure | Pick the riskiest failure and the most likely bottleneck |
| 40–45 | 8. Defend | Summarize choices, what you deferred, and what would change your mind |
{: .system-design-table }

**Analogy:** treat it like a guided house tour, not a list of building materials.
Walk the interviewer through rooms in a sensible order, explaining why each one
exists, before discussing the plumbing.

### A condensed mock interview: “Design a shared calendar”

**Interviewer:** “Design a calendar app like Google Calendar.”

**Candidate:** “Before designing, I'd like to clarify scope. Is this for
individuals, teams in a company, or both? Should I include room booking? I'll
propose a launch scope: people create one-off meetings, invite others, and
attendees respond. I'll leave recurrence, rooms, and video calls for later.
Does that work?”

> *Why it works:* the candidate narrows an enormous product into a decision they
> can complete, and invites correction.

**Interviewer:** “Sounds good. What matters most?”

**Candidate:** “Three promises. A confirmed save must not disappear. People see
only meetings they're allowed to see. And a lost confirmation mustn't create
duplicates. Speed matters, but losing or leaking a meeting is worse than a
slightly slower screen.”

> *Why it works:* promises before technology, and a clear priority order.

**Interviewer:** “How much traffic?”

**Candidate:** “Assume a million daily users who open their agenda 20 times a
day: about 230 reads a second on average. Most of that traffic probably lands
around 9 a.m., so I'd plan and test for several times the average. Writes are
much lower. This tells me it's a read-heavy product, so fast agenda loading is
the main capacity concern.”

> *Why it works:* the estimate leads to a design conclusion; assumptions are stated.

**Interviewer:** “Walk me through creating a meeting.”

**Candidate:** “The app sends a create request with a unique ID. The backend
checks permission and stores the meeting and invitations together in a
relational database—they're closely related, so that fits. Only then does it
confirm. Sending email invitations happens in the background through a queue,
so Save doesn't wait for the email provider. If the confirmation is lost, the
app retries with the same ID and gets the original result rather than a duplicate.”

**Interviewer:** “What would you do if the agenda gets slow?”

**Candidate:** “First find out where the time goes. If the database is searching
too much, an index on calendar and date range. If many people repeatedly load
the same shared calendar, a cache—but not for permission checks or room
bookings, where stale data could cause harm.”

**Interviewer:** “Should updates be real-time?”

**Candidate:** “It depends on the use. For a personal agenda, loading fresh data
on open is enough. For a shared team calendar people keep open, I'd want to
know how stale is acceptable. If a few seconds is fine, periodic checks are
simplest; if it must be instant, a server-push feed. I wouldn't start with
WebSockets because calendar viewers mostly receive updates; they don't have an
ongoing two-way conversation.”

**Interviewer:** “What would you launch first, and what would change your mind?”

**Candidate:** “One application, a relational database, background
notifications, and safe retries. I'd pilot with a small group, watch save
success, invitation delay, and duplicate rate, and revisit the architecture
only if measurements show a bottleneck or teams need to ship independently.”

### Weak versus strong answers

| Moment | Weak answer | Stronger answer |
|---|---|---|
| Opening | “I'll use microservices, Kafka, and Cassandra.” | “Who are the users, and what is the core journey we must get right?” |
| Scale | “It needs to handle billions of users.” | “At about 230 reads a second, an ordinary database is likely fine; I'd test the 9 a.m. burst.” |
| Real-time | “Everything should be real-time.” | “How stale can this screen be before it harms someone?” |
| Failure | “We'll have high availability.” | “If the confirmation is lost, the app shows *Checking* and retries without duplicating.” |
| Closing | Lists every component again | States what was deferred and the evidence that would change the decision |
{: .system-design-table }

### When you don't know something

You will be asked about something you haven't studied. Honesty plus product
reasoning is far stronger than bluffing:

- *“I'm not sure which database engine is best here. The product requirement
  is that a meeting and its invitations are saved together or not at all;
  I'd ask engineering which option guarantees that at our scale.”*
- *“I don't know the details of that protocol. What I'd want to confirm is
  what happens to the user's message if the connection drops halfway.”*
- *“I'd defer that choice to the security team, but I'd make sure the product
  doesn't promise private messages and server-side search at the same time.”*

### Practice prompts with first questions

| Prompt | Three useful first questions |
|---|---|
| Design a ride-sharing app | Riders, drivers, or both at launch? How fresh must the driver's location be? What happens if two riders are matched to one driver? |
| Design food-delivery tracking | Who sees the tracker: customer, restaurant, courier? What delay is acceptable for location? What must happen when an order is cancelled mid-delivery? |
| Design a news feed | Is the feed chronological or ranked? How quickly must a new post appear for followers? What happens when someone with millions of followers posts? |
| Design file sharing | Personal, team, or public sharing? What happens when two people edit the same file? How quickly must access removal take effect? |
{: .system-design-table }

For each prompt, answer the eight phases in a single page before checking any
reference architecture. Then ask: which promise did I prioritize, and what did I defer?

## Practice with model reasoning

**A departure board, not a chat.** A station displays platform changes to passengers. Only the dispatcher edits the schedule. The team proposes WebSockets because the board needs “real-time” updates. What would you ask before agreeing? What should passengers see if the connection drops?

**One defensible answer:** Find out how late a change can appear without sending someone to the wrong platform. If a periodic check meets that need at the expected number of screens, start there. If changes must arrive promptly, a one-way feed can push updates; the dispatcher can submit edits separately. A WebSocket could work, but two-way traffic on each display isn't the requirement. On disconnect, mark the board as out of date and retrieve the current schedule when it reconnects. A live connection alone can't establish freshness.

**Try a different product: an expense claim.** An employee taps Submit, loses
the connection, and taps Submit again. What should the screen say, and what
should the PM ask engineering to prevent?

**One defensible answer:** Show “Checking whether your claim was submitted,”
not “Failed.” The first claim may already exist. Ask engineering to recognize
both attempts as the same submission and return the original claim number if
it exists. The employee should end up with one claim to track, not two claims
waiting for approval.

## Optional deep dives

These sections preserve implementation nuance without making it a prerequisite
for understanding the framework. They are useful for interview follow-ups or
engineering reviews. Read the one connected to your current question.

### Optional: senior-PM decision exercise

**Scenario:** A shared-scheduling pilot is growing. Dispatchers report that a
five-second delay can leave staff following an old room assignment. They ask
for updates within one second; sales also wants a second region. You have six
weeks, the current small team, and a monthly operating budget of $4,000.

The following are **fictional planning estimates**, not provider prices,
benchmarks, or proof of feasibility. Assume the team's estimate includes
testing and rollout; challenge that assumption before committing.

| Option | Proposed scope | Estimated effort and monthly cost | Open question |
|---|---|---|---|
| A. Keep polling | Current region; retain the five-second promise | Two weeks; $2,000 | Is the existing delay safe for the dispatch workflow? |
| B. Add SSE | Current region; target 99% of eligible updates within one second | Four weeks; $4,000 | Can the whole path meet the target under bursts and reconnects? |
| C. Expand regionally | One-second target plus a second region and preservation of confirmed writes after regional loss | Twelve weeks; $9,000 | Which cross-region coordination and recovery design can deliver those promises? |
{: .system-design-table }

**Your decision:** What would you launch, defer, and refuse to trade away?
What evidence would change your answer? How would you migrate existing clients
and respond if the new path failed?

**One defensible answer:** First validate the dispatch complaint: which actions
depend on the room assignment, and what harm does stale information cause?
Until validated, do not turn "one second" into a contractual commitment. If
the stricter need is confirmed, take B into a gated pilot in the current region,
not a full launch based on the estimate. It fits the stated constraints but
uses the whole operating budget; check load growth, staffing, and contingency
before approving expansion. If it fails those checks, renegotiate scope, time,
or budget rather than pretending all constraints can hold.

Defer C and make the regional boundary explicit to sales. A second region is
not just another deployment when it must preserve confirmed writes after a
regional loss. A is cheaper, but it is not an acceptable final answer if the
five-second experience is demonstrably unsafe. None of the options may quietly
weaken authorization, duplicate-safe saves, or the current single-node
preservation promise.

For migration, add the feed alongside existing retrieval; keep older clients
working and enable the new path for a limited cohort. Reconnect must fetch
current authorized state, not assume the feed contains everything missed.
Test compatibility before rollout. If SSE fails, disabling it and returning
to polling may preserve access to the agenda, but it no longer meets the
one-second promise: label the degraded experience, pause expansion, and provide
a safe dispatch fallback. Do not call that a successful rollback just because
the screen still loads.

Revisit the choice after measuring end-to-end freshness, missed updates,
reconnect behavior, operating cost at expected growth, and dispatch errors.
Regional expansion needs its own funded decision and tested recovery plan.
The senior-PM task is to negotiate a feasible set of promises, not select the
most elaborate diagram.

### Understand percentiles with a small example

Suppose we sort the response times of 100 measured saves from fastest to slowest.
If the 95th finishes within 300 milliseconds, at least 95% finish within that
threshold. This is **p95 latency**. The slowest five can still be much slower.

**p50** describes the median; **p99** looks farther into the slow tail. An improved
average can hide a poor experience for a smaller group.

Define where the clock starts and stops. Leo opens this week's calendar. The
service might return the events quickly while his phone still takes a second to
show them. Time the screen to understand Leo's complaint; time the service's
part separately to find out where to investigate.

An **SLI**, or service-level indicator, is the measurement. An **SLO**, or
service-level objective, is its target. An **SLA**, or service-level agreement,
is a contractual commitment and may specify consequences for missing it.

Think: actual delivery success is an indicator; "at least our agreed target"
is an objective; a customer contract containing that promise is an agreement.

### Use a larger scenario only to challenge the design

Now imagine 100 million daily messaging users sending 40 messages each:
4 billion submissions per day, about 46,296 per second on average. An assumed
3x peak is about 138,889 per second.

Three recipient-device attempts per submission create roughly 416,667 attempts
per second at that peak, before retries. At 1 KB per submission, logical ingress
is about 4 TB per day. Retaining all of it for 30 days would be about 120 TB
before extra copies and overhead.

These numbers expose future questions; **they do not establish the capacity of
our simple launch design**. Do not add a fleet of services solely because a
hypothetical mature product has many users.

### REST and GraphQL: how an API presents information

**REST** is an architectural style commonly used for resource-oriented HTTP
APIs. A resource is something the API identifies, such as event E42.
A client retrieves or changes it through defined operations.

Use a REST-style API when clear resource operations fit the workflows. Calendar
creation, editing, and retrieval are straightforward examples. It can be a
sensible starting point without adding a separate query language.

**GraphQL** lets a client request selected fields through a typed schema: a
description of available data and relationships. A Calendar screen could ask
for event titles and attendee responses without unrelated details.

Consider GraphQL when several clients need different combinations of connected
data and managing those combinations through separate endpoints has become
awkward. It is optional, not a prerequisite for a modern app. Flexible queries
also need authorization, complexity limits, and efficient database access.

**N+1 reads** occur when one query retrieves a list and an additional query runs
for every item. Fifty events can become 51 database reads. This can happen
behind either API approach; changing the API label does not automatically fix it.

### Webhooks: notify another backend

A **webhook** is an event-triggered request from one backend to another.
An authorized scheduling integration can register a receiving address so the
Calendar service can notify it when an event changes.

Use webhooks for backend integrations that need change notifications without
repeated checks. They differ from WebSockets: the receiver is typically another
service, not an ongoing conversation with a user's screen.

The receiver may be down, so retries and duplicate notifications are normal
design concerns. Verify the sender, restrict subscriptions, and process retries
safely. A notification may be only a hint to fetch current state.

REST/GraphQL, WebSockets, and webhooks are not four equivalent alternatives:
the first two shape APIs, WebSockets provide a live communication protocol,
and webhooks describe an integration pattern. A product can use several together.

### Getting a request to the right application

When Maya opens a service name, the network needs an address:

- An **IP address** identifies a network endpoint.
- A **port** identifies a service endpoint there.
- **DNS**, the Domain Name System, resolves names into records used to reach
  the service. It is an address lookup, not a proxy through which every later
  request passes. Cached answers can delay routing changes.

Next, several supporting responsibilities may appear:

| Component | Problem it addresses | Example and reason to defer |
|---|---|---|
| Reverse proxy | Give clients a front door while routing to backend servers | Route Calendar requests and terminate TLS; a hosting platform may already provide it |
| Load balancer | Distribute traffic across healthy application instances | Send requests to one of several copies; extra copies matter only if shared dependencies are protected |
| API gateway | Apply shared API policy such as quotas and routing | Useful across APIs/clients; unnecessary duplication if the platform already handles the requirement |
| Web application firewall (WAF) | Filter common malicious web traffic | Helpful at an internet-facing edge; does not understand every product-specific abuse case |
{: .system-design-table }

A **forward proxy** acts on behalf of clients, such as a corporate network's
outbound proxy. A **reverse proxy** acts in front of servers. One product can
combine reverse proxy, load balancing, and API policy, so the diagram is not an
instruction to buy three separate services.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/request-path.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/request-path.svg' | relative_url }}"
alt="DNS lookup finds a service endpoint. HTTPS traffic then passes through edge routing and policy to an application instance and authoritative storage."
loading="lazy" width="900" height="960">
</a>
<figcaption>Figure 9. Read this as a map of responsibilities. Small products may
combine several boxes through managed hosting rather than deploy each separately.</figcaption>
</figure>

An API gateway can validate an identity, but the application must still check
whether Maya can edit event E42. TLS can end at the edge and be re-established
internally; engineering must define which network segments and systems are trusted.

### A service is not necessarily a separate deployment

A **service** is a capability, such as managing events. An **instance** is a
running copy. Event and reminder capabilities can be modules in one application.

A **modular monolith** deploys those modules together. This can simplify
development, testing, and transactions for a small team.

**Microservices** deploy capabilities independently. Consider them when teams
need independent ownership, release cycles, or scaling. The trade-off is more
network calls, coordination, monitoring, and failure handling. Microservices
are not a maturity badge.

Calendar can start with event, permission, and reminder modules together.
Messaging may eventually separate live-connection gateways from delivery
workers because connections and processing scale differently. That separation
needs evidence, not just a large-company diagram.

### Bigger machines, more copies, and divided data

**Vertical scaling** gives one node more CPU, memory, or storage capacity.
It is often operationally simple, but has a finite ceiling and can be costly.

**Horizontal scaling** adds nodes or application instances. It fits work that
can be distributed, such as independent Calendar requests. Shared state and
coordination still need a plan.

**Replication** maintains copies of data. A **read replica** may serve permitted
reads, reducing load on the primary database. With asynchronous replication,
updates reach the copy later, so reads can be stale. Do not send Maya's
immediate post-save read to a lagging copy if the product promises her latest edit.

**Sharding** divides subsets of records across storage nodes. Calendar records
might be grouped by calendar or tenant; messages by conversation. A **tenant**
is an account or organization whose data must be isolated from others.

Choose a shard or **partition key** from access patterns and traffic distribution.
One very busy calendar or group can create a **hotspot** even if other partitions
are quiet. Moving to more partitions does not by itself split that key's work.
Some table partitioning only organizes data within one machine; it is not
necessarily distributed sharding.

**Vertical partitioning** separates fields or payloads, not bigger machines.
For example, avoid fetching a large event description for a compact agenda list.
**Denormalization** duplicates or precomputes a read view, such as attendee
agendas. It can make reads cheaper but creates extra updates and stale-copy risk.

**Use more complex distribution when** measurement shows the simpler design
cannot meet capacity or resilience needs. **Defer it when** better queries,
indexes, or a larger managed instance are enough.

### Distinguish levels of failure

| Failure boundary | Meaning | Design implication |
|---|---|---|
| Process or machine | One application or server stops | Replaceable instances and durable storage |
| Availability zone | A provider-defined isolated infrastructure location fails | Zone-aware deployment and a validated data-preservation plan |
| Region | A broader geographical service area becomes unavailable | Separate regional recovery, replication, routing, and ownership decisions |
| Logical damage | A bug deletes or corrupts records | Backups and tested restore/reconciliation; replication can copy the damage |
{: .system-design-table }

An **RPO**, or recovery point objective, is the tolerable window of committed
data loss. A five-minute RPO permits a recovery point up to five minutes behind;
it does not promise zero lost acknowledged writes.

An **RTO**, or recovery time objective, is the restoration-time target. A
30-minute RTO concerns restoring the agreed service, not automatically recovering
every historical record.

Backups retain recovery copies. Replication maintains operational copies.
Neither is useful as a promise until restore and failover behavior have been tested.

For a **network partition**, groups of nodes cannot communicate. Allowing both
sides to confirm conflicting writes can violate an exclusive reservation or
conversation-order rule. Some operations must wait or fail; stale reads or
local pending work may remain useful. The
[CAP guide]({% post_url 2026-11-21-cap-theorem-distributed-systems-product-managers %})
explores this trade-off; specialist definitions are in the optional section.

### Optional: precise measurement and large-scale estimates

A 99.95% time-based target permits 21.6 minutes of unavailability in a 30-day
month. A request-based success target measures failed requests instead, so the
two error budgets are not interchangeable. An **error budget** is the permitted
unreliability implied by a defined objective; it is not permission to violate
security or data-correctness invariants.

Define eligible requests as authorized, well-formed, and within published quotas.
Expected validation rejections may be excluded, but capacity-induced failures,
including overload `429`s, must count. Define connected delivery cohorts at
submission rather than removing failed deliveries afterward.

For the large messaging scenario, retaining 120 TB with three replicas is
360 TB before indexes, backups, per-device envelopes, or other overhead.
At 1 KB per submission, the illustrative peak ingress is roughly 139 MB/second;
delivery fan-out adds outbound bandwidth.

Quiet users also create load. Ten million connections at a hypothetical,
load-tested 50,000 per gateway require at least 200 gateways before spare
capacity. A **heartbeat**, a periodic connectivity signal, every 30 seconds
creates about 333,333 signals/second. Average message traffic misses this work.

### Optional: retry identity and transaction boundaries

Scope idempotency keys to the caller and operation, bind them to a
**request fingerprint** (a representation used to detect changed content),
and define retention. Reusing a key for a different operation must not return
an unrelated success.

Calendar can send the read version using HTTP `If-Match`; a stale version
can receive `412 Precondition Failed`.

Suppose Maya reads version 7, edits with key K, and version 8 commits, but the
response is lost. On retry, recheck authorization and find K's stored result
with its matching fingerprint *before* evaluating the now-stale version 7.
A different operation based on version 7 still conflicts. Retry identity and
the edit must be checked and committed atomically.

After the supported retry window, reconcile or reject instead of blindly
creating a new effect. Retain retry identity across time-bucket rollover.

Service-specific boundaries matter:

- DynamoDB transactions can change distinct items across tables in one account
  and Region, subject to documented limits.
- Cosmos DB transactional batches require the same logical partition within
  one container.
- Foreign keys do not automatically enforce relationships across independent
  services or database shards.
- A DynamoDB transaction cannot separately condition-check and update the same
  item; combine conditions with that item's update. Native client-token
  idempotency lasts 10 minutes; longer application retry promises need additional
  deduplication records.

Verify these constraints against the linked provider documentation. They do
not excuse weakening the user-facing retry promise.

### Optional: recurrence, ordering, and linked-device history

Calendar recurrence is a product rule, not repeated addition of seconds.
"9 a.m. Monday in Los Angeles" must follow the local time-zone rules across
daylight-saving changes. Store local time, an IANA identifier such as
`America/Los_Angeles`, recurrence rules, and exceptions. Represent all-day events
as dates and bound the time window expanded for a query.

"This occurrence," "the series," and "this and following" are different edits.
Splitting a series must define how exceptions, attendee responses, and reminders
carry forward. This is why recurrence belongs after the simple-event baseline.

For messaging, sequence order is per conversation, not across the entire app.
Unsynchronized device clocks cannot safely define a universal typing order.

Our hypothetical contract retains each authorized device's pending encrypted
envelope until acknowledgment, revocation, or 30-day expiry. Leo's laptop
acknowledgment can mark the one-to-one message Delivered while his offline
phone's copy remains pending. That phone's later expiry does not undo the badge.
New-device history transfer is a separate authorized feature.

An expired, unconfirmed envelope stops delivery attempts, but that does not
prove a device never received it: its acknowledgment may have been lost.
Likewise Delivered is not a permanent-backup guarantee. Read is client-reported
and privacy-controlled. Groups need per-member receipt aggregation.

### Optional: ownership and complete architectures

A conversation can need one authoritative ordering responsibility even when
several instances accept network connections. This responsibility is not
necessarily a separate deployed service.

In one SQL-based design, an ownership record maps a conversation to an instance
and an **epoch**, or ownership generation. If A fails, a coordinated transfer
gives B epoch 18 instead of 17. Storage checks the current epoch atomically
with authoritative writes and rejects A's stale epoch.

This is **fencing**: prevent an old owner from continuing to write after
replacement. B recovers committed sequence state; clients retry with stable
IDs. Fencing cannot recover data that was never replicated before regional loss.

Now the fuller architectures can be read as combinations of familiar mechanisms:

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/calendar-architecture.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/calendar-architecture.svg' | relative_url }}"
alt="The detailed Calendar path checks permissions and versions, commits the event and outbox, and processes reminders and derived agendas independently."
loading="lazy" width="900" height="980">
</a>
<figcaption>Figure 10. Optional Calendar detail. Save confirmation follows commit,
not completion of every notification. Permissions must remain valid at commit.</figcaption>
</figure>

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/messaging-architecture.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/messaging-architecture.svg' | relative_url }}"
alt="The detailed messaging path separates encrypted submission, authoritative acceptance, per-device delivery, and durable acknowledgment tracking."
loading="lazy" width="900" height="1280">
</a>
<figcaption>Figure 11. Optional messaging detail. Gateway routing hints are
disposable; acceptance and device progress are durable. One device's acknowledgment
does not delete other devices' pending work.</figcaption>
</figure>

A stale membership-cache check cannot authorize acceptance. Validate membership
and ownership under concurrency control when committing. An outbox publisher
can send twice, and version 8 can arrive before version 7: idempotency does not
establish ordering. Apply newer complete snapshots, or order incremental changes
with gap recovery. External email/push may still duplicate without provider
idempotency.

### Optional: cache correctness

An invalidation race can occur even with version labels:

1. A reads event version 5 from the database.
2. B commits version 6 and invalidates the cached version.
3. A finishes its earlier read and fills the cache with version 5.

A **generation-checked fill** rejects that fill if the cache generation changed
since A began. Bypass the cache where authoritative freshness is required.
Database writes and cache invalidation still are not automatically one transaction.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/system-design/cache-aside.svg' | relative_url }}">
<img src="{{ '/assets/images/system-design/cache-aside.svg' | relative_url }}"
alt="Cache-aside reads check Redis first, fetch authoritative data on a miss, and fill the cache; writes require safe invalidation or version coordination."
loading="lazy" width="900" height="760">
</a>
<figcaption>Figure 12. Optional cache detail. Faster repeated reads create
freshness obligations. Permission removal must not wait for an ordinary TTL.</figcaption>
</figure>

Similarly, a conversation/time-bucket key groups a time range; it does not
cap message count, bytes, or traffic. A hot conversation can dominate it.
Large broadcasts may need delivery computed on read instead of per-recipient
writes, changing latency, privacy, and product limits.

### Optional: consistency, recovery, and encryption boundaries

**Replica freshness** asks whether a copy has caught up. **Transaction isolation**
asks how concurrent transactions interact. Atomic writes do not ensure fresh
reads from asynchronous replicas.

During a network partition, **CAP** rules out guaranteeing both linearizability
(a single-copy, real-time-consistent view) and availability of every operation
at non-failing nodes. That availability differs from a monthly uptime percentage.
**PACELC** additionally highlights latency/consistency trade-offs even without
a partition. Apply these ideas per operation, not as one label for a product.

Calendar must not let isolated regions both confirm an exclusive room.
Messaging must not create competing conversation sequences. A system may still
offer clearly stale reads or local pending work. Asynchronous regional
replication with a five-minute RPO cannot promise zero loss of regionally
acknowledged writes.

For sync, snapshot creation and change capture need a gap-free boundary.
Advance progress only after applying changes; account explicitly for deleted,
expired, or unauthorized entries so a missing sequence does not block replay
forever. Database TTL cleanup may lag; enforce logical expiry when serving data.

For E2EE, use reviewed protocols, device identities, key verification, and
**forward secrecy**, which protects past messages if current keys are compromised.
Removing a member from routing lists is not enough: future key material and
concurrent sends must use the updated membership. Backups, abuse reports, and
device recovery need their own privacy designs.

For rate limits, a **token bucket** allows bounded bursts with replenishing
capacity; a **sliding window** measures recent activity. Choose quotas around
cost and abuse, not only IP addresses, which many legitimate users may share.

## Technology reference: choose a coherent subset

Use this as a map from a need to candidate technologies, organized by the
[layers](#the-reusable-eight-phase-framework) introduced earlier. It is not a
required stack. *Analogy: a hardware store's aisle guide. It tells you where
the hinges are; it doesn't tell you to buy every hinge.* Choose with
engineering; existing team expertise and operating capacity often matter more
than small feature differences.

How to read each table:

- **In plain words** explains the job, with an everyday comparison.
- **Example technologies** lists a simple starting point first, then
  alternatives from Microsoft Azure, Amazon Web Services (AWS), Google Cloud,
  and open source. Options in one row are alternatives, not a set to combine.
- **When a PM hears about it** suggests the product question behind the choice.

Named products differ in limits and guarantees. Verify current documentation
before relying on a specific capability.

### Interface: what people touch

The interface layer is the app or web page. Its biggest system design question
is usually what the device keeps locally when the network is unreliable.

| Need | In plain words | Example technologies | When a PM hears about it |
|---|---|---|---|
| Web screens | Code that draws pages and reacts to clicks in a browser | React; also Angular, Vue | Choosing how the web app is built; rarely a system design bottleneck |
| Mobile apps | Code for iPhone and Android apps | Swift (iOS), Kotlin (Android); cross-platform: React Native, Flutter | One shared codebase versus two native apps: speed of delivery versus platform fit |
| Storage on the device | A small database inside the app, like a notebook in your pocket | IndexedDB (browser); SQLite or Room (mobile) | “Can people draft offline, and what survives if the app closes?” |
{: .system-design-table }

### Communication: how requests and updates travel

This layer gets a request from Maya's phone to the right server and, when
needed, sends updates back.

| Need | In plain words | Example technologies | When a PM hears about it |
|---|---|---|---|
| Name lookup (DNS) | The internet's phone book: turns a name into an address | Azure DNS, Amazon Route 53, Google Cloud DNS | Moving traffic during an outage; old answers can be remembered for a while |
| Traffic distribution | A host at the restaurant door seating guests at open tables | Usually built into managed hosting; Azure Front Door or Application Gateway, AWS Application/Network Load Balancer, Google Cloud Load Balancing; NGINX, Envoy | Adding application copies, or sending users to the nearest location |
| Shared API rules (API gateway) | A reception desk applying the same visitor rules for every department | Azure API Management, Amazon API Gateway, Google Apigee; Kong | Several APIs need consistent limits or partner access; the app still checks permissions |
| Live connections | Keeping a phone line open so updates arrive immediately | Azure Web PubSub or SignalR Service, Amazon API Gateway WebSocket APIs; open source: Socket.IO | Chat, live collaboration, or presence; ask who handles reconnects and missed updates |
| Mobile notifications | A text alert that wakes a locked phone | Apple Push Notification service (APNs), Firebase Cloud Messaging (FCM); Azure Notification Hubs, Amazon SNS | Reaching users who aren't in the app; a notification isn't proof the app has the data |
{: .system-design-table }

### Application logic: where product rules run

Here the backend checks permissions, validates input, and decides what is
saved. These choices are mostly about team skills and operations.

| Need | In plain words | Example technologies | When a PM hears about it |
|---|---|---|---|
| Programming language | The language engineers write the backend in | C#, Java, Python, JavaScript/TypeScript (often run with Node.js), Go | Hiring and team skills; a language alone rarely decides capacity |
| API framework | Prebuilt scaffolding for receiving requests and sending responses | ASP.NET Core (C#), Spring Boot (Java), FastAPI (Python), Express (Node.js) | Mostly an engineering choice; affects development speed |
| GraphQL server | A flexible “ask for exactly the fields you need” interface | Apollo Server; Hot Chocolate (.NET) | Many screens need different combinations of data; needs query limits |
| Hosting | Where the application runs, like renting kitchen space | Start with managed hosting: Azure App Service or Container Apps, AWS App Runner or Elastic Container Service, Google Cloud Run; Kubernetes (AKS, EKS, GKE) for more control | Cost and how much operational work the team takes on |
| Long-running steps and timers | A to-do list that remembers where it stopped, even after a restart | Azure Durable Functions, AWS Step Functions, Google Cloud Workflows; Temporal | Reminders, multi-step approvals, or work spanning hours or days |
{: .system-design-table }

### Storage: what the system remembers

The choice that is hardest to change later. Start from the questions the
product must answer, as explained in [choosing a database](#relational-databases-and-nosql-choose-from-the-work).

| Need | In plain words | Example technologies | When a PM hears about it |
|---|---|---|---|
| Related records changed together | Linked spreadsheets with strict rules | Start with a managed relational database: Azure SQL Database or Azure Database for PostgreSQL, Amazon RDS or Aurora, Google Cloud SQL; PostgreSQL, MySQL | Meetings, invitations, orders, payments, permissions |
| Self-contained items | One folder per item with everything inside | Azure Cosmos DB, MongoDB, Google Firestore, Amazon DocumentDB | Profiles, catalogs, or settings read and saved as a whole |
| Fast lookup by exact key | A coat check: ticket in, item out | Amazon DynamoDB, Azure Cosmos DB, Redis | Predictable lookups at large scale; unplanned questions get harder |
| Huge, time-ordered volumes | A ledger with one page per conversation | Apache Cassandra, ScyllaDB, Amazon Keyspaces, Google Bigtable, Azure Managed Instance for Apache Cassandra | Very high write volume, such as large-scale messaging or sensor data; needs specialist skills |
| Fast reusable answers (cache) | A sticky note with a frequently used answer | Redis, Azure Managed Redis, Amazon ElastiCache, Google Memorystore; Memcached | Repeated slow reads; always ask how stale it may be |
| Large files | A warehouse for boxes, with the database holding the shelf number | Azure Blob Storage, Amazon S3, Google Cloud Storage | Photos, attachments, video; who may access them and when they're deleted |
| Delivery from nearby locations (CDN) | Local bookstores stocking popular titles | Azure Front Door, Amazon CloudFront, Google Cloud CDN, Cloudflare | Faster loading for global users; private files need deliberate rules |
| Search | A librarian who finds documents by words, not just exact IDs | Azure AI Search, Amazon OpenSearch Service; Elasticsearch, OpenSearch | Search boxes; results must respect permissions and may lag updates; conflicts with server-blind encryption |
{: .system-design-table }

### Background work: what finishes later

This layer completes work outside the user's wait, such as emails, reminders,
and deliveries.

| Need | In plain words | Example technologies | When a PM hears about it |
|---|---|---|---|
| Job queue | Order tickets on a kitchen rail, each handled once | Azure Service Bus or Queue Storage, Amazon SQS, Google Cloud Pub/Sub; RabbitMQ | Sending emails, resizing photos, retrying flaky providers |
| Event stream | A newspaper archive many readers can reread | Azure Event Hubs, Amazon Kinesis, Apache Kafka (also as a managed service) | Several systems react to the same change, or history must be replayed |
{: .system-design-table }

### Supporting operations: identity, secrets, and evidence

These surround every layer. Plan them from the first release; adding them
later is usually painful.

| Need | In plain words | Example technologies | When a PM hears about it |
|---|---|---|---|
| Sign-in | A trusted ID desk so the app doesn't handle passwords itself | Microsoft Entra ID or Entra External ID, Amazon Cognito, Google Identity Platform, Auth0; standard: OpenID Connect | Sign-in options, single sign-on for companies. It proves who someone is; your app still decides what they may do |
| Service passwords and secrets | A locked key box for the system's own passwords | Azure Key Vault, AWS Secrets Manager, Google Secret Manager | Security reviews; who can read or rotate secrets |
| Encryption keys | A lock-maker controlling who can lock and unlock data | Azure Key Vault keys, AWS Key Management Service, Google Cloud Key Management Service | Compliance and customer-managed-key requests |
| Monitoring and tracing | Dashboards, logbooks, and parcel tracking for the system | Azure Monitor and Application Insights, Amazon CloudWatch, Google Cloud Observability; OpenTelemetry, Prometheus, Grafana | Launch health metrics and incident investigations; avoid logging private content |
| Analytics and reporting | A separate study room for analyzing history without disturbing the shop floor | Microsoft Fabric, Google BigQuery, Amazon Redshift | Product metrics and trend analysis; usually kept off the path that serves users |
{: .system-design-table }

**An illustrative starting set** for the Calendar launch: a team-supported
language on managed hosting, a managed PostgreSQL or Azure SQL database, a job
queue for invitations, a managed sign-in provider, and monitoring from day one.
Messaging adds a live-connection service, mobile notifications, on-device
encryption, and stored delivery progress for each device. These are
responsibilities to validate, not a claim that choosing the named products
automatically keeps every promise.

## Glossary: return to the explanation

Each entry gives a plain explanation and an example. Follow the link for the
full explanation in context.

### Foundations

| Term | Plain explanation and example | Learn more |
|---|---|---|
| Client | The app or browser acting for the user, such as Maya's phone | [Follow a save](#follow-one-calendar-save) |
| Backend / server | Software (and the machine it runs on) behind the screen that applies rules and stores data | [Follow a save](#follow-one-calendar-save) |
| Request / response | The app asks (“create E42”), and the server answers (“saved”) | [Follow a save](#follow-one-calendar-save) |
| Commit | The moment a database change becomes official, like stamping a form | [Follow a save](#follow-one-calendar-save) |
| Authoritative state | The shared record that decides what is true, such as the database's copy of E42 | [Follow a save](#follow-one-calendar-save) |
| Local state | Data kept on one device, such as an unsent draft | [Follow a save](#follow-one-calendar-save) |
| Durable data | Data that survives the failures we planned for, like a filed paper versus a whiteboard | [Follow a save](#follow-one-calendar-save) |
| Pending / Accepted / Delivered / Read | Message stages: on your table, post-office receipt, in Leo's mailbox, opened | [Messaging states](#why-messaging-needs-another-step) |
| Acknowledgment (ACK) | A reply confirming one specific step, like a courier's signature | [Messaging states](#why-messaging-needs-another-step) |
| Synchronous / asynchronous | Work the user waits for (paying) versus work that continues later (making the coffee) | [Waiting versus later](#work-the-user-waits-for-versus-work-that-can-continue) |
| Node, replica, zone, region | One machine; a copy of data elsewhere; a separate data-center location; a wider geographic area | [Where software runs](#where-the-software-actually-runs-in-plain-words) |
| Backup | A separate saved copy for restoring later, even after a mistake | [Where software runs](#where-the-software-actually-runs-in-plain-words) |
| Cloud provider / managed service | A company renting computing resources; a service the provider operates for you | [Where software runs](#where-the-software-actually-runs-in-plain-words) |
{: .system-design-table }

### Quality and scale

| Term | Plain explanation and example | Learn more |
|---|---|---|
| Latency | How long one action takes, such as 200 milliseconds to confirm Save | [Quality](#separate-speed-capacity-availability-and-preservation) |
| Throughput | How much work completes per second, such as 100 saves per second | [Quality](#separate-speed-capacity-availability-and-preservation) |
| Availability | Whether eligible work succeeds when attempted | [Quality](#separate-speed-capacity-availability-and-preservation) |
| Durability | Whether confirmed data survives agreed failures | [Quality](#separate-speed-capacity-availability-and-preservation) |
| Freshness | How up to date a screen is, such as Leo still seeing 10:00 after a change | [Quality](#separate-speed-capacity-availability-and-preservation) |
| Invariant | A rule that must never be broken, such as “no duplicate meeting from one retry” | [What must never be wrong](#define-what-must-never-be-silently-wrong) |
| Cohort | The group counted in a measurement, like every student who sat a test | [What must never be wrong](#define-what-must-never-be-silently-wrong) |
| Percentile (p50, p95, p99) | “95% of saves finish within 300 ms”; shows the slow tail an average hides | [Percentiles](#understand-percentiles-with-a-small-example) |
| SLI / SLO / SLA | The measurement, the target, and a contractual promise to customers | [Percentiles](#understand-percentiles-with-a-small-example) |
| Fan-out | One action creating many deliveries, like one invitation copied for 200 guests | [Scale](#start-with-launch-demand) |
| CPU, memory, I/O, bandwidth | Cooks, counter space, storeroom trips, and doorway space in a restaurant | [Resources](#estimate-more-than-request-count) |
| Instance | One running copy of an application | [Resources](#estimate-more-than-request-count) |
{: .system-design-table }

### Contracts and data

| Term | Plain explanation and example | Learn more |
|---|---|---|
| API | A menu of requests one program can make of another, with defined answers | [APIs](#begin-with-an-api-and-ordinary-requests) |
| HTTP / HTTPS / TLS | The request-response language of the web; HTTPS adds TLS encryption, like a sealed envelope | [APIs](#begin-with-an-api-and-ordinary-requests) |
| GET, POST, PATCH, DELETE | Read, create, change, remove; repeating a POST can duplicate work | [APIs](#begin-with-an-api-and-ordinary-requests) |
| Status code | A number summarizing the outcome, such as 403 “not allowed” or 429 “slow down” | [APIs](#begin-with-an-api-and-ordinary-requests) |
| Authentication / authorization | Proving who you are (badge) versus what you may do (which doors open) | [APIs](#begin-with-an-api-and-ordinary-requests) |
| REST / GraphQL | Two API styles: fixed resource operations versus asking for selected fields | [REST and GraphQL](#rest-and-graphql-how-an-api-presents-information) |
| Polling / long polling | Asking repeatedly “anything new?”; or asking and waiting until there is | [Live updates](#websockets-when-an-open-connection-helps) |
| SSE | A one-way feed from server to screen, like a radio broadcast | [Live updates](#websockets-when-an-open-connection-helps) |
| WebSocket | An open two-way connection, like a phone call; suits chat | [Live updates](#websockets-when-an-open-connection-helps) |
| Push notification | An alert that wakes a phone (APNs, FCM); not proof data arrived | [Live updates](#websockets-when-an-open-connection-helps) |
| Webhook | One backend notifying another of a change by calling its address | [Webhooks](#webhooks-notify-another-backend) |
| Entity / record / schema | A thing with identity (E42); the facts stored about it; the rules for their shape | [Data](#model-the-data-using-actual-examples) |
| Primary key / foreign key | A record's unique ID; a reference to another record's ID | [Data](#model-the-data-using-actual-examples) |
| Query / join / access pattern | A question to the database; combining related records; a recurring question the product asks | [Data](#model-the-data-using-actual-examples) |
| Relational database / SQL | Linked tables with rules, queried with SQL | [Databases](#relational-databases-and-nosql-choose-from-the-work) |
| Document / key-value / wide-column | Folder per item; coat-check lookup; a ledger page per key sorted by time | [Databases](#relational-databases-and-nosql-choose-from-the-work) |
| Transaction / atomicity | A group of changes that all happen or none do, like a bank transfer | [Write safety](#transactions-retries-and-conflicting-edits) |
| Idempotency | Repeating a request doesn't repeat its effect, like pressing a lift button twice | [Write safety](#transactions-retries-and-conflicting-edits) |
| Concurrency / optimistic concurrency | Overlapping edits; checking the version before saving so one doesn't silently overwrite another | [Write safety](#transactions-retries-and-conflicting-edits) |
{: .system-design-table }

### Architecture and performance

| Term | Plain explanation and example | Learn more |
|---|---|---|
| Queue / worker | A ticket rail and the cook who takes each ticket once | [Queues and streams](#queues-workers-and-streams) |
| Stream / publisher / consumer | An archive many readers can reread; who writes to it; who reads it | [Queues and streams](#queues-workers-and-streams) |
| Event | A meeting record (E42), or—in engineering—a notice that something changed | [Queues and streams](#queues-workers-and-streams) |
| Partition | A separate lane of data processed in parallel; order holds within a lane | [Queues and streams](#queues-workers-and-streams) |
| Transactional outbox | Saving “work to send later” together with the change, so it can't be forgotten | [Outbox](#why-the-transactional-outbox-exists) |
| Gateway (connection) | A server holding many open device connections, like a switchboard | [Messaging stages](#put-messaging-together-in-three-stages) |
| Ciphertext | Encrypted content that only key holders can read | [Messaging stages](#put-messaging-together-in-three-stages) |
| Bottleneck | The step limiting the whole system, like one slow cashier | [Bottlenecks](#phase-6-find-and-relieve-bottlenecks) |
| Index | A lookup structure like a book's index, so the database skips irrelevant records | [Indexing](#indexing-avoid-searching-everything) |
| Cache / TTL / cache-aside | A sticky-note answer; how long it may be trusted; check the note first, then the source | [Caching](#caching-trade-repeated-work-for-freshness-obligations) |
| Cache stampede | Many requests rushing the database at once when a popular cached answer expires | [Caching](#caching-trade-repeated-work-for-freshness-obligations) |
| Object storage / CDN / origin | A file warehouse; nearby copies; the main source the copies come from | [Files](#object-storage-and-cdns-different-responsibilities) |
| Backlog / backpressure | Unfinished work waiting; slowing intake when it grows too large | [Queues under load](#queues-cannot-absorb-unlimited-demand) |
| Read replica / sharding / hotspot | A read-only copy; splitting data across machines; one key getting too much traffic | [Scaling](#bigger-machines-more-copies-and-divided-data) |
| Monolith / microservices | One deployable application versus many independently deployed services | [Services](#a-service-is-not-necessarily-a-separate-deployment) |
| DNS / load balancer / API gateway | Phone book; restaurant host; reception desk applying shared rules | [Routing](#getting-a-request-to-the-right-application) |
{: .system-design-table }

### Failure, trust, and evolution

| Term | Plain explanation and example | Learn more |
|---|---|---|
| Single point of failure / failover | The only door; a backup generator taking over | [Failure stories](#three-failure-stories-to-understand-first) |
| Graceful degradation | Keeping the essentials working, like emergency lighting during a power cut | [Failure stories](#three-failure-stories-to-understand-first) |
| Timeout / retry | How long to wait for an answer; trying again after an uncertain failure | [Retries](#retries-need-limits) |
| Backoff / jitter | Waiting longer between retries; adding randomness so everyone doesn't retry at once | [Retries](#retries-need-limits) |
| Circuit breaker / bulkhead | Cutting off a failing dependency; sealed compartments so one failure doesn't sink everything | [Retries](#retries-need-limits) |
| Dead-letter queue | A desk for jobs that keep failing, awaiting human attention | [Retries](#retries-need-limits) |
| Cursor / replay / snapshot | A bookmark; reading from the bookmark; a fresh copy of the whole book | [Reconnect](#reconnect-without-losing-or-inventing-history) |
| RPO / RTO | How much recent data you can afford to lose; how quickly service must return | [Failure levels](#distinguish-levels-of-failure) |
| Least privilege / tenant isolation / revocation | Only the access needed; one customer's data walled off; taking access away | [Trust](#protect-users-and-access) |
| Encryption in transit / at rest / end-to-end | Protected on the move; protected in storage; readable only by the endpoints | [Trust](#protect-users-and-access) |
| Metadata | Information about content, like the outside of an envelope | [Trust](#protect-users-and-access) |
| Rate limiting | Capping how fast someone can act, like a ride's capacity per run | [Trust](#protect-users-and-access) |
| Pilot / release gate / rollback | A limited launch; evidence required to expand; returning to earlier code | [Rollout](#roll-out-with-reasons-to-continue-or-stop) |
| Observability: metrics, logs, traces | Dashboard numbers; timestamped notes; a request's tracking history | [Rollout](#roll-out-with-reasons-to-continue-or-stop) |
{: .system-design-table }

## Apply the framework to your next product

You do not need to remember every acronym. You need a reliable sequence of questions:

1. What does the user do, and what exactly does success promise?
2. Which state is authoritative, and when can we honestly confirm the action?
3. Who must learn about the change, including disconnected users?
4. What work multiplies with users, recipients, or data size?
5. What happens after a timeout, conflicting edit, restart, or access removal?
6. Which measured constraint justifies another component?
7. What customer outcome and operating evidence justify expanding?

For payments, these questions emphasize ledger correctness and reconciliation.
For commerce, inventory reservations. For analytics, freshness, throughput, and
cost. The framework travels; the rules and workloads change.

Change one assumption: ten times the load, half the budget, or stricter privacy.
Explain which choices change and which must remain. **A strong PM is not the
person who names the most technologies, but the person who connects the design
to an honest, useful, and sustainable customer promise.**

## References and further reading

Start with the introductory MDN material. Use the architecture and reliability
sources next; provider-specific transaction detail is optional, not a beginner
prerequisite.

1. **MDN: [Client-server overview](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Server-side/First_steps/Client-Server_overview),
   [WebSockets](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API),
   and [server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events).**
   Introduces requests and responses, then live communication mechanisms.
   Read the conceptual sections before implementation code.
2. **[Microsoft Azure Architecture Center: Architecture Styles](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/).**
   Compares layered, web-queue-worker, and microservices designs. Useful after
   the basic workflow for understanding when additional responsibilities fit.
3. **[Google SRE Book: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/).**
   Explains indicators and targets. Deepens the distinction between customer
   expectations, measurements, and explicit reliability commitments.
4. **Google Calendar: [recurrence](https://developers.google.com/workspace/calendar/api/guides/recurringevents),
   [incremental sync](https://developers.google.com/workspace/calendar/api/guides/sync),
   and [push notifications](https://developers.google.com/workspace/calendar/api/guides/push).**
   Documents behavior behind the optional Calendar extensions. The example
   architecture remains hypothetical, not a claim about Google's backend.
5. **[Meta Engineering: WhatsApp Multi-device Design](https://engineering.fb.com/2021/07/14/security/whatsapp-multi-device/).**
   Explains device identities, encrypted delivery, and history synchronization.
   Historical context for multi-device trade-offs, not current product-limit guidance.
6. **Optional database detail: Azure Cosmos DB [partitioning](https://learn.microsoft.com/en-us/azure/cosmos-db/partitioning)
   and [transactional batches](https://learn.microsoft.com/en-us/azure/cosmos-db/transactional-batch);
   [DynamoDB transaction behavior and idempotency](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html).**
   Check transaction scope, partition boundaries, and retry limits before
   applying a service to records that must change together.
7. **Azure Architecture Center: [transactional outbox](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos)
   and [competing consumers](https://learn.microsoft.com/en-us/azure/architecture/patterns/competing-consumers).**
   Explains recoverable publication and distributing queued work. Useful for
   understanding why background processing still needs ordering and duplicate handling.

> *Note: This blog post was written with assistance from AI*
