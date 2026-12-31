# EconBrief — Brand Guide

**Version:** 0.2 · **Last updated:** 29 December 2026
**Related:** [PLAN.md](PLAN.md) · [Spec.md](Spec.md)

> **Scope.** Voice, writing rules, chart conventions and visual identity (section 7).

---

## 1. Brand essence

**Theme:** From economic data to research insight.

**Personality:** editorial and explanatory. EconBrief writes like good economic data journalism: clear headlines, strong structure and plain explanations, held to academic standards of evidence.

| EconBrief is | EconBrief is not |
|---|---|
| Clear and explanatory | Dumbed down |
| Precise about what the data shows | Speculative or sensational |
| Confident about facts | Confident about causes |
| Transparent about sources and limits | Opaque or "black box" |
| Concise | Terse to the point of ambiguity |

---

## 2. Voice principles

1. **Lead with the point.** Put the most important fact first, then the context.
2. **Explain, don't decorate.** Each sentence should help the reader understand the data. Cut filler such as "It is interesting to note that…".
3. **Separate fact from interpretation.** Observed facts are stated plainly. Interpretation is marked as such ("This may reflect…", "One possible explanation is…").
4. **Never imply causation from co-movement.** See the language guide in section 4.
5. **Respect the reader's expertise.** Use correct technical terms, and give a short definition the first time a term appears.

---

## 3. Writing rules

### 3.1 Language

- **Australian English**: labour, seasonally adjusted, organisation, programme (but "program" for software).
- Use the active voice where possible. Keep sentences under about 25 words.
- Use the second person ("you") in the interface. Use neutral third person in briefs.

### 3.2 Numbers and units

| Rule | Example |
|---|---|
| Distinguish **per cent** from **percentage points** | "The cash rate rose by 0.25 percentage points to 4.35%." |
| Show the period and comparison basis for every rate of change | "CPI rose 0.8% in the March quarter 2025 (quarter on quarter)" |
| Follow ABS conventions for periods | "March quarter 2025", "June 2025", "2024–25" (financial year, with an en dash) |
| Show precision as published | Do not report more decimal places than the source |
| Write units in full on first use | "per cent (%)", "index points", "$ million" |
| Always state seasonal adjustment | "seasonally adjusted", "trend" or "original" |
| Spell out numbers under 10 in prose, except with units | "three indicators", "5%" |

### 3.3 Naming

- The product is always written **EconBrief**: one word, with capital E and B.
- Institutions: spell out on first use, then use the abbreviation. For example, "Australian Bureau of Statistics (ABS)" and "Reserve Bank of Australia (RBA)".
- Indicators: use the source's official name on first use, e.g. "Consumer Price Index (CPI)" or "Wage Price Index (WPI)".

### 3.4 Sources and citation

- Every figure carries a source line: `Source: ABS, Consumer Price Index, Australia (series <ID>), retrieved 17 Dec 2026.`
- Briefs end with a full reference list in one consistent format.

---

## 4. Causal language guide

| Avoid | Use instead |
|---|---|
| "Rate rises caused inflation to fall." | "Inflation fell over a period in which the cash rate rose." |
| "Unemployment drives wages." | "Wage growth and the unemployment rate have moved in opposite directions since…" |
| "This proves…" | "This is consistent with…" |
| "The economy is heading for…" | (No forecasts. These are outside the pilot's scope.) |
| "Inflation is out of control." | "Annual CPI inflation was 7.8%, above the RBA's 2–3% target band." |

Interpretive statements belong in the brief's "What it may suggest" section, written by the user, or in a labelled "Possible readings" panel (Spec.md §5.8). They never appear in the other system-generated sections.

A possible reading attributes its view to a school and hedges it:

| Avoid | Use instead |
|---|---|
| "Rate rises are reducing investment." | "A Keynesian reading would be that higher rates may have weighed on investment (KEY-4)." |
| "Monetarists are right that…" | "This is consistent with the monetarist view that… (MON-2)." |

---

## 5. Interface copy

- **Headings:** sentence case ("Explore indicators", not "Explore Indicators").
- **Buttons:** verb first ("Create brief", "Download CSV", "Compare with cash rate").
- **Warnings:** state the issue and what to do about it. For example: "These series use different units. Showing both as annual % change makes them comparable."
- **Empty and error states:** be honest and specific. For example: "ABS data for this series was last updated 3 days ago. The latest release is not yet available."
- **AI-drafted text:** always labelled, e.g. "Drafted automatically from the data. Review before use." A reading adds its school, e.g. "A Keynesian reading, drafted automatically. The figures and citations were checked. The economics was not."

---

## 6. Chart conventions

These follow the editorial style while keeping academic standards.

| Element | Rule |
|---|---|
| **Title** | A factual headline describing what the chart shows, e.g. "Unemployment rate has risen from its 2022 low". Generated charts state the latest value: "Unemployment rate: 4.8% in November 2026". Never interpretive or causal. |
| **Subtitle** | Measure, unit, seasonal adjustment and frequency, e.g. "Unemployment rate, %, seasonally adjusted, monthly". |
| **Source line** | Always at the bottom left: source, series ID, retrieval date. |
| **Axes** | Label units. Bar charts start at zero. Line charts may use a non-zero baseline only when it is clearly shown. |
| **Dual axes** | Avoid. Show them only as a fallback for predefined comparisons, with a visible warning (Spec.md). |
| **Series labels** | Label lines directly where possible, instead of using a separate legend. |
| **Colour** | The brand olive for the focus series, olive greys for the others, horizontal grid lines only, and never colour as the only way to tell series apart. Up to four lines on a chart, each with its own dash pattern. More series go on another chart with the same axes. |
| **Annotations** | Mark known series breaks and methodology changes with a numbered dashed line, listed under the source line. Missing periods break the line and are never bridged. Policy-change markers are optional. |
| **Accessibility** | Every chart comes with a data table and alternative text. |

---

## 7. Visual identity

Olive, with the feel of a printed gazette. Dark olive surfaces and a display serif give EconBrief its character. The working areas stay calm, so that the data is easy to read.

| Element | Rule |
|---|---|
| **Theme** | One theme, whatever the device setting: a pale olive page, near-white panels, and dark olive gradients. Printed briefs are black on white. |
| **Logo** | An E drawn as a chart: its spine and base are the axes, and its two upper arms are series, the top one in lime. It sits on an olive gradient tile, beside the word EconBrief (`Logo.tsx`, `icon.svg`). |
| **Colour** | Olive `#566317` for main buttons, links, selected controls and the focus series on a chart. Lime `#d9e27a` is the accent, on dark olive only. Text is a near-black olive. Amber is for notices and red for errors, always with text. Colour never says that a figure is good or bad. |
| **Gradients** | Dark olive, for the header, the opening of the home page, theme tiles and an indicator's latest value. A pale wash sits behind the top of other pages. Never behind a chart to be read closely, a table or long text. |
| **Typography** | Besley, a Clarendon serif, for headings and large figures. Geist for everything else. |
| **Home page picture** | The published cash rate target, drawn as a landscape (`RateLandscape.tsx`). It is real data, with a zero baseline, dates and a source line. Never use an invented line as decoration that could be read as data. |
| **Layout** | One column width (`max-w-6xl`), with long text kept narrower. Charts, tables and briefs sit on panels (the `panel` class). |
| **Icons** | One line drawing for each theme (`ThemeIcon.tsx`), always beside its name. No others. |

The colours are design tokens in `frontend/src/app/globals.css`. The `on-olive` class gives the same tokens values for a dark surface. Charts repeat the light ones in `backend/app/services/charts.py`. Text has a contrast of at least 4.5:1 (WCAG 2.2 AA).
