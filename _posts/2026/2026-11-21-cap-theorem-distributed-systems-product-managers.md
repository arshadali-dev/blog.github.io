---
layout: post
title: "CAP and Beyond: A Product Manager's Guide to Distributed-System Trade-offs"
seo_title: "CAP Theorem and System Design for PMs | Arshad Ali"
date: 2026-11-21
last_modified_at: 2026-11-29
published: true
description: "Learn CAP from first principles with ticket-checkout examples and everyday analogies, then explore consistency, safe payments, recovery, and advanced distributed-system trade-offs."
excerpt: "Learn CAP from first principles with ticket-checkout examples and everyday analogies, then explore consistency, safe payments, recovery, and advanced distributed-system trade-offs."
author: Arshad Ali
categories:
  - Product-Management
tags:
  - product-management
  - software-architecture
  - product-strategy  
feature-img: assets/images/cap-theorem-for-product-managers-v2.png
feature-title: ""
---

# CAP and Beyond: A Product Manager's Guide to Distributed-System Trade-offs

A ticketing service sells seats for one concert from two locations, Seattle and
London. Each keeps its own copy of the seating chart. Seat **S1** is the last one left.
Seattle sells S1, but the connection to London breaks before London hears about it,
so London's copy still shows **S1: available**. Maya, in London, presses **Buy**.
Can London honestly tell her the seat is hers?

A PM need not implement the algorithms, but should define **what must stay correct,
what can be stale, what may stop working, and how the product recovers**.

We will follow **Maya**, seat **S1**, and her order **O42**. You do not need to
know database terminology to begin. The main lesson is not memorizing three
letters: it is deciding what Maya can safely do when computers disagree.
For the broader process, see the
[system-design framework for product managers]({% post_url 2026-11-14-system-design-framework-product-managers %}).

> All scenarios and numerical targets below are hypothetical teaching examples, not claims
> about a particular company's implementation or measured results.

Select any diagram to open it at full size.

## How to read this guide

**New to the topic?** Start with the foundations below, then CAP, the checkout
promise, and the examples that follow. Each section ends with a decision you
can make or a question you can ask. Passages headed **Advanced detail** are
optional; follow their continuation links on your first read.

**Already comfortable with the basics?** Start with
[consistency contracts](#choose-a-consistency-contract-not-a-label),
[quorum overlap](#advanced-detail-quorum-overlap), or the
[senior-PM decision exercise](#practice-for-seasoned-pms-negotiate-the-promises).
The [glossary](#glossary-in-plain-language) is a lookup aid, not a vocabulary test.

**Preparing for an interview?** Read the foundations and CAP sections, then
[explaining CAP in a PM interview](#explaining-cap-in-a-pm-interview).

This is a long guide; treat it like a short course rather than one sitting.
A comfortable plan for a first read is three sessions of roughly 30–40 minutes:

| Session | Read | You will be able to |
|---|---|---|
| 1. The core idea | From the foundations through [the checkout promise](#what-should-checkout-promise) | Explain CAP and decide what each operation does when regions lose contact |
| 2. Making promises real | From [consistency contracts](#choose-a-consistency-contract-not-a-label) through [safe asynchronous work](#messaging-retries-and-asynchronous-work) | Ask precise questions about freshness, conflicts, payments, and retries |
| 3. Running it for real | From [capacity and recovery](#capacity-reliability-and-recovery) through the practice sections | Set testable targets, run an incident, and defend a design in an interview |

Skip every **Advanced detail** passage on the first read; each one has a
link to continue.

## First, understand why there are copies

Maya's phone is the **client**, the software asking for something on her behalf.
The **backend** is the software behind the screen that checks the request and
applies product rules. A **database** stores records such as seat S1 and order O42.
A **server** or **node** is a computer or running program providing part of that service.

At one small ticket desk, a clerk checks a single seating chart, marks S1 sold,
and hands Maya her ticket. There is one place to decide who owns the seat.
Now imagine two desks, one in Seattle and one in London, each with a copy of
the chart. They need to communicate every change.

That is a **distributed system**: several computers working together as one
service. A **replica** is another copy of the same data. A **region** is a
geographic cloud-service area; a **zone** is a separately isolated infrastructure
location within it. Putting copies in different places reduces some shared
failure risks, but also creates more communication.

*Analogy:* two clerks with photocopied seating charts can help customers in
parallel. They are faster only if they also have a safe way to update each other.
The photocopies themselves do not prevent both clerks selling S1.

Why make copies at all?

- **Distance:** London readers can load a nearby copy instead of waiting for Seattle.
- **Failure:** another copy may take over if a machine fails.
- **Load:** several copies can answer more reads.

These benefits come with a question: **what happens before the copies catch up?**
Another copy may be old, and all copies can faithfully repeat a mistaken deletion.
A **backup**, a separately retained recovery copy, serves a different purpose.

**The PM's role:** decide which customer promises matter. Engineering chooses
and tests the protocol that enforces them. “Use a good database” is not a
substitute for specifying “one seat must never be confirmed to two buyers.”

## Do you even need multiple regions?

Before learning how distant copies disagree, ask whether you need distant
copies at all. Many products start, and stay, in **one region** with copies
spread across several **availability zones**: separate data-center locations
with independent power, cooling, and networking, close enough that keeping
copies in step is fast. Zones within a region are a common way to survive a
single data-center failure without long-distance coordination; see
[Azure's availability zones overview](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)
for one provider's description.

*Analogy:* one shop with three tills and a single stockroom survives a broken
till easily. A second shop in another city helps distant customers and survives
a flood in the first city, but now two stockrooms must agree on the last item.

Add regions when you have a concrete reason:

- **Distance:** customers far away experience a slow product, and a nearby
  region would meet a defined speed target that caching alone does not.
- **Regional disaster:** the business needs to keep operating, or recover
  within a stated time, if an entire region is unavailable.
- **Data rules:** law, regulation, or contracts require some customers' data
  to be stored or processed in a particular geography.

And price what you take on:

- **Running cost:** more infrastructure, plus charges for data moving between regions.
- **People cost:** more to deploy, monitor, test, and support on call.
- **Correctness work:** disagreement between copies, conflict handling, and
  reconciliation, which is what the rest of this guide is about.

**For Maya's concert,** imagine the venue sells mainly to local fans and
London is only 5% of traffic (an illustrative number). A single region with
zones and a cache for venue images might serve London well enough. The
two-region design earns its cost only if London's speed, a regional-disaster
requirement, or a data rule justifies it. This guide assumes one of those
does, so the trade-offs become real.

### Advanced detail: how cost and complexity step up

**First read:** [continue to CAP](#cap-what-happens-when-the-network-breaks).

The ladder below is a qualitative comparison, not a price list. Actual costs
depend on provider, data volume, traffic, and staffing.

| Design | Can tolerate a failure **if…** | What to test | Rough relative cost |
|---|---|---|---|
| One zone | A server fails, but a replacement can recover its records | Can the replacement find the saved orders? Losing the whole zone is a different failure. | Lowest |
| Several zones, one region | A zone goes offline, but the remaining zones have the data, services, and capacity to take over | Remove one zone in a drill. Can Maya still book, or did every payment request depend on that zone? | Low to moderate |
| Two regions, one accepts writes | A region goes offline, but the standby has sufficiently current records and can safely become the only writer | Could a recently confirmed order disappear? Can the old writer still sell S1 when it returns? | Moderate to high |
| Two regions, both accept writes | A region goes offline, but the survivor still has capacity, working dependencies, and authority for the particular operation | Can London serve the concert page but not reserve S1? Test both; success on one says nothing about the other. | Highest |

The step that changes product behavior most is the last one: once both
regions accept writes for the same data, the product needs rules for what
happens when they disagree. A useful senior-PM question is “Which step on
this ladder does our requirement actually need, and what evidence says the
step below is insufficient?”

**Checkpoint:** multiple regions are a cost you pay for distance, disaster
survival, or data rules, not a default sign of quality.

## CAP: What happens when the network breaks?

With one seating chart, there is one place to check whether S1 is free. With a
**replica** in London, London's shoppers get faster answers, and the service
can recover if one copy fails. But Seattle and London now form a
**distributed system**: they must exchange messages so a Seattle sale reaches
London's copy.

A **network partition** prevents some computers from communicating even while
they are healthy. Messages may be delayed or lost; a **timeout** (giving up
after waiting a set time) cannot reliably distinguish a crashed server from a
slow network. *Analogy:* when a friend doesn't reply to your text, you can't
tell whether their phone died or the message is stuck.

The [CAP theorem, proved by Gilbert and Lynch in 2002](https://cs.nyu.edu/~apanda/classes/sp25/papers/gilbert02brewers.pdf),
establishes that a distributed read/write data service cannot guarantee both
**linearizable consistency** and **availability** in all executions with network partitions.

### The three letters, before the formal definitions

- **C, Consistency:** the service behaves like one up-to-date seating chart.
  Once Seattle has completed the sale, a later read in London must not say S1
  is still available. The technical name for this promise is **linearizability**.
- **A, Availability:** every request reaching a working computer can complete
  as a valid operation, even when that computer cannot contact the other side.
  Replying “I can't check right now” is honest, but it isn't completing the
  promised inventory read.
- **P, Partition tolerance:** the design must account for broken communication.
  Both desks may be open, with working computers, while the telephone between
  them is dead. A partition is a broken connection, not necessarily a crashed computer.

*Analogy:* two receptionists share one appointment book by phone. If the phone
line breaks, they cannot both promise the latest shared answer **and** keep
answering independently forever. They must pause some answers or accept that
some answers may be outdated.

**Why this is unavoidable:** London sees the same local chart whether Seattle
sold S1 or did nothing. It cannot distinguish those two histories without a
message. Picking a value cannot be correct in both.

For the first read, [continue to the two-region story](#a-two-region-example).

### Advanced detail: CAP's exact contract

| Property | Precise meaning | What it does not mean |
| --- | --- | --- |
| **C: Consistency** | Operations behave as though executed atomically on one copy, in an order respecting real-time precedence: **linearizability**. | Every replica physically updates at the same instant, or all business rules are automatically enforced. |
| **A: Availability** | Every operation received by a non-failing node eventually completes with a result permitted by the operation's contract. | Returning an infrastructure error counts as completing a read/write, or the service meets a particular uptime percentage. |
| **P: Partition tolerance** | The design accounts for communication failures that prevent nodes from exchanging messages. | Every operation remains available, or the system survives every possible failure. |

CAP availability sets no response-time deadline. A practical product needs one. Conversely,
a legitimate "sold out" result from a correct reservation is not the same as refusing to
operate because the service cannot coordinate.

### A two-region example

Start with **S1: available** in both copies, then break the link. Assume Seattle
can complete the sale, marking S1 sold; a configuration requiring London's
acknowledgment would instead have to wait or reject the sale. A later request
asks London whether S1 is free.

London cannot distinguish “Seattle sold S1” from “Seattle did nothing.” Answering
“sold” is wrong in the second history; answering “available” is wrong in the first.
Waiting helps if the link heals, but cannot guarantee an answer if it never does.

- Returning London's old answer (“available”) keeps the read responsive but
  violates linearizability.
- Waiting indefinitely, or rejecting the read because coordination is unavailable,
  preserves consistency but gives up CAP availability.

**What Maya sees:** London can show a listing labeled “Availability checked
earlier,” but must not turn that listing into a confirmed exclusive sale unless
it can safely reserve S1. If it cannot coordinate, “We can't confirm this seat
right now” is safer than “Your ticket is booked.”

<figure class="system-design-diagram">
<a href="{{ '/assets/images/cap-theorem/partition-choice.svg' | relative_url }}">
<img src="{{ '/assets/images/cap-theorem/partition-choice.svg' | relative_url }}"
alt="After a partition, Seattle sells seat S1. A later London read can return its stale answer that S1 is free, or wait or reject because it cannot coordinate."
loading="lazy" width="900" height="780">
</a>
<figcaption>Figure 1. The choice applies to this disconnected read, not automatically to
every operation in the product.</figcaption>
</figure>

CAP is not "pick any two": **CA** assumes partitions away. When communication is healthy,
a service can provide both C and A; during a partition, decide which operations can proceed.

### Choose behavior per operation

**CP-oriented behavior** protects linearizability and may block or reject operations on
the side that cannot coordinate. It need not shut down every region.
**AP-oriented behavior** allows operations to complete on separated sides with weaker
consistency; conflicting updates may then require reconciliation. Neither label promises
immunity to overload or unrelated outages.

Browse a possibly stale catalog, but pause an exclusive reservation if it cannot be made
safely. The product remains partly usable without claiming every operation satisfies CAP
availability. [Brewer's 2012 clarification](https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/)
emphasizes these operation-level choices and recovery after a partition.

**Try it:** Seattle has not sold anything, but London still cannot contact it.
Should London guess “sold out” to be safe?

**Model reasoning:** not as a factual stock answer. It does not know that the
seat is sold. Show uncertainty or pause the reservation. An honest refusal to
confirm is different from inventing a correct-looking result.

**Checkpoint:** you can now ask, “During a broken connection, which operations
continue with possibly old data, and which wait rather than break a promise?”

## PACELC: The trade-off on a healthy day

CAP does not tell you how fast a global write should be.
[Daniel Abadi's PACELC framework](https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf)
adds the everyday trade-off:

**If a Partition occurs, consider Availability versus Consistency; Else, consider
Latency versus Consistency.**

CAP describes a rare moment: Brewer's 2012 clarification notes that partitions
are uncommon, so CAP only constrains behavior while one is happening. The cost of
coordinating, though, is paid on every ordinary request that needs it. That is
why the everyday trade-off often matters more to customers.

Suppose Maya, in London, changes her profile photo. London can save it locally,
reply “Saved,” and copy it to Seattle a moment later; a Seattle support agent may
briefly see the old photo. Contrast that with a **linearizable read**: if the
agent requests the photo *after* Maya sees “Saved,” that read must return her
new photo or a later update. A photo already open on the agent's screen need
not refresh itself. Think of asking the records desk for a fresh printout:
the promise applies to the copy you request now, not the one pinned above
your desk. Providing that guarantee requires coordination somewhere on the
read or write path, not necessarily a reply from every replica on every save.

**Latency** means how long one action takes from the user's perspective.
*Analogy:* a London clerk can jot down a mailing-address change immediately
and tell Seattle later, or phone the shared records desk before saying it is
saved under a global freshness promise. The call costs time even when it works.

For Maya, a delayed profile photo in another region may be harmless. A quick
“you own S1” that relies on an outdated chart is not. PACELC reminds the PM to
ask about normal-day speed as well as outage behavior.

**Checkpoint:** for each operation, ask two questions. “What happens during a
partition?” and “On a normal day, is the extra wait for coordination worth it?”

<figure class="system-design-diagram">
<a href="{{ '/assets/images/cap-theorem/pacelc.svg' | relative_url }}">
<img src="{{ '/assets/images/cap-theorem/pacelc.svg' | relative_url }}"
alt="PACELC branches on network conditions: during a partition, availability versus consistency; otherwise, latency versus consistency in the read/write path."
loading="lazy" width="900" height="690">
</a>
<figcaption>Figure 2. Partition behavior and everyday latency are separate decisions.
Neither is fully described by a database's name.</figcaption>
</figure>

### Advanced detail: PACELC shorthand

**First read:** [continue to the checkout promise](#what-should-checkout-promise).

PA/PC describe the partition policy; EL/EC describe the healthy-operation policy:

| Shorthand | During a partition | Otherwise |
| --- | --- | --- |
| PA/EL | Favor availability | Favor lower latency with weaker consistency |
| PC/EC | Preserve consistency | Preserve consistency despite coordination cost |
| PA/EC | Relax consistency to remain available | Provide stronger consistency while coordination works |
| PC/EL | Restrict operations to preserve consistency | Permit lower-latency, weaker-consistency operations |

These are policies, not database identities. Evaluate the operation, configuration, and
topology. Weaker consistency may reduce coordination but add reconciliation and support work.

## What should checkout promise?

Before selecting components, agree on what the product can honestly tell the shopper.
Three ideas make that possible:

- **Authoritative record:** the one record allowed to decide who owns S1.
  Other copies can display it; only this one can settle an argument.
  *Analogy:* many people can photograph a land registry entry, but only the
  registry decides who owns the house.
- **Atomic reservation:** checking that S1 is free and marking it Maya's
  happen as one step that either fully succeeds or does nothing.
  *Analogy:* a clerk locks the ticket drawer while taking the last ticket, so
  two clerks can't each look first and then both take it.
- **Allocated rights:** each region receives an exclusive share of seats in
  advance. Seattle gets S1–S50 and London gets S51–S100. Each desk may sell its
  own seats without asking, but London cannot sell Seattle's S1 just because
  Seattle's telephone is down.

A **hold** is a temporary reservation with an expiry time, often 10 or 15
minutes in ticketing (illustrative). It keeps S1 aside while Maya pays.
*Analogy:* a shop assistant setting an item behind the counter for you until
closing time. If the hold expires, or payment is definitely declined, S1 is
**released** back to sale.

**Rewind Maya's checkout.** In the opening, Seattle sold S1. London cannot
verify that the seat is free, so it does not place a hold or start a payment.
Now imagine a different afternoon: nobody has sold S1, London reaches the
authoritative record and places a hold for order O42. Maya pays, but the
provider's reply never arrives. This time the question isn't “Could we
reserve the seat?” It's “Did the charge go through?”

**Degraded behavior** is what an operation does when part of the system is
unavailable: continue with older data, pause, or show an honest pending state.
For Maya's checkout:

| Operation | During a broken link (degraded behavior) | Once the link returns (recovery) |
| --- | --- | --- |
| Browse | Show the concert page from a recent saved copy, labeled “availability checked earlier,” or send her to a working region. | Refresh saved pages gradually, so millions of refreshes don't overwhelm the main database at once. |
| Edit cart | Save her change locally and mark it “not yet synced,” rather than claiming it is saved everywhere. | Combine changes made on different devices using an agreed [conflict rule](#convergence-needs-a-conflict-policy). |
| Reserve the last seat | Place a hold only if London can reach the authoritative record or owns S1 through allocated rights; otherwise pause and say so. | Confirm who really owns S1 and settle any half-finished holds before reopening sales. |
| Pay | Keep the same payment-attempt ID and show “Checking payment” when the result is unknown; never offer a fresh “Pay again.” | Ask the payment provider about that same attempt and [retry it safely](#safe-retries-after-an-unknown-payment) rather than create a second charge. |
| Send receipt | Record “receipt owed for O42” in permanent storage, even if the email service is down. | Send owed receipts, avoiding duplicates, and watch how long the oldest one has waited. |

<figure class="system-design-diagram">
<a href="{{ '/assets/images/cap-theorem/operation-choices.svg' | relative_url }}">
<img src="{{ '/assets/images/cap-theorem/operation-choices.svg' | relative_url }}"
alt="During a broken link, each checkout operation takes a different path. Browsing and cart edits continue with clearly labeled older or local data. Reserving the last seat pauses unless London owns the seat or reaches the authoritative record. An unknown payment shows Checking payment. Receipts are recorded as owed and sent later."
loading="lazy" width="900" height="760">
</a>
<figcaption>Figure 3. One product, five different answers during the same broken link.
The choice is made per operation, not once for the whole product.</figcaption>
</figure>

The checkout design must distinguish **a current value**, **an exclusive reservation**,
and **a known payment outcome**. Those are three different promises.

### Write the customer's screen before selecting the database

**Try it before reading the table:** write one sentence for Maya in each
version of the story. In the first, could you say “sold out” based only on
London's information? In the second, could you say “payment declined” based
only on a missing reply? Neither conclusion follows from what London knows.

| What we know about O42 | Honest screen text | Next action |
|---|---|---|
| Listing is old; no reservation yet | “Availability will be checked at checkout” | Perform the authoritative reservation |
| Cannot safely reserve S1 | “We can't confirm this seat right now” | Keep the selection; offer a retry or alternatives |
| Hold placed; payment reply missing | “Checking your payment. Please don't pay again.” | Track the existing attempt |
| Provider confirms a decline | “Payment declined; no ticket confirmed” | Release the hold on S1 |
| Valid hold and successful payment established | “Confirmed: seat S1, order O42” | Deliver receipt with safe retries |

**PM–engineer conversation**

**PM:** “Can we keep the entire site working during the broken link?”

**Engineer:** “Browsing can use the local copy. Selling the last shared seat
needs coordination unless London already has exclusive rights to that seat.”

**PM:** “Keep browsing, but separate ‘available on the listing’ from ‘reserved
for you.’ If we can't establish ownership, don't take a new payment.”

**Checkpoint:** availability is not an all-or-nothing badge for a product.
State the degraded behavior for each operation.

### Advanced detail: is “never double-sell” a law or a business choice?

**First read:** [continue to consistency contracts](#choose-a-consistency-contract-not-a-label).

So far, “one seat, one owner” has been treated as unbreakable. Often it should
be. But some businesses deliberately accept a small chance of breaking a promise
and plan how to apologize. Airlines overbook flights because some passengers
don't show up; when too many do, they offer compensation or rebooking. Hotels
relocate guests. Online retailers sometimes cancel an order for an item that
turns out to be out of stock.

Pat Helland and Dave Campbell describe this pattern in
[Building on Quicksand](https://arxiv.org/abs/0909.1788): when coordinating
everything is too slow or too fragile, a system can act on its best **guess**,
remember what it did, and **apologize** (compensate) when the guess proves wrong.
*Analogy:* a restaurant takes your order before checking the fridge; if the
dish has run out, the waiter returns with an apology and a suggestion.

For Maya's concert, compare two policies during a rare partition:

| Policy | What Maya experiences | Business cost |
|---|---|---|
| **Coordinate: pause sales of shared seats** | “We can't confirm this seat right now”; she may leave | Lost or delayed sales during the partition |
| **Guess and apologize: sell locally, resolve later** | A confirmation that, rarely, turns into “Sorry, S1 was double-sold; here is a refund or an upgrade” | Compensation cost, support work, damaged trust, and possible legal or regulatory exposure |

The second policy is a **product and business decision, not only a technical
one**. It can fit when partitions are rare, a good apology exists (for example,
an equivalent or better seat), and the customer impact is reversible. It fits
poorly when the promise is legally binding, the item is unique (a specific
front-row seat for a sold-out farewell show), the harm is irreversible, or the
apology would cost more than the lost sales.

**Questions a senior PM should settle with finance, legal, support, and engineering:**

- How often do we expect the risky situation, and how many customers per event
  could be affected? Use measured partition and conflict history where available.
- What is the expected cost of apologies (compensation plus support time plus
  churn) compared with the cost of pausing sales?
- Is there a good apology at all? Who approves it, and how fast can we deliver it?
- Which promises are never negotiable, such as charging a customer twice?

Even under a guess-and-apologize policy, the payment rule stays strict: Maya
must never be charged twice. Choosing to tolerate one risk does not relax every
other rule.

## Choose a consistency contract, not a label

The word **consistent** can mean several different customer promises. First
translate the term into a sentence about what Maya sees.

"Strong" needs a defined scope. For overlapping reads and writes, linearizability permits
either ordering; a read starting after a completed write must reflect it or a later write.

For shipping addresses, **read-your-writes** means the customer sees their own saved
edit within the guarantee's scope. A venue description might tolerate **eventual
consistency**: replicas converge after updates stop and communication and reconciliation
succeed. **Bounded staleness** adds an explicit time or version limit.

- **Read-your-writes:** Maya saves “12 Oak Street” and sees it when she refreshes.
  Another customer may still see the old value. *Like seeing your own correction
  on your copy of a form before everyone else receives it.*
- **Eventual consistency:** a venue photo changes and copies catch up later.
  *Like noticeboards across a campus being updated as staff reach them.*
  “Eventually” alone specifies no deadline.
- **Bounded staleness:** “this display is at most ten seconds behind.”
  *Like a train board carrying a promise about how recently it was refreshed.*
  If the service cannot maintain the bound, it may have to stop serving that view.
- **Linearizability:** any read begun after the completed sale sees S1 sold,
  or a later state. *Like everyone consulting one current master chart.*
  It doesn't mean every physical copy changes at the same instant.

**First read:** [skip the specialist contracts and examine conflicting edits](#convergence-needs-a-conflict-policy).

### Advanced detail: visibility and ordering contracts

These guarantees answer different questions rather than forming a single ladder:

| Contract | What the reader can rely on | PM consideration |
| --- | --- | --- |
| **Read-your-writes** | A client sees its own completed updates within the guarantee's scope. | Carry session/version context across retries and region changes. |
| **Eventual consistency** | Replicas converge if updates stop and the protocol's communication and reconciliation assumptions hold. | No fixed convergence deadline or protection against lost concurrent updates is implied. |
| **Bounded staleness** | Reads lag by no more than a specified time or version bound. | Maintaining the bound can require stopping reads or writes when replication falls behind. |
| **Monotonic reads** | A client does not move backward to an older observed version. | Session routing and failover can affect the guarantee. |
| **Sequential consistency** | One shared order preserving each client's program order, not necessarily cross-client real time. | Ordered does not necessarily mean current. |
| **Causal consistency** | Dependencies appear in order: a reply follows the comment it depends on. | Unrelated concurrent changes need not have a single global order. |
| **Consistent prefix** | Reads expose a prefix of the defined write order, rather than skipping earlier writes. | Not a general substitute for application-wide causal guarantees. |

Session consistency bundles scoped guarantees, not a universal global order.
[Azure Cosmos DB's documented choices](https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels)
provide a concrete example of why the exact service definition matters.

### Convergence needs a conflict policy

If two regions independently save different shipping addresses, reconnecting them does not
tell the application which one the customer intended.

Maya edits O42's address to “12 Oak Street” on her phone and “34 Pine Street”
on her laptop while the systems are disconnected. Both may say saved locally.
When communication resumes, finding both edits is not the same as choosing the
right address. *Analogy:* collecting two marked-up paper forms doesn't tell a
clerk which correction to keep.

- **Last-write-wins:** choose by a defined timestamp/order. Clock skew can affect
  timestamp-based ordering, and legitimate edits can be discarded.
- **Versions or version vectors:** detect stale or concurrent changes; detection does not
  itself resolve the conflict.
- **Application or user resolution:** merge compatible fields or ask which address to keep.
- **CRDTs:** conflict-free replicated data types merge supported operations deterministically,
  under their delivery/merge assumptions. Counters and some collaborative structures fit;
  arbitrary rules such as "only one owner of this seat" do not automatically fit.

**In plain words:** last-write-wins keeps one edit and may discard a real change;
versions reveal disagreement; user resolution asks Maya; a **CRDT** is a
special structure with built-in merge rules. A set of favorite venues can merge
additions from both devices, but a shipping address cannot usefully become
“both addresses,” and selling a seat twice cannot be repaired by averaging.

**Checkpoint:** ask engineering what concurrent edits look like in the screen,
not only whether the database “converges.”

Preallocating inventory rights to regions can permit local sales within each allocation,
but an exhausted region must stop or coordinate a transfer. This changes the coordination
boundary; it does not disprove CAP or provide unlimited availability.

## ACID, BASE, and business correctness

**Fresh reads alone do not prevent overselling.** Maya in London and Sam in
Seattle can each read “S1 free” from a perfectly current copy, then each send a
purchase. The reservation must check and claim S1 in one indivisible step, using a
suitable conditional update, lock, or transaction. *Analogy:* two people reading
the same “vacant” sign on a changing-room door both walk in unless the door locks
behind the first.

ACID describes transaction properties:

- **Atomicity:** all transaction changes take effect, or none do.
- **Consistency:** transactions preserve declared integrity constraints; application logic
  must still encode the intended business rules.
- **Isolation:** concurrent transactions interact according to the selected isolation level.
- **Durability:** committed changes survive the failures covered by the storage contract.

*One checkout example for all four:* record the S1 reservation and O42 together
(atomicity); enforce the rule that available stock cannot go negative
(consistency); prevent two simultaneous attempts consuming the same seat
(appropriate isolation and checks); preserve the committed result through the
specified machine failure (durability).

**Analogy:** a bank transfer must debit one account and credit the other together,
obey the account rules, handle other transfers safely, and not vanish after a restart.

ACID's C is not CAP's C. Local ACID transactions can coexist with asynchronously replicated,
stale regional reads.

### Advanced detail: transaction isolation

**First read:** [continue to the cross-service checkout](#back-to-checkout-transactions-across-services).

**Read uncommitted** may allow dirty reads; **read committed**
prevents them but permits other anomalies. **Repeatable read** stabilizes repeated reads,
with implementation-specific guarantees. **Snapshot isolation** gives a consistent snapshot
but can allow write skew: concurrent transactions change different rows and collectively
violate a rule. **Serializable** transactions behave like some serial execution;
**strict serializability** additionally respects real-time ordering.
[Jepsen's consistency guide](https://jepsen.io/consistency) distinguishes these guarantees.

**A concrete anomaly:** a roster has two on-call staff, Maya and Leo, and the
rule requires at least one to remain. Each transaction sees both on duty and
updates a different row to take its own person off duty. Under snapshot
isolation, both changes can commit without a same-row conflict, leaving nobody
on duty. That is **write skew**: each local decision looks valid, but the combined
result breaks the rule.

**Dirty read** means seeing a change that hasn't committed and may be undone.
**Serial execution** means one transaction after another. Serializable isolation
requires results equivalent to such an ordering; it need not literally run all
work one at a time. Ask which anomaly the product must prevent and what
constraint, locking, or retry behavior implements that requirement.

**BASE** means Basically Available, Soft state, Eventually consistent. It is a design
philosophy, not a theorem or a requirement to abandon transactions.

“Soft state” emphasizes that maintained state may evolve through background
propagation or expiry, not just the current user's action. Treat BASE as broad
shorthand, not a customer contract. Maya still needs specific answers about
saved edits, lost data, and conflict resolution.

### Back to checkout: transactions across services

The merchant's database and the payment provider are separate systems. A local
transaction cannot magically make them act as one. Two approaches address this:

- **Two-phase commit:** ask every participating transactional system “are you
  ready?” before a shared commit decision. *Like several people agreeing to
  exchange contracts only when all are ready.* It can leave participants
  waiting if the decision-maker disappears, and isn't something an arbitrary
  payment API necessarily supports.
- **Saga:** complete several local steps and undo earlier effects when a later
  step definitively fails. *Like booking a flight, then a hotel: if the hotel
  booking fails, you cancel the flight.* Cancellation may cost money or take
  time; it doesn't erase the fact that the flight was booked.

| Approach | What it provides | What the PM must allow for |
| --- | --- | --- |
| **Two-phase commit (2PC)** | Participants prepare, then follow one commit/abort decision across transactional resources. | Coordination latency; classic 2PC can leave prepared participants blocked while the coordinator/decision is unavailable. It does not independently choose transaction isolation. |
| **Saga** | A sequence of local transactions, with compensating actions when later steps fail. | Intermediate states are visible; compensation can fail or need manual intervention. A refund is not an invisible rollback. |

For example, reserve inventory, attempt payment, then release the reservation after a
**definitive decline**. A timeout may hide a successful charge: keep an explicit pending
state and reconcile before releasing, or follow a defined cancellation/refund policy.
Specify hold expiry and late payment outcomes so a charged buyer is not silently left
without a seat. Define what happens if releasing the hold also fails. A
[saga](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga) needs ownership,
retries, and reconciliation, not just a diagram.

**Key distinction:** “payment declined” is an outcome; “payment request timed
out” means we do not know the outcome. Never release S1 simply because Maya's
phone stopped hearing the provider, then charge her again with a new attempt.

**Checkpoint:** a transaction protects a business rule inside one database.
Across separate systems, such as the merchant and the payment provider, you need
an explicit workflow with pending states, repair steps, and an owner.

## Replication, consensus, and quorums

**Replication copies the same data** for resilience, locality, or read capacity.
**Sharding splits different data** across nodes for capacity and throughput. Systems often
replicate each shard.

For our store, shards can hold different concerts and replicas can copy each concert's
records. This spreads independent sales, not contention for one final seat.

*Analogy:* **replication** photocopies the same concert chart for another desk;
**sharding** puts different concerts into different filing cabinets. Adding
cabinets helps store more concerts. It doesn't make two copies of S1 safe to
sell independently.

### What does “saved” acknowledge?

With **synchronous replication**, acknowledgment waits for specified replicas or a quorum.
With **asynchronous replication**, it can precede propagation to other replicas, lowering
write-path coordination but allowing stale reads and possible acknowledged-write loss if
failover promotes a lagging copy.

Ask what acknowledgment means: received in memory, persisted, or committed under a
protocol? Replication is not a backup: deletion and corruption propagate too.

An **acknowledgment** is the reply saying a step completed. **Memory** is the
computer's working space, which can disappear after a crash; **persisted** means
written to storage under its failure contract.

Suppose Seattle confirms O42, then fails before London receives it. If we
promote London's old copy, O42 can disappear. Asynchronous copying was faster,
but that speed carried a data-loss risk. With synchronous copying, the reply
waits for the protocol's required copies, trading time and some availability
for a different failure boundary.

**PM question:** “Which failures can a confirmed order survive?” Ask for the
configuration and a recovery test, not a promise that “we have replicas.”

### Agreement is a protocol, not a replica count

**Consensus** lets servers agree on decisions such as which reservations committed.
A **quorum** is a set of participants sufficient for a particular protocol step.

*Analogy:* a five-person committee needs three agreeing votes to act. If two
members are unreachable, the other three may still make progress; if the
committee splits into groups of two and three, only the three can act under
that rule. The rules must also prevent old decisions being contradicted.
Counting votes alone is not a complete data protocol.

Paxos and [Raft](https://raft.github.io/) support agreement on decisions such as a replicated
log. In a conventional majority-based group, **five voting members require three**.
Two may be unavailable while the remaining communicating majority makes progress, subject
to the protocol's timing and recovery assumptions. Standard Raft/Paxos are not Byzantine
fault-tolerance protocols: they do not cover arbitrary malicious behavior.

Voters, non-voting read replicas, and witnesses are not interchangeable. Placing three of
five voters in one region makes that region's loss fatal to majority availability.
Spreading voters changes both failure tolerance and coordination latency.

### Advanced detail: quorum overlap

**First read:** [continue to safe ownership after failover](#back-to-checkout-who-may-write-after-failover).

In quorum-based storage, let **N** be the replica count, **R** the read set size, and
**W** the write acknowledgment set size. With fixed replica membership, **R + W > N**
ensures read/write overlap; **W > N/2** ensures write/write overlap. For N = 3,
R = 2 and W = 2 satisfy both. These inequalities alone do **not** establish linearizability:
version ordering, concurrent writes, recovery, and the actual quorum protocol still matter.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/cap-theorem/replication-sharding.svg' | relative_url }}">
<img src="{{ '/assets/images/cap-theorem/replication-sharding.svg' | relative_url }}"
alt="Replicas hold the same keys; shards hold different subsets and can each have replicas. A separate five-voter example needs three communicating voters plus protocol rules for progress."
loading="lazy" width="900" height="820">
</a>
<figcaption>Figure 4. Data placement, redundant copies, and agreement solve different
problems. Replica count alone does not establish consistency or durability.</figcaption>
</figure>

### Back to checkout: who may write after failover?

Prevent **split brain**, where two writers believe they are authoritative.
Storage-enforced **fencing** tokens or epochs reject a former owner's writes after
ownership changes. Simply rerouting shoppers to London cannot enforce that rule.

**Failover** means switching service to a replacement after a failure.
Imagine Seattle appears dead, London takes over, and Seattle wakes up thinking
it still owns S1. That is split brain.

*Analogy:* replacing the duty manager is unsafe if both managers retain a key
that can authorize sales. A fencing token is more like a numbered authorization
that the storage system checks: after version 8 replaces version 7, writes
carrying version 7 are refused. The old manager's belief no longer matters.

**Checkpoint:** a routing change sends customers somewhere else; a safe ownership
change determines who is allowed to change the records. You need both.

## Sharding: Scale data without hiding the boundaries

[Sharding](https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding)
can relieve storage and write-throughput limits, but the shard key becomes a product
constraint: it determines locality, hot spots, migration work, and transaction boundaries.

The **shard key** chooses the cabinet: for example, `concert_id`. All records
for concert C17 go together. A **hot shard** is a cabinet receiving far more
work than its neighbors.

Suppose most concerts sell a few tickets, but C17 attracts thousands of buyers
at once. Splitting by concert spreads ordinary traffic but leaves C17 crowded.
Sharding is useful when data size or write load exceeds simpler approaches.
Defer it when a better database query or a larger machine solves the actual bottleneck:
more cabinets bring routing and migration work.

**First read:** [continue to the popular-concert problem](#back-to-checkout-a-popular-concert-is-still-a-hot-key).

### Advanced detail: shard placement strategies

| Strategy | Strength | Trade-off |
| --- | --- | --- |
| **Range** | Efficient scans over adjacent keys | Sequential writes or popular ranges can create hot shards. |
| **Hash** | Often spreads keys more evenly | Range queries fan out; simple modulo placement can move many keys when shard count changes. |
| **Consistent hashing** | Limits redistribution when membership changes | Movement and balance depend on implementation; a single hot key remains hot. |
| **Directory-based** | Explicit tenant placement and migration | The routing directory becomes a critical dependency. |
| **Geographic** | Locality and approved regional placement | Uneven demand, cross-region access, and relocation become harder. |

### Back to checkout: a popular concert is still a hot key

A large tenant or viral item can overload one shard while others sit idle. Options include
key redesign, splitting, dedicated capacity, caching, read replicas, or partitioned counters
where merging is valid. Resharding needs safe routing changes and online migration plans.

Cross-shard joins and transactions can add fan-out or coordination. Co-locate related data
where practical, without creating an oversized tenant shard. Before sharding, test simpler
options: indexes, query/data-model improvements, vertical scaling, and read replicas.
Those can postpone sharding, but replicas do not remove a primary write bottleneck.

In plain language, a **join** combines related records; **fan-out** asks several
places for pieces of an answer; **co-location** keeps related records together.
If O42's seat, order, and customer records are in different cabinets, a single
checkout may have to coordinate several cabinets.

**PM question:** “What becomes harder for a large customer, a popular concert,
or a move to another region under this key?” A partitioning decision can become
a pricing, onboarding, and migration decision too.

**Checkpoint:** sharding adds room for more data and more writes, but the shard
key quietly decides what is fast, what is crowded, and what is hard to move later.

## Global availability and load balancing

Multiple regions address distance and regional failures, but deployment count is not an
availability guarantee.

**Load balancing** distributes incoming requests across working servers.
*Analogy:* a receptionist directs shoppers to open checkout desks. Opening more
desks doesn't help if all must ask the same unavailable stockroom for S1.

Start with three distinct choices:

- **Active-passive:** Seattle normally serves; London is a standby. Think of a
  reserve desk that must be prepared before opening.
- **Active-active applications:** both desks serve shoppers, but their orders
  may still depend on Seattle's data authority.
- **Multiple data writers:** both regions accept changes under a defined
  coordination or merge protocol. This needs explicit conflict and ownership rules.

Do not assume the third follows automatically from the second.

**For Maya's concert:** with active-active applications and Seattle as the
authoritative record for shared seats, London serves pages quickly but still
asks Seattle before placing a hold on S1. If the link breaks, London keeps
serving pages, while holds on shared seats pause. That is exactly the
per-operation behavior from [the checkout promise](#what-should-checkout-promise).

**Checkpoint:** routing decides where a shopper's request goes; data
authority decides who may change a record. Two serving regions do not mean two
safe writers.

| Topology | Benefit | Critical question |
| --- | --- | --- |
| **Active-passive** | One serving region with a recovery destination; simpler write ownership | How warm is the standby, how far behind is its data, and how long does promotion take? |
| **Active-active applications** | Multiple regions serve traffic | Do all writes still depend on one authoritative region? |
| **Multi-region data writes** | Potentially local write acceptance | Are writes globally coordinated, assigned to per-entity owners, or independently accepted and merged? |

A data service can accept writes through multiple regional endpoints yet coordinate them
globally. Independent multi-writer replication is a different contract. Neither automatically
provides conflict-free updates or zero downtime.

Routing has three levels: **global traffic management** selects a region, **regional load
balancing** selects an instance, and **application routing** selects a service or data owner.
Layer 4 routing uses transport information such as IP/port; Layer 7 understands HTTP hosts,
paths, and headers.

### Advanced detail: routing and shared dependencies

**First read:** [continue to caching](#caching-fast-does-not-mean-current).

An **instance** is one running copy of application software. IP addresses and
ports identify network destinations; **HTTP** is the web request/response
protocol. A Layer 7 router can distinguish a catalog URL from a payment URL,
where a Layer 4 router directs connections without interpreting those web details.

Round robin rotates requests; weights favor higher-capacity instances; least-connections
or response-time routing uses observed load. Hash affinity keeps related traffic together
but can create hot spots. Proximity helps only if the region has healthy dependencies
and spare capacity.

Failover depends on health detection, routing propagation, DNS caches, existing connections,
client retries, and spare regional capacity. Sticky sessions are not durable storage.
Load balancers neither fix an overloaded shared database nor decide which replica is safe
to promote.

Residency applies to **replicas, caches, backups, logs, and recovery destinations**, not
just the primary database. Review tenant isolation, authentication, encryption, secrets,
and auditability across regions. A global identity or control-plane dependency can defeat
otherwise independent deployments.

**DNS** maps a service name to its network destination. Cached answers and
already-open connections can keep clients using an old destination after a
change. **Sticky sessions** keep a client visiting the same application
instance; if its only saved state was in that instance's memory, affinity
doesn't restore it after failure.

**Residency** means where data is permitted to be stored or processed.
**Tenant isolation** prevents one customer organization accessing another's data.
A **control plane** manages the service, as distinct from the path handling
customer requests. During a regional outage, safe takeover may still depend
on that management system or on the service that verifies a user's identity.

## Caching: Fast does not mean current

A **cache** keeps a previously fetched answer to avoid repeating the original work.
For checkout, that can make the listing faster without making its stock count authoritative.
Browser caches, CDNs, application-local caches, distributed caches, and database page caches
reuse data at different layers; a CDN places cacheable content near readers.

*Analogy:* a clerk keeps yesterday's concert schedule on a sticky note to answer
routine questions quickly. The note saves a trip to the filing cabinet, but it
doesn't become the authority to sell the last seat.

**CDN**, content delivery network, means nearby servers serving reusable content,
such as venue images. A **cache hit** finds a saved answer; a **miss** must fetch
one from the source. Cache images and permitted listings to speed browsing.
Don't use an old cached “S1 free” as permission to confirm O42.

With [cache-aside](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside),
read the cache first; on a miss, read the database and populate the cache. On updates,
write the authoritative database and invalidate the entry. Even this can race: an earlier
reader can insert an old value *after* invalidation.

Walk through the race: a reader fetches “S1 free” and is delayed; Seattle sells
S1 and removes the cached entry; the reader finally places its old answer in
the now-empty cache. **Invalidation** means removing an answer known to be
outdated, not a guarantee that no stale answer can return.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/cap-theorem/cache-race.svg' | relative_url }}">
<img src="{{ '/assets/images/cap-theorem/cache-race.svg' | relative_url }}"
alt="A reader fetches S1 free; a writer records S1 as sold and invalidates the cache; the delayed reader then repopulates the cache with S1 free. Checkout still needs an authoritative reservation."
loading="lazy" width="900" height="780">
</a>
<figcaption>Figure 5. Correct database state does not guarantee a current cache.
Freshness controls and authoritative reservation checks address different risks.</figcaption>
</figure>

### Advanced detail: cache writes and expiry

**First read:** [continue to the authoritative recheck](#back-to-checkout-recheck-before-confirming).

- **Write-through:** the write path updates the backing store and cache; added latency and
  partial failures still need handling.
- **Write-behind:** persist after accepting the cached write; durability depends on what
  happens if the cache or pending-write log fails.
- **Write-around:** bypass the cache for writes; handle existing stale entries and expect
  later misses.

Use time-to-live (TTL), versioned keys, explicit/event-driven invalidation, or refresh.
TTL limits an entry's residence time, not necessarily source-data staleness: a lagging
replica can supply old data again. Invalidation events can also be delayed or lost.

*Analogy:* throwing away a sticky note every minute doesn't make it current
if the replacement is copied from yesterday's chart.

Combine duplicate fetches (**request coalescing** or **single-flight**), stagger expiry
times (**TTL jitter**), or preload likely reads (**warming**) to avoid a **cache stampede**:
many misses hitting the database together. **Stale-while-revalidate** serves an old answer
while refreshing it; use it only with explicit freshness limits.

### Back to checkout: recheck before confirming

Stale imagery may be acceptable; price and inventory require authoritative validation.
Scope private cache keys to the user, tenant, and permissions. Measure stale responses
and customer latency, not just cache hits.

**Checkpoint:** a cache optimizes a permitted answer. It does not decide which
answers are permitted, enforce reservations, or replace access-control checks.

## Messaging, retries, and asynchronous work

Queues and event streams separate a critical transaction from slower notifications,
analytics, or fulfillment work. They absorb bursts, not a permanent capacity deficit.
They also introduce backlog, duplicates, ordering constraints, and delayed completion.

### A receipt can wait; the payment outcome cannot be invented

After confirming O42, the system can send Maya's receipt **asynchronously**:
record the work and let another process do it later. **Synchronous** work must
finish before the current action can finish. A **worker** performs background tasks.

*Analogy:* a kitchen places order tickets on a rail. The cashier need not stand
beside the cook, but someone must keep the ticket until the meal is prepared.
A **queue** hands out jobs for processing; an **event stream** retains a sequence
of facts, such as “O42 confirmed,” that different consumers can read.

A **backlog** is unfinished work. If 100 receipt jobs arrive each second and
workers complete 80, the queue grows by 20 jobs each second. It absorbs a brief
burst, but cannot fix a permanent shortage of processing capacity.

**At-most-once** delivery may lose messages. **At-least-once** delivery may duplicate them.
**Exactly-once** semantics apply only within a defined processing/transaction boundary;
they do not automatically cover an external payment API.

For receipts, a duplicate email is annoying. For charges, a duplicate is a
financial correctness failure. **Delivery** of a job and the **effect** of that
job are separate: a worker can process a job, lose its reply, and receive it again.

### Safe retries after an unknown payment

**Idempotency** means repeating the same logical request does not repeat its
effect under a defined contract. *Analogy:* pressing a lift button twice requests
one lift, not two. For a payment API, the protection needs an identifier, storage,
and a retention window; it is not a property of the button's appearance.

Give O42's logical payment attempt the identifier **P42**. **Retry** means
asking again about P42, not silently creating payment P43. **Reconciliation**
means checking recorded outcomes against the provider and resolving disagreement.

Suppose a charge succeeds but its response disappears. The merchant cannot infer failure.
Record a logical payment attempt ID durably **before** contacting the provider. The
provider's [idempotency contract](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)
must ensure that retries with the same key and payload do not create another charge
within its documented window. Define key scope, retention, and payload-mismatch handling.
The provider must atomically protect its own effect and deduplication state; the
merchant cannot atomically commit an external charge with its local database update.
Query the original attempt or retry within the provider's contract. After the window
expires, reconcile rather than guess by submitting a new charge.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/cap-theorem/payment-uncertainty.svg' | relative_url }}">
<img src="{{ '/assets/images/cap-theorem/payment-uncertainty.svg' | relative_url }}"
alt="Order O42 uses payment attempt P42. A provider charge succeeds but the reply is lost. The merchant keeps Checking payment, queries or safely retries P42, and confirms only after establishing payment and valid seat ownership."
loading="lazy" width="900" height="740">
</a>
<figcaption>Figure 6. A missing reply is uncertainty, not a decline. Reuse the
logical attempt only within the provider's contract; reconcile late outcomes.</figcaption>
</figure>

**Try it:** Maya reloads after a lost reply. Should the screen offer a fresh
“Pay again” action?

**Model reasoning:** first restore P42 and check its outcome. A new payment
attempt can create a second charge. If the provider cannot be reached, keep an
honest pending state and an owned recovery path.

### Keep the receipt job tied to the committed order

A **transactional outbox** records a database update and an event-to-publish in the same
local transaction; a relay publishes it later. The relay can retry, so consumers still
need deduplication. This avoids the gap between "order committed" and "event published"
without pretending that the database and queue share a magical transaction.

*Analogy:* file the order and a “send receipt” slip in the same protected folder.
Later, a courier takes slips to the delivery desk. If the courier repeats a
delivery, the desk still needs to recognize the order ID.

Use an outbox when losing the event after a successful save would violate the
workflow. It closes a specific database-to-publication gap, not every downstream
failure. **Deduplication** recognizes previously processed work; **dead-letter
handling** separates repeatedly failing work for investigation; **replay** runs
retained work again through a safe process.

Choose ordering scope, often per order or conversation rather than globally. Provide
dead-letter handling and safe replay. Customer states such as **pending**, **confirmed**,
and **failed** should match actual durability and processing milestones. In a messaging
app, local composition, server acceptance, recipient delivery, and reading are separate
events. Infrastructure guarantees must become end-to-end product guarantees.

**Checkpoint:** “confirmed” should mean the order is confirmed, not merely that
a background job was queued. “Receipt pending” can be separate from “payment pending.”

## Capacity, reliability, and recovery

**Vertical scaling** adds resources to one machine; **horizontal scaling** adds machines.
Stateless application instances are relatively easy to add. Stateful services need data
placement, recovery, and coordination; autoscaling also takes time to provision and warm.

*Analogy:* vertical scaling gives one checkout desk a faster till; horizontal
scaling opens more desks. A **stateless** desk keeps no unique customer information
between requests, so another can take over. A **stateful** component retains
information that must survive or move safely.

**Throughput** is how much work completes per second. **Saturation** means a
resource is approaching its usable capacity. A store can have a fast individual
checkout and still be unable to serve everyone arriving at once.

Measure completed **throughput** alongside latency, saturation, and queue age. P50 is the
median; P95 and P99 reveal slower experiences that an average can hide. A high fan-out
request may wait on its slowest dependency.

At **P95 = 200 milliseconds**, 95% of the measured actions finish in 200 ms or
less; the remaining 5% take longer. **P99** looks further into the slow end.
Define the action, population, and measurement window before interpreting these
numbers. They are not averages and do not establish correctness.

### Advanced detail: capacity calculations and overload controls

**First read:** [continue to meaningful reliability targets](#make-reliability-measurable).

**Little's Law:** average in-flight work = average throughput x average time in system.
At a stable 1,000 requests/second and 0.2 seconds average duration, that is 200 in-flight
requests, not a recommendation for 200 servers. Use consistent boundaries and long-run
averages; a continuously growing backlog is not stable operation.

Limit incoming work (**rate limits/admission control**) and queue size. Slow producers
when consumers fall behind (**backpressure**) or reject excess work (**load shedding**).
Space bounded retries farther apart with random variation (**backoff with jitter**).
Temporarily stop calls to failing dependencies (**circuit breakers**) and isolate resource
pools (**bulkheads**), so delayed receipts do not exhaust checkout capacity.

These are different tools, not interchangeable solutions:

| Tool | Everyday picture | Checkout use and limit |
|---|---|---|
| Rate limit / admission control | Admit only as many shoppers as desks can handle | Protect capacity, but make the refusal and retry policy explicit |
| Backpressure | Kitchen asks the cashier to slow new orders | Helps only when upstream producers can respond |
| Load shedding | Stop admitting excess work rather than trapping everyone in a queue | Prioritize carefully; count rejected eligible requests as service failures |
| Backoff with jitter | Shoppers retry at spaced, varied times | Avoid a synchronized retry surge; cap attempts and duration |
| Circuit breaker | Temporarily close a route to a desk known to be failing | Reduces repeated futile work; needs a safe test for reopening |
| Bulkhead | Separate receipt and payment work areas | A receipt backlog cannot consume all payment resources; isolation costs capacity |

In multi-tenant products, quotas, fair scheduling, resource pools, reservations, and
tenant-aware placement reduce noisy-neighbor effects at a utilization/cost trade-off.
Here **noisy neighbor** means one customer's heavy workload harms another.
Separate limits or capacity can protect customers, but leave resources unused.
CAP alone does not explain overload or performance.

### Make reliability measurable

An **SLI** measures behavior; an **SLO** sets its target and window; an **SLA** is an agreement
with defined consequences. [Google's SRE guidance](https://sre.google/sre-book/service-level-objectives/)
separates these terms. Define success for the customer journey, not just HTTP responses.

*Analogy:* the queue-time measurement is the indicator; “95% served within
five minutes this month” is the objective; a contract specifying remedies if
the promise is missed is an agreement.

For O42, an HTTP success response containing “Checking payment” does not mean
checkout completed. Conversely, a correct “sold out” answer is a completed
decision even though it did not produce a sale. Separate **service reliability**
from **purchase conversion**.

**First read:** [skip the uptime arithmetic and go to recovery targets](#recovery-targets-are-not-recovery-evidence).

### Advanced detail: uptime and error budgets

For a time-based target, **downtime allowance = period x (1 - availability)**:

| Availability | Allowance over a 365-day year |
| --- | --- |
| 99% | 3.65 days |
| 99.9% | 8.76 hours |
| 99.95% | 4.38 hours |
| 99.99% | 52.56 minutes |
| 99.999% | Approximately 5.26 minutes |

These are arithmetic examples, not provider SLA terms. For a request-based 99.9% SLO, the
error budget is 0.1% of eligible requests in the defined window, not automatically a number
of downtime minutes.

An **error budget** is the permitted share of misses under that particular
objective, not permission to oversell seats or duplicate charges. A metric
for returned responses can look excellent while orders are stuck indefinitely.

### Recovery targets are not recovery evidence

**RPO**, recovery point objective, bounds acceptable data loss, commonly expressed as a
time window. **RTO**, recovery time objective, targets restoration time. Neither is evidence
that recovery works. Test failover, failback, and restoration from isolated backups.
Multi-zone replication addresses different failure domains from multi-region recovery;
shared software, credentials, or control planes can still cause correlated failures.

*Analogy:* after losing a paper ledger, RPO asks “how many recent entries can we
afford to reconstruct or lose?” RTO asks “how soon must the desk serve again?”
Restoring yesterday's ledger quickly meets neither a zero-loss promise nor a
promise about today's ownership.

An illustrative **RPO of one minute** allows a defined loss window, not one
minute of downtime. An **RTO of fifteen minutes** targets restoration within
that period under the defined incident and starting point. Neither guarantees
success until tested. **Failback** is returning to the original region after it
is safe again; it can introduce another ownership change.

**Checkpoint:** specify the data class, incident, start and end of recovery,
and customer remediation. Financial records and venue photos need different
loss policies.
## Put it together: A global checkout

Consider this simplified architecture. Both regions can serve application traffic, but
critical operations still need valid data authority and an idempotent payment path.

The normal journey is **reserve the seat → record a payment attempt → establish its
outcome → confirm the order and record notification work → deliver the receipt**.
An unknown payment stays pending; a definitive decline follows the hold-release policy.
Order confirmation must validate that the reservation is still valid. If payment succeeds
after a hold expires, reconcile or refund rather than promise a seat already sold.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/cap-theorem/global-checkout.svg' | relative_url }}">
<img src="{{ '/assets/images/cap-theorem/global-checkout.svg' | relative_url }}"
alt="Global routing reaches regional load balancers, applications, and catalog caches. Both regions depend on replicated inventory/order authority and an idempotent payment API. A committed outbox feeds a queue and workers asynchronously."
loading="lazy" width="900" height="1080">
</a>
<figcaption>Figure 7. Solid arrows show request dependencies; dashed arrows show background
work. Serving traffic in two regions does not imply independent, safe writes.</figcaption>
</figure>

Return to the failure contract: the listing can remain useful, but reservation and payment
must meet their own guarantees. Measure them separately:

- **Processing reliability:** as a hypothetical target, 99.99% of eligible checkout
  attempts reach a correct terminal outcome within 60 seconds over 30 days. Count each
  authorized, well-formed attempt within published quota once by ID, including timeouts.
  Count overload-induced failures; do not exclude attempts because the system failed.
  A legitimate sold-out or payment-declined outcome qualifies; an infrastructure error
  or unresolved payment does not.
- **Uncertainty:** track attempts still pending after 60 seconds, with an owner to resolve
  them. Returning "pending" is not the same as completing checkout.
- **Conversion:** completed purchases divided by checkout attempts measures a different
  business outcome. No confirmed oversells or duplicate logical charges are correctness
  rules, not routine allowances inside the reliability budget.

Browsing might separately target P95 below 200 ms. Recovery might target RTO below
15 minutes and RPO below one minute **for non-ledger data**. Do not quietly apply that
loss tolerance to financial records.

### Make the illustrative promise testable

The targets above are **teaching assumptions**, not measured guarantees.
If one million eligible checkout attempts occur in a 30-day window, a 99.99%
target permits at most 100 attempts missing the correct terminal-outcome
deadline. Pending beyond 60 seconds counts as a miss even if it succeeds later.
Duplicate logical charges and confirmed oversells remain forbidden, not “allowed
failures” to spend from that budget.

Instrument the journey by O42 and P42, with a server-observed attempt start,
reservation outcome, payment outcome, and final order state. If an attempt is
accepted into the measured population and its final outcome is missing, count
it as a miss. Also account for eligible attempts rejected at the service edge;
a database-only metric would hide them.

**Evidence needed:** measure end-to-end behavior under representative load;
test a broken regional link, a failed node, and a lost successful-payment reply;
then inspect records and the customer's screen. A small passing test shows a
particular case works, not that a four-nines objective is sustained.

The combined objective may be infeasible during a long provider outage.
Then the team must change the dependency design, accepted target, or product
scope openly. Do not redefine “pending” as success to make the dashboard green.

Routing succeeds only if the destination has capacity, required dependencies, and the right
data authority. During recovery, fence old writers, catch up replicas, resolve conflicts,
replay work, and verify invariants before declaring success.

An **invariant** is a rule that must remain true, such as “S1 has at most one
confirmed owner.” After the connection returns, don't immediately declare the
system repaired. Check O42's reservation, P42's provider result, and receipt
work; resolve uncertain or conflicting states with an assigned owner.

*Analogy:* after two desks reconnect, merely reopening the telephone line does
not reconcile their marked-up charts or cancel an incorrectly issued ticket.
Recovery includes repairing records and helping affected customers.

<figure class="system-design-diagram">
<a href="{{ '/assets/images/cap-theorem/recovery.svg' | relative_url }}">
<img src="{{ '/assets/images/cap-theorem/recovery.svg' | relative_url }}"
alt="Recovery checkpoints: detect and contain, establish safe authority and fence old writers, reconcile and replay, then verify invariants and capacity before restoring operations."
loading="lazy" width="900" height="790">
</a>
<figcaption>Figure 8. These are conceptual checkpoints, not a universal failover algorithm.
Some work can run in parallel; the protocol and tested runbook determine the sequence.</figcaption>
</figure>

### Run the incident, not only the recovery

Recovery mechanics are engineering work. Deciding what customers experience
during the incident is shared work, and the PM should help write it **before**
the first incident. *Analogy:* a theater's fire plan says who stops the show,
what the announcement says, and when the audience may return. Nobody drafts it
while the alarm is ringing.

Here is an illustrative playbook for “pause shared-seat sales in London.”
The reservation service refuses the **first** hold it cannot safely place;
it never waits for an alert to start protecting seats. The incident threshold
decides when to stop offering new reservations more broadly. Think of a till
that won't issue a ticket without a valid seat: putting up a “sales paused”
sign helps the queue, but the sign isn't what prevents a double sale.

| Question | Example answer for Maya's concert |
|---|---|
| **Alert:** when do we escalate? | For example, 30 seconds of failed checks against the authoritative record alerts the on-call engineer. No unverified hold was allowed during those 30 seconds. |
| **Decision owner:** who switches it on? | The on-call engineer may switch it on immediately; the incident lead and PM are notified |
| **Mechanism:** how is it switched on? | A **kill switch** (a setting changed without a new release) stops new shared-seat holds on the server, including requests from already-open pages. Hide “Buy” too; keep browsing and order-status checks open. |
| **Customer message** | “New reservations are paused. If your order says ‘Checking payment,’ please don't pay again. We'll update that order when we know the result.” |
| **Support script** | Look up O42 and its original payment attempt. Report a charge or decline only when verified. Otherwise say, “We're still checking that payment. You don't need to pay again.” Keep the case open for follow-up; don't promise the seat. |
| **Status page** | A public status update within an agreed time, updated at a regular interval |
| **Exit criteria:** when do sales reopen? | Link healthy, pending holds and payments reconciled, double-ownership check passed, and capacity confirmed for the returning rush |
| **Afterwards** | Contact every customer whose order stayed uncertain, compensate where the policy says so, and hold a blameless review (one focused on fixing the system rather than blaming people) |

Two traps to plan for. First, **reopening is its own risk**: everyone who was
waiting returns at once, so reopen gradually. Second, a kill switch that has
never been tested may fail when needed; rehearse it.

**Checkpoint:** a good incident plan names the trigger, the owner, the words
customers see, and the conditions for reopening. It is written and rehearsed
before it is needed.

The same reasoning transfers: calendar room booking needs exclusive ownership; a messaging
app's presence indicator may tolerate staleness. A financial ledger, social reaction count,
and analytical dashboard need different contracts, even inside one product.

### Technology names come after the promises

| Layer | Purpose in our example | Candidate technologies | What to verify |
|---|---|---|---|
| Relational / SQL database | Related seat, order, and payment-attempt records with explicit constraints and transactions | PostgreSQL, Azure SQL | Isolation, atomic reservation, replication, and failover contract |
| NoSQL database | Non-relational document or key-based storage for a fitting access pattern | Azure Cosmos DB, Amazon DynamoDB | Exact consistency mode, transaction scope, key design, and regional behavior |
| Cache | Faster permitted listings and reusable answers | Redis | Freshness, access scoping, invalidation, and cache failure behavior |
| Queue or event stream | Receipt jobs or retained order events | Azure Service Bus, Apache Kafka | These are not identical abstractions: verify replay, ordering, delivery, and consumer behavior |
| Routing | Reach a working application and correct data owner | NGINX, managed cloud traffic-management and load-balancing services | Dependency health, capacity, existing connections, and safe ownership |

**SQL** is a language commonly used with relational databases, which organize
related records into tables. **NoSQL** is a broad family of non-relational models,
not a synonym for “eventually consistent.” Neither family fixes a whole product's
CP/AP behavior. Validate the selected service's exact mode, topology, and scope
with engineering rather than treating this list as an architecture recommendation.

## Explaining CAP in a PM interview

Interviewers rarely want the proof. They want to see whether you can turn a
broken connection into a sensible customer promise. *Analogy:* a good answer
sounds like a shop manager explaining what each till does when the stockroom
phone dies, not a textbook definition recited from memory.

**Sample prompt:** “Our ticketing app runs in two regions. What happens if
they lose contact?”

**Weak answer:** “CAP says pick two of three. We'll choose AP because
availability matters most.”

Why it is weak: partitions aren't optional, “AP” is applied to the whole
product, and nothing says what Maya sees or what must never happen.

**Stronger answer, in four moves:**

1. **Name the operations.** Browsing, cart edits, reserving the last seat,
   payment, and receipts.
2. **State the invariant.** One seat has at most one confirmed owner; one
   logical payment produces at most one charge.
3. **Choose behavior per operation during the partition.** Browsing continues
   from a possibly stale copy, clearly labeled; reserving a shared seat pauses
   unless the region already owns it; an unknown payment stays “Checking.”
4. **Cover the healthy day and recovery.** Coordination adds latency even
   without failures (PACELC). After reconnecting, reconcile pending orders
   before reopening sales.

**If you're unsure of a technical detail,** say so and reason from the promise:
“I'd confirm with engineering whether our database can guarantee this across
regions; if not, I'd allocate seats per region or pause confirmation.” That is
stronger than naming a product you can't defend.

**Practice prompts (try each in two minutes):**

- A shared shopping-list app loses its connection while two family members add
  items. What may continue, and what does reconnection need to do?
- A bank app shows an account balance and allows withdrawals. Which operation
  could tolerate an older copy, and with what label?
- A ride-hailing app shows nearby cars and assigns one driver. Where must the
  system coordinate?

**Model hints:** list additions usually merge safely, though deletions and
edits need a conflict rule; a withdrawal that could overdraw needs an
authoritative check, while a balance view may show “as of 10:02”; car positions
can be slightly old, but one driver must not be assigned to two riders.

## Practice: transfer the reasoning to another product

### Calendar: a room booking and a meeting description

Maya and Leo both try to book room R1 for 10:00–10:30 while two regional systems
cannot communicate. Separately, Maya edits a meeting description.

**Your task:** define what may continue, what needs coordination, and what the
screen should say if the result is uncertain.

**Model reasoning:** a confirmed exclusive room booking needs a safe atomic
reservation or previously allocated authority. Pause confirmation without that
authority. The description may be editable locally with a clearly pending state,
version checks, and an explicit conflict policy. If simultaneous descriptions
cannot be merged meaningfully, ask the user instead of silently overwriting.
Making a booking read current does not by itself prevent two concurrent bookings.

### Messaging: “online” and “sent” are different promises

Leo's online indicator is a little old; Maya sends message M7. The acceptance
reply disappears.

**Model reasoning:** presence may tolerate a defined freshness limit. M7 needs
its logical ID preserved across retries so repeated requests don't create
multiple visible messages. “Pending” means the client lacks confirmation;
“accepted” means the service reached its specified storage milestone;
“delivered” means the recipient-side delivery milestone, not that Leo read it.
Different operations in the same app need different guarantees.

### Healthcare: a clinic appointment and a medication list

A clinic network runs its booking app in two regions. During a broken link,
patient Priya tries to book Dr. Lee's last 9:00 slot, and a nurse in the other
region updates Priya's medication list.

**Your task:** decide what each operation does during the partition, what the
screens say, and which policy from the
[“law or business choice?”](#advanced-detail-is-never-double-sell-a-law-or-a-business-choice)
discussion could apply.

**Model reasoning:** the appointment resembles S1: one slot, one patient. Pause
confirmation unless the region owns that doctor's schedule, and offer a waitlist
or another slot. A guess-and-apologize policy is weaker here than for concert
seats, because a double-booked appointment wastes a sick patient's trip.
Medication data raises the stakes further: a clinician must not act on an
outdated list without knowing it. Show “last confirmed at 08:41; recent changes
may be missing,” prevent silent overwrites, and route conflicts to a clinician
for review. Viewing the clinic's opening hours can safely use an older copy.
Check the actual clinical-safety and regulatory requirements with experts; this
exercise is illustrative, not medical or legal guidance.

## Practice for seasoned PMs: negotiate the promises

**Illustrative constraint set:** the team has six weeks to launch London,
no additional on-call staffing, and a cross-region operating budget capped at
20% above the current baseline. Leadership wants local browsing below 200 ms
at P95 and all checkouts completed correctly within 60 seconds at 99.99%
over 30 days. No duplicate logical charges or confirmed double sales are allowed.

Engineering reports that local catalog caching is feasible, but a small prototype
does not establish regional-loss recovery or the checkout reliability target.
The payment provider can become unreachable for longer than 60 seconds.

**Decide:** what ships, what is deferred, which requirement must be renegotiated,
and what evidence would change your mind?

**One defensible proposal, not a universal answer:**

1. Ship regional application serving and permitted catalog caching behind a
   rollout control. Keep a tested authoritative reservation path; don't assume
   independent London writes are safe just because the application is local.
2. Preserve the correctness invariants. During dependency loss, pause new
   reservations or payments as appropriate and track already-started uncertain
   attempts. Honest degraded service is preferable to invented confirmation.
3. Treat 99.99% within 60 seconds as unvalidated. Estimate dependency failures
   and latency against the budget; negotiate an achievable initial objective,
   narrower launch scope, or a delay. Do not exclude failed attempts after the fact.
4. Defer independent multi-writer inventory unless allocated rights fit the
   product and ownership transfer, exhausted allocations, and recovery are
   tested. Local writes are not free operationally.
5. Roll out to limited traffic, measuring terminal outcomes, latency, unresolved
   attempts, and full operating cost. Pause on a correctness failure; use
   documented thresholds for latency or backlog deterioration.
6. Roll back traffic only through a tested ownership-safe path. Retain O42/P42
   history and resolve in-flight payments; “route everyone back to Seattle”
   cannot undo a successful external charge.
7. Write and rehearse the [incident playbook](#run-the-incident-not-only-the-recovery)
   before launch, including the kill switch, the customer banner, and the
   reopening criteria. With no extra on-call staff, a simple playbook is
   safer than a clever design nobody can operate at 3 a.m.

**Two follow-up questions leadership may ask:**

- *“Why not stay in one region with zones and add a cache in London?”* Answer
  with the [cost ladder](#advanced-detail-how-cost-and-complexity-step-up): if
  London's browsing target can be met by caching and the business can tolerate
  a slower recovery from regional loss, that is cheaper and simpler. Ask
  engineering to measure London's latency with a cache before committing.
- *“Could we sell shared seats locally and apologize for rare double sales?”*
  Only if leadership explicitly changes the “no double sales” rule. Present the
  [guess-and-apologize trade-off](#advanced-detail-is-never-double-sell-a-law-or-a-business-choice)
  with expected frequency, compensation cost, and who approves the apology.
  Don't quietly weaken a stated promise to hit a target.

**Evidence that changes the decision:** representative end-to-end latency,
partition and recovery tests, measured provider behavior, support workload,
capacity during failover, and cost including transfer and reconciliation.
The PM owns promises and scope; engineering owns protocol/configuration;
operations and support co-own recovery and remediation. Agree who can stop
the rollout and who resolves each pending order.

## Beyond CAP: FLP, CALM, and highly available transactions

**Advanced detail.** These related results sharpen the discussion; they are not loopholes
in CAP. Read them after the checkout example rather than treating them as prerequisites.

**First read:** [continue to the decision checklist](#a-pms-architecture-decision-checklist).

| Concept | Contribution | Product implication |
| --- | --- | --- |
| **Safety and liveness** | Safety means nothing forbidden happens; liveness means useful progress eventually happens. | "Never double-book" and "eventually complete a booking" are different obligations. |
| **FLP impossibility** | Deterministic consensus cannot guarantee termination in a fully asynchronous system with even one possible crash. | Practical protocols need additional timing/progress assumptions or randomization; short timeouts trade faster detection for false alarms. |
| **CALM** | Under its model, monotonic computations can have consistent, coordination-free implementations: new facts do not retract earlier conclusions. | Seek mergeable work that can proceed independently. Its consistency concerns convergent outcomes, not CAP linearizability. |
| **Highly Available Transactions (HATs)** | Some transactional guarantees can coexist with partition availability; stronger guarantees such as general serializability cannot. | Do not equate all transactions with unavailable operation, or assume every isolation/session guarantee survives arbitrary routing. |

Sources: [Fischer, Lynch, and Paterson](https://groups.csail.mit.edu/tds/papers/Lynch/jacm85.pdf),
[Hellerstein and Alvaro on CALM](https://ar5iv.labs.arxiv.org/html/1901.01930), and
[Bailis and colleagues on HATs](https://www.bailis.org/papers/hat-vldb2014.pdf).
CRDTs implement particular mergeable structures; they are not a blanket guarantee that an
application's invariants are coordination-free.

In everyday terms, **safety** means S1 is never double-sold; **liveness** means a
valid checkout eventually reaches an outcome. FLP formalizes why, with no reliable
timing bounds, a silent computer cannot always be distinguished from a slow one.
It does not say practical consensus never works.

For CALM, collecting distinct facts such as “receipt job created” is easier to
merge than concluding “no reservation exists”: a late reservation can retract
that conclusion. A **monotonic** computation keeps earlier conclusions valid
as new facts arrive. Use this lens to find independent work, not to wave away
exclusive ownership. HATs similarly distinguish specific transaction guarantees;
“transactional” does not imply every operation must stop during every partition.

## A PM's architecture decision checklist

Use one record per critical operation. Copy these prompts into a design discussion;
the output should be an agreed product contract, not a list of component names.

- **Customer outcome:** What improves, for whom? State latency, success, and freshness
   targets with a measurement window.
- **Invariant:** What must never happen? Name the atomic operation and durability boundary
   that enforce it, not simply "use strong consistency." Is it truly fixed, or a
   business choice with an acceptable apology?
- **Failure contract:** What happens during partition, overload, lost response, cache
   failure, and regional loss? Specify what the customer sees.
- **Incident plan:** What triggers degraded mode, who switches it on, what do
   customers and support see, and what must be true before reopening?
- **Recovery contract:** Who owns failover, fencing, reconciliation, replay, RPO/RTO, and
   customer remediation? Which tests demonstrate those promises?
- **Scale and placement:** Which step on the [cost ladder](#advanced-detail-how-cost-and-complexity-step-up)
   do we need, and what bottleneck justifies replicas, shards, or more regions?
   Check hot tenants, cross-shard work, shared dependencies, and residency.
- **Economics and evidence:** Compare compute, storage, cross-region transfer, operational
   effort, and the cost of incorrect behavior. Can a simpler design meet the requirements?

**Example — lost payment response:** show "Checking payment" against the original attempt
ID, not a second payment button. In this example, Payments Operations owns reconciliation
and gets an alert after 60 seconds of uncertainty. Drop the response after a successful
charge in a test: recovery should produce one charge, one recorded outcome, and no need
for the buyer to pay again.

Validate with representative load, safe fault injection, regional recovery exercises, and
controlled rollouts. Track customer success and P95/P99 latency alongside replication lag,
stale reads, conflicts, duplicate effects, recovery time, and cost per successful operation.
A faster benchmark is not a win if correctness or incident burden deteriorates.

For an interview, summarize the logic in one sentence: **CAP defines the partition-time
limit; PACELC adds normal-operation latency; the product's invariants determine where we
coordinate, where we tolerate staleness, and how we recover.**

Start with one critical journey and write its failure contract before choosing another
component. That is how a PM turns distributed-systems theory into a product promise the
team can defend.

## Glossary in plain language

Return to the linked section for the examples, use cases, and limitations.
These short reminders are not substitutes for the explanations above.

| Term | Plain-language reminder | Revisit |
|---|---|---|
| Client / backend | User-facing requester / service applying the rules | [Foundations](#first-understand-why-there-are-copies) |
| Node / region / zone | A computing participant / geographic area / isolated location within a region | [Foundations](#first-understand-why-there-are-copies) |
| Multi-region | Running in more than one geographic region, paid for with cost and correctness work | [Do you need it?](#do-you-even-need-multiple-regions) |
| Partition | Broken communication between participants that may still be running | [CAP](#cap-what-happens-when-the-network-breaks) |
| Linearizability | One logical current copy, respecting completed-before-started ordering | [Contracts](#choose-a-consistency-contract-not-a-label) |
| Availability in CAP | Working nodes can complete the promised operations | [Definitions](#the-three-letters-before-the-formal-definitions) |
| Latency / throughput | Time for an action / completed work per unit time | [Capacity](#capacity-reliability-and-recovery) |
| Invariant | A rule that must remain true | [Checkout](#put-it-together-a-global-checkout) |
| Atomic / transaction | Indivisible change / grouped work under defined guarantees | [ACID](#acid-base-and-business-correctness) |
| Authoritative | Allowed to decide the real state or ownership | [Promises](#what-should-checkout-promise) |
| Hold / release | A temporary reservation with an expiry / returning the item to sale | [Promises](#what-should-checkout-promise) |
| Degraded behavior | What an operation does while part of the system is unavailable | [Promises](#what-should-checkout-promise) |
| Guess and apologize | Act without full coordination, then compensate when the guess is wrong | [Business choice](#advanced-detail-is-never-double-sell-a-law-or-a-business-choice) |
| Staleness / convergence | Being behind / copies agreeing under the protocol's assumptions | [Contracts](#choose-a-consistency-contract-not-a-label) |
| Conflict / CRDT | Competing updates / a structure with rules for merging supported operations | [Conflicts](#convergence-needs-a-conflict-policy) |
| Replication / sharding | Copies of the same records / different records on different nodes | [Placement](#replication-consensus-and-quorums) |
| Consensus / quorum | Agreement protocol / required set of participants for a step | [Agreement](#agreement-is-a-protocol-not-a-replica-count) |
| Failover / fencing | Switch to a replacement / enforce rejection of a former writer | [Ownership](#back-to-checkout-who-may-write-after-failover) |
| Cache / TTL | Reused answer / time an entry may remain cached | [Caching](#caching-fast-does-not-mean-current) |
| Saga / compensation | Local steps with repair actions / an action addressing an earlier effect | [Cross-service work](#back-to-checkout-transactions-across-services) |
| Idempotency / deduplication | Repetition doesn't repeat the logical effect / recognize repeated work | [Retries](#safe-retries-after-an-unknown-payment) |
| Outbox / reconciliation | Durably saved publication intent / resolve outcomes against authoritative records | [Background work](#keep-the-receipt-job-tied-to-the-committed-order) |
| SLI / SLO / SLA | Measurement / target and window / agreement with consequences | [Reliability](#make-reliability-measurable) |
| RPO / RTO | Acceptable loss boundary / targeted restoration time | [Recovery](#recovery-targets-are-not-recovery-evidence) |
| Kill switch | A setting that turns a feature off without a new release | [Incidents](#run-the-incident-not-only-the-recovery) |

**Takeaway:** start with Maya's action, state what “confirmed” means, and walk
through a broken connection and a missing reply. Coordinate where correctness
requires it, allow explicitly permitted staleness elsewhere, and own the recovery.

## References and further reading

Start with Brewer's clarification after the worked story; then use Abadi to
revisit healthy-day latency. The practical patterns explain the payment and
recovery decisions. Jepsen is a lookup reference for deeper contracts, and the
final paper is optional mathematical depth. The FLP, CALM, and HAT papers linked
above are also advanced reading, not prerequisites.

1. **[Eric Brewer: CAP Twelve Years Later (2012)](https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/).**
   Clarifies why "pick two" is misleading and why partition handling and recovery
   deserve explicit design decisions.
2. **[Daniel Abadi: PACELC (2012)](https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf).**
   Extends the discussion to consistency-versus-latency trade-offs during normal
   operation, not just network partitions.
3. **[Jepsen: Consistency Models](https://jepsen.io/consistency).**
   A reference for distinguishing linearizability, serializability, and other
   guarantees. Use it to translate "strong consistency" into a precise requirement.
4. **[Microsoft Azure Architecture Center: Saga Design Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga).**
   Explains multi-service workflows, compensation, and the trade-offs between
   choreography and orchestration.
5. **[AWS Builders' Library: Making Retries Safe with Idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).**
   Explains request identifiers, retry semantics, and late-arriving requests.
   Useful when designing recovery from an uncertain payment response.
6. **[Google SRE Book: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/).**
   Shows how to choose meaningful service indicators and targets rather than
   treating infrastructure uptime as the whole customer experience.
7. **[Pat Helland and Dave Campbell: Building on Quicksand (CIDR 2009)](https://arxiv.org/abs/0909.1788).**
   Explains why systems that avoid waiting must sometimes guess and later
   apologize, with business rules such as limited overbooking. Read it with the
   “law or business choice?” section; optional for a first pass.
8. **[Seth Gilbert and Nancy Lynch: The CAP Proof (2002)](https://cs.nyu.edu/~apanda/classes/sp25/papers/gilbert02brewers.pdf).**
   The formal foundation for CAP's definitions and impossibility result.
   Read it when you want the assumptions behind the simplified explanation.

> *Note: This blog post was written with assistance from AI*
