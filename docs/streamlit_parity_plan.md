# GreenLoop Flutter Parity Plan (vs Streamlit)

The April baseline below records the original design plan. The December review covers the implemented forest, shared wallet, current mock flows and the remaining integration work. [Project review](project_review.md)

## 0. Baseline Snapshot (2026-04-07)

### Already aligned
- Forest home has full-screen mood scene (background, glow particles, center tree, progress ring, CTA buttons).
- Core resident flows exist: recycle submit, pickup request, rewards redeem, profile community save.
- Basic state updates and async mock actions are connected.

### Major gaps vs Streamlit
- Missing ecosystem-level animation loops (season system, surprise spawn/claim lifecycle, mature tree blink rules).
- Missing event drama feedback (firework burst, harvest glow burst, richer reward transitions).
- Missing forest data architecture (multi-tree grid, filter tabs, slot selection, growth stage matrix).
- Missing page-level storytelling consistency across modules.

---

## 1. Iteration A - Forest Ecosystem Layer (Highest Priority)

### Goal
Bring Forest from single-focus hero to a data-backed mini ecosystem matching Streamlit rhythm.

### A1. Multi-tree grid and slot model
- Add local model: ForestTreeSlot, ForestStage, ForestFilter, SurpriseItem.
- Build 4xN responsive tree grid under the hero panel.
- Support slot states: empty, growing, mature.
- Keep selected slot state and persistent highlighting.

Acceptance
- Grid renders at least 12 slots.
- Filter chips work: All, Growing, Mature.
- Selecting a slot updates detail panel and action targets.

### A2. Stage and growth system
- Define stage thresholds (seed, sprout, seedling, small tree, big tree, mature).
- Map progress to stage with deterministic transition rules.
- Mature tiles show always-on sparkle blink.

Acceptance
- Stage name changes correctly when progress crosses thresholds.
- Mature tiles have visible periodic blink without manual trigger.

### A3. Surprise engine (daily-limited)
- Add timed random surprise spawn in forest layer.
- Surprise types: chest, rainbow, animal.
- Claim interaction updates points and claim quota.
- Enforce daily cap logic and dedup claim id.

Acceptance
- Surprise appears automatically during session.
- Claim removes item with animation and gives reward.
- Daily cap blocks further spawn/claim and shows clear reason.

### A4. Seasonal ambient layer
- Add month-based overlays:
  - Autumn: falling leaves
  - Winter: snow
  - Other: gentle motes
- Add low-power toggle to disable heavy animation loops.

Acceptance
- Visual season changes based on month.
- Low-power mode visibly reduces moving effects.

---

## 2. Iteration B - Event Feedback Layer (High Priority)

### Goal
Make user actions feel rewarding with short, clear, playful motion.

### B1. Recycle success burst
- On successful quick recycle or dropoff submit, trigger particle burst overlay.
- Duration 900-1400ms, non-blocking.

Acceptance
- Every successful recycle action shows one burst.
- No burst on failed action.

### B2. Harvest drama feedback
- If harvest succeeds:
  - tree crown glow pulse
  - token counter pop-up increment animation
  - progress reset transition

Acceptance
- Harvest visually distinct from normal growth.
- Token increase is obvious and animated.

### B3. Number rolling and chip transitions
- Animate points, drops, and token counters with tween rolling.
- Use per-counter delta coloring for gain/loss.

Acceptance
- Counters do not jump abruptly after actions.
- Positive and negative updates are visually distinguishable.

---

## 3. Iteration C - Cross-page Narrative Polish (Medium Priority)

### Goal
Make all resident modules share a coherent emotional language instead of isolated widgets.

### C1. Recycle page narrative
- Keep landscape hero but add dynamic statuses:
  - pending verification timeline
  - verified reward reveal card
- Add subtle submit transition between states.

### C2. Cart page narrative
- Add route pulse animation and status chips (en route, near, arrived).
- Keep map mode toggles but give each mode visual identity.

### C3. Rewards page narrative
- Add redemption success transition:
  - product card confirmation ripple
  - ledger insertion animation

### C4. Profile page narrative
- Avatar action transitions (upload/clear) and saved-community confirmation panel.

Acceptance (C overall)
- Each page has at least one unique signature motion.
- Feedback timing is consistent (fast: 200-350ms, event: 800-1400ms).

---

## 4. Suggested File Architecture Additions

- lib/features/forest/domain/forest_models.dart
- lib/features/forest/domain/forest_engine.dart
- lib/features/forest/presentation/widgets/forest_grid.dart
- lib/features/forest/presentation/widgets/forest_surprises_layer.dart
- lib/features/forest/presentation/widgets/forest_season_layer.dart
- lib/features/forest/presentation/widgets/forest_counters.dart
- lib/shared/animation/particle_burst.dart
- lib/shared/animation/rolling_number.dart
- lib/shared/animation/motion_tokens.dart

---

## 5. Delivery Order and Effort

### Step 1 (A1+A2) - 0.5 to 1 day
- Grid, filters, stage mapping, mature blink.

### Step 2 (A3+A4) - 0.5 to 1 day
- Surprise engine + season overlay + low-power toggle.

### Step 3 (B1+B2+B3) - 0.5 to 1 day
- Burst, harvest drama, rolling counters.

### Step 4 (C1-C4) - 1 to 2 days
- Narrative polish per module.

Total
- About 2.5 to 5 days for parity-level experience.

---

## 6. Definition of Done (Parity-oriented)

- Forest page includes: hero + grid + filters + surprise + season + mature cues.
- At least 3 key actions have dedicated event feedback (recycle, water/grow, harvest).
- Counter changes are animated, not abrupt.
- All new motion respects low-power mode switch.
- flutter analyze returns no issues.
- Runtime check on emulator passes with smooth frame pacing on normal mode.
