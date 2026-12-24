# DreamaVision User Guide

**© Dark Work, LLC. All rights reserved.**

Welcome to DreamaVision — your sleep-aware dream journal and procedural dream-art generator.

---

## Contents

1. [What DreamaVision does](#what-dreamavision-does)
2. [First launch & permissions](#first-launch--permissions)
3. [Tracking sleep without a watch](#tracking-sleep-without-a-watch)
4. [Writing your dream journal](#writing-your-dream-journal)
5. [Interpretation & artwork](#interpretation--artwork)
6. [The calendar journal](#the-calendar-journal)
7. [Moods & lucidity](#moods--lucidity)
8. [Troubleshooting](#troubleshooting)

---

## What DreamaVision does

DreamaVision connects three things:

1. **Sleep detection** — it works out when you were asleep and when you were
   probably dreaming (REM).
2. **Dream journaling** — each morning you write down what you remember.
3. **Procedural artwork** — your journal entry + its interpretation are turned
   into a unique, stylized “DreamaVision” painting that lives with that dream.

Everything runs offline on your device — no accounts, no cloud, no API keys.

---

## First launch & permissions

When you first open the app you land on the **Tonight** tab.

| Permission                                        | Why it's needed                                                                | Granted by                                    |
|---------------------------------------------------|--------------------------------------------------------------------------------|-----------------------------------------------|
| **Watch sleep data** (HealthKit / Health Connect) | Reads your actual sleep stages (deep / light / REM / awake) from your wearable | Tap **Connect watch data** on the Tonight tab |
| **Phone screen-time**                             | Detects quiet (screen-off) periods used as a fallback when no watch is present | Tap **Enable screen-time awareness**          |
| **Neither**                                       | The app still works — just log sleep manually                                  | Tap **Log sleep manually**                    |

Permissions can be re-tapped at any time from the Tonight tab status chips.

---

## Tracking sleep without a watch

DreamaVision is **standalone** — you do not need a watch to use it.

### Watch sleep

If you grant watch access, the app reads your recorded sleep stages and
automatically builds sleep sessions with `dreamWindows` (probable REM periods).

### Phone fallback

Without a watch, the app infers sleep from long screen-off quiet periods.
This works best if you leave your phone aside while sleeping.

### Manual sleep logging (always available)

If neither signal is available — or if you just want to record it yourself:

1. Open the **Tonight** tab.
2. Tap **Log sleep manually**.
3. Enter your bedtime and wake time (e.g. `2026-04-06 23:00` and `2026-04-07 07:00`).
4. Tap **Log**.

You can also log sleep directly from the dream editor: when no sleep is detected
for the night you're journaling, a card appears offering to **Log sleep** before
you save.

Each manual entry is marked **manual** so you can always tell how a night's
sleep was recorded.

---

## Writing your dream journal

1. Go to the **Journal** tab (calendar).
2. Tap any day that shows **No dream journaled for this day**, then tap **Write this dream**.
    - Or open **Tonight** and tap the journal prompt when one is available.
3. Type what you remember — even fragments are useful.
4. Pick a **mood** for the dream (Peaceful, Joyful, Strange, Frightening,
   Sorrowful, Angry).
5. Toggle **I knew I was dreaming (lucid)** if you were lucid.
6. Tap **Save & interpret**.

The app links your entry to the sleep session for that night and stores the
sleep source (watch / phone / manual) so you can see it later.

> One dream per calendar day. If you re-open a day you already journaled, it
> updates the existing entry instead of creating a duplicate.

---

## Interpretation & artwork

After saving, DreamaVision:

- **Interprets** your text using an offline ~90-symbol lexicon, deriving an
  emotional tone, top themes, recurring-symbol flags, and reflection questions.
- **Generates artwork** — a stylized dream painting derived from the
  interpretation, mood, and journal text. The same dream always produces the
  same picture, so your art is consistent every time you read it back.
- **Shows sleep context** — how long you slept, what fraction was likely
  dreaming, and whether the night was recorded by watch, phone, or manual log.

Tap **Redraw** on the artwork card to get a fresh composition of the same dream
scene.

---

## The calendar journal

The **Journal** tab shows a month view:

- Days with dreams are marked with a mood-colored dot and a sleep icon (watch / phone / manual).
- Tap a day to see its dream text, mood, and sleep info.
- Tap **Read** to open the full detail screen with interpretation questions.
- Tap **Edit this dream** to revise the text or mood.
- Use the month arrows to navigate; the calendar always remembers where you
  were.

---

## Moods & lucidity

Each dream carries a mood that colours its UI dot and its artwork palette:

| Mood        | Feel               |
|-------------|--------------------|
| Peaceful    | Calm, restful      |
| Joyful      | Happy, delightful  |
| Strange     | Surreal, puzzling  |
| Frightening | Scary, intense     |
| Sorrowful   | Sad, longing       |
| Angry       | Frustrated, heated |

Mark **lucid** when you knew you were dreaming — this adds a special reading to
the interpretation.

---

## Troubleshooting

| Problem                            | Fix                                                                                              |
|------------------------------------|--------------------------------------------------------------------------------------------------|
| **No sleep detected**              | Tap **Scan now** on Tonight, or **Log sleep manually**.                                          |
| **Watch data not appearing**       | Grant HealthKit / Health Connect permission, then tap **Connect watch data** and **Scan now**.   |
| **Artwork not showing**            | Make sure you've saved a dream first; artwork is generated at save time.                         |
| **Wrong day for a dream**          | Dreams are keyed to the morning you woke on. Edit the entry from the calendar day it belongs to. |
| **App feels slow on first launch** | The SQLite database and sleep sync run once at startup; subsequent launches are faster.          |

---

## Privacy

DreamaVision is fully offline:

- Dream text, interpretations, and artwork never leave your device.
- Sleep data is read only from local health/screen-time APIs and stored in a
  local SQLite database.
- No network calls are made for any feature.

---

© **Dark Work, LLC**. All rights reserved.