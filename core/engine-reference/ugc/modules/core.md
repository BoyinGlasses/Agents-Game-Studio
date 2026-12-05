# UGC Platforms — Roblox (Luau `--!strict` + Rojo 7) & UEFN (Fortnite Verse) — Core Module Reference

**Last verified:** 2026-12-05

## Anti-Exploit Authority & Platform Memory Budgets
- Roblox servers must treat all client arguments as hostile; UEFN islands must stay within the `100,000` memory thermometer and use `Sleep(0.0)` inside long `<suspends>` loops.
