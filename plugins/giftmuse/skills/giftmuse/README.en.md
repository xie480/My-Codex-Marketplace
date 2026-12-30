# GiftMuse · A personal gift adviser

[简体中文](README.md) · [Quick start](#try-it-locally) · [Inputs](#prepare-a-recommendation) · [Privacy](#control-the-handoff) · [Tests](#verification)

[Agent guide in Chinese](SKILL.md) · [Candidate file](fixtures/plan.json) · [CLI tests](test_cli.py)

| Goal | What GiftMuse does |
|---|---|
| Find a gift | Ranks products, handmade gifts, experiences and surprises against wishes and context |
| Catch problems | Checks repeats, taboos, size, total cost, sources and deadlines |
| Keep feedback private | Encrypts history for the current Windows user and shares individual profiles or occasions with consent |

A friend enjoys photography, wants a handmade album and avoids peanuts. What if you already gave them an album last year? GiftMuse flags the repeat, explains why peanut cookies are out and keeps a photo walk on the shortlist.

**Choose one option.** Later entries in `choices` are alternatives. Inspect `rejected[].blocked` to see why other options failed.

## Try it locally

Use the local source tree or clone [GiftMuse](https://github.com/xie480/GiftMuse). Open PowerShell in the folder containing `giftmuse.py`. Use Windows and Python 3.11+ with SQLite serialization and deserialization support and IANA time zone data. If the time zone check fails, run `python -m pip install tzdata` in your own environment and retry. No installed Skill, EverDate or Finora is required.

Copy the synthetic examples from the repository's relative `fixtures/` directory to a fresh external directory. The confirmations below apply only to demo records.

```powershell
$env:PYTHONUTF8 = '1'
python -B -c "from zoneinfo import ZoneInfo; print(ZoneInfo('Asia/Shanghai'))"
$dir = Join-Path 'D:\Codex\GiftMuse' ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $dir -Force | Out-Null
Copy-Item .\fixtures\*.json $dir
$db = "$dir\demo.sqlite"
python -B giftmuse.py --db $db import "$dir\person.json" --source demo --confirm
python -B giftmuse.py --db $db import "$dir\occasion.json" --source demo --confirm
python -B giftmuse.py --db $db import "$dir\wish.json" --source demo --confirm
python -B giftmuse.py --db $db plan "$dir\plan.json"
```

The first shortlist is empty because no checks have been recorded. The following command stamps **synthetic copies only** for a repeatable exercise. Verify real offers individually.

```powershell
python -B -c "import json,sys,pathlib,datetime as dt; p=pathlib.Path(sys.argv[1]); d=json.loads(p.read_bytes()); now=dt.datetime.now(dt.timezone.utc).isoformat(); [v.update(checked_at=now) for v in d['candidates']]; p.write_text(json.dumps(d),encoding='utf-8')" "$dir\plan.json"
python -B giftmuse.py --db $db plan "$dir\plan.json"
python -B giftmuse.py --db $db import "$dir\receipt.json" --source demo --confirm
python -B giftmuse.py --db $db plan "$dir\plan.json"
```

The album leads, followed by a photo walk. After importing the receipt, the album is blocked as a repeat. The cookies remain blocked throughout. CLI diagnostics and recommendation reasons are in Chinese.

## Prepare a recommendation

Use a separate private directory and a fresh database for personal use. Start with [person](fixtures/person.json), then [occasion](fixtures/occasion.json), using the same import commands. Use UTF-8 JSON without BOM, YYYY-MM-DD dates and ISO 8601 timestamps with offsets. Supply absolute local paths outside the package. Both import and plan accept `-` for standard input.

| [Plan fields](fixtures/plan.json) | Meaning |
|---|---|
| person_id, occasion_id | Must match. The occasion's IANA zone determines today. Past events are rejected |
| budget, item_cap, currency | Total ceiling, base price ceiling and uppercase three-letter currency. Use integer minor units throughout, e.g. 10000 for CNY 100 |
| item, category, tags | Unique name and one of product, handmade, experience or surprise. Include accurate relationship, occasion, interest and preference tags |
| risks, size | Unknown risks use null, reviewed with none known uses []. Top-level size is the recipient's, candidate size is the offered variant. Candidate null means sizing is irrelevant |
| price, extras | Base price and combined shipping, tax or other costs. Unknown costs use null. Each known amount must be a nonnegative integer even when the other is missing. Exact limits pass. No currency conversion |
| channel, url, checked_at | Supply a channel, a specific HTTPS page and today's check time. Append `--trust-host shop.example` per approved host. For self-provided non-products use the literal 自备 and null URL. A same-day check is still required |
| ready_by, order_by, arrived_on | Latest estimated completion or delivery, booking or order cutoff, and user-confirmed arrival. Use null for unknown dates. Until arrival, supply a valid estimate and an unexpired cutoff for external offers |

Risk terms never earn preference points. A listed risk with an empty taboo list is treated as unknown. A risk term contained in a longer taboo phrase also blocks the option pending review. Use individual risk terms and set risks to null when uncertain. A missing keyword match cannot establish safety.

Confirmed wishes rank first, followed by match count and lower total cost. Candidates need at least one match. Names ignore case and whitespace. Taboos use substring matching. Review aliases, ingredients, cross-contact and size conversions manually. The offline CLI cannot establish site accessibility, seller trust or delivery. An authorized agent should open specific official listings, check local pricing and timing, and cite links and check times. Leave gaps explicit.

## Control the handoff

**Private records** · [Wishes](fixtures/wish.json) need a user-supplied mention and confirmation time. [Receipts](fixtures/receipt.json) store the chosen item, date, feedback and evidence. Mark pending feedback explicitly. Updating a profile requires separate consent and a revised complete document, optionally sourced to `receipt:r1`.

**EverDate** · Only exchange the two documents below with explicit permission for each. Use stable nonempty IDs or UUIDs, aliases where appropriate, [] for unknown lists and a shareable title. Sources, confirmations and revision history stay private. Unknown fields are rejected. Only hand over the two shared files.

```powershell
python -B giftmuse.py --db $db history relationship_profile_v1 demo
python -B giftmuse.py --db $db export relationship_profile_v1 demo "$dir\shared-person.json" --confirm
python -B giftmuse.py --db $db export relationship_occasion_v1 day "$dir\shared-day.json" --confirm
python -B giftmuse.py --db $db import "$dir\shared-person.json" --source EverDate --confirm
```

Reimports return `unchanged`. For conflicts, review `history SCHEMA ID` and append `--replace CURRENT_REVISION` to import only after approval. Stale edits fail. Exports require new files.

**Finora** · Manual budget is the default. With separate permission, supply only a daily aggregate such as `{"schema":"finora_disposable_v1","currency":"CNY","disposable":8000,"as_of":"2099-05-30"}` with today's date in the event zone. Append `--finora "$dir\limit.json" --allow-finora` to plan. The lower limit wins. No ledger access or aggregate persistence. This receiving format has not been tested with a Finora exporter.

### What the vault protects

The .sqlite suffix is retained for CLI compatibility. SQLite runs in memory. [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) protects each complete snapshot for the current user, including IDs, indexes, sources, wishes, feedback and prior revisions. An empty .lock file coordinates processes. File names, sizes and modification times remain visible.

**Choose a fresh path.** Existing plaintext SQLite databases, empty files, damaged vaults and decryption failures are rejected. Nothing is automatically migrated, overwritten or deleted. Legacy databases remain plaintext. Recovery normally requires the original Windows account and machine. Protocol exports omit private history.

Other processes under that account may decrypt the file. This does not prevent whole-file rollback or protect memory, paging, arguments, input JSON, terminal output or **authorized plaintext JSON exports**. Restrict folder access. Avoid synced directories, shared terminals, credentials in URLs and personal identifiers in shell arguments. Keep history and plan output private. No chat scanning, seller contact, buying or scheduled monitoring.

## Verification

Continue in the same shell.

```powershell
$env:GIFTMUSE_TEST_DIR = $dir
python -B -m unittest -v
```

Fourteen synthetic CLI tests passed on Windows with Python 3.13.7, covering ciphertext inspection, cross-process recovery, rejection of legacy or damaged files, exchange, concurrent corrections, privacy, wishes, receipts, partial quotes, risk matching, time zones, record ownership and failed file replacement. Earlier independent tests using both actual CLIs with new synthetic databases verified exact profile and occasion round-trips with EverDate and encrypted on-disk storage in both tools. Live shopping, personal records and actual Finora integration remain unverified.

Design references include person-centered records in [Monica](https://github.com/monicahq/monica) and explicit wishes in [Wishlist](https://github.com/cmintey/wishlist). No code or assets were imported.

## License

This project is distributed under the [MIT License](LICENSE).
