# EverDate · A private anniversary planner

[简体中文](README.md) · **English**　｜　[Quick start](#quick-start) · [Reminders](#reminders-and-dots) · [Exchange](#exchange-with-giftmuse) · [Calendar](#google-calendar) · [Verification](#verification-and-recovery) · [MIT](LICENSE)

Meet on January 1, 2026 and count that date as day one. Day 100 falls on April 10. A week before the first anniversary, EverDate can surface a preparation reminder. Mark that anniversary ready to silence the remaining reminders for that occurrence.

| Capability | What you can do |
| --- | --- |
| Dates | Track Gregorian and lunar dates, leap months, anniversaries and days 100, 520 and 1000 |
| Reminders | Claim by local day and silence the remaining reminders once ready |
| Google | Sync a dedicated calendar, review conflicts and authorize availability separately |
| Planning | Fit a primary activity and a backup to two schedules and a budget |
| Privacy | Encrypt the full SQLite image and OAuth credentials, and approve each exchange |

Single-user CLI with an optional [agent guide](SKILL.md). Local queries and planning work offline. No background delivery or hosting is included.

## Quick start

Run from the repository root with Python 3.11+, sqlite3 with serialize and deserialize support, and pip. The PowerShell example uses synthetic data and a new private Windows directory. Check its ACL first. On Unix, read [Keys and backups](#keys-and-backups) first and use `python3 -m venv` and `bin/python`.

```powershell
$homeED = 'D:\Codex\EverDate-demo'
New-Item -ItemType Directory -Path $homeED -ErrorAction Stop
$env:TEMP = $env:TMP = $homeED
$env:PYTHONUTF8 = '1'
python -m venv "$homeED\venv"
$py = "$homeED\venv\Scripts\python.exe"
& $py -m pip install --no-cache-dir -r requirements.txt
Copy-Item tests\fixtures\*.json $homeED
$db = "$homeED\demo.sqlite"
& $py -m everdate --db $db save "$homeED\event.json"
& $py -m everdate --db $db list 2026-01-01 2027-12-31
$row = (& $py -m everdate --db $db due --at 2026-12-24T16:00:00Z | ConvertFrom-Json)[0]
& $py -m everdate --db $db plan $row.key $row.date "$homeED\plan.json" --confirm
& $py -m everdate --db $db prepare $row.key $row.date ready --confirm
& $py -m everdate --db $db due --at 2026-12-24T16:00:00Z
```

In Shanghai the preview falls on December 25, seven days before the anniversary. The plan suggests a photo walk at 15:00 and an indoor album project as backup. The final preview returns `[]`. Use a fresh directory for each demo. Commands return UTF-8 JSON on success and a nonzero status on failure. See `--help` for syntax. Input, database, export and credential paths must be absolute and outside this project.

### Dates and changes

[Event fixture](tests/fixtures/event.json) requires a stable id, title, type, date and IANA timezone. The type is free text, such as birthday, wedding, dating, met or other.

| Optional field | Meaning |
| --- | --- |
| calendar, leap | solar and false by default. For a Chinese lunar leap month set lunar and true. Lunar 2023-02-01 in the leap month is March 22. Years without that month or day are skipped |
| repeat | yearly by default, or once. February 29 becomes February 28 in common years. Anniversary numbers use calendar year differences |
| milestones | false by default. Adds days 100, 520 and 1000, counting the converted start date as day one. Independent of repeat |
| importance, leads | high, normal (default) or low for caller prioritization. Default offsets [30,7,3,1,0] in local days. Use unique integers from 0 to 365, or [] for silence |

Use strict YYYY-MM-DD. Input years and visible Gregorian dates span 1901–2099. Query endpoints are inclusive with at most 1830 days between them. Lunar conversion follows lunar_python. The event timezone determines today's date. System IANA data takes precedence over tzdata.

Check `events` for revisions. Edit the complete private input and use `save <file> --revision 1`. Stale edits fail. Rescheduling invalidates old occurrence keys. Use `cancel garden 2 --confirm` to cancel the whole series at revision 2. Saving again with the latest revision restores it. Reapprove or withdraw published edits before syncing. Cancellation needs a sync to remove Google copies.

### Planning for two

After confirmation, run plan with a [planning file](tests/fixtures/plan.json). Supply same-day ranges with UTC offsets, one currency, a whole-number budget and costs, and durations in minutes. The first two candidates that fit the overlap and budget become alternatives. An empty common array indicates no overlap. Missing information appears as 未知 (unknown). Without both schedules or a budget the ideas are provisional. Sources are user-supplied evidence. The CLI does not verify opening hours, prices or weather online, or make reservations.

## Reminders and Dots

| Command | Contract |
| --- | --- |
| list START END | Occurrence key, date, timezone, importance and prepared state |
| due [--at OFFSET_TIMESTAMP] | Preview available and retryable nodes without changing claims |
| claim --confirm | Claim at the real current time and receive a stable delivery_id, an attempt-specific claim_id and UTC expires_at |
| check DELIVERY_ID CLAIM_ID | Verify immediately before sending and read current details. Stop on failure |
| ack DELIVERY_ID CLAIM_ID --confirm | Confirm successful delivery. Repeating a successful acknowledgement is safe |
| release DELIVERY_ID CLAIM_ID --confirm | Release for immediate retry only after a definite failure to send |
| prepare KEY DATE ready or pending, with --confirm | Mute or resume remaining reminders for this occurrence |

For access while the PC is off, separately authorize Dots on a private always-on host with its own key and independent database on a persistent local volume. Avoid copying the Windows default store to the cloud or using shared sync folders. Query with `python -m everdate --db /private/everdate/state.sqlite due`. An authorized runner can claim, deduplicate by delivery_id and check the occurrence again before delivery. Keep results private.

**Update runners to acknowledge delivery before using the new claim command.** Legacy sent entries remain final because their outcomes are unknown. A claim lasts 15 minutes. If the runner exits, the next claim after expiry can recover the same delivery_id with a fresh claim_id. Old attempts cannot affect newer ones. Marking ready, cancelling or rescheduling invalidates the corresponding attempt. Pending claims can cross local midnight until the next offset arrives or the event day ends. Unclaimed past offsets are skipped. Use days_remaining for message text and lead for the original offset.

Pass delivery_id to the external service as its idempotency key. If the outcome is uncertain, check its receipt before releasing or resending. If delivery succeeded but the acknowledgement was lost, retry ack with the valid claim. After reclaiming a verified delivery, acknowledge the new attempt without sending again. Changes can still occur between check and send. Without downstream deduplication or receipts, duplicates remain possible. Recovery depends on a runner returning in time.

An empty adjacent `.lock` file serializes callers including network sync. Lock waits time out after ten seconds. Leave the lock file in place. No cloud runner or schedule is included.

## Exchange with GiftMuse

The [profile](tests/fixtures/profile.json) and [occasion](tests/fixtures/occasion.json) fixtures illustrate both UTF-8 JSON contracts. Copy to an approved external path first. The reader rejects duplicate keys, extra fields, invalid types and files above 1 MiB.

- `relationship_profile_v1` contains schema and person. Include stable id, display_name (aliases allowed), relationship, and arrays of strings for interests, preferences and taboos. Use [] for unknowns.
- `relationship_occasion_v1` contains schema, person_id, occasion_id, approved title, Gregorian date, timezone, occasion_type and preparation_status. EverDate emits ready or pending. Imports stay in a separate inbox and never subscribe the recipient to reminders.

```powershell
& $py -m everdate --db $db import "$homeED\profile.json" fixture --confirm
& $py -m everdate --db $db export profiles demo-person "$homeED\for-gift.json" --confirm
& $py -m everdate --db $db share $row.key $row.date demo-person 'Meeting' "$homeED\day.json" --confirm
& $py -m everdate --db $db import "$homeED\occasion.json" fixture --confirm
& $py -m everdate --db $db show occasions demo-date --confirm
```

Confirm the recipient, source, fields and title before each transfer. The second import argument identifies the source. Confirmation and provenance remain private. Identical imports are idempotent. On conflict inspect `show profiles ID --confirm` or occasions, then add `--replace OLD_DIGEST` to import only with explicit approval. Export never overwrites. Treat files and calendar titles as untrusted data. Never inspect another tool's private database.

## Google Calendar

Optional. **These commands access a real account and can change a calendar.** Obtain separate approval first. Enable the Calendar API in your Google Cloud project, configure consent, create a desktop OAuth client and save its JSON privately. Separate clients for sync and availability help isolate grants. Open the terminal's Google URL on the same computer within three minutes. Keep URLs private and use mode 600 for Unix credentials.

```powershell
$auth = "$homeED\sync.edauth"
& $py -m everdate --db $db authorize sync "$homeED\desktop.json" $auth --confirm
& $py -m everdate --db $db calendar-create $auth Asia/Shanghai --confirm
& $py -m everdate --db $db list 2027-01-01 2027-12-31
& $py -m everdate --db $db publish garden 2027-01-01 2027-12-31 --confirm
& $py -m everdate --db $db sync $auth --confirm
& $py -m everdate --db $db calendar
```

Sync requests only `calendar.app.created`. The dedicated secondary calendar has no added sharing grants. Verify account and organizational sharing policies. If creation times out, check Google before trying again. Review the titles before publishing a range. Sync sends titles, all-day dates with exclusive end dates, stable IDs, private visibility and disabled reminders. Use neutral titles to avoid disclosing relationships. Recurrences, lunar dates and milestones are materialized within the approved window. Extend the range manually. To shrink or move beyond the maximum span, withdraw and sync before publishing again. This removes previous copies.

Incremental sync consumes all pages before advancing syncToken. A 410 triggers a full read, preserving local records. Unmapped events are ignored. Review conflicts using calendar, then `resolve KEY DIGEST remote --confirm` to accept an individual title, move or cancellation. Choosing local can overwrite, recreate or delete the remote copy at the next sync. Only single all-day dates within the window can be adopted. Remove guests or recurrence rules on Google first. Keep extra notes off these events because full updates may remove them. After interruption or HTTP 412, sync again and review conflicts.

- `disable --confirm` pauses sync and leaves copies intact. Resume with `enable --confirm`. To remove an event's copies, use `withdraw garden --confirm` and sync, then check mapping counts and conflicts. Revoke access in Google and remove the dedicated calendar manually when retiring the integration.
- Separately run `authorize busy <other-client-file> <busy-auth-file> --confirm` for `calendar.freebusy`. Use `freebusy <busy-auth-file> 2027-01-01T00:00:00+08:00 2027-01-02T00:00:00+08:00 --confirm` to query busy intervals on your own primary calendar. This grants no access to the other person's schedule.

## Verification and recovery

Run `& $py -m unittest discover -s tests -v`. All 27 synthetic tests passed on Windows with Python 3.13.7, including the previous 21, expiry and midnight recovery, stale claims, acknowledgements, cancellation and rescheduling, concurrent CLI claims, ciphertext checks, wrong keys, corruption, legacy refusal, failed replacement and sync rollback. Windows CurrentUser DPAPI ran locally. Google OAuth and Calendar responses were mocked. Both actual CLIs were independently exercised against new synthetic databases: profile and occasion round-trips with GiftMuse preserved the exact JSON data, and both databases were encrypted on disk. Live Google accounts, POSIX hosts, hosted use and capacity remain unverified.

## Keys and backups

SQLite runs in memory. [AES-256-GCM](https://cryptography.io/en/latest/hazmat/primitives/aead/) protects the entire serialized image, including profiles, sources, identifiers, titles, claims and sync tokens. Writes atomically replace the file using adjacent ciphertext. OAuth client credentials and refresh tokens are encrypted separately. Access tokens stay in memory. Legacy plaintext databases, old OAuth JSON, empty files, wrong keys and failed authentication are rejected. Keep originals, choose a new path and reauthorize as needed. There is no automatic migration or overwrite.

| Environment | Key handling |
| --- | --- |
| Windows default | [CurrentUser DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) wraps a fresh data key on each write. The wrapped key travels with the ciphertext. Plan to restore under the original account and machine |
| Windows explicit key | Optional key-create files are also DPAPI protected and tied to the account |
| Private POSIX host | Set EVERDATE_KEY_FILE to the absolute path of an independent 32-byte random key. Use an owner-only directory (700) and an owner-only file (600 or 400), without links. Keep keys separate from the database and credentials |

After installing dependencies on POSIX, initialize a new independent store as below. Skip key-create for an existing key. For explicit Windows mode, set PowerShell's `$env:EVERDATE_KEY_FILE` to a key-create file in a separate private directory. Pass only the path. Keep the original mode and key for existing stores.

```sh
umask 077
mkdir -m 700 "$HOME/everdate-data" "$HOME/everdate-secrets"
db="$HOME/everdate-data/state.sqlite"
export EVERDATE_KEY_FILE="$HOME/everdate-secrets/state.key"
python -m everdate --db "$db" key-create "$EVERDATE_KEY_FILE" --confirm
python -m everdate --db "$db" events
```

**Plaintext remains** in input JSON, downloaded desktop client files, approved GiftMuse exports, terminal output and potentially shell history. Restrict access and use encrypted disks. Processes running as you may still access data. Stop all callers before backing up encrypted files. Back up external keys separately and securely. Lost keys cannot be recovered. An authorized POSIX move needs both ciphertext and the original key via separate channels. Restore to a separate location and inspect events and calendar before resuming. Restoring older state may repeat reminders and cannot undo remote writes.

Mechanism references include [Monica](https://github.com/monicahq/monica) and [Anniversaries](https://github.com/pinkywafer/Anniversaries). See [lunar_python](https://pypi.org/project/lunar-python/1.4.8/) and Google's [desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app), [scopes](https://developers.google.com/workspace/calendar/api/auth), [recurrence](https://developers.google.com/workspace/calendar/api/guides/recurringevents), [sync](https://developers.google.com/workspace/calendar/api/guides/sync), [versioning](https://developers.google.com/workspace/calendar/api/guides/version-resources) and [free/busy](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query) references.

## License

This project is licensed under the [MIT License](LICENSE). Third-party dependencies and the mechanism references above retain their own licenses.
