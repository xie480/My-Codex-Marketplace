<h1 align="center">InterviewPilot</h1>

<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>

<p align="center">
  <strong>Turn every real interview into an evidence-backed, actionable preparation plan that evolves with you.</strong><br>
  An interview preparation Skill for technical R&D internships and campus recruitment in mainland China
</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/Platform-Windows-2563eb">
  <img alt="Python 3.11 or later" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <img alt="Local encrypted storage" src="https://img.shields.io/badge/Storage-DPAPI-5B8C5A">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-green.svg"></a>
</p>

<p align="center">
  <a href="#core-features">Core Features</a> · <a href="#use-in-codex">Install &amp; Use</a> · <a href="#specialized-integrations-and-verification">Integrations</a> · <a href="#data-boundaries">Data &amp; Security</a>
</p>

---

InterviewPilot is a Chinese-language interview preparation Skill for Windows. Say, “I have a first-round backend interview on Friday, and 45 minutes to practice today,” and it will allocate time according to the job description (JD), your résumé, and existing training evidence. Multiple interview rounds can share knowledge practice, while project follow-up questions remain tied to individual interviews. It runs only when initiated by the user; there are no background tasks.

## Core features

| Stage | What InterviewPilot does |
| --- | --- |
| Interview records | Manage multiple companies, roles, JDs, interview rounds, interview times, and available preparation time |
| Research and gaps | Distinguish interview experiences verifiable against original posts, reasonable inferences, common interview topics, and unknown information |
| Adaptive preparation | Consolidate shared topics, retain role-specific material, and reschedule based on deadlines and training outcomes |
| Full mock interviews | Progress through self-introduction, project deep dives, technical questions, scenario design, and candidate questions; review the full interview at the end |
| Post-interview review | Compare actual questions and answers with predictions, preserve historical evidence, and update the skill profile and preparation priorities for the next round |

**Workflow:** Create records → Analyze → Schedule adaptively → Specialized practice / Full mock interview → Review → Update profile.

### How the three Skills work together

| Skill | Responsibility | Current status |
| --- | --- | --- |
| InterviewPilot | Interview analysis, project follow-up questions, preparation planning, and full mock interviews | Works independently |
| [bagu-drill](https://github.com/xie480/bagu-drill) | Technical interview knowledge questions, assessment, and retesting | Integration with its original CLI verified |
| [AlgoDrill](https://github.com/xie480/AlgoDrill) | Java ACM-style algorithm practice and actual code judging | Can dispatch practice and retrieve real submissions after configuring a trusted directory |

InterviewPilot does not duplicate specialized question banks or judge answers on behalf of another Skill. Without the specialized Skills installed, it can still independently create records, analyze, simulate interviews, and review results, while clearly marking any unconnected steps.

## Use in Codex

Requires Windows, Python 3.11+, and Codex with Skill support. Its runtime depends only on the Python standard library and Windows DPAPI. Within the repository, you can ask Codex to read [SKILL.md](SKILL.md) and follow its instructions directly. To install it in your user-level Skills directory, run the following in PowerShell from the repository root. Check any existing directory first; do not overwrite it.

```powershell
$target = Join-Path $HOME '.agents\skills\interview-pilot'
if (Test-Path -LiteralPath $target) { throw '目标已存在' }
New-Item -ItemType Directory -Path $target -Force | Out-Null
Copy-Item -Path SKILL.md,README.md,README.en.md,LICENSE,agents,references,scripts,tests -Destination $target -Recurse
```

Start a new session where the Skill can be discovered, then enter any of these requests:

- “Use $interview-pilot to create records for two interviews and identify experience claims that need source-code evidence based on their JDs.”
- “Start preparation. I have 40 minutes left today; practice the topics both companies are likely to ask about first.”
- “Run a full second-round mock interview. Ask only one question at a time and review the entire interview afterward.”
- “Here is my recollection of an interview. You may save these questions and answers. Which questions were not predicted?”

The agent researches company interview experiences, reads authorized source code, analyzes findings, and conducts interviews. The CLI enforces evidence constraints, preserves original answers, schedules tasks, and validates receipts. An experience is recorded as sourced from an original post only when its full text can be checked. Offline, the agent can still make clearly labeled inferences from the JD.

## Verify without installing

<details>
<summary>View the complete CLI example for creating records, analyzing, and scheduling</summary>

Run the following in PowerShell 7 from the repository root. It operates only on a randomly generated synthetic database on the D drive and restores the terminal's original configuration afterward. The Chinese JSON values are preserved as required by the CLI protocol.

```powershell
$oldHome = $env:INTERVIEWPILOT_HOME
$oldEncoding = $OutputEncoding
try {
    $OutputEncoding = [Text.UTF8Encoding]::new($false)
    $env:INTERVIEWPILOT_HOME = "D:\Codex\InterviewPilot\demo-$(New-Guid)"
    '{"v":1,"request":"new","rev":0,"action":"init","data":{}}' | python -X utf8 -B scripts/pilot.py
    '{"v":1,"request":"a","rev":1,"action":"archive","data":{"id":"demo","company":"示例公司","department":null,"role":"后端","round":"一面","time":"2035-03-01T10:00:00+08:00","jd":"订单处理","resume":null,"daily":60}}' | python -X utf8 -B scripts/pilot.py
    '{"v":1,"request":"b","rev":2,"action":"analyze","data":{"id":"demo","points":[{"topic":"异步通知","jd":"订单处理","resume":null,"project":"待核实","gap":"未知","scope":"公共","owner":"InterviewPilot","difficulty":"中等","focus":"失败恢复","minutes":20,"sources":[{"kind":"推断","basis":"订单处理"}]}]}}' | python -X utf8 -B scripts/pilot.py
    '{"v":1,"request":"c","rev":3,"action":"plan","data":{"minutes":15}}' | python -X utf8 -B scripts/pilot.py
    '{"v":1,"action":"show","data":{"section":"training_tasks","id":"t1"}}' | python -X utf8 -B scripts/pilot.py
} finally {
    $env:INTERVIEWPILOT_HOME = $oldHome
    $OutputEncoding = $oldEncoding
}
```

Expected revisions progress from 1 to 4. The final independent process reads training task t1 with 15 minutes allocated, compared with its original 20-minute target. To continue, pass the corresponding action and data according to the [complete protocol](references/protocol.md). Do not put real private material in shell history.

</details>

## Data boundaries

The default database is `%LOCALAPPDATA%\InterviewPilot\private.sqlite3`. Before launching Codex, you can set INTERVIEWPILOT_HOME to an absolute directory dedicated to the current account, outside any repository or cloud-synchronized folder. Changing this path does not migrate an existing database. On first use, run init explicitly. Each write serially updates the full encrypted snapshot, which is suitable for personal text records. History, receipts, and profiles are retained in the same database.

Encryption uses [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) with current-user scope. Processes running under the same account may be able to decrypt data; it cannot protect against malicious software under that account, rollback to historical snapshots, or screen exposure. Copying the database to another machine does not guarantee recoverability. Backup and synchronization are not automatic. Authorized interview recordings are accepted only as already-transcribed text. Chats, tool output, and other Skills' data fall outside this database's protection.

## Specialized integrations and verification

Set BAGU_DRILL_ROOT to a trusted bagu-drill root directory. The original Skill keeps its own data paths and authorization process. InterviewPilot checks interview sessions using panel. The agent invokes the original CLI according to the handoff package, then retrieves matching answers and assessments via recap once authorized. Without a usable installation, InterviewPilot can still independently create records, analyze, simulate interviews, and review results.

After configuring `ALGODRILL_ROOT`, algorithm practice tasks are selected by [AlgoDrill](https://github.com/xie480/AlgoDrill). Use the ticket returned by dispatch as the AlgoDrill sid when calling open to launch its local Java workbench. Run only code you personally confirm is trusted. Windows Job Objects limit resources but do not isolate file or network access. After obtaining consent, use collect to retrieve submissions; original code and judging results enter the current interview database. Without integration configuration, the [offline protocol example](tests/algo.json) remains available.

```powershell
$env:BAGU_DRILL_ROOT = 'E:\YilenaCode\bagu-drill'
$env:ALGODRILL_ROOT = 'E:\YilenaCode\AlgoDrill'
python -X utf8 -B -m unittest discover -s tests -v
```

Tests create isolated synthetic databases under D:\Codex\InterviewPilot\acceptance, covering subprocess reopening, competing writes, ciphertext corruption, multi-interview scheduling, mock interviews, review, cross-scope rejection, and specialized integration protocols. The relevant integration test is skipped if its ROOT variable is not set. Algorithm integration requires a local JDK and pywin32. Tests do not access the personal database, and they do not establish capacity. Discovery in a new session, real recording transcription, and real-user training have not been acceptance-tested.

## Design references

[Cracked](https://github.com/nishant-Tiwari24/cracked) and [Interview Skill](https://github.com/shengxuan-create/interview-skill) are marked MIT in their repositories. Explicit licensing for [Prepare Interview Pack](https://github.com/qinkio/prepare-interview-pack) and [Interview Prep Skill](https://github.com/YadongWang-a/interview-prep-skill) has not been confirmed. Only their design mechanisms were considered; no code, prompts, or materials were copied.

## License

This project is licensed under the [MIT License](LICENSE). The design references above are acknowledged; their code, prompts and materials were not copied.
