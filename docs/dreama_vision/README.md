# DreamaVision 🌙

**© Dark Work, LLC. All rights reserved.**

A sleep-aware dream journal. DreamaVision fuses **watch sleep data** (HealthKit on
iOS / Health Connect on Android via the `health` package) with **phone screen-time
quiet periods** to infer when you slept and when you were most likely dreaming —
then, when you wake, it lets you journal the dream and offers an offline,
rule-based interpretation from an ~90-symbol lexicon.

A living **Flame** night-sky (stars, aurora veils, drifting clouds, shooting
stars, fireflies, mist motes) sits behind the whole app; its dreaminess follows
your last night's REM fraction.

## Features

- **Sleep detection** (`lib/services/sleep/`)
    - `HealthWatchDataSource` reads sleep stages (asleep / awake / REM / deep /
      light) from the last 36 h via HealthKit / Health Connect.
    - `PlatformScreenTimeSource` (Android usage-stats via a MethodChannel, with a
      demo-friendly estimator fallback) supplies screen-on events.
    - `SleepDetector` fuses both into `SleepSession`s with confidence, REM
      `dreamWindows`, and a dreaming fraction.
- **Dream journaling + interpretation**
    - `DreamInterpreter` matches ~90 symbols (water, chase, teeth, flying, …) with
      word-boundary matching, derives emotional tone from an emotion lexicon,
      rolls symbols into 10 themes with narrative readings, flags recurring
      symbols from your history, and drafts reflective questions.
    - Fully offline and unit-testable — no API keys needed.
- **SQLite calendar journal** (`DatabaseService`, `sqflite`)
    - `sleep_sessions` — one row per night (unique on wake date).
    - `dream_entries` — one journal row per calendar day, linked to its night.
    - Month calendar UI with dream-day markers, entry detail with interpretation
      cards, and a mood/lucidity editor.
- **Flame night sky** (`lib/flame/`)
    - `DreamSkyGame` + painters: twinkling starfield, moon glow, animated aurora
      veils, shooting stars, drifting clouds, fireflies, rising mist — driven by a
      single `dreaminess` value (0 = deep night, 1 = vivid dreaming).

## Project layout

```
lib/
  app.dart                 MaterialApp + theme wiring
  main.dart                bootstraps SQLite, data sources, AppState
  theme/dream_theme.dart   night palette, glass cards, typography
  state/app_state.dart     ChangeNotifier: sessions, entries, sync, save/delete
  models/                  SleepSession, DreamEntry, Interpretation
  services/
    sleep/                 watch + screen-time sources, detector, sync service
    interpretation/        ~90-symbol lexicon + rule-based interpreter
    db/                    SQLite schema + CRUD (sqflite)
  flame/                   DreamSkyGame + sky painters
  screens/                 Tonight (Today), Journal calendar, editor, detail
  widgets/ui_kit.dart      glass cards, section titles, sleep timeline bar
test/widget_test.dart      boots Tonight tab, navigates to Journal (sqflite ffi)
```

## Permissions

- **iOS** (`ios/Runner/Info.plist`): `NSHealthShareUsageDescription`,
  `NSHealthUpdateUsageDescription`.
- **Android** (`android/app/src/main/AndroidManifest.xml`): `ACTIVITY_RECOGNITION`,
  `PACKAGE_USAGE_STATS` (usage access must be granted in Settings), Health
  Connect permissions.

On first launch the Tonight tab offers **Connect watch data** and **Enable screen-time awareness**,
then re-syncs automatically after access is
granted.

## How sleep → dreaming works

1. Watch slices (`asleep/awake/REM/deep/light` with timestamps) are merged into
   candidate sleep blocks; blocks ≥ 3 h (or 90 min with REM evidence) become
   sessions.
2. Phone screen-on bursts split or veto blocks: a real wake-up with sustained
   usage ends the night; brief checks are absorbed as awakenings.
3. Confidence combines duration, watch coverage, and phone agreement; sources
   are recorded as `watch`, `phone`, or `fused`.
4. REM slices become `dreamWindows`; their share of the night is the **dreaming fraction** shown as
   "Dream likelihood" and fed to the Flame sky.

## Interpretation approach

Pure-Dart, deterministic, privacy-friendly: symbol triggers → weighted matches (+history/recurrence
bonus) → emotion tone → top-3 themes → summary paragraph +
reflection questions + confidence. Lucid dreams get an extra reading line.

---

© **Dark Work, LLC**. All rights reserved.

