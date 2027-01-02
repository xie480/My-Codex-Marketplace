<h1 align="center">My Codex Marketplace</h1>

<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>

A collection of Codex plugins and Skills maintained by Yilena. It provides a single distribution channel for publicly released development and personal productivity tools, installed on demand without automatically enabling third-party services or executing local tasks.

## Plugin Catalog

- **[Codex Task Review](https://github.com/xie480/Codex_Review_Hook)** · `codex-task-review`: Task-level Git change review using trusted Codex lifecycle hooks.
- **[Frontend Component Research](https://github.com/xie480/Frontend-Component-Research)** · `frontend-component-research`: Cross-library component selection, interaction and motion research, with license and dependency checks.
- **[bagu-drill](https://github.com/xie480/bagu-drill)** · `bagu-drill`: Chinese technical interview practice, wrong-answer review, and local progress tracking.
- **[DailyIntelligence](https://github.com/xie480/DailyIntelligence)** · `daily-intelligence`: Deduplication, verification, organization, and daily briefing workflows for technical intelligence and AI news.
- **[Codex Memory Sync](https://github.com/xie480/Codex-Memory-Sync)** · `codex-memory-sync`: Authorized incremental memory synchronization, local queries, exports, and recovery previews.
- **[Storage Guardian](https://github.com/xie480/Storage-Guardian)** · `storage-guardian`: Windows storage auditing, attribution of storage growth, allowlists, and cleanup approvals.
- **[VitaTrace](https://github.com/xie480/VitaTrace)** · `vitatrace`: Locally encrypted health records, conversational follow-ups, and health history reviews.
- **[ScaleAtlas](https://github.com/xie480/ScaleAtlas)** · `scale-atlas`: Project technology stack discovery, user-confirmed profiles, context-driven high-concurrency design, and Git Worktree support.
- **[ScaleProof](https://github.com/xie480/ScaleProof)** · `scale-proof`: Reads trusted ScaleAtlas profiles to review concurrency correctness, load, stability, and frontend performance; retests only in explicitly authorized isolated environments.
- **[EarnScout](https://github.com/xie480/EarnScout)** · `earnscout`: Dual-track side-income opportunity research for Dots, paid-demand evidence verification, a private candidate store, and follow-up checks.
- **[InterviewPilot](https://github.com/xie480/InterviewPilot)** · `interview-pilot`: Multi-interview management, evidence-based preparation, specialist Skill coordination, and retrospective reviews.
- **[AlgoDrill](https://github.com/xie480/AlgoDrill)** · `algodrill`: Local Java ACM workbench, Hot 100 practice, compilation and judging, review, and InterviewPilot integration.
- **[EverDate](https://github.com/xie480/EverDate)** · `everdate`: Anniversary tracking, milestone reminders, celebration planning, and authorized Google Calendar synchronization.
- **[GiftMuse](https://github.com/xie480/GiftMuse)** · `giftmuse`: Evidence-based gift ideas, wish capture, budget and risk checks, feedback, and authorized EverDate integration.
- **[MeritLens](https://github.com/xie480/MeritLens)** · `meritlens`: Evidence-based product research and alternatives, quality and after-sales risk, and upgrade decisions without purchasing or contacting sellers.
- **[AgoraMind](https://github.com/xie480/AgoraMind)** · `agoramind`: Find worthwhile technical topics, discuss evidence, review arguments, and manage explicitly authorized local discussion records.
- **[VoxBridge](https://github.com/xie480/VoxBridge)** · `voxbridge`: Local Windows VoxCPM2 voice synthesis and role-based narration with authorized voice references and segment-level subtitles.
- **[MangaLetter](https://github.com/xie480/MangaLetter)** · `mangaletter`: Automatic comic balloon lettering, protected image regions, vertical text, phone previews and local edits without changing the original image.
- **[CreatorPulse](https://github.com/xie480/CreatorPulse)** · `creatorpulse`: Authorized Douyin creator analytics, evidence-based snapshots, peer research, reporting, publishing recommendations and controlled HueLoom feedback.


## Installation

Requires the Codex CLI with `codex plugin` support. First, add the marketplace:

```bash
codex plugin marketplace add https://github.com/xie480/My-Codex-Marketplace.git
codex plugin list --marketplace my-codex-marketplace --available --json
```

Then select the plugins you need. For example:

```bash
codex plugin add frontend-component-research@my-codex-marketplace
codex plugin add bagu-drill@my-codex-marketplace
```

Replace the plugin ID with any ID from the catalog above. Restart your Codex session after installation; plugins can also be enabled on demand in the ChatGPT desktop app where supported. If the same standalone Skill or another Marketplace installation already exists, verify the source and version first to avoid duplicate Skill or Hook execution. Existing settings are not automatically replaced.

For Hook plugins, check and confirm trust using `/hooks`. Python CLI plugins require their declared runtime and dependencies as described in their individual installation guides. ScaleProof also requires the actual path to ScaleAtlas v1 from a trusted installation, with the profile confirmed first. EarnScout needs the Dots-owned cloud browser and a private persistent workspace for actual web research; do not simulate successful research in an ordinary Codex environment that lacks these capabilities. Installing the marketplace does not configure Dots, Hermes, or scheduled tasks.

## Updating and Uninstalling

```bash
codex plugin marketplace upgrade my-codex-marketplace
codex plugin list --marketplace my-codex-marketplace --available --json
codex plugin remove frontend-component-research@my-codex-marketplace
```

Uninstalling a plugin does not delete user data. Back up settings according to the individual plugin instructions when needed. To remove the entire marketplace, run `codex plugin marketplace remove my-codex-marketplace`.

## Operational Boundaries

- All plugins are optional. They do not automatically clean disk storage, upload memories, deploy scheduled tasks, or send messages. Storage Guardian still requires user approval for deletion. VitaTrace uses local encryption by default and requires consent before creating records or initiating follow-ups. ScaleAtlas does not automatically install dependencies or run load tests. ScaleProof does not modify profiles; without explicit authorization for an isolated environment, it only performs analysis and planning and does not send requests to production or unknown targets. EarnScout only performs research; it does not automatically register, publish, accept orders, contact people, pay, or configure background tasks.
- Distribution packages come from verified public Releases or commit-pinned source archives and do not contain personal health records, memory databases, access keys, personal configuration, or production logs.
- This is a self-installable Codex Marketplace hosted on GitHub, not the official public OpenAI plugin catalog.
- [sources.lock.json](sources.lock.json) records upstream repositories, versions, and commits. Codex Task Review uses a pinned upstream commit; the other plugins package code and Skills from public versions into installable directories.

## License

The original packaging and manifests in this marketplace are MIT licensed. Each plugin retains its upstream license and third-party notices. Distribution through this marketplace does not change the rights associated with external assets, references, or dependencies.
