# Age Ratings, Privacy, OSS/Font & AI Provenance Compliance (`ags-gtm`)

Run `python .ags/cli.py check compliance` and `python .ags/cli.py check assets` first.

## 1. IARC / ESRB / PEGI / CERO / GRAC Trigger Matrix
Scan all GDDs and assets for mandatory questionnaire descriptors:
- **Violence / Gore / Language / Suggestive / Substance** descriptors.
- **In-Game Purchases ( Paid Random Items / Lootboxes / Gacha)**: Requires exact in-game probability disclosure (`ags-simulate odds`) for Apple App Store, Google Play, Steam, Korea GRAC, Japan, and China, plus PEGI/ESRB "Includes Random Items" notice.
- **Simulated Gambling**: Casino games (`poker`, `slots`, `roulette`) trigger automatic **PEGI 18** / regional bans even without real-money cash-out!
- **Users Interact**: Online chat, UGC sharing, or proximity VoIP requires mute/block/report moderation flows.

## 2. Privacy (GDPR / CCPA / COPPA)
- Enumerate every telemetry/crash/analytics SDK; require explicit opt-in consent before non-essential analytics in EEA/UK, data deletion/export support for account-bound servers, and zero behavioral tracking on minors (`COPPA`).

## 3. OSS, Font & AI Provenance Ledger
- Verify every bundled C++/Rust/C#/JS/Lua dependency and **UI Font** (`OFL` / commercial desktop-vs-app embedding license — desktop-only font licenses are a common store takedown!).
- Audit `design/assets/asset-manifest.md` `Provenance: human | ai-assisted | ai-generated` and prepare Valve's Steam **Pre-Generated vs Live-Generated AI Content** disclosure accurately.
