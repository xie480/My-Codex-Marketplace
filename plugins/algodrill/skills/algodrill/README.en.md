# AlgoDrill

[简体中文](README.md) · [English](README.en.md)

**Practice Java coding interviews and assessments on Windows.** Pick a problem from Hot 100 each day, write a complete `Main` class in your browser, then compile and judge it with your local JDK. Review your original code, hint history, and next review date afterward.

[Quick start](#quick-start) · [Practice and review](#practice-and-review) · [Using the Skill](#using-the-skill) · [Data and security](#data-and-security) · [Verification and sources](#verification-and-sources)

![Real browser test. Problem 3 on the left, Java editor in the middle, and eight passing test groups on the right](assets/workbench.png)

> The screenshot uses synthetic training data and a repository reference solution. **Only run programs you have verified as trusted.** Java processes have the current Windows user's file and network access permissions. Do not expose this service to the public internet.

## Quick start

Requirements: Windows, Python 3.11+, a full JDK, and a modern browser. Tested with Python 3.13.7, pywin32 311, JDK 25, and Chrome. No container or remote judging service is required.

Open PowerShell at the repository root. If a working JAVA_HOME is already available, skip the example JDK path. Create the virtual environment outside this repository and use the same Python environment when running InterviewPilot.

```powershell
$env:ALGODRILL_JDK = 'F:\JDK'  # Replace with your local JDK root containing bin\javac.exe
python -m pip install -r requirements.txt
'{"action":"daily"}' | python -B -X utf8 app.py
```

After confirming you are ready to start, run the following commands. The application compiles and runs a built-in probe, returning a URL only after the local HTTP health check passes.

```powershell
$today = '{"action":"daily","choice":"start"}' | python -B -X utf8 app.py | ConvertFrom-Json
if ($today.url) { Start-Process $today.url } else { $today }
```

Keep the temporary key in the URL private. Click **退出 (Exit)** in the upper right to save the draft and shut down that service. Closing the browser page alone does not stop the background process. To resume, use list to find the session and open to reopen it.

```powershell
'{"action":"list"}' | python -B -X utf8 app.py
@{action='open'; sid=$today.sid} | ConvertTo-Json -Compress | python -B -X utf8 app.py
```

## Practice and review

Read problem input from standard input and write only the answer to standard output in the editor. After changing the code, confirm again that its source is trusted. Run the samples, then check boundaries with custom inputs before submitting for judging. Only formal submissions update your proficiency profile. The runtime and memory values on the right reflect the actual measurements of the final or failing test group; expand the per-group resource details to view passing groups.

| Mode | How to use |
| --- | --- |
| Daily problem (每日一题) | Reuse the same session that day. Skipping creates no overdue problems |
| Topic practice (专项训练) | Enter a topic such as sliding window, linked lists, or dynamic programming; optionally add company and role-specific focus areas |
| Revisit mistakes (错题复练) | Select problems previously answered incorrectly and passed independently fewer than twice in succession |
| Company practice (公司专项) | Enter a company, such as Tencent. Selects only problems with corresponding historical records |
| Mock assessment (模拟笔试) | Three problems in a single timed session with a specified number of minutes. Review scores and records together after submitting |

**Submission history** lets you review source code and record your approach, complexity, boundaries, and transfer analysis. The **proficiency profile** summarizes practiced problems, errors, and the number of independent passes per topic. Review intervals increase through 1, 3, 7, 14, and 30 days, resetting to one day after assisted or unsuccessful attempts. Your self-reported independent work and the system's hint records jointly determine whether a pass counts as independent; outside help cannot be detected automatically. Role preferences are heuristics for picking questions; past interview frequency does not predict the probability of a future interview question.

Ordinary practice provides hints incrementally on request. Timed assessments and interview tasks provide no hints, tags, or historical answers, and the editor has no AI autocomplete. The question bank and reference solutions are locally readable, so anti-cheating guarantees are not provided. [View the narrow-screen test](assets/mobile.png).

## Using the Skill

Provide the entire project to your host as a local Skill directory, with [SKILL.md](SKILL.md) as its entry point. You can run directly from source. No automated task is created unless a reminder time is configured. The host invokes the agent at the user's confirmed local time; the CLI handles that day's choices and session recovery. The "remind me later" action returns a Unix timestamp 30 minutes ahead and does not issue a delayed reminder on the following day.

For example, tell your agent, "Give me a frequently asked Tencent question today, but don't give me hints yet," or "Run a 60-minute mock assessment." You can also create a topic practice session through the CLI, then pass the returned sid to open. PowerShell pipelines containing Chinese JSON should use UTF-8.

The Chinese mode and topic values in these CLI examples are intentional and must not be translated: `专项训练` means topic practice; `滑动窗口` means sliding window.

```powershell
$OutputEncoding = [Text.UTF8Encoding]::new($false)
'{"action":"new","mode":"专项训练","topic":"滑动窗口"}' | python -B -X utf8 app.py
'{"action":"profile"}' | python -B -X utf8 app.py
```

### Working with InterviewPilot

Use a version of [InterviewPilot](https://github.com/xie480/InterviewPilot) that supports the algorithm bridge. Set `ALGODRILL_ROOT` in its environment to the absolute path of this repository. Both tools use the same ALGODRILL_HOME and JDK. bagu-drill continues to use a separate BAGU_DRILL_ROOT.

1. InterviewPilot plans and dispatches tasks; AlgoDrill selects problems by topic, difficulty, and other criteria. Retrying the same ticket with the same parameters returns the original session.
2. Pass the ticket as sid to open. The user obtains a submission after submitting in the browser.
3. With explicit user consent, InterviewPilot's collect accepts only task, submission, and consent=true. It uses the local result action to verify the task package, submission time, and ownership, then records the original code and conclusions in the interview database. Cancellation or failure does not delete topic practice history.

## Data and security

| Item | Behavior |
| --- | --- |
| Listening | Binds only to a random port on 127.0.0.1. The API validates Host, Origin, session, and random key |
| Compilation | javac disables annotation processing, with a 15-second limit and a 640 MiB process committed-memory limit |
| Execution | Separate JVM per test group, a 3-second limit, a 128 MiB heap, and a 384 MiB process committed-memory limit |
| Windows Job Object | Starts the process suspended and resumes it only after attaching it to a Job. Limits execution to one process, with CPU and wall-clock time limits. Execution is refused if attachment fails |
| Output | stdout and stderr are each limited to 256 KiB; the process terminates if either limit is exceeded. Supports AC, WA, CE, RE, TLE, MLE, OLE |
| Training records | Defaults to `%USERPROFILE%\AlgoDrillData\training.sqlite`. ALGODRILL_HOME can specify an absolute directory outside the repository. SQLite stores data unencrypted; use a private personal directory |
| Temporary files | Defaults to `D:\Codex\AlgoDrill\runs`. ALGODRILL_TEMP can specify a separate writable directory. Each judging run removes its working directory when it finishes |

Designed for one user on one machine. A Job Object cannot restrict arbitrary file reads and writes, network access, or activity under the same account. Memory classification uses JVM errors and peak measurements. Do not run untrusted code. Changing the database directory does not migrate existing data automatically. Code and personal information are not uploaded. With consent, `{"action":"changes","after":0,"consent":true}` incrementally reads up to 100 judging facts by seq, without source code, review notes, or task packages. There is no background cloud synchronization.

## Verification and sources

```powershell
python -B -X utf8 -m unittest -v
python -B -X utf8 verify_limits.py
python -B -X utf8 verify.py 1 108 347
python -B -X utf8 verify.py
```

- Acceptance verification compiles the [Java reference solution](answers) for each of the 100 problems, as well as an incorrect program that only prints the first sample answer. All 100 reference solutions received AC; all 100 incorrect programs received WA. These negative tests verify coverage beyond the samples but do not prove that every incorrect algorithm will be detected.
- The [local problem bank](bank.json) has 778 ACM input/output test groups. Of these, 478 come from the ACM portion of the MIT-licensed project described below, with some lengths and empty inputs corrected; another [300 custom test groups](cases.py) provide fixed-seed random inputs, boundary inputs, and scale-specific constructions for each problem. Randomized aspects depend on the problem and include values, lengths, tree height, or operation counts. Different problems use different constructions; coverage of every original problem's maximum input constraints is not guaranteed. Multiple valid answers are checked according to the problem requirements, including tree balance, tied frequencies, and unordered groupings.
- The identifiers and links from [LeetCode Hot 100](https://leetcode.cn/studyplan/top-100-liked/) are retained in each problem's metadata. All 100 identifiers were cross-checked with a [public study list](https://diguage.github.io/leetcode/top-100-liked.html). Statements are rewritten and input/output follows the local ACM specification. Linked-list solutions are judged by serialized results, so pointer identity, in-place modification, or prescribed complexity cannot be verified.
- Problem metadata, ACM formats and tests, some hints, and [CodeTop](https://codetop.cc) frequency snapshots come from [a pinned version of Hubert-hwk/hot100-judge](https://github.com/Hubert-hwk/hot100-judge/tree/038c0b5dd5c8198017ad2c1f1450f94317542d13), retaining the [MIT license notice](THIRD-PARTY.txt). Missing company records mean unknown. LeetCode's official hidden tests are not used, and no upstream runtime dependency is required.
- When maintaining the problem bank, keep problem IDs stable and update bank.json, the corresponding Java files, and VERSION in bank.py together. Run full verification first. History is retained by version, and previous-version sessions are available for review only.

## License

This project is distributed under the [MIT License](LICENSE). Upstream material and problem-bank contributions retain the [third-party license notice](THIRD-PARTY.txt).
