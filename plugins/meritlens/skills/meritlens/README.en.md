<h1 align="center">MeritLens</h1>

<p align="center">
  <strong>Make informed purchasing decisions.</strong><br>
  A product research and buying-decision skill for AI agents
</p>

<p align="center"><a href="README.md">简体中文</a> · English</p>

---

Looking at a product but unsure whether something better exists at the same price? MeritLens starts with your needs, checks the exact model, independent tests, negative feedback and product lifecycle, and explains its recommendation. Mainland China is the default market.

## Why MeritLens

The hard part of shopping research is not finding listings. It is knowing which claims apply to the exact product, whether complaints indicate a real pattern, and whether a better alternative has been overlooked.

MeritLens addresses three separate problems:

- **Expand the candidate set.** A model mentioned by the user is a starting point, not an exclusive shortlist, unless the user restricts the brand.
- **Reduce mistaken conclusions.** Separate specifications, measurements, anecdotes, official acknowledgments and recalls instead of ranking products by hype.
- **Make the recommendation personal.** A laptop suitable for gaming may be a poor fit for a quiet dormitory. Evaluate non-negotiable requirements before weighing preferences.

The first version is a research skill and reference library for an agent, not a marketplace, product database or shopping engine.

## Capabilities

| Use case | What MeritLens does |
| --- | --- |
| Product research | Verify specifications, tests, long-term drawbacks and service risks |
| Within-brand selection | Compare versions, generations and the value of upgrades |
| Same-price alternatives | Discover competing brands and comparable products |
| Needs-based selection | Apply hard budget and compatibility constraints before preferences |
| Risk screening | Prioritize recent, follow-up and negative feedback; distinguish anecdotes from widespread risks |
| Upgrade decisions | Consider support, maintenance expenses and whether to wait |

Includes [category research guides](references/categories/general.md), [purchase profile rules](references/profile.md), [lifecycle assessment](references/evaluation.md) and [cross-skill handoffs](references/integrations.md).

## Research workflow

```mermaid
flowchart LR
  A[User requirements] --> B[Confirm constraints and models]
  B --> C[Find comparable alternatives]
  C --> D[Check specs, measurements and negative feedback]
  D --> E[Screen budget and lifecycle]
  E --> F[Recommend, offer alternatives or wait]
  F --> G[Save feedback with consent]
```

The diagram describes responsibilities rather than a hard-coded execution DAG. Agents can skip or revisit stages as the question requires.

| Stage | Method |
| --- | --- |
| Understand needs | Confirm use case, hard vs. flexible budget, location, quantity, delivery, compatibility and existing equipment |
| Discover alternatives | Search the target and then the use case without the brand; consider reasonable lower-price options |
| Match models | Separate regional variants, generation, capacity, configuration, firmware, new and refurbished units |
| Verify evidence | Return to original sources; distinguish launch price, current listing price and total cost |
| Screen risk | Group reports by symptoms, conditions and resolution; check recalls and service issues |
| Assess lifecycle | Compare continued use, repair, upgrades and waiting; separate announced successors from rumors |
| Recommend | Lead with the preferred option, alternative or decision to wait; name the conditions that would change it |

### Evidence sources

| Source | What to verify |
| --- | --- |
| Brand documentation | Model details, specifications, launch, warranty and support commitments |
| Independent testing | Comparable measurements, test methodology, units and commercial relationships |
| Consumer communities | Concrete experiences and long-term drawbacks, with scope and caveats |
| Complaint platforms | Quality, repair, refund and service cases; check resolution where available |
| Regulators and testing bodies | Safety findings, comparative trials, recall model, batch and market scope |

Search results are discovery aids. Open original, permitted sources for important claims. If a login, paywall or other access restriction blocks verification, report the gap and switch to accessible material rather than bypassing it.

### Three kinds of negative feedback

- **Recent reviews:** check dates and firmware; use the latest ordering only when available and do not present partial results as a complete list.
- **Follow-up reviews:** connect the original review, later experience, repairs and recurrence for the same owner and device; avoid double counting.
- **Negative reviews and complaints:** distinguish single cases, independently repeated themes, official acknowledgments and regulatory findings. Visible complaint samples do not establish population failure rates.

### Category research guides

| Category | Decision dimensions |
| --- | --- |
| Phones and tablets | System experience, performance, display, imaging, battery, update policy and market variant |
| Computers and components | Power limits, cooling, noise, screen, compatibility, expansion and repair |
| Audio devices | Noise cancellation, sound, calls, fit, latency, endurance and connectivity |
| Appliances and household products | Safety, energy, space, durability, consumables, maintenance and service |
| Other categories | Identify meaningful attributes and appropriate sources; leave unknowns unknown |

Read the [electronics](references/categories/electronics.md), [appliances](references/categories/appliances.md) or [general](references/categories/general.md) guide as needed. These are versioned research methods, not a database of changing product specs.

## Quick start

Place this repository where an Agent Skills-compatible host can read it, or ask an agent to follow [SKILL.md](SKILL.md) directly. No separate server, web crawler or database service is required. The skill instructions are in Chinese.

```text
Follow MeritLens SKILL.md: I commute by bus, dislike sealed ear tips,
and have a CNY 1,400 budget including delivery.
Which AirPods 4 version should I choose? Consider other brands too.
```

The agent should verify budget limits, exact models and competing products, cross-checking brand documentation, independent reviews, public communities, complaints and regulator information. It must mark unverified prices or safety claims and may advise waiting.

[View the public research example →](tests/public/airpods.md)

### Example requests

| Request | Research focus |
| --- | --- |
| Is this laptop good for programming and occasional gaming? | Configuration, expansion, noise, cooling and cost |
| Is the expensive model in this brand worth it? | Comparable variants, generation and value of the premium |
| Find headphones for a dormitory under CNY 600 | Hard budget, use case and comparable alternatives |
| Does this device have recurring service issues? | Negative reports, brand responses and regulator evidence |
| Should I replace my phone now or wait? | Existing device, upgrade benefit, support horizon and migration cost |

### Real public-source case

A research example considers an open-fit commute earbud with ANC and a CNY 1,400 budget including delivery. Apple documentation, RTINGS measurements and Huawei support material were checked. The regular AirPods 4 fails the mandatory ANC requirement; the ANC model becomes the preferred unit to audition and FreeBuds 6 remains a conditional alternative. Unverified current total costs, safety scope and long-term feedback prevent an immediate purchase recommendation.

The [full case](tests/public/airpods.md) distinguishes launch prices from current offers, records inaccessible sources and explains what to verify next. It is a dated public research example, not a current quote or a personal purchase record.

### Report structure

| Section | Content |
| --- | --- |
| Decision | Preferred option, alternative or wait, with the main reason |
| Comparison | Exact model, reference price and date, hard constraints, decisive differences and exclusions |
| Risk | Recent, follow-up and negative feedback; sample and evidence limitations |
| Lifecycle | Official support, maintenance costs, waiting and upgrade benefits |
| Next step | Conditions that would change the recommendation and the most useful pre-purchase check |

Simple questions can use a concise answer. More complex comparisons use consistent tables and source links.

## Data and integration

- By default, no preferences are saved. Explicitly confirmed long-term preferences can be stored in a private JSON file outside the repository. The format does not provide built-in encryption or synchronization.
- Finora budget summaries and GiftMuse gift requirements can be used with consent, without importing full financial or relationship records. No automatic connection is provided.
- Research depends on the host's web access and uses only public or authorized material. No live price aggregation, automatic transactions or bypassing access restrictions.

### Personalization and handoffs

Only explicitly confirmed, authorized long-term preferences are recorded. A transient budget, product view or recommendation does not establish a lasting preference or a completed purchase. Category, field and context keys let different preferences coexist; corrections require confirmation and version verification.

| Skill | Minimal data | Result |
| --- | --- | --- |
| [Finora](https://github.com/xie480/Finora) | Authorized purchase budget, goal limit, available allowance or risk summary | Explain how the purchase fits the budget or goal |
| [GiftMuse](https://github.com/xie480/GiftMuse) | De-identified occasion, use case, budget, necessary preferences and exclusions | Research candidate gifts and explain suitability and quality risks |

The host agent exchanges only authorized summaries. There is no direct reading or modification of private ledgers or relationship files. Research continues independently if another skill is unavailable or not authorized.

## Repository structure

```text
MeritLens/
├── SKILL.md                  # Agent entry point
├── references/
│   ├── research.md           # Sources and evidence
│   ├── evaluation.md         # Decisions and lifecycle
│   ├── report.md             # Report format
│   ├── profile.md            # Purchase preferences
│   ├── integrations.md       # Minimal authorized handoffs
│   └── categories/          # Category-specific guides
└── tests/
    ├── public/              # Public-source research case
    ├── synthetic/           # Synthetic scenarios
    └── test_contract.py     # Skill contract checks
```

No third-party runtime dependency is needed. The host agent performs research using its available search, source-reading and reasoning capabilities. Python is used for static contract checks.

## Verification

```bash
python -B -X utf8 -m unittest discover -s tests -v
```

Independent local verification passed 3/3 static contract tests covering routing, core rules and sample isolation. [Synthetic cases](tests/synthetic/cases.md) and a public research example are also included. Static checks do not validate live access, model behavior or real profile persistence.

## License

Original source code and documentation for which Yilena holds the applicable rights are licensed under the [MIT License](LICENSE). Third-party assets, dependencies, models, trademarks, and external resources remain subject to their own terms. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the scope.
