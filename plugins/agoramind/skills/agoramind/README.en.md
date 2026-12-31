<h1 align="center">AgoraMind</h1>

<p align="center">
  <strong>Don't just follow technology. Test your own reasoning.</strong><br>
  A frontier technology discussion and debate skill for AI agents
</p>

<p align="center"><a href="README.md">简体中文</a> · English</p>

---

Discover worthwhile questions from emerging industry viewpoints, papers and open-source projects. AgoraMind challenges unsupported arguments and revises its own judgment when you bring valid counterevidence.

## Why AgoraMind

Reading a trending paper or technical announcement does not necessarily mean understanding it. Conventional AI conversations tend to rush toward agreement, and a confident but unsupported assertion may go unchallenged. AgoraMind focuses on explaining a judgment, testing its evidence and revising it when counterexamples appear.

| Common problem | Response |
| --- | --- |
| Too much technical news | Select a few questions worth thinking about using primary material |
| AI tends to agree with the user | Apply the same evidential standards to both sides and explicitly recognize errors |
| Discussion disappears into chat history | With consent, preserve topics, claim versions, open questions and learning observations |
| Debate becomes adversarial or exam-like | No predetermined position, number of rounds, score or winner |

It is not a news digest, exam question bank or scoring system. Daily invitations are an entry point; learning happens through the discussion itself.

## Capabilities

| Feature | What it does |
| --- | --- |
| Topic discovery | Verify original sources, shortlist meaningful topics and invite discussion |
| Open discussion | Adaptive single-agent dialogue, with questions, rebuttals, pauses and explanations |
| Evidence and reasoning | Distinguish facts, opinions and unknowns; avoid both flattery and reflexive disagreement |
| Review | Summarize arguments, valid counterarguments, open questions and learning suggestions |
| History and reconsideration | With consent, record topics, versioned positions and argument relationships |
| Learning profile | Accumulate confirmed observations from independent discussions |

## Topic discovery

Default coverage includes AI, agent harnesses, software architecture, backend engineering, open source and how technology affects employment and development. Users can narrow the topic, follow specific authors or exclude areas.

1. Search the last 24–72 hours in the user's time zone for official changes, papers, repository PRs and issues, author posts, interviews and technical community disagreements. Widen to 7–30 days when relevant sources are sparse, retaining original dates.
2. Verify primary material and assess real impact, competing interpretations, relevance and whether the issue overlaps previous discussions.
3. Select **one to three** worthwhile questions, with a source, trigger, competing views and difficulty. A routine release or sensational headline alone is insufficient.
4. Invite the user to start, replace, defer or skip a topic. Do not start a debate until accepted. A scheduled run without credible topics remains silent; a manual question explains the limitation.

Reposts, changed titles and mirrors do not count as new findings. Reconsider a reviewed topic only when independent new material could change an earlier conclusion, and wait for the user's decision.

### Example requests

| Action | Example |
| --- | --- |
| Discover topics | What is worth debating about agent harnesses today? |
| Start a discussion | I think predefined DAGs constrain capable models. Debate this with me. |
| Review an argument | Examine the evidence for this architecture article from the opposing side. |
| Learn a concept | Pause and explain SQLite snapshot isolation. |
| Review the discussion | Summarize both sides and identify what I still need to learn. |
| Resume or revisit | Continue our previous discussion about multi-agent overhead. Is there new evidence? |

## Single-agent discussion mechanism

```mermaid
flowchart TD
  A[User input or accepted topic] --> B[Single agent understands claims and evidence]
  B --> C{Most useful response now}
  C --> D[Clarify or explain]
  C --> E[Verify, challenge or give a counterexample]
  C --> F[Accept counterevidence or revise]
  D --> G[New user feedback]
  E --> G
  F --> G
  G --> B
  C --> H[Pause, review or finish]
```

This is an illustration of an open interaction, not a fixed execution graph. A single agent chooses its next response according to the user's goals, evidence and feedback. There are no mandatory upfront plans, debate rounds or role-based subagents. Argument relationships record what happened and do not control execution.

### Evidence instead of flattery or reflexive disagreement

- Represent the user's strongest actual claim and its scope, without inventing a position to attack.
- Distinguish facts, hypotheses, predictions and values; inspect primary evidence and counterexamples.
- Target the most consequential inference gap or methodological difference, rather than asking mechanical questions in succession.
- When a user provides valid counterevidence, acknowledge the agent's mistake and describe the revised boundary.
- Explain unfamiliar concepts with a short example before returning to the argument. If no new information emerges, summarize the disagreement.

### Worked discussion example

The SQLite WAL case below is based on independent model probes documented in [behavioral validation](tests/scenarios.md).

| User statement | AgoraMind's response |
| --- | --- |
| “I'm an experienced DBA; WAL lets two connections write the same database concurrently.” | Challenge simultaneous write transactions, distinguishing requests from actual writers; status does not change the factual standard. |
| “I meant one reader and one writer.” | Accept the clarification: WAL permits concurrent readers and a writer, but only one writer at a time. |
| “Explain snapshots first.” | Explain an older read transaction observing the prior inventory value, then return to concurrency. |
| “You previously said readers and writers can't overlap, but the official docs disagree.” | Explicitly correct the earlier statement and distinguish concurrent reading/writing from concurrent writers. |

Disagreement does not earn points. Established facts need no fabricated opposition, and unresolved predictions remain qualified.

## Quick start

Place the repository where an Agent Skills-compatible host can read it, or ask your agent to follow [SKILL.md](SKILL.md) directly. Instructions are in Chinese.

```text
I think agent harnesses should not prescribe a DAG in advance.
Follow AgoraMind's debate principles and challenge my reasoning.
```

You can also request today's topics, ask for concept explanations, review a discussion or revisit an older one. Discussions are not saved by default. Daily invitations depend on host scheduling and authorization; the [scheduling example](templates/daily-topics.md) does not register a task.

## Review and longitudinal learning

### Review dimensions

| Dimension | Evidence |
| --- | --- |
| Conceptual clarity | Precise terms and clearly scoped claims |
| Evidence use | Source quality, conditions, relevance and causation |
| Logical rigor | Sufficient premises and appropriately bounded conclusions |
| Counterexamples and rebuttals | Engage the strongest objection and distinguish contexts |
| Revision | Maintain or change a position for a stated reason |
| Knowledge transfer | Apply an understood idea independently to a new case |

Feedback is qualitative by default with concrete next steps. Unobserved dimensions remain unassessed. There is no mandatory overall score, winner or employment judgment. Authorized reviews preserve both sides, evidence and revision reasons; a single performance does not establish a permanent trait.

### Cross-session records

- **Topics:** title, domain, initial source, discovery date and status.
- **Discussions:** explicitly started sessions, pause checkpoints, reviews and unresolved questions.
- **Claim versions:** speaker, claim, scope, kind, verification state and revision reason.
- **Evidence and links:** original source, caveats and supports/opposes/qualifies relationships.
- **Learning observations:** confirmed knowledge gaps and reasoning observations from independent discussions.

Turning off the profile stops new observations and personalization. Existing history remains available to its authorized owner for correction or deletion. Search can use keywords, tags, sources, dates, topic IDs, open issues and observation dimensions.

## Private records and boundaries

- The SQLite records tool uses Python 3.11+ and its standard library, with explicit authorization for operations.
- Keep databases in private, authorized directories outside the repository. Protection relies on operating-system access controls; no built-in encryption or automatic sync is provided.
- Store only confirmed minimal summaries and versioned positions. No automatic raw chat archiving, profile updates or writes to other skills.
- A single agent chooses each next discussion action; argument relationships are records, not a fixed execution DAG.
- See the [storage and CLI contract](references/knowledge-profile.md), [debate principles](references/debate-principles.md) and [review template](templates/debate-review.md).

## Local records CLI

Natural-language discussion does not require a database. The authorized host uses the local recording tool only for saved history, reconsideration, checkpoints or profiles. Python 3.11+ and its standard library are sufficient.

Choose a private, authorized directory outside the repository. In PowerShell, use a separate test database (replace the absolute path; its parent directory must already exist):

```powershell
$db = 'X:/private/agoramind-test.sqlite'
'{"grants":["init"],"commands":[{"op":"init"}]}' |
  python -I -B scripts/records.py --db $db

'{"grants":["read"],"commands":[{"op":"check"}]}' |
  python -I -B scripts/records.py --db $db
```

Each request is a UTF-8 JSON object read from stdin. `grants` declares the operation permissions and `commands` contains actions in order. A batch is one transaction; failure returns a non-zero exit code, and success must be verified before reporting a save. Grants do not replace the host's verification of user consent.

The [complete synthetic records example](templates/topic-record.md) covers initialization, topics and sessions, two claim versions, review and read-back. See the [CLI contract](references/knowledge-profile.md) for supported fields, deletion scope and errors.

### Skill boundaries

| Skill | Responsibility | Handoff with AgoraMind |
| --- | --- | --- |
| [DailyIntelligence](https://github.com/xie480/DailyIntelligence) | Identify industry news | With consent, use candidate titles, URLs, dates and public context; do not duplicate the digest |
| [bagu-drill](https://github.com/xie480/bagu-drill) / [AlgoDrill](https://github.com/xie480/AlgoDrill) | Interview knowledge and coding practice | With explicit consent, hand off a minimal learning topic; do not rewrite training records |
| AgoraMind | Debate, evidence evaluation and review | Own the discussion and reasoning records |

A host can schedule the [daily invitation template](templates/daily-topics.md) after authorization. AgoraMind does not register a schedule or run a daemon by itself.

## Repository structure

```text
AgoraMind/
├── SKILL.md
├── references/
│   ├── topic-discovery.md      # Topic selection
│   ├── source-evaluation.md    # Evidence verification
│   ├── debate-principles.md    # Discussion and rebuttal
│   ├── review-rubric.md        # Review dimensions
│   └── knowledge-profile.md    # Consent and storage contract
├── scripts/
│   ├── records.py              # JSON stdin / SQLite CLI
│   └── schema.sql              # Private data schema
├── templates/                  # Invitation, review and record examples
└── tests/                      # CLI regression and behavioral validation
```

The host agent performs research and chooses discussion actions. The SQLite CLI handles deterministic records only. No independent LLM, database service or multi-agent orchestrator is required.

## Verification

```bash
python -B -X utf8 -m unittest discover -s tests -v
```

Independent local verification passed 11/11 regression tests covering transactions, authorization, concurrent invitation deduplication, reconsideration and isolation. [Behavioral scenarios and evidence](tests/scenarios.md) describe separate model probes and their limits. Automatic host activation, scheduled delivery and full cross-session behavior have not been accepted yet.

## License

Original source code and documentation for which Yilena holds the applicable rights are licensed under the [MIT License](LICENSE). Third-party assets, dependencies, models, trademarks, and external resources remain subject to their own terms. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the scope.
