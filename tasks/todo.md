# Task: Improvements round — ship /method + repo consolidation, then Bracket explorer (2026-07-13)

Goal: a broad "any improvements" round. Part 1 (shipped): merge the stranded
method-page-detail branch (the method.json-driven full-methodology /method page) which had
fallen 17 commits behind master, and consolidate repo hygiene. Part 2 (in progress): a new
Bracket/Draw explorer tab rendering the authoritative Wikipedia draws the pipeline already
ingests, round by round, with the model's pre-match win prob on every match.

## Part 1 checklist — DONE
- [x] Pre-flight: no concurrent pipeline/arbiter; origin/master at daily eval-log commit.
- [x] Clean working tree: discard stale todo.md hunk + scheduled-actor data-log churn.
- [x] Rebase method-page-detail (1 commit) onto origin/master (17 ahead). Conflicts only in
      the two append-logs (lessons.md, todo.md) — kept both sides in date order. health.py /
      config.py / test_health.py auto-merged cleanly (my method.json checks grafted onto
      master's rewritten monitoring structure); verified semantically, not just textually.
- [x] Verify: 271 pytest + ruff clean; 148 vitest + eslint clean; static build (18 routes);
      /method rendered both tours on :3001 via Playwright (constants flip ATP 0.63/1.28/145
      ↔ WTA 0.62/320, featureCount 42, no JSX word-glue, no console errors); health --gate green.
- [x] Merge --ff-only to master, push (deploy run 29223604453 green through integrity gate +
      Pages deploy); live method.json serves the new structure (protocol tuneYears/valStart).
- [x] Prune: 4 local branches (freshness-monitoring, health-page, codex/fix-completed-main-draw,
      method-page-detail) + 3 remote + 2 worktrees (Tennis Elo-deploy-fix, heuristic-euclid).

## Part 2 checklist — DONE
- [x] sim/bracket.py: bracket_rounds (slots-forward fold, results-joined; NOT advance_slots'
      frontier fold) + price_bracket + oriented_logged; test_sim_bracket.py (13, incl. the trap).
- [x] Wire sim/tournaments.py (attach bracket in project_tournament/project_upcoming, price in
      build_tournaments via forecast-log join for honest completed-match probs).
- [x] model/export.py split → brackets.json (+ hasBracket on tournaments); data/health.py
      _check_brackets invariants; extend test_export.py (+1) / test_health.py (+12).
- [x] web: /bracket route (BracketTree.tsx, lib/bracket.ts, page + layout, seo.ts, Nav Matches
      group), reach-odds join, deep-link ?e=, empty states; bracket.test.ts (10); verify.mjs route.

## Review
- Part 1 shipped 2026-07-13; production /method live with full methodology for both tours.
- Part 2 shipped 2026-07-13. New /bracket tab renders the authoritative Wikipedia draws the
  pipeline already ingests, round by round. Completed matches carry the honest pre-match prob
  locked in the forecast log (a post-hoc recompute leaks post-match ratings — flagged "retro"
  when unlogged); pending matches use the current model so the bracket and /schedule agree.
- The frontier-fold trap (sim.draws.advance_slots mis-credits a player who won R1 then lost R2)
  is routed around by a results-joined forward fold, pinned by test_sim_bracket.
- Proof: 296 pytest + ruff clean; health --gate green with the new bracket invariants on REAL
  data (ATP Wimbledon 128, WTA 32+128); 158 vitest + lint + typed build (21 routes); Playwright
  walkthrough on :3000 — ATP 128-draw feeders correctly centred, upsets/seeds/scores/logged-vs-
  retro all render, section chips swap the sub-draw, WTA Bo3/2-section cross-tour, mobile scrolls
  the tree inside its box (page body does not), no console errors.
- Deviations: removed the per-card whileInView fade (kept below-the-fold cards invisible until
  scrolled — wrong for a static bracket); pinned round labels above the justify-around cards so
  feeders align. No refresh.yml change (overwrite-only artifact; mirror glob + both run modes cover it).
- **Production hardening (same day).** The first two /bracket deploys were BLOCKED by the
  pre-deploy gate on real data the clean local snapshot never exercised — both were bugs in my
  own invariants, not the data (last good deploy stayed live throughout): (1) the champion
  cross-check compared on casefold, flagging a diacritic-only spelling (results winner_name vs
  elo-canonical) — fixed to compare on _name_key. (2) the drawSize check excluded "Qualifier N"
  placeholders while tournaments.json drawSize counts them, so Gstaad's early-frozen draw (2
  named + 26 qualifiers = 28) read "2 round-0 players but drawSize 28" — fixed to count non-null
  slots. Both reproduced + pinned by tests; lesson recorded. Third deploy went green (Wimbledon
  completed with a champion + Gstaad both pass). (3) Follow-up quality guard: an early-frozen
  draw that's mostly unresolved placeholders shipped a wall of "Qualifier" cards; skip attaching
  a bracket unless a real majority of entrants are named (bracket_is_meaningful) — resolved draws
  (Wimbledon 128/128, a normal event with a few qualifiers) clear it, the 2/28 Gstaad doesn't.

---

# Task: Fix Wimbledon-final deployment failure (2026-07-11)

Goal: restore hourly Pages deploys after the WTA Wimbledon final switched tournament
projection into a completed-event path that included qualifying players and built an
impossible 256-slot bracket.

## Checklist
- [x] Inspect the two failed refresh runs and isolate `KeyError: 256` to WTA projection.
- [x] Reproduce the transition with a completed 128-player main draw plus qualifying rows.
- [x] Filter completed projections to `draw_level == "main"` when that provenance exists.
- [x] Add an output-health invariant blocking any singles draw above 128 players.
- [x] Run targeted and full Python verification.
- [x] Push the production fix and confirm a successful refresh + Pages deployment.

## Review
- Root cause confirmed from two Actions traces: after the WTA final arrived, the
  completed path unioned main + qualifying participants, `standard_seed_draw` padded
  the >128-player set to 256, and `simulate_tournament` failed on unsupported round 256.
- Fix is population-scoped, not a simulator expansion: completed projections now use
  main-draw knockout rounds only. A blocking health invariant rejects any future
  `drawSize > 128`.
- Local proof: focused tournament/health suites 51 passed; full suite 263 passed; ruff clean.
- First production retry (`2651a95`) exposed that source/legacy Q1/Q2 rows can be
  default-labelled `draw_level=main`; the same KeyError survived the provenance-only filter.
  Follow-up regression uses that production shape and filters recognized knockout rounds too.
- Second production retry (`e7e189e`) still produced the generic `KeyError: 256`, proving
  the offending bracket is not identified by those assumptions. Added a fail-fast diagnostic
  carrying tour/event/field/alive/completed/draw-state/wiki-slot context; next production trace
  will identify the exact construction path without weakening the deployment gate.
- Diagnostic run `36bc49a` identified the exact state: `Wimbledon`, field=133,
  completed=True, draw_state=final, wiki_slots=0. The completed path deliberately stopped
  applying the cached authoritative Wikipedia draw, reverting to a noisy results union.
  Final fix retains the Wikipedia field after completion while still running the completed
  (rating-seeded retrospective) simulation mode.
- **Production proof:** final commit `ab0bc18`; refresh run 29170578353 passed WTA export,
  pre-deploy integrity gate, data-health check, static build, artifact upload, and Pages deploy.
  Live cache-busted `data/wta/tournaments.json` reports Wimbledon completed with drawSize=128,
  aliveCount=1, champion Linda Noskova; homepage Last-Modified is 2026-07-11 22:35:38 UTC.

---

# Task: Hidden /health status page (2026-07-10)

Plan: C:\Users\varma\.claude\plans\do-we-have-something-refactored-music.md
Goal: a professional status page at /health (unlinked, URL-only) rendering every
source/check verdict from structured health.json data — one source of truth in health.py,
no client-side threshold logic. NOTE: built on ea1e678 (fresh-overlay alarm shadowed
while stats overlay current) — the shadow state renders as amber "covered", not red.

## Checklist
- [x] config.py: WEB_DATA_DIR moves here from pipeline.py (pipeline imports it)
- [x] health.py: source_checks(tour, h, now) structured rows (incl. shadow note);
      problems() derives from it; main() adds checks + generatedAt + output
      forecast_max_as_of; mirrors health.json to WEB_DATA_DIR after write
- [x] refresh.yml: move "Data health check" (write step) before the site build so the
      deploy ships a current health.json; "Report data health" stays last
- [x] web: useRootData in lib/tour.tsx; PAGE_META health entry; app/health/layout.tsx
      (noindex); app/health/page.tsx (banner, per-tour check grids, output integrity,
      forecast log, drift, build stamps, GitHub-runs strip, outbound links); NO nav link
- [x] tests: test_health.py source_checks structure + problems() consistency + report
      fields + web mirror; web/tests/health.test.ts pure helpers
- [x] Verify: pytest+ruff; local sentinel run mirrors health.json; npm test/lint/tsc;
      Playwright /health on :3001 (both tours, shadowed amber fresh row, screenshot);
      no internal link to /health; CI green -> master -> deployed page fresh

## Review (2026-07-10)
- **Shipped**: /health — an unlisted (URL-only, noindex/nofollow, absent from Nav)
  operations page rendering the sentinel's verdicts verbatim: per-tour source-check
  grids (value vs limit + ok/covered/fail), output-integrity state, forecast-log
  liveness, drift chips from track.json, build stamps, a last-30 pipeline-runs strip
  from the public GitHub API, and outbound links to Actions/issues. One source of
  truth: health.py's new `source_checks()` emits structured rows that problems() now
  DERIVES from (strings unchanged), so page and alerts can never drift; the shadowed
  fresh-overlay state (ea1e678) renders amber "covered". health.json now carries
  checks/generatedAt/forecast_max_as_of and is mirrored to web/public/data on every
  sentinel run; the CI write step moved pre-build so each deploy ships its own report.
- **Proof**: 261 pytest + ruff, 138 vitest (+11 new) + eslint + tsc green; `next build`
  exports /health with noindex; live sentinel run mirrored health.json (ATP fresh 19d
  amber-covered, all else green); Playwright screenshot of :3001/health shows both
  tours, gold covered row (#d9a854 computed), zero internal links to /health.
- **Deviations from plan**: rebased onto ea1e678 mid-task (concurrent session shipped
  the fresh-overlay shadow) — source_checks carries the shadow as an amber note row;
  test helper `row()` needed Partial<CheckRow> typing for tsc.

# Task: Close the input-freshness monitoring gaps (2026-07-10)

Plan: C:\Users\varma\.claude\plans\do-we-have-something-refactored-music.md
Goal: the freshness sentinel becomes hourly (spam-controlled), every silent input source
gets an age invariant, and the pipeline's own liveness is watched from outside it.
Input freshness stays ADVISORY — the pre-deploy --gate remains output-integrity-only.

## Checklist
- [x] config.py: HEALTH_MAX_FORECAST_AGE_DAYS=5 / HEALTH_MAX_CHARTING_AGE_DAYS=90 /
      HEALTH_MAX_FRESH_AGE_DAYS=14
- [x] health.py: charting_date_max()/fresh_date_max() IO seams; tour_health() new fields;
      problems() fresh-overlay (+Jan 1-14 grace) + charting checks; output_problems()
      forecast-log age (gate-ADVISORY marker); main() problems_changed flag
- [x] tests/test_health.py: _h() new defaults; fresh/charting/forecast-age/problems_changed
      cases; hermeticity patches for the 3 tests that hit the new IO seams
- [x] refresh.yml: sentinel + report on ALL modes; mode-aware issue dedup (quick+unchanged
      = quiet green); persist step continue-on-error + retry + trailing red step
- [x] watchdog.yml (new): daily refresh.yml-liveness check -> watchdog issue + red
- [x] web: Freshness.tsx staleness() helper (aging>=6h gold, stale>=26h red) + vitest cases
- [x] README (tennis_model): sentinel paragraph now says hourly
- [x] Verify: pytest + health/--gate live-fixture run + yaml parse + npm test/lint

## Review (2026-07-10)
- **Shipped**: input-freshness monitoring now covers every silent source and runs hourly.
  New sentinel invariants: fresh-overlay age (14d, off-season + Jan 1-14 grace), charting
  age (90d), forecast-log liveness (5d, gate-ADVISORY). The sentinel + data-health issue
  flow runs on quick runs too, dedup'd via health.json `problems_changed` (quick+unchanged
  = warn + stay green, so a standing failure alerts once, not 24x/day; recovery now closes
  the issue within the hour). Persist step hardened: continue-on-error + 4-attempt
  rebase-retry push + trailing step that reds the run after deploy/sentinel. New
  watchdog.yml guards refresh.yml's own liveness (no success in 26h -> watchdog issue +
  red). Web Freshness pill gains aging (>=6h gold) / stale (>=26h red + title) states.
- **Proof**: 260 pytest (+4 new) + ruff green; 127 vitest (+4 new) + eslint + tsc green;
  live-fixture sentinel run flagged the genuinely-stale local ATP fresh overlay (19d>14)
  and stayed quiet on WTA (13d) + charting (50d/47d<90); --gate exit 0 (freshness stays
  advisory); second sentinel run flipped problems_changed True->False; all workflow run
  blocks pass bash -n; Playwright screenshots confirmed gold/red/green pill states with
  computed colors matching --color-champ/--color-loss/--color-win.
- **Deviations from plan + two follow-on fixes shipped the same day**:
  (1) d67cb62 — the FIRST post-merge deploy was blocked by the pre-existing
  power-of-two real-draw gate check (shipped 7/8 during Wimbledon) tripping on Gstaad's
  standard ATP-250 28-draw (32-bracket, 4 byes). Fixed by sanctioning standard bye-draw
  sizes {24,28,48,56,96}; leak signatures (129/29/27) still block. Lesson added.
  (2) 422bd00 — the quick-run dedup design was flawed: `problems_changed` keys off the
  cache-carried prev health.json, but a red job never saves the cache, so every hourly
  run re-redded as "new" (the storm the dedup was meant to prevent). Re-keyed the
  quick-run red on "did this run OPEN the issue" (GitHub state, cache-immune); standing
  failures comment-on-change + exit 0. Lesson added.
- **Live proof in CI**: onset run created data-health issue #3 + red; next quick run
  commented once (stale prev) + green; the one after was fully quiet + green. Watchdog:
  green path, forced-failure path (red + issue #4), recovery (closed #4) all exercised
  via workflow_dispatch. And the new fresh-overlay invariant caught a REAL freeze on
  day one: TennisCourtLog's ATP overlay has published nothing since 2026-06-21 (19d,
  through Wimbledon) — previously invisible because ESPN kept merged result-age fresh.

---

# Task: /method full methodology, driven by exported method.json (2026-07-10)

Plan: C:\Users\varma\.claude\plans\yes-plan-it-out-hashed-starfish.md
Goal: add a "Full methodology" block to /method (exact Elo equations, per-tour tuned
constants, point model, combiner+calibration, adoption protocol) with ZERO hardcoded
tuned constants — a new pipeline-exported per-tour method.json carries the effective
production parameters (from the *_params_for accessors); prose in TSX, numbers from JSON.
Branch: method-page-detail. Daily-log dirty files (forecast_log, kalshi_ledger) belong to
the scheduled actors — never commit them here.

## Checklist
- [x] 1. config.py: hoist TUNE_YEARS/VAL_START; eval/tune.py + eval/ab_data.py +
      eval/compare.py import from config
- [x] 2. train.py: XGB_DEFAULTS + EARLY_STOPPING_ROUNDS hoists (zero behavior change),
      effective_xgb_params(tour)
- [x] 3. export.py: _camel, build_method(tour) (config-pure), _write line in export_all
- [x] 4. test_export.py: matches-accessors / shape+strict-JSON / atp-xgb-defaults tests
- [x] 5. health.py: "method" required stem + _check_method (sanity ranges,
      featureCount cross-check vs meta)
- [x] 6. test_health.py: _healthy_data() gains method key; missing-blocks /
      feature-count-drift / out-of-range tests
- [x] 7. generate method.json locally for both tours + mirror to web/public/data
- [x] 8. web/lib/method.ts: MethodDoc type, fmt, kAt (+ web/tests/method.test.ts)
- [x] 9. web/app/method/page.tsx: six detailed sections, Formula component,
      collapsible 42-feature list, explicit empty state
- [x] Verify: pytest + ruff; health --gate; npm test + lint + build; browser visual
      pass on :3001 (tour toggle flips constants; empty state on missing JSON)

## Review (2026-07-10)
- **Shipped**: /method now carries a six-section "Full methodology" block below the
  overview — exact Elo equations (expected score, update rule, dynamic-K curves with a
  K-at-n table, tier multipliers), surface blend + cross-surface transfer, margin of
  victory, the serve/return Markov model, the XGBoost+Platt combiner (hyperparameter
  table + collapsible 42-feature list), and the adoption protocol with leakage
  guarantees + links to the tuning logs/ledger. Every number renders from a new
  pipeline-exported `method.json` (per tour, written by `export.build_method` — pure
  config via the `*_params_for` accessors, so full AND quick paths always publish
  current production intent). Zero hardcoded tuned constants in page copy — the exact
  failure the 2026-07-09 lessons entry recorded is now structurally impossible for the
  detail sections. `method.json` is a REQUIRED health-gate stem with sanity +
  featureCount-vs-meta drift checks.
- **Proof**: 262 pytest (+6) + ruff green; `health --gate` green with the new stem;
  130 vitest (+7) + lint 0 errors + typed static build green; 20 browser checks on
  :3001 via a playwright-core script (ATP constants 145/0.63/0.27/1.28, WTA
  320/0.62/0.72/no-Bo5/xgb-override table, 42 chips, float noise cleaned, explicit
  empty state with method.json renamed away, overview intact, no orphaned sections).
  Screenshots in web/.verify/shots/.
- **Deviations from plan**: (1) the Plan agent's "force-add the mirrored JSON" step was
  dropped — `git ls-files web/public/data` proved NOTHING under it is tracked; CI
  regenerates all JSON pre-build, local dev regenerates via the one-liner. (2) Next
  16/Turbopack drops SOME same-line spaces after JSX interpolations (rendered
  "ATPtour", "400days", "0.27of the" — while identical patterns elsewhere survived);
  fixed with explicit {" "} after every expression/element followed by prose and a
  rendered-DOM glue scan; recorded in lessons.md.

---

# Task: Forecast drift monitor — event-driven "re-tune recommended" signal (2026-07-10)

Plan: C:\Users\varma\.claude\plans\one-refinement-i-d-suggest-prancy-hellman.md
Goal: semiannual re-tune cadence becomes a ceiling, not a bet — watch the live forecast log
daily and raise an ADVISORY health signal (daily data-health issue) when the model scores
measurably worse than its own stated confidence. Composition-safe statistic: paired per-match
d = realized logloss − forecast entropy (d > 0 = overconfident/decayed), trailing 90d window
anchored to newest graded date, filtered to current model_version.

## Checklist
- [x] config.py: DRIFT_WINDOW_DAYS / DRIFT_MIN_N / DRIFT_TRIGGER_K / DRIFT_MIN_EXCESS
      (+ "bump __version__ when re-tuning" comment)
- [x] eval/track.py: pure _drift_block(graded, baseline, current_version) → status
      ok|drift|insufficient + d/se/t + baseline (accuracy.json combiner, context-only)
      + worstBin; wired into grade()'s matchForecasts as "drift" (NaN-free by construction)
- [x] data/health.py: "forecast drift" _GATE_ADVISORY marker + advisory check on
      track.json drift.status == "drift" ("re-tune recommended" problem string)
- [x] tests/test_track.py: calibrated-ok, overconfident-flags (+ one-sided: lucky window
      never fires), below-min-n, window+version filter, grade() end-to-end JSON-safe
- [x] tests/test_health.py: healthy fixture gets drift block; drift flagged advisory
      (never gate-blocking); insufficient/ok/missing-key silent
- [x] Verify: pytest 256 + ruff green; health + --gate exit 0 both before regeneration
      (missing drift key → silent) and after; quick refresh regenerated track.json

## Review (2026-07-10)
- **Shipped**: the forecast drift monitor. `eval/track.py::_drift_block` computes the
  composition-safe calibration-drift statistic (paired per-match d = realized logloss −
  forecast entropy; d > 0 = overconfident/decayed; one-sided) over a trailing 90d window
  anchored to the newest graded result date, filtered to the current `__version__`, and
  ships it in `track.json.matchForecasts.drift` (auto-mirrored to the web). Trigger:
  n ≥ 150 AND d > 2.5·SE AND d > 0.02 nats → status "drift", which `data/health.py`
  surfaces as an ADVISORY "re-tune recommended" problem — lands in the daily data-health
  GitHub issue, never blocks a deploy. accuracy.json combiner logloss rides along as
  context (`baseline.dLogloss`), never as the trigger (composition-confounded).
- **Proof**: 256 pytest (+6 new) + ruff green. Real-data run: gate exit 0 pre- and
  post-regeneration; quick refresh produced ATP drift `"insufficient"` (n=114 < 150,
  arms in ~1 week) and WTA `"ok"` (n=181, d=+0.0076±0.0282, t=0.27 — calibrated), both
  parsed NaN-free by the gate's strict reader.
- **Deviation from plan**: none. WTA arming immediately (181 graded ≥ 150) was a
  pleasant surprise vs the plan's ATP-only n=113 estimate.
- **Ritual (user-facing)**: the monitor resets on re-tune only if `__version__` is
  bumped — encoded in the config comment; make the bump part of the semiannual re-tune.

---

# Task: Site IA reorganization + attribute Explorer (2026-07-09)

Plan: C:\Users\varma\.claude\plans\lets-talk-from-first-tingly-pizza.md
Goal: first-principles IA cleanup (Matches group, /upcoming→/results rename, label/title
consistency), tour+player state in the URL (shareable deep links + cross-links everywhere),
a new /explorer tab (scatter of any 2 attributes + sortable stat table over one shared
attribute registry), and export enrichment (heightCm, per-surface serve/return, form90,
winRate10) so the explorer has real axes.

## Checklist
- [x] A: Python export enrichment (export.py ctx param + new fields, H2HState.last_results,
      health gate invariants, test_export + test_health cases, regenerated data mirror)
      — 250 pytest + ruff green; quick refresh ran both tours; fields verified in
      web/public/data (Sinner 191cm / winRate10 0.9; WTA heights null 82/200); gate green
- [x] C1-C2: web/lib/url.ts pure helpers + tour-in-URL sync (TourUrlBridge) + url tests
- [x] B: route rename /upcoming -> /results + redirect stub + nav restructure (Matches group,
      Explorer entry) + seo.ts + label/title consistency pass
- [x] D1: extract shared components/ScatterChart.tsx from strength page (pixel-identical)
- [x] D2-D3: EXPLORER_AXES registry + /explorer page (Scatter | Table views, URL state) + tests
- [x] C3-C4: player deep links (/player?p, /style?a&b, /predict?a&b) + cross-links
      (rankings, trends, CallCard, dots, H2H)
- [x] Verify: python pytest + health gate; web test/lint/build; Playwright E2E on :3001

## Review (2026-07-09)
- **Shipped**: the full IA reorg — nav is now Overview | Matches (Schedule, Results) |
  Players (…, Explorer) | Forecasts | Model; /upcoming renamed /results with a client
  redirect (query forwarded); nav labels == page titles (old nicknames moved to eyebrows).
  Tour state lives in the URL (?tour=wta, atp elided; URL > localStorage > default) and
  players are deep-linkable everywhere: /player?p=, /style?a=&b=, /predict?a=&b= (names,
  not indices), with cross-links from rankings rows, trends rows, CallCards (home/
  schedule/results/track), strength+explorer dots, and profile H2H/recent opponents.
  New /explorer: Scatter (any 2 of 20 registry axes, presets, group-mean cross) + Table
  (all axes as sortable columns, nulls last, sticky name column) — both URL-addressable
  (?view/&x/&y/&sort/&dir). Python export now ships heightCm, per-surface serve/return,
  form90, winRate10 (explicit 90d/last-10 windows — NOT the tours' tuned windows).
- **E2E-caught bugs (fixed during verification)**: (1) TourUrlBridge reverted toggles —
  it applied the stale URL param before router.replace landed; fixed by only applying
  URL→state when the search string actually changed (ref-tracked navigation detection).
  (2) The /upcoming redirect's router.replace lost the race against the tour bridge's
  own replace; fixed with a hard window.location.replace (base-path aware).
- **Proof**: Python 250 tests + ruff + health gate green; quick refresh regenerated both
  tours (Sinner 191cm/winRate10 0.9; WTA heights null 82/200 as expected). Web 118 tests
  + lint 0 errors + build 19 routes; scripts/verify.mjs 10/10 routes, 0 console errors;
  Playwright walked every flow above on :3001 (toggle URL round-trip incl. scroll
  preservation, deep-link precedence, diacritic names, redirect with ?tour=wta,
  15-chip mobile strip, table sort desc/asc with URL restore).
- **Deviation from plan**: none of substance; the two race fixes above were within-plan
  contingencies (the plan flagged replace-mechanism fallbacks).

---

# Task: Autonomous WTA-first research round (2026-07-09)

Base: `605ff12b6f588b0b458dea7b37f735b217001000`; branch: `research/2026-07-09-codex`.
Measured start: 2026-07-09 18:44 EDT. Budget: default 8h. Scope: open raw-signal
ideas only; never modify `eval/` or push.

## Checklist

- [x] Read PROGRAM, backlog, ledger, lessons, architecture docs, and config; incumbent pytest green (226).
- [x] Cut isolated research branch and perform round-zero read-only idea fan-out.
- [x] R3-001: 3-year recent H2H feature rejected: WTA passed narrowly, ATP failed both windows.
- [x] Triage retirement-depth and rate-channel ideas; declare the next parity-feasible experiment.
- [x] Run only the required Tier 1/Tier 2 gates; retain or revert each arm honestly.
- [ ] Run final test + ruff verification; no rebuild is needed because no adoption survived.
- [x] Append the narrative result and final ledger diff; leave the branch green.

## Review

- No adoption. R3 stopped under PROGRAM condition 3: the backlog is exhausted and two
  self-generated candidates closed consecutively (MCP coverage decline, ordinal-rank arbiter reject).
  See `tasks/tuning-results-2026-07-09-codex.md`.

---

# Task: Daily output health-check + actionable GitHub-issue alert (2026-07-08)

Plan: C:\Users\varma\.claude\plans\can-we-run-a-greedy-pudding.md
Goal: the daily build already checks source freshness (`data/health.py`); extend it to
also validate the produced JSON the web reads (counts/tournaments/matches/predictions),
and on any problem auto-file/comment/close a single `data-health` GitHub issue with the
exact problems + a ready-to-paste fix prompt, so it can be picked up in a new session.

## Checklist
- [x] config.py: `HEALTH_MIN_MATCHES`, `HEALTH_MAX_BUILD_AGE_DAYS`, `HEALTH_MAX_LIVERANK_NULL_FRAC`
- [x] data/health.py: `read_outputs()` IO seam + pure `output_problems()` (missing/corrupt files,
      feature-schema drift, match floor+monotonic drop, activePlayers, build freshness, eloRank
      contiguity, placeholder-name leak, matrix antisymmetry, tournament status/drawStatus/
      aliveCount≤drawSize, real-draw power-of-two, projection prob-bounds+monotonicity, upcoming
      identical-players, fixtures upset-flag, forecast-log monotonicity, track graded+pending==logged);
      `format_issue_body()` + `--issue-body`; aggregated into `main()`/health.json; `_offseason` shared
- [x] tests/test_health.py: 17 new synthetic cases (healthy-clean, each corruption fires its flag,
      season-gated emptiness/liveRank, read_outputs missing/corrupt, issue-body render) — 24/24 pass
- [x] .github/workflows/refresh.yml: `issues: write`; health runs without `--strict`; new
      "Report data health" step opens/comments/closes the `data-health` issue and reds the run
- [x] tennis_model/README.md: documented the two-layer sentinel + the data-health issue flow

## Review
- **Outcome:** ATP output validates clean; WTA (locally stale, built Jul 6 pre-`drawStatus`) is
  correctly flagged (missing drawStatus + newest-match age) — proving both the happy path and
  detection. `--issue-body` renders the actionable Markdown. ruff clean; test_health 24/24.
- **Deviation 1 (important):** the planned unconditional "drawSize is a power of two" hard-fail was
  WRONG — `drawSize = len(field_pool)`, so completed events are legitimately non-power-of-two
  (34/37/41/43 = main draw + qualifiers). Gated it to `drawStatus == "real"` (a true bracket),
  which is where a leaked TBD (128→129) actually shows. Added a "missing drawStatus" schema check.
- **Deviation 2:** `FEATURES` import lifted to module top (ruff I001; no import cycle); issue body
  capped at 50 problems.
- **Scope note:** runs on the daily FULL run only (matches the existing health step); extending to
  the hourly quick refresh is a deliberate future option. Only takes effect on `master` (daily cron).
- **Unrelated, pre-existing:** this branch's WIP (the MONTH_SURFACE / `enrich_upcoming(tour)` surface
  refactor below) currently breaks `test_upcoming.py`/`test_track.py`/`test_tournament_*` at import
  time — confirmed independent of this task (fails identically with my 3 files stashed). test.yml is
  red until that refactor lands.

---

# Task: Fix clay tournaments mislabeled as GRASS — Wikipedia surface backfill (2026-07-08)

Plan: C:\Users\varma\.claude\plans\indexed-leaping-petal.md
Bug: /schedule showed clay events (Grand Est Open 88, Nordea Open) as GRASS. Surface for
live/new events resolved as archive-name-match -> July="Grass" month fallback; both miss the
archive (Nordea archived under city "Bastad"; Grand Est brand-new). Root-cause fix: Wikipedia
main-article `surface` infobox (both = Clay) as a new tier between archive and month, corrected
at the SOURCE (results.clean) so ratings + every board agree; no hardcoded surface table.

## Checklist
- [x] config.py: MONTH_SURFACE (moved from results._MONTH_SURFACE, next to SURFACE_MAP)
- [x] data/surface.py (new, offline leaf): wiki_surface / wiki_surface_map / resolve_surface
      (archive -> wiki cache -> MONTH_SURFACE); imports only config, never touches the network
- [x] data/draws_wiki.py: _parse_surface (pure regex, SURFACE_MAP-canonical) + event_surface
      (main-article resolve; year + parseable-surface + body-anchor bounds — no infobox-NAME gate,
      which wrongly rejected slams) + surface pass in download_wiki_draws -> wiki_surface.json
      (separate cache, outside draw gate, never caches a miss)
- [x] data/results.py: clean wiki-cache fill between _backfill_event_attrs and month; use
      config.MONTH_SURFACE; drop _MONTH_SURFACE literal
- [x] model/upcoming.py: _surface_best_of + enrich_upcoming take tour, use resolve_surface;
      thread tour from export.build_upcoming + eval/track.log_forecasts
- [x] sim/tournaments.py: project_upcoming uses resolve_surface (left project_tournament —
      it inherits the corrected surface_b)
- [x] tests/test_surface.py (offline): _parse_surface fixtures, wiki_surface(_map) tmp cache,
      resolve_surface priority, loader "Nordea Open"+cache -> surface_b == Clay; test_upcoming
      threaded tour (removed a leaky module-level stub)
- [x] Verify: pytest 193 + ruff clean; live event_surface all correct (Nordea/Grand Est/Palermo/
      Hamburg=Clay, Wimbledon/Eastbourne=Grass); real _download_wiki_surfaces populated
      wiki_surface.json (Grand Est + Nordea -> Clay); loader unit test (cache -> Clay, no cache -> month)

## Review (2026-07-08)
- **Shipped:** Wikipedia main-article `surface` infobox as the authoritative surface source for
  live/new events, cached per tour (`live/<tour>/wiki_surface.json`, written by the existing
  `download_wiki_draws` sweep) and read by one offline helper `data.surface.resolve_surface`
  (archive -> wiki cache -> month). Wired into all three surface-resolution points: the loader
  `results.clean` (fixes `surface_b` at the SOURCE -> ratings + live `tournaments.json` +
  `bySurface` scoring), and the two pre-start paths `upcoming._surface_best_of` (schedule board +
  forecast log) and `tournaments.project_upcoming`. No hardcoded surface table.
- **Root-cause depth:** fixing only the prediction points would have regressed to Grass mid-event
  (project_tournament reads surface_b; live ESPN rows carry month-fallback Grass with no
  provenance that the archive tier would trust). Correcting surface_b in `clean` is the linchpin.
- **Deviation from plan:** dropped the planned "infobox-tennis" name gate in `event_surface` — it
  false-rejected Grand Slams (their main article uses a differently-named infobox) even though the
  `surface=` field parses fine. A parseable `surface=[[…court]]` field IS the tennis-tournament
  signal; kept year-in-title + body-anchor as the wrong-event bounds. Caught by the live smoke
  (Wimbledon returned None -> now Grass).
- **Proof:** pytest 193 + ruff clean. Live `event_surface`: Nordea/Grand Est/Palermo/Hamburg = Clay,
  Wimbledon/Eastbourne = Grass (all correct). Real `_download_wiki_surfaces('wta')` cached the two
  reported events as Clay. `test_surface.py` pins the parser, the cache reader's graceful
  degradation, the resolve priority, and the end-to-end loader (July "Nordea Open" -> Clay with the
  cache, Grass month-fallback without it). Web layer already renders the stored surface verbatim.
- **Not committed** (user hasn't asked); `data/raw/` (incl. wiki_surface.json) is gitignored and
  regenerated by the daily refresh. Change is code + tests only; scoped away from the concurrent
  session's health/tournament_level work in the same tree.

---

# Task: "Up next" upcoming-matches grid on the Overview page (2026-07-08)

Plan: C:\Users\varma\.claude\plans\foamy-hugging-castle.md
Goal: surface the model's latest match predictions on the landing page ("so the latest
models are always available"). Frontend-only — reuses the already-wired upcoming.json +
CallCard(tone="projection"). User-chosen design: a 2-col card grid BELOW the title race.

## Checklist
- [x] web/lib/upcoming.ts: pure `upcomingCard(m)` helper (fav on top → CallCard props);
      dedups the aFav/fav/dog block previously inlined in schedule/page.tsx
- [x] web/app/schedule/page.tsx: consume the helper (behaviour identical)
- [x] web/app/page.tsx: local `UpNext` component (next 6, soonest-first; header + "full
      schedule →" link; self-hides when empty); mounted below SlamHero (slam view) and
      above the tournaments grid (no-slam view); aria-label for parity with LiveTicker
- [x] web/tests/upcoming.test.ts: upcomingCard cases (A-fav, B-fav, complement, meta)
- [x] Verify: npm test (90) + lint (0 err) + build (17 routes) green; :3000 Playwright
      render (grid below title race, fav accent, %s sum to 100, tour swaps, empty-hides,
      /schedule unchanged)

## Review (2026-07-08)
- **Shipped**: an "Up next" grid on the Overview page — next 6 scheduled matches with the
  model's win prob, favourite in accent, "full schedule →" to /schedule. Sits BELOW the
  title race in the Slam view and above the tournaments grid otherwise; self-hides when
  `upcoming.json` is empty (the explicit empty-state stays on /schedule). New local
  `UpNext` in web/app/page.tsx, mounted in both layout branches.
- **Reuse / no drift**: the favourite/underdog → CallCard mapping is now a single pure
  helper `upcomingCard` in web/lib/upcoming.ts, consumed by BOTH the home grid and the
  /schedule board (refactored to it — behaviour identical). Reuses existing `CallCard
  tone="projection"`, `useData`, `Reveal`. Frontend-only — no pipeline/data change.
- **"Latest models always available"**: `upcoming.json` is already regenerated on every
  full and `--quick` refresh and auto-mirrored, so the landing page always shows the
  current model's calls with zero extra plumbing.
- **Proof**: web 90 tests (4 new `upcomingCard`, one tied to real pA=0.6518), lint 0
  errors, build 17 routes. Playwright verified on :3000 (the concurrent session's dev
  server serves the shared tree; a 2nd Next dev on :3001 is refused): WTA + ATP each
  render 6 cards below the title race, every card cross-checked vs upcoming.json (names +
  complementary %s + round; e.g. WTA Bencic 69% / Kalinskaya 31%); empty upcoming.json →
  section absent; /schedule still 16 panels. Screenshots in scratchpad.
- **Coexists with the concurrent Wikipedia-draw session**: both sessions edited
  web/app/page.tsx (their drawStatus/DrawCaveat + my UpNext); combined build/lint/tests
  green.
- **Note**: local upcoming.json is a round behind the local title race (R64 vs R16 stage)
  — a stale-snapshot artifact; production regenerates both together each refresh.

---

# Task: Download the full tournament draw at release (Wikipedia) + honest draw labeling (2026-07-08)

Plan: C:\Users\varma\.claude\plans\do-you-download-the-curried-pancake.md
Goal: ESPN can't supply a full draw at release (fills the bracket by daily order-of-play, so
`live_draw` silently Elo-seeds a hypothetical bracket). Add Wikipedia (MediaWiki API) as the
authoritative draw source — the complete ORDERED bracket the day it's released, down to ATP-250 —
so tournaments project on the REAL draw from release onward (incl. pre-start). ESPN stays for live
scores/eliminations. Add a `drawStatus` (real/partial/seeded/final) label as an honest safety net.
Closes the 2026-07-08 "known limit" below.

## Checklist
- [x] config.py: WIKI_API, WIKI_UA, WIKI_TITLE_OVERRIDES; requirements.txt pin mwparserfromhell==0.7.2
- [x] data/live.py: parse_event_meta (event → start/end/espnId) for pre-start discovery
- [x] data/draws_wiki.py: discover (fetch_events) → resolve title (search API, year+anchor+gender
      gated) → parse `-Compact-` sections in doc order (geometry-aware byes via RD2) → ordered
      slots + seeds + bestOf → wiki_draws.json; idempotent (keep captured draws) + best-effort
- [x] sim/draws.py: advance_slots (collapse ORDERED bracket by eliminated, keeping adjacency —
      chosen over the planned `current_matchups`+live_draw round-trip, which would strength-seed
      downstream halves and lose the real draw); _seat_frontier + draw_status; refactor live_draw
      (bit-identical, existing 5 tests green)
- [x] sim/tournaments.py: _load_wiki_draws; wiki precedence in project_tournament (+drawStatus);
      _simulate_projection helper; project_upcoming + pre-start discovery (display-name dedup +
      already-ended skip) in build_tournaments
- [x] model/upcoming.py: union wiki R1 rows into load_upcoming (schedule board + forecast log)
- [x] pipeline.py + data/download.py: wire download_wiki_draws (quick + full + --kind wiki/live)
- [x] web/lib/ui.ts: drawCaveat; web/app/page.tsx: upcoming status + drawStatus type + DrawCaveat UI
- [x] tests: test_draws_wiki.py, test_tournament_status.py, extend test_sim_draw.py, web ui.test.ts
- [x] Verify: pytest 166 + ruff clean; web 90 tests + lint 0-err + build 17 routes; live smoke
      (draws_wiki → Wimbledon 128 real; --quick → tournaments.json drawStatus real); :3001 Playwright
      (seeded caveat / partial caveat / upcoming badge / real = no caveat, 6/6, 0 console errors)

## Review (2026-07-08)
- **Shipped**: Wikipedia (MediaWiki API) as the authoritative draw source. `data/draws_wiki.py`
  discovers current/upcoming events from the ESPN sweep, resolves each to its draw article
  (year + distinctive-anchor + exact-tour gated — verified this rejects last-year and wrong-tour
  hits, e.g. Winston-Salem→AO and ATP Eastbourne→Women's), and parses the ORDERED bracket by
  stitching the `-Compact-` section templates in document order (byes read from RD2 geometry,
  disambiguators stripped, qualifiers kept distinct). `sim/tournaments.project_tournament` now
  prefers the wiki ordered draw (`advance_slots` collapses it by ESPN eliminations, keeping real
  adjacency → exact every round, closing the "downstream pairings strength-seeded" known limit
  below), and `build_tournaments` surfaces not-yet-started events as `status:"upcoming"`. A
  `drawStatus` (real/partial/seeded/final) rides through to the web, where `DrawCaveat` flags a
  seeded/partial board so a projected bracket never masquerades as the official one.
- **Deviation from plan**: used `advance_slots` (order-preserving collapse) for the wiki path
  instead of `current_matchups`→`live_draw`; the latter re-seats by strength and would have
  re-introduced the very downstream-half error the wiki draw exists to fix. Honest labeling
  (`draw_status`/`_seat_frontier`) still ships for the ESPN-only fallback.
- **Proof**: Python 166 passed + ruff clean; web 90 passed + lint 0 errors + build 17 routes.
  Live: `draws_wiki` parsed 2026 Wimbledon (128, bo5, ordered) + Eastbourne; `--quick` produced
  `tournaments.json` with Wimbledon `status:live drawStatus:real size:128`, no phantom duplicate.
  Playwright on :3001 (server was the concurrent session's :3000): seeded Slam → "PROJECTED DRAW"
  banner, partial → "DRAW INCOMPLETE", upcoming → "DRAW RELEASED" badge + pre-event odds, real →
  unchanged (no caveat); 6/6 assertions, 0 console errors (screenshots in scratchpad).
- **Not done (by design)**: Challenger/ITF draws (spotty on Wikipedia — would need a paid API);
  the seeded-Slam SlamHero shows the banner but keeps the full table (no collapse-to-Champion —
  the banner already makes the projection honest); WTA wiki cache filled on the next full/quick
  refresh (smoke ran ATP only). New lesson recorded in tasks/lessons.md.

---

# Task: "Upcoming matches" predictions page — ATP + WTA (2026-07-08)

Plan: C:\Users\varma\.claude\plans\radiant-sniffing-moonbeam.md
Goal: a /schedule page listing the next set of scheduled matches (from upcoming.csv) with the
model's current win prob, both tours. Future-proof: ONE shared "scheduled matchup → prediction"
primitive reused by the forecast log AND the web export (no duplicated resolve/surface/win_prob).

## Checklist
- [x] model/upcoming.py: load_upcoming, MONTH_SURFACE + event_attrs (relocated from track),
      enrich_upcoming(predictor, df, up_df) -> neutral rows {event,date,round,surface,best_of,
      playerA,playerB,pA}; resolve names, infer surface/bo, win_prob; skip unknown/same
- [x] eval/track.py: consume enrich_upcoming + load_upcoming; drop local copies; behaviour
      preserved (test_track.py green)
- [x] model/export.py: build_upcoming (enrich + _display_name + sort) → write upcoming.json in
      export_all; sim/tournaments._load_upcoming re-points at load_upcoming
- [x] tests/test_upcoming.py; pytest (153) + ruff green
- [x] web bits.tsx: CallCard tone?: "result"|"projection" (favourite in accent, no verdict)
- [x] web/lib/upcoming.ts (type + groupByEvent); app/schedule/{page,layout}.tsx; seo.ts entry;
      Nav.tsx Forecasts item
- [x] web/tests/upcoming.test.ts; npm test (84) + lint (0 err) + build (17 routes) green
- [x] Generated real upcoming.json (atp+wta) from saved predictor; rendered /schedule both tours;
      review below

## Review (2026-07-08)
- **Shipped**: new `/schedule` page ("On Deck", nav "Upcoming matches" in Forecasts) listing
  every scheduled/in-progress match grouped by tournament with the model's current win prob,
  both tours. Backend: one shared primitive `model/upcoming.py` (`load_upcoming`, `event_attrs`,
  `MONTH_SURFACE` reused from `data.results`, `enrich_upcoming`) that `eval/track.py`,
  `model/export.build_upcoming`, and `sim/tournaments._load_upcoming` all consume — the
  name-resolution/surface-inference/`win_prob` logic now lives in exactly one place (the
  future-proofing ask). `CallCard` gained `tone="projection"` (favourite in accent, no
  winner-green/verdict) — merged with the concurrent session's sum-to-100 label change.
- **Behaviour preserved**: `test_track.py` green after the refactor (forecast log unchanged);
  the just-landed live-draw path still gets its matchups (sim `_load_upcoming` → 17 Wimbledon).
- **Proof**: Python 153 passed + ruff clean; web 84 passed + lint 0 errors + build 17 routes.
  Real `upcoming.json` generated from the saved predictor (16 ATP + 16 WTA, Wimbledon R64).
  Cross-check: JSON `pA` == direct `win_prob` with inferred Grass/Bo5, exact. Rendered both
  tours on :3001 (preview_screenshot times out here per the saved note, so verified via DOM
  snapshot + `preview_eval`): favourite on top, labels sum to 100, 16 accent bars / 16 muted /
  **0 green** (projection tone correct), tour toggle re-fetches WTA (Bencic 69% > Kalinskaya 31%).
- **No CI change**: `upcoming.json` is overwrite-only output (like fixtures.json) regenerated by
  `export_all` on full AND `--quick` runs, auto-mirrored by `pipeline._mirror` — not append-only
  state, so no refresh.yml persistence needed. Prod fills it on the next refresh.
- **Extensible / not done (by design)**: flat row schema leaves room for per-player rank/seed
  later; `bestOf` already in the JSON though the card doesn't show it yet.

---

# Task: Redesign "recent calls" match cards — show both projections (2026-07-08)

Plan: C:\Users\varma\.claude\plans\these-also-do-not-harmonic-pudding.md
User: /track "recent calls" cards (and the /upcoming Feed twin) showed one ambiguous
number — P(first-listed player) — decoupled from the green (winner) and the ✓/✗ (model's
pick). Chosen fix (Option A, against a live mockup): stacked probability bars showing BOTH
players' win %, winner in green, verdict falls out of bar length. Pure frontend (data
already carries p and 1−p); no pipeline/retrain.

## Checklist
- [x] bits.tsx: shared `CallCard` (two players, per-side prob bar, winner green + dot,
      footer note + verdict; `glow` opt-in for the Feed's hover) — reuses `.bartrack`,
      `pct`, `surfaceColor`, `SPRING_SOFT`
- [x] track/page.tsx: map `mf.recent` → CallCard (note "model favoured X", verdict
      called it/missed); fix the escaped-brace footnote bug
- [x] upcoming/page.tsx: map `Fixture` → CallCard (winner on top, score as note, upset
      verdict); drop now-unused `pct`/`surfaceColor` imports
- [x] Verify: web lint + build + vitest green; Playwright screenshots of /track + /upcoming
      (atp + wta) show both bars/winner-green/verdict; cross-check 2–3 vs track.json

## Review (2026-07-08)
- **Shipped**: one shared `CallCard` in `web/components/bits.tsx` rendering two players,
  each with their own win-probability bar (winner green + dot + bright text, loser muted
  grey), a footer note (favoured player / match score) and a verdict. Wired into both
  `track/page.tsx` ("recent calls") and `upcoming/page.tsx` (The Feed) — the two can no
  longer drift. Fixed the escaped-brace footnote bug on /track (`P({first player} wins)`).
- **Pure frontend**: both projections derive in-component from the single stored `p`
  (playerB = 1 − p) / `modelProb`; no pipeline, data, or retrain changes.
- **Proof**: `npm run lint` 0 errors; `npm test` 81/81; `npm run build` clean (all 16
  routes). Playwright (chrome, :3000, both tours) + DOM extraction cross-checked vs
  track.json/fixtures.json: the old contradiction now reads right — Majchrzak 72% /
  **Svajda 29% (green, winner)** · "model favoured Majchrzak · missed ✗"; Feed shows the
  winner on top with the score preserved and "upset ✗" on underdog wins (Bergs 48%).
  Screenshots in scratchpad `/shots/{track,upcoming}_{atp,wta}.png`.
- **Labels sum to 100**: `CallCard` rounds the top/authoritative side and shows the other
  as its complement, so the two %s always total 100 even on exact-half splits (bar widths
  still use the true probabilities). Verified: the old 72%/29% Majchrzak–Svajda card now
  reads 72%/28%.
- **Note**: a concurrent session's /schedule task plans to add a `tone` prop to `CallCard`
  to reuse it for pre-match projections — the component is already structured for that.

---

# Task: Live forecast uses the ACTUAL draw, not Elo re-seeding (2026-07-08)

Bug (clear repro): live scorecard showed Sinner 97% / Djokovic 55% to reach the F while
they actually play each other in the SF (must sum to 100%). Root cause: `project_field`
→ `standard_seed_draw` re-seeds survivors into a synthetic 1v4/2v3 bracket, ignoring the
real matchups that `data/live.parse_upcoming` already captures in `upcoming.csv`.
Scope chosen by user: FULL real-draw (respect current-round matchups at every stage;
seed only genuinely-unknown downstream pairings).

## Checklist
- [x] draws.py: `live_draw(alive, matchups, rank)` — seat survivors by real matchups
      (pairs=adjacent, already-advanced players=bye into next round); seed the unknown
      downstream + fall back to `standard_seed_draw` when no/partial matchup info
- [x] tournaments.py: `_load_upcoming(tour)`; thread resolved matchups through
      `build_tournaments` → `project_tournament`; live branch uses `live_draw`,
      completed branch keeps full-field seeding (pre-tournament title odds)
- [x] tests/test_sim_draw.py: real-pairing adjacency, fallback (no/partial matchups),
      and the money test — actual-opponent reach-F probs sum to ~100%
- [x] Verify: pytest (147 passed) + ruff green; before/after reach table printed
      (Sinner+Djokovic 152%→100%); completed path byte-identical to old project_field

## Review (2026-07-08)
- **Shipped**: `sim/draws.live_draw` (real-matchup bracket for live events),
  `sim/tournaments._load_upcoming` + matchup plumbing through
  `build_tournaments`/`project_tournament`, module-docstring rewrite, 5 new tests
  (`test_sim_draw.py`). Live events now honour the actual draw; completed events and
  the hypothetical `draws.json` are untouched (`old.equals(new) == True`).
- **Proof**: with the four Wimbledon survivors, OLD gave Sinner.F+Djokovic.F=152%
  (they play each other!); NEW gives 100% for both real SF pairs and shifts
  Zverev.F 45%→92% (he faces Fery, not Djokovic). Reach-F identity `P(a)+P(b)=1`
  for SF opponents holds to 1e-9 in the test.
- **Scope / known limit (full real-draw, as chosen)**: exact whenever the current
  round's matchups are fully posted (always true SF/F; usually true mid-Slam). A
  partial frontier (some of a round played, rest pending → non-2^k "units") falls
  back to rating seeding for that transient window — never wrong, just less precise,
  and no worse than before. Downstream pairings the feed can't yet know (which half
  two future winners land on) are still strength-seeded; unavoidable without draw
  positions (ESPN omits `match_num`).
- **Not touched (separate/pre-existing)**: the stale on-disk `fields.json` carries a
  leaked `TBD` (129-count) from before the `_PLACEHOLDER_NAMES` filter; current code
  already drops it, so the next refresh self-heals. `live_draw` handles a stray TBD
  safely anyway (unpaired → non-2^k → seed fallback).

---

# Task: Kalshi vs model — ledger + segmented scorecard (2026-07-07)

Plan: C:\Users\varma\.claude\plans\looks-like-we-have-lovely-puddle.md

## Checklist
- [x] config.py: KALSHI_LEDGER_DIR + kalshi_dir(tour) path helpers
- [x] data/kalshi.py: public API client (markets/candlesticks), snapshot cache,
      T-5/T-30 pre-match quotes, KALSHI_ALIASES; tests (parse + candles)
- [x] eval/kalshi_ledger.py: Kalshi→match join (asym −2..+21d window),
      p_model fill (forecast_log live > OOS backtest), per-tour CSV upsert with
      frozen-field policy; tests (orientation, idempotency, RET/WO, rematch)
- [x] One-time local backfill --backfill-since 2026-04-30; seed aliases from
      unmatched table; ≥95% matched acceptance
- [x] eval/kalshi_report.py: paired d±SE scorecard (segments: top-20, rank bands,
      favorite buckets, surface/tier/round/month, disagreement bands), calibration,
      QA/leak sentinel; report.md + kalshi.json; tests
- [x] tests/test_kalshi_purity.py: kalshi never imported by model code
- [x] pipeline.py hook (_kalshi after _track; report + re-mirror in main)
- [x] refresh.yml: widen persist step to data/kalshi_ledger; raw/kalshi in
      release snapshot DIRS
- [x] Verification: pytest (142 passed), double ledger run byte-identical (md5),
      5 rows hand-recomputed from the API (prices exact, orientation + settlement
      consistent), ruff clean; review below

## Review (2026-07-07)
- **Shipped**: data/kalshi.py (public-API client + snapshot cache),
  eval/kalshi_ledger.py (per-tour CSVs, 955 ATP + 975 WTA events), eval/
  kalshi_report.py (paired d±SE scorecard: report.md + kalshi.json), pipeline
  hook, refresh.yml persist/snapshot widening, 37 new tests incl. import-purity
  guard. Backfill spans 2026-04-30 → today; 973 scored matches.
- **Deviation from plan (price anchor)**: planned "T−5 before occurrence_datetime"
  was UNSOUND — the field mutates to ~determination time on settled markets, and
  the T-30 leak sentinel caught final in-play prices contaminating 160 rows (p95
  |Δ|=0.23). Re-anchored ALL scoring quotes to 08:00 UTC on the result row's date
  (provably pre-match; sentinel now 0 rows > 0.05). Comparison is therefore
  "our forecast vs Kalshi MORNING line", not closing line. lessons.md updated.
- **Deviation (join window)**: −2..+21 → −8..+21 (draw-time placeholder dates).
- **Match rates**: ATP 890/955 (13 unmatched, 32 cancelled=scalar fair-price
  settlements); WTA 542/975 — 314 quali + 65 slam-quali-as-R128 markets are
  structurally unmatchable (no WTA quali results source); rest self-heals.
- **Deviation (verification)**: full `pipeline --tour all --backtest` not run
  locally (hook exercised standalone end-to-end instead; soft-fail wrapped).
  First CI daily run is the live proof — check tomorrow's run + committed diff.
- **First scorecard** (n=973, morning line): pooled d_ll −0.011±0.007; ATP at
  parity (−0.001±0.010), WTA behind (−0.021±0.009); parity among top-10 pairs
  and 0.6–0.9 favorites; weakest: coin-flips (0.5–0.6), rank-11–20 pairs, grass/
  June, and big disagreements (model right 71/203 when |Δp|≥0.10).

## Web surfacing (2026-07-07, follow-up)
- New page web/app/scorecard/ ("Vs the Exchange", nav "Vs Kalshi" in the Model
  group) reading the mirrored kalshi.json. Signature viz: an SVG forest plot of
  paired d_ll ± 95% CI per segment (grouped: provenance, rank, favourite band,
  surface, tier, round, month, agreement), colored by significance
  (win-green ahead / loss-red behind / faint even). Headline verdict chip,
  StatCards, coverage table, morning-line caveat. Reused the site's dark Linear
  design system + bits (PageHead/StatCard/Reveal), NOT the artifact's own look.
- Verified: next build (page in static export), 81/81 vitest, tsc clean, page
  0 lint warnings, tour toggle swaps data (ATP parity / WTA behind), no NaN,
  no page overflow. kalshi.json rides the existing _mirror path in CI.

---

# Task: Autoresearch round R2 (2026-07-06 night, /research-round 8h)

Branch research/2026-07-06 (fast-forwarded to base cf241f8); ledger R2-*;
full write-up tasks/tuning-results-2026-07-06-autoresearch-r2.md.

## Experiments
- [x] Round-zero ideation fan-out (3 read-only scouts, 18 proposals → 8 backlog
      survivors, 9 discards with reasons)
- [x] R2-001 fp3 WTA widened-layoff sweep: **REJECT** (flag-off region flat;
      360 was not a ceiling artifact)
- [x] R2-002 eloSx overall−surface gap column: **REJECT both tours** (capacity
      cost without signal; reverted 1f06d9b)
- [x] R2-003 sconf surface-sample gate: **REJECT** (tune-era-only signal, every
      2021+ year negative; reverted d328688; ATP arm skipped)
- [x] R2-004 mty training-window floor 2000/2005: **REJECT** (truncation overpays
      for drift; driver-only)
- [x] R2-005 tierw tier_k^α sample weighting: **REJECT** (uniformly hurts LL while
      helping acc — miscalibration; driver-only)
- [x] R2-006 pooled cross-tour combiner + is_wta: **REJECT** (contamination at
      ±10–32 SE per-year; A5-full shape; driver-only)

## Review
- **Stop condition 2 (plateau)**: five consecutive Tier-2 rejects; round ran
  22:10–23:24 EDT (1h14m of the 8h budget). Nothing adopted; incumbent unchanged
  since fec0fb1 — no production rebuild required.
- Useful residue: quantified ~0.0003 LL capacity toll for stateless feature
  columns (new lessons.md entry); five families added to ideas.md do-not-retry;
  R2-004's Tier-0 probe re-proved bit-reproducibility of frame+bagged-walk.
- OPEN for a future round: h2hr, seedf (verify seeds reach the prediction feed
  first), retd; wta24 remains BLOCKED (supervised).
- Branch left for user review; not pushed.

---

# Task: Harness improvements from R1's observed failures (2026-07-06 evening)

Plan: C:\Users\varma\.claude\plans\fizzy-frolicking-starfish.md (v2)

## Checklist
- [x] tune.py: per-year tripwire in --validate (`_per_year_line` + last_years
      capture in evaluate_vec, all four groups)
- [x] tune.py: TPE anchor fallback to _xgb() defaults for override-free tours
      (reg_alpha/gamma floor-clamped into the log space)
- [x] tune.py: feat layoff_days range 365→730 (WTA optimum sat at ceiling)
- [x] tests/test_tune_validate.py: pinned-value tests for _per_year_line
- [x] ledger.tsv: clock column (HH:MM-HH:MM), R1 rows backfilled from commit times
- [x] PROGRAM.md: measure-don't-estimate clock rule, measured R1 tier costs,
      round-zero ideation stage, PYTHONIOENCODING, parallelism verdict
- [x] SKILL.md: date at round start + round-zero reference
- [x] ideas.md: 3c resolved; new OPEN fp3 (widened layoff space)
- [x] verify: 105 pytest + ruff green; anchor check trial 0 = 0.56383 vs baseline
      0.56406 (enqueued _xgb defaults, floors ≈ off — was a random draw before);
      per-year line live on the real _pa5 study ("val-yrs: 3/7 pos, worst 2022
      -0.00156 (t=-2.7)" — flags the R1-006 overfit at Tier-1); contention
      measured atp 332s / wta 181s solo vs 417s concurrent (1.26× ≤ 1.3 threshold)

## Review
- **All five R1 lessons are now mechanical**: the clock is stamped per ledger row
  and read (never estimated) at stop checks; the per-year tripwire prints at
  Tier-1 --validate (would have saved R1-003-atp's arbiter run); override-free
  tours get a real TPE warm start; the layoff bound is unstuck (fp3 queued);
  round-zero ideation fan-out attacks the actual bottleneck (ideas, not compute).
- **Parallelism verdict**: tour-pairs permitted at Tier 1 with measured honesty —
  19% wall-clock saving, not 2× (XGB already saturates cores); Tier-2 sequential
  by design (adoption changes the incumbent).
- **Measured tier costs** replace docstring folklore in PROGRAM.md (feat ~1 min,
  xgb ~30 s per trial; Tier-2 ~7–8 min per tour — 6× cheaper than budgeted in R1).
- One shell mishap during verification (a backgrounded && chain corrupted the
  first contention run) was caught before producing numbers, killed, and re-run
  as a script; orphan check confirmed a clean rerun.
- Push and branch merge left to the user.

---

# Task: Autoresearch round R1 (2026-07-06, /research-round 8h)

Branch research/2026-07-06 (base 5180300); ledger tasks/research/ledger.tsv R1-*;
full write-up tasks/tuning-results-2026-07-06-autoresearch.md.

## Experiments
- [x] R1-001 ATP feat sweep (_fp1, 20 trials): PASS-comp 5/5, coherent cluster
- [x] R1-002 WTA feat sweep (_fp1, 20 trials): PASS-comp, one val-positive config
- [x] R1-003-atp bagged arbiter: **DECLINED** — formal PASS, zero val carry
      (d_val −0.00006, val years 3/7, 2024 t=−2.5) — 4th ATP tune-overfit instance
- [x] R1-003-wta bagged arbiter: **ADOPTED (fec0fb1)** — d_tune +0.00084±0.00027,
      d_val +0.00085±0.00038, 13/17 years positive; WTA Brier 0.2018→0.2015,
      acc 0.6829→0.6836; FEAT_PARAM_OVERRIDES[wta] + form_days 90→65
- [x] R1-004 WTA xgb re-sweep post-A5+fp1 (_pa5): REJECT — incumbent unbeaten,
      optimum robust across two feature-distribution shifts
- [x] R1-005 WTA feat re-sweep at new incumbent (_fp2, self-gen): REJECT — 0/5,
      fp1 is a local optimum
- [x] R1-006 ATP xgb re-sweep post-A5 (_pa5, self-gen): REJECT — 4th instance of
      the ATP tune-overfit shape, now regime-independent (all top-5 val-negative)
- [x] Round ended on stop condition 3 (backlog exhausted + 2 consecutive self-gen
      rejections), ~2h elapsed of 8h — by the clock this time
- [x] End-of-round: production rebuild (--tour all --backtest) verified — WTA
      deployed-window (2016–26) LL 0.5946→0.5937 / Brier 0.2045, ATP unchanged
      (0.6832 acc / 0.2001 Brier, folds bit-match the arbiter base arm); results
      doc, lessons.md (cache-not-param-keyed), ledger committed per experiment

## Review
- **Adopted**: WTA FeatureParams — first-ever entries in FEAT_PARAM_OVERRIDES
  (fatigue 33d, layoff ~off, peak age 24, winrate window 23, form 65d). Honest
  val-equals-tune gain, healthy per-year profile.
- **Declined/rejected honestly**: ATP FeatureParams (tune-overfit caught by the new
  per-year table on its first live use), WTA xgb re-sweep, WTA feat re-re-sweep.
- **Harness verdict**: loop ran unattended within invariants — ledgered
  experiments, per-experiment commits, no eval/ or gate edits, no downloads.
  Per-year tripwire and the invalidate-stale-feature-cache lesson were the round's
  methodological yields. One self-correction: a premature wall-clock stop after
  R1-005 was retracted (elapsed time had been estimated, not measured — 1.5h real
  vs 7h assumed); the round resumed with the remaining budget.
- Push and branch merge left to the user.

---

# Task: Autoresearch harness — codified overnight research loop (2026-07-06)

Plan: C:\Users\varma\.claude\plans\fizzy-frolicking-starfish.md
Adapt karpathy/autoresearch to this repo: standing agent program + append-only
experiment ledger + seeded ideas backlog + /research-round skill, wrapping the
existing three-stage gate (component sweep → validation window → full arbiter).

## Checklist
- [x] tasks/research/PROGRAM.md — standing program (invariants, tiers with budgets,
      gate parsing formats, git protocol, stop conditions, consolidation)
- [x] tasks/research/ledger.tsv — append-only ledger, seeded R0-000 baseline row
      (ATP 0.6958/0.5700/0.1947, WTA 0.6829/0.5878/0.2018 @ 5c4d012)
- [x] tasks/research/ideas.md — backlog: fp1 FeatureParams sweep, pa5 WTA xgb
      re-sweep post-A5; wta24 BLOCKED (no-download); do-not-retry table; stale
      mcw-range idea recorded as superseded (range already 1–400, mcw=70 adopted)
- [x] .claude/skills/research-round/SKILL.md — thin launcher (args 8h/N/smoke,
      preconditions, branch, resume-from-ledger note)
- [x] ab_data.py _verdict(): per-year paired-d table + N/M-positive summary
      (encodes the lessons.md instability tripwire into every Tier-2 run)
- [x] tests/test_ab_data.py — exact pinned per-year values + GATE line format
- [x] verify: full suite + ruff green (103 passed)
- [x] verify: A5 ground-truth replay through _align+_verdict reproduces the
      documented adoption exactly (d_tune +0.00587±0.00089, d_val +0.00756±0.00100,
      17/17 positive, max |d| 0.01140 — a clean textbook per-year signature)
- [x] verify: smoke experiment — real 30-trial elo sweep (_smoke tag), gate
      parsed, ledger row R0-001 appended, honest REJECT (best = incumbent anchor)

## Review

- **What shipped**: the autoresearch loop (karpathy-style edit→run→gate→log→revert)
  codified over the existing three-stage protocol. PROGRAM.md is the program,
  ledger.tsv the append-only record, ideas.md the backlog, /research-round the
  launcher. One code change: _verdict() now prints the per-year paired-d table +
  N/M-positive summary, so the lessons.md instability tripwire is printed by the
  tool instead of recomputed ad hoc.
- **Deviations from plan**: smoke was executed directly (skill registered mid-
  session, invoked steps manually) and recorded as R0-001 on master rather than a
  throwaway research branch — real rounds (R1+) use research/YYYY-MM-DD branches
  per PROGRAM.md. The queued "WTA mcw range extension" idea was found stale
  (tune.py already sweeps 1–400; mcw=70 adopted) and was replaced by pa5 (WTA xgb
  re-sweep under post-A5 feature values).
- **Verification**: 103 pytest + ruff green; A5 pickle replay bit-matches the
  documented adoption; smoke sweep produced the expected honest REJECT.
- **Next**: `/research-round 8h` for a full overnight round (fp1 → pa5 first);
  `/loop /research-round 8h` for resilience. Push left to the user.

---

# Task: Data-gap round — challenger ingestion + WTA backfill + altitude (2026-07-05)

Plan: C:\Users\varma\.claude\plans\give-me-a-clear-rosy-raccoon.md
Headline: stats.tennismylife.org backfilled {year}_challenger.csv to 1978 and hosts
atp_quali/{year}_atp_quali.csv from 2007 (verified per-year, full serve stats) —
A5 is unblocked. All adoptions via the full walk-forward arbiter (paired d±SE,
tune 2010–19 / val 2020+), scored on the IDENTICAL main-draw eval set.

## Phase A — ATP challenger + qualifying ingestion (A5)
- [x] config: quali_file (+quali_first_year 2007) + ongoing_challenger_file,
      lower_dir(), LOWER_TIER_FIRST_YEAR=2005, TIER_NAMES "Q"→challenger,
      ROUND_ORDER Q1–Q3 (negative = pre-main-draw), stale comment fixed
- [x] download.py: download_lower() + --kind lower + download_all wiring (gated);
      archive bootstrapped: 43 files 2005–2026 (quali starts 2007 upstream)
- [x] results.py: load-time gate — _read_lower(), draw_level marker, __src=4,
      quali rows tourney_level→"Q"
- [x] features.py: draw_level carried through _assemble
- [x] tests: 4 new lower-ingestion tests; suite 96 passed; ruff clean
- [x] sanity: main rows bit-identical with flag on (152,952), +129,968 lower rows
      (100.5k chall + 29.4k qual), stats coverage 79.9%, 2019 upstream dip (3,099)
      + 2020 COVID (2,180) noted, 1,904/5,049 lower players overlap tour population
- [x] A/B arbiter mode=full: REJECT — d_tune +0.00869±0.00087 (10 SE, acc
      0.698→0.708!) but d_val −0.00107±0.00101; per-year d swings ±0.03
      (2024 −0.035 t=−15) ⇒ combiner training/calibration destabilized by
      challenger-dominated row mix, not a rating-priors failure
- [x] A/B arbiter mode=ratings-only: **PASS → ADOPTED** — d_tune +0.00587±0.00089,
      d_val +0.00756±0.00100 (7.6 SE, val > tune), full acc 0.6900→0.6958, Brier
      0.1975→0.1947 (crosses the 0.196 bookmaker anchor); 17/17 years positive
- [x] adoption: INCLUDE_CHALLENGERS=True; INCLUDE_WTA_125=False decoupled;
      pipeline main_rows() combiner filter; tune.py scoring masks main-only;
      regime-keyed feature cache; tests 98 passed + ruff clean
- [x] production rebuild (--tour all --backtest) verified complete 2026-07-06
      02:21 UTC: 2016-26 window ATP acc 0.6757→0.6832 / Brier 0.2034→0.2001;
      42-feature schema clean; health --strict green (ATP season stats 97.6%)
- [x] lessons.md: data-experiments-are-two-experiments lesson
- [ ] README metrics refresh (single pass after the altitude verdict)

## Phase B — WTA stats backfill
- [x] probe: API match detail starts 2016 — 2010–2015 CONFIRMED unreachable
      (tournaments enumerate but matches arrays empty; negative recorded)
- [x] scraper hardening: 404 fast-path; per-event hard-fail tolerance with
      majority-outage raise (+2 tests)
- [x] _enrich_from_local: scraped rows inherit rank/age/ht/hand from the frozen
      historical archive too (backfill years have no fresh overlay) (+1 test)
- [x] backfill 2016 + 2023: 2016 coverage 73.4%→94.3% (+387 recovered matches);
      2023 91.5%→91.8% (API lacks RG/USO stats); production rebuild verified
      WTA LL 0.5966→0.5946 on the 2016-26 window
- [ ] optional follow-up: 2024 top-up (78.2% merged), 2017–2022 marginal

## Phase C — altitude feature (gated experiment)
- [x] static venue→altitude table: data/altitude.py builder + committed
      venue_altitude.csv (331 venues, 0 unresolved; Quito 2854/Bogotá 2582/
      Gstaad 1055 verified); geo.city_key() extracted for shared resolution
- [x] altitude_km symmetric feature + predict.py mirror (event= path) + tests
      (key-set parity tripwire green; venue lookup + sponsor-prefix tests);
      101 passed, ruff clean
- [x] A/B arbiter both tours: **REJECT** — ATP +0.00005 (noise), WTA d_tune
      −0.00005 / d_val −0.00017±0.00012; wiring reverted with tombstone in
      SYMMETRIC; table/module/tests retained; schema re-verified == production
      predictor (42 features)
- [x] README metrics refresh (final numbers, five-source data section,
      data-round doc link, 182-test count)

## Review (round complete 2026-07-06)

- **Adopted**: A5 challenger+quali ingestion, ratings-only form — the largest
  gate-passing result in project history (d_val +0.00756±0.00100, 17/17 years
  positive). Full 2010–26 walk: ATP combiner 0.690→0.6958 acc, 0.1975→0.1947
  Brier — now clears the bookmaker literature anchor on both axes. Component
  effect even larger: ATP Elo-blend Brier 0.2062→0.2006.
- **Data refresh**: WTA 2016 stats 73.4%→94.3% (+387 recovered matches) + 2023
  top-up; 2010–2015 confirmed unreachable via the WTA API (negative recorded).
- **Rejected honestly**: A5 full variant (combiner-training contamination,
  ±0.03/yr instability); altitude feature (noise ATP, negative WTA) — both fully
  documented in tasks/tuning-results-2026-07-05-data-round.md.
- **Deviations from plan**: the plan's single Phase-A A/B became two (full +
  ratings-only) after the per-year instability diagnosis — the split IS the
  result (new lesson in lessons.md). Production pipeline gained the main_rows
  combiner filter, which the plan hadn't anticipated.
- **Verification**: 101 pytest + ruff green; production rebuild artifacts +
  schema verified; data.health --strict green; deployed-window metrics improved
  (ATP acc 0.6757→0.6832 on 2016–26).
- **Follow-ups parked**: WTA 2024 stats top-up (78.2%); WTA lower-tier remains
  gate-untestable; commit/push left to the user.

---

# Task: Autoresearch round — maximize model performance (2026-07-02 evening)

Goal: close the gap to the bookmaker (ATP 0.1983 vs 0.196 Brier; WTA 0.2023 vs 0.196).
Protocol per candidate: implement opt-in (incumbent-default, bit-identical), evaluate on
the full 2010–2026 walk-forward with paired d±SE split into tune (2010–19) / val (2020+)
windows, gate d_tune > 0 AND d_val > −1·SE, adopt plateau centers, document every
negative. Data frozen (no downloads); feature caches of 2026-07-02 19:35/19:45.

## Wave 1 — combiner mechanics (cheap paired A/Bs, both tours)
- [x] W1-impl: train.py opt-in knobs (n_bag/BaggedClassifier, weight_halflife,
      cal="stacked"; monotone via xgb_overrides) — bit-identical at defaults, 79→80 tests
- [x] W1-base: baseline OOS pickles reproduce last round exactly (ATP 0.57845, WTA 0.58889)
- [x] W1a seed-bagging: **bag5 PASS both tours** (ATP d_tune +0.00174/d_val +0.00042;
      WTA +0.00093/+0.00074; full LL ATP →0.57721, WTA →0.58803)
- [x] W1b monotone constraints: REJECTED (val regression both tours)
- [x] W1c stacked calibration: REJECTED (val −0.004/−0.009 — hard no)
- [x] W1d recency weighting: WTA REJECTED; ATP rec10/rec20 formal pass w/ flat val —
      deciding under bag5 (combo runs in flight)
- [x] W1-combine: **bag5 ADOPTED** (config.N_BAG=5, production defaults; bag10
      saturated both tours, recency rejected both tours incl. under bagging)
- SKIP cal2 (two-season Platt): ty−2 rows are in-sample for the fold model → biased
  calibration, and the honest variant costs a training season; pooled-OOS already lost.

## Wave 2 — Elo structure (elo-group sweeps ~5-10s/trial)
- [x] W2a P3 adaptive surface blend: REJECTED both tours BY THE SEARCHES — 400
      trials each, the enqueued incumbent (blend_n50=0) unbeaten; xsurf transfer
      already informs debutant surface ratings
- [x] W2b P2 home advantage: **ADOPTED both tours on the review-fixed geo** (ATP
      d_val +0.00134 (3.6 SE); WTA +0.00034, honest-sized after the Fed Cup fix).
      Adversarial review caught + fixed the Fed Cup host mislabeling that had
      inflated WTA 5×; candidates re-measured clean
- [x] W2c Elo-level home bonus: REJECTED both tours by the `_home` searches
      (home_adv=0 anchor unbeaten in 400 trials each); Elo geometry is a
      triple-confirmed plateau (xsurf → _ablend → _home identical optima)

## Wave 3 — point model
- [x] W3a-impl E3 event-speed serve baselines (review-hardened: off-free svpt-
      weighted residuals, state-mirrored inference, exact-value tests)
- [x] W3a sweeps: WTA REJECTED (noise, event≈off); ATP component gate 5/5 PASS →
      **arbiter REJECTED** (combiner d_val −0.00075 after retraining on shifted
      features — fourth ATP component-pass/arbiter-veto). E3 closed
- [x] W3b probes vs candidate: LR blend (both tours), beta calibration
      (year-unstable acc jitter), base-margin boosting, top-5 rejected configs
      under bagging (both tours) — ALL REJECTED with documented gates

## Wave 4 — consolidation
- [x] Combiner re-sweep check: top-5 study configs re-gated under bag5+home — all
      declined (ATP repeats tune-overfit even bagged; WTA val-only noise)
- [x] A5 challengers: SKIPPED — no source has challenger matches for 2010–19 (TML
      starts 2018; mirrors carry no qual_chall) ⇒ adoption gate powerless; documented
- [x] Final walk-forward table + round summary in
      tasks/tuning-results-2026-07-02-autoresearch.md; lessons.md updated (3 new);
      adopted set committed (9db1f8d) — push left to the user; production verified
      end-to-end (bagged predictor fit/pickle/reload, venue-threaded predictions)

---

# Task: Real-time updates + Linear-style UI overhaul + resume polish

Plan: C:\Users\varma\.claude\plans\can-you-check-if-purrfect-robin.md

## Checklist

### Part 1 — UI overhaul
- [x] Phase 0: globals.css token rewrite (+aliases), Inter/Geist Mono fonts, template.tsx page transition, MotionConfig, footer w/ GitHub link
- [x] Phase 1: lib/motion.ts (variants + useCountUp), bits.tsx restyle (skeleton Loading, animated ProbBar/Spark/Radar, AnimatedNumber/StatCard/Skeleton/GitHubIcon), ui.ts heat() hex ramp
- [x] Phase 2: Nav redesign (grouped dropdowns, layoutId pill, tour thumb, GitHub icon, mobile chips)
- [x] Phase 3 pages: all 12 migrated (home, method, trends, upcoming, simulator, rankings, accuracy, track, player, predict, style, strength)
- [x] Phase 4: alias tokens + .navlink deleted; grep-verified zero stale refs (lime/cyan/gold/coral/ink/anton/hanken)

### Part 2 — Real-time
- [x] web/lib/live.ts (nameKey, fetchLiveMatches, matchContext, winProb)
- [x] web/components/LiveTicker.tsx + mount on home (verified with stubbed ESPN fixture: 2 cards, qualifying/completed excluded, Elo odds join works; real CORS confirmed in-browser)
- [x] refresh.yml hourly cron (17 0-5,7-23) + cadence copy fixes

### Part 3 — Freshness pill
- [x] web/components/Freshness.tsx + mount in Nav (verified: "UPDATED 2D AGO" with local data)

### Part 4 — SEO
- [x] web/lib/seo.ts + 11 route layout.tsx files
- [x] root layout metadataBase/OG/twitter/viewport
- [x] web/app/icon.svg + web/public/og.png (PIL-generated 1200×630)

### Part 5 — Tests + CI
- [x] tests: test_elo.py, test_markov.py, test_names_merge.py, test_live_parse.py (25 passed incl. pre-existing test_track)
- [x] .github/workflows/test.yml

### Part 6 — README
- [x] badges + screenshots (docs/home|rankings|style.png via Playwright) + hourly cadence copy + live ticker mention + twelve-views section

### Verification
- [x] `npm run build` green; basePath build green (og:image = …/tennis-elo/og.png, title template works)
- [x] All 12 routes HTTP 200; browser sweep: correct titles, zero console errors/warnings, no Next error overlays
- [x] LiveTicker: real-browser CORS OK; stubbed-fixture render test (2 cards, qualifying/completed excluded, Elo odds join, WTA/ATP switch); hidden-tab polling pause by design, first fetch forced
- [x] Mobile 375px: chip nav shows, desktop nav hidden, no horizontal overflow
- [x] `pytest tennis_model/tests -q` → 25 passed (run directly, not just via agent)

## Review

- **Real-time**: browser polls ESPN every 60s (CORS confirmed `*`); quick-refresh cron 3h → hourly at :17; freshness pill reads meta.json `lastUpdated` (already existed — no pipeline change).
- **UI overhaul**: full Linear-style token system (near-black neutrals + single indigo accent + desaturated semantic/surface colors), Inter + Geist Mono, entrance template, layoutId nav pill + tour thumb, glass dropdown nav (12 links → 4 groups), skeleton loading, count-ups, Spark draw-in, Radar morph, scatter pop-in, animated bars everywhere. Alias-token strategy kept every step deployable; aliases deleted at the end.
- **Known trade-offs**: heat ramp is monochrome indigo (low probabilities read dim by design); page transitions are entrance-only (App Router exit anims need unsupported hacks); GH Pages CDN caches JSON ~10 min; Actions cron drifts 5–30 min.
- **Deploy-on-push added**: commit `0341407` — refresh.yml now also triggers on push to master (quick mode). Same index-only staging trick; working copy keeps the model-session's in-flight steps. Bot forecast-log pushes can't re-trigger (GITHUB_TOKEN).
- **Shipped**: commit `21265bc` pushed (scoped to this session's 47 files; refresh.yml staged index-only with just the cron change — the model-session's in-flight src/health.py/wta_stats.py changes remain uncommitted). test.yml run green; dispatched quick refresh deployed; live site verified (titles, og:image with basePath, GitHub link, og.png 200).

---

# Task: Model & data quality improvements (separate session)

Plan: C:\Users\varma\.claude\plans\while-the-other-plan-luminous-twilight.md
Scope: tennis_model/ + refresh.yml only (UI untouched — other session owns web/).
Full metrics progression: tasks/baseline-2026-07-01.md

## Checklist

### Track A — Data pipeline
- [x] A0: baseline has_stats % + walk-forward metrics; snapshot staged (CI creates the release)
- [x] A1: ATP stats migration to stats.tennismylife.org (ATP 2026: 8.7%→93% stats; 99.98% overlap agreement; +791 matches rescued by the year-in-dedup-key fix)
- [x] A2: resilience — strict validated atomic downloads, data/health.py sentinel, weekly release snapshots, cache→release→upstream bootstrap
- [x] A3: WTA serve-stats scraper (first-party api.wtatennis.com; real match dates; 125s excluded behind INCLUDE_CHALLENGERS; RET-enrichment score-guarded; 429-aware backoff; loud failure on truncation)
- [x] A4: odds automation (per-tour tennis-data.co.uk 2001/2007→2026 archives; market.json scorecard in the daily run)
- [ ] A5 (deferred, next session): Challenger/125 ingestion experiment

### Track B — Model
- [x] B1+B2: EloParams/ServeReturnParams refactor (bit-identical gate passed both tours). RET/WO: walkover-skip measured WORSE both tours → kept updating; RET down-weight left to tuner (≈1.0, irrelevant)
- [x] B3: eval/tune.py (Optuna, tune 2010-19 / validate 2020+); per-tour constants adopted in config (ELO_PARAM_OVERRIDES, SR_PARAM_OVERRIDES, TIER_ANCHORS)
- [x] B4+B5: 8 new features (layoff pair, form90, winrate10, surface H2H + volume gate, entry_q, peak-age) with predict.py parity
- [x] B6+B7: pooled-OOS + isotonic calibration measured WORSE → per-fold Platt kept (flags remain); BO5_SCALE=1.28 adopted for ATP (validated)
- [ ] B8 (deferred, next session): adaptive surface blend, XGB hyperparam sweep, home advantage

## Review

- **Headline (walk-forward 2010–2026)**: ATP combiner Brier 0.2022→0.1984, acc 0.678→0.686; WTA 0.2065→0.2033, acc 0.670→0.678. Bookmaker anchor 0.196.
- **Component gains (tune window; validation gains even larger)**: ATP Elo LL −0.010 / point model LL −0.020; WTA Elo LL −0.010 / point model LL −0.030. Big finds: serve/return form halflife 540→200 days; surface serve deviations ≈ noise (huge shrinkage toward global skill); Bo5 rating-diff scale 1.28 (ATP); layoff K-boost.
- **Data**: ATP serve stats had been frozen since Jan 17 2026 (TML GitHub died silently); WTA since May 2024. Both restored (ATP 93%, WTA ~90% for 2024–26) with daily refresh + a red-build sentinel so it can't happen silently again.
- **Negative results kept honest**: walkover-skip, pooled-OOS calibration, isotonic, global-only surface serve — all tried, measured, rejected.
- Tuning studies in tennis_model/data/output/tuning/*.db (resumable; `python -m tennis_model.eval.tune`).

---

# Task: Post-landing hardening + B8/A5 (follow-up session)

Plan: C:\Users\varma\.claude\plans\anything-else-we-can-transient-gem.md

## Checklist

### Fixes found by the post-landing deep review (commit 61c696e)
- [x] compare.py pnl TypeError — market.json was silently never written (reproduced live)
- [x] results.py same-day dedup dropped ~181 real RR/finals rematches — round joins the key
- [x] predict.py age_diff/ht_diff inference-parity break (one-missing-side → ±known value)
- [x] pipeline.py quick-mode schema guard (stale cached predictor → full rebuild, not a crash)
- [x] health.py Nov 21+ offseason relax + empty-frame NaT guard
- [x] wta_stats.py atomic write_year + _paged 50-page runaway cap
- [x] download.py strict_fatal() extracted + clamp regression test

### Harness (commit d45eeaa)
- [x] tune.py group=xgb (full walk-forward objective, match-paired trials)
- [x] --validate re-scores on fixed row sets and prints paired d±SE + gate verdict
- [x] point group scores on a FIXED reference serve-sample mask (selection artifact fixed)
- [x] surface_serve_shrinkage range → 10000 (WTA optimum sat at the old 3000 bound)
- [x] explicit XGB random_state=0; xgb_overrides threading; fallback shim suggest_int

### Reliability (commit b80be18)
- [x] data/names.py single name_key + identity-assertion lock + cross-language fixture
- [x] contract tests: _assemble anti-symmetry, oriented-xy flip, scores, calibrators,
      fit-fold determinism, predict-parity key set (suite 25 → 64)
- [x] ruff clean (BLE001 enforced via reasoned noqas) + CI lint step; requirements pinned

### Frontend (commit f511e2d)
- [x] eslint flat config (0 errors / 9 deliberate warnings); vitest 52 tests green
- [x] a11y: ticker list semantics + non-color cues; mobile freshness pill; nav labels
- [x] useData error state + rankings fallback; web CI job (lint+test+build)

### B8 — combiner + point re-sweeps (done; see tasks/tuning-results-2026-07-02.md)
- [x] xgb sweeps (400 trials/tour) + point re-sweeps _xwide (extended range)
- [x] paired-SE gates: WTA combiner ADOPTED (acc 0.679→0.681, Brier 0.2032→0.2027);
      ATP combiner rejected (tune-overfit); WTA point re-sweep = noise (plateau
      confirmed, old 3000 bound not binding); ATP point passed the component gate
      but FAILED the full-pipeline arbiter → reverted, incumbents stand
- [x] full walk-forward table under pinned stack; ATP 0.688/0.5788/0.1984 (0.002 acc
      from the bookmaker anchor — dedup fix contributed the acc gain)
- [x] tasks/tuning-results-2026-07-02.md
- [ ] feature-constant sweeps (FeatureParams), adaptive surface blend, home advantage
- [ ] A5 challenger experiment (INCLUDE_CHALLENGERS)
- [ ] WTA combiner min_child_weight range extension (sat at the 50 bound)

### Blocked on user
- [x] push the 4 local commits — resolved: verified local == origin/master on 2026-07-02

---

# Task: Core round P0/P1/E1/E2 + market stacker + UI track (2026-07-02)

Plan: C:\Users\varma\.claude\plans\did-you-improve-the-composed-manatee.md

## Checklist

### Model track
- [x] P0: **ADOPTED** — WTA combiner re-tuned (5/5 gate PASS; arbiter acc
      0.6811→0.6821, Brier 0.2027→0.2024, d_val +0.00100±0.00036); new
      XGB_PARAM_OVERRIDES["wta"] in config (lr .03, depth 7, mcw 70, alpha 5)
- [x] P1 code: FeatureParams refactor (config constants, dataclass, feat_params_for,
      form_days → EloParams, predict.py parity fix, contract tests); bit-identical
      gate PASSED both tours (WTA dtype-metadata-only delta from pre-pin cache)
- [x] P1 sweeps: REJECTED both tours (ATP 5/5 tune-overfit; WTA 5/5 val-negative,
      2 formal passers declined on direction). Refactor + feat group stand
- [x] E1: REJECTED (block AND workload-pair subset, paired A/B both tours: ATP val
      regression / WTA tune regression) — code fully reverted, tombstone comment in
      ANTISYM, bit-identical gate re-passed. Honest negative recorded in results doc
- [x] E2 BOTH TOURS **ADOPTED** — cross-surface transfer Elo:
      WTA xsurf=0.17 (blend 0.62, k 320/1.5/0.37, anchors 1.22/0.81; arbiter acc
      0.6822→0.6841, Brier 0.2024→0.2023); ATP xsurf=0.27 (blend 0.63, k 145/5/0.21,
      mov halved, anchors 0.91/0.89, bo5 1.28 re-confirmed; arbiter acc
      0.6878→0.6883, Brier 0.1984→0.1983)
- [x] P1 feat ATP: REJECTED (5/5 tune-overfit — third ATP instance of the pattern)
- [x] S1: DONE — ATP stack BEATS the closing market on validation (Brier 0.1996 vs
      0.2016; a_model 0.33); WTA between inputs (0.2004). Paper ROI positive but
      uncaveated — follow-up: audit the 629 ATP stack-disagreement bets for
      odds-join/RET artifacts before trusting +19% flat ROI
- [x] results doc tasks/tuning-results-2026-07-02-core-round.md (SKIP rationale written;
      gate numbers pending)
- suite 71 passed; ruff clean

### UI track (DONE — verified independently: vitest 75/75, lint 0 errors, build green)
- [x] U2: web/components/Dropdown.tsx primitive (~290 lines: listbox ARIA, outside-click,
      Escape→refocus, arrows/Home/End/Enter, 600ms typeahead, searchable variant,
      compact/align props) + 18 vitest tests (pure logic + SSR ARIA contract)
- [x] U2: Nav dropdowns outside-click/Escape/roving focus; strength add-player keyboard
      nav wired in place (add-to-set semantics ≠ primitive's select-one)
- [x] U2: predict/style Pickers + player-page datalist → searchable Dropdown w/ rank
      sublabels
- [x] U1: rankings age filter (rankRows/passesAgeFilter in lib/ui.ts, null-age excluded,
      filter-before-slice) + 7 tests; preview-verified (U23 → 33 rows, all <23)
- [x] U3: ALL layout-property animations → compositor (ProbBar/LiveTicker/home/simulator/
      accuracy/track bars → scaleX; radar vertices → translate; live-dot → ::after
      transform ring; will-change hints; template 0.22s); preview-inspected matrices
- [x] verify: mobile 375px no overflow (panels in-viewport), zero console errors

### Deferred (next candidates)
- [ ] P2 home advantage (ioc backfill + ~300-entry tourney→country map — data verified
      feasible: pair coverage 99.5%+ after backfill)
- [ ] P3 adaptive per-player surface blend (blend_n50 shrinkage param)
- [ ] E3 event-speed serve baseline (per-tourney_id shrunk priors)
- [ ] A5/P4 challenger ingestion (needs load-time gate in results.py first — flag currently
      gates downloads only)
- [ ] ATP combiner re-sweep ONLY if E1/P1 adoption changes the ATP feature frame

## 2026-07-02 — live official rankings + dynamic age filter (rankings page)

- [x] scraper: tennis_model/data/rankings.py — live-tennis.eu u868 table, stdlib HTMLParser,
      browser UA (403 otherwise), fail-closed validation (>=100 rows, first rank 1),
      keep-last-good rankings.json in live_dir; ø/đ/ł Latin fold + additive ALIASES
      (players.json carries duplicate spellings of the same human — both get the rank)
- [x] wiring: pipeline quick + --download paths, download.py all/live kinds (best-effort,
      never strict-fatal)
- [x] export: liveRank/liveRankDelta merged into players.json via name_key + sorted-token
      fallback (Wang Xinyu <-> Xinyu Wang); "matched N/200" log line = drift tripwire
      (currently ATP 189/200, WTA 186/200; all misses verified retired/unranked)
- [x] web: rankings page "Live rank" column (hidden <sm) + green/red movement badge vs last
      official release + live-tennis.eu attribution footnote
- [x] web: age filter now All/Under/Over dropdown + editable number (15-45 clamp, blur
      snap-back, empty input = no filter); parseAgeFilter/passesAgeFilter/rankRows in lib/ui
- [x] tests: +8 pytest (parser fixture from real page, keep-last-good, aliases, merge),
      rankings.test.ts rewritten for direction filter (81 vitest total)
- [x] verify: pytest 79 passed; real scrape 1000/tour; quick pipeline end-to-end both tours;
      vitest/lint/build green; headless Playwright on /rankings — 13/13 checks
      (column values, badges, footnote, under/over/empty/clamp filter behaviors, no console
      errors)

### Review
Scraper is best-effort by contract: any failure (Cloudflare challenge, layout drift) keeps
the previous rankings.json from the CI cache — the site degrades to stale ranks, never a
red build. Freshness = hourly quick run. Name-join residuals are individually verified
retired/doubles/unranked players, correctly shown as "—".

---

# Task: Name the tournament on the home "Up next" cards (2026-07-09)

User: the "Up next" prediction cards show only surface + `round · date` (e.g. "SF ·
2026-07-10") — the tournament is missing. The flat grid mixes tournaments, so each card
should name its event.

## Checklist
- [x] web/lib/upcoming.ts: `upcomingCard(m, { showEvent })` — when set, meta becomes
      `event · round · date` (the exact convention the Feed + Track "recent calls" cards
      already use); default unchanged so the /schedule board (event is a section header)
      stays clean. No change to the shared CallCard.
- [x] web/app/page.tsx: home `UpNext` grid passes `{ showEvent: true }`
- [x] web/tests/upcoming.test.ts: +1 case pinning meta with/without showEvent
- [x] Verify: vitest 12/12 (upcoming suite); `npm run lint` 0 errors

## Review
- **Shipped:** the home "Up next" cards now read e.g. "Wimbledon · SF · 2026-07-10". Chose to
  match the established meta convention (Feed/Track already prefix the event) rather than
  restructure the shared `CallCard` header — one canonical format across all four card
  surfaces, zero drift, minimal diff.
- **Why gated, not always-on:** `upcomingCard` feeds both the home grid and /schedule; the
  schedule board groups cards under a per-event `<h2>` header, so prefixing the event there
  would be redundant. The `showEvent` flag keeps that surface untouched.
- **Verification:** the unit test asserts the exact rendered string, and `CallCard` renders
  `{meta}` verbatim via a path already proven in production by the Feed/Track cards — so no
  new render behavior. No launch.json / Playwright in the tree now (unlike the original
  Up-next task), so browser capture was disproportionate for a proven string concat; the meta
  span wraps (no `whitespace-nowrap`) so long sponsor names degrade gracefully, and the real
  marquee data ("Wimbledon") fits the 3-col grid.

# Task: WTA /player + /style rendered blank — NaN in profiles.json (2026-07-09)

Repro (user): the deployed WTA player & style pages "look like the site is not loading".
Root cause: a scoreless WTA recent-match left `"score": NaN` in `profiles.json`. Python's
`json.dump` emits the bare token `NaN` (valid Python-JSON, accepted by `json.load`), but the
browser's strict `JSON.parse` rejects it → `useData`'s `r.json()` throws → `data` stays null →
the page renders a blank body between header and footer. ATP was clean by luck (no scoreless
top-200 recent match). Confirmed in-browser: `fetch('/data/wta/profiles.json').then(r=>r.json())`
threw `Unexpected token 'N' ... "score": NaN`.

## Changes
- [x] `model/export.py`: `_finite()` recursively maps non-finite floats → None; applied at the
      single write seam `_write` so no field/file/builder can ship NaN/Infinity (`build_fixtures`
      had the same latent `"score": r.score`).
- [x] `data/health.py`: `read_outputs` now parses web JSON with `parse_constant=<raise>`, so a
      NaN/Infinity file lands in `corrupt` → existing "present but unparseable" gate message
      (mirrors the browser; the old plain `json.loads` accepted NaN and never caught it).
- [x] `web/app/player/page.tsx` + `web/app/style/page.tsx`: explicit empty state on `!data`/empty
      roster (schedule-style muted message) instead of a blank body.
- [x] tests: new `tests/test_export.py` (3 cases: `_finite` scalars/nesting, `_write` browser-strict
      round-trip); `tests/test_health.py::test_read_outputs_flags_nan_as_corrupt`.

## Review
- **Verified locally** (Playwright on :3001, regenerated web JSON via the real `_finite`):
  WTA /player renders the full Sabalenka dossier (4 panels), WTA /style renders the radar +
  stat lines, the forced-fetch-failure empty state shows the clean message (not blank), ATP
  unaffected. Full suites green: pytest 222 passed, web vitest 95 passed, `npm run lint` +
  `npm run build` exit 0.
- **Not "unavailable" — a serialization bug over good data:** WTA profiles are complete
  (165/200 have style metrics, more than ATP's 152/200), so the fix makes the pages WORK rather
  than labelling them unavailable per the literal request; the empty state is an honest fallback.
- **Deploy:** code fix on `research/2026-07-09`; the live site keeps serving the NaN file until
  master regenerates + redeploys (gated on explicit user go-ahead). `web/public/data` is
  gitignored, so nothing data-side is committed.
- Lesson recorded in `tasks/lessons.md` (Python NaN vs browser JSON.parse; validate shipped JSON
  with a strict parser).

## Cross-session retrospective + pre-deploy integrity gate (2026-07-09)

Analyzed all 35 project work sessions (5 parallel agents over distilled transcript digests) for
recurring failure modes. Top finding: the dominant class is "shipped a data bug that silently
half-worked until the user caught it" — and `data/health.py` already encoded the right invariants
but ran only post-deploy / full-mode, so it never gated a bad deploy.

Changes (verified, then reconciled onto master — see deviation):
- [x] `health.py`: new `--gate` mode + `_gate_blocks()` — pre-deploy integrity gate over produced
      JSON. Blocks only provably-wrong output (impossible odds, `aliveCount>drawSize`, non-pow2 real
      draw, live event naming a champion, missing/corrupt required JSON); feed-thin/quirky signals
      stay advisory. `prev=None`; never writes health.json. Composes with the sibling session's new
      NaN-strict `read_outputs` (a NaN file → corrupt → blocked).
- [x] `refresh.yml`: `cancel-in-progress: true -> false`; `--gate` step before build/deploy on BOTH
      full and quick.
- [x] `results.py` `_parse_dates`: `format="mixed"` — silences the per-run "Could not infer format"
      warning (behaviour identical).
- [x] `test_health.py`: +2 gate tests. Full suite 225 passed, ruff clean.
- [x] `CLAUDE.md`: pre-deploy-gate hard rule. `lessons.md`: +2 entries (gate-before-not-after;
      cancel-in-progress).
- [x] `.claude/settings.json`: read-only + test/lint/build permission allowlist. `~/.claude/settings.json`
      (device-wide): UTF-8 env.

Deviation (important): a concurrent session sharing this working tree auto-stashed my uncommitted
changes ("pre-switch" stash) and merged its own work (NaN-strict JSON, Bad Homburg dedup) to master
mid-task. My first recovery (`git checkout <stash> -- health.py`) silently CLOBBERED the sibling's
committed `parse_constant` change — caught only because the "check first" pass compared master's
committed health.py against the restore. Correct recovery: ff to master, reset all my target files
to master, re-apply ONLY my hunks from context on top. Lesson: after a shared-tree disruption, never
restore whole files from a pre-disruption stash — diff every target against committed master first.

## Market benchmark un-freeze: per-row odds fallback + honest labels (2026-07-09)

Verified audit finding: tennis-data dropped Pinnacle after 2026-01-13; `compare.py`'s
frame-wide "ps" pick + dropna froze market.json's "2020+" sample at mid-January (last PS row:
ATP 2026-01-13, WTA 2026-01-14) while the scorecard showed it beside a May–July Kalshi card.

- [x] `eval/compare.py`: per-row odds coalesce ps→b365→avg (`_coalesce_odds`), per-year book
      census + derived honest label (`sources`), `oosEnd`/`lastMatchedDate`, era-matched
      `recent` block (trailing 90d paired Δ log-loss ± SE, kalshi_report convention).
- [x] `data/health.py` + `config.py`: staleness invariant — matched odds trailing the newest
      scored match by > `HEALTH_MAX_MARKET_LAG_DAYS` (60) flags; ADVISORY, not gate-blocking
      (odds are never a build dependency). market.json now read NaN-strict as optional output.
- [x] `web/app/scorecard/page.tsx`: hero "Vs closing line" + census label; panel "Vs the
      closing line" + era-matched row; §05 caveat. Pre-census payloads degrade gracefully
      (label falls back to "Pinnacle closing odds", era row hidden, no dangling copy).
- [x] Stale attributions: READMEs, `web/lib/seo.ts`, `kalshi_report.py`, `odds.py` comment.
- [x] Tests: fallback survival + census/label + exact era math (`test_compare.py`), advisory
      staleness (`test_health.py`). 229 Python + 97 web tests pass; ruff + eslint clean.
- [x] Real-data check: coalesced sample now ends 2026-06-28 (ATP) / 2026-06-27 (WTA) vs the
      frozen 2026-01-13/14; ATP 2026 census ps 71 / b365 1386 / avg 9 — matches the audit.
      Both payload shapes rendered and screenshotted via Playwright on :3002.
- **Review:** eval/reporting only — no model change, so no walk-forward arbiter. New payload
  fields ship with the next daily FULL retrain; until then the page renders honest fallbacks.
  Work done in an isolated worktree off origin/master (Codex loop held the shared tree).

## WTA FeatureParams parity fix (2026-07-09)

`pipeline.build_tour` built `TennisPredictor` without `fp=` → shipped pickles carried `fp=None`
and WTA inference used default FeatureParams (layoff 120d, peak 26.5) against a combiner trained
on tuned frames (360d, 24.0). ATP unaffected (no overrides).

- [x] `model/predict.py`: constructor derives `feat_params_for(tour)` when `fp` is omitted
      (explicit `fp=` still wins; legacy-pickle `_fp` fallback untouched); `fit_predictor`
      drops the now-redundant explicit arg.
- [x] `pipeline.py`: `_predictor_current(predictor, tour)` also flags FeatureParams drift
      (fp=None pickles, future `FEAT_PARAM_OVERRIDES` changes, cross-tour mixups) → hourly
      quick run self-heals via full rebuild.
- [x] Tests: `test_constructor_derives_tour_params` (exact magnitudes: peak_age_dev_diff −3.0
      tuned vs 2.0 default), `test_fp_survives_pickle_roundtrip`, `test_predictor_feat_param_guard`.
      Full suite 247 passed, ruff clean.
- [x] Proof on the shipped artifact: `data/output/wta/predictor.pkl` → `fp=None`, `_fp` ==
      defaults; new guard flags it stale; fixed constructor derives the tuned params.
- **Review:** parity bug fix, not a model change → no arbiter gate (walk_forward never touches
  the predictor path; this restores what the WTA `_fp1` arbiter adopted 2026-07-06). Built in a
  worktree off origin/master (Codex loop held the shared tree); merged → master → deploy;
  production heals on the next hourly quick run, daily retrain re-pickles regardless.

## Move the site off github.io → Firebase Hosting (2026-07-16)

Goal: a public URL without the GitHub username in it (ref: `gaffer-wc26.web.app`).
Target: **https://deuce-forecast.web.app/**. GitHub footer/nav links intentionally kept.

- [x] `firebase.json` (new, repo root): `public: web/out`, `trailingSlash: true` matching the
      Next export, no `cleanUrls`. Cache headers are load-bearing — Firebase defaults to a
      1-hour browser cache, which would serve this hourly-refreshed site's odds stale.
- [x] `refresh.yml`: workflow-level `env.SITE_URL` as the single source of truth (build,
      environment link, health-issue link all derive); `configure/upload/deploy-pages` →
      `FirebaseExtended/action-hosting-deploy@v0` (`channelId: live`); dropped
      `NEXT_PUBLIC_BASE_PATH` (root domain now); `HEALTH_PAGE_URL` off `env.SITE_URL` rather
      than the deploy output; pruned `pages:`/`id-token:` perms; concurrency `pages`→`deploy`.
- [x] `layout.tsx`: `SITE_URL` = `NEXT_PUBLIC_SITE_URL || firebase URL` (was hardcoded github.io).
- [x] `test.yml`: dropped `NEXT_PUBLIC_BASE_PATH` so CI exports the root-path build that ships.
- [x] `watchdog.yml`: status link → job-level `HEALTH_URL` (was derived from `${OWNER}.github.io`).
- [x] `pages-redirect.yml` + `.github/pages-redirect/{index,404}.html` (new): one-shot,
      dispatch-only. Pages keeps serving its LAST build forever, so stopping the deploy would
      strand a frozen forecast site on the old URL. The 404.html is what preserves deep links.
- [x] READMEs: live-site badge + URLs. `next.config.ts`: basePath plumbing kept (portability),
      comment corrected.
- [x] Zero Python changes — `HEALTH_PAGE_URL` was already just an env var (`health.py:862`).
- [x] Local proof: 4 workflows + firebase.json parse (strict `json.load`); `npm run build` green
      with og:image = `https://deuce-forecast.web.app/og.png`, zero `github.io` and zero
      `/tennis-elo/` refs in `web/out`, assets root-relative; web 158/158, lint 0 errors
      (13 pre-existing warnings, none in touched files); pytest 299/299.
- [ ] Blocked on user: Firebase project + `FIREBASE_SERVICE_ACCOUNT` secret → then push.
- [ ] Post-deploy: `VERIFY_BASE_URL=https://deuce-forecast.web.app npm run verify`; `curl -I`
      the cache headers; only then dispatch `pages-redirect.yml` once.

## Firebase deploy test suite (2026-07-17)

Goal: a detailed, standing suite that catches Firebase *serving* failures the pre-deploy
data gate can't see (stale CDN content after a green deploy, cache/MIME/trailingSlash/404/
basePath regressions). Decision: detect+alert, post-deploy only (no preview-channel gate,
no standalone monitor).

- [x] `web/scripts/routes.mjs` — canonical ROUTES factored out of verify.mjs; both import it.
- [x] `web/scripts/verify-deploy-lib.mjs` — pure helpers (parseCacheControl, expectedMimeFor,
      contentTypeOk, extractHashedAsset, isAbsoluteOnOrigin, freshnessOk, extractOgImage),
      side-effect-free so the unit test imports them without firing network checks.
- [x] `web/scripts/verify-deploy.mjs` — fetch-based suite vs a live base URL: routes 200+html,
      /method→301→/method/, unknown→404, cache split (data/HTML must-revalidate, /_next/static
      immutable), MIME (js/css/json not html), freshness (live generatedAt == built, with
      retry/backoff; `FRESH_TRIES` env-tunable), og:image absolute+on-origin. Exit 1 on any fail.
- [x] `web/tests/verify-deploy.test.ts` — 15 vitest cases over the pure helpers (incl. the
      html-fall-through and SITE_URL-regression negatives). `npm run verify:deploy` script added.
- [x] `refresh.yml` — post-deploy `Verify live Firebase deploy` (id verifydeploy,
      continue-on-error, EXPECT_GENERATED_AT from out/data/health.json, FRESH_TRIES=18) +
      `Report deploy health` (if: always()) mirroring `Report data health`: deploy-health issue,
      open+red at onset, full-run comment+red heartbeat, quick-run stay-green, close on recovery.
- [x] Docs: CLAUDE.md hard-rule (serving-side gate analogue), lessons.md entry.
- [x] Proof: web 173/173 tests + lint clean; live suite 7/7 PASS (exit 0); negative controls
      bite — wrong stamp → freshness FAIL (exit 1), bad base URL → routes FAIL (exit 1).
- [x] Push → confirmed: run 29611813087 green, `Verify live Firebase deploy` 7/7 in CI with the
      freshness check matching a fresh in-run stamp (2026-07-17T20:41:54Z), `Report deploy health` OK.

**Review:** Detect+alert post-deploy suite, no dual-deploy (user kept the redirect). The suite is the
serving-side analogue of the data gate — it catches what the pre-deploy gate structurally can't. Two
things earned their keep: the freshness retry (else it flakes on CDN propagation) and the negative
controls (proved it fails when it should). No deviations from the approved Phase-2 plan.

## Deploy-health alert misfired on a skipped verification (2026-07-21)

Health check of the repo turned up one real defect. Refresh run 29812819613 (08:03Z) went red
because the `--strict` download failed both tours' fresh 2025/26 files (upstream hiccup;
09:41Z onward recovered on their own). Everything downstream was skipped — including
`Verify live Firebase deploy` — but `Report deploy health` (`if: always()`) read
`outcome != success` as "the live site is broken" and opened deploy-health issue #8 blaming
Firebase, with an empty log block. The site was healthy throughout.

- [x] `refresh.yml` — guard in `Report deploy health`: only `success` (recovery) and `failure`
      (alert) touch the issue; `skipped`/`cancelled`/empty exit 0 without querying `gh`, leaving
      any open issue standing (recovery we never verified can't be claimed).
- [x] Proof: extracted the step's `run:` block from the YAML and ran it against a stubbed `gh`
      over 9 scenarios — 4 never-ran + 5 real-outcome. Post-fix 9/9 PASS; the same harness on
      the pre-fix script fails exactly the 4 never-ran cases (reproducing #8's spurious
      `issue create`) and passes all 5 real-outcome cases, so behaviour is unchanged where it
      mattered.
- [x] Repo health otherwise green: 299/299 pytest, 173/173 vitest, lint 0 errors, live suite
      7/7 vs deuce-forecast.web.app, no open issues, master clean and in sync.
- [x] lessons.md entry.

**Review:** Fixed the alerting, not the transient download — the download failure was upstream and
self-healed, while the misfiring alert would recur on every such hiccup and misdirect diagnosis each
time. The workflow shell has no permanent test harness (the scratchpad one was throwaway); worth
adding if these alert steps grow further.

## Download retry + testable CI alert shell (2026-07-21)

Follow-ups to the deploy-health fix, both requested after the health check.

**1. Download retry.** `download_year` used `_via_https(retries=1)` — zero actual retries — with
`_via_gh` as the only fallback. One instant where both transports missed killed the daily full
retrain (run 29812819613: `atp/fresh` AND `wta/fresh` both FAILED [2025, 2026], because
FRESH_SOURCE points both tours at the same repo).

- [x] `download()` retries failed years with exponential backoff, bounded by a round count
      (`retry_rounds=2`) AND a wall-clock budget (`retry_budget_s=90`). The budget is what keeps
      a genuinely dead 47-year archive from costing three full passes of 30s timeouts; the
      happy path costs nothing (no extra fetch, no sleep).
- [x] `test_download.py` +4 cases: happy path never sleeps, transient blip recovers, permanent
      failure stays bounded (3 attempts, backoff [1,2]), dead archive stops on budget with every
      year still reported failed.
- [x] Negative control: same flaky source with `retry_rounds=0` reproduces the exact production
      log line (`atp/fresh: downloaded 0 year file(s), FAILED 2: [2025, 2026]`); with retries it
      recovers. The retry is load-bearing, not decorative.

**2. Testable CI alert shell.** The alert branch logic was a 30-line inline `run:` block that no
test could reach — which is exactly why the skipped-vs-failed bug shipped.

- [x] Extracted to `.github/scripts/report-deploy-health.sh`; refresh.yml now calls
      `run: bash .github/scripts/report-deploy-health.sh` (19 steps before and after).
      Chosen over parsing the YAML at test time, which would need a PyYAML dep CI does not
      install and would test a copy rather than the artifact CI runs.
- [x] `tennis_model/tests/test_workflow_alerts.py` — 9 cases running the real script under bash
      with a stubbed `gh`, asserting exit code + exact `gh` subcommands: 4 never-ran (no page, no
      red, no call at all), success quiet / success closes, failure opens+reds, full-run comment
      heartbeat, quick-run stays green and silent, verifier log reaches the issue body, plus a
      guard that refresh.yml still invokes the script (else it drifts out of use while green).
- [x] `.gitattributes` pins `*.sh` to LF — repo is developed on Windows with autocrlf on and a
      CRLF shebang fails the Linux runner. Verified the staged blob is LF.
- [x] Negative control: deleting the guard from the script fails exactly the 2 never-ran tests
      and passes the other 7 — the harness bites the real regression without over-constraining.
- [x] Proof: 312/312 pytest (was 299), ruff clean, 173/173 vitest, web lint 0 errors. Simulated
      the exact CI invocation (relative path from repo root) across success/failure/skipped/
      failure-with-open-issue — all four behave correctly.
- [x] CLAUDE.md hard rule + lessons.md entries.

**Review:** The retry fixes a real robustness gap but the *alerting* fix was the higher-value half
— a bad alert costs diagnosis time on every future incident. Deliberately did not extract the
`Report data health` step too: same pattern, but it is working and untouched by this bug, so it
stays a follow-up rather than scope creep in a fix commit.

---

# Task: Fix the three deployment failures of 2026-07-24 (2026-07-24)

Diagnosis of runs 30077588939 (08:03), 30106835566 (15:48), 30133399444 (23:17) — three reds,
three unrelated causes, only one of which was a real pipeline defect.

**1. The fresh overlay had been dark for 5 days (the real defect).** `STRICT: 2 critical
download failure(s): ['atp/fresh:2026','wta/fresh:2026']`, identically on 07-20/21/22/23/24.

- [x] Root cause: `LuckyLoser91/TennisCourtLog` added `*.csv filter=lfs` on 2026-07-19, so
      `raw.githubusercontent.com` returns 200 with a 131-byte LFS pointer — and the `gh`
      contents API returns the pointer too. Confirmed by fetching both directly.
- [x] `download_year` iterates *candidate payloads* (`_candidate_payloads`) and validates each,
      instead of `_via_https(...) or _via_gh(...)` — that `or` only fell through on a `None`, so
      any 200-with-garbage (pointer, HTML error page) skipped the fallback transport entirely.
- [x] LFS resolved via `media.githubusercontent.com/media/{repo}/{ref}/{path}`, derived from the
      raw URL (`_lfs_media_url`), so every GitHub source is covered without config churn.
      Verified live: returns the real 164,611-byte CSV with the correct header.
- [x] Corrected the false premise in `download()`'s docstring: run 29812819613 did NOT self-heal
      — the "recovery" run was a *quick* refresh, which never downloads year files.
- [x] 5 new test_download.py cases: pointer recognised (and never valid as CSV), media URL
      derivation, pointer→media recovery, 200-with-HTML falls through to `gh`, all-transports-bad
      still reports failed (strict gate stays truthful, nothing clobbers good on-disk data).

**2. A GitHub API 504 redded a run in which everything passed (false alarm).** Gate green, 0
output problems, deploy + live verification OK — then both report steps died on an unguarded
`EXISTING=$(gh issue list ...)` under `bash -e`.

- [x] `list_existing()` in both alert scripts: retry 3x, then degrade to UNKNOWN. Healthy +
      unknown stays GREEN; failing + unknown goes RED but files nothing (cannot distinguish
      "no issue yet" from "already open" — guessing opens a duplicate thread hourly).
      `GH_RETRY_SLEEP` env-tunable so tests hit the retry path instantly.
- [x] Extracted `Report data health` to `.github/scripts/report-data-health.sh` — the follow-up
      left open by the previous round, and the bug lived in exactly the branch no test reached.
      Only the health.json read stays in the YAML (data plumbing, not alert logic).
- [x] 11 new test_workflow_alerts.py cases (20 total): 4 API-outage cases across both scripts,
      the full data-health matrix (ok quiet / ok closes on both modes / onset reds on both modes /
      full-run heartbeat / quick stays green when unchanged / quick comments when changed), plus
      a guard that no `gh issue create|close|comment` is left inline in refresh.yml.
- [x] Negative control: the old unguarded logic exits 1 on healthy data + a stubbed 504; the new
      script exits 0 with a warning. The guard bites the exact production regression.

**3. Issue #9 was a false positive.** "'Mubadala Citi DC Open' and 'Memphis' overlap in dates
and share 20 players" — all 20 shared names were `Qualifier N` placeholders; zero real players.

- [x] Washington (WTA 500) and Memphis (WTA 250) genuinely run the same week with different
      fields (Pegula/Svitolina vs Alexandrova/Golubic). Confirmed against the live
      `wta/tournaments.json`: 20/20 shared names matched `^Qualifier \d+$`.
- [x] `_tournament_name_problems` intersects only slots passing `sim.bracket.is_real` — the same
      predicate the draw machinery uses to fill them.
- [x] Caught a second-order gap while verifying: dropping the placeholders also drops the counts,
      so `>=3 shared` alone let a genuine rename through on a draw with only 2 names in it. Added
      a containment rule (one real field wholly inside the other, both >=2) — same impossibility
      at small size. Surfaced by a negative control, not by the test suite.
- [x] 2 new test_health.py cases incl. the real Washington/Memphis shape, a 1-shared-name
      legal case (late wildcard between concurrent events), and an all-placeholder draw.
- [x] Verified against the live shipped JSON: was flagged, now clean; renames still caught.

- [x] Proof: 330/330 pytest (was 312), ruff clean, 173/173 vitest, refresh.yml parses, both
      scripts pass `bash -n`, new script is LF (pinned by `.gitattributes`).

**Review:** Issue #9 should be closed as a false positive once a green run confirms it — the
recovery path auto-closes it. The 5-day silent model staleness is the finding that matters most:
the site never looked broken because the quick path kept deploying fresh scores from a stale
model, so only the daily-retrain red revealed it. Worth a watchdog on model age, not just data
age — logged as a follow-up, deliberately not scoped into this fix.

---

# Task: Future-date guard — the failure the LFS fix uncovered (2026-07-25)

Dispatched a `full` run (30143391810) to prove the LFS fix. The download half worked on the
first try — `atp/fresh: downloaded 2 year file(s)`, `wta/fresh: downloaded 2`, no STRICT line,
the first successful fresh pull since 07-19 — and the run then failed 15 minutes later, deeper
in the pipeline, on a second latent bug the 5-day outage had been hiding.

- [x] Symptom: `AttributeError: 'Pandas' object has no attribute 'SF'` in
      `export.build_draws`, plus `rankings/wta: matched 2/2 exported players` (ATP: 193/200).
- [x] Root cause: the WTA fresh file carries the Iasi final as `2029/7/20`. `elo.last_date`
      → 2029, so `_active()`'s `last_date - ACTIVE_DAYS(550)` cutoff → 2028-01-17, leaving only
      Mayar Sherif and Paula Badosa (the two players in that row) active. `players[:32]` = 2 →
      `standard_seed_draw` pads to a 2-slot bracket → round labels are only `F`/`Champion` →
      `r.SF` raises. Chain confirmed end to end against the real file.
- [x] `results._drop_impossible_dates`, called from BOTH `merge_sources` (the real path, before
      dedup) and `clean` (direct callers). Never silent — prints what it dropped.
- [x] Two thresholds on purpose: `MAX_FUTURE_MATCH_DAYS = 60` at ingest (dropping rows is
      destructive, and the live overlay legitimately carries scheduled matches ~12 days out, so
      a strict `> today` cutoff would silently delete real fixtures) vs
      `HEALTH_MAX_FUTURE_DATE_DAYS = 14` for reporting (cheap, so it can be tighter and still
      catch whatever ingest let through).
- [x] New `future_dates` row in `source_checks` — hung off `date_max`, not `result_age_days`:
      the age check is structurally blind here (a future date makes the age NEGATIVE, which
      sails under its ceiling), and `res_max` is completed-only while this row was a `RET`.
- [x] 2 new tests (test_names_merge.py ingest drop + near-future row SURVIVES;
      test_health.py future-date flagged, negative age not reported as fine, past and
      plausible-near-future both clean). Updated the two pinned `checks` key lists.
- [x] Negative control on the real downloaded CSV: active-player count goes 2 → 261, exactly
      1 of 1611 rows dropped. Reproduces and fixes the production failure.
- [x] Proof: 332/332 pytest (was 330), ruff clean.

**Review:** The LFS fix was correct but incomplete as shipped — it restored the transport and
handed the pipeline a file whose contents had also changed. Worth remembering that the mirror's
"v1.0" commit rewrote the data at the same time it moved to LFS, so this source should be
treated as newly untrusted: it now uses `2026/1/4`-style dates and has at least one hand-typed
year error. Every staleness check in health.py is one-sided ("too old"); this one needed the
other end. Still outstanding from the previous round: a watchdog on MODEL age, not just data
age — the retrain being down for 5 days was invisible because the quick path kept deploying.

---

# Task: Model-age watchdog — the follow-up left open twice (2026-07-25)

The 07-24 and 07-25 rounds both closed with the same deferred item: *"a watchdog on MODEL age,
not just data age — the retrain being down for 5 days was invisible because the quick path kept
deploying."* Confirmed structurally before starting: `export.build_meta` stamps
`lastUpdated = now()` on EVERY export, quick runs included, so `HEALTH_MAX_BUILD_AGE_DAYS`
measures "when did we last write JSON", never "when was the model last trained". Live
`atp/meta.json` carries no model-age field at all (`lastUpdated 2026-07-25T04:57Z` on a model
that could be any age).

## Checklist
- [x] `predict.py`: stamp `trained_at` in `__init__` (both construction sites train-then-construct;
      derive-in-constructor per the fp=None lesson) — travels INSIDE the pickle, so an
      actions/cache restore can't launder it the way an mtime would
- [x] `export.py`: `build_meta(..., trained_at)` -> `modelTrainedAt`; `export_all` passes the
      predictor's stamp (quick runs republish the OLD pickle's stamp — that is the whole point)
- [x] `config.py`: `HEALTH_MAX_MODEL_AGE_DAYS = 3` (= three consecutive missed retrains)
- [x] `health.py`: ADVISORY model-age check in `output_problems` (+ `_GATE_ADVISORY` marker —
      a stale model must never freeze the site) + `model_trained_at` in the output block
- [x] web: `model_trained_at` on the report type; render it next to "built" on /health
      (no client-side threshold — the verdict stays in health.py)
- [x] tests: export (stamp + pickle round-trip + meta field + null degrade), health (over-limit
      flags, advisory not blocking, missing key silent, exactly-at-ceiling clean, main() alert path)
- [x] Verify: 338 pytest (was 332) + ruff clean; 173 vitest + lint 0 errors + build 21 routes;
      end-to-end `--gate` negative control; /health rendered on :3001

## Review
- **Shipped**: `meta.json` now carries `modelTrainedAt` beside `lastUpdated`, and `health.py`
  flags a model older than 3 days. The two timestamps answer different questions —
  `lastUpdated` is "when was this JSON written", `modelTrainedAt` is "when was the predictor
  behind it trained" — and the whole 5-day outage lived in the gap: the hourly quick refresh
  rewrote the first while reusing the pickle behind the second, so `HEALTH_MAX_BUILD_AGE_DAYS`
  was structurally incapable of firing. Confirmed before writing any code: live `atp/meta.json`
  had no model-age field at all.
- **The stamp is derived in `TennisPredictor.__init__`**, not at the two call sites — both
  construct straight out of `train_final`, and the fp=None lesson is that a call site will
  eventually forget. It rides inside the pickle rather than being read off the file mtime,
  because CI hands the quick run its predictor via an `actions/cache` restore.
- **Advisory, never blocking.** A stale model still forecasts; blocking the deploy would strand
  the site on an even older build. Same policy as forecast drift — the problem reaches a human
  through `health.json ok` → the existing `report-data-health.sh` issue flow, so no workflow
  change was needed (pinned by a test that runs `main()` end to end).
- **Missing stamp is silent, on purpose.** Pickles predating this export `modelTrainedAt: null`;
  alerting on that would fire on both tours for one cycle and teach the reader to ignore the
  check. The next daily full retrain fills it in.
- **Proof**: 338 pytest (+6) + ruff clean; 173 vitest + eslint 0 errors + typed build (21
  routes). `--gate` negative control on a 6-day-old model: exit 0 with
  `GATE/atp: warn atp: model last retrained 5d ago ... (advisory)`, and exit 0 clean at 2h.
  /health on :3001 against the live report doctored to the outage shape renders
  `ATP ... built 13d ago · trained 1h ago` / `WTA ... built 13d ago · trained 8d ago` with the
  problem listed under output integrity, 0 console errors.
- **Not fixed (pre-existing, out of scope)**: `npx tsc --noEmit` has 2 errors in
  `web/tests/bracket.test.ts` (a projection-fixture literal narrowing to `SF?: undefined`).
  CI runs eslint + vitest + `next build`, all green; `tsc --noEmit` over the test folder is not
  in the pipeline, which is why it went unnoticed.

---

# Task: The daily retrain was never firing — `github.event.schedule` (2026-07-25)

Found while trying to close the "README metrics refresh" todo: the README's headline numbers
disagreed with live `accuracy.json`, which led to asking when that artifact was last written,
which led here. The model-age watchdog shipped an hour earlier was built to DETECT this; this
is the mechanism that caused it.

**`Decide mode` never selected `full` on a scheduled run.** The inline block compared
`github.event.schedule` to the literal `"0 6 * * *"`. GitHub attributed the run occupying the
daily slot to the *hourly* cron string instead. From run 30147619526's own log:

```
if [ "schedule" = "schedule" ] && [ "17 0-5,7-23 * * *" = "0 6 * * *" ]; then MODE=full; fi
```

- [x] Blast radius: every scheduled run in the 05:00-07:00 window on 07-21/22/23/24/25 selected
      `quick` (30072983446, 29985821119, 29897681810, 29807886697, 30147619526 — checked from
      each run's `Selected mode:` line). The only successful FULL run in that window was
      30144323370, a hand `workflow_dispatch` at 04:36 on 07-25. The daily retrain has not
      fired on its own in at least five days.
- [x] Root cause is trusting *which* cron GitHub says fired. Delivery is delayed and
      re-attributed under load (the affected runs fired 06:30-06:43, never at :00).
- [x] Fix: read the clock, not the cron string. `.github/scripts/decide-mode.sh` — a scheduled
      run landing in `FULL_HOUR` (06 UTC) is the daily retrain, however GitHub labelled it.
- [x] Deliberately NOT "retrain whenever the model is older than N hours": a persistently
      failing full run would then be retried hourly, and since a red full run blocks the
      deploy, the site would freeze instead of coasting on quick refreshes. Mechanism here,
      detection in the model-age watchdog — they are separate on purpose.
- [x] Extracted to a script per the CLAUDE.md rule that already covers the alert shell. This is
      the SECOND inline-`run:`-block regression in a week; the rule earns its keep again.
- [x] 7 new test_workflow_alerts.py cases (26 total): the slot retrains, every other hour stays
      quick, dispatch overrides both ways, missing predictor forces full, push stays quick, and
      a guard asserting no executable line references a cron string ever again.
- [x] Proof: 344 pytest (was 338) + ruff clean; refresh.yml parses; `bash -n`; script is LF;
      unset-`GITHUB_OUTPUT` path exits 0.

**Residual, accepted:** if GitHub ever delays the 06:00 delivery past 07:00 UTC, that day's
retrain is missed. The model-age watchdog now pages after 3 days, which is the right backstop —
a tighter mechanism would trade a rare missed day for a possible hourly full-retrain storm.

**Still open — NOT fixed here.** Live `accuracy.json`, rewritten by today's genuine full run
(04:36, data through 2026-07-24), reports ATP combiner acc **0.6571** / Brier **0.2127** and WTA
**0.6767** / **0.2049**. `tasks/tuning-results-2026-07-05-data-round.md:96` records
**0.6832 / 0.2001** for ATP on the same 2016-26 window at A5 adoption. That is a real ~2.6pt
accuracy / +0.013 Brier regression on a like-for-like window, and both READMEs still advertise
the old 0.696 / 0.1947. Candidates: (a) `main_rows` going inert — `features.py:345` defaults a
missing `draw_level` to `"main"` and `main_rows` early-returns the whole frame if the column is
absent, which would put the challenger-dominated mix A5 explicitly REJECTED back into training
and scoring (ATP n=69,099 for 2016-26 is ~2.5x main-tour volume, consistent with this); note
`main_rows` has NO test. (b) the rewritten LFS mirror degrading recent-year data, already
flagged untrusted in the 07-25 entry. Needs a local rebuild to separate. The READMEs were left
untouched — refreshing them would launder whichever of these is real into a documented fact.

---

# Task: Challengers were 59% of the ATP combiner's "main draw" (2026-07-25)

Found by pulling the data locally to settle the metrics discrepancy from the entry above.
Not the LFS mirror — a labelling gap, and the regression is fully reversed.

## Root cause
`_read_lower` stamps `chall`/`qual` only on files it reads out of `lower_dir`. The ATP
serve-stats source ships `<year>_challenger.csv` into `stats_dir`, which nothing labels, so
those rows inherited `main` from `merge_sources`' `fillna("main")`. Worse, the stats overlay
OUTRANKS the lower overlay in the dedup preference (`__src` 1 vs 4), so for 2021-26 — where
both dirs carry the same challenger matches — the UNLABELLED copy won even though `lower_dir`
had it stamped correctly.

- [x] Measured on real data: 42,135 of the 71,856 ATP rows the combiner treated as main draw
      for 2016-26 were `tourney_level == "C"`. Provenance pinned by counting `C` per source
      dir: historical 0/151,340, fresh 0/4,318, lower 101,204 (stamped), **stats 42,359
      (unstamped)**.
- [x] Onset visible in the per-year main counts: 2016 2,965 / 2017 2,929 (normal tour volume),
      then 2018 jumps to 7,826 and stays ~7-9k. That tracks the stats source's coverage, which
      starts at 2018 — not a model change, a source arriving.
- [x] WTA never affected (no challenger ingestion; `draw_level` all main, steady ~2,600-2,900
      per year) — which is why only ATP regressed.
- [x] Fix: `results._stamp_draw_level` derives draw_level from CONTENT before provenance —
      `tourney_level` says what a match is regardless of which file carried it — with an
      explicit reader stamp still winning. Ratings untouched (walks see every row either way;
      tier K already keys off `tourney_level`); this only decides the combiner's train/eval set.
- [x] Real-data effect: ATP main 2016-26 71,856 -> 29,721, all tour-level, zero `C`. Total rows
      unchanged at 283,567 — relabelled, not dropped.
- [x] 2 new test_lower_ingestion.py cases (6 total): a challenger arriving via stats_dir (incl.
      the dedup-preference case where lower_dir also has it), and a table-driven check that
      content classifies but a reader stamp wins. Both verified to FAIL without the fix.
- [x] 346 pytest (was 344) + ruff clean.

## Review — the measurement
Local `--tour all --backtest` on freshly downloaded data (through 2026-07-24):

| ATP walk-forward 2016-26 | acc | Brier | logloss | n |
|---|---|---|---|---|
| production today (contaminated) | 0.6571 | 0.2127 | 0.6122 | 69,099 |
| recorded at A5 adoption (tuning-results-2026-07-05:96) | 0.6832 | 0.2001 | 0.5826 | — |
| **rebuilt with the fix** | **0.6833** | **0.2005** | **0.5837** | **28,717** |

Reproduces the adoption-time number to 4dp. WTA 0.6767->0.6780 acc / 0.2049->0.2045 Brier
(essentially unchanged, as predicted for an uncontaminated tour).

- **Not an adoption.** This restores the already-arbiter-adopted A5 configuration rather than
  proposing a new one; the near-exact reproduction of the adoption-time metrics IS the evidence
  for that. No arbiter gate run, deliberately — there is no new arm to gate.
- **README left alone.** Its table is the 2010-2026 window, which this run does not produce, so
  its 0.696/0.1947 is still not directly comparable. Now that the 2016-26 window matches its
  recorded value again, the README is plausibly fine as-is — but "plausibly" is not "verified",
  so the metrics-refresh todo stays open pending a 2010-26 run.
- **Local rebuild was stopped before finishing** — after both tours' models, exports and
  accuracy.json were written, the run sat in a rate-limit backoff doing a cold Kalshi ledger
  backfill (unbounded, network-bound, and its output must never be committed from here).
  Killed at that point; `kalshi_ledger/atp.csv` reverted.

---

# Task: Harden the daily ratings walk (2026-07-25)

Context from the same session: a "retrain" is TWO things — re-walking the Elo / serve-return /
context states over the whole history, and refitting the XGBoost combiner + Platt. Only the
first is time-critical (one day adds ~7 ATP main-draw matches to a 45,831-row frame, so the
combiner weights barely move). And `build_tour_quick` reuses the pickle's states verbatim
("No re-walk, no retrain"), so **ratings only ever move on a full run** — an hourly quick run
ships live scores computed from frozen ratings. That makes the daily walk the thing to protect.

Three ways it was being lost, one incident each:

- [x] **A download failure skipped the retrain entirely.** `download --strict` and the pipeline
      shared one `run:` block; a `run:` block is `bash -e`, so a non-zero strict exit aborted it
      before the pipeline line. That is the whole 07-19..24 outage. Split into separate steps;
      download is `continue-on-error` and no longer gates the retrain. Safe because
      `download_year` validates and never clobbers good on-disk data, and other sources (live
      ESPN results) routinely succeed while the mirror is down — so there IS new data to walk.
      Not swallowed: a trailing step reds the run after the deploy, same shape as the
      forecast-log escalation.
- [x] **A red run threw away a completed walk.** `actions/cache` only saves on a green job, so
      any late-stage failure — the 07-11 `KeyError: 256`, the 07-25 `.SF` AttributeError, a
      blocked gate, a Firebase hiccup — discarded a predictor.pkl that had already been written,
      and the next run restored the OLD model. A persistent late-stage bug froze ratings
      indefinitely. Split into `cache/restore` + `cache/save` with `if: always()`; key carries
      `run_attempt` because "Re-run failed jobs" reuses run_id and `cache/save` errors on a
      duplicate key.
- [x] **The backtest could kill the walk.** `walk_forward` runs BEFORE `train_final`, so an
      exception in a pure-metrics artifact aborted `build_tour` before `predictor.save()`. Now
      best-effort (same pattern as `_market_scorecard` / `_kalshi`): accuracy.json keeps the
      previous run's values and the retrain continues.
- [x] 4 new tests (350 total): backtest-crash-still-saves (patched `build_tour`, raises the real
      `KeyError(256)` shape), plus three workflow-text guards — download/retrain never share a
      `run:` block again, a failed download still reds the run, cache restore/save stays split
      with `if: always()`. All 4 verified to FAIL without their fix.
- [x] Proof: 350 pytest (was 346) + ruff clean; refresh.yml parses (22 steps) with the intended
      `continue-on-error` / `if: always()` / key shape.

**Deliberately not done:** decoupling the combiner refit from the ratings walk onto separate
cadences. Measured locally, the walk is 46s ATP / 15s WTA and `train_final` is seconds — the
refit riding along is nearly free, so splitting them buys complexity, not time. The daily
cadence was never the problem; losing the run was.

---

# Task: README metrics refresh — closing the last open todo (2026-07-25)

Closes the "README metrics refresh (single pass after the altitude verdict)" item that had
been open since the 2026-07-05 data round. Measured, not inferred:
`walk_forward(main_rows(build_feature_frame(tour)), start_test=2010, end_test=2026)` scored
with `eval.metrics.score` — the same path `build_accuracy` uses, just the README's window.

| 2010-2026 (measured 07-25, data through 07-24) | ATP acc | ATP Brier | WTA acc | WTA Brier |
|---|---|---|---|---|
| Elo blend | 0.6823 | 0.2006 | 0.6622 | 0.2114 |
| Point model | 0.6690 | 0.2055 | 0.6442 | 0.2152 |
| **Combiner** | **0.6958** | **0.1950** | **0.6848** | **0.2017** |

n = 45,831 ATP / 42,126 WTA. Every prior README row reproduces within rounding, so the docs
were never stale — the *shipped* `accuracy.json` was, via the challenger contamination fixed
in 2a32c0a. Updated both READMEs to the measured values + an as-of date + the repro command.

- [x] ATP measured twice, on separate runs, bit-identical (0.6958/0.1950/0.5707, n=45,831).

## The near-miss, and the structural fix

The FIRST attempt at this measured WTA on an **incomplete local dataset** and I nearly
committed those numbers. `data/raw/wta/stats/{2024,2025}.csv` were absent locally and
`2026.csv` had 242 rows vs 1,485 — because the scraped WTA serve-stats backfill exists ONLY
in the `data-archive` release asset, which CI restores on a cache miss and which a plain
`download --kind all` never fetches. WTA 2024 was 1,214 matches instead of 2,119; the WTA
point model read 0.6420/0.2165 instead of 0.6442/0.2152.

- [x] Caught by the row count, not the metric: README said 42,513 WTA and the run said 41,174.
      Comparing `n` is what surfaced it — the same tell that would have caught the challenger
      contamination in July.
- [x] Nothing wrong was committed; both READMEs were reverted, the snapshot restored, and both
      tours re-measured. ATP was unaffected (local >= snapshot in every source dir: historical
      identical at 151,386 lines, stats local 66,024 vs snapshot 65,445, fresh/lower are
      download-only) — so the contamination diagnosis and its ATP numbers stand unchanged.
- [x] **Corrects an earlier claim in this session**: "WTA moved barely, 0.6767 -> 0.6780" was
      production-complete vs local-incomplete, i.e. not like-for-like and worthless as stated.
      The conclusion it was offered for — WTA was never contaminated — stands on the
      `draw_level` analysis instead (WTA has zero chall/qual rows; `main_rows` is a literal
      no-op there, 127,830 -> 127,830), which does not depend on dataset size.
- [x] Structural fix: `tennis_model/README.md` Usage now leads with the snapshot bootstrap and
      says what breaks without it. Docs only — a startup check that warns when `wta/stats/`
      looks thin would be stronger, and is NOT done here.

## Still open
- WTA 2024 is 2,119 matches even WITH the backfill, vs ~2,600 in neighbouring years:
  `wta/historical/2024.csv` is genuinely truncated upstream at May (months 1-5 only, byte
  identical in local and snapshot) and the stats overlay only partly fills June-December.
  That is the pre-existing "2024 top-up" item, now quantified: ~500 matches short.

---

# Task: Close the last two open items (2026-07-25, cont.)

- [x] **`main_rows` had no direct test** despite encoding an adopted model decision — flagged
      twice earlier today. Two now pin it in `test_features.py`. The valuable one is the LINK:
      `_assemble` is the only thing carrying `draw_level` from the results frame into the
      feature frame, so dropping that one line turns `main_rows` into a no-op and the combiner
      trains on every tier — no error, no failing test, plausible-looking metric. That is the
      contamination arriving by a second route. Also made the missing-column branch print a
      loud WARNING instead of returning silently, and pinned that it stays quiet on the normal
      path. Negative-controlled: the audibility test fails without the change.
- [x] **`npx tsc --noEmit` had 2 pre-existing errors** in `web/tests/bracket.test.ts` — a
      fixture literal whose two `reach` shapes inferred a union with `SF?: undefined`, which
      an index signature rejects. Fixed by annotating the fixture `TournamentLite[]` so the
      literal is checked against the target type instead of inferred.
- [x] **Root cause of the drift, fixed**: `next build` only type-checks what the app imports,
      which excludes `tests/`, so errors could sit there indefinitely with CI fully green.
      Added a `tsc --noEmit` step to `test.yml` between Test and Build.
- [x] Proof: 353 pytest (was 351) + ruff clean; `npx tsc --noEmit` exit 0; 173 vitest; lint 0
      errors (13 pre-existing warnings, none in touched files); test.yml parses.

## Verified in production today
- Dispatched full run 30164231601 (`MODE: full (event=workflow_dispatch hour=15Z)`) regenerated
  `accuracy.json` on the fixed code: ATP 2016-26 combiner **0.6830 / 0.2004, n=28,718** (was
  0.6571 / 0.2127, n=69,099) — within one row and 0.0003 of the local measurement, so CI and
  local agree. WTA 0.6777 / 0.2049.
- First real `modelTrainedAt` stamps are live (ATP 15:59:28Z, WTA 16:09:47Z), `health.json`
  carries `model_trained_at` for both tours, 0 output problems. The watchdog is armed.
- First scheduled run since the cron fix logged `quick (event=schedule hour=15Z — default)`,
  confirming the script runs on real schedule events. The 06:00 full slot is still unproven
  until tomorrow — that is the last open item from today.

---

# Task: The clock fix missed on day one — claim the slot, don't match the hour (2026-07-27)

The 2026-07-25 cron fix replaced "which cron did GitHub say fired" with "did this run land in
hour 06". It missed the very first day. Actual scheduled deliveries on 07-26:

```
04:02Z schedule -> quick (hour=04)
07:05Z schedule -> quick (hour=07)   <- the delayed daily slot
08:03Z schedule -> quick (hour=08)
```

**Nothing was delivered in hour 06 at all.** Scheduled events are not merely late, GitHub drops
slots entirely, so any rule keyed to a specific hour keeps missing. Production went 35h without
a retrain (modelTrainedAt stuck at the 07-25 15:59Z manual dispatch while lastUpdated advanced
hourly) — exactly the divergence the watchdog was built to show, and it showed it.

I had documented this residual on 07-25 and called the watchdog an adequate backstop. That was
wrong: detection is not a substitute for a mechanism that works, and I traded a certain failure
for one I guessed was rare without checking how rare.

- [x] Rule is now **the first scheduled run at or after FULL_HOUR on each UTC day**, not the run
      that lands inside that hour. Jitter-proof: whenever the first post-06:00Z run arrives, it
      retrains.
- [x] A date marker (`data/output/.last_full_run`, carried in the data cache) makes it
      at-most-once-daily. Without it, every hourly run after 06:00Z would launch a ~30-minute
      job that can block the deploy. Written when the retrain STARTS, not when it succeeds, so
      a crashing pipeline cannot retry all day; a persistently broken retrain is the model-age
      watchdog's job.
- [x] `10#` base-10 coercion on the hour comparison — `[ 08 -ge 06 ]` is invalid octal and would
      abort the script under `set -e` precisely in the 08/09 window this fix exists to cover.
- [x] 4 new/rewritten cases (356 total): the real 07-26 delivery sequence replayed, once-per-day
      claiming, the octal trap, pre-slot hours stay quick, plus a workflow guard that the retrain
      step still writes the marker BEFORE the pipeline. 3 verified to fail against the old script.
- [x] Deliberately did NOT dispatch a manual full run to refresh the stale model: the retrain
      step writes today's marker, which would suppress the automatic run and destroy the proof.
      Letting the natural post-06:00Z run do it IS the test.

---

# Task: 16 hours of blocked deploys — an upset flag that disagreed with its own number (2026-07-27)

Every scheduled `refresh` from 07:54Z onward failed identically at the pre-deploy gate:

```
GATE/atp: BLOCK atp: fixtures.json upset flag disagrees with modelProb (0.5)
```

One row, one tour, and the deploy correctly refused to ship. Consequences by 21:00Z:
production stuck at `lastUpdated 04:43Z`, and `modelTrainedAt` still on the 07-25 15:59Z
manual dispatch — even though the 07:54Z run's **full retrain succeeded** (29m45s, step
green) and saved the fresh model to the data cache. The gate ran after it and blocked, so a
current model sat in the cache all day while the site served a two-day-old one.

Root cause, `model/export.py:242`: `"modelProb": round(p, 3)` beside `"upset": bool(p < 0.5)`
taken off full-precision `p`. Any winner priced in `[0.4995, 0.5)` ships `modelProb 0.5` with
`upset true`. `output_problems` can only re-derive the flag from the file, gets `False`, and
blocks. The gate was right — "50.0%" beside an UPSET badge is a visibly wrong card.

- [x] Flag derived from the **rounded value that ships** (`mp = round(p, 3)`; `upset = mp < 0.5`),
      so producer and gate evaluate byte-identical expressions on the same number. True by
      construction, not by tolerance — no gate change, no epsilon.
- [x] `sim/bracket.py` carried the same latent bug at 4dp, including on the `1.0 - p`
      orientation for slot b. Fixed in the same commit, before it fired.
- [x] 2 boundary tests (366 total), both verified to fail against the reverted producers.
      The pre-existing `upset` tests used 0.7/0.3 and would have passed forever.
- [x] Confirmed `build_fixtures` is the only writer of `fixtures.json`.
- [x] Pushed (83d0024). Run 30306780234 green in 7m27s — first passing gate since 04:42Z.
      Live now: `lastUpdated` 04:43Z -> 21:27Z, `dataThrough` 07-27, and `modelTrainedAt`
      07-25T15:59Z -> **07-27T08:03Z** — today's cached retrain shipped on this run, exactly
      as predicted. Only remaining annotation is the pre-existing data-health issue #10.

## Review

The gate did its job: it caught a real defect and held the last good build rather than
shipping a contradictory card. The failure was that nothing turned a *blocked deploy* into a
signal — 10 consecutive red scheduled runs sat unnoticed, and the one alert that did open
(#10) was for an unrelated advisory. The `deploy-health` sentinel watches the LIVE site, which
stayed green the whole time precisely because the old build kept serving. **A gate that blocks
is invisible to a monitor that only checks what's live.** Worth a follow-up: alert on N
consecutive gate blocks, since that is the state where the site is silently frozen.

Deliberately NOT touched: the three tournament-card advisories still firing (Generali Open /
Umag / Palermo alive-counts, `Qualifier 18` as modelFavorite) and issue #10 (wta meta.matches
128794 -> 128724). Both are pre-existing, advisory, and separately tracked — root causes were
logged as unfixed in 772e5d4. Folding them in here would have delayed unblocking the deploy.

---

# Task: The tournament-card advisories — two root causes, not one (2026-07-27)

772e5d4 added three advisory invariants and deliberately left the root causes. Four are
firing on the 21:31Z green run. They are NOT one bug:

```
atp  Generali Open  champion 'Quentin Halys'   but 26 alive   (drawSize 28)
atp  Umag           champion 'Daniel Merida'   but  2 alive   (drawSize 29)
wta  Palermo        champion 'Francesca Jones' but 32 alive   (drawSize 32)
wta  Palermo        modelFavorite 'Qualifier 6' is a draw placeholder
```

## Class 1 — a frozen early draw capture (Palermo, Generali Open; both advisories)

`draws_wiki.download_wiki_draws` keeps any cached entry that already has slots, forever:

```python
if cached.get(name, {}).get("slots"):      # already have this draw — keep it
```

"A draw doesn't change once released" is false for a draw captured BEFORE qualifying
resolves: the `Qualifier N` slots are never replaced. `project_tournament` then treats that
frozen list as the authoritative main-draw population (deliberately — line 315, discarding it
at completion once recreated a 133-player Wimbledon field), so:
- `field_pool` = 32 placeholder strings, which no results row can ever match, so
  `alive = field_pool - eliminated` subtracts **nothing** -> Palermo 32 of 32 alive
- the projection runs over placeholders -> `modelFavorite 'Qualifier 6'`

Proof it is the cache and not the article: the LOCAL `wiki_draws.json` (captured 07-25, after
qualifying) has **0 placeholders and correct accents** for both events — `Alex Molčan`,
`Facundo Díaz Acosta`. CI captured earlier and froze. A re-fetch fixes it.

- [x] `_draw_is_settled(slots)` gates the cache skip: keep a capture only when every named
      slot is a real player. `None` slots are byes and stay legal; an all-`None`/empty list
      is not a draw. A failed re-fetch keeps the stale entry rather than losing the draw.
- [x] Predicate is `sim.bracket.is_real` — the one `health.py:464` already delegates to, so
      ingestion and gate cannot disagree about what "placeholder" means. Verified against the
      exact strings production shipped ('Qualifier 6', 'Qualifier 18', 'Lucky Loser').
- [x] The log now separates `N new` from `N re-fetched`, so a silent re-fetch loop is visible.
- [x] Test on the real cached draw: clean today -> no re-fetch; inject one `Qualifier 6` ->
      re-fetch. Evidence a re-fetch fixes it: the local 07-25 capture of the SAME two articles
      has 0 placeholders and correct accents.

## Class 2 — one player, two identities (Umag)

Not a draw problem — Umag has no wiki draw at all. The results frame carries BOTH spellings:

```
Daniel Merida            <- champion
Daniel Merida Aguilar    <- same player, only ever appears as a loser
```

`results._canonicalize_names` unifies spellings only WITHIN a `_name_key` group; a dropped
surname changes the key, so the two never merge. Consequences: `drawSize` 29 for a 28-draw,
`alive` = {champ, ghost} = 2, and the champion's retrospective title odds are **split across
two entities** in the shipped projection — a user-visible defect the advisory only hints at.

Chose alias table + structural alive (both), so the identity is actually fixed AND the card
cannot contradict itself if a future variant appears before anyone adds an entry.

- [x] `config.PLAYER_ALIASES` ({`_name_key(variant)` -> canonical}), applied at the TOP of
      `results._canonicalize_names` so the existing source/frequency vote runs on merged
      counts. Deliberately hand-kept: a "shorter name is a prefix of the longer" heuristic
      would merge genuine relatives (the Zverevs, the Bryans).
- [x] `alive = {champ}` when an event is completed and names a champion. A finished knockout
      has one player standing by definition; deriving it by set subtraction made it hostage
      to name hygiene on both sides.
- [x] Kept the raw `field_pool - eliminated` as `still_in` for the >128-slot diagnostic, which
      exists to debug exactly this class and would have been blunted by a hardcoded 1.

## Review

367 pytest (+3), ruff clean; all 3 new tests verified to fail against the reverted sources.

The two classes looked like one advisory and were not: Palermo/Generali is an ingestion cache
that froze, Umag is one player counted twice. Worth noting the synthetic fixture in
`test_tournament_status.py` was ALREADY producing `aliveCount 7` on a completed event before
this change — the invariant simply had no test asserting it, so a bug reproducible with zero
network and zero real data sat in the suite the whole time.

Not done, deliberately: promoting the three advisories to blocking. 772e5d4 says "promote once
the ingestion is clean", but today's 16h outage was a blocking gate meeting live data it had
never been tested against. Watch a full refresh cycle confirm these are silent, then promote in
its own commit.

---

# Task: Long-term fix — live schedule/draw correctness + event identity (2026-07-27)

Plan approved (full version: ~/.claude/plans/my-recommendation-in-priority-breezy-bachman.md).
Evidence: 65 incidents catalogued; ~100% of "site showed wrong content" incidents are in the
draw/schedule/naming/surface family; root defect is 19 name-string join seams + no stable
event identity (ESPN's espnId parsed and discarded). Wikipedia-wholesale rejected on
evidence (can't do discovery/dates/live state/schedule); keep ESPN for discovery+results,
Wikipedia for structure, fix the join layer.

## Track A — correctness (one commit each, deploy-watched)
- [x] A1 surface: TWO parse bugs, not one — the field capture stopped at the wikilink pipe
      (Memphis hides the surface in the DISPLAY text behind a generic target) AND \bHard\b
      can't match the one-word `[[Hardcourt|...]]`. Between them every hard-court event had
      NO cached surface. Plus surface_src provenance (a month guess was being read back as
      "the archive value" — self-fulfilling), resolve_surface_info as the single chain with a
      tolerant lookup shared by both paths (fixes the Memphis start-day flip), surfaceSource
      on cards, and 3 gates (canonical BLOCK, month-guess ADV, cross-tour split ADV).
      Verified against LIVE Wikipedia: DC/Memphis/National Bank now all resolve 'Hard';
      Gstaad/Palermo still 'Clay'. 374 pytest (+7, all proven failing-first), ruff clean.
- [x] A3 placeholders: `projection_is_meaningful` (real*2 >= field) — the SAME majority rule
      `bracket_is_meaningful` already uses, so a card whose bracket is withheld as noise can no
      longer still publish odds from that noise. Placeholders stay IN the simulation (they hold
      real draw slots) but are never PUBLISHED as rows; no renormalisation, so each number is
      still a true marginal. Both web renderers guarded (the compact card is a SECOND component
      — the hero-only fix left DC unguarded, caught in the browser). eval/track.py now scores
      only priced snapshots: an unpriced card would have been charged Brier 1.0 for declining
      to guess. Gate: projection names via `is_real` (the exact-set check let the NUMBERED
      "Qualifier 30" through), tier-aware; modelFavorite check promoted to the same severity.
- [x] Fallout from A2's new advisory: it immediately found 'Mifel Tennis Open by Telcel Oppo'
      shipping a generic "ATP Tour" tier — no draw, no surface, no tier, because its sponsor
      title shares no token with "Los Cabos Open". Fixed via the two escape hatches that exist
      for this: WIKI_TITLE_OVERRIDES (also unlocks its surface: Hard) + EVENT_TIER_FALLBACK
      (the article omits `category`, same as Nordea). Gate passed and the site deployed both
      times; it was the SENTINEL that reddened, filing issue #11.
- [x] A2 level (moved ahead of placeholders — tier severity depends on it): tour tags were
      plain substrings and "men" is inside "tournaMENts", so `[[WTA 125 tournaments|WTA 125]]`
      matched the ATP tags outright; plus a LONE link was returned regardless of tour. Both
      gated now (word boundaries + None unless ours or unambiguously neutral). `normalize_level`
      at the single resolve_level choke point, SELF-ENFORCING against LEVEL_VOCAB (a bare "125"
      became "ATP 125", a tier that does not exist). Category cache no longer pins a poisoned
      cross-tour value forever — same first-capture trap as the draws cache.
      Tier-aware severity landed: GATE_BLOCKING_TIERS = Slam/Finals/1000/500 on both tours;
      `_tiered` stamps board-quality problems below that advisory, keeping `_gate_blocks` a
      pure string predicate. Olympics + Davis/BJK Cup deliberately advisory (atypical formats).
      Verified by REBUILDING real cards: 0 levels outside vocabulary, 'ATP 250 series'->'ATP 250',
      'C'->'Challenger'. That rebuild also caught a tuple I'd shipped as WTA Memphis's surface
      (widening `_known_surface`'s return arity; the 381-test suite passed anyway).
      RESIDUAL: a 500+ event that is still upcoming AND has no cached wiki surface resolves
      src="month", which now BLOCKS. Narrow (500s have long-standing articles; the cache
      persists once written; A5 adds retry) but real — that was DC's exact state on 07-25.
- [x] A4 gates: (1) upcoming-but-already-ENDED — the mirror of stuck-'live'; ending while
      never having gone live is impossible, so the card invites clicks on odds for a finished
      event. Tier-aware. (2) started-but-not-live: ADVISORY at every tier, 3d grace, because
      ESPN start dates include QUALIFYING (a Slam legitimately reads upcoming all quali week);
      a strict start<=today would false-fire constantly. (3) lost-bracket: a live event that
      HAD a bracket and now doesn't means its cached wiki draw is gone — the 07-27 Wimbledon
      256-slot class, caught early. Sentinel-only by construction (gate passes prev=None).
      Verified against LIVE production data: 0 blocking, only the Mifel advisory that A3 fixes.
- [x] A5 wiki hygiene: `_get` had NO backoff — alone among this repo's rate-limited fetchers
      (kalshi, wta_stats both handle 429). Now 3 attempts honouring Retry-After; a permanent
      404 still raises on the first try. `event_surface`/`event_category` merged into one
      `event_meta`: both fields live on the SAME article but each function re-resolved the
      title and walked its own candidate loop — ~30 calls per unresolved event, hourly.
      Fallback fetches capped at 5. Misses are STAMPED (never cached as a value) so a
      far-off event isn't re-asked every hour; anything starting within 2 days always retries.
      File formats unchanged, so every reader is untouched. Live check: DC ('Hard','ATP 500'),
      Memphis ('Hard','WTA 250') in one pass each.

## Track A review

All five shipped. The through-line: EVERY commit had a defect that only a real artefact
exposed while the unit suite stayed green — live Wikipedia caught A1's second parse bug (the
wikilink pipe), a card rebuild caught A2's tuple leaking into a surface field, the browser
caught A3's second projection renderer. Three lessons recorded on that alone. Worth keeping
as the working rule for Track B: rebuild the artefact, don't just run the tests.

## Track B — event identity (after A)
- [x] B1 events.py registry (per-tour, names history = alias table) written by both
      downloaders — inert, zero consumers, warms in the CI cache before B3 reads it. Built
      against the REAL feed: 8 ATP / 15 WTA events, and 888-2026 (DC), 306-2026 (Nordea),
      421-2026 (National Bank) each appear on BOTH tours, confirming combined events share
      one id. Key finding pinned in a test: name-only resolution CANNOT bridge the DC rename
      ("Citi" was inserted mid-name, so neither containment direction works) and `id_of`
      correctly refuses rather than guessing — what recovers the orphaned cache entry is the
      espnId draws_wiki already stamps INSIDE it, seeded via `EventResolver(extra=...)`.
      That makes `extra` load-bearing for B3/B4, not decorative.
- [x] B2 espn_id through live.csv/upcoming.csv/fields.json + results CANON. Dedup keys
      UNTOUCHED — the id is a HINT, never a key (the archive predates it and always will, so
      the surviving row after a merge often has none; consumers must take the modal non-null
      per event). upcoming dedup keys on the id when both rows have one, else the name, so
      the ESPN feed and the wiki overlay finally collapse the same matchup.
      NOTE two of my first four tests were duds and I nearly shipped them: `_read_dir` already
      keeps extra columns (so the CANON test proved nothing until rewritten to use an
      ARCHIVE-ONLY frame), and `load_upcoming` imports wiki_upcoming_rows INSIDE the function,
      making the monkeypatch on `upcoming` a silent no-op. Both now fail-first correctly.
      The dedup-unchanged test passes before AND after by design — it is a regression guard.
- [x] B3a id-first LOOKUPS in build_tournaments (split out from B3 — coalescing is the risky
      half and gets its own commit). `_split_by_key` classifies every cache key independently
      (both formats coexist during migration, and a soft-failed downloader can leave the two
      files in different shapes); a name-keyed entry carrying espnId inside is indexed under
      BOTH. `_group_event_id` takes the MODAL non-null espn_id — the merge prefers stat-bearing
      archive rows, which predate the id, so the surviving row often has none. Cards ship
      espnId; the pre-start loop recognises an already-projected event by id as well as name.
      Rebuild proof: DC resolves 888-2026 with bracketSize 32. The regression test replays the
      real rename and fails with `bracketSize: None` against the old code — the production
      symptom exactly. Took three passes to get there: the first two failed on a missing
      attribute and a missing field, either of which would have let a name lookup slip through.
- [x] B3b-pre: the id must SURVIVE the dedup that drops its row. Found by reading production,
      not tests: the WTA board was live-shipping a 12-player "Washington Dc" fragment BESIDE
      the full 28-draw "Mubadala DC Open" — one tournament, two cards, two different
      favourites (Navarro vs Pegula). Mechanism: dedup keys ignore tourney_name and prefer
      stat-bearing archive rows, so the ESPN row — the ONLY one carrying espn_id — is dropped
      and the identity goes with it. `_fill_espn_id` propagates the id across every row of a
      match before each dedup pass. With B3a's seen_ids check that alone suppresses the
      duplicate card. Test reproduces the live split and fails with {nan, nan} without it.
- [x] B3b group coalescing. The agent review never ran (8 of 9 agents died on a spend limit,
      returning an empty result that would have read as a pass), so I re-read it myself and
      found THREE silent defects — none of which failed a test or showed in a board rebuild:
      (1) id-less groups were keyed by normalised display name and ASSIGNED not appended, so
      two feeds spelling one name differently collided and an event vanished off the board;
      (2) the hit search read `by_id` live, so an id-less group could match a synthetic entry
      from an EARLIER id-less group — an undocumented, order-dependent merge; (3) `_real_players`
      counted QUALIFYING rows, and a player who loses quali at one event and plays the main
      draw at another the same week appears in both, which could manufacture three "shared
      players" between a Challenger and a main-tour event and merge two real tournaments.
      Each fix is pinned by reintroducing the defect and watching the test fail.
- [x] B4 RETENTION (the substantive half; the re-key itself is now largely moot because
      B3a's `_split_by_key` already bridges name->id via each entry's embedded espnId).
      The caches were rebuilt each run from the events ESPN currently lists, so a draw was
      DELETED the moment ESPN stopped mentioning its event — while build_tournaments keeps
      projecting that event for weeks (40d window). That is the 256-slot Wimbledon crash at
      its source, and it fired twice because the 07-11 fix made the cache authoritative,
      which only made the 07-27 deletion worse. Entries now survive on the EVENT's own dates
      (45d > the 40d window). Surfaces/tiers get the same treatment.
      Conflict found while writing it: retention initially resurrected the poisoned
      cross-tour tier that A2 drops. Retention protects FACTS, not rejected values — the
      carry-forward re-checks `normalize_level` before keeping a tier.
      Also: the first version of the retention test silently hit the live ESPN API (8.65s vs
      0.13s) because download_wiki_draws imports fetch_events INSIDE the function, making the
      monkeypatch a no-op. Third instance of that trap today; now a lesson.
- [x] B5 calendar completion + gate extensions. Completion keyed ONLY on a round-"F" row, so
      a feed that drops the final stranded the card at the top of the board forever — Iasi
      "live" with 3 alive for NINE days, Hamburg for two. Now: F-row OR calendar-over (event's
      scheduled end + 2d grace, AND no pending matchups), anchored on the DATA's max date so a
      frozen pipeline can't declare live events finished. Ships `finalRecorded: false` and a
      null champion — the card admits the champion is unknown instead of lying about being live.
      Gate: completed-without-final ADVISORY (honest, not a bug); no-champion stays BLOCKING
      when unexplained; duplicate-espnId BLOCKING — safe only because coalescing landed FIRST
      and the live board now has zero duplicate ids (it had one an hour ago; shipping this
      check before coalescing would have blocked the deploy).
      DELIBERATELY SKIPPED from the plan: the "live card not resolvable to the registry"
      advisory. It would fire every run on Bloomfield Hills, a Challenger legitimately outside
      ESPN's tracked set — permanent noise that reds the sentinel with no action attached.
- [x] B6 docs/lessons. The Track B lesson (display names are for display; joins use the
      event id; the name history IS the alias table) plus the four non-obvious things only
      building it revealed: a mid-title insertion defeats containment so resolution must
      REFUSE not guess; the id is a hint never a key; it was being lost in the very dedup step
      that proved two records were one event; and merging must happen BEFORE projection, since
      deduping cards afterwards only hid the fragment. AGENTS.md gotcha added so a future
      session reads it at start rather than rediscovering it.

## Track B review

Six commits. The identity layer now closes the largest bug family in this repo's history at
its root, and three separate live symptoms went away as a consequence: the DC Open's orphaned
draw, the "Washington Dc" 12-player fragment shipping beside the real 28-draw, and the
nine-day stuck-"live" class. Verified in production each time, not just in tests.

What this session actually taught, in one line: EVERY commit had a defect that a green test
suite did not catch. Live Wikipedia found A1's second parse bug; a card rebuild found A2's
tuple leaking into a surface field; the browser found A3's second projection renderer; reading
the production board found the id being dropped by dedup; a manual re-read found three silent
coalescing defects after the agent review returned an empty result that read exactly like a
pass; and wall-clock (8.65s vs 0.13s) found a test calling the live ESPN API. The failing-first
check caught two tests that could not fail. Rebuild the artefact; don't trust the suite alone.

Still open: the LLM alias proposer (offline, evidence-backed, PR-gated, with a deterministic
falsifier — blocked on the account spend limit), and promoting the three 772e5d4 advisories
plus the month-guess advisory to blocking once a full cycle proves them quiet.

## Review — alias proposer (2026-07-28)

Closes the loop the user named: "Can we use an LLM api with search to identify the issues
with the names mismatches etc? This cannot keep happening." Shape chosen: offline proposer
+ PR, so the runtime stays fully deterministic.

Shipped:
- `data/alias_proposer.py` — candidate scan (deterministic) -> Claude + web search
  (adjudicates only what it was handed) -> `falsify()` (deterministic) -> config patch on a
  branch -> human merge. `PLAYER_ALIASES`, `WIKI_TITLE_OVERRIDES`, `EVENT_TIER_FALLBACK`.
- `.github/workflows/propose-aliases.yml` (weekly, restore-only cache, no save) and
  `.github/scripts/open-alias-pr.sh` (creates, can never merge), the latter covered by
  `tests/test_workflow_alerts.py` per the AGENTS.md rule.
- `requirements-propose.txt` keeps `anthropic` out of the pinned pipeline install.
- 23 tests in `tests/test_alias_proposer.py`; each falsifier rule verified failing-first by
  reintroducing its defect (5 defects replayed, all caught).

Found while validating, and fixed in the same commit: **Diego Dedura shipped as two players**
— 36 matches as "Diego Dedura", 3 as "Diego Dedura-Palomero", with Stuttgart 2026-06-09
recorded under both spellings (one match, two rows, two Elo histories). The deterministic
scan surfaced it before any API call. Alias added; the duplicate row collapses.

Still open (deliberately):
- The proposer needs `ANTHROPIC_API_KEY` as a repo secret. Without it the job no-ops with a
  notice rather than failing — it is a convenience on a pipeline that is correct without it.
- One live candidate is genuinely ambiguous and left for the first real run to adjudicate:
  "Luis Felipe Miguel" (3 matches) vs "Luis Miguel" (4) — never played each other, so the
  scan asks rather than decides.
- Promote the three 772e5d4 advisories + the month-guess advisory to blocking once a full
  cycle proves them quiet.

## Round C — close the remaining hardening gaps (2026-07-28)

Evidence before editing: two successive production refreshes after B5 reported 0 output
problems on both tours, including the refresh on `1fa2fcb`; the pre-deploy gate, data-health
sentinel, and test workflow all passed. The placeholder and month-guess checks have already
been promoted under the newer tier-aware policy. Only `stuck 'live'` and completed-with-many-
alive retain their original blanket advisory exemptions. Also, a fresh deterministic proposer
dry-run finds 12 player-name candidates, not the single ambiguous pair recorded above; the
repository still has no `ANTHROPIC_API_KEY` secret.

- [ ] C1 gate promotion: make the two remaining board-quality checks tier-aware like the
      already-promoted placeholder/month checks — 500-and-above blocks; long-tail events keep
      the explicit advisory suffix. Update the classifier comments and fail-first tests for
      both severity branches.
- [ ] C2 identity adjudication: research only the 12 candidates emitted by the deterministic
      scan, retain source URLs/reasoning, run every proposed alias through `falsify()`, and add
      only proposals that both web evidence and the match record support. Pin accepted and
      rejected cases in proposer/config tests so the same spellings do not reappear silently.
- [ ] C3 real-artifact proof: rebuild the affected match/card artifacts, census which rows and
      identities collapse, then run the pre-deploy gate against the rebuild. A green unit suite
      alone is not acceptance.
- [ ] C4 verification: run the focused health/alias/workflow tests, then the full Python suite
      from `tennis_model/` with `PYTHONPATH=src`; run web tests only if regenerated mirrored
      output changes a web contract.
- [ ] C5 review: append the exact accepted/rejected aliases, artifact deltas, commands/results,
      and the still-external `ANTHROPIC_API_KEY` setup to this round. Do not add or expose a
      credential from the code change.

## OpenRouter migration — alias proposer (2026-07-28)

The user supplied an OpenRouter credential to unblock the offline identity adjudicator and
asked to use OpenRouter instead of a direct Anthropic key. The credential itself must never
enter the worktree, logs, tests, or workflow source; because it was pasted into chat, rotate it
before configuring the durable secret.

- [ ] Replace the Anthropic SDK transport in `data/alias_proposer.py` with OpenRouter's
      OpenAI-compatible chat-completions API and its current `openrouter:web_search` server
      tool, while keeping candidate generation, `falsify()`, and PR review unchanged.
- [ ] Rename the workflow contract to `OPENROUTER_API_KEY`, remove the now-unused Anthropic
      dependency, and update project documentation that describes the quarantined client.
- [ ] Add fail-first transport/workflow tests that pin the endpoint, bearer authentication,
      search-tool budget, response parsing, and absence of credentials from tracked files.
- [ ] Run the focused proposer/workflow tests, then the full Python suite from
      `tennis_model/` with `PYTHONPATH=src`; append exact results and any residual setup.

## Review — OpenRouter migration (2026-07-28)

Implemented without copying the supplied credential into the filesystem or another command:

- `ask_openrouter()` now posts to OpenRouter's OpenAI-compatible chat-completions endpoint,
  selects `anthropic/claude-opus-5`, retains high reasoning effort, and exposes only the
  `openrouter:web_search` server tool (8 calls / 24 cumulative results). The deterministic
  candidate scan, `falsify()`, and human-reviewed PR boundary are unchanged.
- The weekly workflow now reads only `secrets.OPENROUTER_API_KEY`. The transport is standard
  library HTTP, so `anthropic` was removed from `requirements-propose.txt` and no LLM client
  entered the pinned pipeline environment.
- Added fail-first tests for the exact endpoint, bearer header, model, prompt roles, reasoning
  config, search limits, refusal handling, workflow secret name, and absence of an OpenRouter
  key prefix from tracked proposer files. The three focused tests failed before implementation
  and passed afterwards.
- Verification: `PYTHONPATH=src uv run python -m pytest -q tests/test_alias_proposer.py
  tests/test_workflow_alerts.py` -> 67 passed; `PYTHONPATH=src uv run python -m pytest -q`
  -> 447 passed; `git diff --check` -> clean. Reconciled against current tip `1fa2fcb`.

Residual external setup: `gh secret list --app actions` shows only
`FIREBASE_SERVICE_ACCOUNT`; `OPENROUTER_API_KEY` is not configured. No live/billable model call
was made with the key pasted into chat. Rotate that exposed key, then store the replacement as
the repository Actions secret `OPENROUTER_API_KEY` before dispatching `propose-aliases`.

## OpenRouter cost reduction (2026-07-28)

User approved the recommended model change after reviewing the proposer's bounded role and
current OpenRouter prices.

- [ ] Switch only the adjudicator from `anthropic/claude-opus-5` at high reasoning to
      `openai/gpt-5.4-mini` at medium reasoning; retain the 8-search / 24-result ceilings and
      every deterministic and human-review gate.
- [ ] Update the transport contract test, run the focused proposer/workflow tests and full
      Python suite, and append exact verification results.

## Review — OpenRouter cost reduction (2026-07-28)

- `MODEL` is now `openai/gpt-5.4-mini`; reasoning is `medium`. Search remains capped at 8
  uses / 24 cumulative results, and no scan, falsifier, patch, workflow, or PR-review behavior
  changed.
- Verification: focused proposer/workflow suite -> 67 passed; full Python suite -> 447 passed.
  A live no-search smoke call through OpenRouter using the configured model and medium
  reasoning returned exactly `OK` via OpenAI: 11 prompt + 15 completion tokens (8 reasoning),
  `$0.00007575`, no API error.

## Round D — keep concurrent tournaments visible (2026-07-28)

Production diagnosis: commit `7afd58f` correctly promoted a live 500-level event to the
round-by-round hero, but reused the Slam-only page composition that collapses every other
tournament. The ATP 250 is present in `tournaments.json`; the page hides it behind “show other
recent events” solely because the ATP 500 was selected as the hero.

- [ ] D1 add a fail-first web invariant: selecting a featured event must leave every other
      live/upcoming tournament in the initially visible set; only completed events may collapse.
- [ ] D2 keep the ATP 500 round-by-round hero, render concurrent live/upcoming ATP 250 cards
      immediately below it, and reserve the disclosure toggle for completed recent events.
- [ ] D3 run the focused web test, full web suite, and lint; then verify in the browser against
      an artifact containing a simultaneous ATP 500 and ATP 250.
- [ ] D4 record the visibility/composition lesson and append exact verification results here.

### Round D plan correction

User clarification after the first plan: the single-event hero is reserved for Grand Slams,
Tour Finals/Olympics, and Masters 1000. A 500-and-below week uses the multi-event card layout,
ordered by tournament prestige (500 before 250 before lower tiers), so no concurrent active
event disappears merely because a more important one is present.

### Round D implementation decision

The event hierarchy is one shared ordering: Grand Slam → Tour Finals → Masters 1000/Olympics
→ 500 → 250 → Cup/125/other. Apply it in two presentation modes:

- **Focused weeks (1000-and-above):** the highest-ranked live/upcoming event owns the full
  round-by-round hero. A compact `View other events (N)` disclosure sits beside the page intro,
  not below the long hero table, and expands every remaining event in the same prestige order.
- **Multi-event weeks (500-and-below):** no event takes the single-event hero. Every active
  tournament card is visible immediately, ordered by prestige; completed recent events follow
  after the active cards rather than displacing or hiding them.
- **Invariant:** selecting a hero changes emphasis, never membership. Every event in the payload
  is either immediately rendered or named by the above-the-fold disclosure, with its count.
- **Test shape:** centralize the hierarchy/view partition in a pure helper returning
  `{ hero, primary, other }`; unit-test the simultaneous 500+250 case, a 1000+500+250 case,
  equal-tier stability, and completed-event handling. The page renders that result instead of
  independently reimplementing selection, sorting, and disclosure.

## Round D review

Implemented the two-mode event hierarchy without touching the running model/data work:

- `HERO_MAX_TIER_RANK` now stops at rank 2 (Grand Slam / Finals / Masters 1000 / Olympics).
  A 500-and-below payload therefore stays in the complete card grid.
- `byTournamentPrestige()` and `tournamentView()` are the single selection/order/membership
  contract. A focused week returns one hero plus every remaining event; a non-focused week
  returns the whole grid, ordered 500 before 250 before lower tiers.
- Focused weeks expose a native `View other events (N)` disclosure immediately below the page
  intro, before the long hero table. Opening it renders the existing full event cards.
- Fail-first proof: the focused UI test failed in 2 places before the cutoff changed because
  `heroEvent()` still selected the ATP 500. After implementation, the focused file passes 20/20.
- Verification: full web suite 178/178; `npx tsc --noEmit` clean; ESLint 0 errors (13 existing
  `set-state-in-effect`/unused-disable warnings outside the touched code); optimized Next.js
  production build compiled and prerendered all 21 routes. Browser, real local ATP payload: DC
  Open ATP 500 rendered first, followed by both live ATP 250s and every other event. Browser,
  temporary local Masters fixture: the 1000 owned the hero, the closed control read
  `View other events (7)`, and opening it revealed all seven remaining events in prestige order.
  The temporary fixture is absent from the final generated artifact.

## Review — Round C hardening (2026-07-28)

Completed alongside the separately committed Round D web work at current tip `d754b62`:

- The stuck-live and completed-with-many-alive board checks now follow the existing tier-aware
  gate contract: 500-and-above blocks; lower tiers retain a named advisory suffix. Fail-first
  tests cover both severity branches.
- Twelve aliases survived both source research and `falsify()`: Gabi Adrian Boitan → Adrian
  Boitan; Luis Guto Miguel and Luis Miguel → Guto Miguel; Igor Ribeiro Marcondes → Igor
  Marcondes; Joel Josef Schwaerzler → Joel Schwaerzler; Caijsa Wilda Hennemann → Caijsa
  Hennemann; Gabriela Andrea Knutson → Gabriela Knutson; Ilinca Dalina Amariei → Ilinca
  Amariei; Irene Burillo Escorihuela → Irene Burillo; Maria Camila Torres Murcia → Maria
  Torres Murcia; Miriam Bianca Bulgaru → Miriam Bulgaru; and Tiantsoa Sarah Rakotomanga
  Rajaonah → Tiantsoa Rakotomanga Rajaonah. A fresh real-data dry-run reports no open
  identities.
- Two tempting subset-name merges were rejected before model adjudication: Joao Silva (ATP
  `S0Y4`) is not Joao Lucas Reis Da Silva (`R0A7`), and Luis Felipe Miguel (`M0OT`) is not
  Luis/Guto Miguel (`M0WY`). The proposer now treats stable alphanumeric ids as refuting
  evidence, keeps source-local numeric WTA ids non-authoritative, carries evidence per tour,
  and resolves three-spelling id clusters directly to one terminal canonical.
- Real archive census: ATP changed 283,565 → 283,561 match rows and 8,154 → 8,149 identities;
  WTA changed 128,762 → 128,737 rows and 5,370 → 5,363 identities. The full local predictor
  rebuild and a production-equivalent live/draw/rankings refresh completed for both tours.
  The pre-deploy gate then passed with zero blockers (one intended below-500 Bloomfield Hills
  stale-live advisory remained).
- A predictor now records the alias-table revision. A push-triggered quick refresh therefore
  promotes itself to a full rebuild after an identity change instead of pairing canonicalized
  matches with cached split rating states.
- Verification: focused health/alias/name/pipeline/workflow suite → 163 passed; the full shared
  worktree → 447 passed; and an isolated worktree built from the Round C commit index → 445
  passed. `git diff --check` was clean. Mirrored JSON changed only as generated data and
  introduced no new web contract, so no additional web run was required beyond Round D's
  independently recorded 178-test/build/browser verification.
- Credential setup moved concurrently from Anthropic to OpenRouter; it remains external to
  this deterministic/runtime change. No credential was added to the repository.

## Post-review identity and OpenRouter publish reconciliation (2026-07-28)

- A final live refresh introduced one candidate after Round C's census: ESPN wrote ATP player
  `W0BH` as `Chak Lam Coleman Wong` at Los Cabos while 180+ archive rows use `Coleman Wong`.
  ATP's own profile URL and Hong Kong media notes join the full and short names to W0BH. Added
  the terminal alias `chak lam coleman wong -> Coleman Wong`; its regression test failed before
  the config entry and passed after it.
- Final archive census against `1fa2fcb`: ATP 283,565 -> 283,561 rows and 8,154 -> 8,148
  identities; WTA 128,762 -> 128,737 rows and 5,370 -> 5,363 identities. The current 180-day
  proposer scan is empty on both tours after all 13 aliases.
- A production-equivalent `pipeline --tour all --quick` detected both cached predictors as
  stale, rebuilt both production combiners, regenerated exports/logs/ledgers, and completed.
  `health --gate` passed with zero blockers; Bloomfield Hills retained the deliberately
  non-blocking below-500 stale-live advisory recorded in Round C.
- The proposer now uses OpenRouter's `openai/gpt-5.4-mini` at medium reasoning with the existing
  8-search / 24-result ceilings. `OPENROUTER_API_KEY` is configured as an external GitHub
  Actions secret; no credential value is tracked.
- Final pre-publish verification on `3e75263`: Python 448 passed; web 178 passed; ESLint 0
  errors / 13 existing warnings; production build compiled and prerendered all 21 routes;
  `git diff --check` clean.

## Follow-up — bound quick-mode predictor rebuilds

- [ ] When `build_tour_quick()` detects a stale predictor and falls back to `build_tour()`,
  preserve the quick-refresh Kalshi ledger/time limits instead of inheriting the full-build
  allowance. Add a regression test for the stale-predictor path and compare deploy duration
  without weakening the alias-revision rebuild or either production health gate.

## Round E — guarantee every begun tournament reaches the site

Definition: an event has **begun** when independent source evidence shows either (a) at least
one real knockout result, or (b) a scheduled/in-progress real-player matchup whose date is no
later than the build date. ESPN calendar dates alone and all-TBD listings remain advisory until
one of those facts exists. Identity is `espnId` first; an id-less event is matched only by date
overlap plus shared real players, never by name similarity.

- [x] E1 add fail-first producer and health tests for a versioned `event_coverage.json` manifest:
      enumerate begun events independently from results + scheduled matchup evidence, attach
      stable evidence-backed keys, and require every expected key to occur exactly once in
      `tournaments.json`. A projector skip must block the pre-upload gate even when every other
      card is valid; future/calendar-only records must not false-positive.
- [x] E2 generate and mirror that manifest on full and quick builds, stamp the same explicit
      coverage key onto each tournament card, and make coverage loss impossible to hide behind
      a caught projection exception. Keep the existing card-validity checks; coverage is a new
      set-completeness contract, not a replacement for them.
- [x] E3 extend the web membership contract so `tournamentView()` is proven to preserve every
      payload event across `{hero, grid, other}`, then publish each tour's expected/shipped
      active coverage keys in `health.json` for serving-side verification.
- [x] E4 extend `verify-deploy.mjs` to fetch live tournament payloads and compare their exact
      coverage-key membership with the freshly deployed `health.json`, retrying through CDN
      propagation. Add pure helper tests and keep the deploy-health alert path unchanged.
- [x] E5 broaden the weekly search proposer with contained `missing_event` / `event_identity`
      questions sourced only from deterministic coverage failures. Search may explain an
      unresolved identity and cite sources, but cannot invent the expected set, mutate runtime
      data, or bypass the existing human-reviewed PR boundary.
- [x] E6 run focused fail-first tests, the full Python and web suites, lint/build, a real-data
      quick export plus `health --gate`, and reconcile the plan against current `git log` before
      recording a review section here.

## Round E plan — keep stale quick rebuilds within the quick Kalshi envelope

- [ ] Add a fail-first pipeline regression using an alias-stale predictor. Exercise the real
  `build_tour_quick()` → full-rebuild path with training/export stubbed, and prove both that the
  rebuilt predictor is saved and that Kalshi receives the 180-second / 4-day quick limits.
- [ ] Thread a keyword-only Kalshi history limit through `build_tour()` and set it only from the
  stale quick fallback; keep ordinary full builds on the 1200-second historical allowance and
  update the stale-path log so aliases are named as part of the predictor contract.
- [ ] Run the focused pipeline/Kalshi/health/workflow tests, the full Python suite, and the
  post-deploy verifier unit test. Do not alter the alias-revision guard, pre-deploy integrity
  gate, or post-deploy live-serving verifier.
- [ ] Record the timing comparison in this round's review: historical stale-rebuild Actions run
  `30407043892` took 22m03s end to end, while recent ordinary quick runs are roughly 7–8 minutes;
  the code change reduces the two-tour Kalshi allowance on that path from 40 to 6 minutes. Treat
  an actual post-change production duration as requiring a deliberate push to `master`.

## Follow-up review — bounded stale quick rebuilds (2026-07-28)

- The fail-first alias-stale regression completed the full ratings/training/save fallback but
  captured the wrong benchmark contract: a 1200-second Kalshi allowance and `recent_days=None`.
  After the routing change it captures the quick caller's 180-second / 4-day limits, while a
  second assertion pins an ordinary full build to the original 1200-second / unbounded-history
  behavior.
- `build_tour()` now accepts one keyword-only `kalshi_recent_days` input and forwards it only to
  `_kalshi()`. The stale quick branch supplies `QUICK_KALSHI_DAYS`; its ratings walk, combiner
  retrain, predictor save, exports, alias-revision guard, and ledger requoting remain unchanged.
  The stale-path diagnostic now names player aliases alongside schema and FeatureParams drift.
- Actions evidence: pre-change quick run `30407043892` confirmed both ATP and WTA stale-predictor
  rebuilds. Its quick step took 19m53s and the job 21m53s (22m03s trigger-to-completion). Ordinary
  quick run `30404025779` took 5m02s for the quick step and 7m26s for the job. The 14m51s step
  delta includes the required two-tour model rebuild, so it is not attributed wholly to Kalshi;
  the deterministic comparison is the two-tour Kalshi allowance dropping from 40 to 6 minutes.
  No production push was made, so an actual post-change stale-rebuild deploy duration remains
  deliberately unmeasured.
- Fail-first proof: the new regression failed with `budgets == [1200]` before the code change and
  passed with `[180]` after it. Verification: focused pipeline/Kalshi/health/workflow suite 137
  passed; post-deploy verifier 15 passed; direct and pytest pipeline-guard runs 5/5 each; current
  shared-worktree Python suite 459 passed; Ruff clean on both touched Python files; and
  `git diff --check` clean. Neither production health gate was changed.

## Round E review — begun-event coverage (2026-07-28)

- `event_coverage.json` now enumerates begun events independently from real knockout results
  and scheduled/in-progress real-player matchups. Stable ESPN ids own identity; an id-less
  cross-source join requires overlapping source-observed dates plus the same real matchup.
  Calendar-only and future-only records do not enter the blocking expected set.
- Every tournament card carries a `coverageKey`. A stable ESPN event is no longer rejected by
  the top-100 heuristic, the arbitrary 14-event projector cap is gone, and a still-unprojectable
  begun event receives an honest `coverageOnly` / `drawStatus=unavailable` shell rather than
  disappearing. Current real data needed no shells: all 8 ATP and 14 WTA expected events built
  full cards, including previously absent WTA Vancouver and Warsaw.
- The pre-upload gate requires every expected key exactly once and publishes expected/shipped
  membership in `health.json`. The web partition test proves `{hero, grid, other}` preserves
  every key. The live verifier fetches both production tournament payloads and retries until
  their exact membership matches the freshly deployed health report.
- The weekly proposer now turns deterministic known-id gaps into `missing_event` questions and
  id-less gaps into `event_identity` questions. Answers are pinned to the asked name/key, a
  known ESPN id cannot be changed, cited sources are mandatory, and only a parser-verified
  Wikipedia override can become a config diff; diagnosis-only answers remain audit artifacts.
- Fail-first proof: the new Python module was absent and the JS coverage helper undefined before
  implementation. Final verification: Python 459 passed; web 181 passed; TypeScript clean;
  ESLint 0 errors / 13 existing warnings; production build rendered all 21 routes; real quick
  pipeline + direct re-export completed; `health --gate` passed with only the pre-existing
  below-500 Bloomfield Hills stale-live advisory. Local browser verification rendered all ATP
  cards and all 14 WTA cards—including Axeria and Odlum—with no console warnings/errors.

## Round F — preserve settled finals in coverage fallback cards

- [x] Add a production-shaped regression where a completed result group contains a final but
  the projector emits no card; require the independent manifest and fallback card to preserve
  the champion/runner-up instead of converting known settled evidence into an unknown final.
- [x] Carry one non-conflicting final result through candidate merging and render a completed
  fallback as a recorded final with honest copy when its historical title projection/draw field
  remains unavailable. Do not weaken the existing completed-event health invariant.
- [x] Run focused producer/health/web tests, full Python and web verification, commit, push, and
  require both the pre-deploy gate and post-deploy live membership verifier to pass; inspect the
  data-health reporter before declaring the deployment green.

## Round F review — settled fallback finals (2026-07-28)

- The first production run (`30411789813`) proved the new membership contract end to end: its
  pre-deploy coverage gate, Firebase upload, and live exact-membership verifier all passed. It
  then correctly ended red in `Report data health`, because the presence-only fallback had
  discarded final results already present in the result rows for ATP/WTA Wimbledon and WTA
  Nordea. Issue #13 named all three missing champions.
- `event_coverage.py` now carries one non-conflicting final winner/runner-up through result
  candidates and identity merging. A completed fallback publishes that settled result with
  `drawStatus=final`; conflicting finals remain unknown for the unchanged health invariant to
  report. The UI says `final recorded` and `Projection unavailable` rather than implying that a
  completed draw is still pending or that a model favourite existed.
- Fail-first proof: the production-shaped final-only regression failed on missing
  `finalRecorded` before the fix. Verification after it: 460 Python tests and 183 web tests
  passed; Ruff and TypeScript were clean; ESLint had 0 errors / 13 existing warnings; and the
  21-route production build passed. Real cached evidence resolved Sinner–Zverev, Noskova–Muchova,
  and Badosa–Waltert before deployment.
- Corrective commit `42dc9be` deployed in run `30412570761` (7m37s). Quick regeneration,
  pre-deploy integrity, data health, Firebase deployment, live Firebase verification, both
  reporters, and cache persistence all passed. The public `health.json` reports `ok: true`, and
  the three fallback cards now expose their recorded champions while exact ATP/WTA expected-key
  membership remains intact.

## Round G — repair Wimbledon cards and restore reach odds on top cards

- [ ] Add failing tournament regressions for the production shapes: refuse an id-less
  Wimbledon/Nordea coalesce without a shared main-draw match, preserve the Bad Homburg
  shared-match merge and same-id merge, discard a player's duplicate match within one knockout
  round, return a factual completed Grand Slam card from an unseatable field with hard draw size
  128, and keep live/upcoming oversized frontiers fatal.
- [ ] Harden tournament construction in the producer: require at least one shared knockout
  match pair for id-less event coalescing, deduplicate impossible second appearances within a
  knockout round, add an extensible known-draw-size authority for Grand Slams, and degrade only
  completed unseatable fields to an empty-projection `fieldUnreliable` record rather than
  throwing or creating a shell.
- [ ] Canonicalize `Soon Woo Kwon` to `Soonwoo Kwon` and `Zheng Qinwen` to `Qinwen Zheng`, add
  walk-level regressions, and diagnose why the deterministic alias proposer omitted the Kwon
  split; keep proposer changes bounded by its candidate/falsifier contract.
- [ ] Add failing coverage-shell regressions, then carry archive tier, surface provenance, and
  best-of evidence through candidate merging. Resolve shells across every registered event name,
  preserve honest generic/null fields where evidence is absent, and use ATP Grand Slam best-of-5
  versus WTA Grand Slam best-of-3 without pretending a shell has a draw.
- [ ] Rebuild real ATP/WTA cards with the Wikipedia draw loader forced empty and prove both
  Wimbledons ship as real `Grand Slam / Grass / 128` cards (ATP best-of-5, WTA best-of-3) while
  Nordea remains separate. Mirror regenerated tournament data into the web payloads before
  introducing new blocking checks.
- [ ] Add failing gate regressions and then enforce canonical non-null surfaces, tier-correct
  best-of, completed generic-tier reporting, non-downgraded `coverageOnly` defects, and exact
  `shellKeys` parity between the coverage manifest and shipped shells. Extend the workflow alert
  tests for live-cache snapshot coverage and keep every new failure class in the pre-upload gate.
- [ ] Make Wikipedia draw retention recoverable: include both tours' `raw/<tour>/live` trees in
  release snapshots and trip detection, and best-effort backfill registry-known events missing
  from `wiki_draws.json` while they remain inside the 40-day window.
- [ ] Add a failing web rendering regression, extract the shared reach strip from `SlamHero`,
  and render it on every non-empty 500+ card without changing `HERO_MAX_TIER_RANK = 2` or the
  existing hero/concurrency membership behavior.
- [ ] Land producer and identity/cache changes in reviewable ordered commits with focused tests,
  full Python verification, Ruff, web tests, TypeScript, lint, and a production build green.
  Push deliberately, observe one scheduled producer run and its gate lines, and only then land
  and deploy the new blocking gate invariants.
- [ ] Verify the final production deploy with the pre-upload integrity gate, post-deploy live
  membership verifier, public data-health report, and direct inspection of Wimbledon/Nordea and
  reach columns. Append a Round G review plus lessons for shared-match event identity and
  separating card content from hero layout.

## Round G deployment addendum — current-year ATP stats on quick runs

- [ ] Add a failing quick-pipeline regression proving the current-year ATP stats source is
  refreshed before export, while WTA keeps its rate-limited live-only quick path.
- [ ] Refresh that ATP source in the quick producer, verify the real Kitzbuhel final becomes
  decided from the same stale-cache shape as CI, and keep the completed-bracket gate blocking.
- [ ] Push the producer correction first, require a scheduled quick run and its existing gate
  to pass, then land the prepared Round G gate and reach-card commits.

## Round G deployment addendum — incomplete draw caches

- [ ] Add a failing-first cache test proving a 28-player draw with fewer than 28 real entrants
  is not settled even when every populated slot is a real name.
- [ ] Make cached-draw settlement validate the recorded entrant count, so unresolved null
  qualifier slots are re-fetched while legitimate byes remain valid.
- [ ] Re-run the real quick build and strict gate, then stage this producer correction before
  the pending gate and UI changes.
- [ ] Withhold an ordered bracket from a completed card when its result fold cannot decide the
  final; keep the factual tournament card and the existing completed-bracket gate unchanged.

## Round G review — Wimbledon field repair and reach cards (2026-07-29)

- Producer fixes landed first in `35f6bc2`, `1751697`, `8ee9b22`, `ce34504`, `427fc32`, and
  `6914380`. Grand Slams now use an authoritative 128 draw; an id-less event merge requires a
  shared real match pair; one player cannot occupy two matches in one knockout round; known
  Kwon/Zheng aliases are canonical; incomplete draw caches are re-fetched; and an
  unreconcilable completed bracket is withheld without erasing the factual tournament card.
  Live oversized fields remain fatal, while a completed unseatable field degrades to an honest
  empty-projection record.
- The producer push run `30421865323` passed quick regeneration, the existing pre-deploy gate,
  data health, build, Firebase deploy, and all 8 live checks with exact membership for 22 begun
  events. Scheduled full run `30429268554` then passed the full retrain, pre-deploy gate, data
  health, build, deploy, and 8/8 live verification before ending red only at the final source
  sentinel: WTA `/tournaments/` was unreachable after five retries, so cached WTA stats were
  retained as designed. Its forecast-ledger commit was reconciled as `2cbe3ec` before the next
  rollout stage.
- The stricter gate landed separately in `1f50a46`. It blocks missing/noncanonical surfaces,
  tier-wrong best-of values, completed generic tiers, downgraded `coverageOnly` defects, and
  `shellKeys` parity mismatches while reporting one problem per actual shell. Focused health
  verification passed 87 tests plus Ruff; deployment `30432522121` passed regeneration, both
  health gates, build, deploy, live verification, and both reporters.
- Shared reach-card rendering landed separately in `df6de1c`. `ReachRow`/`ReachStrip` now serve
  the Slam hero and every non-empty 500+ card, while `HERO_MAX_TIER_RANK = 2` still controls
  hero layout and 250/lower cards retain title-odds bars. The renderer regression passed 24
  focused tests; the full verification before rollout was 476 Python tests and 184 web tests,
  with Ruff clean, ESLint at 0 errors / 13 existing warnings, and the production build green.
  Deployment `30433065154` passed the strengthened gate, data health, build, Firebase deploy,
  and live verification.
- Final production inspection showed exactly one ATP and one WTA Wimbledon card. Both are
  `Grand Slam / Grass / 128 / completed / final / coverageOnly=false`; ATP is best-of-5 with
  champion Jannik Sinner and WTA is best-of-3 with champion Linda Noskova. Nordea Open remains
  a separate `WTA 250 / Clay / 32` final with champion Paula Badosa. Public health was green at
  `2026-07-29T07:55:09Z`. Browser inspection confirmed R16/QF/SF/F/Win columns on both ATP and
  WTA 500 cards and compact odds on 250 cards.

## Round H — prioritize current tournaments on the home board

- Add a failing ordering regression proving live and upcoming tournaments render before
  completed tournaments, while prestige still orders events within the same status group.
- Update the shared tournament ordering helper without changing hero eligibility or dropping
  any event from the `{hero, grid, other}` partition.
- Run focused and full web verification, deploy deliberately, inspect both ATP and WTA boards,
  and append a review with the production run evidence.

## Round H review — current tournaments first (2026-07-29)

- The stale ordering came from one shared helper sorting only by tier, so a completed Grand
  Slam outranked every live 500/250 even after its 48-hour hero linger had expired. Commit
  `54b5b35` replaces that with `live → upcoming → completed`, then applies prestige within
  each status; stable sorting still preserves producer recency for equal-status, equal-tier
  events. Hero eligibility and `{hero, grid, other}` membership are unchanged.
- Fail-first proof: the mixed-status regression received `Wimbledon, Done Thousand, Upcoming
  Five Hundred, Live Five Hundred, Live Two Fifty` before the fix and the intended current-first
  order afterward. Final verification was 185 web tests, ESLint at 0 errors / 13 existing
  warnings, a clean diff check, and a successful 21-page production build.
- Deployment `30450071486` passed quick regeneration, the strengthened pre-deploy gate, data
  health, build, Firebase deployment, live verification, both reporters, and cache persistence.
  Live browser inspection showed ATP beginning with DC Open and Mifel before Wimbledon, and
  WTA beginning with DC Open, Memphis, Axeria, and Odlum Brown VanOpen before Wimbledon.

## Round I — show reach odds for every active tournament

- Add a failing renderer regression proving a live ATP 250 with reach probabilities shows the
  same round-by-round columns as a live ATP 500.
- Replace the card's prestige cutoff with a lifecycle-and-data rule, while retaining compact
  title-odds bars for completed cards and honest empty-projection handling.
- Run the focused renderer regression and the full web test suite, then append a review with
  the verification evidence.
- Hero-week exception: keep the Grand Slam/1000 as the full-width hero, then render every
  concurrent lower-tier event underneath in the compact title-odds card rather than hiding it
  in an above-hero disclosure.

## Round I review — active reach cards and hero-week support (2026-07-29)

- `Card` now shows round-by-round reach columns for every live/upcoming event with meaningful
  reach data, independent of tier. Completed events and explicitly compact cards retain the
  title-odds bars, so a Grand Slam/1000 hero remains dominant while all concurrent events are
  visible in an `Also on tour` grid immediately beneath it.
- Fail-first proof: the live ATP 250 renderer still omitted `R16` before the change. The focused
  suite now pins both a detailed active ATP 250 and the compact hero-week exception.
- Verification passed 186 web tests, production build, and ESLint with 0 errors / 13 existing
  warnings. Local browser inspection of real data confirmed equal 588px side-by-side DC Open
  and Mifel cards, reach tables on both, Mifel's incomplete-draw warning intact, and no console
  errors.

## Round K — faster, gated production deployment (completed 2026-07-29)

- [x] Move historical Kalshi quote repair off the hourly critical path, share one strict
  75-second quick-run budget across both tours, and emit stage timings.
- [x] Reuse each tour's ESPN event sweep across live results and complete-draw acquisition
  while preserving independent best-effort fallback.
- [x] Skip documentation-only deploys; add a safely gated web-only path, required master-push
  tests, Python/npm/Next caches, and immutable Firebase tooling.
- [x] Upgrade Next.js and its lint config to 16.2.12, patch vulnerable production transitive
  dependencies, and retain both the pre-upload and live-serving verification gates.
- [x] Verify the combined draw/deploy worktree: 494 Python tests, Ruff, 186 web tests,
  TypeScript, workflow/shell checks, clean `npm ci`, zero production audit findings, ESLint
  with 0 errors / 13 existing warnings, production build, and `git diff --check`.

## Round L review — keep unsafe Kalshi prices out of the scorecard (2026-07-29)

- The failure was an hourly resurrection, not a bad gate: daily repair had degraded unsafe
  candles to `price_kind=none`, then `requote=False` rebuilt them from the occurrence-time
  snapshot cache. Every ledger upsert now sanitizes the final post-freeze merge without network
  I/O, including retained rows whose snapshots disappeared; valid morning quotes survive and a
  later daily re-quote can still upgrade a neutralized row.
- Cached regeneration neutralized 38 unsafe candles (the 36 scoreable gate failures plus two
  rows without model prices) and rebuilt the report with 1,338 valid scored matches. Both the
  complete pre-upload gate and strict source/output health pass with zero output problems.
- Verification passed 497 Python tests, Ruff, 187 web tests, TypeScript, shell/workflow checks,
  `npm ci`, a zero-finding production dependency audit, ESLint with 0 errors / 13 existing
  warnings, the 21-page production build, and `git diff --check`.

## Round M — show a meaningful tournament field by default (completed 2026-07-30)

- [x] Add renderer regressions for detailed and compact tournament cards proving players 1–16
  are visible by default, player 17 stays behind `show all`, and an event with fewer than 16
  available players renders all of them without an expansion control.
- [x] Replace the card-only five-player cutoff with the same shared 16-player default already
  used by the hero. Preserve sorting, expansion/collapse behavior, compact hero-week hierarchy,
  and naturally shorter cards once fewer than 16 players remain.
- [x] Run focused and full web tests, TypeScript, ESLint, production build, and rendered desktop
  inspection of the real ATP board; append the review. Do not push or deploy without separate
  explicit instruction.

## Round M review — show a meaningful tournament field by default (2026-07-30)

- Hero, detailed, and compact tournament views now share a 16-player default. Events with fewer
  than 16 remaining players show their full field; larger fields retain `show all` / `show less`.
- Fail-first renderer coverage proved the old five-player card cutoff, then passed for both card
  variants at the 16/17 boundary and for a seven-player remaining field without an expansion
  control.
- Verification passed 189 web tests, TypeScript, the 21-page production build, and ESLint with
  0 errors / 13 existing warnings. Rendered ATP inspection showed all 12 DC players and all 15
  Mifel players, while a larger Wimbledon card showed 16 players plus its expansion control.
- Publication was performed only after separate explicit authorization: commit to `master`, push,
  and production deployment through the guarded refresh workflow.

## Round N — honest player links and profile style radar

- [x] Add fail-first regressions proving a player name without a `profiles.json` entry renders as
  plain text, an invalid `?p=` profile URL never substitutes the tour's top player, and a valid
  profile produces a one-player 13-axis percentile radar.
- [x] Gate player and matchup links on the actual profile roster across shared match cards and
  every other player-name link surface; keep unavailable names visible but non-interactive.
- [x] Reuse the comparison page's radar axes, percentile scaling, labels, and chart component in
  the player dossier, with a clear single-player legend and graceful handling of missing metrics.
- [x] Run focused and full web tests, TypeScript, ESLint, production build, and rendered browser
  checks for Cruz Hewitt plus Jessica Pegula; append a review. Do not push or deploy without
  separate explicit instruction.

## Round N review — honest player links and profile style radar (2026-07-30)

- Match cards now receive the exported profile roster and fail closed per name: unavailable
  qualifiers remain visible as plain text, while valid dossiers and two-player style matchups
  remain linked. Player-page opponents use the same rule, and an invalid explicit `?p=` now shows
  an honest not-found panel instead of silently substituting the tour's top profile.
- Individual dossiers reuse the comparison surface's 13 axes, tour-wide percentile scalers, and
  animated radar component. Production inspection confirmed Jessica Pegula's labeled 460px radar
  without horizontal overflow; Cruz Hewitt remained visible on the ATP schedule with zero profile
  or matchup links, and his direct profile URL contained neither Sinner nor a radar.
- Fail-first coverage now pins selection, link, radar, and live-contract behavior. Final local
  verification passed 193 web tests, TypeScript, the 21-page production build, `git diff --check`,
  and ESLint with 0 errors / 13 existing warnings.
- Commits `b8af8bb` and `9668920` were pushed to `master`. Production run `30514234317` passed the
  web-only deploy path, both integrity/data-health gates, Firebase deployment, and all 9 live
  serving checks, including the new `fail-closed-links+single-radar-v1` profile contract.

## Round O — profile links in tournament cards

- [x] Add fail-first renderer coverage proving detailed reach tables and compact title-odds cards
  link players in the exported profile roster while leaving unavailable names as plain text.
- [x] Pass the profile roster through the tournament hero, grid, and concurrent-event renderers,
  and reuse one fail-closed player-name primitive without changing card sorting or expansion.
- [x] Run focused and full web verification plus rendered checks of the WTA DC Open and Memphis
  cards; append a review. Do not push or deploy without separate explicit instruction.

### Review

- Added one shared `PlayerProfileLink` primitive and used it for tournament champions, model
  favourites, focused-event projections, detailed tournament tables, compact title-odds cards,
  and existing matchup cards. Names outside `players.json` remain plain text.
- Added a fail-first server-renderer regression covering both detailed and compact cards. Focused
  tests passed (32), followed by all 194 web tests, TypeScript, production build, and lint with
  zero errors (13 pre-existing warnings).
- Rendered WTA verification found profile links for all 12 Washington DC rows and the six Memphis
  players with dossiers. The six Memphis players without dossiers (including Ma YeXin and Kristina
  Liutova) remained plain text; there were no console errors or horizontal overflow.
- Reconciled against `git log -5`: the prior profile-link and radar repair was the latest shipped
  work before this round. Publication was explicitly approved after implementation verification.

## Round P — restore deployments for unresolved official qualifier slots

- [x] Add a fail-first official-draw regression reproducing Toronto's 96-entrant/128-slot
  provider artifact with repeated unresolved `Qualifier` seats, proving every occupied seat
  remains distinct and the draw population cannot collapse downstream.
- [x] Normalize unresolved first-party draw placeholders to unique numbered slots at ingestion,
  matching the existing Wikipedia draw contract while preserving true byes, bracket order,
  seeds, and provider evidence.
- [x] Run focused official-draw, tournament-projection, bracket, and health-gate tests, then the
  full Python suite; reconcile against the latest git history and append the review. Publish the
  fix and verify a successful guarded refresh only with explicit approval.

### Review

- Reproduced Toronto's provider state as an early 96-entrant/128-slot draw: 80 named players,
  16 repeated bare `Qualifier` labels, and 32 true byes. The fail-first regression proved the
  16 seats collapsed to one identity before the parser repair.
- Official draw ingestion now turns unresolved first-party labels into unique `Qualifier 1..N`
  seat identities while preserving null byes, order, seed ownership, draw size, and evidence.
  This matches the existing Wikipedia draw contract and prevents set-backed field collapse.
- Focused verification passed 132 official-draw, tournament-status, bracket, and health tests;
  the full Python suite passed all 498 tests, and `git diff --check` passed. Reconciled against
  `git log -5`; the intervening remote commits only updated evaluation logs.
- Commit `4b114d0` was pushed to `master` after explicit approval. Production run `30665029676`
  passed Python/web CI, the live quick refresh, pre-deploy integrity and data-health gates,
  Firebase deployment, and live-serving verification.

## Round Q — familiar Canadian Masters names and full-round forecasts

- [x] Add fail-first producer coverage for the shared 2026 Canadian Masters ESPN identity,
  proving its display label is `Toronto` on ATP and `Montreal` on WTA while every data join
  continues to use `espnId`.
- [x] Replace the sponsor title at the display-name boundary and make tournament forecast tables
  show every available reach round (`R128`/`R64`/`R32` through Win), rather than discarding
  everything before R16.
- [x] Run focused and full Python/web verification plus a rendered mobile/desktop check of the
  Canadian Masters table; reconcile against the latest git history and append the review. Do not
  push or deploy without separate explicit instruction.

### Review

- Public naming now resolves at the producer's identity-aware display boundary: exact 2026
  Canadian editions render `Toronto` (ATP) and `Montreal` (WTA), later unknown editions fall
  back to `Canada`, and any sponsor title already joined by stable identity to a familiar
  archive/city alias inherits that alias without fuzzy matching or changing join keys.
- Tournament heroes and detailed cards now select from the complete ordered reach sequence,
  so any available R128/R64/R32 probabilities precede R16 through Win. Missing rounds remain
  omitted, and concurrent compact cards keep their title-only treatment.
- Fail-first regressions reproduced both issues. Final verification passed all 501 Python tests,
  all 195 web tests, TypeScript, the 21-page production build, and `git diff --check`; ESLint
  remained at 0 errors / 13 existing warnings.
- Rendered inspection showed all eight round columns fitting the 1280px desktop without page
  overflow. At 390px mobile, the document stayed 380px wide while the 620px forecast table
  scrolled inside its 314px strip, exposing early rounds first without widening the page.
  Reconciled against `git log -5`; `e81a54f` remained the latest commit before publication.

## Round R — live play owns the current-tournaments page

- [x] Add fail-first view regressions proving ordinary completed events never render on the
  overview, prestige events (Grand Slam/Finals/1000/Olympics) remain for seven days, and an
  upcoming 1000-level draw cannot take the hero while any tournament is live.
- [x] Make live events the primary surface: a live 1000 may own the hero; otherwise every live
  event stays in the detailed grid, while upcoming events move to a compact `Coming up` section.
  Only when nothing is live may an upcoming 1000-level event own the hero.
- [x] Replace completed-event hero/linger behavior with a compact `Recently finished` prestige
  section, update the web lesson with the lifecycle rule, and run focused/full web checks plus
  rendered mixed live/upcoming/completed inspection.
  Reconcile against the latest git history and append the review; do not push or deploy without
  separate explicit instruction.

### Review

- The overview now partitions lifecycle before prestige. Live events are the only primary
  cohort while play is underway; a live Slam/Finals/1000/Olympics may own the hero, otherwise
  all live events receive detailed grid cards. Upcoming draws remain compact under `Coming up`
  and may claim a hero only when no event is live.
- Ordinary completed events leave immediately. Completed Grand Slams, Tour Finals, 1000s, and
  Olympics remain as compact `Recently finished` results for exactly seven days and can never
  become the hero.
- Five fail-first lifecycle regressions reproduced the hierarchy bugs. Final verification passed
  all 197 web tests, TypeScript, the 21-page production build, and `git diff --check`; ESLint
  remained at 0 errors / 13 existing warnings.
- Rendered mixed-state inspection at 1280px showed Washington DC first as a detailed live card,
  Toronto compact under `Coming up`, and Madrid compact under `Recently finished`; ordinary
  completed Estoril was absent and the page had no horizontal overflow. Reconciled against
  `git log -5`; `e81a54f` remained the latest commit before publication.

## Round S — next scheduled matches inside live tournament cards

- [ ] Add fail-first producer and web regressions for a stable `espnId` join between tournament
  cards and scheduled matches; never attach matches by sponsor/city display-name similarity.
- [ ] Add a restrained `Next up` footer to live detailed and live supporting cards only, capped
  at three soonest-first matches with player names, round/date context, win odds, and a link to
  the full schedule. Keep upcoming and completed cards unchanged.
- [ ] Remove the redundant global upcoming-match grid from the tournament overview, then run
  focused and full Python/web checks plus rendered desktop/mobile inspection. Reconcile against
  the latest git history and append the review; do not push or deploy without explicit approval.

## Round T — full upcoming forecasts for top-tier events

- [x] Add a fail-first lifecycle regression proving that, while a lower-tier event is live, an
  upcoming Grand Slam, Tour Finals, 1000, or Olympics draw is separated from compact upcoming
  events without displacing live play.
- [x] Render those upcoming top-tier events with the complete hero-style round-by-round table
  after the live surface; keep lower-tier upcoming events compact and preserve the existing
  no-live hero behavior.
- [x] Record the generalized display rule, run focused/full web checks, and inspect the mixed
  live-plus-Toronto overview at desktop and mobile sizes. Reconcile against current git history
  and append the review; do not push or deploy without explicit approval.

### Review

- Upcoming top-tier detail is now a general lifecycle output, not a Toronto name exception:
  Grand Slams, Tour Finals, 1000s, and Olympics enter `featuredUpcoming` whenever anything is
  live. Live events remain the primary hero/grid cohort; lower-tier future events remain compact.
- The overview renders every featured upcoming event with the same complete forecast surface as
  a hero: player ratings, every available reach round, sortable columns, and the full-field
  expansion. When no event is live, the existing upcoming-top-tier hero behavior is unchanged.
- The fail-first mixed-lifecycle regression failed on the missing `featuredUpcoming` contract,
  then passed for all four top-tier categories while also proving an upcoming 250 stays compact.
  The coverage invariant now includes every lifecycle surface so the new partition cannot drop
  an event. Final verification passed all 202 web tests, TypeScript, the 21-page production build,
  and `git diff --check`; ESLint remained at 0 errors / 13 existing warnings.
- Rendered against the current production ATP data, the 1280px view kept DC/Los Cabos first and
  showed Toronto afterward with R128 through Win. At 390px, Toronto stayed in its 348px panel and
  its 620px table scrolled inside a 314px strip. The separate live-card grid retains a pre-existing
  min-content overflow on mobile; the new Toronto surface did not cause or enlarge it. Reconciled
  against `git log -5`; `7ff211d` remains the latest commit. Nothing was committed or deployed.

## Round U — next scheduled matches inside live tournament cards

- [x] Preserve each scheduled row's stable `espnId` in the web export and add fail-first producer
  and view regressions proving cards never join matches by sponsor/city display name.
- [x] Add a compact live-card `Next up` footer capped at three soonest-first matches, with
  round/date, player names, model odds, profile links, and a full-schedule link. Keep upcoming and
  completed cards unchanged and remove the redundant global six-match grid.
- [x] Run focused and full Python/web checks, inspect the rendered desktop board, reconcile current
  git history, and append the review. Do not commit or deploy without explicit approval.

### Review

- `upcoming.json` now carries the same provider identity already present in the live schedule
  source. `matchesForTournament` requires an exact non-null `espnId` on a live card, preserves the
  producer's soonest-first order, and caps the result at three; missing identity safely withholds
  the footer instead of guessing from names.
- Both the hero and grid/compact card renderers share one small footer. The old cross-tournament
  `Up next` grid was removed, so each matchup appears once in its event context and `/schedule`
  remains the complete board. Upcoming and completed event cards do not receive the footer.
- Fail-first regressions reproduced the missing identity export and the unsafe name-join case.
  Final verification passed all 502 Python tests, all 202 web tests, TypeScript, the 21-page
  production build, and `git diff --check`; ESLint remained at 0 errors / 13 existing warnings.
- The regenerated ATP/WTA artifacts carried IDs through correctly. At 1280px, both live ATP cards
  showed three-row footers within their 588px cards, retained equal density, and introduced no
  horizontal overflow. A rendered-text pass also caught and fixed glued `Player Avs Player B`
  accessibility text. Reconciled against `git log -5`; `7ff211d` remains the latest commit.

## Round V — WTA Toronto official-draw parser repair

- [x] Add a fail-first official-draw regression for WTA PDF rows whose slot number and entry code
  are glued together (the current Toronto artifact contains `124WC`).
- [x] Accept only recognized glued entry codes while preserving the parser's contiguous bracket
  geometry and evidence checks; confirm the current 2026 Toronto PDF reconciles all 96 ESPN players.
- [x] Run focused draw and health tests plus the full Python suite, run `git diff --check`, reconcile
  current git history, and append the review. Do not commit, push, or deploy without explicit approval.

### Review

- The failed scheduled refresh reached the intended pre-deploy gate because Toronto had only a
  coverage shell. Its official WTA PDF was otherwise complete, but extracted slot 124 as `124WC`;
  the parser required whitespace after every slot number and discarded the 128-slot geometry.
- `_slot_line` now permits a missing number/body gap only when the body begins with one of the
  existing recognized entry codes. The contiguous-slot and player/date evidence contracts remain
  unchanged, so arbitrary numbered prose cannot become a draw row.
- The regression failed before the parser change and passed afterward. A fresh in-memory replay
  against WTA source 806 and ESPN event `421-2026` parsed 96 entrants in a 128-slot bracket and
  reconciled all 96 live-field players with no unmatched names.
- Final verification passed all 99 focused draw/health tests, all 503 Python tests, and
  `git diff --check`. Reconciled against `git log -5`; `d58ea3e` remains the latest commit. Nothing
  was committed, pushed, or deployed.

## Round W — search discovery and canonical SEO

- [x] Add fail-first SEO contracts for the complete indexable route set, per-page canonical URLs,
  a permissive production `robots.txt`, and an XML sitemap that excludes the internal health page
  and legacy `/upcoming/` redirect.
- [x] Implement Next static metadata routes plus canonical and WebSite identity metadata, keeping
  `/health/` and `/upcoming/` noindexed and making `/upcoming/` canonicalize to `/results/`.
- [x] Extend the post-deploy verifier to guard the live robots/sitemap/canonical contract, then run
  focused and full web checks, inspect the exported files, reconcile current git history, and
  append the review. Do not commit, push, deploy, or submit Search Console without explicit approval.

### Review

- Next now statically exports a permissive `robots.txt` that advertises the production sitemap and
  a `sitemap.xml` containing all 16 indexable routes exactly once. The internal `/health/` route and
  noindexed legacy `/upcoming/` redirect are excluded; `/upcoming/` canonically points to `/results/`.
- Every indexable page emits an absolute self-canonical URL on the Firebase origin. The root also
  publishes consistent DEUCE application identity and `WebSite` JSON-LD for search-engine site-name
  discovery. Existing route titles, descriptions, Open Graph data, and noindex rules are preserved.
- The shared route inventory now drives the sitemap plus local/live route verification. The live
  verifier checks robots MIME/directives, exact sitemap membership/origin, and every self-canonical.
  A negative control against the still-unmodified production site failed exactly those two new
  checks while the other nine checks passed, proving the new guard bites before deployment.
- Fail-first coverage failed on the missing metadata routes/helpers, then passed all 26 focused
  tests. Final verification passed all 210 web tests, TypeScript, the 23-route static production
  build, exported-file inspection, and `git diff --check`; ESLint stayed at 0 errors / 13 existing
  warnings. Reconciled against `git log -5`; `d34ab0c` remains the latest commit. Nothing was
  committed, pushed, deployed, or submitted to Search Console.

## Round X — Google Search Console ownership verification

- [x] Add the user-issued Google verification token through the root Next metadata contract and
  pin the exact value in a focused regression.
- [x] Build and inspect the exported homepage, extend the post-deploy verifier to require the exact
  live token, and prepare the scoped `master` release. Do not attempt Search Console UI actions on
  the user's behalf.

### Review

- The user-issued token is part of the root Next metadata contract, so every static build emits the
  exact `google-site-verification` tag in the homepage `<head>` without adding a tracking script.
- The post-deploy verifier now extracts and requires the exact token. Its negative control against
  the current pre-release production site failed only the new ownership check while the other 11
  serving checks passed, proving a missing or stale verification tag will block a green release.
- Fail-first tests reproduced both missing contracts, then passed. Final verification passed all
  213 web tests, TypeScript, the 23-route static build, exact exported-HTML inspection, and
  `git diff --check`; ESLint remained at 0 errors / 13 existing warnings. Reconciled against
  `git log -5`; `edfc3d5` remained the latest commit before publication.

## Round Y — WTA 125 live-result policy leak

- [x] Add fail-first regressions proving ESPN live rows are classified through stable `espnId`
  identity, excluded from the model when their resolved tier is WTA 125, and retained for all
  other WTA tiers without removing their board/draw inputs.
- [x] Stamp the resolved live-event tier before source merge, enforce `INCLUDE_WTA_125=False` on
  that ingestion path, and expose a zero-WTA-125 model-row count in `meta.json`; extend the
  pre-deploy output gate so this policy leak cannot ship again.
- [x] Reproduce the July-19 rollover against the live ESPN payload, run focused and full Python
  checks plus `git diff --check`, reconcile current git history, and append the review. Do not
  commit, push, or deploy without explicit approval.

### Review

- The failed run was not an upstream truncation: ESPN's WTA endpoint mixes tour events with WTA
  125s, and the rolling live overlay bypassed `INCLUDE_WTA_125=False`. At the August 3 UTC
  rollover, July 19 left the 14-day query window and five 31-match events disappeared together,
  producing the net `128827 -> 128703` drop.
- The legacy name-keyed tier cache now resolves through the append-only event registry to stable
  `espnId`. Known WTA 125 and unclassified live results are withheld from model state, while their
  rows remain identity hints through de-duplication so eligible stable-source copies keep the id;
  raw live inputs remain available to the tournament board and draw pipeline.
- `meta.json` now audits final WTA-125 rows plus excluded known/unknown live rows. The pre-deploy
  gate requires population schema v2, requires the audit fields, blocks any nonzero WTA-125 model
  count, and reports unclassified exclusions as an advisory. Intentional population changes reset
  run-over-run count comparison only across the explicit version boundary; comparison resumes on
  the next run instead of weakening the existing drop threshold.
- A real July 19 replay classified 278 completed WTA rows: 124 WTA 125 and 31 unclassified rows
  were withheld, while 123 rows from four WTA tour events remained eligible. A production-shaped
  all-tour quick refresh completed; WTA exported 128605 eligible matches with `wta125Matches=0`
  and 93 current live WTA-125 rows excluded. The complete pre-deploy integrity gate passed.
- Fail-first coverage reproduced all four missing contracts. Final verification passed all 508
  Python tests and `git diff --check`. Reconciled against `git log -5`; `a766cf2` remains the
  latest commit. Verification-only forecast/Kalshi log mutations were removed. Nothing was
  committed, pushed, or deployed.

### Review addendum — cached model-state compatibility

- A final release-risk audit found that the quick path could clean the current match frame while
  reusing ratings walked over population v1, then label the export v2. `predictor.pkl` now carries
  its own match-population version; the quick guard rejects missing/mismatched versions and forces
  a full rebuild, while `meta.modelPopulationVersion` lets the pre-deploy gate require exact
  model/data parity.
- Both real legacy ATP/WTA caches were rejected and self-healed through full rebuilds. Their new
  predictors and exports report population v2, WTA still contains zero WTA-125 model rows, and the
  complete integrity gate passes. Final verification after this added state guard passed all 510
  Python tests and `git diff --check`; generated forecast-log mutations were removed. Nothing was
  committed, pushed, or deployed.

## Round Z — publish WTA population fix

- [x] Confirm the intended worktree scope, clean diff, authenticated GitHub remote, current
  `master`, and the push-triggered production workflow.
- [x] Stage only the Round Y fix, tests, and durable project notes; commit directly to `master`
  with a scoped fix message as explicitly authorized.
- [x] Push `master`, monitor the complete refresh workflow through deploy and live verification,
  confirm the original match-count alert is absent, document unrelated remaining health
  advisories, and append the release review.

### Review

- Committed the scoped fix as `9c17a08` (`fix(data): enforce WTA live population policy`) and
  pushed `master`, triggering production run `30778009052`. Both reusable test jobs passed; the
  refresh job completed successfully in 6m56s.
- CI restored the legacy population-v1 predictors, the new compatibility guard rejected both,
  and quick mode performed the intended one-time full ATP/WTA rebuild. The pre-deploy integrity
  gate passed, Firebase deployed, the serving checks passed, both health reporters completed, and
  the migrated cache was saved for subsequent quick runs.
- Live WTA metadata reports 128610 matches, `matchPopulationVersion=2`,
  `modelPopulationVersion=2`, `wta125Matches=0`, 93 excluded WTA-125 live matches, and zero
  unclassified exclusions. The original `meta.matches dropped` failure is absent.
- The shared data-health issue #14 remains open only for two unrelated tournament-board
  advisories (Axeria had not flipped live; the below-500 VanOpen results were not joining). Those
  make the health freshness subcheck advisory-red while all 11 serving/contract checks and the
  deploy-health reporter pass; they were not folded into this population-policy release.

## Round AA — separate WTA model population from board lifecycle evidence

- [x] Add fail-first regressions proving policy-excluded WTA live results remain absent from the
  rating/model dataframe but are present in an event-facing view, and that a final in that view
  makes the exported card completed with the real champion rather than stale-upcoming.
- [x] Preserve the exact post-dedup policy-excluded rows as event-only evidence and use the
  augmented view only for tournament projection and independent event coverage. Keep model
  training, profiles, fixtures, metadata counts, and the zero-WTA-125 gate on the eligible view.
- [x] Rebuild the real WTA event artifacts and confirm Axeria, VanOpen, and Palermo complete with
  their recorded finals; run focused/full Python checks, the integrity gate, `git diff --check`,
  and reconcile current git history. Do not commit, push, or deploy without explicit approval.

### Review

- The WTA population-policy fix correctly removed WTA 125 results from rating state, but the
  exporter reused that same filtered dataframe for tournament cards and independent event
  coverage. It therefore erased the only lifecycle evidence for Axeria and VanOpen even though
  ESPN's raw live file contained both completed draws and finals.
- `merge_sources()` now preserves the exact post-dedup excluded partition as a private event-only
  sidecar. `event_match_view()` cleans and joins that evidence only at the event export seam;
  training, profiles, fixtures, model metadata, and the zero-WTA-125 population invariant still
  consume the unchanged eligible dataframe.
- A production-shaped WTA quick export kept 128605 eligible model matches and projected Axeria,
  VanOpen, and Palermo as completed with their recorded champions (Laura Samson, Taylah Preston,
  and Francesca Jones). All three coverage records carry their final evidence. Both normal health
  and `--gate` report zero output problems.
- Fail-first coverage reproduced the missing producer/view contracts. Final verification passed
  158 focused tests, all 514 Python tests, and `git diff --check`. Reconciled against current
  `master` (`43662db`); the verification-only WTA forecast-log append was removed. Nothing was
  committed, pushed, or deployed.

## Round AB — reconnect Iasi after the ESPN result window expires

- [x] Add fail-first regressions for the August 4 rollover: the stable `Iasi` result group has no
  `espnId`, its final is discarded for the upstream 2029 date typo, and the cached official draw
  is keyed as `874-2026`; date/player/real-match evidence must recover that identity without a
  name-similarity join.
- [x] Share that evidence-derived identity between tournament projection and independent event
  coverage so both produce one completed WTA 250 card for `874-2026`, with the missing final
  reported honestly instead of emitting an id-less generic coverage shell that blocks deploy.
- [x] Reproduce the expired-live-overlay state against the real WTA inputs, run focused/full
  Python checks plus the pre-deploy integrity gate and `git diff --check`, reconcile current git
  history, and append the review. Do not commit, push, or deploy without explicit approval.

### Review

- Production run `30875441383` crossed the UTC date boundary and ESPN's rolling WTA payload fell
  from ten events to nine. Iasi disappeared from the live overlay; the stable feeds still carried
  its main draw only through the semifinals because the fresh final is mistyped as `2029/7/20`
  and correctly rejected. The remaining short `Iasi` group had no `espnId`, so it could not find
  the retained `874-2026` draw/calendar and the coverage gate blocked its generic shell.
- `cached_draw_identity_aliases()` now proves an id-less result group against ID-keyed complete
  draws using overlapping observed dates, at least three shared real players, and at least two
  shared first-round matchups. Tournament projection and independent coverage consume the same
  derived aliases. Names never participate in the join, and ambiguous evidence remains id-less.
- The real expired-overlay replay resolved Iasi from 32 shared players and 16 shared matches;
  overlapping Nordea was rejected despite 13 shared players because only one match agreed. Iasi
  exported exactly once as completed, WTA 250, Clay, key `espn:874-2026`, and not coverage-only.
  Its genuinely missing final/champion remained the intended advisory rather than a blocker.
- Fail-first checks reproduced both missing contracts, then 34 focused tests and all 512 Python
  tests passed. The pre-deploy integrity gate passed with only the two existing Axeria/VanOpen
  advisories, and `git diff --check` passed. Reconciled against current production `master`
  (`43662db`). Nothing was committed, pushed, or deployed.

## Round AC — publish August 4 WTA data-health fixes

- [x] Confirm the combined release scope contains only the WTA125 lifecycle-evidence fix, the
  Iasi expired-overlay identity fix, their regressions, and durable project notes; verify GitHub
  authentication and exact synchronization with production `master`.
- [x] Run the complete Python suite and pre-deploy integrity gate, stage the explicit release
  files, commit directly to `master`, and push the production trigger as authorized.
- [x] Monitor the production workflow through deploy and live verification, confirm issue #14's
  Axeria/VanOpen findings are absent, and append the release review.

### Review

- The scoped data fix shipped as `83e3b3e` (`fix(data): recover WTA tournament lifecycle
  evidence`). Its first workflow stopped before refresh because local verification had omitted
  CI's Ruff step; two new test import blocks violated `I001`. The deterministic import-only fix
  shipped as `c6d6f91` after repository-wide Ruff, all 514 Python tests, and the pre-deploy gate
  passed locally.
- Production run `30880774288` completed successfully in 7m48s: both reusable test jobs passed,
  quick ATP/WTA export completed, the integrity gate passed, the static site built, Firebase
  deployed, and the live serving, data-health reporting, deploy-health reporting, and cache-save
  steps all completed.
- Direct live JSON verification shows Axeria completed with Laura Samson over Kaitlin Quevedo,
  VanOpen completed with Taylah Preston over Maddison Inglis, and Palermo completed with
  Francesca Jones over Fiona Ferro. The latest issue #14 report contains neither original
  Axeria nor VanOpen finding.
- Issue #14 remains open for newly surfaced advisory state: ATP Toronto/DC currently appears as
  overlapping identities with an unresolved tier, and Iasi is now correctly one completed
  `874-2026` event but its upstream-corrupted final remains unavailable. Those advisories make
  live health `ok=false`; the deploy itself and exact begun-event membership verification passed.

## Round AD — resolve issue #14 tournament data-health advisories

- [x] Add fail-first regressions for the ATP same-season rematch collision: two matches with the
  same ordered players and score but different rounds/events must both survive de-duplication, so
  the Washington final keeps its stable id and flips the `888-2026` card out of upcoming.
- [x] Recover only strongly-proven corrupt final years: a far-future final may inherit the unique
  season of its source-native event only when its two players are exactly the two semifinal
  winners and the corrected date fits the tournament window; all ambiguous future rows remain
  dropped. Prove the Iasi final/champion is restored without weakening the future-date guard.
- [x] Resolve tournament tiers through stable `espnId` between current-edition archive evidence
  and legacy name-keyed fallbacks, and pass that identity through live/upcoming cards, coverage,
  and scheduled match output so Toronto remains Masters 1000 after a sponsor-title change.
- [x] Stop the rename heuristic from merging overlapping cards whose distinct stable ids already
  prove distinct events, while retaining the id-less rename detector and duplicate-id invariant.
  Rebuild against the current ATP/WTA inputs; run focused tests, Ruff, the full Python suite,
  normal health, the pre-deploy gate, and `git diff --check`; append the review. Do not commit,
  push, or deploy without explicit approval.

### Review

- Washington's August final repeated the exact players and 7-6 6-4 score of their February
  Delray match. The merge's year-wide key collapsed them before projection and transferred
  `888-2026` to the wrong row. Round-aware de-duplication now preserves distinct rematches while
  treating a missing round as a wildcard only when the source copies prove one unambiguous round.
- Correcting that key restores genuine historical matches, so match population version 3 forces
  cached predictors to rebuild once instead of relabelling version-2 rating state. The exact quick
  migration rebuilt both tours locally and exported model/data population parity at version 3.
- A far-future final year is now repaired only inside one raw source when exactly one season has
  the final's two players as its two semifinal winners within seven days. The real Iasi row became
  2026-07-20; unrelated or ambiguous future rows still reach the existing corruption drop.
- Tier resolution now carries `espnId` through result cards, released-draw cards, coverage shells,
  and scheduled match output. Toronto resolves `421-2026` through the registry to the cached
  sponsor-title tier. The overlap heuristic likewise defers to two distinct stable ids while its
  id-less rename fallback and duplicate-id invariant remain intact.
- Current-data replay exports Toronto live/Masters 1000, Washington completed/ATP 500 with Taylor
  Fritz over Rafael Jodar, and Iasi completed/WTA 250 with Mayar Sherif over Paula Badosa. Normal
  health reports zero problems; the pre-deploy gate, Ruff, `git diff --check`, 177 focused tests,
  and all 521 Python tests pass.

### Production follow-up

- [x] Reproduce the post-deploy one-day ATP `Masters` fragment, fold it into Toronto only on
  inclusive date overlap plus shared real-player/match evidence, and retain negative controls for
  concurrent, adjacent, and ambiguous events. Re-run the focused/full gates and deploy the fix.

### Production follow-up review

- The first `6dff794` deploy passed every blocking gate but its post-deploy sentinel caught a
  transient, one-day id-less ATP card named `Masters`. It shared Toronto's players/matches but the
  producer required two overlap days, so it escaped coalescing and fell back to generic `ATP Tour`.
  The provider corrected itself before local re-download, proving this needed a replay regression
  rather than a source-name exception.
- Commit `51e16a8` makes observed date overlap inclusive: an id-less one-day fragment joins exactly
  one stable-id event only with at least three shared real players and an exact main-draw matchup.
  Same-day groups with the same players but no shared matchup, concurrent disjoint fields,
  qualifying placeholders, and ambiguous multi-id matches remain separate. No name participates.
- Ruff, the focused coalescing tests, all 522 Python tests, `git diff --check`, the pre-deploy gate,
  and a normal two-tour health report passed locally. Production run `30886506358` passed both CI
  jobs and every refresh/build/Firebase/live-verification/report/cache step in 11m38s.
- Direct public-JSON verification at `2026-08-04T07:24:13Z` reports health `ok=true`, zero ATP/WTA
  source or output problems, and model/data population parity at version 3 (ATP 284,016; WTA
  128,832). Toronto is the sole `421-2026` live Masters 1000 card; Washington, Axeria, VanOpen, and
  Iasi are completed with their recovered champions. Issue #14 closed automatically at 07:29Z.

## ESPN live overlay 403 — stale ATP board (2026-08-06)

Zverev lost Toronto/Montreal R32 on 2026-08-05 (Griekspoor 6-7 6-2 6-4) but still ships at 21%
title odds. ATP `date_max` froze at 2026-08-04; WTA stayed current only because its own daily
stats scraper backfills it, which masked a two-tour outage.

Root cause: ESPN's `site.api.espn.com` edge began 403-ing the pipeline's
`User-Agent: Mozilla/5.0 tennis_model` between run `30898710522` (08-04 10:00Z, 129 rows) and
`30960020388` (08-04 23:27Z, 0 rows). Verified: that host 403s *any* custom UA and only admits
curl's default; `site.web.api.espn.com` serves every UA. It went unseen for ~13 refresh runs
because `fetch_events()` swallows all 27 per-query exceptions and returns `[]`, so
`download_live()` prints the benign "no completed matches found" — identical to a quiet day —
and `if not df.empty:` leaves the stale `live.csv` in place.

- [x] Point `SCOREBOARD` at `site.web.api.espn.com` (verified end-to-end: ATP 0 -> 183 completed
      rows through 08-07, Zverev/Griekspoor and Van De Zandschulp/Medvedev both present).
- [x] Make the fetch loud: have `fetch_events()` distinguish "every query failed" from "nothing
      completed", and `download_live()` report a transport failure instead of an empty day.
- [x] Gate coverage. Planned as a new per-live-bracket invariant, but building it surfaced an
      existing equivalent — `HEALTH_MAX_LIVE_EVENT_AGE_DAYS`, on the same `end` field, from
      `772e5d4`. It did not fire because it is off by one against its own stated rationale
      ("a genuine in-progress event is never 3 days idle") and tolerated exactly 3. Tightened
      3 -> 2 and rewrote the message, which asserted a cause the gate cannot observe, rather
      than shipping a second predicate at a different threshold.
- [x] Tests: `test_health.py` for the stalled-feed case at the tier that blocks; `test_live_parse.py`
      for all-queries-failed, single-bad-query, genuinely-empty, and the host lock. Both new tests
      verified to fail against the pre-fix code. Fires on exactly Toronto + WTA Warsaw across both
      shipped 08-07 payloads and nothing else.
- [x] Full Python suite + Ruff, then deploy and verify the recovered board drops Zverev.

### Review

- `d09cea0` deployed via run `31144695662` (tests 55s/51s, refresh 15m59s, all green). Live
  verification at `2026-08-07T03:47:24Z`: ATP `dataThrough` 08-04 -> **2026-08-07**, `result_age`
  3d -> **0d** on both tours, health `ok=true` with zero source and output problems, 284,162
  matches. Toronto now reads 25 alive of 96 with `end=2026-08-07`; **Zverev and Medvedev are off
  the board.** The reported symptom is gone.
- The host swap was the whole repair — 28/28 queries were failing, so nothing downstream was
  wrong. Worth noting the 403 reproduces from a laptop too, so this was never CI-specific and a
  local check would have caught it at any point in the three days.
- Deliberately did NOT add the per-live-bracket invariant I planned. `HEALTH_MAX_LIVE_EVENT_AGE_DAYS`
  already asserted it on the same `end` field; a second predicate at a different threshold would
  have been two gates disagreeing about one question. Tightening the existing one 3 -> 2 makes it
  match the rationale its own commit gave.

### Follow-up found while verifying — withdrawals never eliminate anyone

Felix Auger-Aliassime is now the Toronto **favourite at 14.3%**, and he withdrew before hitting a
ball (back injury in practice, ~2h before his opener on 08-05). This is a DIFFERENT root cause
from the stale feed and survived the fix:

- Eliminations are derived from completed matches, i.e. from losses. A player who withdraws never
  produces a loser row, so nothing can ever eliminate them and they stay alive forever.
- The bracket's ordered draw comes from the official ATP PDF (`drawSource: atp`, `421`) published
  before the withdrawal; his `R128` slot is a bye and his `R64` vs Titouan Droguet still carries
  `winner=None`. Droguet meanwhile advanced on the walkover and has already played round 3.
- The signal to fix it is present and already downloaded: ESPN's field for `421-2026` lists 96
  players and FAA is **not among them**, nor among the 72 eliminated. So "in the ordered draw but
  absent from the live field" is derivable today.
- Both gates are blind to it. The stale-live check now passes (`end` is current), and nothing
  asserts that a bracket's alive set is a subset of the live field. That invariant is the gate
  half of this fix.

- [x] **Stopgap deployed**: `config.EVENT_WITHDRAWN_PLAYERS` (tour -> ESPN edition id -> names)
      folds into `eliminated` in `project_tournament` before the draw is folded, so `advance_slots`
      hands the opponent their walkover instead of stranding the slot. Auger-Aliassime is the only
      entry. An override matching nobody prints a warning rather than no-op'ing silently — the
      failure shape that started this whole round. Not the mechanism, by design.
- [ ] Replace the hand-maintained list with the derived signal: ESPN already drops a withdrawn
      player from the event field, so "in the ordered draw but absent from the live field" needs
      no config. Decide whether that is safe on its own (a field that briefly under-reports would
      eliminate real players) or wants corroboration from the opponent having advanced.
- [ ] Gate half: a bracket's alive set must be a subset of the live field, with a test. Neither
      existing gate sees this class — the stale-live check passes because `end` is current.
- [ ] Unrelated, found on the way: `EVENT_DISPLAY_NAME_OVERRIDES` has ATP `421-2026` -> "Toronto"
      and WTA `421-2026` -> "Montreal", but the 2026 editions are men's Montreal / women's
      Toronto. The two are swapped, and the table's own comment notes the Canadian Masters
      rotates cities. Venue feeds altitude/context features, so confirm before changing.

### Stopgap deploy verified — and it is only half the fix

Run `31146447623` green (tests 49s/43s, refresh 17m58s). Live at `2026-08-07T04:18:13Z`:
health `ok=true`, zero problems both tours. Toronto 25 -> **24 alive**, Auger-Aliassime off the
board, Arthur Fils inherits the favourite slot at 14.9%. The title race is correct.

The BRACKET panel is not, and this is pre-existing rather than caused by the stopgap. Shipped
`brackets.json` still carries `R64: Titouan Droguet vs Felix Auger-Aliassime, winner=None`.
`bracket_rounds` is a results-JOINED forward fold (`sim/bracket.py:145`): two real players with no
result row between them are "pending" and advance `None`, so the walkover never resolves and the
whole path below it dies. Droguet's three real matches are absent from the bracket view:

    2026-08-03  R64  Droguet d. Luca Van Assche   6-4 2-6 7-6
    2026-08-06  R32  Droguet d. Jaime Faria       7-6 6-2
    2026-08-06  R16  Brandon Nakashima d. Droguet 4-6 6-2 7-5

So `project_tournament` (odds) and `bracket_rounds` (draw display) disagree about who is alive.
The stopgap only taught the first one about withdrawals. Fix is small and contained — give
`bracket_rounds` the withdrawal set and let a pairing with exactly one withdrawn side resolve to
the opponent — but it is a second decision about the same mechanism, so it belongs with the
"how to go forward" call rather than in another hotfix.

- [x] Teach `bracket_rounds` about withdrawals so the draw view and the odds agree. (a8f7dd7 — and
      the answer turned out to be a lucky-loser substitution, not a walkover.)

## Complete the withdrawal fix + sweep for other breakage (2026-08-07)

### 1. The withdrawal fix was not only incomplete, it was modelling the wrong event

Chasing the missing bracket path showed the stopgap's premise was wrong. Droguet was never
awarded a walkover: Auger-Aliassime withdrew BEFORE his first match, so the tour admitted a
LUCKY LOSER — Jaime Faria — who played the match and lost it 7-6 6-2. Recording a walkover
would have invented a match that never happened and erased one that did. Both cases are real
(pre-first-match withdrawal -> replacement; mid-event -> walkover), so the config now maps
`withdrawn -> replacement or None` and the two paths differ:

- [x] Replacement named: the slot is SUBSTITUTED in `resolved_draw_slots`, so the real result
      joins and the replacement is judged on their own results. `or slot` on the lookup, since
      a walkover entry maps to None and must not blank the slot into a bye.
- [x] No replacement: unchanged walkover handling — eliminated, and `bracket_rounds` resolves
      the pairing to the opponent with score `W/O`, shipped UNPRICED (a model prob for a match
      nobody played would flag an awarded walkover as an `upset`).
- [x] `project_upcoming` reads the same helper, so a withdrawal between draw release and first
      ball is handled identically pre-start.
- [x] The "matched nobody" warning had to change with it: after a substitution the withdrawn
      player is legitimately absent from the final field, which is indistinguishable from a
      name that matched nothing. Now tracks actual hits against the pre-substitution draw.
- [x] Verified on the real draw: R64 now reads `Droguet d. Faria 7-6 6-2`, R32 `Nakashima d.
      Droguet 4-6 6-2 7-5`. Auger-Aliassime is absent entirely. He never played.

### 2. WTA's fresh-overlay freshness gate has been dead for three weeks

`fresh_age_days = -1078` against a 14-day limit, reported `ok`. The overlay still carries the
Iasi final as `2029/7/20` — the SAME corrupt row as the 2026-07-25 incident. Age is
`now - max`, so one future row pins it negative and the freeze alarm can never fire. The
merged `future_dates` check could not cover it either: it reads the population AFTER
`_drop_impossible_dates` strips the row, so it never sees a bad row in a source file.

- [x] `fresh_date_max(tour, now)` excludes rows beyond the credible horizon -> WTA now reports
      its true newest result (2026-08-03, 4d) instead of a date in 2029.
- [x] New `fresh_future` check names the corrupt row, so fixing the age signal does not just
      hide it. Advisory only (`--gate` is output-integrity), and WTA's fresh alarm stays
      shadowed because its stats overlay is current — so this alerts without blocking.

### 3. The alias proposer reds its own run and buries the branch

The 08-03 weekly run produced two genuine falsifier-surviving proposals, pushed the branch,
then died: `GitHub Actions is not permitted to create or approve pull requests`. `set -e` made
that exit 1, breaking the script's own documented contract that every branch exits 0, and the
pushed branch `alias-proposer/30807596234` has sat unnoticed since.

- [x] Fall back to a `::warning::` naming the compare URL, and exit 0. Proposals are only
      unannounced when this happens, never lost. Test asserts it stays green, still never
      calls `gh pr merge`, and names the branch.
- [x] **Needs the owner, not code**: Settings -> Actions -> General -> "Allow GitHub Actions to
      create and approve pull requests" is off (`can_approve_pull_request_reviews: false`).
      Until it is on, the proposer can push but not open the PR. The two proposals waiting on
      `alias-proposer/30807596234` are Digvijaypratap Singh -> Digvijay Pratap Singh and
      Christopher Oconnell -> Christopher O'Connell.

## Clear the remaining live-round backlog (2026-08-07)

Everything still open at the tail. The older unchecked boxes further up this file belong to
rounds that closed with their own Review sections — this is an append-only log, not a queue.

- [x] **Toronto/Montreal display labels were swapped.** ATP `421-2026` read "Toronto" and WTA
      `421-2026` read "Montreal"; 2026 is men's Montreal (IGA Stadium) / women's Toronto
      (Sobeys Stadium). ESPN cannot arbitrate — it reports "Toronto, Canada" for BOTH tours
      under the shared id, which is why the override table exists at all. The provider ids
      already agreed with the corrected labels (WTA 806 IS the Toronto edition). An existing
      test asserted the inverted pair, so it was pinned wrong rather than unpinned; updated
      with the evidence and a warning that the cities swap every year.
- [x] **Gate half: a drawn entrant the feed no longer lists.** `drawnNotInField` is derived in
      the PRODUCER, not the gate, because the two sides are only comparable after
      `_reconcile_draw_names` — a gate re-deriving it from raw files would rediscover exactly
      the spelling noise that already resolved. Tier-aware, so a Masters board blocks. Guarded
      against a feed that under-reports (a short field indicts nobody), since wrongly removing
      a REAL player is worse than the bug it chases. Absent key reads clean, so a build from
      before this ships does not fail the gate.
- [x] **Regression I caused and the guard for it.** Editing `open-alias-pr.sh` dropped its
      executable bit (100755 -> 100644) and the very dispatch meant to prove the PR fix worked
      died with exit 126, "Permission denied". Nothing local catches this: it still runs under
      `bash x.sh`, and `git diff` shows only the content change. Restored, and a test now
      discovers which scripts a workflow invokes WITHOUT an interpreter and asserts their git
      index mode — `open-alias-pr.sh` is the only one, the rest run as `bash <path>`.

### Deliberately not done

- The hand-maintained withdrawal list stays. `drawnNotInField` now turns that class from a
  silent three-day wrong board into an alert on the next refresh, and adding the config entry
  after it fires takes a minute. Deriving the substitution automatically is the part that can
  go wrong in the dangerous direction — a draw name the feed spells differently is
  indistinguishable from a genuine withdrawal by absence alone, and guessing wrong deletes a
  live player from the board. Detection automated, mutation still explicit and auditable.

### The new check earned its keep within one refresh

`drawnNotInField` shipped at 18:13Z and immediately flagged a THIRD instance nobody had
looked for: WTA Warsaw carried `Jeline Vandromme`, who never played a match there. Three
independent signals agree it is a substitution, not a spelling split — she has no result row
anywhere in the event; `Marcelina Podlinska` is the only name in the feed's field absent from
the draw; and Podlinska's single match was against `Vendula Valdmannova`, the exact occupant
of the slot adjacent to Vandromme's. Recorded as `961-2026: {Vandromme: Podlinska}`.

Worth noting what this says about the deliberate no-auto-derivation call above: the evidence
that made this safe to resolve was the ADJACENCY agreeing, not the absence. Absence alone had
two readings and picked the right one only because a human checked which. That is the argument
for keeping detection automatic and mutation explicit, and it survived contact with a real case.

## Withdrawal detection, automated (2026-08-07)

The hand-maintained list is gone; `EVENT_WITHDRAWN_PLAYERS` now ships EMPTY and
`_derive_withdrawals` works it out from evidence. Checked against both real cases with the
table empty: it reproduces `Auger-Aliassime -> Jaime Faria` (Toronto) and
`Jeline Vandromme -> Marcelina Podlinska` (Warsaw) exactly.

What changed my mind about doing this at all. I argued twice that absence was too ambiguous
to act on — a name the draw and the feed spell differently looks identical to a withdrawal.
That is still true, and it is why the rule is NOT absence. It is **the replacement plays the
match the vacated slot owed**: seat a candidate in the slot, fold the real draw, and see
whether a SCORED result joins. That is the same three-way agreement I checked by hand for
Warsaw, and it is decidable from data the pipeline already has.

The ambiguity I was worried about turns out not to need resolving. If the newcomer is a
genuine lucky loser, the slot is theirs. If it is the same person spelled two ways, the feed's
spelling is the one the results already use — so substituting is right under BOTH readings,
and the board is correct either way. (Live data confirms both happen: WTA 1067 derived
`Ye-Xin Ma -> Ma YeXin`, which is a spelling split, not a withdrawal.)

Guards, each earning its place against real data:
- A scored match is required. Round-0 bye advancement sets a winner too and proves nothing.
- Exactly one corroborating candidate, or it stays unresolved. Never pick between two.
- `MAX_DERIVED_WITHDRAWALS = 4`: above that, derive nothing. Run against the live feed with
  raw (unreconciled) names, ATP 304 showed 13 "absences" that were all diacritics — Molčan,
  Báez, Cinà — and the guard produced ZERO derivations, which is the whole point.
- `drawnNotInField` now reports only the residue derivation could not explain, so a resolved
  withdrawal is no longer a permanent red, and using the override is not either.

- [x] Replace the hand-maintained list with the derived signal.
- [x] Keep the override as an escape hatch for genuinely undecidable cases.

## Deployment health: Challenger activity dates and verifier failures (2026-08-08)

Root cause found: the ongoing lower-tier feed records every Hagen row with the tournament
start date, including current quarterfinals. The card therefore says it was last played five
days ago even though the feed is progressing. Separately, the live verifier requires the
overall data-health flag and its `tee` pipeline masks a non-zero verifier exit from GitHub.

- [x] Add an explicit producer-side date-basis marker for result cards whose source dates are
      tournament starts, and preserve the existing reliable match-date basis for other cards.
- [x] Make the live-event health check honor that marker without weakening the stale-event
      check for reliable cards; add producer and health regressions for both paths.
- [x] Decouple post-deploy serving verification from the data report's advisory/overall `ok`
      flag; verify the deployed artifact's freshness and serving contract, with unit coverage.
- [x] Make the workflow's verifier pipeline propagate the Node verifier exit status, and add a
      workflow regression so a future `tee` change cannot mask a failed live check.
- [x] Run focused Python and web tests plus the applicable health/deploy gates; inspect the
      generated diff and reconcile the final review with the current Git tip.

### Review

- Producer cards now carry `dateBasis: "start"` only when multiple knockout rounds share one
  source date; reliable match-dated cards remain on the full stale-live check.
- Post-deploy verification checks the deployed `generatedAt` and serving contracts without
  failing solely on advisory `health.json.ok` findings; `refresh.yml` uses `pipefail` around
  the verifier log pipeline.
- Verification: 187 Python tests passed; 215 web tests passed; web lint passed with 13 existing
  React hook warnings and no errors.

### Review addendum (2026-08-08)

- The implementation was tightened so lower-tier `draw_level=chall` provenance earns the
  `dateBasis: "start"` exemption when its rows share one date; legacy repeated-round frames
  retain the structural fallback, and mixed observed dates remain match-dated.
- Re-run verification: 553 Python tests passed; 215 web tests passed; Ruff, Node syntax checks,
  and `git diff --check` passed. `npm run lint` exited 0 with the same 13 existing warnings.
- The local `health --gate` blocked the cached local snapshot on stale Toronto and Montreal
  cards (and warned on Warsaw); that cache predates the current Hagen data and is not a
  regression in this fix.

## Deployment verifier: transient route timeout false alarm (2026-08-11)

Run 31545089452 deployed fresh, healthy artifacts, then one route request timed out. The route
check reported only "This operation was aborted" and stopped fetching at `/schedule/`; the
canonical check reused the incomplete HTML map and falsely claimed that every later route had
lost its canonical tag. The next hourly run passed unchanged and auto-closed issue #18.

- [x] Add bounded retry behavior for transient verifier fetch failures, with the failed URL and
      attempt count preserved in the terminal error instead of a context-free abort message.
- [x] Make the canonical check dependency-aware so unavailable route HTML cannot cascade into
      fabricated metadata failures, while still failing genuine missing/wrong canonicals.
- [x] Add deterministic regressions for a recovered transient abort, an exhausted route fetch,
      and suppression of the dependent false diagnosis.
- [x] Run the focused verifier tests, full web tests/lint/build, applicable Python workflow
      tests, and live negative/positive controls; inspect the diff and reconcile against Git tip.

### Review

- Rejected network requests now retry twice by default. Exhaustion reports the exact URL and
  attempt count; actual HTTP responses still go directly to the existing status/MIME checks.
- Canonical validation checks only successfully served route HTML. A failed route remains a
  route failure, while available HTML with a missing or wrong canonical still fails metadata.
- Verification: 30 focused verifier tests and all 219 web tests passed; production build passed;
  47 workflow-alert tests and Ruff passed; Node syntax and `git diff --check` passed. Web lint
  exited 0 with the same 13 existing warnings.
- Live positive control passed all 12 checks against Firebase. A deliberately wrong
  `generatedAt` failed exactly the freshness check, proving the live gate still bites.
- Final reconciliation: local `master` and `origin/master` both pointed to `8f542bb` before this
  review was recorded; the only worktree changes are this fix, its tests, and task/lesson logs.

## Mobile native-feel hardening (2026-08-12)

- [x] Extend the root viewport contract for edge-to-edge rendering and safe-area-aware chrome;
      use dynamic/small viewport units only where they improve the full-page shell.
- [x] Harden coarse-pointer interactions: prevent iOS input zoom, remove sticky custom hover
      states, suppress long-press selection on controls, and give taps immediate pressed feedback
      without interfering with keyboard focus or Framer Motion transforms.
- [x] Keep page and horizontal-nav scrolling intentional on touch hardware: contain page
      overscroll/pull-to-refresh, retain native horizontal panning, and account for every notch
      inset in the header, content, and footer.
- [x] Add focused regressions for the viewport and mobile CSS contracts, then run the relevant
      web tests, lint, production build, and `git diff --check`; inspect the rendered mobile app
      if a local browser target is available.
- [x] Reconcile the completed review against the current Git tip and record verified results.

### Review

- The root emits `viewport-fit=cover`, an explicit dark color scheme, and matching theme chrome;
  safe-area utilities cover the sticky header, both horizontal gutters, and the footer bottom.
- The page shell uses `100svh` with a `100dvh` upgrade and contains browser overscroll. Touch
  controls suppress tap flash and long-press text selection, use `touch-action: manipulation`,
  expose immediate pressed feedback, and force form controls to 16px only on coarse pointers.
  The two handwritten hover treatments are now limited to fine pointers; Tailwind's generated
  hover utilities were already gated.
- The mobile nav retains native horizontal overflow, hides its scrollbar, and contains its own
  horizontal overscroll. At a 390×844 browser viewport it rendered without document overflow;
  the strip exposed 1,374px of content in its 380px scrollport and scrolled independently.
- Verification: all 222 web tests passed (including three new mobile contract regressions), lint
  passed with the same 13 existing React-hook warnings and no errors, the production build and
  `git diff --check` passed, and rendered QA reported no browser errors.
- Final reconciliation: local `master` and `origin/master` both point to `3bfc541`; the worktree
  contains only this mobile hardening, its tests, and this task log.

## Firebase stuck cache keys / deploy-health issue #19 (2026-08-12)

Run 31611366363 served the freshly deployed data and most assets, but bare requests for three
independent paths returned no bytes through two 30-second attempts. The behavior reproduced
locally on both IPv4 and IPv6. Adding a unique query string made the same paths return at once,
isolating the failure to stored Firebase CDN cache keys rather than the built artifacts or Node.

- [x] Replace the mutable HTML/data catch-all's zero-age revalidation policy with Firebase's
      documented `no-cache, no-store` policy; preserve the immutable hashed-static override.
- [x] Extend the live serving invariant and tests to require non-storage for mutable content
      while still proving hashed assets remain immutable and genuine failures remain visible on
      the bare user-facing URLs.
- [x] Run focused/full web tests, lint/build, workflow tests, syntax/config checks, and diff QA;
      record the cache-key evidence, official contract, and completed review against Git tip.

### Review

- The catch-all Hosting header is now `no-cache, no-store`; the later, more-specific hashed
  static rule remains `public, max-age=31536000, immutable` and its ordering is regression-tested.
- The live deploy verifier now requires both non-storage directives on bare HTML and data URLs,
  retains the immutable asset assertion, and rejects the old zero-age stored policy explicitly.
- Evidence: bare mutable paths intermittently returned no bytes on IPv4 and IPv6, while unique
  query keys returned immediately. The still-old live deploy reported the old mutable header on
  HTML/data and the immutable header on hashed JS, proving the new gate will bite after rollout.
- Verification: 33 focused verifier tests and all 225 web tests passed; production build passed;
  47 workflow-alert tests and Ruff passed; Firebase JSON parsing, Node syntax, and
  `git diff --check` passed. Web lint exited 0 with the same 13 existing warnings.
- Final reconciliation: local `master` and `origin/master` both point to `bf00604`; issue #19 is
  still open because this header change has not yet been committed and deployed.

## Beautiful UI-inspired usability pass (2026-08-12)

- [x] Repair the rankings board on narrow screens with an adaptive metric view, reachable data,
      player search, and explicit sortable desktop columns.
- [x] Add an accessible global command search for pages, player profiles, current brackets, and
      direct player-vs-player predictions, with keyboard and mobile entry points.
- [x] Add a compact overview insight strip from existing forecast/schedule data without implying
      AI recommendations or inventing new model outputs.
- [x] Upgrade high-traffic filters with counted status chips on Results and useful event/surface
      controls on Schedule while preserving existing URL and tour behavior.
- [x] Replace generic loading blocks with content-shaped table, card-grid, and forecast states;
      introduce restrained inset layering where it improves scanability.
- [x] Add focused unit/contract coverage, run web tests/lint/build and `git diff --check`, inspect
      desktop and 390px mobile renders, then record the review against the current Git tip.

### Review

- Rankings now use an adaptive three-column mobile board with a selectable metric, player search,
  and sortable Elo/live-rank/serve/return columns on larger screens; the original board rank stays
  visible when a secondary metric changes the display order.
- The global command search is available from every header and via `Cmd/Ctrl+K` or `/`; it searches
  routes immediately and lazy-loads the active tour's players and brackets only when opened, with a
  direct `Player A vs Player B` predictor action.
- The overview adds a factual current-event/title-favourite/closest-match strip from existing model
  outputs. Results adds counted All/Called/Upsets filters, Schedule adds counted surfaces plus a
  searchable event filter, and loading states now reflect the table/card/forecast content shape.
- Rendered QA covered desktop and a 390px viewport across Overview, Rankings, Results, and Schedule.
  The mobile document stayed at 380px client/scroll width, Rankings exposed `# / Player / metric`,
  the insight carousel remained independently scrollable, and browser logs contained no errors.
- Verification: all 236 web tests passed across 18 files; production build and `git diff --check`
  passed; lint exited 0 with the same 13 existing React-hook warnings and no new warnings.
- Final reconciliation: local `master` and `origin/master` both point to `7ac8aa9`; the worktree
  contains this uncommitted UI pass, its focused tests, and this task log.

## WTA Cincinnati wrong official-draw attachment / blocked deploy (2026-08-12)

- [x] Reject adjacent official draws whose date intersection is only a small fraction of the
      event span, while preserving the existing real-player evidence requirement.
- [x] Parse the WTA provider's current glued `Q/LL` entry code and `Qualiﬁer/LL` ligature label
      as distinct unresolved qualifying seats so Cincinnati source `1017` can be selected.
- [x] Carry `espnId` into bracket provenance and block one tour-provider draw id from being
      attached to multiple ESPN events; add regression coverage for the Toronto/Cincinnati case.
- [x] Run the focused parser/draw/health tests, the full Python suite and Ruff, then replay the
      current WTA live draw acquisition in isolation and record the completed review.

### Review

- Runs 31631055085 through 31645393461 were blocked before deploy because Cincinnati exported
  95 unique entrants beside 96 round-0 slots. An isolated replay proved Cincinnati had inherited
  Toronto's provider id `806`: the events shared 72/83 observed players and three boundary days.
- Official attachment now requires at least half of the shorter inclusive calendar span on fresh
  candidates and retained cache. A settled cached draw must contain distinct real entrants, so
  the already-poisoned Actions cache is re-evaluated instead of remaining immutable.
- The provider parser accepts glued `Q/LL` entry codes and normalizes `Qualiﬁer/LL` ligatures into
  unique numbered seats. The real source `1017` PDF parses as 128 slots, 96 non-byes, 96 unique
  entrants and 13 unresolved qualifiers.
- Bracket payloads now retain `espnId`; the pre-upload health gate applies the same substantial
  date contract and blocks one official source id attached to multiple ESPN events.
- Verification: 129 focused draw/export/health tests passed; all 559 Python tests passed; Ruff
  and `git diff --check` passed. A poisoned-cache replay corrected Cincinnati `806` -> `1017`,
  left `806` only on Toronto, updated the registry, rebuilt WTA artifacts, and produced a clean
  WTA output gate.
- Final reconciliation: local and remote `master` remain at `51849cf`; these fixes and records
  are uncommitted, and no production-triggering push was made.

### Deployment execution (2026-08-13)

- Latest refresh run `31724714753` reproduced the same Cincinnati 95/96 integrity failure on
  remote tip `51849cf`; no new failure class appeared.
- Production push approved after diagnosis. Pre-push verification passed: 129 focused tests,
  all 559 Python tests, Ruff, and `git diff --check`.

## ATP Cincinnati repeated qualifying-seat labels / blocked deploy (2026-08-13)

Run 31725933581 proved the WTA attachment fix but exposed the ATP half of Cincinnati: the
official 96-entrant PDF repeats `Qualifier / Lucky Loser` for 13 unresolved seats, and the
parser preserved that shared string. The tournament field's set collapsed those seats into
one (83 named players + one label = 84), while the ordered bracket retained all 96 non-byes.

- [x] Normalize spaced/full-word provider qualifying labels before set-backed consumers and
      number every occurrence as a distinct unresolved seat.
- [x] Add an exact ATP-PDF parser regression and retain the existing 96-seat integrity gate.
- [ ] Reparse official Cincinnati source 422, run focused/full verification, commit, push,
      and monitor the replacement deploy through live Firebase verification.

### Review

- Production source 422 now parses as a 128-slot bracket with 96 non-byes, 96 unique entrants,
  13 uniquely numbered qualifying seats, and no repeated non-null entrant.
- Verification before the replacement commit: 11 parser tests, 191 broader draw/tournament/
  export/health tests, all 560 Python tests, Ruff, and `git diff --check` passed.

## ATP Cincinnati Griekspoor withdrawal / blocked deploy (2026-08-14)

Runs 31817797668 and 31822996593 were blocked before deploy because the retained official
Cincinnati draw still names Tallon Griekspoor after ESPN and the now-updated ATP source replaced
him with Shang Juncheng. The generic evidence derivation cannot act until the replacement plays,
which is the documented escape-hatch case for an event-scoped withdrawal override.

- [x] Add the `718-2026` ATP withdrawal substitution from Tallon Griekspoor to Shang Juncheng.
- [x] Add an exact event-scoping regression that proves the cached draw substitutes Shang, removes
      Griekspoor from the projection, and clears `drawnNotInField` before Shang has played.
- [x] Run focused tournament/health coverage, the full Python suite, Ruff, the pre-deploy gate,
      and `git diff --check`; then record the review before any production-triggering push.

### Review

- The override is keyed only to ESPN edition `718-2026` and replaces Griekspoor with Shang in the
  retained ordered draw until match evidence can establish the same substitution automatically.
- The exact regression starts from the stale draw and current ESPN field before either player has
  a result; Shang occupies Griekspoor's slot against Lorenzo Sonego, enters the projection, and
  `drawnNotInField` clears.
- Verification: 143 focused tournament/health tests and all 561 Python tests passed; Ruff and
  `git diff --check` passed. The local integrity command ran but correctly rejected this checkout's
  nine-day-old generated artifacts; the pushed refresh will validate against the current Actions
  cache before any Firebase deploy.
- Final pre-push reconciliation: local `master` and `origin/master` both point to `0accd3c`; only
  the scoped config change, its regression, and this task record are modified.

### Re-plan after replacement run 31824513915

The override cleared the original missing-player signal but duplicated Shang, who already occupied
another slot in the retained draw, producing a 95-player field. The ATP PDF had re-seated the draw,
so a one-for-one substitution was not valid; the stale official cache itself must be refreshed.

- [x] Remove the incorrect event override and its substitution regression.
- [x] Revalidate an active settled official draw when its membership differs from ESPN's current
      full field, while retaining the cache for unchanged active fields and completed events.
- [x] Add cache-contract regressions and rerun focused/full verification before the correction push.
- [ ] Commit, push, and monitor the next refresh through the integrity gate, Firebase deploy, and
      live verifier.

#### Corrected review

- Active settled official draws now compare canonical membership with ESPN's current full field.
  A match remains cache-only; a drift re-fetches and revalidates the whole provider artifact; an
  ended event remains frozen. This lets current source 422 replace the stale re-seated draw.
- Two cache-contract regressions prove the drift and no-drift branches. Verification: 159 focused
  draw/parser/tournament/health tests and all 562 Python tests passed; Ruff and `git diff --check`
  passed.
- Run 31824513915 proved the original Griekspoor signal cleared but rejected the guessed override's
  95-player duplicate, so nothing deployed. This correction removes that override rather than
  weakening either geometry gate.

## Global wheel scrolling and mobile player overflow (2026-08-15)

- [x] Restore wheel/trackpad scrolling by removing the non-scrolling `body` overflow trap while
      keeping intentional root-level horizontal clipping and boundary behavior.
- [x] Make every player dossier grid child shrink to the mobile content width and adapt the
      fixed-width identity sparkline/surface row so `/player/` has no clipped right edge at 390px.
- [x] Replace the source-only scroll assertions with behavioral regressions for wheel scrolling,
      mobile document width, and the player dossier's viewport containment; extend the live-serving
      gate with a stable shell contract for this user-visible failure class.
- [x] Run focused tests, the full web test/lint/build suite, `git diff --check`, then verify every
      route plus desktop and 390px scorecard/player interactions in a real browser and record the
      review against the current Git tip.

### Review

- Root-only overflow containment restores the normal document scroll chain: on the local scorecard
  a 600px wheel gesture now moves `scrollY` from 0 to 600 while body computes to
  `overflow-y: visible` / `overscroll-behavior: auto`.
- Every player dossier grid child can shrink, and the identity row stacks below `sm`; at 390px the
  root and body both remain 380px wide, all five panels stay inside the viewport, and a 500px wheel
  gesture advances the page by 500px. The scorecard forest plot still scrolls horizontally.
- Verification now runs real wheel input at desktop and mobile widths on all 17 routes, checks
  mobile root/body width everywhere, and checks player-panel containment plus the scorecard's
  horizontal plot. All 34 route/viewport interaction checks passed. The harness's existing global
  console-error rule still reported local ESPN CORS and the absent ignored `market.json` fixture;
  neither affected a route or scrolling assertion.
- Verification: 240 web tests passed; production build, the emitted-CSS deploy contract and
  `git diff --check` passed. Lint exited 0 with the same 13 existing React-hook warnings.
- Final pre-deploy reconciliation: local `master` was fast-forwarded over the non-overlapping daily
  ledger commit and now matches `origin/master` at `fdb2252`; only this scoped web fix, regressions,
  lesson and task record are modified.

## Cincinnati live-result identity, round and date integrity (2026-08-17)

- [x] Reproduce the deployed Cincinnati defects with production-shaped fixtures: a 96-entrant /
      128-slot draw whose ESPN numbered rounds are currently one stage too deep, WTA stable-source
      plus ESPN copies of the same result, and a late Ohio match whose UTC day differs from the
      tournament-local day.
- [x] Infer ESPN numbered rounds from every populated numbered stage (including post-bye rounds),
      so 96-entrant Masters events resolve Round 1/2/3 as R128/R64/R32 without regressing 28-, 32-,
      64-, or 128-slot draws.
- [x] Normalize the verified WTA player-name variants that split the current cross-source matches,
      then make the merge collapse the stable-source and ESPN copies while retaining the preferred
      stat-bearing row and propagating the event's `espnId`.
- [x] Convert ESPN competition timestamps to tournament-local calendar dates from a committed,
      offline venue-to-IANA-timezone table, with an explicit UTC fallback for unknown venues.
- [x] Extend `output_problems()` and its blocking regressions to reject duplicate fixture matches
      and any upcoming matchup whose round disagrees with the same pair in the shipped bracket.
- [x] Run focused parser/merge/health/export tests, the full Python suite and Ruff, replay the
      current Cincinnati payload through the corrected seams, run the real output gate and
      `git diff --check`, then append a review reconciled against the latest Git tip.

### Review

- ESPN draw sizing now uses the positional evidence from every populated numbered stage. Replaying
  the current `718-2026` payload yields 32 R128 and 32 R64 completed matches plus 16 R32 upcoming
  matches on each tour; its Sunday-night Ohio results remain on Sunday.
- A committed 331-venue / 84-IANA-zone table localizes ESPN competition and event boundaries with
  a deterministic UTC fallback. Verified WTA aliases now enter through the shared ESPN athlete
  parser, so results, fields and upcoming forecasts use the same historical identity.
- Exact cross-source matches collapse after the producer correction and retain the preferred
  stat-bearing row plus `espnId`. A residual provider round disagreement is not guessed away:
  event identity propagates, both rows survive, and the blocking fixture invariant exposes it.
- The new gate catches all 26 duplicate fixtures in the deployed WTA payload (including reordered
  and Catherine/Caty names), 15 pair-exact upcoming/bracket R16-vs-R32 disagreements, and future
  completed-fixture round drift through the `espnId` now retained in `fixtures.json`.
- Verification: 573 Python tests and Ruff passed; 240 web tests passed; web lint exited 0 with the
  same 13 existing React-hook warnings; `git diff --check` passed. The real local output gate was
  also exercised, but the repository's 12-day-old generated snapshot remains red on 13 pre-existing
  stale Toronto/Montreal and legacy bracket-provenance failures, so it is not evidence for or
  against this fresh-data fix.
- Final pre-publish reconciliation: local `master` and `origin/master` both remain at `6c2fe48`;
  the approved direct push to production is the next step.

#### Final verification addendum

- Exact one-to-one cross-provider result evidence now resolves a round disagreement before the
  ordinary de-dup pass: the stat-bearing row survives with ESPN's `espnId` and factual live round,
  while a bucket containing more than one row from any source remains untouched as ambiguous.
- A fresh all-tour quick replay rebuilt model state for the new aliases and exported 60 unique
  fixtures per tour. ATP exposed 16 predictable Cincinnati matchups and WTA 15; every exported
  Cincinnati matchup is R32, and neither fixture file has a repeated local-date/player-pair key.
- The refreshed real output passed `python -m tennis_model.data.health --gate`. Replay-only
  forecast/Kalshi appends were removed after verification; no user-authored work was discarded.
- Final verification: 572 Python tests and Ruff passed; 240 web tests passed; web lint exited 0
  with the same 13 existing React-hook warnings; `git diff --check` passed.

#### Fixture-round safety addendum

- Completed fixtures now retain `espnId`, and the pre-deploy gate independently compares each
  uniquely located player pair's fixture round with the shipped bracket. This preserves automatic
  correction while ensuring a future bad live-round inference still blocks publication.
- The final suite count is 573 Python tests (the fixture/bracket regression added after the prior
  572-test note); Ruff, 240 web tests, web lint and `git diff --check` all pass.
- `638d02c` is now the tip of both local and remote `master`; this supersedes the earlier review
  note that described the production push as the next step.

## Cincinnati population-baseline follow-up (2026-08-17)

- [ ] Reproduce the production health failure and confirm that only the run-over-run match-count
      sentinel is red after the integrity gate, build, deploy, and live verifier all passed.
- [ ] Advance the explicit match-population contract for the intentional alias-driven
      canonicalization change, retaining same-version count-drop detection.
- [ ] Run the focused population/health/pipeline tests plus the full Python suite and Ruff.
- [ ] Push the follow-up to `master`, monitor the production workflow through the live verifier,
      and verify the deployed health report and Cincinnati JSON online.

#### Production verification addendum

- Push run `32050687617` passed both test jobs, regenerated both tours, passed the blocking
  pre-deploy integrity gate, built and deployed Firebase, and passed live-site verification.
- The public payload has 60 unique date/winner/loser fixture keys out of 60 rows on each tour;
  every predictable Cincinnati upcoming match is R32, and Tiafoe-Sonego is dated 2026-08-16/R64.
- The overall Actions run ended red only in the post-deploy advisory reporter: removing duplicate
  match rows caused the expected one-run population-drop sentinel (ATP 284513 -> 284429; WTA
  129065 -> 128923), then GitHub's Issues API returned 503 after all three reporter retries. The
  new counts were cached, so the next hourly run can clear the transient advisory; the deployed
  artifacts themselves passed both the pre-deploy and post-deploy gates.

#### Automatic recovery confirmation

- The already-queued scheduled refresh `32051806233` then ran the fixed producer from the saved
  baseline and completed successfully end to end: integrity gate, health scan, Firebase deploy and
  live verification all passed. The deployed `health.json` is `ok: true` with no ATP or WTA output
  problems. Subsequent `tasks/**` review commits are ignored by the refresh workflow; deployed
  producer code remains `638d02c`.

### Population-baseline review

- Production run `32050687617` isolated the only red state to the run-over-run match-count advisory;
  both suites, the integrity gate, data build, Firebase deploy, and live verifier had passed.
- `MATCH_POPULATION_VERSION` is now 4 for the alias-driven canonicalization. A deterministic alias
  fingerprint regression makes future alias edits advance that contract deliberately, while the
  existing health regression continues to reject a greater-than-50-row drop inside one version.
- Verification: 129 focused health/export/pipeline tests passed, the full Python suite passed with
  574 tests, Ruff passed, and `git diff --check` passed.
- The deployed Cincinnati payload was independently fetched after the first deploy: both upcoming
  files contain only R32 for event `718-2026`, each fixture file has 60 unique rows, WTA fixtures
  all retain `espnId`, and the site responds HTTP 200 with `no-cache, no-store`.

## Priority correctness, efficiency, and product round (2026-08-17)

### Phase 1 — correctness and evaluation contracts

- [ ] Reproduce the event-boundary contradiction with production-shaped fixtures, correct event
      bounds at the stable-`espnId` producer seam, and add a blocking output invariant plus
      regression coverage for upcoming/fixture dates that fall outside their event contract.
- [ ] Extend the append-only forecast ledger with idempotent, timestamped pending-match snapshots;
      retain first-sighting evaluation unchanged, and have the Kalshi comparison select the latest
      model snapshot at or before the market quote timestamp so the displayed edge is time-aligned.

### Phase 2 — refresh and payload efficiency

- [ ] Benchmark the current quick-refresh seams, then reuse a fingerprinted pipeline health
      manifest (falling back to standalone recomputation when inputs differ) so the hourly workflow
      does not perform the same normalized data merge twice or weaken the independent health gate.
- [ ] Split full/model-bound exports from quick volatile exports, including workflow/cache/mirror
      wiring, so daily-only projections and predictor artifacts are not rebuilt every hour.
- [ ] Replace the monolithic predictor/profile downloads with generation-aware surface/format and
      per-player shards, a shared URL-keyed in-memory request cache with in-flight deduplication,
      and explicit invalidation when tour metadata advances; retain the host's `no-store` contract.
- [ ] Extend pre-upload health and post-deploy serving verification for shard indexes, referenced
      artifacts, generation parity, and stale/missing-file failure modes, with negative controls.

### Phase 3 — product and responsive UI

- [ ] Add a `/matches` Match Center with Live, Upcoming, and Final tabs, event filters, frozen
      pre-match calls where available, shared match-card primitives, and complete loading, empty,
      error, metadata, search, navigation, and accessibility states.
- [ ] Redesign the mobile tournament table around player and title odds, collapse achieved 100%
      stages and secondary ratings into expandable detail, and preserve the information-dense
      desktop presentation.
- [ ] Replace the mobile chip strip with Home, Matches, Players, and Predictor primary actions plus
      an accessible grouped More sheet that keeps every route reachable and marks active state.
- [ ] Export honest component-level prediction context (Elo blend, point model, and final combiner)
      and scheduled-match forecast movement; add “Why this prediction?” UI without presenting the
      component comparison as causal/SHAP attribution, and omit movement when no history exists.

### Verification and review

- [ ] Run focused producer/gate/evaluation/export tests, the full Python suite and Ruff through
      `uv`, the web test/lint/build suite, real-artifact gate replay, and `git diff --check`.
- [ ] Re-run timing measurements, then browser-test every route and interaction at desktop and
      mobile viewports, including direct loads, keyboard behavior, horizontal overflow, and errors.
- [ ] Reconcile the final diff with the current git tip and append a review summarizing behavior,
      measurements, gate coverage, and any deliberately retained compatibility path.

### Priority round review

- [x] Correctness contracts now agree on stable ESPN event identity: tournament bounds union
      calendar, draw, scheduled-competition, and observed-result evidence. The generated ATP
      Cincinnati card spans 2026-08-11..23 while its R32 schedule (Aug 17/18) and latest R64
      fixtures (Aug 16) all pass the new blocking cross-artifact invariant.
- [x] The forecast log retains first sighting for grading and adds one idempotent pending-match
      snapshot per UTC hour. Kalshi rows upgrade only to the latest snapshot at or before the
      frozen quote; legacy unaligned `live` rows remain visible in coverage but are excluded from
      the aligned headline. UTC-aware snapshot compatibility is pinned at both grading and bracket
      pricing consumers.
- [x] A same-input, same-day source-health manifest reduced the measured standalone health pass
      from about 308s (ATP 180s + WTA 128s) to 0.82s; the independent output gate passed in 0.70s.
      Fingerprint/date drift still forces the original standalone merge.
- [x] With static artifacts already present, the measured two-tour quick forecast export fell from
      about 401s (ATP 233.5s + WTA 167.6s) to 112.69s and reported `[volatile only]` for both tours.
      A missing/legacy static set deliberately triggers a one-time full-artifact compatibility build.
- [x] Route payloads now load a generation index plus the selected context/dossier. ATP predictor
      initial JSON is 654,530 bytes versus roughly 1.4 MB previously; WTA is 654,227 bytes versus
      roughly 722 KB. A selected profile is about 106-109 KB including the index versus roughly
      1.1-1.3 MB. Total hosted matrix storage grows to 3.91 MB ATP / 1.96 MB WTA because all three
      honest component matrices are retained, but no route downloads every shard and the home page
      requests none when there is no live card.
- [x] Pre-upload health follows every shard reference and blocks unsafe/missing/corrupt files,
      malformed indexes, component/context/order drift, and model-generation disagreement. The
      post-deploy verifier independently follows every served reference, checks MIME and generation,
      and validates the profile name / exact matrix component contract.
- [x] Product work shipped `/matches` (Live/Upcoming/Final, keyboard tabs, event filters, frozen
      calls and shared explanations), mobile title-first tournament cards, a four-action + More
      mobile nav with focus trapping/restoration, and honest Elo/point/final + movement disclosures.
- [x] Verification against git tip `b461549`: 586 Python tests and Ruff passed; 247 web tests,
      ESLint (0 errors; 9 retained existing effect warnings), and the 24-route production build
      passed; the real-artifact output gate passed; `git diff --check` passed. The route sweep rendered
      36/36 desktop/mobile route checks without overflow. Its final local-only console audit still
      reports ESPN's localhost CORS refusal and the intentionally absent local market.json; the
      in-app browser independently exercised live cards, tab-arrow navigation, ATP/WTA shard swaps,
      and both explanation disclosures successfully.
- [x] Retained compatibility is explicit: legacy date-only first-sighting rows keep grading, the
      legacy in-memory `build_matrix` caller remains, and quick mode self-heals a missing shard set.
      No commit, push, or production deploy was performed in this round.

#### Publication addendum

- The user subsequently authorized direct publication to the repository's default production
  branch. The review above records the validated pre-publication state.

## WTA coverage and lower-ranked state research (2026-08-17)

### Baseline and source findings

- [ ] Preserve the reproduced baseline in the research record: the current production-shaped
      frame has 2025 WTA serve-stat coverage 80.51% and 2026 coverage 86.48%, versus the current
      2026 ATP manifest at 98.62%; WTA 2026 coverage is 95.30% when both players are top 50 but
      only 84.08% when someone is outside the top 50.
- [ ] Record the upstream boundary before changing ingestion: current first-party WTA endpoints
      expose non-zero Montreal/Cincinnati 2026 serve totals and WTA 125 detail from 2016 onward,
      but the probed 2015 125 endpoint has no match detail and the 2025 Slam stats endpoint returns
      zero totals despite official WTA match pages displaying those stats.

### Resumable one-year WTA acquisition

- [ ] Refactor the WTA scraper to classify main draw, qualifying, and both legacy `125K` and current
      `WTA 125` vocabularies from content; keep main-draw rows in `stats/` and write qualifying/125
      rows to a distinct WTA lower-tier overlay with explicit `draw_level` and challenger-strength
      tier semantics.
- [ ] Make completed-season acquisition resumable and non-regressive at match/event granularity,
      preserve source match IDs, reject zero/inconsistent stat payloads, and enforce exactly one
      requested backfill year per command so API throttling cannot turn a multi-year run into a
      silent partial archive.
- [ ] Repair the current season incrementally, then backfill exactly one completed WTA year per run
      (starting with 2025 and proceeding backward only after the prior year's census is accepted),
      recording main/lower row counts, event holes, rank-band coverage, hard failures, and cache
      reuse after every year rather than treating a successful process exit as proof of coverage.

### State-only experiment and admission boundary

- [ ] Separate WTA lower-state inclusion from the existing event/display policy, and make the
      production combiner training boundary enforce main-draw admission by default. Lower rows may
      update Elo, serve/return, experience, and context states; allowing them into combiner fitting
      must require an explicit research-only opt-in and a production-shaped regression test.
- [ ] Extend the data A/B harness with a WTA lower-state experiment: baseline and arm must score the
      identical main-draw rows, the arm alone walks qualifying/125 history, and reporting must cover
      tune 2010-19, validation 2020+, every affected year, top-50 involvement, and the frozen Kalshi
      subset involving players outside the top 50.
- [ ] Adopt state-only ingestion only if the full walk-forward arbiter passes, affected-year deltas
      are stable rather than bidirectional many-SE swings, and the lower-ranked/Kalshi slices do not
      reveal a concentrated regression. Do not admit lower rows to combiner training in this round;
      a later full-distribution experiment would need its own gate and explicit approval.

### Verification and review

- [ ] Add parser, pagination/cache/resume, legacy-level, partial-event, row-labelling, state-update,
      combiner-exclusion, population-audit, and real-census regressions; run focused tests, the full
      Python suite and Ruff through `uv`, source health, output health, and `git diff --check`.
- [ ] Re-run `git log` before finalizing metrics or adoption claims, append the measured coverage and
      A/B results plus retained upstream holes to this round, and leave all plan items explicitly
      checked or rejected with evidence.

## Radar Elo simplification (2026-08-17)

- [x] Replace the shared Hard/Clay/Grass Elo radar axes with one overall Elo axis and remove
      break-point clutch from the radar, so the player dossier and comparison share 10 axes.
- [x] Thread overall Elo into the shared radar population from `players.json` in both consumers;
      keep the change compatible with the cached `profile-index.json` used by web-only deploys.
- [x] Update every user-facing 13-axis/surface-Elo reference in the Playing Style page, navigation,
      route metadata, tests, and README screenshot to the new 10-axis contract.
- [x] Add focused regressions that pin the single overall-Elo axis and reject the three
      surface-specific axes, then run the relevant web tests, lint, and production build.
- [x] Visually verify both radar consumers at desktop and mobile widths, re-run `git log`, and append
      a review with the final category decision, measured checks, and any retained compatibility path.

### Radar Elo simplification review

- Both radar consumers now render 10 axes: seven durable playing-style dimensions, overall
  serve/return strength, and one Overall Elo percentile. Break-point clutch was removed from the
  radar and comparison stat lines because it is noisy and outcome-like, but remains available in
  the dossier's separate Match Charting stat list.
- Overall Elo is joined from the current `players.json` roster before building either tour-relative
  percentile field. This deliberately supports the cached pre-change `profile-index.json` reused by
  a web-only deploy, so the new spoke cannot silently collapse to a missing-value zero.
- Against git tip `8abe7d7`, all 249 web tests and the 24-route production build passed; ESLint
  completed with 0 errors and the same 9 existing effect warnings; `git diff --check` passed.
  Browser checks covered both consumers at 1440px and 390px, found 10/10 expected labels, no
  horizontal overflow, and no console errors. `docs/style.png` now shows the 10-axis chart.
  No commit, push, or production deploy was performed.

## Upcoming match style links (2026-08-17)

- [x] Give eligible upcoming cards on `/matches` the same whole-card Playing Style drill-in as
      live cards and the legacy `/schedule` board, while preserving individual player links and
      leaving unrated matchups unlinked.
- [x] Extend the match-center regression contract and run focused web tests, lint, and
      `git diff --check`.
- [x] Re-check the deployed-shaped interaction locally, reconcile with the current git tip, and
      append a concise review with the verification result.

### Upcoming match style links review

- Eligible `/matches` upcoming cards now use the shared `CallCard` matchup link guarded by the
  rated-player roster. Individual name links remain above the stretched card link, and a real
  unprofiled Jannik Sinner–Clement Tabur card remained plain in browser verification.
- The post-deploy gate now requires `upcoming-style-links-v1` in the served `/matches/` HTML, with
  unit coverage for present, missing, and stale markers. The match-center source contract pins the
  guarded `hasMatchupProfiles(match, roster)` wiring.
- Against git tip `8abe7d7`, all 248 web tests and the 24-route production build passed; ESLint
  completed with 0 errors and the same 9 existing effect warnings; `git diff --check` passed.
  A local card click opened `/style/?a=Rafael+Jodar&b=Alejandro+Tabilo`, and both Playing Style
  selectors resolved to those exact players. No commit, push, or production deploy was performed.

## Interactive scenarios, forecast timelines, and expectation-adjusted form (2026-08-17)

Implementation begins only after the user approves this plan. The three features share a forecast-
history identity layer, but scenario calculations remain separate from the append-only evaluation
ledger: user-selected outcomes are hypothetical UI state and must never enter grading or model state.

### Product contracts and shared foundations

- [ ] Define one versioned, orientation-safe match identity for new forecast records: stable
      `espnId` when present plus season, round, and the canonical unordered player pair; retain a
      unique legacy fallback for old name-keyed rows, reject ambiguous same-pair rematches, and
      never join on an event display name when a stable id exists.
- [ ] Add a pure forecast-history builder that reads the append-only ledger, normalizes every
      probability to a declared subject player, deduplicates the first-sighting record and its
      same-hour snapshot into one observation, preserves the immutable first-sighting forecast for
      grading, and exposes distinct pending timelines and graded per-player evidence.
- [ ] Extend new hourly snapshots with the already-computed Elo/point/final components and explicit
      model/data provenance where available. Legacy snapshots remain valid with a final probability
      only; no copy may infer a causal reason for a movement the ledger did not record.
- [ ] Refactor the refresh order so event/upcoming artifacts exist, the current hour is logged and
      graded, and then the volatile forecast-derived artifacts are written and mirrored in the same
      run. Quick and full paths must use the same post-track producer and must not leave the newest
      point one refresh behind.

### Feature 1 — interactive bracket scenario lab

- [ ] Add a deterministic exact-probability propagation engine for a fixed single-elimination
      bracket, using the model's pairwise probabilities while preserving real bracket adjacency,
      byes, settled results, unresolved unique seats, withdrawals, and the current live frontier.
      Use it for real-event reach/title odds so the published baseline and interactive recalculation
      cannot disagree through Monte Carlo sampling noise; retain Monte Carlo for the separate
      hypothetical-field simulator unless a later scope explicitly replaces it.
- [ ] Export a lazy event-scoped scenario index and shard keyed by `espnId`, containing version and
      model generation, ordered bracket geometry, deterministic round/match ids, immutable settled
      winners, scenario-eligible unresolved matches, and the complete event-field pairwise matrix.
      Fail closed when event identity, geometry, or model coverage is insufficient; display names
      and provider ids are never scenario keys.
- [ ] Build a TypeScript mirror of the exact propagation engine and pin it to Python fixtures for
      8-, 28/32-, 48/64-, 96/128-, and 128-player shapes, including byes, placeholders, mixed
      decided/pending rounds, orientation swaps, and a locked underdog result. Baseline reach/title
      odds must match the producer within serialized rounding.
- [ ] Add a Scenario mode to `/bracket`: users can choose the winner of any currently unresolved
      real matchup, see title/reach odds and the largest beneficiaries update immediately, undo the
      latest choice, reset all choices, and distinguish hypothetical locks from actual results by
      text/icon as well as color. Settled matches and unresolved placeholder-vs-unknown matches are
      not editable.
- [ ] Make scenarios shareable with compact URL state based on event id plus deterministic match
      ids, not player names. Apply URL-to-state only on navigation, canonicalize legacy event-name
      links without breaking them, discard stale/impossible locks after a data refresh, and support
      keyboard selection, focus restoration, reduced motion, and a complete mobile layout.
- [ ] Add an impact summary for each scenario: title-odds delta for the selected winner, the largest
      beneficiary elsewhere in the draw, and updated most-likely semifinal/final paths. Label all
      deltas “if selected results occur”; never write them into the forecast ledger or track record.

### Feature 2 — point-in-time forecast timeline

- [ ] Export the full unique-hour probability series for every live/upcoming match and recent
      tracked final, oriented to the player shown on the card. Include first/latest timestamps,
      first/current/delta, unique observation count, and optional component values without changing
      the first-sighting grading contract.
- [ ] Decorate `upcoming.json` and the recent `fixtures.json` rows after the current snapshot is
      logged, using the shared stable identity. Handle player-order reversal, sponsor-title changes,
      legacy date-only rows, missing component history, a single observation, and an ambiguous
      rematch by either producing the correct series or omitting it explicitly—never attaching the
      wrong match's history.
- [ ] Replace the current movement-only disclosure on Match Center cards with an accessible chart
      and compact table showing timestamp, player-oriented probability, and change in percentage
      points; keep the first/current summary visible when collapsed. Reuse the same component on the
      Match Predictor when its selected pair/surface/format resolves to a scheduled match.
- [ ] Give completed matches a frozen final timeline on the Final tab, mark the published pre-match
      call separately from later pending snapshots, and state that movement records model/data
      refreshes rather than market movement or a causal explanation.

### Feature 3 — performance versus model expectation

- [ ] Derive the metric only from graded, genuine first-sighting `match` records: for each player,
      over their latest ten eligible tracked calls, expected wins are `sum(P(player wins))`, actual
      wins are observed wins, and performance versus expectation is `actual - expected`. Hourly
      snapshots, retro estimates, walkovers, unresolved/ambiguous joins, and hypothetical scenarios
      are excluded.
- [ ] Produce a compact tour-level expectation index plus per-player detail in the existing lazy
      dossier flow. Each detail row carries date, event, opponent, surface, pre-match probability,
      result, and signed residual; every aggregate carries its exact `n` and as-of time. Preserve
      profiles with no eligible calls and never present fewer observations as a ten-match sample.
- [ ] Add a “Performance vs expectation” card and evidence list to `/player`: for example,
      “7 wins from 5.4 expected across 10 tracked forecasts (+1.6).” Use neutral above/below wording,
      emphasize sample size, and explicitly say this is descriptive live-track performance rather
      than proof of luck, clutch ability, or a new predictive model feature.
- [ ] Add an expectation-based section to `/trends` only for players meeting a pinned minimum
      sample. Rank comparable latest-ten residuals, keep raw Elo risers/fallers as a separate concept,
      and provide an honest insufficient-history state while the ledger continues to accrue.
- [ ] Keep expectation-adjusted form out of `FEATURES`, predictor state, and simulation inputs in
      this round. Any later proposal to feed the residual back into the model requires its own
      leakage-free walk, prediction-time mirror, paired-SE validation, and full walk-forward arbiter.

### Integrity gates and compatibility

- [ ] Extend the pre-upload output gate for scenario shard references, event/model generation
      parity, bracket membership and geometry, matrix bounds/diagonal/antisymmetry, probability
      conservation, reach monotonicity, and locks that contradict settled results. Exercise the
      legitimate calendar shapes and messy draw states rather than only the current event.
- [ ] Extend post-deploy verification to follow every scenario index reference and validate strict
      JSON, served generation, event identity, and the route's scenario/timeline contracts. Forecast
      timeline and expectation products should degrade to explicit unavailable/insufficient states
      when the best-effort ledger is absent, while any produced invalid probability or mismatched
      identity remains blocking.
- [ ] Preserve legacy forecast logs, legacy bracket event-name URLs, cached pre-component snapshots,
      quick-mode static profile shards, and tours/events with no complete draw. Add migrations or
      read-time adapters rather than rewriting the append-only historical ledger.

### Verification and review

- [ ] Add focused Python tests for exact conditional bracket math, Python/TypeScript parity fixtures,
      snapshot idempotency/orientation/dedup, rematch ambiguity, first-sighting immutability,
      expectation aggregation/exclusions, post-track refresh ordering, shard generation, and every
      new health invariant. Run the full Python suite and Ruff through `uv`.
- [ ] Add focused web tests for scenario reducer/URL state, locked-versus-settled presentation,
      probability conservation, timeline rendering and tabular fallback, player expectation copy,
      insufficient states, keyboard/focus behavior, and tour/event navigation. Run all web tests,
      ESLint, the production build, post-deploy verifier tests, and `git diff --check`.
- [ ] Rebuild real ATP and WTA artifacts and audit at least one full draw, one bye-heavy draw, one
      active partial frontier, one sponsor-renamed event, one single-point timeline, one orientation-
      reversed timeline, and player dossiers above/below/without expectation history. Browser-test
      `/bracket`, `/matches`, `/predict`, `/player`, and `/trends` at desktop and mobile widths.
- [ ] Before finalizing facts or screenshots, re-run `git log`, compare exact-propagation baselines
      with the previously published Monte Carlo outputs to confirm changes are sampling-only, replay
      the real-artifact pre-upload gate, and append a review with payload sizes, performance timings,
      coverage counts, verification results, and any deliberately retained degradation path.

### Full bracket presentation addendum — GAFFER reference (2026-08-17)

The reference is `ARJUNVARMA2000/wc-2026-gaffer` `/bracket`: a symmetric connected tree with
settled scores, open-match odds, forward-filled likely winners, candidate-occupancy tooltips, a
centered final/champion card, and an advancement funnel. DEUCE already owns the harder factual
inputs—ordered 28/32/48/56/64/96/128 draws, live results, frozen pre-match calls, and current title
odds—so this round adapts that presentation without confusing projections with confirmed entrants.

- [ ] Evolve the existing `/bracket` page rather than create a competing route. Add explicit
      `Actual draw`, `Forecast path`, and `Scenario` modes: Actual preserves the source-faithful
      sectioned bracket and never fills unknown future participants; Forecast renders the model's
      most likely connected path; Scenario starts from that same forecast tree and applies the
      user's hypothetical locks.
- [ ] In Forecast/Scenario modes, render a GAFFER-style symmetric tree with the final and projected
      champion centered. Completed matches show the real score, winner, upset mark, and frozen call;
      known open matches show head-to-head odds that sum to 100%; future slots show a visibly
      projected leading occupant and that slot's reach/occupancy probability—not a mislabeled
      head-to-head probability.
- [ ] Export top candidate distributions for every projected downstream slot, not only one chalk
      name. Hover, focus, or tap reveals who could occupy the slot and at what conditional
      probability; the chosen projection is highlighted, Escape dismisses, and every tooltip has
      equivalent screen-reader text and a non-hover mobile interaction.
- [ ] Adapt the 32-team reference to tennis draw scale deliberately: keep early 48/56/96/128 draws
      in the current detailed section navigator, add a compact whole-draw progress/minimap, and add
      a consolidated `Finals picture` that forward-fills the eight QF branches into one centered
      QF→SF→F→Champion tree. As actual play reaches a 32-player-or-smaller frontier, allow the full
      surviving tree to use the symmetric forecast presentation directly.
- [ ] Add a round-by-round advancement funnel below the tree, driven by the same reach distribution
      as the bracket. Selecting or focusing a player traces their route in both surfaces; filters
      cover alive players, seeds, and surface specialists, while negligible rows use a documented
      display threshold without changing probability totals.
- [ ] Reuse one match-card semantic contract across the three modes, but keep confirmed,
      model-projected, and user-forced states distinct by label/icon as well as color. Player names
      retain dossier links, eligible known matchups retain Playing Style links, and interactive
      winner controls must not be masked by stretched navigation links.
- [ ] Pin presentation/data parity against the reference-inspired contracts: in-order tree geometry,
      left/right feeder adjacency, a+b open-match odds = 1, candidate slot occupancy sums within
      serialized tolerance, settled winners advance exactly, forecast winners are reversible, and
      Actual mode contains no projected entrant. Browser-verify a 96/128 draw, a 32 draw, a live
      partial frontier, a completed event, keyboard tooltips, touch disclosure, horizontal scrolling,
      and mobile section/finals navigation.
- [ ] When a slot tooltip truncates its candidate list for readability, export and display the
      residual “other paths” mass; assert shown candidates plus that residual equals the full slot
      occupancy probability so the compact list never implies that a partial ranking is exhaustive.

## Matches worth watching and prediction evidence 2.0 addendum (2026-08-17)

Implementation still begins only after the user approves the expanded round. Feature 5 consumes the
exact conditional title distributions from Feature 1, while Feature 6 extends the same versioned
match/evidence record used by upcoming cards, forecast timelines, and the predictor matrix shards.

### Feature 5 — matches worth watching

- [ ] Add a pure, versioned watch-score contract for every predictable upcoming match. Pin a
      transparent 100-point weighting—30 closeness, 25 player quality, 15 style contrast,
      15 tournament stakes, and 15 title-odds leverage—and ship each 0–100 factor, the total,
      evidence-coverage flags, and deterministic tie-break fields. Call this a product ranking,
      not a forecast of entertainment quality, and keep the underlying win probability unchanged.
- [ ] Define the factors from stable model/data facts: closeness is the bounded distance from
      50/50; quality uses both players' surface-blended Elo percentiles rather than public rank;
      style contrast is tour-relative distance across the model's durable charting dimensions only
      when both profiles have adequate coverage; stakes combines the normalized tournament tier and
      knockout round; missing optional evidence contributes no bonus and remains visibly unavailable
      rather than being silently imputed as average.
- [ ] Compute title-odds leverage from Feature 1's exact engine as the total-variation distance
      between the complete conditional champion distributions when player A versus player B is
      locked as the winner. Join only through `espnId` plus the scenario match id/generation; never
      attach leverage by event title or player pair alone, never reuse a stale generation, and mark
      it unavailable when ordered geometry or model coverage is insufficient.
- [ ] Decorate `upcoming.json` after event/scenario outputs exist, preserving its current
      soonest-first source order for schedule consumers while adding `watchRank` and the factor
      breakdown. Give equal totals a stable order by date, event id, round depth, and canonical
      unordered pair so hourly refreshes do not reshuffle ties.
- [ ] Add a ranked “Matches worth watching” surface to the Upcoming tab on `/matches`, with the top
      cross-event cards first and the complete event-by-event chronological schedule retained below.
      Each ranked card exposes its five-factor breakdown, missing-evidence state, current model call,
      style/predictor links, and scheduled time; replace the home page's closeness-only insight with
      the same top-ranked contract so two definitions of “match to watch” cannot drift.
- [ ] Keep ranking distinct from chronology and lifecycle: never promote a completed/in-progress
      row as upcoming, never hide an eligible scheduled row because it lacks style or bracket data,
      and do not let a marquee tier override all other factors. Verify keyboard order, compact factor
      disclosure, touch behavior, long names, and narrow-screen horizontal bounds.

### Feature 6 — prediction explanation 2.0

- [ ] First restore prediction-time parity for the evidence this feature names. Carry the context
      walk's recent dated workload into `H2HState`, pass the scheduled match date/as-of through the
      real-upcoming path, and mirror training's days-since, clipped rest, fatigue, layoff, form, H2H,
      surface H2H, event/host, tier, and round inputs. Hypothetical predictor contexts without an
      event retain an explicit neutral/unavailable home signal; legacy pickles fail the existing
      quick-mode compatibility guard and rebuild rather than fabricating context.
- [ ] Add one orientation-safe `prediction_evidence` primitive over the exact row sent to the
      combiner. Group the named signals into surface Elo, serve/return, form, rest/workload, home
      advantage, H2H, and style; for each group ship player-oriented source facts, availability,
      direction, and signed probability-point sensitivity obtained by neutralizing that input group
      while holding the other model inputs fixed. Rank by absolute sensitivity, but never claim the
      groups are independent, additive, causal, or SHAP explanations.
- [ ] Make each evidence row interpretable without reverse engineering a score: surface-blended Elo
      and its gap; point-model probability plus serve/return skill edges; 90-day Elo form and recent
      win rate; days since play and recent workload; identified host player; overall/surface H2H
      records with sample counts; and the largest available charting-style contrasts. Withhold a
      category when its prerequisites are missing rather than turning missing data into a narrative.
- [ ] Extend scheduled-match payloads and new forecast snapshots with the compact evidence schema.
      Extend lazy matrix shards with the seven signed sensitivity matrices needed for arbitrary
      `/predict` pairs, generated in batches from the same feature rows; keep detailed source facts
      in the smaller player/profile indices or selected upcoming row so the static app does not ship
      per-pair prose. Record schema/model generation and preserve legacy component-only snapshots.
- [ ] Replace `PredictionWhy` and the predictor's current three-number disclosure with one shared,
      accessible “Model evidence” component: lead with the strongest available signals, allow all
      seven categories to expand, show which player each signal supports and by how many model
      percentage points, retain Elo/point/final component agreement, and provide a compact semantic
      table fallback. The standing label says these are model sensitivities/evidence, not reasons an
      athlete will win and not claims about real-world causation.
- [ ] Keep historical honesty: a completed or earlier timeline point may show only evidence actually
      recorded at that time; do not recompute it with today's ratings, form, H2H, style data, or model.
      Single-observation, component-only legacy, absent-style, neutral-home, and orientation-reversed
      matches all receive explicit, non-misleading states.

### Addendum integrity, verification, and review

- [ ] Extend the pre-upload gate for finite/bounded watch totals and factors, complete unique ranks,
      exact score recomputation, eligible-upcoming membership, stable tie ordering, scenario
      generation/match identity, title-leverage conditional distributions, evidence group vocabulary,
      signed orientation, and source-fact bounds. Extend post-deploy verification with the served
      watch/evidence schema markers; unavailable optional evidence degrades, while wrong identity,
      impossible probabilities, stale generations, or internally inconsistent totals block.
- [ ] Add focused Python tests for every factor boundary, missing-evidence behavior, style coverage,
      tier/round stakes, exact title-leverage math, stable ordering, train/inference rest and fatigue
      parity, date orientation, grouped neutralization, bagged/calibrated prediction behavior, and
      legacy predictor/log compatibility. Add TypeScript tests for ranking/filter preservation,
      player-order reversal, evidence sorting/copy, unavailable categories, keyboard disclosure, and
      the shared home/match-center/predictor contract.
- [ ] Measure full and quick export time plus lazy-shard and `upcoming.json` byte growth before
      accepting the schema. Run the full Python suite and Ruff through `uv`; run web tests, ESLint,
      production build, deploy-verifier tests, and `git diff --check`; rebuild both tours and audit
      at least one high-leverage late-round match, one close lower-tier match, one style-covered pair,
      one uncharted pair, one home player, one id-less/no-bracket event, and one reversed orientation.
      Browser-test the ranked list and evidence component at desktop/mobile widths, re-run `git log`,
      and append a review with score distribution, factor coverage, payload/timing measurements, and
      retained degradation paths.

## Interactive scenario, forecast timeline, and expectation implementation review (2026-08-17)

- [x] Shipped a versioned, orientation-safe forecast identity and immutable legacy adapter. New
      records prefer `espnId`; a pre-ID row is bridged only by one real-player/season/round candidate,
      one nearby registry ID, and the 21-day evidence window. Sponsor names never participate, and
      ambiguous pair rematches still fail closed. Hourly histories retain recorded Elo/point/final
      components and evidence, deduplicate same-hour provenance, and keep the first call unchanged.
- [x] Shipped exact fixed-draw propagation in Python and TypeScript, event-scoped lazy scenario
      shards, stable match IDs, settled-result protection, exact conditional title leverage, URL-
      shareable picks, reset/undo behavior, and a GAFFER-inspired connected QF→SF→F→Champion view.
      Actual draw remains source-faithful; Forecast and Scenario label projected and user-forced
      states separately, expose candidate/residual occupancy, and share the same reach funnel.
- [x] Shipped the saved forecast timeline on upcoming and completed Match Center cards and on the
      Predictor when its selected context matches a scheduled call. The semantic table records time,
      probability, components, version, and first-call status; copy states that movement represents
      model/data refreshes, not a market move or causal event.
- [x] Shipped latest-ten actual-minus-expected performance from genuine graded first sightings only,
      excluding walkovers, snapshots, ambiguous/pending results, and scenarios. Compact tour indices
      and lazy player details power dossier evidence and minimum-sample Trends lists. The display is
      explicitly descriptive and the residual is absent from training features and simulation state.
- [x] Extended both release gates. Pre-upload validation now follows scenario references and checks
      identity/generation, matrix complementarity, exact baseline conservation, geometry, timelines,
      and performance arithmetic. Post-deploy contracts follow scenario/profile artifacts and require
      the bracket, Match Center, evidence, and dossier route markers. Regression tests cover JSON-list
      matrices and the legacy-ID migration failure that real WTA history exposed.
- [x] Rebuilt real ATP and WTA outputs. Each tour currently publishes one live Cincinnati 96-player /
      128-slot, seven-round scenario with 14 editable real matchups. Exact champion mass is within
      serialized tolerance of 1.0 and agrees with the tournament display to four decimals. Lazy shard
      sizes are 949,103 bytes ATP and 943,292 bytes WTA; compact performance indices are 23,436 and
      23,694 bytes. They cover 183 ATP and 185 WTA players. Upcoming timelines cover 75/75 ATP rows
      and 72/72 WTA rows; WTA also exercises the honest single-observation state.
- [x] Real-data browser QA covered the connected bracket and a shareable underdog lock, candidate
      tooltips/residual mass, desktop and narrow mobile containment, Match Center disclosure and
      frozen timeline table, and above/below expectation dossier and Trends states. It also exposed
      and fixed stretched whole-card links intercepting the adjacent evidence disclosure.
- [x] Final verification against git tip `8abe7d7`: `622 passed` in the full Python suite; Ruff passed;
      `260 passed` across 21 web files; ESLint completed with zero errors and the same nine existing
      React effect warnings; all 24 static routes built successfully; the real-artifact
      `data.health --gate` passed; and `git diff --check` passed. Quick real-data export took 75.2s
      ATP and 53.3s WTA after shared acquisition.

Retained fail-closed paths: an event without a stable registry ID, complete ordered geometry, or full
model coverage receives no Scenario shard and keeps Actual draw; a legacy/ambiguous forecast receives
no guessed timeline; insufficient player history is labelled as such; scenarios can lock only currently
known unresolved matchups and never projected future pairings. No commit, push, or production deploy was
performed, and unrelated in-progress WTA coverage and other local workspace changes were preserved.

## Matches worth watching and prediction explanation 2.0 implementation review (2026-08-17)

- [x] Shipped `watch-v1` on every predictable upcoming row with the pinned 30/25/15/15/15
      weighting, stable ranks, explicit factor availability, and no change to match probabilities or
      chronological schedule order. The Match Center and home page share the same ranking contract;
      copy identifies it as a product ranking rather than a prediction of entertainment quality.
- [x] Shipped exact title-odds leverage through the scenario generation and stable match identity,
      plus bounded closeness, surface-Elo quality, charted style contrast, and tier/round stakes.
      Missing style or scenario coverage contributes no bonus and remains unavailable. On the real
      artifacts, ATP scores span 34.8–67.2 (mean 53.2) and WTA scores span 27.0–66.9 (mean 51.5).
      Style is available for 52/75 ATP and 53/72 WTA matches; exact title leverage is available for
      the 13 ATP and 12 WTA known open matches that join to the released Cincinnati geometry.
- [x] Shipped `evidence-v1` over the exact inference row, grouped into surface Elo, serve/return,
      form, rest/workload, home advantage, H2H, and style. Each group carries availability, oriented
      facts, supporting player, and signed neutralization sensitivity. The shared UI leads with the
      strongest signals and permanently labels them model evidence—not causal or additive reasons.
- [x] Restored prediction-time context parity for dated workload/rest/form, H2H, host country,
      tournament tier, and round. New forecast snapshots freeze evidence at first sighting; historical
      cards do not recompute it. All real upcoming rows have Elo, point, form, rest, and home evidence;
      H2H covers 69/75 ATP and 66/72 WTA, while style follows the 52/75 and 53/72 charting coverage.
- [x] Added compact upper-triangle basis-point evidence arrays to lazy predictor shards with
      orientation-safe browser decoding. Final hard-Bo3 matrix shards are 457,454 bytes ATP and
      466,253 bytes WTA, replacing the initial roughly 2.8 MB pretty-printed prototype and remaining
      below the earlier component-only predictor payload noted in this log. Upcoming payloads are
      601,582 bytes ATP and 588,474 bytes WTA; scenario and performance payload sizes remain 949,103 /
      943,292 and 23,436 / 23,694 bytes respectively.
- [x] Extended the pre-upload and post-deploy contracts for ranking arithmetic, factor bounds,
      identity/generation joins, seven-group evidence vocabulary/orientation, scenario conservation,
      timelines, and performance arithmetic. Real ATP/WTA outputs pass `data.health --gate`; malformed
      or stale identity, probability, evidence, and score states fail closed, while missing optional
      style/bracket inputs degrade honestly.
- [x] Final verification against git tip `8abe7d7`: 624 Python tests passed; Ruff passed; 261 web
      tests passed; ESLint completed with zero errors and the same nine React effect warnings; all 24
      static routes built; and `git diff --check` passed. Browser QA covered desktop and 390px Match
      Center ranking/evidence, arbitrary Predictor evidence, exact Scenario locking/URL/undo impact,
      player and Trends performance, and found no horizontal overflow or browser console errors.

No commit, push, or production deploy was performed. Generated forecast and Kalshi ledger verification
diffs were removed after the real-artifact audit, and unrelated in-progress workspace changes remain
untouched.

## WTA coverage and lower-ranked state research review (2026-08-17)

- [x] Reproduced the starting gap and repaired current-season acquisition. WTA 2026 moved from
      86.48% serve-stat coverage to 95.78% (1,817/1,897), versus ATP's current 98.59%; the
      non-both-top-50 population moved from 84.08% to 95.36%. WTA 2025 remains 80.51%
      (2,008/2,494; non-both-top-50 80.34%) because the first-party API still returns zero usable
      totals for Australian Open, Roland Garros and Wimbledon rows despite official match pages
      displaying stats. The retained 2025 holes are AO 127, RG 127 and Wimbledon 64 matches.
- [x] Refactored first-party WTA acquisition around one explicit year and main/lower/all scope.
      It now handles legacy/current level vocabularies, qualifying versus WTA 125 roles, the
      provider account header, stable source match IDs, zero/inconsistent payload rejection,
      response-cache resume, deterministic-404 versus transport failure, non-regressive match
      union and atomic year writes. A retry-exhausted outage aborts the year; a historical cached
      404 remains a measured source hole rather than manufacturing an outage.
- [x] Backfilled and individually censused 2016–25 lower data, one completed year per process:
      564, 1,104, 1,152, 1,247, 652, 1,337, 1,731, 1,970, 2,207 and 2,786 rows respectively.
      The ten files contain 14,750 raw rows / 14,561 stable source identities; the production-shaped
      arm retains 14,560 rows (9,009 qualifying, 5,551 WTA 125) after exact boundary dedup and
      cleaning. Every written row has a positive serve total and nonblank unique event/source ID.
      The 2016–19 API is increasingly patchy, and 2015 WTA 125 detail remains unavailable, so 2016
      is the honest start boundary.
- [x] Hardened population admission. Lower files are always read as classification evidence so a
      higher-priority historical duplicate cannot survive as falsely-main, but their unique rows
      enter state only behind the WTA-specific flag. Baseline and state arms contain the identical
      128,822 main rows. Walk-forward and final training centrally filter to main by default; lower
      combiner fitting requires an explicit research-only `allow_lower=True`. Production
      `INCLUDE_WTA_LOWER_STATE` remains false.
- [x] Made the state A/B genuinely chronological. The first run changed 2010 predictions because
      serve league/surface priors were aggregated over the whole augmented frame. The corrected arm
      freezes those priors on the identical main population and now hard-fails unless every
      pre-2016 prediction is bit-identical; final 2010–15 deltas are exactly zero.
- [x] The corrected combined qualifying+125 state arm formally passes the headline arbiter:
      tune d=+0.00012±0.00030, validation d=+0.00127±0.00086 and full d=+0.00054±0.00037.
      Affected outside-top-50 matches improve +0.00164±0.00076 and the frozen Kalshi/outside-50
      subset improves +0.00391±0.00507 (n=351), but both-top-50 matches regress
      -0.00169±0.00055. Qualifying-only adds negligible target benefit (+0.00023±0.00064) and
      worsens the Kalshi slice; WTA-125-only improves the target slice but fails tune
      (d=-0.00001±0.00015). Because the only passing combined arm has a concentrated ~3-SE
      top-50 regression, state ingestion is not adopted globally and no lower rows are admitted to
      combiner training. A later targeted/dual-state design needs its own full gate.
- [x] Verification against git tip `8abe7d7`: 627 Python tests passed; repository-wide Ruff passed;
      WTA source health reports results/stats through 2026-08-17 with 95.78% current-season stats
      and zero output problems; the independent pre-upload output gate passed; `git diff --check`
      passed. Raw WTA lower CSVs and response caches remain local/ignored research data. No commit,
      push, release-asset mutation or production deploy was performed; unrelated concurrent
      scenario/watch/evidence changes were preserved.

## Branded domain and automated X publishing plan (2026-08-17)

Status: proposed for owner approval; no domain purchase, account action, credential change, post, or
production implementation has been performed.

- [ ] Lock the public brand before social launch. Prefer `deuceforecast.com` (no RDAP registration
      record found on 2026-08-17; the registrar checkout remains authoritative), keep DEUCE as the
      product name, and check the matching X handle before purchase. Register the domain in the
      owner's account with 2FA, WHOIS redaction, DNSSEC, auto-renew, and a recovery contact.
- [ ] Attach the apex and `www` domain to the existing Firebase Hosting site rather than rebuilding
      or migrating it. Choose one canonical hostname and redirect the other; keep the current
      `web.app` address working. Update `SITE_URL`, metadata/canonicals, JSON-LD, OG/Twitter cards,
      README links, sitemap/robots output, deployment environment URL, and the live verifier. Prove
      the new origin, redirects, certificate, cache headers, deep links, and fresh data live before
      using it in a post.
- [ ] Create one official DEUCE X account and developer app. The profile should disclose that posts
      are automated model forecasts, link the human operator through X's automated-account label,
      and use matching avatar/header/bio assets. Store OAuth/API credentials only as scoped GitHub
      Actions secrets; enable a developer-console spend cap and alerts.
- [ ] Build a separate `social` publisher that can never delay or block the hourly model refresh.
      It reads the latest successfully deployed public JSON—not training state—and posts only when
      live `health.json` is green, its `generatedAt` matches the verified deploy, and every cited
      event/player/probability is still present in that release.
- [ ] Make fact selection deterministic. Candidate types are: morning ATP/WTA “matches worth
      watching” slate; one match spotlight with probability and the strongest available evidence;
      an exact title-race/scenario change when a connected draw exists; riser/faller or graded
      track-record context; and an occasional model explainer. The model may phrase supplied facts
      but may not invent, recalculate, browse for, or silently omit their provenance. Slate and
      spotlight candidates must be imminent on the published schedule before watch rank or event
      prestige is considered, so a future draw cannot crowd today's active tournament out.
- [ ] Target up to two useful posts per day rather than forcing two near-duplicates: a morning slate
      around 09:00 ET and an afternoon/evening spotlight around 17:30 ET, alternating ATP/WTA lead
      position and skipping a slot when freshness, novelty, or coverage fails. Never auto-post on
      trends, tag players, reply, like, follow, DM, or repost as an engagement tactic.
- [ ] Add a constrained AI copy step in the isolated social workflow, reusing the existing
      standard-library OpenRouter transport pattern. Require structured output, one truthful hook,
      one canonical deep link with a campaign code, at most one relevant hashtag, an explicit
      model/as-of cue, and ordinary-post length below 280 characters. Reject betting guarantees,
      injury/news speculation, causal claims, harassment, clickbait, unsupported superlatives, and
      any number/name absent from the source packet; use a tested deterministic template if the AI
      call is unavailable or its output fails validation.
- [ ] Render consistent, code-generated PNG graphics rather than fresh generative art: (1) a
      matchup probability card, (2) a three-match daily slate, (3) a title-odds/scenario swing card,
      and (4) a weekly calibration/track-record card. Use the site's typography and palette, a safe
      single-image aspect ratio, large mobile-readable labels, non-color cues, an “as of” timestamp,
      model-forecast labeling, and no unlicensed player photos, tour logos, or broadcaster assets.
      Generate and attach concise alt text from the same validated fact packet.
- [ ] Add at-most-once publication semantics. Serialize the workflow; build, render, and validate
      before reserving a date/slot/content hash in a durable `social-state` branch; check the recent
      account timeline before the write; and fail closed on an unavailable dedupe check or an
      ambiguous API response. Record the exact source packet, copy, graphic hash, post ID/URL, model
      response, validation result, and failure reason without recording secrets.
- [ ] Gate the new user-facing channel with tests: malformed/stale health, missing matches, changed
      probabilities, complement arithmetic, placeholder identities, bad deep links, repeated copy,
      disallowed claims, character counting, graphic overflow and accessibility, OAuth signing,
      media/post failures, duplicate/manual reruns, dry-run behavior, and deduplicated social-health
      alerts. CI uses fixtures and a fake X server; it must never publish a real post.
- [ ] Roll out in three explicit stages: seven days of artifact-only dry runs; fourteen days where a
      human reviews the proposed copy/graphics before publication; then a separate owner decision to
      enable autonomous posting. Keep a one-switch kill control and a manual preview/dispatch path.
- [ ] Measure the pilot with per-slot UTM parameters and a weekly report covering posts attempted,
      skips/failures, impressions, engagement rate, profile visits, and site clicks where available.
      After 30 live days, compare content types and posting windows, keep only material differences,
      and decide whether two posts per day is better than one high-quality post.

## Live/upcoming overlap repair (2026-08-19)

Status: implemented; pre-push verification complete, with live verification required after the
production push.

- [x] Preserve ESPN's stable event id on browser-polled live matches and share one live-match state
      between the live ticker and the surrounding page.
- [x] Remove only exact same-event, same-player-pair live matches from scheduled/"Next up" views;
      keep the hourly pre-match forecast available as history rather than showing it as still next.
- [x] Add focused unit coverage for event-id and unordered-player-pair matching, update the deployed
      UI contract so an old bundle cannot pass verification, and run web tests, lint, and the live
      deployment verifier after the production push.
- [x] Add a review section with the observed root cause, files changed, verification results, and
      any residual timing risk before committing or deploying.

### Review

- Root cause: `LiveTicker` owned a minute-polled ESPN state that the hourly scheduled surfaces could
  not observe, and `fetchLiveMatches()` discarded the event's stable ESPN id. The same active pair
  could therefore remain in `upcoming.json` and render with its stale pre-match probability.
- Repair: the page owns one `useLiveMatches()` poll; ESPN's `espnId` survives parsing; the overview,
  tournament footer, match-center schedule, and watchlist all use `excludeLiveMatches()`, which
  requires the same exact event id and unordered normalized player pair. The source forecast stays
  in the artifact for point-in-time/final history.
- Gate: both affected routes now advertise `exact-event-unordered-pair-v1`, the match-center contract
  advanced to `live-dedupe-v4`, and the post-deploy verifier rejects an old or partial bundle.
- Verification before push: 111 focused tests and all 265 web tests passed; the production build
  passed; ESLint reported zero errors and nine unchanged warnings in unrelated files. Local browser
  checks confirmed both route contracts, no active pair in the Upcoming tab, and no console errors.
- Residual risk: if ESPN is unavailable on first load, the schedule remains visible because there is
  no authoritative live state to join; a later successful visibility/poll refresh removes overlaps.
  The existing live-score error state remains explicit on the match center.

## MCP charting health false-alarm repair (2026-08-19)

Status: implemented and verified locally; approved for production deployment.

- [x] Reclassify an old newest-charted-match date as an informational coverage note, while keeping
      missing or unreadable charting files as a data-health failure. The MCP career-style input is
      volunteer batch-updated, and its official file history includes 145–200 day update gaps, so
      match age cannot establish that its repository moved or froze.
- [x] Make the daily full-source download report incomplete MCP fetches through the existing
      post-deploy source-download failure path, so an actually moved, renamed, unreachable, or
      malformed source is detected directly without preventing deployment of the last good data.
- [x] Replace the threshold-relative false-positive test with focused coverage for stale-but-usable
      charting data, absent data, and incomplete MCP downloads; run the relevant Python, workflow,
      integrity, and formatting checks.
- [x] Record the gate-design lesson, add a review section with the observed root cause and evidence,
      commit only the repair paths, push to production, and verify the resulting workflow and live
      health artifact are green.

### Review

- Root cause: `HEALTH_MAX_CHARTING_AGE_DAYS = 90` treated the newest match date inside MCP as a
  repository liveness signal. The official repository was still on `master` with the same files;
  Overview commits on 2025-06-14, 2025-12-31, and 2026-05-25 prove that 145–200 day batch gaps are
  normal. The latest workflow deployed successfully and passed all live-serving checks, then its
  advisory health step failed only when ATP coverage crossed 91 days.
- Repair: charting coverage older than 90 days remains visible as a healthy note; only missing or
  unreadable local charting data is a health problem. The daily full downloader now validates each
  MCP CSV, falls back from invalid HTTPS payloads to the authenticated GitHub transport, writes
  atomically, preserves the last good file, and reports every exhausted filename through the
  existing non-blocking source-download alert.
- Gate: the old threshold-relative test was replaced with explicit stale-note and absent-data
  behavior. Downloader coverage proves invalid-payload fallback, exact failure reporting, and
  last-good preservation; the strict-source policy now treats any named MCP failure as actionable.
- Verification before push: 124 focused and all 628 Python tests passed; repository-wide Ruff and
  `git diff --check` passed; the real MCP fetch validated all 16 files; regenerated health is green
  with zero output problems and the ATP 91-day row rendered as a note; the pre-deploy integrity
  gate passed. All 265 web tests and the production build passed; ESLint reported zero errors and
  nine unchanged warnings in unrelated files.
- Residual risk: MCP can stop publishing new charted matches without failing transport, but there is
  no upstream freshness contract that makes such a delay actionable. Coverage age remains visible
  on `/health`; an actual path, payload, or availability failure alerts on the next daily full run.

## Portfolio README audit (2026-08-20)

Status: in progress.

- [ ] Audit the root GitHub README against the current model, data pipeline, web experience,
      workflows, and recent commits.
- [ ] Reframe the README for portfolio readers: lead with the live product, measurable outcomes,
      differentiating engineering decisions, and concise visual proof.
- [ ] Correct stale source-health, WTA lower-tier, and product-surface claims without changing
      measured model results unless the repository contains newer reproducible evidence.
- [ ] Re-run the recent history check, validate links and commands, inspect the final diff, and add
      a review section documenting what changed and how it was verified.

Scope correction from owner: portfolio framing must preserve and clearly explain operational
detail. The README should remain technically substantive about data acquisition, fallbacks,
training cadence, deployment gates, monitoring, and reproducibility; improve the hierarchy rather
than reducing those details to marketing copy.

## Home-to-bracket discovery (2026-08-20)

Status: implemented, deployed, and verified in production.

- [x] Re-home Brackets from the Matches navigation group to Forecasts, and make Brackets a primary
      mobile destination so the feature is not hidden behind the all-pages sheet.
- [x] Add one event-specific bracket URL helper that prefers the stable `espnId`, preserves the ATP/
      WTA tour, and selects Actual, Forecast path, or Scenario without joining on a display name.
- [x] Put an obvious bracket-lab entry on the home page's current-tournament glance card and add
      explicit Actual draw, Forecast path, and What-if actions to current/released tournament cards.
      Open Forecast path from the primary one-click entry when a scenario shard exists, fall back to
      Actual draw otherwise, and fail closed when no complete bracket is available.
- [x] Add focused URL, navigation, and rendered-card coverage; run the full web tests, lint, and
      production build; browser-check ATP and WTA at desktop and mobile widths; reconcile recent git
      history; then append a review with the exact behavior and verification results.

### Review

- Discovery: the current tournament's above-the-fold glance card now opens its event-specific
  Forecast path when exact scenario data exists, while every complete-draw card exposes Actual draw,
  Forecast path, and Try what-if actions as coverage permits. Brackets moved from Matches to
  Forecasts on desktop and replaced Predictor as a primary mobile destination.
- Identity and degradation: every link uses the stable `espnId` and preserves the tour. A complete
  draw without a scenario shard gets Actual only; missing ids and partial/seeded draws get no guessed
  bracket link.
- Gate: the deployed home route now advertises
  `stable-event-id+actual+forecast+scenario-v1`, and post-deploy verification rejects an old or
  partial bundle that omits the new discovery contract.
- Verification: 271 web tests passed; the production build generated all 24 routes; ESLint reported
  zero errors and nine unchanged warnings. Desktop and 390px browser QA covered ATP/WTA home links,
  the Forecasts menu, all three card actions, exact Cincinnati event selection, WTA tour state, no
  console errors, and no horizontal overflow.
- Deployment: commit `0a58938` was pushed to `master`; production workflow run `32444147592` passed
  tests, integrity, Firebase deploy, live verification, data-health, and deploy-health. An independent
  production verifier passed 20/20 checks, and the live WTA home CTA opened Cincinnati Open in
  Forecast path mode with the correct event id.

## Portfolio README audit review (2026-08-20)

Status: complete; documentation-only changes, not committed or deployed.

### Review

- Audit result: the GitHub README was materially current through the August 17 product expansion,
  but it still said no WTA lower-tier overlay existed, described MCP content age as a source outage
  signal, omitted the current match-center/forecast products, and understated the production gates.
- Portfolio update: the root README now leads with the live product and measurable results, then
  explains the 42-feature hybrid, adoption protocol, source and identity strategy, hourly/daily
  lifecycle, failure semantics, monitoring, repository structure, reproducible bootstrap, and
  honest limitations. Operational detail remains concrete but is grouped for skimmability.
- Technical-doc correction: `tennis_model/README.md` now distinguishes the acquired WTA lower-tier
  research overlay from disabled production-state admission, and describes health checks by their
  current source contracts.
- Evidence: both shipped metadata files list 42 features; config pins five ensemble fits and keeps
  WTA lower state disabled from its 2016 source boundary; package metadata confirms Next.js 16 and
  React 19; workflow definitions confirm the :17 hourly refresh, 06:00 daily retrain, pre-deploy
  gate, live verifier, weekly snapshot, issue reporters, and 26-hour watchdog. The final recent-log
  pass included the August 19 live-overlap and MCP-health repairs.
- Verification: all relative links in both READMEs resolve; `git diff --check` passes; the documented
  downloader, pipeline, and CLI entry points all accept the shown arguments. Full test suites were
  not rerun because no executable code changed. Unrelated concurrent navigation work and the
  pre-existing task-log edits were left untouched.

### Publication

- Owner authorized commit and deployment. The path-scoped documentation commit was rebased onto the
  latest remote `master` and published as `7bd5ebe` (`docs: refresh portfolio README`). The remote
  README blob matches the verified local artifact. GitHub's README is live; the Firebase workflow
  was intentionally not dispatched because no website artifact changed and documentation paths are
  excluded by `refresh.yml`.

## Gated WTA dual-state model (2026-08-22)

Status: implemented and verified after owner authorization on 2026-08-22.

Implementation authorized by owner on 2026-08-22.

- [ ] Build a default-off dual-state research path over one canonical match population: preserve a
  main-draw-only state bundle, build a lower-tier-enriched bundle, score the exact same main-draw
  rows, freeze serve baselines, and assert bit-identical output before the 2016 lower-tier boundary.
- [ ] Define one shared deterministic gate from pre-match main-draw evidence already available at
  walk and prediction time. Pre-register a small main-match-count threshold grid, tune it on
  2010-19 only, and select the enriched bundle only when either player lacks sufficient main-draw
  history; do not use post-match information or inference-only rank data.
- [ ] Freeze the selected gate and run the full bagged walk-forward arbiter on 2020+ validation.
  Report overall, tune, validation, per-year, both-top-50, outside-top-50, gate-eligible count bands,
  and frozen Kalshi deltas. Require the normal adoption gate, a positive target slice, and no
  material both-top-50 regression before production admission.
- [ ] If and only if the arbiter passes, wire the dual state into production: keep the feature schema
  and main-draw combiner population unchanged, store both complete state bundles in the predictor,
  use the same gate helper for walk time and inference, share main-only metadata, add a config
  fingerprint, and bump the inference schema/staleness contract.
- [ ] Add focused tests for row alignment, threshold boundaries, complete-bundle selection, player
  orientation, unseen players, walk/inference parity, serialization/staleness, unchanged ATP output,
  unchanged WTA scoring population, and the quick-refresh path.
- [ ] Run focused and full Python tests via `uv`, lint/type checks that cover touched code, the full
  WTA arbiter, pipeline/health checks if adopted, `git diff --check`, and a final recent-log review.
  If the gate is rejected, remove production wiring and retain only the reproducible experiment
  result required by the research ledger.

Implementation authorized by owner on 2026-08-22. Starting with the default-off research path and
shared walk/inference gate; production admission remains contingent on the frozen arbiter.

### Review

- [x] Built the row-exact dual-state harness over 128,822 unchanged WTA main-draw rows and 14,560
  qualifying/125 state rows. Main-only pre-match counts own the orientation-safe gate; all 42 model
  inputs plus component probabilities switch as one bundle, while identity/audit metadata remains
  baseline-owned. Pre-2016 features and predictions are bit-identical.
- [x] Pre-registered thresholds 8/16/32/64 and selected on 2010-19 only under production five-model
  bagging. Tune deltas were +0.00021±0.00016, +0.00032±0.00020, +0.00042±0.00023, and
  +0.00031±0.00025 respectively, freezing the 32-main-match threshold before validation.
- [x] Rejected the first mixed-training implementation despite its normal gate pass: retraining one
  shared combiner moved protected rows (-0.00089±0.00014) and retained a both-top-50 regression
  (-0.00118±0.00025). Reworked the architecture so every fold fits/calibrates once on the unchanged
  main-only frame and the gate changes eligible prediction inputs only; recorded the general lesson.
- [x] The corrected frozen arbiter passed every admission condition: tune +0.00042±0.00023,
  validation +0.00098±0.00066, full +0.00063±0.00028, outside-top-50 +0.00145±0.00059,
  both-top-50 -0.00007±0.00012 (inside the safety SE), eligible rows +0.00329±0.00148, and
  protected rows exactly +0.00000±0.00000. The frozen Kalshi/outside-50 slice was noisy and negative
  (-0.00157±0.00359, n=352), so it remains a reported benchmark rather than an adoption veto.
- [x] Adopted production threshold 32. The predictor now serializes main-only and enriched
  Elo/serve/context bundles, shares main-only metadata, selects from main-state counts at inference,
  and carries inference schema 3. Full/quick pipelines keep health/export match rows main-only;
  walk-forward accuracy and standalone Kalshi backfills use the same baseline-combiner state gate.
- [x] Extended staleness and integrity contracts. Quick mode rejects a missing/partial/drifted
  secondary state; method.json publishes the gate; predictor-derived meta proves threshold/readiness;
  the WTA output gate blocks a declaration/artifact mismatch without imposing the WTA contract on
  independently stale ATP artifacts.
- [x] Rebuilt the real WTA predictor and outputs. Artifact audit: threshold=32, all lower states
  present, schema=3, quick guard current, 5,313 main-state players vs 6,047 enriched-state players,
  public meta remains 128,822 matches / zero WTA-125 display rows. The 2016-26 production backtest
  contains 26,038 matches (accuracy .6783, log loss .5936, Brier .2043). Forecast/Kalshi ledgers were
  refreshed by the normal full pipeline (73 forecasts; 887 scoreable WTA market rows).
- [x] Verification: 637 Python tests; 271 web tests; TypeScript; Next.js production build; ESLint with
  zero errors (nine pre-existing effect warnings); compileall; git diff check; real WTA full + quick
  builds; and the pre-deploy integrity gate. The only health output is the existing advisory that ATP
  artifacts/model are five days old. Final recent-log reconciliation used HEAD/origin master
  8519492 and confirmed the August 19-20 source-health, forecast, bracket, and README changes.

## Hourly refresh latency + sharded upcoming feed (2026-08-22)

Status: proposed; awaiting owner check-in before implementation.

- [x] Establish a reproducible serial quick-export baseline, then add one low-overhead timing seam
      with per-tour elapsed lines for `load_matches` (including merge/clean/sort detail), event
      projection, scenario generation, upcoming enrichment, and tracking/log grading. Keep timings
      observational: they must not change best-effort error behavior or become a deploy dependency.
- [x] Cache each tour's schema-normalized historical source frame under the existing persisted
      `tennis_model/data` cache. Key it by an explicit cache/schema version, source-file fingerprint,
      Python/pandas compatibility, and any normalization inputs; write atomically, treat corrupt or
      stale entries as misses, and prove cold/warm frames (including attrs/dtypes) are equivalent.
- [x] Build the decorated upcoming snapshot once per export, after tracking has appended the current
      hourly observation, instead of writing it once in `export_all` and rebuilding it in
      `export_forecast_products`. Add focused call-count/order coverage so the latest movement still
      reaches the same deploy and a tracking failure still degrades safely.
- [x] Run ATP and WTA quick tour exports concurrently only after shared live/draw/ranking downloads
      finish. Keep tour-local outputs, caches, logs, mirrors, and returned frames isolated; preserve
      the single-tour path; make worker failures surface; and test real overlap plus serial/parallel
      artifact parity before adopting the concurrent path.
- [x] Replace the monolithic `upcoming.json` web contract with `upcoming-index.json`: compact home
      highlights (the next few rows per event plus top watch candidates), stable per-event references,
      counts, and generation metadata. Publish compact per-event match shards and separate per-event
      evidence/history shards keyed by stable match identity; remove obsolete legacy/stale shards.
      The home page must fetch only the index, schedule/match-center routes must fetch event rows only
      when their upcoming surface is used, and evidence/history must load only for the selected or
      expanded matchup. Preserve exact event-id joins and live-match exclusion behavior.
- [x] Extend `read_outputs()` and `output_problems()` to require the index, reject unsafe/missing/
      corrupt/duplicate shard references, reconstruct every full upcoming row, and run the existing
      probability/component/evidence/history/watch/bracket invariants over that reconstruction. Add
      producer, cache-invalidation, pipeline-concurrency, health-gate, client-loader, and payload
      tests; run full Python and web suites, TypeScript, lint, production build, pre-deploy gate, and
      cold/warm serial/parallel benchmarks. Target a current-feed home index below 50 KB raw and at
      least a 90% raw-byte reduction versus the legacy payload, then append exact timings, sizes, and
      verification results in a review after reconciling the recent git log.

### Review

- [x] Added stage timings for match fingerprint/cache/merge/clean/bios/sort/write, event projection,
      scenario generation, upcoming enrichment/decorating, and forecast tracking. The owner-provided
      last serial quick baseline was 595s (ATP 348s + WTA 216s); the first cold concurrent run
      completed both tours in 237.6s, and the warm concurrent refresh completed in 34.49s: 94.2%
      faster than baseline and about 17.3x the refresh throughput.
- [x] Added atomic, compatibility- and content-fingerprinted historical and fully normalized match
      caches under the ignored `data/cache` tree. Production-size ATP load went 58.237s cold to
      0.250s warm (284,226 rows); WTA went 41.654s to 0.153s (128,822 rows). The real warm quick run
      recorded 0.392s ATP and 0.106s WTA cache reads, with attrs/dtypes, invalidation, and corrupt-cache
      fallbacks covered by tests.
- [x] Upcoming enrichment is prepared once and reused for tracking and the post-tracking export;
      quick all-tour exports run in a two-worker barrier after shared downloads, while single-tour
      mode remains serial and worker failures propagate. The warm run overlapped 13.2s ATP and 13.3s
      WTA tour exports rather than adding them.
- [x] Replaced the legacy file with generation-bound index, event, and evidence shards. ATP's current
      home payload fell from 601,582 to 3,644 raw bytes (770 gzip, 99.39% raw reduction); WTA's fell
      from 10,703,909 to 5,247 raw bytes (966 gzip, 99.95%). The integrity gate reconstructs all rows
      and re-runs the prior semantic invariants; the deploy verifier follows and validates every
      referenced shard; stale legacy/shard files are removed before export.
- [x] In-app browser verification proved both tour home pages fetch only `upcoming-index.json`, the
      match center fetches event shards only after opening Upcoming, and one evidence shard appears
      only after expanding Model evidence; ATP/WTA rendered without console errors. Verification also
      passed 652 Python tests, 275 web tests, TypeScript, compileall, Next's 24-route production build,
      ESLint with zero errors (nine unchanged warnings), the real pre-upload gate, and
      `git diff --check`. The final log reconciliation used HEAD 8519492 and preserved the concurrent model and
      draw/live-odds work already present in the dirty tree.

## US Open draw identity + live-odds semantics (2026-08-23)

Status: proposed; awaiting owner check-in before implementation.

- [ ] Quarantine the false US Open attachments on both tours: WTA event `189-2026` currently points
      to the 2026 Wimbledon women's draw, and ATP event `189-2026` points to the 2026 French Open
      men's draw. Add exact per-tour, per-`espnId` Wikipedia draw locators for the not-yet-published
      US Open articles so a missing article yields no complete bracket rather than a different Slam.
- [ ] Make Wikipedia title resolution fail closed when an ESPN event name has no distinctive anchor
      and no explicit draw locator. Keep metadata aliases and draw locators separate, and cover the
      generic-only name, correct mapped title, wrong-gender result, and missing-page cases offline.
- [ ] Revalidate a retained Wikipedia attachment while its event is live/upcoming before the settled
      cache shortcut can return it. A cached source identity that cannot be proved against the current
      event must be dropped; a validated completed-event cache may retain the existing immutable path.
- [ ] Extend draw-source uniqueness from official PDFs to every published/cache source identity:
      one `drawSourceId` or canonical `drawSourceUrl` may attach to only one ESPN event per tour.
      Quarantine producer duplicates, add a blocking `output_problems()` invariant and regression,
      and have the post-deploy verifier fetch both `brackets.json` files and enforce the same rule.
- [ ] Relabel the live ticker and accessible probability text as **pre-match model odds**. Do not add
      score-conditioned probabilities in this round: the current scoreboard/parser exposes set/game
      totals but does not preserve a reliable server + point state for the existing Markov model.
- [ ] Run focused draw/Wikipedia/health/live/verifier tests, then the full Python suite via `uv`, web
      tests, TypeScript, lint, production build, pre-deploy gate, `git diff --check`, real artifact
      regeneration, and a final live/recent-log reconciliation. Append a review with the quarantined
      artifact evidence and verification results; do not overwrite the concurrent model/latency work.

## Historical incident + one-off-fix automation audit (2026-08-22)

Status: complete; all four implementation rounds were subsequently authorized, shipped, and
verified in production.

- [x] Inventory every repository commit from inception through current HEAD, classifying routine
      data/merge churn separately from substantive incidents, fixes, safeguards, and operational
      changes; correlate repository evidence with GitHub issue and workflow-alert history.
- [x] For each failure class, record its root cause, original detection path, regression coverage,
      present coverage in the pre-upload integrity gate or post-deploy verifier, and any remaining
      interval where a bad artifact or stale service can look green.
- [x] Find repeated manual or one-off remedies that can become shared invariants, contract/parity
      tests, deterministic registry proposals, state-machine checks, scheduled canaries, or reusable
      CI alert helpers. Rank candidates by recurrence, user impact, detection latency, false-positive
      risk, maintenance cost, and overlap with safeguards that already shipped later in history.
- [x] Reconcile the resulting recommendations with current uncommitted work and the latest git log,
      then append a review containing the hash-backed incident map and a small implementation slate
      with exact files/tests. Do not change production behavior until the owner approves that slate.

### Review

Audit status: complete; production implementation and final Round 4 enforcement are live.

- [x] Accounted for all 308 production commits through `origin/master` `b1b8579`: 128 in
      `316a209..b220ed5`, four late-July-9 bridge commits, 110 from July 10-31, and 66 from
      August 1-22. Routine data/docs/research/merge churn is separated from 186 substantive,
      product, or hardening commits in the full audit.
- [x] Reconciled all 20 closed GitHub issues, the #1/#16 PR-number gaps, and 96 failed workflow
      runs. The three largest repeated gate-block episodes account for 27 failures; their output
      never reached an actionable issue because the gate stopped before the health reporter.
- [x] Verified the two highest-confidence open defects: issue #21 falsely recovered because the
      run-over-run match baseline ratcheted down, and total ESPN acquisition failure is caught and
      printed without a same-run health receipt.
- [x] Ranked the remaining automation work without re-proposing safeguards that already shipped.
      The immediate slate is: (1) tested pipeline/gate/workflow reporting plus watchdog extraction,
      (2) a population-versioned high-water baseline, and (3) per-tour ESPN acquisition receipts.
      Stable finding codes and production-shaped incident replay are the next consolidation round.
- [x] Reconciled against the dirty tree. The active US Open work already covers exact draw locators,
      fail-closed generic names, active cache revalidation, duplicate source quarantine, and both
      pre/post-deploy invariants; the audit deliberately does not duplicate it. The stage-status
      proposal should extend the active timing seam later.
- [x] Full evidence, issue ledger, recurring-class map, ranked backlog, exact files/tests, and the
      compact commit coverage ledger are in
      [`tasks/history-audit-2026-08-22.md`](history-audit-2026-08-22.md). No executable behavior was
      changed and no tests were required for this documentation-only audit.

## US Open draw identity + live-odds semantics review (2026-08-23)

Status: complete locally; implementation is not committed or deployed.

- [x] Confirmed the bad attachment on both tours, not only WTA: ESPN event `189-2026` had retained
      the 2026 French Open men's Wikipedia draw on ATP and the 2026 Wimbledon women's draw on WTA.
      Both cached rows and both published brackets are now absent locally while the exact 2026 US
      Open draw articles remain unavailable.
- [x] Added exact per-tour, per-`espnId` draw locators and made generic-only Wikipedia resolution
      fail closed. Active Wikipedia rows are re-resolved before the settled shortcut; a rejected
      current row cannot return through retention, and quarantine can persist an empty cache.
- [x] Quarantine any source id or canonical source URL attached to multiple ESPN events. The
      producer removes every ambiguous attachment, the pre-upload gate inspects the raw cache as
      well as published bracket payloads, and the post-deploy verifier checks both tour payloads.
- [x] Changed the ticker and accessible probability copy to **pre-match model odds**. In-play odds
      remain out of scope because the current ESPN scoreboard/parser does not preserve reliable
      point and server state for the existing Markov model.
- [x] Regenerated both draw caches and the mirrored web artifacts through the normal quick path.
      Neither tour contains `189-2026`, and neither the raw caches nor published brackets contain a
      duplicate source attachment. The local post-deploy helper reports zero source problems.
- [x] Verification: 653 Python tests and 275 web tests pass; the 141 focused Python and 52 focused
      web regressions pass; TypeScript, bytecode compilation, the production web build, and
      `git diff --check` pass. ESLint reports zero errors and nine pre-existing warnings.
- [x] Preserved concurrent model, latency, audit, and web work. The quick refresh also changed two
      tracked ATP evaluation artifacts that were clean at task start; sandbox policy blocked their
      restoration without explicit owner approval, so they remain visible in the working tree.

## Historical reliability audit — Round 1 automation (2026-08-23)

Status: implementation authorized by owner for Round 1A-1C; in progress.

- [ ] Add an optional atomic structured report to `health --gate` without touching the sentinel's
      deployed `health.json`. Give every load-bearing refresh stage a stable step id, then add a
      tested `pipeline-health` reporter that records the exact failed stage, gate findings, mode,
      and run URL while treating skipped/unknown outcomes explicitly.
- [ ] Add a terminal `if: always()` workflow-health job so push-test failures, refresh jobs that
      never start, timeouts, cancellations, and runner/setup failures reach the same deduplicated
      incident path. Keep upstream pipeline failures separate from `deploy-health` and ensure a
      successful complete run closes the standing pipeline issue.
- [ ] Extract the watchdog's inline issue branching into a tested script, retain its 26-hour
      last-resort liveness contract, and extend the no-inline-alert meta-test across every workflow.
- [ ] Replace the one-run `meta.matches` comparator with a population-versioned high-water state.
      A same-version drop must remain failing on repeated runs; only recovery to the accepted high
      water or an explicit `MATCH_POPULATION_VERSION` transition may clear/reset it.
- [ ] Persist an atomic per-tour ESPN acquisition receipt from the shared scoreboard sweep. Distinguish
      successful-empty, partial-query degradation, total transport failure, and retained last-good
      overlays; surface total failure on the same full or quick run without repeating the network
      sweep or confusing an idle week with an outage.
- [ ] Add negative and recovery controls for every reporter branch, gate-report schema/write
      failure, high-water transition, and ESPN receipt state. Run focused tests first, then the full
      Python suite via `uv`, workflow linter coverage, the real pre-deploy gate, web tests affected by
      the health contract, `git diff --check`, and a final recent-log/worktree reconciliation before
      appending the review.

## Repository consolidation onto `master` (2026-08-23)

Status: owner requested consolidation and branch cleanup; implementation awaits owner check-in.

- [x] Inventory the worktree, stashes, worktrees, and every local/remote branch without mutating
      history. Confirm which commits and uncommitted files are absent from `master`.
- [ ] Preserve the complete dirty tree in a consolidation commit, integrate the two newer
      `origin/master` evaluation-log commits, and resolve any overlap without dropping either side.
- [ ] Run repository-level verification appropriate to the combined Python, workflow, and web
      changes; record any remaining failure explicitly rather than hiding unfinished work.
- [ ] Fast-forward local `master` to the verified consolidated history and delete the redundant
      local `codex/fix-mcp-charting-health` branch.
- [ ] With explicit deploy confirmation, push `master` (which triggers production), then delete the
      stale remote `alias-proposer/30807596234` branch after verifying its two valid player aliases
      already landed independently and its rejected tournament alias remains excluded.
- [ ] Re-fetch/prune and verify that the tree is clean, `master` is the sole branch locally and on
      `origin`, and local/remote `master` resolve to the same commit. Add the final review here.

## Beautiful UI forecast-clarity pass (2026-08-23)

Status: complete locally; implementation is not committed or deployed.

- [x] Adapt the reference Fine-tune Card into an accessible prediction setup panel that groups
      player, surface, and format controls without changing shareable URL state or keyboard behavior.
- [x] Adapt the reference Recommendation Card into a factual prediction summary: name the favorite,
      show calibrated win probability and model edge from 50%, and expose only existing DEUCE actions.
- [x] Adapt the reference Context Cards into clearer model-evidence signals with visible availability,
      direction, magnitude, and plain-language facts while preserving the non-causal explanation.
- [x] Add focused UI/contracts, run the affected and full web checks, inspect desktop and 390px mobile
      renders (including overflow/focus/scroll behavior), reconcile the latest git log and dirty tree,
      then append a review without disturbing the concurrent reliability and consolidation work.

### Review

- [x] Reframed the predictor controls as one labelled fieldset with searchable player selectors,
      accessible pressed-state surface/format controls, a compact live setup summary, and preserved
      deep-link behavior. Desktop uses a balanced instrument panel; mobile stacks without hiding data.
- [x] Added a factual model-call summary with favorite/even-match handling, calibrated probability,
      a meter explicitly defined as distance from 50% (not market edge), and existing profile/style
      drill-ins. Near-even calls resolve the neutral profile action deterministically.
- [x] Reworked shared model evidence into indexed context cards with text-labelled support, neutral,
      and unavailable states; bidirectional impact rails; higher-contrast facts; component probabilities;
      and the existing non-causation warning. The shared lazy disclosure benefits Predictor, Schedule,
      and Match Center without changing any payload contract.
- [x] Verification: 18 focused tests and all 280 web tests pass; TypeScript and `git diff --check`
      pass; ESLint exits with zero errors and the same nine pre-existing hook warnings; the production
      build compiles and statically renders all 24 routes.
- [x] Rendered QA covered desktop and 390×844 mobile, surface and format interactions, evidence-open
      states, focus/pressed semantics, real scrolling, and root/body widths of 380px with no predictor
      console errors. The full harness passed all 36 route/viewport geometry checks but retained its
      non-zero exit for unrelated local ESPN CORS errors and the existing Scorecard 404 console request.
- [x] Final reconciliation used HEAD `8519492`; the extensive pre-existing reliability, draw, model,
      data, and sharded-feed edits remain intact. This round adds two new web files and scoped edits to
      the predictor/evidence/shared-control tests and components; nothing was committed or deployed.

## Historical reliability audit — Round 1 completion (2026-08-23)

Status: Round 1A-1C complete locally; implementation is not committed or deployed.

- [x] Added the atomic `predeploy-gate-v1` report, stable refresh step ids, exact stage/mode/scope
      pipeline incidents, specialist-reporter ownership handshakes, and a terminal workflow backstop
      for tests, jobs that never start, cancellation/timeout, runner/setup, and post-action failures.
- [x] Extracted watchdog alert branching into a tested shell script, fixed exact elapsed-time boundary
      handling and API-unknown behavior, added run/workflow links, and extended the no-inline-alert
      invariant across all workflow YAML files.
- [x] Replaced the ratcheting prior-run population comparator with a population-versioned durable
      high-water. Repeated same-version deficits stay red; valid recovery or an explicit population
      version transition is required to advance/reset the accepted baseline.
- [x] Added atomic per-tour `espn-acquisition-v1` receipts and same-run health reporting for success,
      successful-empty, partial degradation, total failure, processing failure, retained overlays, and
      mixed generations. Majority-failed sweeps preserve the prior overlay and bypass draw handoff;
      only a fully successful, fully updated acquisition advances `lastGoodAt`.
- [x] Added negative, recovery, write-failure, legacy-migration, repeated-run, threshold, ownership,
      API-unknown, and degraded-to-outage controls. Two adversarial review passes found no remaining
      correctness gap after the final ESPN state-machine fix.
- [x] Verification: all 698 Python tests and all 280 web tests pass; scoped Ruff, Actionlint,
      ShellCheck, Bash syntax, `git diff --check`, and the real pre-deploy gate pass. ESLint exits with
      zero errors and nine pre-existing warnings; the production build compiles and statically renders
      all 24 routes.
- [x] Final history reconciliation used HEAD `8519492` (306 commits); the local `origin/master`
      tracking ref is `b1b8579` (308 commits, two evaluation-log commits ahead). The extensive dirty
      concurrent worktree remains intact; no commit, branch change, push, issue mutation, or deploy
      was performed.

## Repository consolidation review (2026-08-23)

Status: local consolidation complete; remote deployment and remote-branch cleanup remain paused for
explicit deploy confirmation.

- [x] Committed the entire reviewed tree as `339287b` (`feat: harden forecasts and production
      reliability`) and rebased it onto `origin/master` `b1b8579` without losing either remote daily
      evaluation update.
- [x] Reconciled the append-only forecast logs by semantic identity: retained remote history through
      August 22, added 137 unique ATP and 167 unique WTA August 23 records, and suppressed ten later
      ATP duplicates of already-frozen first sightings. Both logs parse, remain chronological, and
      have no duplicate semantic keys.
- [x] Replayed the local ledger rows over the remote ledgers through the production frozen-field
      policy, retaining valid remote morning quotes and aligned forecasts while adding every newer
      local ticker. Regenerated the report at 1,518 ATP / 1,526 WTA events and 943 scored matches;
      post-anchor quotes and settlement disagreements are both zero.
- [x] Verification after reconciliation: 698 Python tests and 280 web tests pass; the real pre-upload
      integrity gate, TypeScript, production build (24 routes), Actionlint, ShellCheck, Bash syntax,
      and `git diff --check` pass. ESLint has zero errors and nine pre-existing hook warnings.
- [x] Fast-forwarded local `master` to `339287b` and deleted the redundant local
      `codex/fix-mcp-charting-health` branch. Local `master` is now the only local branch.
- [ ] Push `master` only after explicit confirmation because that push triggers production. Then
      delete the stale remote `alias-proposer/30807596234` branch, fetch/prune, and verify local and
      remote `master` are identical and the remote exposes no non-master branch.

## Production consolidation deployment review (2026-08-23)

Status: complete and live.

- [x] Atomically pushed consolidated `master` and deleted the stale remote
      `alias-proposer/30807596234` branch. GitHub now exposes only `master`; no local feature branch,
      worktree change, stash, or remote cleanup ref remains.
- [x] The first guarded deployment stopped before refresh on two Ruff `I001` import-order findings.
      Corrected only those imports in `11dbebc`, then passed repository-wide Ruff and all 15 affected
      draw-Wikipedia tests before retrying. Workflow-health issue #23 opened for the failed attempt
      and closed automatically after recovery.
- [x] Corrected production run `32619603718` completed successfully in 16m18s: 698 Python tests,
      280 web tests, web lint/type-check/static export, quick refresh, pre-deploy integrity, data
      health, Firebase deployment, live deployment verification, and terminal workflow health all
      passed.
- [x] Final live ref check confirmed local and remote `master` both resolved to `11dbebc` before this
      tasks-only completion note; the remote had no other head. The note itself is excluded from the
      production trigger by `refresh.yml`'s `tasks/**` path ignore.

## ESPN scheduled-round reconciliation repair (2026-08-23)

Status: complete and live.

- [x] Reconcile scheduled and completed matchup rounds from the freshly generated complete bracket
      only when stable `espnId` plus the exact canonical real-player pair identify one unambiguous
      bracket round; do it before scheduled pricing/logging and before completed fixture export.
- [x] Keep the independent pre-deploy round-consistency invariant blocking; do not trust or suppress
      unmatched/ambiguous provider rows.
- [x] Canonicalize cached forecast identities through the same bracket evidence so a failed run's
      wrong-round first sighting remains the one immutable forecast instead of spawning or grading a
      duplicate when the corrected round arrives.
- [x] Add focused regression coverage for ESPN's Winston-Salem failure shape, including ordinary,
      missing-id, unmatched-pair, ambiguous-bracket, and poisoned-cache controls.
- [x] Run the scoped upcoming/health tests, then the full Python suite and repository lint/integrity
      checks proportionate to this production-path change.
- [x] Reconcile the final diff and recent history, commit, push deliberately to `master`, and monitor
      the triggered production deployment through live verification and automatic incident recovery.

### Review

- Local implementation is complete. Exact, alias-aware bracket evidence now corrects round metadata
  before scheduled pricing/tracking and fixture export; ambiguous or incomplete evidence remains
  untouched and is still rejected by the independent health gate.
- Forecast tracking persists validated identity bridges so the blocked run's original first sighting
  remains immutable and grades exactly once after correction, including after the bracket artifact
  expires and across legacy identity chains.
- Verification: 184 focused tests and all 706 Python tests pass; all 280 web tests, Ruff, the real
  pre-deploy gate, `git diff --check`, TypeScript, and the production build of all 24 static routes
  pass. ESLint exits with zero errors and nine pre-existing hook warnings.
- Committed the reviewed change as `6692cfe` and pushed it from a clean, freshly fetched `master`.
  Production run `32683688659` completed successfully in 4m55s: both CI jobs, quick refresh, the
  unchanged pre-deploy integrity gate, data health, static build, Firebase publication, live deploy
  verification, and all terminal health reporters passed.
- Pipeline alert issue #25 closed automatically after recovery. Local `HEAD` and `origin/master`
  both resolved to `6692cfe` before this tasks-only completion note.

## Historical reliability audit — Round 2A/2B (2026-08-23)

Status: complete and live.

- [x] Introduce a versioned structured health-finding contract with stable code, severity, scope,
      tour/entity identity, evidence, message, and deterministic fingerprint. Preserve legacy prose
      lists during migration so the web page, fix prompts, and existing consumers remain compatible.
- [x] Move gate blocking/advisory decisions and report change detection off prose substring matching
      and onto typed severity/fingerprints; classify benign informational notes separately so they do
      not make an otherwise healthy deployment amber.
- [x] Give the data-health reporter a tested per-finding lifecycle with explicit active/resolved
      identity, exact recovery, mode throttling, and GitHub-API UNKNOWN behavior without rotating
      unrelated symptoms through one mutable issue.
- [x] Add a production-shaped incident replay manifest with minimized broken and clean controls that
      traverse the real final health/gate seam and assert stable finding codes for the highest-value
      historical event, date, draw, population, source-attachment, and acquisition failures.
- [x] Add schema/fingerprint uniqueness, compatibility, reporter-migration, negative, recovery, and
      replay-manifest tests; prove each replay bites by checking both broken and clean variants.
- [x] Run repository-wide Ruff, focused and full Python tests, the real pre-deploy integrity gate,
      workflow linters/shell tests, web tests/lint/type-check/build, and `git diff --check`; obtain an
      adversarial review and append the completion evidence before release.
- [x] Commit on a `codex/` branch, fetch/reconcile the latest remote history, fast-forward `master`,
      push deliberately, and monitor tests, Firebase deployment, live verification, and all health
      reporters through successful production recovery.

### Pre-deploy review

- Round 2A replaces prose-coupled health identity with strict `health-finding-v1` records and keeps
  legacy messages as compatibility output. Fingerprints use invariant code/scope/tour plus stable
  provider entity; mutable severity, evidence, and wording form a separate revision. Informational
  source notes stay visible without making the site or issue automation look unhealthy.
- The data reporter now reconciles one durable issue per actionable fingerprint across onset,
  recurrence, evidence update, duplicate cleanup, independent recovery, legacy migration, and
  unreadable GitHub inventory. A failed gate supplies an explicitly partial snapshot: it can
  create/update findings it observed but cannot close unrelated source or run-over-run incidents.
  Specialist-owned red runs likewise cannot claim an older generic pipeline incident recovered.
- Round 2B replays six historical failures with minimized broken and globally clean controls. The
  pre-deploy cases cross the real gate report; sentinel and informational cases cross the real
  serialized health write. Clean controls contain zero actionable findings and every incident owns
  one stable expected code/entity/channel.
- Adversarial review caught and closed false-recovery, issue-recurrence, timestamp-flapping,
  sponsor-title identity, id-less/one-sided event join, bracket/forecast baseline, oversized-body,
  degraded-note, and replay-seam gaps before release. The final CI/reporter review found no blocker;
  the two final health findings (one-sided IDs and total forecast-log disappearance) were repaired
  and re-reviewed with lifecycle regressions.
- Verification on the final tree: all 798 Python tests and 284 web tests pass; repository-wide Ruff,
  330 affected health/reporter/replay tests, the real current-data pre-deploy gate, TypeScript, the
  production build of all 24 static routes, changed-script Bash/ShellCheck, `refresh.yml` Actionlint,
  and `git diff --check` pass. ESLint exits with zero errors and the same nine pre-existing React hook
  warnings. Repository-wide shell/workflow lint additionally reports unchanged findings in two
  alias-proposal paths; the Round 2 scripts and workflow are clean.

### Production deployment review

- Committed the reviewed Round 2A/2B implementation as `9f6bd41`, fetched and confirmed remote
  `master` had not moved, fast-forwarded local `master`, and pushed the exact commit deliberately.
- Production run `32687229574` completed successfully in 11m23s. Both reusable CI jobs passed, then
  quick two-tour regeneration, the typed pre-deploy gate, authoritative data-health write, static
  build, Firebase publication, live verification, desired-state data/deploy/pipeline reporters,
  cache save, and terminal workflow-health classification all passed.
- The deployed `data/health.json` is stamped `2026-08-24T03:49:17Z`, identifies itself as an
  authoritative `health-finding-v1` snapshot, reports `ok=true`, and contains zero actionable
  findings. Its three remaining records are informational coverage/date notes, proving that visible
  context no longer creates an amber/red incident. GitHub has no open issue after reconciliation.
- Local `master` and `origin/master` both resolved to `9f6bd41` before this tasks-only completion
  note. The note is excluded from the production trigger by `refresh.yml`'s `tasks/**` path ignore.

## Historical reliability audit — Round 3A/3B/3C (2026-08-24)

Status: complete and live.

- [x] Extend the history audit through current `master` with an exact post-cutoff commit ledger and
      reconcile every original ranked proposal against shipped code, tests, and production behavior.
- [x] Round 3A: extend the existing timing seam into atomic per-tour `stage-status-v1` receipts with
      stable stage identity, product/evaluation criticality, attempt outcome, duration, input
      fingerprint, last-success timestamp, and bounded error evidence. Preserve the last known state
      for stages not attempted in a given mode and avoid cross-tour write races.
- [x] Surface current product-stage failures and overdue product-stage success through stable typed
      health findings; keep evaluation-only failures visible but informational. Add broken, repeated,
      recovery, stale-success, malformed-receipt, quick/full, and concurrent-tour controls.
- [x] Round 3B: introduce one source-aware participant/slot classifier covering real player,
      qualifier, lucky loser, wildcard, alternate, bye, and unresolved/TBD states. Make the existing
      real-player, settled-draw, and meaningful-draw policies consume that vocabulary without
      changing legitimate provider-specific context.
- [x] Migrate ESPN, Wikipedia, official-draw, simulation, event-evidence, and health consumers in
      small parity-preserving steps. Add cross-provider vocabulary, numbered-placeholder, null-slot,
      source-context, settled, and meaningful broken/clean controls before deleting local sets.
- [x] Round 3C: put a narrow real-browser scroll/overflow/interaction smoke in CI against deterministic
      fixture data and the built static site. Pin the browser runtime, keep external provider/Firebase
      traffic out of the gate, and prove the historical wheel-chain and horizontal-scroll failures bite.
- [x] Run focused tests after each sub-round, then repository-wide Ruff/Python/web/type/build/workflow
      checks, the real pre-deploy gate, browser smoke, and `git diff --check`; obtain an independent
      adversarial review and reconcile the final diff/history before release.
- [x] Commit on a `codex/` branch, fetch/reconcile current remote `master`, fast-forward deliberately,
      push to production, and monitor CI, refresh, typed data health, Firebase verification, browser
      serving, terminal workflow health, and issue recovery through a clean live result.

### Review

Pre-deploy and production review complete.

- The pre-deploy history ledger accounted for all 317 commits through production `b6b1511`, including the
  exact nine post-cutoff commits and incidents #23-#25. The original P0/P1 proposals are reconciled
  to their shipped Round 1/2 implementation, with only the staged artifact envelope/lineage and two
  lower-priority follow-ups still open.
- Round 3A records private, atomic per-tour stage attempts with complete input identities, bounded
  error detail, last-success state, clock-skew validation, and product/evaluation criticality. Public
  health exposes stable safe categories only; legacy rollout stays silent, corrupt/expected/incomplete
  state is explicit, every mirror excludes the receipt, and test runs cannot pollute operational data.
  Partial Kalshi sweeps and zero-match market joins now remain usable while recording informational
  degradation instead of false success.
- Round 3B replaces the distributed placeholder sets with one source/context-aware vocabulary in
  Python and a parity-matched browser vocabulary. Wikipedia omissions become proven byes only from
  explicit/carry evidence; legacy ambiguity is materialized as unique unresolved seats and remains
  safe through failed refresh, retention, simulation, and rendering.
- Round 3C builds a two-tour fixture and tests the exported site in real Chromium without external
  traffic. Its negative controls prove the historical wheel-chain and horizontal-overflow failures
  still bite. The interaction check found and fixed a real reverse-toggle race; URL, rendered data,
  saved preference, active control, base path, unrelated query, and fragment now stay aligned.
- Final verification: 873 Python tests and 288 web tests pass; repository Ruff, TypeScript, current
  live-data pre-deploy gate, Actionlint, browser-script syntax, and `git diff --check` pass. The
  isolated production build exports all 24 routes and the browser smoke passes both negative controls
  plus 4/4 desktop/mobile route checks. ESLint has zero errors and the same nine existing hook
  warnings. Independent adversarial passes closed future-dated receipt, incomplete fingerprint,
  quiet degradation, test pollution, ambiguous null retention, rollback-private receipt and warmed
  cache compatibility, producer-order failure laundering, malformed row isolation, generic-verifier
  fixture coupling, incidental route-height, and URL/hash race findings.
- Committed the reviewed implementation as `bbe3d0b`. Because the remote advanced independently to
  evaluation-log commit `af78c69`, created a clean merge candidate from that exact remote head and
  pushed only the approved Round 3 change as merge `1bcfe1b`; the evaluation history remained intact.
- Production run `32745490015` completed successfully. Both reusable CI jobs passed, including the
  deterministic real-Chromium smoke; the refresh job then completed quick two-tour regeneration,
  the typed pre-deploy gate, authoritative health write, static build, Firebase publication, live
  verification, cache persistence, and data/deploy/pipeline reporting. The terminal workflow-health
  reporter also passed, and GitHub has no open issue after reconciliation.
- The independently fetched live `data/health.json` returned HTTP 200 with `no-cache, no-store`, is
  stamped `2026-08-24T15:41:01Z`, identifies itself as an authoritative `health-finding-v1`
  snapshot, reports `ok=true`, and contains zero actionable findings. Its three remaining records
  are informational source notes. A final fetch confirmed `origin/master` at `1bcfe1b` before this
  tasks-only completion note; `tasks/**` is excluded from the production trigger.

Round 4 adds the pre-unpickle predictor envelope and exact two-tour public-data graph manifest after
this release establishes the shared status/criticality vocabulary; the manifest shadows before it
becomes blocking.

## Historical reliability audit — Round 4A/4B artifact integrity (2026-08-24)

Status: complete and live. Round 4A's legacy QUICK, parentless FULL, and child QUICK migration is
proven, and the flag-free Round 4B cutover is enforced in production.

- [x] Round 4A predictor shadow: keep `predictor.pkl` rollback-readable while writing a strict,
      bounded, non-public envelope with exact bytes/hash, runtime and dependency identity, exact
      model/configuration and required inference-state structure, stable artifact ID, durable pending
      marker before payload/envelope publication, and fail-closed validation for every present
      envelope. Reject envelope-free pickles before payload read/deserialization and use QUICK's
      controlled rebuild path to migrate the old cache; keep only lineage publication fallback until
      the full bootstrap creates the first accepted release.
- [x] Round 4A lineage shadow: generate one shared ATP/WTA release identity, discover the complete
      fixed/indexed two-tour public-data JSON graph, hash exact bytes with explicit producer/source/predictor
      provenance, accept carry-forward only from a fully validated and gate-accepted prior release,
      and copy declared files before the manifest. Keep shadow findings informational until a full
      production bootstrap and following quick run prove the cache transition.
- [x] Add strict schema/bound/path/hash/atomic/crash/rollback/red-cache/concurrent-tour tests plus
      predictor bag/calibrator/state and lineage graph/mirror/acceptance negative controls. Run the
      repository-wide release gate and obtain independent adversarial review.
- [x] After Round 3 is live, deploy Round 4A deliberately; confirm both predictor envelopes, one
      accepted two-tour lineage manifest, a successful full bootstrap, and a subsequent quick
      carry-forward run in the production cache and live verifier.
- [x] Round 4B enforcement: remove legacy predictor and mirror fallback, make lineage failures
      blocking, rebuild static artifacts when accepted lineage is unavailable, make the existing
      exact live-graph verification mandatory, deploy, and verify issue/report recovery.
- [x] Reconcile the final history audit, production commits/runs/live hashes, lessons, and any
      intentionally deferred lower-priority follow-ups before closing the audit goal.

### Round 4A local review

- Predictor loading now verifies a bounded strict envelope and the exact payload bytes before any
  deserialization, then checks the concrete five-booster bag, calibrator, configuration, model
  identity, and required ATP/WTA inference-state structure. A durable pending marker closes every
  crash window between the separately atomic payload and envelope writes; quick reuse shares the
  same guard and rebuilds on rejection. The plain pickle remains readable by the rollback loader.
- One shared release records the exact public-data JSON graph for both tours. Produced artifacts are
  proven only after durable writes, logical output batches become valid together, carry-forward is
  admitted only from an exact accepted parent, and source provenance binds retained pre-stage inputs.
  Acceptance is written only after the semantic gate; every mutation first revokes stale validity.
- The earlier 956-Python/308-web pre-deploy pass remains useful baseline evidence, but a later writer
  audit reopened ancestor-overlap, destination-symlink, post-copy mutation, symlinked-directory prune,
  predictor-envelope symlink, and directory-fsync cases. Those are blocking correctness/security
  findings; the prior SHIP verdict is withdrawn until failing-first regressions close all of them.
- The reopened review is now closed. Predictor, lineage-pointer, public writer, remover, carry,
  two-tour fallback, and legacy single-tour mirror I/O all share rooted component-by-component
  traversal, descriptor-relative reads/replaces/unlinks, durable absence, exact producer authority,
  post-write binding checks, and fail-closed cleanup. Alias-normalized root overlap, parent swaps,
  platforms without `O_NOFOLLOW`, dangling links, private-name preflight, and unsafe shadow
  revocation all have failing-first controls.
- Fresh final gates pass: 987 Python tests and 308 web tests; repository Ruff, TypeScript, current-data
  pre-deploy integrity, Actionlint, shell/Node syntax, and `git diff --check`; a production build of all
  24 routes; and the isolated real-Chromium smoke with both negative controls and 4/4 route/viewport
  checks. ESLint has zero errors and the same nine existing hook warnings. Independent reviews first
  reproduced and then verified closure of external symlink read/write/delete, missing-root authority,
  non-durable absent-pointer, alias-overlap, cleanup-fallback, stale-link, and legacy-mirror gaps.
- No envelope, accepted release receipt, or lineage manifest has been claimed in production. Round 3
  is live at merge `1bcfe1b`; Round 4A publication remains pending behind the hardening, complete
  release gate, and fresh adversarial review, followed by the full-bootstrap and quick-carry
  observations required before Round 4B.

### Round 4A reopened hardening plan

- [x] Reject source/destination roots that are equal or ancestor-related before any prune/copy, using
      canonical no-follow checks that cannot erase or mutate the source tree.
- [x] Reject symlinks at every source and destination path component, including tour directories,
      undeclared directory entries, predictor payload/envelope/pending files, and paths escaping the
      trusted release root; prove rejection occurs before reads, deserialization, deletion, or copy.
- [x] Revalidate the complete copied destination graph from fresh file descriptors immediately before
      manifest publication; a source or destination mutation after copy must revoke proof and fail.
- [x] Make prune/copy publication crash-durable by fsyncing every changed directory before manifest or
      acceptance publication, and add injected-failure tests for each ordering boundary.
- [x] Rerun focused artifact/lineage/pipeline/verifier suites, all Python and web tests, repository
      lint/type/build/browser/integrity gates, production-shaped legacy/full/quick rehearsals, and an
      independent adversarial review before committing or deploying Round 4A.

## Historical reliability audit — Round 4B enforcement cutover plan (2026-08-24)

Status: complete and live as one flag-free cutover after independent adversarial approval and the
ordered FULL/child-QUICK production proof.

### Required live evidence

- [x] Deploy and verify Round 3 independently (`1bcfe1b`, production run `32745490015`).
- [x] Deploy the hardened Round 4A commit and observe a QUICK run against the old cache reject each
      envelope-free predictor before payload read/deserialization, rebuild both pairs through the
      controlled path, and use only the explicit lineage mirror fallback, with no stale manifest or
      private public file.
- [x] Observe a later FULL run create both ATP/WTA payload-envelope pairs with UUIDv4 identities and
      no pending markers, seal and gate-accept one exact two-tour public-data manifest, publish it,
      pass the exhaustive live graph verifier, and save the resulting data cache.
- [x] Observe a subsequent QUICK run restore that cache, reuse the same predictor identities without
      rejection/retraining, publish a child manifest whose parent is the accepted FULL release, carry
      only exact unchanged artifacts, pass live verification, and save the cache again.

### Flag-free enforcement delta after those observations

- [x] Predictor (pulled forward into hardened Round 4A; confirm live before cutover): reject every
      envelope-free payload before reading or deserializing it; remove the
      UUIDv5 legacy identity/helper and `allow_legacy_id` structure bypass. Preserve pending-marker
      recovery, exact-byte/runtime/config/model/state validation, plain-pickle rollback readability,
      and QUICK's existing typed rejection -> controlled per-tour rebuild path.
- [x] Pipeline: replace no-throw shadow begin/draft/seal with strict propagation. A valid accepted
      parent keeps normal QUICK carry. Missing/corrupt acceptance promotes a data run to a parentless
      FULL artifact-graph bootstrap, forces both tours' static exports, and regenerates or removes
      every optional evaluation JSON lacking current production proof; every bootstrap record must
      have `originRelease == releaseId`. Web-only publication cannot bootstrap.
- [x] Publication: delete raw legacy mirror fallback and shadow result states. Data scope may accept
      only the semantic-gate-green candidate and then exact-mirror it; web scope may exact-mirror only
      an already accepted release. Any draft, seal, acceptance, mirror, cleanup, or postvalidation
      error exits nonzero while preserving acceptance/manifest revocation guarantees.
- [x] Health: inspect lineage with blocking severity. The pre-deploy gate requires a valid candidate
      but not its not-yet-written acceptance; authoritative health requires an accepted release.
      Preserve stable reason codes, safe evidence, ATP/WTA scoping, partial-snapshot recovery rules,
      and reporter ownership between data-, pipeline-, and deploy-health incidents.
- [x] Live verifier: reject absent, non-object, valid-but-unaccepted, or otherwise non-accepted local
      lineage instead of skipping. Every deployment must compare local/live accepted summaries and
      verify the manifest, every declared byte/hash/MIME, index closure, and bounded exact-404 probes
      for every known private path and omitted optional artifact.

### Failing-first cutover matrix

- [x] Predictor tests prove both genuine legacy and current-shaped envelope-free pickles reject
      before payload read/`pickle.loads`, UUIDv5 is never accepted, marker crash cases stay closed,
      and QUICK rebuild receives the existing no-backtest/no-private-Kalshi arguments.
- [x] Pipeline/lineage tests prove missing acceptance triggers a complete parentless graph bootstrap,
      accepted QUICK carry remains exact, stale optional artifacts cannot be blessed, strict failures
      propagate, data mirror failure revokes its new receipt/manifest, and web missing/unaccepted state
      performs no raw copy or acceptance.
- [x] Health/reporter tests cover every lineage reason and scope, blocking gate reports, accepted
      pre-gate versus authoritative state, partial-report non-recovery, specialist ownership, and
      later exact recovery without duplicate issues.
- [x] Browser-verifier tests replace legacy skip controls with fail-closed missing/unaccepted controls
      that perform no artifact fetch, while retaining the exhaustive accepted-graph negatives.

### Current external baseline

- Fresh remote/run inspection resolves `origin/master` to tasks-only head `2f5fef9`; the latest
  observed production refresh, `32748035704`, completed every QUICK/gate/build/Firebase/live-verifier/
  health/cache/reporter step and saved legacy cache `tennis-data-32748035704-1`. That run restored the
  Round 3 cache, whose tour roots contain plain `predictor.pkl` payloads with no Round 4 envelope,
  pending marker, acceptance receipt, or release manifest. This is the exact first-QUICK migration
  baseline; no Round 4B enforcement code was added.

### Ordered production migration evidence

- [x] Hardened Round 4A landed as `c3253e0` and production run `32751277520` completed green on the
      exact commit. It restored legacy cache `tennis-data-32748035704-1`, selected QUICK, rejected
      both ATP and WTA predictors with `envelope_missing_for_current_payload`, rebuilt both through
      the controlled no-backtest path, refused a parentless QUICK lineage draft, and published only
      the typed legacy mirror fallback.
- [x] The same run passed the pre-deploy gate, Firebase deployment, legacy-aware live verifier, data/
      deploy/pipeline reporters, terminal workflow reporter, and saved migrated cache
      `tennis-data-32751277520-1` (102,018,251 bytes). Live health at `2026-08-24T16:40:38Z` was
      `ok=true` with informational missing lineage only; the manifest, acceptance receipt, both
      predictor payloads/envelopes/pending markers were all absent from public hosting, and GitHub
      had no open incident.
- [x] The first FULL bootstrap attempt, run `32752489596`, retrained both tours and saved cache but
      was correctly blocked before publication: ATP finished under a new predictor generation in
      the same UTC hour as the migration QUICK, while forecast-log retry identity allowed only one
      matchup/hour snapshot. The gate surfaced 16 exact
      `output.forecast.current_probability_mismatch` findings as issues #26-#41 and left the last
      good site live. Scheduled QUICK `32753774504` reused the saved FULL predictors, crossed into a
      new hour, passed every gate/deploy/cache/reporter step, and closed all 16 incidents.
- [x] Standardized snapshot storage idempotence on matchup + UTC hour + predictor artifact UUID in
      isolated fix `372f5f8`; this closed ordinary current-observation retries but deliberately
      retained the existing one-point/hour presentation contract pending live proof.
      Production run `32755434314` restored `tennis-data-32753774504-1`, reused both predictors with
      volatile-only exports and no rejection/retrain, passed the previously failing gate, saved
      `tennis-data-32755434314-1`, and left no open incident.
- [x] Fixed FULL run `32755973163` proved the remaining presentation collision: its one WTA match was
      first sighted and retrained inside the same hour, so choosing the new generation for that hour
      made immutable `forecast.first` disagree with timeline[0]. The gate blocked publication as
      issue #42 and saved the retrained cache. Fix `f0fb206` now groups visible observations by UTC
      hour + predictor artifact UUID, collapses only same-generation retries, retains every ordered
      same-hour generation across orientation, and makes malformed generation IDs gate-blocking.
- [x] Recovery QUICK `32758282859` restored the failed FULL cache, reused both predictors, passed the
      repaired semantic gate, deployed, passed the live serving verifier, saved its cache, and closed
      issue #42. Its authoritative reporter separately opened issue #43 because Winston-Salem's live
      schedule proved Pierre-Hugues Herbert replaced withdrawn Vit Kopriva before a scored result.
- [x] Standardized pre-match replacement inference in `eedc38c`: seat each same-event extra candidate
      in the vacated draw slot and accept only unique exact scheduled-opponent continuity, preserving
      the existing field/absence/ambiguity guards. Production QUICK `32759235248` passed the gate,
      22/22 live verifier, all health reporters, and cache save `tennis-data-32759235248-1`; live
      health returned `ok=true`, issue #43 closed, and no incident remained open.
- [x] Parentless FULL `32759935577` restored `tennis-data-32759235248-1`, completed fresh ATP/WTA
      walks, sealed and accepted release `036b14e5-c320-4a14-83bf-375b4bfb1319` with 453 exact
      artifacts and manifest SHA-256 `88721cb94d3688a2b88119c8ef3b0ed43ce224e608df9b1b12afe0a61354b107`,
      then passed 22/22 live checks, every reporter, raw snapshot, and cache save
      `tennis-data-32759935577-1`. Its parent is null; all records self-originate; ATP predictor
      `e74dd718-c138-48ea-b31d-91b491f2e427` and WTA predictor
      `49c72a0c-6ab5-4115-963a-6586d4d46c72` are distinct UUIDv4 identities; live bytes hash to the
      accepted manifest hash; pending/predictor/envelope/receipt/`.last_full_run` probes are 404.
- [x] Child QUICK `32761968258` restored that exact FULL cache, skipped download/retrain, produced
      volatile-only exports, retained both predictor UUIDs, and sealed accepted release
      `566e3982-397b-435c-a293-8a9af9b7b91f` with parent `036b14e5-c320-4a14-83bf-375b4bfb1319`.
      Its 453-artifact manifest SHA-256 is
      `1370d0c38ccc4277b11e5730925814a35c1e24627ddf2088ecf9912ff0b33fa6`; 21 unchanged records carry
      the FULL origin and exact hashes while 432 current records originate in the child. Gate,
      22/22 live verification, every reporter, private 404 probes, and cache save
      `tennis-data-32761968258-1` passed with live `ok=true` and zero open incident.
- [x] Strict enforcement shipped in `7ba7b78` with migration documentation at `479b6c9`. Local gates
      passed 1,098 Python tests, 322 web tests, Ruff, TypeScript, Actionlint, Node syntax, ESLint with
      zero errors and the same nine existing warnings, the 24-route production build, and the prior
      isolated 4/4 real-browser smoke; independent adversarial review found no remaining blocker.
- [x] Strict production run `32762789376` restored `tennis-data-32761968258-1`, selected QUICK with
      FULL paths skipped, passed the blocking lineage gate, and published accepted child release
      `4c207c28-240d-427f-95a3-f048f99af392` with parent
      `566e3982-397b-435c-a293-8a9af9b7b91f`. Its 453-artifact manifest SHA-256
      `ee124c06ed74414500d84b57b93f1d5432c8de2c2bac5b22f43c63d6b415e7a6` matches independently
      fetched live bytes; both predictor UUIDs remain unchanged; 21 records retain the parent FULL
      origin and 432 originate in the strict child.
- [x] The same strict run passed CI (including real-browser smoke), exact accepted publication,
      authoritative health, Firebase, the mandatory 453-artifact verifier with all 16 known private
      paths returning exact 404s, 22/22 serving checks, data/deploy/pipeline and terminal reporters,
      and cache save `tennis-data-32762789376-1`. Live health is `ok=true`, the accepted release/hash
      match the manifest, and GitHub has zero open incident.
- [x] Final history recount resolves production `origin/master` to `479b6c9`: 330 commits from
      inception, including the exact 13-commit Round 3/4 delta after `b6b1511`. The final audit report
      records that its own documentation-only reconciliation commit is self-excluded. Progress-based
      event liveness, a second transport-only verifier confirmation, and a static external-I/O audit
      remain explicitly deferred lower-priority proposals rather than known open defects.

## 2026-08-28 — US Open draw production readiness

- [x] Establish independent ground truth for both 2026 US Open singles draws from the official US
      Open site and compare it with the exact Wikipedia draw locators used by the pipeline: identity,
      128-player geometry, ordered first-round pairings, seeds, unresolved qualifying seats, dates,
      and provider provenance.
- [x] Reproduce every current production finding and audit all draw consumers/artifacts (`tournaments`,
      `brackets`, `upcoming`, event coverage, health, release lineage, and every relevant web route),
      including probability bounds/sums and round-reach monotonicity.
- [x] Repair each producer defect found and extend the appropriate pre-upload or post-deploy invariant
      with failing-first regression coverage; preserve stable `espnId` identity and fail-closed source
      attachment rules.
- [x] Run the targeted and full Python/web test suites, lint/type/build checks, local data health gate,
      and deployment verifier in proportion to the production risk.
- [x] Reconcile repository facts against the final git history, commit only the scoped changes, push
      `master`, follow the production refresh through deployment, and independently verify the live
      accepted release, all US Open surfaces, numeric consistency, health status, and incident closure.

### Review

- Official USTA draw PDFs and schedule independently confirm two 128-player draws, seeds 1–32,
  eight wild cards per tour, no byes, 18 ATP qualifier/lucky-loser seats, 16 WTA qualifier seats,
  and main-draw play beginning August 30. The exact ordered fields, qualifier positions, seeds, and
  anchor pairings match pipeline locators `2026 US Open – Men's singles` and
  `2026 US Open – Women's singles`; ATP is best-of-five and WTA best-of-three.
- The audit found nine WTA qualifying results incorrectly presented as live US Open main-draw
  results after the provider corrected mutable event metadata. Commits `4b15de6` and `2fba1e7`
  repair source-role reconciliation, quarantine qualifier-only result IDs, derive lifecycle from
  ordered-draw progress, align schedule/bracket probabilities, and add blocking health coverage.
- Local verification passed 1,112 Python tests, 323 web tests, touched Ruff checks, TypeScript,
  the 24-route production build, the pre-deploy gate, and independent code review. Production push
  run `33152827029` and explicit FULL refresh `33152853192` both completed successfully.
- FULL release `b6d3d398-bf9d-4c35-ab99-9d53d44a8f61` sealed 457 exact artifacts under manifest
  `174881f8cf0a7c84734700ba377d84fc05c3081cc3b730dc728d3ae8de2b321a`. Independent live
  verification passed 22/22 serving checks plus exact ATP/WTA US Open cross-artifact and browser
  audits: upcoming/real, 0 main-draw results, 128 alive, 47/48 published forecasts, no console
  errors, `health.ok=true`, and the prior data-health incident closed.

## 2026-08-29 — WTA cold-start draw entrant coverage

- [x] Add failing-first acquisition tests proving the scheduled current-season WTA refresh retains
      both main-draw rows and qualifying/WTA-125 state rows, without admitting lower rows to the
      main model population or weakening the source-role contract.
- [x] Add one shared prediction-time eligibility contract that recognizes a player in the state
      bundle the adopted 32-main-match gate would select; use it for direct bracket pricing and
      exact scenario generation, and prove lower-only entrants price while genuinely unseen entrants
      remain fail-closed.
- [x] Add a pre-upload invariant for a complete released draw whose entrant is absent from every
      eligible predictor state, with production-shaped tests and an explicit diagnostic rather than
      a silent missing forecast/scenario.
- [x] Acquire the current 2026 WTA qualifying/125 overlay, verify Thea Frodin's canonical identity
      and evidence, rebuild the WTA predictor and US Open outputs, and confirm the Rybakina matchup,
      Match Center count, bracket probability parity, and scenario shard all recover.
- [x] Run focused and full Python/web checks, the integrity gate, artifact/build verification, and
      final git-history reconciliation. Record exact results below; do not push or deploy without
      separate explicit authorization.

### Review

- The scheduled WTA refresh now requests `scope=all`, bootstraps the entire current season before
  accepting incremental updates, and writes its completion marker only after a successful download.
  This retains qualifying and WTA-125 rows in the lower-state archive without admitting them to the
  main-state population. Minority event failures retain their successfully acquired rows but withhold
  the marker so the next full pass resumes recovery. The 2026 refresh produced 1,899 main and 2,554
  lower rows.
- One shared eligibility function now follows the predictor's actual selected state bundle. Bracket,
  Match Center, and scenario exporters all use it; source-name resolution also applies the maintained
  player alias table before canonical matching. Completely unseen entrants remain fail-closed.
- A settled/full draw containing a real-vs-real pending match without a probability is now a blocking
  `output.bracket.pending_probability_missing` health finding. Early draws with unresolved qualifier
  placeholders remain valid.
- Thea Frodin is present in the 2026 lower archive from Miami qualifying (one recorded match), receives
  lower-state Elo 1490.777, and is eligible against Elena Rybakina. The rebuilt US Open output prices
  Frodin at 0.0577 and Rybakina at 0.9423, restores Match Center to 64 first-round matches, and emits a
  128-player scenario shard with champion probability mass 0.99999997.
- Verification passed 1,121 Python tests, 323 web tests, Ruff, web lint with the same nine existing
  warnings and zero errors, the 24-route production build, `git diff --check`, and the blocking data
  health gate. A production-shaped all-tour run sealed local release
  `7e4da47a-91b9-4b65-9ca0-e453eacf319a` with 454 exact artifacts, then published it only to the local
  web mirror. Nothing was committed, pushed, or deployed.

## 2026-08-29 — Deploy WTA lower-state forecast coverage

- [x] Review the complete working-tree diff and separate the source/test fix from incidental generated
      verification outputs.
- [x] Re-run the final pre-commit checks, create a scoped commit on `master`, and confirm its contents.
- [x] Push `master`, follow the triggered production workflow to completion, and inspect every blocking
      gate/reporter rather than treating the push as deployment success.
- [x] Independently verify the live accepted release, WTA US Open 64/64 Match Center coverage,
      Frodin–Rybakina probability, 128-player scenario availability, health, and incident state.

### Review

- Commit `0466f924` contains only the lower-state acquisition, predictor eligibility, export, health-gate,
  test, and task-log changes. Before commit, 1,121 Python tests and 323 web tests passed, along
  with Ruff, TypeScript, lint (zero errors and the same nine existing warnings), the 24-route production
  build, `git diff --check`, and the blocking local data-health gate.
- The initial quick push run `33278726237` failed closed exactly as designed because its cached predictor
  predated the newly acquired state; the new gate blocked Frodin–Rybakina rather than publishing a partial
  draw. The explicit full run `33278826049` then acquired 1,908 main and 2,554 lower 2026 WTA rows,
  retrained, and passed every pre-deploy, publication, serving, and terminal reporter.
- Production release `ce5de597-1147-4844-8ac9-f4e11687b65a` contains 454 exact artifacts and passed all
  22 live checks. Both US Open draws are 128 players with all 64 first-round matches priced; the live
  scheduled forecast is Frodin 0.055 / Rybakina 0.945, while the fixed event/surface scenario matrix is
  0.0532 / 0.9468 by design. WTA health is clean and data-health incident #46 auto-closed after recovery.

## 2026-08-29 — Consolidate branches on master

- [x] Inventory the working tree, local branches, remote-tracking branches, and attached worktrees.
- [x] Reconcile and push `master`, then query the remote directly for every branch head.
- [x] Delete every local and remote branch except `master`, pruning stale tracking references.
- [x] Verify `master` is clean, synchronized, and the sole remaining branch; record the exact result.

### Review

- After `git fetch --prune origin`, the local branch list, remote-tracking list, worktree inventory,
  and authoritative `git ls-remote --heads origin` response each contained only `master` at
  `d26df833fd2c1ed90b96567be2982038bae77a57`. No branch deletion was necessary; tags and stashes
  were intentionally left untouched.

## 2026-08-30 — Tennis Abstract US Open benchmark

- [x] Resolve and inspect both 2026 Tennis Abstract US Open forecast pages, document their mutable
      seven-stage schema and source limitations, and preserve the first normalized 128-player
      capture for each tour before doing implementation work.
- [x] Add a dedicated evaluation-only Tennis Abstract snapshot path with strict static-HTML parsing,
      configured `tour + espnId` identity, ordered-draw/alias reconciliation, conditional requests,
      normalized hashes, immutable receipts, and last-good soft-failure behavior.
- [x] Freeze the contemporaneous full-field DEUCE reach distribution from exact propagation and pair
      each eligible Tennis Abstract matchup with the latest DEUCE snapshot available at or before the
      external capture; never use the public top-24 projection or any later model state.
- [x] Build an append-only comparison ledger with explicit timing and coverage exclusions. The first
      capture was at 2026-08-31 00:55Z after Day 1 began, so already-started matches are ineligible
      and the receipt must not be presented as a pre-tournament forecast.
- [x] Grade the common eligible set with paired log loss and Brier deltas (including SE), per-round
      coverage, full-field stage-reach scores, and champion distribution scores; state walkover,
      retirement, withdrawal, replacement, and rounded-zero handling in the payload and tests.
- [x] Publish a compact attributed per-tour comparison artifact and add a clearly descriptive US Open
      benchmark section to the live Track Record/Scorecard surface, including capture times, sample
      sizes, exclusions, and the one-tournament uncertainty caveat.
- [x] Extend append-only CI persistence, artifact/health validation, parser/grader/pipeline tests, and
      web/deploy coverage; run focused and full Python/web verification in proportion to the change.
- [x] Reconcile the final implementation and reported facts against the latest git history, add the
      completed review section, and stop before commit/push/deploy unless separately authorized.

### Review

- Preserved the first normalized 128-player forecast tables at 2026-08-31 00:55Z and anchored their
  exact timestamps, normalized content, DEUCE baselines, timing cohorts, and retained schedule bytes.
  Because capture followed the start of Day 1, only matches proved for a later local date are eligible:
  ATP is 31 eligible / 31 pending / 33 excluded and WTA is 46 / 46 / 18. No match was backfilled.
- Froze each tour's pre-capture production predictor and exact seven-stage full-field propagation, added
  append-only transition ledgers with digest validation and terminal-state carry-forward, and grade paired
  match, stage-reach, and champion distributions. Walkovers and retirements settle advancement but remain
  explicitly excluded from primary match-loss scoring; singleton paired SE is unavailable rather than zero.
- Daily full runs conditionally refresh immutable source receipts while every quick/full run regrades the
  fixed cohort. The optional artifact is release-lineage aware, health-gated when emitted, persisted with
  the evaluation logs, guarded in the browser, and shown on Track Record for both tours with source,
  capture, coverage, signed external-minus-DEUCE deltas, and one-tournament/post-start caveats.
- Verification passed 1,176 Python tests, 334 web tests, Ruff, TypeScript, lint with zero errors and the
  same nine existing warnings, the 24-route production build, `git diff --check`, the pre-deploy integrity
  gate on a sealed local candidate, and 6/6 real-browser desktop/mobile checks including ATP/WTA switching
  and keyboard horizontal scrolling. Nothing was committed, pushed, mirrored to production, or deployed.

## 2026-09-04 — Product clarity and maintainability improvements

User approved implementation of the five recommendations after a read-only review. Preserve the
existing Tennis Abstract work and evaluation receipts. Implementation is authorized; deployment is separate.

- [x] Consolidate match and evaluation navigation into clear section tabs while retaining existing
      routes, tour context, and the distinction between retrospective results and frozen calls.
- [x] Share calibration presentation across evaluation pages: show sample sizes, bounded descriptive
      intervals, sparse-bin treatment, and accessible mobile layouts using the existing design tokens.
- [x] Add locally saved followed players, player/profile controls, and a useful Following match filter
      with tour isolation, robust storage handling, and explicit empty states.
- [x] Add an evaluation-only prospective incumbent/candidate comparison workflow with immutable
      registration, pre-match receipts, exact pairing, timing exclusions, and reproducible grading;
      preserve the existing walk-forward adoption gate and require a real candidate before collecting.
- [x] Extract focused health validators while retaining output_findings(), finding identities,
      severity, and the existing pre-upload and post-deploy gate contracts.
- [x] Run relevant Python/web tests, lint, type checks, build and browser verification; reconcile
      repository facts with git history and append the final review and any remaining limitations.

Design: preserve DEUCE's existing dark court palette, display/body/mono typography and responsive
panels. Use one quiet section-tab row and a shared probability ruler (predicted tick, observed dot,
interval whisker) to communicate location and evidence; avoid adding decorative dashboard cards.


### Review

- Matches now has one primary navigation entry and route-backed Match Center/Schedule/Results
  tabs; Performance groups Overview/Historical tests/Live record. Existing URLs and command
  search destinations remain available, and section changes retain the active tour. Results
  remain explicitly retrospective, while Match Center finals remain frozen first-sighting calls.
- All three evaluation pages share calibration rulers with visible sample sizes, approximate
  Wilson 95% intervals, a small-sample treatment below 30 observations, and accessible text.
  No model probabilities or evaluation populations were changed.
- Follow controls appear on match cards and profiles. Match Center can filter live/upcoming/final
  matches to followed players, manage the saved list, and preserve tab/filter state in URLs.
  ATP/WTA storage is separate, cross-tab changes synchronize, and blocked storage stays usable
  for the current session with an explicit persistence message.
- Added the evaluation-only prospective research CLI and its input/operating guide. Registration
  freezes two compatible fitted predictors, hypothesis, horizon and target count; capture retains
  source observations and immutable paired calls; grading requires actual-start evidence and
  retains result receipts. No candidate was invented or registered, no observations were fabricated,
  and no collector or experiment is running. A real candidate and trustworthy timing evidence are
  required before collection. The full walk-forward adoption gate remains unchanged.
- Extracted common finding/identity helpers and prediction, draw, benchmark, product-stage and
  release validators into data/health_checks/. The public output_findings() and legacy imports
  remain intact; health.py is now 2,303 lines. Exact serialized findings (including identity,
  severity, evidence and revisions) matched the original source on 52 complete healthy/corrupt
  fixture variants and both current local tour outputs; release-lineage observations also matched.
  The Kalshi purity guard's specific output-validator exception follows the moved validator.
- Verification: 1,190 Python tests and 339 web tests passed; focused final prospective/purity checks
  passed 17 tests. Ruff, TypeScript, web lint (zero errors, nine warnings), git diff --check and the
  24-route production build passed. Browser checks passed 8/8 on desktop/mobile, including tab
  Back/Forward, reloads, follow/unfollow, ATP/WTA isolation, profile/board continuity, cross-tab
  storage, blocked storage, calibration accessibility, and section navigation. Mobile screenshots
  confirmed both the document and body fit the 390px viewport.
- The current local data is not deployable: the integrity gate reports an invalid ATP accuracy
  release entry and stale WTA Abierto GNP Seguros progress. The original gate reports the same
  conditions; enforcement was preserved. A fresh validated data release is required before deploy.
  Existing Tennis Abstract changes and receipts were preserved. Nothing was committed, pushed,
  or deployed; the local preview uses the existing generated data.

## 2026-09-04 — Publish the approved improvements

The user explicitly authorized implementation and pushing to remote, including the production
refresh triggered by master. Remote history through 9139f64 contains six automated evaluation-log
commits since the local base; preserve those observations alongside the local benchmark receipts.

- [x] Review the completed changes and current production status. The latest completed production
      refresh passed and there are no open health incidents; the previously reported failures are
      confined to stale local generated data, which will not be uploaded.
- [x] Commit the approved implementation and reconcile remote evaluation history without losing
      observations or changing frozen benchmark evidence.
- [x] Push master and follow the production workflow through tests, fresh data generation, the
      integrity gate, deployment, and live-serving verification.
- [x] Confirm the live improvements, update the preview, and append the final deployment review.

Deployment uses the existing CI data cache and normal regeneration/gates. Do not publish the stale
local output or bypass either release gate.

### Deployment gate repair

Run 33912913051 passed CI but blocked publication on both graded Tennis Abstract reports.
The producer and browser intentionally omit naive standard errors for dependent tournament
reach outcomes; the Python gate incorrectly required them as soon as a stage had two results.

- [x] Replay producer-generated reports with pending, partially graded, and completed reach stages
      through the gate, including a negative case with invented independent-sample uncertainty.
- [x] Make the reach-stage validator enforce the existing no-naive-SE contract, run the regression
      suite, push the correction, and follow the replacement release through both gates.

Repair verification: the new lifecycle replay reproduced four failures before the change; all
187 focused benchmark/health tests and Ruff passed afterward. The gate now requires null reach-stage
SEs, matching the producer and browser, while retaining numeric paired SEs for match comparisons.

### Publication review

- Pushed the implementation and preserved all remote/local forecast observations in e8f6fcb and
  987c590, then corrected the settled reach validator in eeb0eb7. Frozen evidence hashes match the
  committed Git objects, and checkout attributes preserve their original bytes across platforms.
- Replacement production run 33914194990 completed successfully on eeb0eb7. CI passed 1,195 Python
  tests with one skipped, 339 web tests, Ruff, TypeScript, lint with zero errors/nine warnings,
  the production build, and 8/8 browser checks. The pre-deploy integrity gate and 22/22 live-serving
  checks passed; the two benchmark health incidents closed automatically and no open incidents remain.
- Live release 90816684-b082-47d8-ae7f-f00823a360d3 has health timestamp 2026-09-04T20:07:05Z.
  The benchmark grades 28 ATP and 45 WTA eligible matches, retains 36/19 exclusions, and reports
  all seven reach stages with the original post-start and one-tournament caveats.
- Verified the live WTA Match Center shows the new section navigation, Following controls and
  current scores. Refreshed the local static preview from that accepted public release, verifying
  all 449 declared artifact hashes before replacing its data, and opened the live Match Center.

## 2026-09-06 — Advance the bracket view with tournament progress

The linked US Open actual draw still starts at R128 with eight section controls. The current
renderer always uses the original bracket size and leading rounds (history checked at ef832b3).
Default to the earliest unfinished round, regroup its remaining slots, and retain a full-draw
control for historical results. Upcoming draws retain the opening round; a settled draw retains
the final. Never skip an unfinished match because another section has advanced further.

- [x] Derive the current round from confirmed results and build section geometry from the
      remaining field while preserving original round and match identities.
- [x] Add remaining/full draw controls and make the bracket height follow its visible match count.
- [x] Apply the current-round boundary to the forecast draw map; expose every remaining candidate
      behind each "others" total on hover, click/tap, and keyboard activation, with explicit
      reach/win labels distinguishing semifinal winners from tournament winners.
- [x] Cover mixed-round progress, byes, small draws, final/completed states, and full-draw recovery;
      extend the live-serving contract and verify the rendered behavior.
- [x] Run web checks, reconcile git history, record the lesson and append the review.

Design check-in: retain the existing court palette, display/body/mono typography, and bracket
cards. The useful change is structural: current-round geometry removes obsolete columns, and
an inline candidate disclosure expands within its card without covering neighboring paths.

### Review

- Actual draw now defaults to its first unfinished round, retaining the final after completion.
  Sections are rebuilt from the remaining field, so the live ATP US Open shows all eight R16
  matches and all seven later matches together. Full draw restores R128 onward and every section.
  Height contracts with the remaining match count. Forecast maps likewise discard settled rounds.
- Forecast cards label the outcome explicitly: QF winners reach SF; SF winners reach the final;
  championship candidates win the tournament. Labels use the serialized round name because
  published Python base nodes omit the browser scenario engine's roundIndex field.
- "Others" has a native hover preview containing every omitted positive-probability candidate.
  Click/tap or Enter expands a scrollable list with player links; Escape collapses it. A native
  preview avoids moving a centered card before a pointer click lands. Tiny positive odds display
  <0.1% instead of zero. Exact probabilities and model evaluation remain unchanged.
- Bracket query controls now use framework-observed native history. The browser replay exposed
  an existing Forecast -> Actual transition that retained the forecast view; both directions and
  reload now preserve the selected view and URL.
- Validation: all 352 web tests passed, followed by 116 focused tests after the final navigation
  repair. TypeScript and the 24-route production build passed. Final lint has zero errors and the
  same nine existing warnings. The built route passes the extended live-serving marker contract.
  Added the R16 progression/disclosure fixture and browser checks to the existing CI smoke runner.
- Connected-browser checks covered current production data and the deterministic fixture: 15
  remaining matches, eight full-draw sections, section-8 -> remaining recovery, six semifinal
  outsiders, thirteen title outsiders, click and Enter/Escape, view switching, and reload. Desktop
  and 390px mobile inspection confirmed the page/body stay within the viewport. The standalone
  automated browser-smoke runner was not executed locally; these interactions were replayed in
  the connected browser.
- Preview uses accepted release ab12b7df-2f65-4f34-b539-933749dbfe2c, generated
  2026-09-06T13:44:36Z. All 457 declared public artifact hashes and release closure passed the
  existing release verifier before copying its data into the static preview. Source data was not
  regenerated or replaced. Git history was rechecked at ef832b3 before this review. No production
  push or deployment was performed.

### User correction — WTA progression is still blocked by missing bracket results

The user correctly observed that the WTA preview does not reach the promised R16 view. At
f873e5d the UI change is present and ATP starts at R16, but accepted release
ab12b7df-2f65-4f34-b539-933749dbfe2c has one unresolved WTA match in each of R128/R64/R32.
R128 match 34 is Nikola Bartunkova–Mayar Sherif; its missing winner propagates through
Bartunkova–Tatjana Maria and Mirra Andreeva–Bartunkova to a null R16 opponent for Potapova.
The same release's profiles record all three results, including duplicate short/extended
Mayar Sherif name forms. The upcoming event shard already names Andreeva–Potapova in R16.

The earliest-unfinished-round rule therefore correctly remains at R128 on this inconsistent
input, and the Full draw control stays hidden because no leading round can retire. The prior
completion report was too broad: real-data browser verification covered ATP, not WTA.
No result or winner has been inferred or patched into the accepted preview data.

Follow-up: reproduce and repair the WTA result/name reconciliation at the producer, add the
appropriate cross-artifact gate regression, regenerate a consistent accepted release, and verify
both real tours' default progression before reporting the WTA outcome complete.

## 2026-09-06 — Repair WTA progression and verify the complete bracket change

Implementation authorized by the user's “Implement and double check everything.” Local source
records tie both Mayar Sherif spellings to WTA player ID 318711; the accepted WTA draw loses the
Bartunkova result chain while its schedule already includes Andreeva–Potapova in R16.

- [x] Reproduce the result-chain failure and canonicalize the proven Sherif identity variants.
- [x] Add an independent pre-upload invariant for a same-event scheduled matchup missing from
      the draw, with regression coverage and valid-state exemptions.
- [x] Regenerate current outputs through the supported pipeline and integrity gates; refresh the
      local preview from the verified artifacts.
- [x] Verify both real tours, full/remaining draw, forecast meanings and candidate disclosure;
      run automated browser checks and the relevant Python/web validation.
- [x] Record the correction lesson, reconcile history, and commit the reviewed local changes.

Check-in: retain the earliest-unfinished-round rule. Repair its source evidence rather than
skipping the unresolved WTA match. Keep historical draw access and the forecast disclosures.

### Review

- Corrected both extended Sherif spellings using first-party WTA ID 318711 and the existing
  match-evidence falsifier. The regression first failed on the original source and then passed:
  all 112 opening-through-R32 results survive canonicalization and the authoritative draw join.
  Population version advances from 5 to 6 because deduplication changes match counts; its
  fingerprint contract and the same-version historical drop replay advance together.
- Added `output.bracket.scheduled_match_missing` to the pre-upload gate. It compares independent
  scheduled pairings with the same stable event ID, round and canonical draw occupants. The old
  accepted snapshot produces exactly the missing Andreeva–Potapova finding; ATP stays clean.
  Tests cover the repaired pairing, reverse orientation, explicit aliases, completed matches,
  completed events, absent draws, qualifying, placeholders and unseated entrants.
- Refreshed current WTA stats and both tours' live sources through their normal downloaders.
  The normal all-tour refresh rejected the incompatible saved predictors and rebuilt both.
  The sealed release is a6754b1c-beb8-412f-af82-20bd0080a021 with 453 exact artifacts. The
  semantic integrity gate passed, then the supported publisher accepted and mirrored the release.
  Health generated at 2026-09-06T16:45:14Z reports zero output problems for both tours; benchmark
  acquisition/missing-scorecard notes remain informational. No integrity check was bypassed.
- Both regenerated US Open draws now have all 64 R128, 32 R64 and 16 R32 matches resolved.
  The restored WTA chain is Bartunkova–Sherif 6-1 6-2, Bartunkova–Maria 6-7(5) 6-2 6-3, and
  Andreeva–Bartunkova 6-2 7-6(5), feeding Andreeva–Potapova into R16. Forecast artifacts agree
  on the confirmed-round boundary.
- Validation: all 1,198 Python tests and 352 web tests passed; Ruff, TypeScript and the production
  build passed. Web lint has zero errors and the same nine pre-existing warnings. The full
  automated browser smoke passed 10/10 route/viewport checks. Extended the bracket smoke to
  explicitly exercise ATP and WTA independently; the focused desktop/mobile rerun passed.
- Rechecked the new accepted data in the connected browser for both tours: four remaining
  columns and 15 cards, all eight historical sections, section 8 -> remaining recovery, WTA's
  restored scores in section 5, forecast labels and minimap, six SF outsiders, thirteen title
  outsiders, keyboard collapse, and scenario selection/reset on the formerly missing WTA pair.
  At 390px the document stays within the viewport; at 1280px all four columns fit. Reset the
  temporary viewport and left the user's tab on WTA actual draw, R16 onward.
- The local serving verifier confirmed all 453 artifact hashes, 419 shard references, release
  identity, freshness, coverage and the new bracket contract. Its complete production run was
  16/22: six hosting checks intentionally require Firebase behavior/production-origin URLs that
  the minimal local static server does not provide. This is not a production deployment check.
- Git history was reconciled at f282172/f873e5d before this review. Retained the pipeline's new
  append-only forecast and comparison observations and refreshed benchmark ledger separately
  from the implementation. Changes and review are saved locally; no push/deploy was performed.

## 2026-09-06 — Publish the bracket progression repair

The user explicitly requested committing to the main branch and ensuring a proper deployment.
This repository's production/default branch is `master`. The verified implementation is on
`codex/bracket-progress-details`; remote master has advanced since the local work began.

- [x] Merge with the current remote master, preserving all independent forecast observations.
- [x] Check the merged changes, run any verification required by the merge, and push master.
- [x] Follow the production workflow through tests, data integrity, publication and live serving.
- [x] Verify current ATP/WTA live bracket progression and forecast disclosures; record the review.

Check-in: deploy through the existing master-push workflow and its two gates. Reconcile the
remote updates before pushing, and carry the request through verification of the live site.

### Review

- Merged the implementation into the current production/default branch, `master`, and pushed
  e1702985bd2849905c9a4ea40c05243eca312dc7. Remote forecast history remains an exact prefix;
  retained 17 distinct new ATP and 67 WTA observations. Reconciled the Kalshi ledgers through
  their normal frozen-field upsert and regenerated the report without altering benchmark inputs.
- The merged tree passed all 1,198 local Python tests and 352 web tests. Production CI passed
  lint, TypeScript, build, browser smoke and all web tests; Python CI passed 1,197 tests with
  one platform-dependent skip. Git history was rechecked against origin/master at e170298
  before finalizing this review.
- Production run [34059698014](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/34059698014)
  completed successfully on attempt 2. The first attempt published valid data, but immediate
  live verification caught old HTML referring to a removed stylesheet and lacking the new
  bracket marker. Bare production URLs subsequently served the current HTML and stylesheet,
  and an independent verifier passed 22/22. Reran the failed job without weakening either gate;
  all jobs and the rerun's 22/22 live checks passed. Deploy-health issue #51 auto-closed.
- Final public health is `ok: true`, generated at 2026-09-06T21:23:54Z, matching the CI build.
  Accepted release c67a8eab-02dd-4d25-9307-bfc3af1b4a26 has manifest SHA-256
  931e406bc460ccc55cc517d09156ba6fe209371faf0f52e8798e25e66a784c53. The live gate verified
  all 453 exact artifacts, 419 shard references, 20 required absences, seven begun events,
  hosting behavior and the new bracket progression/candidate-details marker.
- Verified both tours at the live US Open URL: Actual draw starts at R16; Full draw exposes all
  eight historical sections; returning from section 8 restores the remaining draw. WTA's
  Andreeva–Potapova pairing is present. The forecast map begins at R16, and labels explicitly
  distinguish reaching the final from winning the tournament. ATP's displayed Zverev 65%
  is the chance to reach the final. Residual lists expand by click/Enter, have hover previews,
  and close with Escape; all six remaining ATP semifinal candidates were inspectable.
- The live mobile view stays within a 390px viewport. Reset the temporary viewport and left a
  production WTA bracket tab available. The latest pre-deployment data had independently
  recovered the missing WTA results already, so deployment proof used the new release identity
  and live UI contract in addition to the restored results.

## 2026-09-07 — repair blocked WTA refreshes

User requested fixing the remote findings and authorized online verification and manual
corrections. Isolated branch `codex/wta-deploy-repair` starts at production `0143761`;
the completed research checkouts and original data remain preserved. Plan checked in
with the user before implementation.

- [ ] Reproduce the four missing pending probabilities using isolated production inputs;
  distinguish identity splits, absent eligible history, and provider metadata failures.
- [ ] Verify Kia/Barranquilla, player identities, and pending alias proposals against
  official sources and the match-record falsifier. Apply only corroborated corrections.
- [ ] Repair the producer and add incident replay coverage to the existing integrity
  contract. Preserve adopted population/model policy and unrelated research changes.
- [ ] Regenerate both tours and the web data mirror; run focused regressions, full
  relevant suites, lint, and pre-deploy integrity checks.
- [ ] Review the diff, publish the verified fix, observe deployment and live serving
  verification, and confirm the remote health findings recover.

### Review

Pending. Keep the existing publication gate blocking until the corrected producer passes.

### Implementation and local acceptance

- [x] Verified official WTA 2093 is Kia/Barranquilla, Hard, WTA 125, and profile 322451
  is Xiaodi You. The alias passes the match-record falsifier; the article override passes
  the real online metadata parser and article falsifier. Sherif's proposed alias already
  exists in production, so no additional Sherif population change is needed.
- [x] Corrected the reversed You spelling and advanced the population contract to 7.
  Added archive validation, additive recovery, WTA model invalidation, complete snapshot
  creation, and blocking `output.population.lower_history_missing` evidence.
- [x] The real production snapshot contains no WTA lower directory. A repaired candidate
  preserves all 235 existing files byte-for-byte and adds 11 yearly WTA lower files.
  Recovery replay detects all 10 missing completed seasons, restores them, preserves warm
  files, and forces model rebuilding. Hashes: `tasks/deploy/2026-09-07-wta-recovery.json`.
- [x] Full Python suite: 1,209 passed; full lint and diff whitespace checks pass.
- [x] Refreshed official current-season WTA main/qualifying/125 results and rebuilt both
  tours under the existing adopted model policy. All four incident pairs are now priceable;
  the newly qualified Katerina Tsygourova also receives a real model probability.
- [ ] Publish the repaired recovery asset and tested code, then verify live deployment
  and automatic issue recovery. Local old evaluation-stage warnings predate this repair.

Official evidence: https://www.wtatennis.com/tournaments/2093/Barranquilla/2026/draws,
https://www.wtatennis.com/tournaments/1112/Montreux/2026/draws,
https://www.wtatennis.com/players/322451/xiaodi-you,
https://www.wtatennis.com/news/4565851/zheng-defeats-you-pareja-advances-in-us-open-qualifying.

### CI-only fixture isolation follow-up

The first production attempt passed web tests/build/browser smoke, but five old health
replays read the real lower directory because their filesystem binder did not include
that newly consumed input. Local archived history masked this fixture omission.

- [ ] Bind lower-history paths to each replay's temporary filesystem, populate clean
  baseline history, and add the missing-history incident to the full CLI replay matrix.
- [ ] Run the complete suite from a clean source copy with no real raw/output data.
- [ ] Publish the fixture correction and continue production/live verification.

- [x] Bound lower paths, supplied fixture-owned clean seasons, and added a ninth full
  incident replay for missing 2021 history. All 1,210 tests pass in 38.42 seconds from
  an isolated clean Git index with no developer raw/output archive; lint passes.
  Production behavior and the already-verified recovery asset are unchanged.

### Production acceptance — 2026-09-08 00:45 UTC

- [x] Published the repaired `data-archive/raw-archive.tar.gz`, preserving the original
  235 files and restoring 2016–2026 WTA lower history. GitHub's asset digest matches
  `355ecaa24e811dc525463d0d1d872dd4a28b7929f88f46a12527309bc7a11bab`.
  The original archive and verification logs are retained in the isolated local
  `.research/2026-09-07-deploy-repair-evidence` directory.
- [x] Pushed implementation `df4cf56` and replay isolation correction `08871ca` to
  production. Rechecked Git history against `origin/master` at `08871ca` before
  finalizing this review; the separate research checkout remains untouched.
- [x] Production run [34173159083](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/34173159083)
  completed successfully. Python CI passed 1,209 tests with one platform-dependent
  skip; local clean-source verification passed all 1,210. Web CI passed 352 tests,
  lint, type checking, static build, and all 10 route/viewport smoke checks.
- [x] Recovery, model rebuilding, the pre-deploy integrity gate, publication, Firebase
  deployment, and all 22 live serving checks passed. The live gate verified all
  458 exact artifacts and 20 required absences for accepted release
  `38882bc9-954a-4805-9b30-4579394c63f7`, manifest SHA-256
  `9873802cb42a7377c89300469c8008c209b3965ebc1b2d957dee280a54bdd9fb`.
- [x] Independently fetched public health and WTA brackets: health is `ok: true`,
  generated at `2026-09-08T00:43:44Z`; both models use population version 7 with
  no output problems. Kia is Hard/WTA 125; Montreux is Clay/WTA 125. All four
  original incident pairings plus Tsygourova–Burel have valid model probabilities.
- [x] All seven original data-health issues (#52, #53, #55–#59) auto-closed, as did
  the intermediate test-failure issue #60. Redundant alias proposals #47 and #54
  were closed after confirming their corrections are incorporated. The remote
  issue/PR listing is empty. No model policy or integrity gate was weakened.

Review complete: all repair and follow-up work above is accepted in production.

## 2026-09-08 — finish default-branch and PR consolidation

User requested everything committed to the main/default branch, nothing open, and all
PRs merged. The actual default branch is `master`. Production repair commits are already
there, but PRs #47 and #54 were closed as duplicates rather than merged. Their Sherif
and Kia corrections are already present, with the verified timeless Barranquilla title.

Check-in: reconcile those two proposal histories while retaining the verified production
tree, record the merge receipts, and verify no open remote PRs/issues remain. A separate
active model-research task has substantial unpublished experiments; the user has been
asked whether consolidation includes that work before crossing its production boundary.

- [ ] Merge both alias proposal histories, resolving duplicate aliases to the existing
  verified production definitions, and prove no executable/data change is introduced.
- [ ] Publish the merge history to `master`, verify GitHub records both PRs as merged,
  and reconcile the local default branch without disturbing the active research checkout.
- [ ] Record the final remote state and the user's scope decision for active research.

### Review

Pending remote merge receipts and scope clarification.

### PR consolidation acceptance

- [x] PR #47 is merged at `79f560f`; PR #54 is merged at `aebad03`. GitHub reports
  both merge times as `2026-09-08T01:02:06Z`. The duplicate Sherif key was omitted
  and the already-verified timeless Barranquilla article resolution retained.
- [x] Both proposal tips are ancestors of `master`. Compared with deployed repair
  `78bef03`, the consolidated tree changes only the task log and lessons; executable
  code, tests, workflows and data are byte-identical. Existing production test and
  live-serving acceptance therefore remain applicable.
- [x] Remote open PR and issue listings are both empty. The local default branch was
  fast-forwarded to `origin/master` in the repair worktree; original research checkout
  and its active worktrees were preserved. Git history was rechecked at `aebad03`.
- [ ] Scope clarification remains pending for the separate active model-research task.
  Its unpublished experiments are not represented as production-merged or complete.

Deployment repair and remote PR consolidation are complete. This record supersedes
the earlier "closed as duplicates" status; both PRs now have verified merge receipts.


## 2026-09-10 — authorized general correctness release execution

User check-in: “Okay push then” authorizes the reviewed general-correctness integration,
validation, production push and live verification. See
[scope and evidence](research/2026-09-10-general-release.md) and
[release plan](research/2026-09-10-general-improvements-release-plan.md).

- [x] R0: Isolate from fresh origin/master; retain rollback metadata and recovery archive.
- [x] R1: Integrate the reviewed fixes while retaining production recovery and identities;
  combine population versions as 8, migrate reviewed ledger contracts, preserve schema 5.
- [ ] R2: Complete the clean full Python suite, web tests/lint/type checks/build/browser checks.
- [ ] R3: Rebuild ATP/WTA, evaluate and validate actual full/quick outputs, saved-model loads,
  recovery and public mirroring with private receipts excluded.
- [ ] R4: Commit the reviewed release, reconcile latest production, push master, monitor CI
  and verify the live generation.
- [ ] R5: Append deployment receipt and remaining separate candidate work.

Review: Integration is in progress. No additional deployment permission is required.


### R1/R2 review — release migration and clean checks

- [x] R1b: Promote incompatible saved model contracts to full workflow refresh;
  test both tours and preserve ordinary quick/schedule/dispatch behavior.
- [x] R2: 1,312 clean Python tests, 359 web tests, lint/type/build, 10 browser checks
  and repository Ruff passed. Existing web lint warnings remain unchanged.
- [x] Recovery replay: 246 files including all 11 adopted WTA lower-history seasons.

The first integration checks correctly rejected unmigrated reviewed-ledger versions;
ledger metadata/hashes, alias contract and historical gate fixtures now consistently
use population 8. No reviewed match or quarantine was changed by that migration.


### R3 review — local release accepted

- [x] Both full model rebuilds and all 17 annual evaluation folds per tour completed.
- [x] Benchmark alias migration passes its committed-history regression and 36 focused tests;
  historical predictions remain exact across the full rerun.
- [x] Full and quick gates passed with zero findings; both releases accepted and mirrored.
- [x] Quick mode kept both fitted model IDs; strict saved reload and 36 probability witnesses
  per tour match exactly. Actual accepted-cache restoration passed.
- [x] Actual public mirror: 462 artifacts / 18 absent paths checked. Real-data production
  build and 8 browser route/viewport checks passed; earlier fixture checks were 10/10.
- [x] Preserve local verification data separately; release source retains production ledgers.
- [ ] R4: Push the scoped release, wait for production CI and verify live serving.
- [ ] R5: Record deployment receipt; leave the surface candidate as separate follow-up work.


### R4/R5 review — production accepted

- [x] R4: Source `c5dc31e` pushed to `master`; production run `34549366788` succeeded.
  CI: 1,318 Python tests plus one macOS-only skip, 360 web tests, ten browser checks,
  lint/types/build, both full model rebuilds and the pre-publication integrity gate.
- [x] Independent live verification: 22/22 checks, 462 exact artifacts, 18 required
  absent paths; health generation `2026-09-11T01:45:36Z`, zero warnings/errors.
  Three pre-existing informational source notices remain documented.
- [x] Full release `482db1ef-70bb-4d1c-8672-b004a63b458e`; ATP model
  `50b99b70-f87e-4b13-ab89-93c2ab8f6bb0`, WTA model
  `7879edcb-b3e3-4861-b0f3-4b8da81922bd`. Both serve population8/schema5/42 features;
  WTA threshold32 and 528 reviewed results are verified. Producer SHA matches the push.
- [x] Production bot data commit `00c123b` retained by fast-forward; local verification
  forecast data was not substituted for production evidence.
- [x] R5: Final release report and machine-readable deployment receipt recorded; next
  WTA surface-candidate work must start from accepted production and revalidate the fixed
  candidate against population8. Existing research evidence remains separate.

Review complete: the authorized general correctness release is deployed and verified.
No experimental candidate was adopted. See `research/2026-09-10-general-release.md`.

## 2026-09-14 — Repair blocked production refresh

Check-in: user requested the latest deployment fix. Production at 08b46f8 is
blocked by unresolved SP Open coverage/metadata and a missing Caldas da Rainha
pending-match probability (run 34853624801). Work is isolated from model research.

- [ ] Reproduce both producer failures against current provider evidence and retained data.
- [ ] Repair event projection/identity as supported by evidence; add broken/clean
  incident regressions and preserve the pre-deploy integrity gate.
- [ ] Run relevant tests, CI lint, and an actual refreshed output gate; review the diff.
- [ ] Publish the scoped repair through the normal deployment workflow and verify
  the live accepted generation; record results and any remaining advisories.

Review pending.

### Investigation and regression review

- [x] Reproduced all four production blockers in broken/clean incident replays.
- [x] Verified SP Open's official WTA 1139 PDF: Sep 14–20, 32/32 shared ESPN entrants;
  exact Wikipedia metadata and 32-slot singles fallback also resolve.
- [x] Verified Gao's WTA 322925 identity, official `GAO, Xinyu` draw label and existing
  70-row raw history; the repository falsifier rejects no contradiction.
- [x] Added scoped event locators and explicit Gao alias. Advanced population 8 -> 9;
  reviewed ledger records/quarantines remain byte-for-byte unchanged apart from version metadata.
- [x] Incident tests cover producer -> health gate and preserve wrong-date/wrong-field
  rejection. Population/alias contract and historical population-drop fixture migrated.
- [ ] Full model/output rebuild and final publication checks are running; deployment pending.

### Scope refinement — ATP calendar gap

- [ ] Resolve advisory #65 as well: the official 2026 ATP calendar has no tour singles
  event between the Sep 13 US Open final and Sep 23 Chengdu/Hangzhou starts. Add a
  dated, per-tour exception only for the generic no-active-event warning; preserve
  missing expected-event, empty-board, ingestion and freshness checks. Test gap boundaries,
  WTA isolation and a missing observed event during the gap.

- [x] ATP gap regression passes: Sep 14–22 only, ATP only, 2026 only; missing observed
  events, an empty board and stale predictors retain their alerts. Official source:
  https://www.atptour.com/en/news/what-is-the-2026-atp-tour-calendar/
- [x] Final CI linter passes. The initial full Python run passed 1,324 tests and exposed
  the intentionally pinned population/alias fingerprint; that contract is updated and
  all 48 targeted contract/incident replays pass. Final full suite is running after #65.

- [x] Final complete Python suite: 1,333 passed in 85.05s; repository Ruff clean.
  Both reviewed ledgers were compared with origin/master: only populationVersion changed;
  all 528 WTA admissions and the quarantine were preserved exactly.

### Final gate follow-up — Valencia identity

The rebuilt release cleared all four original blockers and #65, then caught one newly
visible pending-match identity at Valencia: `Joelle Lilly Sophie Steur` / `Joelle Steur`.
The WTA 328971 profile and ITF 800464256 profile corroborate the name; the retained WTA
lower history contains the short name under 328971 and the match-evidence falsifier passes.

- [x] Scan every current retained WTA draw against the rebuilt main/lower rating union:
  Steur is the only additional unmatched real entrant.
- [x] Add the explicit Steur alias within the still-unreleased population9 migration;
  extend the same broken/clean producer-to-gate replay to Valencia's captured draw.
- [x] 82 focused identity, predictor-contract and incident tests pass; final lint clean.
- [ ] Rebuild the final alias contract, rerun the actual artifact gate and site build,
  then deploy. The first local candidate remains unaccepted and was never published.

### Local acceptance and production handoff

- [x] Final ATP/WTA rebuild and evaluation completed under the population9 alias contract.
  Pre-publication integrity gate passed; local release
  `ef2429c8-4dca-41a9-ba1e-6b54ee689752` was accepted and mirrored with 464 artifacts.
- [x] Local health generation `2026-09-14T16:20:23Z` has zero errors/warnings;
  four informational upstream coverage/overlay notices remain. Static site build passes.
- [x] Preserve local verification evidence separately and restore the production evaluation
  ledgers before publishing source. No generated verification data was committed.
- [x] Scoped source repair `6b22175` pushed to master. Production run `34868064941`
  passed 1,333 Python tests with one platform-specific skip, 360 web tests, all ten browser
  checks, lint/type checks and the fixture build. Nine existing web lint warnings remain.
- [ ] Production full refresh is running; complete final live verification and alert recovery
  before recording the deployment as accepted.

### Final review — deployment repaired and verified

- [x] All investigation, regression, rebuild and deployment items for this repair are complete.
  Production run `34868064941` succeeded at source `6b22175`, including both full rebuilds,
  the pre-publication integrity gate, accepted publication, Firebase deployment and live checks.
- [x] CI and independent live verification each passed 22/22 checks: 464 exact artifacts,
  18 required absent paths, 426 referenced shards and exact coverage of 12 begun events.
  Live health generation `2026-09-14T16:58:13Z` has zero errors/warnings and four informational
  upstream coverage/overlay notices. Release: `738de886-131e-473f-95e4-683ee8364d0c`.
- [x] Both live model contracts are population9/schema5 and identify source `6b22175`.
  SP Open is Hard/WTA250 with a 32-player official WTA 1139 draw and real projections.
  Caldas and Valencia both serve finite model probabilities under the verified player names.
  All 528 reviewed WTA results remain verified.
- [x] Data alerts #62–66 closed automatically. A separate watchdog alert #67 had reported
  an outdated last-success timestamp; its exact query returned the Sep 13 success on recheck.
  Normal watchdog rerun `34870101230` passed with the unchanged 26-hour window and closed it.
  No monitoring code was changed, and no open issues remained at verification.
- [x] Preserve production forecast/benchmark commit `0d97917` by fast-forward. Research
  remains isolated; local verification data was not substituted for production evidence.

Review complete: the latest deployment is fixed and the published generation is verified.
Machine-readable receipt: [2026-09-14-deploy-repair.json](deploy/2026-09-14-deploy-repair.json).

## 2026-09-15 — Issue #68 implementation

User approved implementation after the root checkout's plan check-in. Repair branch
`codex/issue-68-monterrey` starts at production 7899976; research remains separate.

- [x] Trace the failure: run 35025764676 logged WTA results through September 17,
  while coverage was built September 15. The projector's data-relative 18-day window
  dropped Monterrey's August 29 final; coverage's build-relative window retained it.
- [x] Capture the ESPN September 17 Caldas result and retained Monterrey rows/draw.
  No failed-run artifact was available; the incident replay is explicitly reconstructed.
- [ ] Bind projection retention and cached draw identity recovery to coverage's build date.
- [ ] Add a broken/clean producer-to-gate replay and normal retention boundary checks.
- [ ] Run regression suite and lint; record the final review and release readiness.

### Review — issue #68 implementation complete

- [x] Export passes coverage's buildDate to the tournament producer. Both its 18-day
  selection and evidence-based cached-draw identity recovery use that date; observed
  dates still control lifecycle inference. No health invariant or model contract changed.
- [x] The reconstructed incident fails on the old exporter and passes after the fix.
  Eight new cases cover the broken/clean producer-to-gate replay and September 15–17
  retention boundaries with both stale and future data maxima. Full 27-match history
  remains available while the August 29 final is retained.
- [x] Focused suite: 106 passed. Complete Python suite: 1,342 passed in 121.10 seconds.
  Repository Ruff and git diff whitespace checks pass. No web source/dependency changes.
- [x] The validated retained WTA TennisPredictor also reproduces the broken shell and
  restores the fixed 28-player, 27-result completed card with champion Diane Parry.
  Private replay JSON and receipt live in tennis_model/data/cache/issue-68/.
- [x] The snapshot's independent prediction audit is stale on the replay date in the
  untouched baseline and both variants. This is a scoped incident verification, not a
  fresh all-artifact release acceptance. A new production refresh must regenerate its audit.
- [x] Record the generation-clock lesson and preserve the existing coverage gate.

Implementation ready for release review on codex/issue-68-monterrey. No production push,
workflow dispatch, issue comment, or issue closure performed.

## 2026-09-15 — Authorized issue #68 release

User requested push and merge after reviewing repair 296f43e. Production remains
7899976, the repair's direct parent, so the tested fix can be fast-forward merged.

- [ ] Push the repair branch and fast-forward production master to the reviewed repair.
- [ ] Follow push-triggered tests, refresh, integrity gate, deployment and live verification.
- [ ] Verify issue #68 recovery and record the release outcome.

### Release review — Monterrey repair deployed

- [x] Repair branch pushed and production master fast-forwarded to 915eb04, containing
  tested source fix 296f43e. No unrelated research was merged.
- [x] Run 35046934852 passed 1,341 Python tests (one platform-specific skip), all 360
  web tests, type/build checks and browser smoke checks. The quick refresh and
  pre-deploy integrity gate passed; Firebase deployment succeeded.
- [x] CI and independent live verification each passed 22/22 serving checks.
  Published generation: 2026-09-16T02:24:27Z; accepted release:
  955a988b-c650-46de-bf11-e3274077a329.
- [x] Live Monterrey is a completed full card: 28 players, 27 main-draw results,
  champion Diane Parry, no coverage shells. Issue #68 closed automatically.
- [x] Preserve the distinct remaining outcome: overall workflow conclusion is failure
  because the post-deploy data-health reporter opened warning #69 for one failed ATP
  ESPN query (20260923; 27/28 queries succeeded). Deployment and serving succeeded;
  the warning remains open and was not suppressed or manually closed.

Receipt: tasks/deploy/2026-09-15-monterrey-release.json. Authorized merge/push and
release verification are complete; the separate upstream warning remains observable.

## 2026-09-06 — Assess model improvement opportunities

The user requested a detailed assessment of whether more data, time or AI-assisted research
could improve DEUCE. This entry records the assessment and a proposed next round; it does
not supersede the separate production deployment verification above.

- [x] Inspect the adopted model, research ledger, rejected ideas and prospective evaluator.
- [x] Check local data coverage, saved paired-effect precision and player-order consistency.
- [x] Record evidence, priorities and limitations in
      `tasks/research/2026-09-06-model-improvement-assessment.md`.
- [ ] Proposed implementation: correct historical information cutoffs and enforce identical
      forecasts under player exchange; extend regression coverage and the relevant output gate.
- [ ] Reproduce the corrected incumbent, then select bounded data and uncertainty-model
      experiments from paired error slices under a frozen evaluation protocol.
- [ ] Validate promising candidates with the full arbiter, production-state parity and a
      predeclared future comparison appropriate to the effect size and update policy.

Check-in: the current request is assessment. The staged implementation above is a proposal
for review before code changes under the project's planning convention.

### Review

At `e170298`, both validated saved predictors give different implied probabilities when the
same hypothetical matchup is reversed: 435 pairs per tour among the first 30 exported live
ranks show mean discrepancies of 0.973 percentage points ATP and 1.466 WTA. Source review
also identified current career-style profiles and full-frame serve priors in historical
features; their effect on model scores remains unmeasured. Local data coverage and the
saved WTA threshold-32 comparison informed the proposal. No candidate was trained or
adopted, no production artifact was rewritten, and no deployment was initiated.

## 2026-09-06 — Detailed model research plan and new-session handoff

The user requested a detailed staged plan identifying dependencies, parallel work and
the exact completed research and remaining implementation. The authoritative handoff is
`tasks/research/2026-09-06-model-research-plan.md`, supported by the assessment and
`tasks/research/2026-09-06-model-assessment-evidence.json`.

- [x] Reconcile current code/history and separate verified findings from hypotheses.
- [x] Record artifact identities, diagnostic recipes and limits of the available evidence.
- [x] Define phases, shared interfaces, owners, parallel lanes, acceptance tests and budgets.
- [x] Document the WTA dual-state baseline, research/prospective protocol limits and resume steps.
- [x] Phase 0: after implementation check-in, preserve inputs, isolate work and agree contracts.
- [ ] Phase 1A: enforce player-exchange consistency across all prediction paths and gate it.
- [ ] Phase 1B: chronological style/serve state, serialization parity and bounded timing audit.
- [ ] Phase 1C: independent match/stat coverage census and prioritized acquisition proposal.
- [ ] Phase 1D: outcome-independent evaluation, uncertainty reporting and cache/experiment identity.
- [ ] Phase 2: sequential integration, complete regression verification and evaluator freeze.
- [ ] Phase 3: reproduce the corrected ATP and dual-state WTA incumbents; inspect paired errors.
- [ ] Phase 4A: acquire/freeze one justified data candidate in staging.
- [ ] Phase 4B: build a bounded uncertainty-model prototype with prediction-state parity.
- [ ] Phase 5: run data/model full A/B experiments sequentially and record every verdict.
- [ ] Phase 6: register an appropriate future comparison and activate collection when ready.
- [ ] Phase 7: review any adoption, rebuild through both gates and verify an authorized release.

Check-in: this task creates the plan. Implementation is not started. Phases 1A/1B/1C may
use separate workers after phase 0; the coordinator owns 1D, shared contracts and merges.
Data acquisition and model coding may overlap in isolated roots. Different numerical
hypothesis searches and Tier-2 arbiters remain sequential under `PROGRAM.md`.

### Review

Rechecked Git at `f4a221b`; its change from the assessed `e170298` is deployment
documentation only. The plan reconciles that completed deployment, records the exact
saved predictor IDs and hashes, distinguishes source-level look-ahead findings from
unmeasured predictive effects, and includes acceptance criteria and session-end records.
The next implementation action is phase 0, not another unrestricted tuning sweep.
Only planning/evidence documentation changed; no model, evaluator, source acquisition,
scheduled collector or deployment was changed by this task.

## 2026-09-06 — Phase 0: preserve and prepare the model research baseline

The user explicitly authorized Phase 0. Complete the preparation checkpoint and its
interface decisions; do not begin the Phase 1 fixes or a candidate search in this task.
Preparation clock recorded at 2026-09-06T21:33:48Z; code baseline is `f4a221b`, with
the same model implementation as the assessment at `e170298`.

- [x] Reconcile status/history, review the handoff and relevant research lessons, and check disk.
- [x] Commit the research plan/evidence and preparation log without unrelated changes.
- [x] Create isolated coordinator and allocated worker worktrees with independent data/runtime roots.
- [x] Preserve and hash inputs, normalized identities, source/config/dependency information,
      predictor artifacts, selected player lists and archived A/B evidence in a private snapshot.
- [x] Reproduce the saved exchange diagnostic and WTA paired delta through the supported loader.
- [x] Run the incumbent Python suite and Ruff in the isolated environment; record actual timings.
- [x] Save decisions for shared probability, temporal style state, serve priors, evaluation
      orientation and versioned cache/receipt contracts; assign shared-file ownership.
- [x] Verify snapshot/workspace isolation, reconcile Git and commit the Phase 0 review and handoff.

Check-in: Phase 0 is authorized by the current request. Private snapshots and worktrees
will live under the ignored project `.research/` directory. No source downloads,
dependency upgrades, new model fits, collector activation or deployment are planned.

### Review

Phase 0 completed; see `tasks/research/2026-09-06-phase0-review.md`, its linked interface
decisions and machine-readable results. The preserved source base is `f4a221b`; plan
commit `d95afc6` seeded four isolated coordinator/A/B/C worktrees. The read-only private
snapshot under `.research/2026-09-06-model-foundation/snapshot/` preserves 18,791 data
files and the existing compatible runtime, with manifest SHA-256
`8636748e1012a1fa1f5a31ea0cdd52f414acfaa78ca5123931e24d1c86473cb9`.

Baseline verification: 1,198 Python tests passed (64.68 s), Ruff passed, and both saved
predictors loaded through strict checks in all four worktrees. The 435-pair exchange
probes and archived WTA paired delta reproduced the assessment. Normalized replays
reconstructed ATP main/enriched 153,480/284,893 rows and WTA 128,978/146,078; enriched
frame-value hashes exactly match the snapshot. The copied main caches contained one
row each and were rejected normally rather than treated as the main population.

All worktree raw data and model outputs are unchanged, every data file has a distinct
inode across the original/snapshot/four worktrees, and the original project data is
unchanged. Test-modified coordinator caches were recorded and restored; diagnostic A
retains only its four normal-loader cache reconstructions. Five shared contracts and
the file-owner map are saved. Preparation changes only docs and the private ignore rule;
Phase 1 repairs, evaluator maintenance, data acquisition and candidate searches have
not started. No push or deployment occurred.

## 2026-09-06 — Phase 1: model correctness and evaluation foundations

The user authorized continuing to Phase 1. Work in the prepared coordinator checkout
on `codex/model-foundation`, based on `c68c321`; preserve the Phase 0 snapshot and the
main project's outputs. This is pre-round maintenance, not a numerical candidate search.
The A/B/C ownership boundaries remain useful implementation boundaries; no additional
agents are required to execute them. Phase 2's final integration/freeze and Phase 3's
full corrected baseline runs remain separate checkpoints.

- [x] A: shared calibrated pair probability, actual predictor/training consumers,
      independent exchange/permutation/parity fixtures and private gate-witness contract.
- [x] B1: date-indexed chart evidence, immutable saved style snapshot, prefix and artifact parity.
- [x] B2: chronological serve-prior sufficient statistics, coherent estimator algebra,
      population controls, serialized state and prefix tests.
- [x] B3: audit source date bases and calibration policies; name any newly proven blocker.
- [x] C: frozen-source event/role/stat census, independent expected denominators, lower-to-main
      evidence and a ranked acquisition proposal with explicit unresolved coverage.
- [x] D: outcome-independent legacy evaluation, paired block uncertainty and fixed slices,
      experiment manifest and complete feature-cache identity; retain existing gate thresholds.
- [x] Run focused validation, document actual results and remaining integration dependencies,
      reconcile Git, and commit a resumable Phase 1 review without publishing or fitting candidates.

Check-in: the user's “Continue to phase 1” authorizes these maintenance changes and
their necessary tests and read-only source research. No data purchase, source ingestion
refresh, dependency change, experiment, collector activation or deployment is in scope.


### Review

Implemented the Phase 1 components in the isolated coordinator checkout on
`codex/model-foundation`, based on `c68c321`. The shared calibrated pair probability,
saved temporal style/prior state and strict schema-4 artifact contract are tested with
their inference mirrors. The evaluator now labels legacy orientation, requires exact
paired keys, retains the existing gate and adds block uncertainty; feature-cache identity
includes input bytes and effective settings. Final validation: 1,230 Python tests passed
in 43.16 seconds, Ruff and diff checks passed. Real style-prefix and serialized serve
query checks passed on both tours. No numerical model experiment or deployment occurred.

See `tasks/research/2026-09-06-phase1-review.md`, its data audit, bounded CSV and JSON
receipts for the exact implementation and next-session commands. The audit found seven
ATP round/date inversions and promoted **B3-R1** to a blocker before Phase 2's freeze.
Neither normalized tour has verified prior-availability columns: the new prior honestly
excludes those observations and currently stays at 0.62. Do not claim global temporal
correctness or a forecast improvement from the component tests.

The private probability receipt builder/validator and conditional health finding are
implemented; full/quick producer wiring, private release copying/public exclusion and
live serving probes remain Phase 2 integration work. The original plan's compatible
real-artifact 435-pair checks remain pending a normal schema-4 fit in Phase 3. The
source-coverage slice awaits preserved provenance; evaluator/runner freeze is pending.
These outstanding acceptance checks are not represented as operationally enforced.

Read-only frozen-input audit: 555 WTA 2024 catalogued finished results remain unmatched
under the recorded join policy; 313 matched WTA 2025 rows lack serve statistics, with
no cached positive-denominator record for those 313. Expected full-calendar coverage,
status eligibility and acquisition yield remain uncertain. A 2024-only candidate cannot
pass the unchanged positive-tune gate. Raw/output data, original project and snapshot
are unchanged; isolated test caches were restored and A's normal-loader caches retained.

## 2026-09-06 — Phase 2: timing repair, release integration and evaluator freeze

The user said “Okay keep going” after the Phase 1 handoff, authorizing the documented
next phase. Continue in the coordinator checkout on `codex/model-foundation` from
`8080e34`; preserve the original checkout, Phase 0 snapshot and raw archive. This is
pre-round correctness/integration work. Full corrected baseline fits are Phase 3;
no source refresh, candidate search, dependency upgrade, push or deployment is planned.

- [x] Trace B3-R1's seven inversions and the long-gap identity candidate to raw sources;
      choose an explicit, evidence-backed chronology/availability policy before coding.
- [x] Preserve timing/source provenance through normalization and fix the proven ordering
      defect without inventing played timestamps; populate only justified serve-prior times.
- [x] Add affected walk/prediction state parity and real-data regression checks; review any
      population/version change separately from changes to prediction semantics.
- [x] Wire independent probability-audit receipts into full and quick producers, enforce
      metadata/artifact/input binding, and integrate private release copying/exclusion.
- [x] Extend both health gates and producer-generated regression tests for missing/stale/
      inconsistent witnesses and accidental public exposure.
- [x] Complete explicit source-coverage diagnostics and research manifest-runner integration;
      freeze evaluator/config/input/runtime identities only after correctness checks pass.
- [x] Run required Python/Ruff and web validation, recheck preserved inputs and Git, and
      commit an exact Phase 2 review/resume handoff including unresolved limits.

Check-in: the current request authorizes implementing the previously documented Phase 2
steps. If evidence changes the intended chronology policy or proves a new blocker,
record the revised design here before proceeding; do not score around an unresolved defect.

### Timing design decision (before implementation)

Raw-file inspection and primary ATP records identify the 2024 defects as conflicting
**event-start stamps**, not recoverable exact match times. Normalize only the three
verified event editions (Metz/Belgrade 3–9 Nov; Winston-Salem 18–24 Aug) to their verified
start while retaining raw dates and marking the basis as event-start. Order their rounds
explicitly; do not turn those dates into played-time claims. Repair the single 2026
Shelton–Nava Munich row by exact pair/date/score evidence, not event-name similarity.

Preserve winning payload source/file and original date/event ID. Recover first-party
WTA played-date/event-bound evidence read-only from the already frozen response cache,
with exact event/match/player/result agreement; carry unique evidence across existing
dedup groups without changing their membership. Stamp fresh WTA adapter evidence for
future normal runs. Admit only justified played-date/event-end serve-prior observations.
Unknown dates remain excluded. The historical benchmark remains explicitly retrospective
where source publication times and exact played dates are unavailable; it must not be
advertised as a certified real-time forecast archive. A new within-edition knockout
inversion must block feature construction instead of being silently scored.

Timing refinement: the first corrected replay preserves ATP's 284,893 matches and removes
all seven inversions (17 start-stamp corrections plus the one exact event-ID repair).
Partial WTA played-date recovery exposes mixed bases in four historical editions. When
one exact-result donor establishes unique calendar bounds and every selected row lies
inside them, but played-day evidence is incomplete, use the verified event start for the
whole edition's retrospective round order. Preserve actual played dates separately for
availability. This conservative fallback changes no selected match and never creates a
played timestamp. Conflicting/out-of-bound evidence remains unresolved and must fail the
inversion check. The evaluator must report how many rows use each date basis.

Timing refinement after the WTA replay: Bol 2016/2017 have one uniform archive
edition stamp exactly one day before the first-party calendar start. Permit this
specific representation pattern only with unique verified bounds and exact-result
donors; retain the original uniform stamp for round ordering and the verified
calendar/played dates for availability. Mixed or larger out-of-span dates remain
unresolved. This labels retrospective ordering rather than fabricating played dates.

Saved-state refinement before freeze: event-end availability creates observations whose
availability is later than the last walked event-start stamp. Preserve the remaining
observations in the saved serve state and admit them into a copied date view strictly
after their availability day. Without this mirror, a later walk would update the prior
while the saved predictor would permanently forget it. Extend the schema-5 validation
and serialization/parity tests in this same maintenance change.

Gate integration: the public metadata now carries the declared chronology policy,
checked row count, date-basis coverage and unresolved inversion count. The pre-upload
health gate and live verifier reject missing/inconsistent coverage or any inversion;
the real frame check still runs before feature construction and before either export
mode. This operational summary is not independent proof of historical played or
publication times; unknown-basis rows remain explicitly counted.


### Review

Phase 2 maintenance and the evaluator freeze are complete in the coordinator checkout.
All three adopted populations preserve exact selected membership and have zero unresolved
round/date inversions; the WTA main rows remain aligned across both states. Full/quick
private prediction receipts, both output gates and private release copying/exclusion are
wired and tested. Inference schema is 5; population version stays 6. Pending event-end
statistics now survive serialization and enter copied query views at the correct date.

Full suite: 1,258 Python tests passed; final runner canonicalization had four focused
passes and an actual freeze/verify readback. Ruff passed. Web: 359 tests passed, typecheck
and production build passed, lint had zero errors and nine unchanged warnings. Original
and worktree raw/output inputs are preserved; isolated verified caches were restored.
See `tasks/research/2026-09-06-phase2-review.md` and its JSON/CSV for the exact frozen
contract, research findings and sequential Phase 3 commands. No baseline fit, numerical
improvement claim, candidate adoption, source refresh, push or deployment occurred.
Real fitted-artifact 435-pair probes remain explicitly assigned to Phase 3's normal fits.

## 2026-09-06 — Phase 3 corrected incumbent and diagnostics

User check-in: “Proceed to phase 3” authorizes the Phase 2 handoff sequence. Work uses
the coordinator at `8be9d74` and the accepted `evaluator-freeze-v2.json`; no source,
evaluator, configuration, dependency or input changes during this measurement round.

- [x] Verify the frozen contract and register fresh private run directories.
- [x] Run the five-bag ATP then production-policy WTA 2010–2026 baselines sequentially;
      retain predictions, row identities, coverage, exclusions, clocks and receipts.
- [x] Establish bounded deterministic reproduction and report yearly/window/fixed-slice
      scores, calibration and paired diagnostics without claiming candidate adoption.
- [x] Fit both real schema-5 final predictors sequentially, save privately and reload
      through the strict loader; run the 435-pair and WTA branch/matrix/receipt checks.
- [x] Pre-register the next hypotheses with budgets, dependencies, slice targets and
      negative controls; preserve unknown acquisition denominators as unknown.
- [x] Verify preserved inputs and Git, write a durable results/resume handoff, and
      commit the research record plus a docs-only handoff in the original checkout.

### Review

Phase 3 completed on frozen implementation `8be9d74`. ATP: 46,195 scored rows,
LL 0.573954 / Brier 0.196334 / accuracy 69.212%; WTA: 42,197 rows,
LL 0.593586 / Brier 0.204403 / accuracy 67.648%. Every eligible selected row was
scored; all 42 feature columns reproduced exactly on every scored row. First/last
fold probabilities were bit-identical. Both normal saved schema-5 predictors passed
435-pair API checks (max error 1.11e-16), plus validated real producer receipts;
WTA receipts exercise both branches. No model/evaluator/config/input changes or adoption.

The report retains unknown historical availability, missing event-block identities
(196 ATP / 411 WTA) and the ATP enriched-count slice-label limitation. WTA strong
favourites are not globally overconfident; data yield remains unverified. Phase 4
has a concrete source-adjudication plan and an eight-setting uncertainty screen,
with independent staging/design work and sequential numerical decisions.
See `tasks/research/2026-09-06-phase3-review.md`, its result/CSV files, and
`2026-09-06-phase4-preregistration.md`. All original/snapshot/raw/output data remain
preserved. No source tests changed; real fit/replay checks passed. Local research
record and docs-only original-checkout handoff use separate commits; no push/deploy.


## 2026-09-06 — Phase 4 candidate preparation

User check-in: “Keep going for round 4” authorizes the saved Phase 4 plan. Preserve
the coordinator/Phase 3 reference and work in a separate candidate checkout. Staged
source feasibility happens before the numerical round; no input refresh during fitting.

- [ ] Create and verify an isolated candidate checkout from `c5cd366`, with distinct
      input files and the same frozen runtime; record contracts and measured clocks.
- [ ] Re-adjudicate the 2024 WTA 903/905 result samples and the remaining named events;
      classify evidence, outcomes, identities and any actual population defect.
- [ ] Run the bounded 2025 serving-stat source pilot and older-history feasibility;
      freeze one justified data candidate or document why none is admissible.
- [ ] Specify and implement the small uncertainty state, query-time mirror and tests;
      retain the existing evaluator and inference artifact guards.
- [ ] If no correctness blocker remains, run the eight registered tune-only settings
      sequentially; preserve every result and select at most one Phase 5 candidate.
- [ ] Verify preservation, tests and Git; commit exact results, limitations and the
      next-session handoff. No adoption, prospective activation or deployment this phase.

### Review

Pending. If the result audit proves a population defect, stop candidate scoring and
record the required maintenance and new-reference design before continuing.

### Uncertainty prototype design, before implementation or screening

Use a four-dimensional Gaussian per player: global logit strength plus Hard/Clay/Grass
deviations. Initial mean zero; covariance `sigma0^2 * diag(1,.25,.25,.25)`. Before a
query/update, add `q * elapsed_days * diag(1,.25,.25,.25)` to a copied covariance; no
mean drift. Surface design vector selects global plus that surface. Marginal match
probability integrates the logistic likelihood over the Gaussian strength difference
using fixed 20-node Gauss-Hermite quadrature. Updates moment-match that same scalar
likelihood, then project its moments back into each player's mean/covariance. Discard
posterior cross-player covariance explicitly; retain within-player covariance.

Likelihood power equals the existing tier weight, with WTA's adopted 0.72 retirement
multiplier and existing walkover-admission policy; no extra margin-of-victory weighting.
Record predictions before updates in the existing retrospective row order. Queries
cannot read before the saved cutoff and never mutate state. Main and enriched WTA
walks remain separate, selected by baseline-owned threshold-32 counts. The only proposed
combiner addition is `logit_p_dynamic`; disabled mode bypasses it exactly.

Implement this as a research-only ratings module with an explicit JSON state roundtrip,
without production imports or changing the schema-5 loader. Tests precede any real
screening. The eight sigma/q combinations and all numerical stop conditions remain as
registered; no validation scoring until a candidate is selected and Phase 5 begins.

Numerical design correction before screening: a 20-node Hermite grid has 0.03031
absolute probability error at contrast mean -2 / variance 100 against independent
adaptive integration. Replace it with 64 nodes for variance <=4 and adaptive
normal-coordinate integration above 4 (absolute/relative tolerance 1e-11, integration
bounds +/-12 SD, fail if numerical evidence is unresolved). This is an integration
accuracy repair, selected without outcome scores; the eight parameter settings and
single feature representation remain unchanged. Add independent probability and
posterior-moment comparisons across both integration paths before real replay.

A1 has established a missing-result population defect in 2024 Slams. Per the explicit
preregistration stop condition, B2 candidate scoring and A3 candidate freezing are
on hold. Complete source adjudication, source feasibility, research-only state tests
and a maintenance/new-reference handoff. Do not expand Phase 4 into an unregistered
population migration or compare a new model against incomplete history.

Real-history check found one additional correctness blocker: the normalized 1980-04-30
record at event 1980-1040 has Marcie Louie as both winner and loser. The prototype
correctly rejects this; preserve the failed full-history attempt and the raw record.
Do not skip it inside a scored walk or invent an opponent. For runtime and serialization
QA only, register a separate contiguous 1991-2019 replay initialized cold at 1991;
this is NOT certification of the full-history candidate and produces no loss comparison.
Add a self-match rejection test. Full warm-up replay remains a maintenance prerequisite.


### Phase 4 review and final disposition

- [x] Isolated `codex/model-phase4` from coordinator `c5cd366`; 18,791 distinct data
      files verified. Frozen coordinator and original inputs/outputs are unchanged.
- [x] Re-adjudicated cached 2024/2025 source evidence and corrected cache-year/alias
      errors. Corroborated 491 absent completed results in five 2024 events.
- [x] Completed fixed 2025 stats and bounded 2015 history pilots; no usable data
      candidate. Source responses, failures, row dispositions and hashes are preserved.
- [x] Implemented research-only uncertainty state, exact disabled path, saved query
      mirror and 25 new tests. 108 targeted tests and lint passed.
- [x] Completed separately registered 1991-2019 replay/serialization QA and a five-bag
      incumbent 2010 refit with bit-identical probabilities; measured runtime saved.
- [ ] Full-history replay remains blocked by the raw 1980 same-player record.
- [ ] Eight-setting tune screen and candidate selection deferred by the preregistered
      missing-population stop condition; zero candidate scoring trials were run.
- [x] Preserved all original/coordinator data, 25,826 snapshot files and 56 Phase 3
      run artifacts; only two disposable candidate normalized caches changed.
- [x] Wrote the maintenance implementation sequence and exact resume handoff in
      `tasks/research/2026-09-06-phase4-maintenance-plan.md`, plus Phase 4 review,
      result JSON and four row-level CSVs. No model adoption or deployment.

Next is population/timing maintenance and a new reference, then finishing Phase 4
screening. Phase 5 evaluation, future confirmation and integration remain later work.


## 2026-09-06 — Population maintenance and Phase 4 continuation

User check-in: “Keep going” authorizes the saved maintenance sequence following Phase 4.
Preserve the coordinator and Phase 4 commits/inputs; implement in a new maintenance
checkout. No production deployment, purchase or prospective activation is included.

- [ ] Register an isolated maintenance checkout from `51c9eb1`, distinct inputs and
      immutable source/runtime/cutoff records; preserve all earlier research runs.
- [ ] Implement the independently audited result ledger with strict identities, roles,
      outcomes and provenance, keeping optional statistics separate from result admission.
- [ ] Adjudicate the self-match and estimated-date evidence; record reviewed quarantines
      rather than guessing, and audit both tours for the same failure classes.
- [ ] Integrate reviewed results and completeness receipts, add typed integrity gates
      and meaningful regression tests, and establish the population-version boundary.
- [ ] Freeze repaired inputs; rebuild both incumbent baselines sequentially and verify
      saved predictor/parity contracts. Report changed membership separately from loss.
- [ ] Finish full-history dynamic-state parity and the registered eight-setting tune-only
      screen if the maintenance gates pass; preserve every outcome and select <=1 candidate.
- [ ] Reconcile Git, preservation and evidence; commit the implementation and exact
      next-session handoff, with a documentation-only update in the original checkout.

### Review

Pending. Model gains remain unestablished until the unchanged full arbiter gate is met.

### Maintenance implementation contract

Use a committed, hash-pinned review ledger in the package, separate from ignored raw
statistics. It enumerates the five reviewed 2024 WTA editions, every source record and
its disposition, and the exact 1980 quarantine. The full package fingerprint already
includes JSON; add it explicitly to the normalizer cache fingerprint. A result adapter
requires matching numeric record/header edition IDs, main singles, a coherent winner,
round and outcome. It never fabricates serving statistics or historical player profiles.
The existing scraper gets an optional result accumulator before its known-stat skip;
automatic admission outside the reviewed scope is not activated in this migration.

Use exact ESPN event IDs established by the already corroborated rows (Madrid 413,
Rome 414, Miami 713, Roland Garros 172, US Open 189; all 2024). The apparent Rome
Shnaider–Minnen score conflict is a real repeated pair: Rome May 7 (6-2 6-3), Parma
May 15 (6-4 6-3, ESPN 870). Date overlap alone mixed these. Retain both results.
The 22 remaining completed results have unique same-edition/opponent/round/score
evidence and explicit provider name/ID crosswalks; six retirements and one walkover
are recorded separately. No general name-order alias rule is added.

Validate expected exact result identities against the final frame independently of
source-survivor tags. Both full and quick export check this before writing anything,
then embed the receipt in meta. The typed output gate checks the pinned ledger identity,
expected key counts, missing/conflicting keys, self-pair count and checked population.
An absent receipt is a failure for population version 7. Synthetic fixtures gain the
new contract without changing their existing assertions.

Explicit estimated-start flags override previously cached played-date claims; preserve
event bounds even without a played day. Conflicting record/header editions provide no
timing evidence. Chronology policy advances to v2. The unknown 1980 opponent remains
unknown: quarantine only its exact source/event/date/round/match-number/pair/score key.

### Real-history adjudication correction before any scoring

The 528-row coverage check correctly stopped the first WTA load, but inspection showed
265 supposed missing results on the archive's uniform start-minus-one-day stamp, a date
basis explicitly allowed by chronology v1/v2. They were present, mostly with stats.
The Phase 4 calendar-window absence counts and the claimed Rome missing/conflicting
match therefore overstate restoration. Preserve the old audit as superseded evidence.
The receipt must recognize only the documented event-start anchor with exact event
bounds, original stamp, verified evidence and matching ESPN edition; ordinary out-of-span
played dates remain failures. Recount actual additions/removals from normalized history.

One apparent new Madrid result is an existing Garcia–Xin Yu Wang match under the
whitespace-split name. The repository falsifier was run on all 146,078 frozen enriched
WTA rows: no meetings between the two spellings, canonical spelling present, no stable-ID
contradiction. All 23 alias collision groups are exact same-edition results in 2024
(46 rows), with archive and stats copies. Evidence and row-level review are preserved in
`runs/maintenance/staging/xinyu-alias-review.json` and `xinyu-alias-collisions.csv`.
Add the exact `xin yu wang` -> `Xinyu Wang` alias within the unshipped version-7 boundary;
do not merge Xiyu Wang or add a general whitespace/name-order transformation.

The next preflight caught a second concrete join error: Swiatek–Cirstea had identical
6-1 6-1 scores and R32 labels in Doha and Madrid 2024. The broad season/pair/round/games
key collapsed them and donated Madrid timing to Doha, which the chronology check blocked.
Partition only reviewed donor groups by corroborated ESPN/native edition and bounds
before outcome/timing donation. Preserve both results; unreviewed broad-key groups remain
outside this ledger's completeness claim. Add a regression for this exact rematch.
Population attempts 001–003 remain preserved; the next attempt uses a canonical-name
comparison on both sides so renamed identities are not counted as additions/removals.

### M0–M2 review — verified population repair

- [x] Isolated maintenance checkout and 18,791 distinct input files registered.
- [x] Added the hash-pinned, independently adjudicated 528-result WTA ledger and exact
      1980 self-match quarantine, with scoped alias and event-bound dedup repairs.
- [x] Added full/quick integrity receipts, typed output findings, cache checks, population
      version 7, chronology v2 and saved-artifact ledger binding.
- [x] Full suite: 1,319 passed; focused rematch/source suite: 70 passed. Lint fixes after
      these runs only change import order and statement line breaks.
- [x] `population-004` passes for ATP and both WTA state populations: all 528 reviewed
      results, no invalid self-pairs, no chronology inversions. ATP unchanged; WTA gains
      255 real results and removes 23 duplicates plus one self-match (net +231).
- [x] Existing paired ordering dates remain unchanged; availability metadata changes on
      286 WTA main and 8,161 enriched rows. No model/evaluator settings were changed.
- [ ] Complete preservation check, commit repair, freeze/rebuild the new reference,
      then finish the registered uncertainty screen and conditional full arbiter.

See `tasks/research/2026-09-06-maintenance-review.md` for corrected evidence, failed
attempts and the exact commands/drivers. Phase 4's absence counts are superseded.

Preservation passed at 2026-09-07 02:53 UTC: original, coordinator and Phase 4 data
unchanged; all 25,826 snapshot files and 56 Phase 3 run files verified; five distinct
inodes per original input. Maintenance raw bytes are unchanged. Only four disposable
normalized caches differ. Receipt: `runs/maintenance/preservation.json`.
- [x] M3 now passes: maintenance freeze `1f531e2bf3ebb5e771a798e3eee3376a09794e94f721cd04f6230076a612c7ac`,
  46,195 ATP and 42,422 WTA scored rows, no unexplained omissions. Both normal final
  predictors pass strict reload, exact 42-column feature parity, first/last-fold
  reproduction and 435-pair exchange (maximum error 1.11e-16). Existing references
  remain unchanged. WTA final driver completed in 50.18 seconds; ATP in 71.56 seconds.

## 2026-09-06 — Finish the registered uncertainty screen

User check-in: “Keep going then” continues M4 and its conditional Phase 5 arbiter.
Isolated checkout `worktrees/dynamic-screen`, branch `codex/model-dynamic-screen`,
from tested repair `1fbe42a`. Preserve the maintenance reference and its input copies.

- [ ] Clone and hash-check distinct maintenance inputs; record source/reference manifests.
- [ ] Install/test the prepared 43-column research adapter and strict schema, with no
      production/evaluator changes. Disabled routes delegate to the incumbent exactly.
- [ ] Commit the tested representation and a new candidate freeze. Recheck full warm-up,
      three historical cutoff serialization mirrors, threshold-32 attachment and disabled
      five-bag 2010/2018 probabilities against maintenance before candidate screening.
- [ ] Run the original eight WTA tune-only settings sequentially, five bags, 45-minute
      cap; preserve each attempt and select at most one by positive mean tune delta.
- [ ] If selected, run full 2010–2026 paired arbiter with unchanged inequalities and
      week/event diagnostics. Reproduce the selected tune probabilities exactly.
- [ ] Verify preservation, record every verdict, reconcile Git and write the precise
      next-session handoff in this checkout and documentation-only original checkout.

### Review

Pending. Future confirmation and production integration remain separate. No candidate
has been scored or selected. Prepared draft hashes and original grid are recorded in
`runs/maintenance/dynamic-preparation.json` before any candidate numerical trial.

- [x] Cloned and hash-verified 18,791 distinct inputs (5.84 seconds).
- [x] Added the isolated 43-column adapter, retaining every existing state/evaluator test.
      Focused suite: 31 passed; full suite: 1,325 passed in 140.56 seconds. Lint clean.
- [x] Recorded exact adapter policy, seeds, fitting/calibration populations, eight-setting
      order, selection rule and budget in `2026-09-06-dynamic-screen-registration.md`.
- [ ] Full repaired-prefix temporal probes are running in the maintenance reference;
      then freeze this committed candidate, run state parity, and start the tune screen.


### Final review — repaired reference and completed candidate gate

This append completes the previously pending M0–M4 and conditional Phase 5 items;
older progress entries remain as history.

- [x] M0–M2: repaired/reviewed population and source boundaries committed as `1fbe42a`.
      ATP remains 284,893 enriched rows; WTA main/enriched become 129,209/146,309.
      WTA adds 255 real results and removes 23 duplicate copies plus one exact self-match.
      All 528 independently reviewed results survive; self-pair/chronology gates pass.
- [x] M3: both repaired five-bag references and strict normal final artifacts pass.
      ATP scores 46,195 rows at LL 0.5739541815713326, bit-exact to Phase 3;
      WTA scores 42,422 at LL 0.5930618887966231. Maintenance review commit `975379b`
      includes full-prefix future-append and pending-prior tests with exact state parity.
- [x] M4 preparation: isolated 43-column adapter/code registration committed as `8c4792f`;
      1,325 full-suite tests and 31 focused state/adapter tests pass; lint clean.
      Frozen candidate contract is
      `20bdae999b8d235028af72a8160276b850211ecd38d4a9ec15a6948f84d93185`.
      Full dynamic histories and 240 serialized continuations pass; disabled five-bag
      2010/2018 predictions and all original columns reproduce the reference exactly.
- [x] M4 screen: all eight registered WTA settings complete in 426.88 seconds.
      Selected only by tune delta: sigma0=1, daily variance q=0.0001. Selection was
      saved at 2026-09-07 03:27:38 UTC before candidate validation, SHA-256
      `85ba263dbdf914cba8a824f4df9346cc4e1ec22925db9f4115fc7d3cf25158f4`.
- [x] Conditional Phase 5: selected full arbiter completes in 76.04 seconds and passes
      the unchanged gate. Tune dLL +0.000302865 ± 0.000104815 (26,794 pairs);
      validation +0.000239993 ± 0.000127945 (15,628 pairs). Selected tune predictions
      reproduce exactly. Validation week-bootstrap 95% interval crosses zero and
      accuracy falls 0.173 percentage points (27 fewer correct winner classifications).
- [x] Preservation: all protected data/source inventories, 25,826 snapshot files,
      56 Phase 3, 77 Phase 4 and 104 maintenance run files remain exact. Six distinct
      inodes per each original input. Four test-replaced disposable caches were preserved
      as evidence and restored; the final candidate inventory is exact. Scoring used
      separately hash-pinned population/features throughout. Final receipt and all 61
      candidate run-file hashes are in `2026-09-06-dynamic-result.json`.
- [x] Recorded all eight outcomes and the arbiter in the append-only ledger; documented
      selection, uncertainty, accuracy tradeoff, fixed-slice scope and exact next steps.
      Reconciled Git history before this handoff. No source edits followed passing tests.

**Decision:** retain the candidate as research evidence; **defer production adoption**.
The corrected 42-column research incumbent remains current. This is a small retrospective
probability-quality gain, not independently confirmed future performance. Production
has not been pushed, merged or deployed, and no prospective collector/automation is active.

Read `tasks/research/2026-09-06-dynamic-screen-review.md` for the exact resume sequence.
The next separately scoped implementation would prepare an offline WTA-specific shadow
artifact, declare per-tour schema/state contracts, implement every serving mirror and
strict loading check, and measure latency. Fresh-cohort design can proceed independently;
activation needs a verified saved candidate and separate authorization. Do not repeat or
expand the now-validation-exposed grid. Earlier optional-data pilots produced no admissible
candidate. No further input was needed to finish this round.

Current checkout: `.research/2026-09-06-model-foundation/worktrees/dynamic-screen`, branch
`codex/model-dynamic-screen`; code `8c4792fa8fd418d29a60ef58f8d8c994fc6a5f68`.
Corrected reference: `worktrees/maintenance`, branch `codex/model-population-repair`,
code `1fbe42a3e5c900b6b76594032e5f46b1054adbaa`, review `975379b`.
Maintenance contract: `1f531e2bf3ebb5e771a798e3eee3376a09794e94f721cd04f6230076a612c7ac`.
Private evidence: `runs/maintenance` and `runs/dynamic-continuation` under the research
root. Private driver hashes and package/input identities are recorded in the result JSONs.
The original checkout receives documentation only; reference checkouts remain preserved.


## 2026-09-07 — Offline uncertainty candidate and serving assessment

User check-in: “Keep going” authorizes the next implementation in the completed handoff.
Build in a fresh `codex/model-dynamic-shadow` checkout from `777a38e`; preserve all
references. The fixed selected parameters remain sigma0=1 and q=0.0001. This is
implementation/parity/complexity assessment, not a new tuning round or adoption.

- [ ] S0: register a new checkout, distinct input copy and hashes of protected references;
      record the schema/state interface and fixed acceptance checks before source edits.
- [ ] S1: add shared prediction schema/probability hooks whose ordinary defaults retain
      all 42 columns. Add an explicit WTA-only shadow predictor with both selected dynamic
      states, nondestructive dated queries and the registered 43-column orientation.
- [ ] S2: fit the fixed five-bag final shadow from main-only completed 1991+ rows and a
      365-day calibration holdout with the existing final seed. Reuse the registered
      training adapter. Keep adopted parameters untouched; shadow parameters live in config.
- [ ] S3: save/load a separate strict research format: a single atomic file with bounded
      JSON header plus exact pickle payload, runtime/configuration/population/selection
      binding before deserialization and concrete model/state checks afterward. Reuse
      existing secure filesystem primitives. Ordinary loaders must reject this format.
- [ ] S4: add tests for all prediction paths, wrong/missing/corrupt states, schema/runtime/
      provenance mismatches, pre-deserialization rejection and filesystem/crash behavior.
      Run focused and full suites plus lint. Existing assertions/evaluator remain frozen.
- [ ] S5: register final real-data acceptance after code commit; reproduce all frozen
      candidate OOS features/probabilities without reselection, fit/save/reload the WTA
      shadow, verify dated prefix/state parity and scalar/component/evidence/matrix paths.
      Recheck existing ATP/WTA 42-column artifacts and ATP exact probabilities. Measure
      build/save/load cost, artifact bytes and repeated scalar/30-player matrix latency.
- [ ] S6: draft a fresh-cohort confirmation protocol using the actual saved-artifact
      interface and existing collector constraints; keep activation pending. Reconcile
      Git, verify protected inputs/results, commit detailed review and mirror docs here.

Dependencies: S0 precedes edits; S1/S2 establish the constructor and schema for S3;
S4 precedes frozen S5 real fits. Cohort design is independent of fitting, while activation
requires a verified artifact. Work is sequential in this session; no agents. No new
source downloads/dependencies, parameter search, production merge/push or collector.

### Review

Pending. Implementation will retain the default production 42-column contract. The
research format is an explicit version boundary rather than prematurely advancing the
production format. The selected candidate has already seen historical validation;
reproduction cannot count as new performance evidence.

- [x] S0–S3 implementation prepared in the isolated shadow checkout: seven distinct
  input copies, explicit shared schema/probability hooks, fixed WTA final fitter and
  strict single-file research persistence. Interface recorded before source edits in
  `2026-09-07-shadow-interface.md`.
- [x] S4: 88 focused tests pass; full suite 1,352 passed in 125.68 seconds. The first
  new fixture omitted the required surface argument; corrected before any real fit.
  Existing tests/assertions remain byte-identical. Four disposable normalized caches
  from tests are preserved/restored before acceptance; source inputs stay frozen.
- [ ] Commit and freeze source, then run immutable real-data acceptance and temporal
  QA. No additional parameter search or prospective activation is included.


### S0–S6 final review — saved shadow accepted

This append completes the pending offline-serving items above; the historical entries
remain unchanged. The user's continued instruction was carried through final verification.

- [x] S0: isolated `codex/model-dynamic-shadow` from `777a38e`, seven distinct input
  copies and explicit pre-edit interface. Original and four reference checkouts preserved.
- [x] S1–S3: implemented shared default-preserving schema/probability dispatch, the fixed
  WTA shadow builder/final fitter, and strictly bound atomic research persistence.
  Source/tests committed as `250693c`; all source remained frozen during acceptance.
- [x] S4: 88 focused tests, 1,352 full tests in 125.68 seconds, full lint passed.
  All 76 preexisting test files and evaluator/program/workflow/web files remain exact.
- [x] S5: rebuilt the complete candidate features and reproduced all 42,422 OOS rows,
  all 43 columns and both raw/calibrated probabilities across all 17 folds bit-for-bit.
  Final fit uses 92,226 core / 2,446 calibration rows and five bags. The artifact saves
  and reloads strictly; 435 scalar/component/matrix pairs, exchange/permutation and
  evidence checks pass. Both ordinary tours reproduce the frozen serving controls exactly.
- [x] S5 temporal: three full historical prefixes preserve all 43 feature columns under
  future append and all 43 query columns under save/load. All 19 learned-state query
  features match their walk values exactly. Corrected missing indoor flags in the private
  QA context only; residual age/rank snapshot differences are explicitly reported.
  Current main and lower branch witnesses also pass. No historical QA forecast scores.
- [x] S5 costs: matrix30 medians 62.54 -> 69.31 ms (+10.8%); scalar 4.73 -> 4.82 ms.
  Model files 25.80 -> 29.12 MB. Complete feature building 35.31s, final fit 3.91s,
  save/load 0.71/0.58s; real acceptance 119.19s. Raw samples are retained.
- [x] S6: documented the future mixed-format runner, version migration and fixed
  30-day/200-pair pilot design, including why it cannot resolve this tiny gain reliably.
  No prospective registration, collector, automation, merge, push or deployment activated.
- [x] Preservation passes: seven distinct copies of 18,791 input files, all 25,826
  read-only snapshot files, 56 Phase 3 / 77 Phase 4 / 104 maintenance / 61 selected-model
  run files, all protected sources and the shadow's unchanged input copy. The result
  JSON hashes all 37 files in this phase's private run directory.

**Decision:** offline engineering acceptance passes; uncertainty adoption remains deferred.
The corrected 42-column research incumbent remains current. The small historical gain
and winner-accuracy tradeoff are unchanged; exact reproduction is not new validation.
See `2026-09-07-shadow-review.md`, `2026-09-07-shadow-result.json` and
`2026-09-07-shadow-confirmation-plan.md` for the complete handoff and next dependencies.

Checkout: `.research/2026-09-06-model-foundation/worktrees/dynamic-shadow`.
Implementation freeze: `c50b69e13921cc4f3bb59eb975aea27e9c4a732c9a4746ed69c2f4b14f196828`.
Artifact: `runs/dynamic-shadow/acceptance-001/candidate.shadow`; exact payload, source,
selection and input hashes plus explicit loading provenance are in the result JSON.
Private drivers and exclusive completed runs must be preserved; no reruns or retuning
are needed. Next is a separately scoped mixed-format prospective runner, then real
future collection. The original checkout receives documentation only.


## 2026-09-07 — Mixed-format prospective runner and frozen model migration

User check-in: “kEEP GOING” continues the completed shadow handoff. Work in a new
`codex/model-prospective-shadow` checkout from `64d62de`; no live collection starts.

- [ ] P0: preserve reference inputs/results, copy inputs independently, and record the
  versioned runner contract before implementation.
- [ ] P1: add a separate WTA-only mixed-format runner, pinned provenance and strict
  artifact copying, immutable bounded receipts, first-capture retries and timing checks.
- [ ] P2: accumulate result evidence, fail closed on conflicting outcomes, implement
  a 30-day capture horizon and seven-day settlement grace, and report paired metrics,
  exclusions, accuracy, staleness and week/event uncertainty without automatic adoption.
- [ ] P3: add real fitted-artifact integration and negative tests; preserve all existing
  tests and evaluator sources; run focused/full tests and lint, then commit/freeze code.
- [ ] P4: rebuild the same selected shadow on identical sealed inputs under the new
  source contract; prove exact forecasts against the protected old artifact. Exercise
  the complete mixed-format runner using explicitly synthetic QA observations.
- [ ] P5: inspect source readiness without collecting live observations; verify all
  protected files; record detailed evidence and remaining activation requirements,
  reconcile Git, commit research handoff and mirror only documents to this checkout.

Dependencies: P0 precedes implementation; P1/P2 precede P3; frozen P3 precedes P4.
Source inventory is independent of fitting. No agents, new dependencies, parameter
search, production merge/push or scheduled collector. The fixed incumbent is retained.

### Review

Pending. Engineering QA and exact migration do not create fresh performance evidence.

### P0–P3 implementation review

- [x] P0: isolated checkout and independent 18,791-file input copy registered. The
  new interface was written before source edits; all completed checkouts are preserved.
- [x] P1/P2: new `eval/prospective_shadow.py` supports strict ordinary/shadow roles,
  exact byte copies, explicit provenance/source configuration, serialized create-only
  evidence, post-inference freshness checks, accumulated/conflicted results, and a
  fixed 30+7-day endpoint with paired loss/Brier/accuracy and week/event uncertainty.
- [x] P3: 59 new tests; focused selection 145 passed in 6.82s. Full suite 1,411 passed
  in 146.83s; full lint passed. All 77 old test files and all old package sources remain
  byte-identical. Four disposable test caches were preserved privately then restored.

The old artifact control has been captured in its protected runtime: final fitted
outputs on all 129,209 selected rows, six dated 30-player matrices, all five booster
identities, calibrator and dynamic-state receipts. Next: commit/freeze this new source
before the fixed migration fit and explicitly synthetic end-to-end acceptance.

### P0–P5 final review — runner and migration accepted

This append closes the live implementation plan while preserving prior log entries.

- [x] P0/P1/P2: completed the separate WTA runner and fixed 30-day/200-pair/seven-day
  protocol, strict mixed-format registration, immutable capture, accumulated evidence,
  conflict exclusions and endpoint reporting. No existing package source was edited.
- [x] P3: implementation/tests committed at `89002bc`; 59 new tests, focused 145 passed,
  full 1,411 passed in 146.83s, full lint passed; all 77 preexisting test files exact.
- [x] P4: source/input freeze `969eb8eeb77d09f051ee52c415eb2d15e5ffa7d138e9b4149166e51eda3a355c`;
  one registered fixed migration fit. Complete main/selected 129,209-row feature frames,
  all five booster hashes, calibrator, both dynamic states, all 129,209 fitted outputs
  and six dated 30-player matrices match the protected old model exactly. Both artifact
  versions enforce their source boundaries. Build 35.96s; fit 3.92s; no reselection.
- [x] P4 QA: actual full-size models captured two invented matchups covering main/lower
  branches. Retry preserves the first receipt, separate result batches accumulate 1→2
  graded pairs, the simulated endpoint is stable and rejects late intake. All evidence
  is `synthetic-qa`; zero real forecasts, live registrations or fresh outcomes.
- [x] P5: read-only source review confirms current adapters do not certify the required
  actual start/finish evidence. Detailed D0–D5 source/activation handoff, review and JSON
  record are complete. All five reference checkouts, eight copies of each original
  input, 25,826 read-only snapshot files and 335 protected prior run files verified.
  Four disposable test cache outputs were retained before restoring sealed inputs.

**Decision:** engineering acceptance passes; corrected 42-column incumbent retained;
uncertainty adoption still deferred. More fitting is not fresh evidence. Next implement
and audit the live source adapter outside the frozen package, then activate a real
future interval only after timing/context/cadence are verified. No production merge,
push, deployment, scheduler or live collector was performed.

Latest checkout: `worktrees/prospective-shadow`, `codex/model-prospective-shadow`.
Artifact: `runs/prospective-shadow/migration-001/candidate.shadow`, SHA-256
`43dd88b1461913f11b90b6d2aa6aa82f7bbfe3ba7ad597d978c6a46b73d45fcc`.
The result JSON hashes all 42 phase run files and three private drivers. Read
`2026-09-07-prospective-shadow-review.md`, `...-result.json` and `...-next.md` on resume.
The original checkout receives only docs and append-only log additions.


## 2026-09-07 — Prospective source adapter and timing audit

User check-in: “kEEP GOING” authorizes the next source-readiness phase. Create a fresh
`codex/model-source-audit` checkout from `3cd780a`. Keep the model package and all
accepted artifacts unchanged; source tooling lives outside `src/tennis_model`.

- [ ] D0: append this scope, preserve prior run/source identities and create an exclusive
  source-audit directory. No model fit or new duplicate training-data copy is needed.
- [ ] D1: inspect primary documentation and a bounded sample of current ESPN/WTA raw
  responses. Record actual local request/receive times, raw bytes, hashes, cache/status
  headers and failures. Identify exactly which identity/context/timing fields are proved.
- [ ] D2: implement a versioned external acquisition/audit adapter with bounded secure
  receipts, explicit source status/identity handling and fail-closed batch conversion.
  Preserve ambiguous or unsupported timing; never relabel estimates as actual times.
- [ ] D2 tests: use retained provider fixtures plus negative/synthetic variations for
  transport failures, duplicate/replaced identities, timezone/status/round distinctions,
  exclusions, lifecycle comparison and frozen-runner integration. Keep old tests exact.
- [ ] D3: run the tested adapter against the bounded live sample and assess readiness.
  A source lifecycle audit may remain incomplete if real transitions have not elapsed;
  report it precisely. Do not activate a model pilot without verified timing and cadence.
- [ ] D4 handoff: reconcile Git, verify protected evidence/source files, commit the
  external tooling and detailed source-readiness report, and mirror documents only here.

Dependencies: initial source inspection informs mapping; tested acquisition precedes
acceptance; live activation requires complete source evidence and execution cadence.
No agents, paid sources, new dependencies, retuning, package changes, production push
or unattended scheduler. Existing model/runner tests are supplemented, not rewritten.

### Review

Pending. Live source audit receipts are factual acquisition evidence, not backfilled
forecasts or fresh model-performance results.


### D0–D4 final review — source adapter accepted, live readiness unmet

This append records completion without rewriting the earlier plan.

- [x] D0: new `codex/model-source-audit` checkout from `3cd780a`; bounded exclusive
  source-audit runs. No new training-data copy or model fit.
- [x] D1: six successful public HTTP reads with real timestamps/raw receipts, plus a
  retained local sandbox DNS failure. Primary timing documentation investigated.
- [x] D2: external adapter and failure/output-boundary fixes committed at `c9b5b17`;
  42 new tests, 187 focused tests passed in 7.45s, full source/research/test lint passed.
  All 78 preexisting tests and the entire model package remain unchanged.
- [x] D3 readiness assessment: tested real ESPN/WTA fetches succeeded. 119 completed
  main-draw matches corroborate the event mapping; zero have verified actual timing.
  Two provisional schedule drafts; four changed provider records across three matches;
  no full scheduled/live/terminal lifecycle. Live export correctly refuses activation.
- [x] D3 integration QA: unchanged full-size artifacts captured two diagnostic forecasts
  under an explicitly simulated QA registration clock; zero graded, two pending.
  These are `synthetic-qa`, not real forecasts, and must never be upgraded or scored live.
- [x] D4: preservation, detailed review/result hashes and next-session R0–R3 plan recorded.
  Seven existing/original data inventories, eight distinct copies of 18,791 inputs,
  25,826 snapshot files and all 377 prior run files verified. Research work is committed
  locally; only documents and append-only log entries are mirrored to the original tree.

**Decision:** adapter engineering is accepted; live source qualification and pilot
activation remain outstanding. The prior protocol may unnecessarily demand exact finish
stamps. Next specify and test typed time bounds that retain defensible pre-play proof,
then validate the producer before activating collection. Corrected incumbent retained;
no new model-performance evidence, retuning, production merge/push or scheduler.
Read `2026-09-07-source-audit-review.md`, `...-result.json` and `...-next.md` on resume.


## 2026-09-07 — Typed prospective time evidence

User check-in: “Can you keep going?” authorizes the source-audit handoff's next phase.
Keep all completed experiments immutable. This is evidence-engineering work, not a
new model fit or a parameter-search round.

- [ ] R0: inspect primary scheduling/timing rules, define sufficient lower/upper-bound
  evidence and counterexamples before source edits; record an explicit version contract.
- [ ] R1: create `codex/model-time-evidence` from the accepted source-audit checkout,
  preserve prior hashes, and validate the supported completion producer on retained raw
  observations. Only collect a new bounded observation if it resolves a concrete gap.
- [ ] R2: implement the feasible typed evidence path outside the frozen model package,
  with immutable source links, conservative interval arithmetic, conflict handling,
  fixed intake deadlines and explicit rejection of unsupported schedule/latency claims.
  Keep v1 receipts, model artifacts and historical scores unchanged.
- [ ] R2 QA: add meaningful negative and real-artifact integration tests; exercise the
  new version with explicitly synthetic timing evidence, and audit actual source
  coverage separately. No QA evidence can become a live experiment.
- [ ] R3 review: establish what is now usable and what live qualification still needs;
  verify protected evidence, reconcile Git, commit a detailed review and resumable
  implementation plan, and mirror only documents and append-only logs here.

Dependencies: R0 defines the contract before R2. Completion-bound implementation and
source qualification are independent, but live activation needs verified start evidence
and a registered execution cadence. No agents, dependencies, model fitting, migration,
production merge/push or unattended collector are part of this scope.

### Review

Pending. Exact finish times may be unnecessary; proof of pre-play capture is essential.


### R0–R3 review — bounds evaluator and completion producer accepted

- [x] R0: primary scheduling/commencement rules inspected; typed interval contract fixed
  before implementation. No schedule/API field was promoted to actual-start proof.
- [x] R1 completion evidence: preserved ESPN/WTA receipts supply 119 corroborated finish
  upper bounds and 246 provider identity rows, with the original 00:48:17.709639 UTC
  observation time. No new live scoreboard reads and zero verified start bounds.
- [x] R2: `prospective-bounds-v2` and external evidence module committed at `10c07ee`.
  Typed starts/completions, timing conflicts, earlier schedules, source replacements,
  terminal disagreement, partial updates and uncertain week grouping are implemented.
  V1/model package stays unchanged; external code hashes are pinned in registration.
- [x] R2 QA: 58 new tests; combined 231 passed in 9.92s; full source/research/test lint
  passed. All 82 existing tracked test/fixture files exact. Full-size acceptance took
  10.86s: main/lower branches, exact direct probabilities, first receipt preservation,
  missing-start exclusion, accumulated 1→2 graded QA pairs, stable endpoint/late refusal.
- [x] R3 closeout: all 415 prior run files, 25,826 read-only snapshot files, seven protected
  data inventories and eight copies of 18,791 original input files verified. Detailed
  review/result/next-source plan recorded. No model fit, migration or new training copy.
- [ ] Live qualification and activation remain outstanding: no start-evidence producer
  or acquisition cadence is qualified. Live registration deliberately fails before files.

**Decision:** the completion-time obstacle is resolved in a separately versioned evaluator;
start evidence still requires a concrete validated source. Do not build another generic
framework or refit the unchanged model. Next follow `2026-09-07-time-evidence-next.md`
for bounded source/access qualification. Synthetic QA is not performance evidence and
cannot become a live pilot. Corrected incumbent retained; no merge/push/deployment.


## 2026-09-07 — Match-start source qualification

User check-in: “Keep going” authorizes the time-evidence handoff's bounded source phase.

- [ ] S0: inspect concrete first-party WTA/US Open timing endpoints or official order
  evidence, preserving a small sample and distinguishing scheduled from actual times.
  Consult a licensed timeline's primary contract only if public evidence is insufficient.
- [ ] S1 conditional: implement a source producer only if its field semantics and timing
  bounds are supported; pin its source/qualification evidence and extend relevant tests.
  Otherwise document the exact source/access gap, without adding another framework.
- [ ] S2: verify model/evaluator/prior-run preservation, reconcile Git, and commit a
  source verdict plus the smallest remaining activation plan. Mirror documents only.

Use an isolated `codex/model-start-source` checkout from `129f811` if research files
are needed. No model fit, new training-data copy, generic evaluator, paid account/trial,
new dependency, unattended collector, production merge/push or subagents. Live activation
still requires qualified start evidence and an actual registered acquisition cadence.

### Review

Pending. Real source qualification is the task; synthetic timestamps cannot satisfy it.


### S0–S2 review — public source sample complete; live qualification unmet

- [x] S0: 18 preserved HTTP reads; US Open point history found, but one of two records
  has 114/118 starts after their ends. Both WTA point samples return 404 and event
  samples are empty. Primary licensed-timeline documentation inspected; no live starts qualified.
- [x] S1 conditional resolved: source semantics/clock accuracy and lifecycle qualification
  are insufficient. No producer or generic framework added; exact source gap recorded.
- [x] S2: all 443 prior run files, 91 frozen package files, both models and 354 tracked
  files under program/web/workflow trees verified; eight completed checkouts remain clean.
  Source review, raw-response manifest and specific next-step handoff recorded.
- [x] User access answer recorded: no provider subscription; ongoing Sportradar access
  is commercial, with a documented limited free trial. No signup, trial, purchase or contact.
- [ ] Follow-up: qualify one concrete published not-before order, then conditionally
  implement its justified evidence producer. Live source qualification/cadence remain unmet.

**Decision:** completed bounded source research, no model/evaluator change or fresh
performance evidence. The free-source search is not exhaustive; official-order evidence
is the next untested route. Read `2026-09-07-start-source-review.md` and
`2026-09-07-start-source-next.md`; do not repeat these point-feed reads or fit the same
model again. Prior tests were not rerun for a documentation-only phase. No new training
copy, collector, merge, push or deployment.


## 2026-09-07 — Free alternatives and public scraping

User check-in: “Can we check for a free alternative or scraping?” authorizes this
bounded investigation and a source-specific scraper if the actual evidence supports it.

- [ ] F0: inspect one official published not-before order and its public structured feed,
  preserving at most six initial HTTP responses and checking identity, timezone and revision
  semantics. Reuse the prior point audit; do not repeat its 18 calls.
- [ ] F1: compare a small set of free alternatives using primary documentation and actual
  samples where accessible. Distinguish free historical data, free current feeds, paid
  add-ons and missing actual-start semantics; no account, subscription or bypass.
- [ ] F2 conditional: if justified, implement and test only a concrete useful source scraper
  outside the frozen model package. Preserve the distinction between schedule observations
  and supported actual-start evidence. Otherwise record the exact qualification gap.
- [ ] F3: verify preserved runs/models/code, record the source comparison and detailed
  continuation plan, reconcile Git and commit. Mirror documents and append-only logs here.

Use `codex/model-free-source` from `2e50cb5`; no training copy, refit, generic timing
framework, paid/trial signup, provider communication, unattended collector, subagents,
production merge/push or deployment is included.

### Review

Pending. Source observations and scraping feasibility are the deliverables; no synthetic
or assumed start time may become observed evidence.


### F0–F3 review — free scraping demonstrated; collection integration remains

- [x] F0: six public HTTP responses retained; two official daily schedules and PDFs.
  Four PDF pages visually checked. Six WTA singles rows extracted from 132 total rows;
  one explicit not-before and five session starts. Catalogue day-17 epoch/date mismatch recorded.
- [x] F1: current primary free-tier documentation compared. Live Tennis API offers a free
  scoreboard tier, not free event/history access; BSD tennis is a $5/month add-on.
  Existing WTA/ESPN adapters should be reused. No account or paid subscription created.
- [x] F2 sample: private receipt-backed extractor produced six schedule observations,
  including two acquired before their published times; zero forecasts or actual-start claims.
  Production/evaluator integration was not justified by this bounded observation alone.
- [x] F3: all 500 prior run files, 91 frozen package files, both models and 354 tracked
  files under program/web/workflow trees verified; nine completed research checkouts clean.
  Comparison, raw manifest and detailed source-specific implementation handoff recorded.
- [ ] Follow-up: implement immutable schedule/revision collection, then qualify its
  timing contract before live evaluation. No collector or live pilot is active.

**Decision:** a concrete no-cost collection route exists; the public order inspection is
complete. Read `2026-09-07-free-source-review.md` and `2026-09-07-free-source-next.md`.
Do not repeat these six reads, add a generic timing framework or refit the unchanged model.
Private extraction assertions passed; no implementation tests needed rerunning because
program/evaluator/test files are unchanged. No training copy, account, purchase, provider
contact, model adoption, merge/push or deployment.


## 2026-09-07 — Official schedule collector (authorized continuation)

User check-in: “Build on official feeds and keep going” authorizes implementation of
the accepted free-source handoff in isolated `codex/model-official-schedule` from `64e7022`.

- [ ] U0: freeze the US Open observation, receipt and revision contract.
- [ ] U1: implement external immutable catalogue/day collection, exact retained fixtures,
  coverage exclusions and cumulative revision reporting; test malformed and failed updates.
- [ ] U2: replay both retained orders; if tests pass, make at most two new public reads
  (catalogue plus released day 17) to check a genuine revision with the collector.
- [ ] U3: verify prior runs and frozen code/models, record acceptance and remaining timing
  qualification work, commit research and mirror documents/logs to the original checkout.

No model fit, training copy, dependencies, account, unattended collection, live pilot,
production merge/push/deploy or general evaluator change. Schedule observations stay
outside qualified actual-start intake. No additional check-in is needed for this scope.

### Review

Pending implementation, real replay, bounded acquisition and preservation checks.


### U0–U3 review — official collector implemented and real acquisition passed

- [x] U0: source-specific acquisition, normalization and immutable revision contract frozen.
- [x] U1: external US Open collector plus 46 new tests; 146 focused tests passed in 5.19s.
  Lint, retained imports, history CLI, failure and revision checks passed.
- [x] U2: exactly two new public reads succeeded at 2026-09-08 03:25 UTC; current daily
  bytes match the retained order. Six WTA matches have eight versions, zero actual revisions.
- [x] U3: all 526 prior run files, 91 frozen package files, both models and 354 existing
  program/web/workflow files preserved; ten completed prior checkouts clean. This phase
  adds 27 files for a next protected inventory of 553. Review/result/handoff recorded.
- [ ] Remaining: future explicit not-before evidence, actual subsequent lifecycle versions
  and a justified timing premise before a qualified producer or primary live evaluation.

**Decision:** manual schedule collection is implemented at `cda5393`; evidence is schedule-only.
No unattended cadence, forecast, model fit, new training copy, account, purchase, provider
contact, model/evaluator change, production merge/push or deployment. Read
`2026-09-07-official-schedule-review.md` and `2026-09-07-official-schedule-next.md`.


## 2026-09-08 — Official feed lifecycle and identity continuation

User check-in: “Keep going” authorizes the next bounded phase from accepted `70f5976`
in isolated `codex/model-official-link`; no extra implementation check-in is needed.

- [ ] L0: inspect the actual current official catalogue/order once (at most two reads),
  compare all prior versions, and record whether a future explicit not-before row exists.
- [ ] L1: verify the official timing rule and its limits using primary material; while
  event progression is pending, inspect the official draw index and selected WTA draw
  (at most two more reads) to establish a broad identity bridge to existing WTA/ESPN data.
- [ ] L2 conditional: if the draw evidence supports a unique mapping, implement and test
  a source-specific identity audit outside frozen packages; preserve exclusions and
  contradictions. Never upgrade schedule observations or old source timestamps.
- [ ] L3: verify frozen models/code and all 553 prior run files, record exact findings
  and next real-time dependency, reconcile Git, commit research and mirror docs/logs only.

Use existing collector; do not rebuild it. No new fitting, training-data copy, dependency,
account, subscription/trial, provider contact, scheduled automation, live evaluation or
production merge/push/deploy. Match identity work can advance while waiting for play;
that dependency statement does not authorize subagents.

### Review

Pending source observations, supported integration, tests and preservation checks.


### L0–L3 review — official identities corroborated; real event progression pending

- [x] L0: current catalogue/order acquired once; all ten saved versions compared.
  No revisions; later days 18–22 remain unpublished; current rows use session starts.
- [x] L1: primary timing rule checked; it does not verify an API actual-start clock.
  Official draw index and WS draw acquired; four total HTTP reads, all successful.
- [x] L2: external identity audit implemented at `aab6ed0`; 119 common completed results,
  100 strict match links, 23 player-number-disagreement exclusions, ten associated versions.
  29 new tests; 175 focused tests passed in 5.32s, lint and actual archive CLI passed.
- [x] L3: 553 prior run files, 91 frozen package files, both models and 360 existing
  program/web/workflow files exact; eleven prior checkouts clean. Added 19 run files
  for 572 next round. Detailed review/result/continuation handoff recorded.
- [ ] Remaining: later real lifecycle evidence, qualified timing premise and broader
  official tournament coverage. Only seven pending US Open WTA slots remain.

**Decision:** the source identity dependency advanced without changing frozen models,
evaluators, schedule collector or identity tables. Annotations are retrospective; no
forecast, fresh model-performance claim, fit, training copy, account, provider contact,
automation, live pilot or production merge/push/deploy. Read the official-link review
and next-session handoff; avoid another immediate duplicate overnight capture.


## 2026-09-08 — WTA coverage and next official schedule source

User check-in: “Keep going” authorizes this bounded continuation from accepted `e10757f`
in isolated `codex/model-wta-coverage`, with no additional implementation check-in.

- [ ] C0: inspect the official WTA calendar for the next events and compute transparent
  possible match coverage in the fixed 30-day window, separating full/partial events.
- [ ] C1: inspect the next official order source and its public transport/edition metadata;
  preserve a bounded sample (initial budget eight HTTP reads, no retries), including
  unpublished/empty responses. Reuse the retained WTA scripts and source helpers.
- [ ] C2 conditional: implement a source-specific coverage/schedule adapter only where
  actual samples justify its fields; test identity, timezone/edition, revision and
  failed/unpublished states. Leave unsupported timing semantics explicit.
- [ ] C3: verify all 572 prior run files and frozen models/code, record acceptance and
  exact next-source/publication dependencies, commit research and mirror docs/logs only.

No repeated US Open overnight acquisition, model fit, training copy, dependency install,
account/trial/purchase, provider contact, subagents, scheduled automation, live evaluation,
production merge/push or deployment. Calendar capacity is not a forecast of eligible pairs.

### Review

Pending real source research, justified implementation and preservation checks.


### C0–C3 review — WTA orders implemented; live evidence still pending

- [x] C0: official 31-edition calendar inspected; September 8–October 8 exclusive window
  has 116 fully contained future match slots plus a 95-match whole Beijing draw ceiling.
  Ongoing US Open remaining capacity is unknown from calendar; no eligible-pair forecast.
- [x] C1: eight retained HTTP responses succeeded; exact calendar/script and three
  page/API witnesses preserved. Future Guadalajara is unpublished; historical start
  labels are missing. Current WTA order supplies one corroborated first-court clock.
- [x] C2: external order observer and calendar planner at `b6df856`; 62 new tests,
  237 focused passed in 8.63s, lint and five real offline CLI operations passed.
  Three intakes: 155 occurrences / 151 unique main-singles IDs, zero temporal revisions,
  one unpublished gap. Contradictory identity/round evidence persists across versions.
- [x] C3: 572 prior run files, 91 frozen package files, both models and 365 prior
  program/web/workflow files exact; twelve prior checkouts clean. Added 34 run files
  for a next protection inventory of 606. Detailed review/result/handoff recorded.
- [ ] Remaining: actual publication/progression, qualified timing premise and sufficient
  prospective paired coverage before any live pilot. Calendar ceilings are not usable pairs.

**Decision:** accept bounded source/coverage engineering. Candidate unchanged/deferred;
no start qualification, new forecast, model-performance claim, fit, training copy, account,
provider contact, automation, live evaluation or production merge/push/deploy. Continue
from the WTA coverage handoff when source change or independent timing work is justified.


## 2026-09-08 — WTA lifecycle and timing witnesses

User check-in: “Keep going” authorizes this continuation from accepted `781d37b` in
isolated `codex/model-wta-lifecycle`; no repeated implementation approval is needed.

- [ ] T0: reconcile the handoff and verify the 606 preserved run files, frozen models/
  package and accepted code before deriving further evidence.
- [ ] T1: after the seven-hour gap, acquire one current WTA US Open page/API pair with
  the accepted collector; compare every prior same-source observation for revisions.
- [ ] T2: test official WTA match-event/point coverage on two already-observed completed
  Guadalajara 2025 singles. Initial retained HTTP budget is six reads total (two for
  current orders, four across those two matches), no retries or endpoint guessing.
  Inspect retained primary scripts and authoritative field semantics where available.
- [ ] T3 conditional: implement only the source interpretation supported by real new
  evidence, with contradiction/identity/timing tests. No field becomes actual-start
  evidence without satisfying the established independent timing contract.
- [ ] T4: run appropriate tests/replays, verify preservation, record exact findings and
  next dependencies, commit isolated research and mirror documents/logs only.

No new model fitting, training copies, dependency installation, account/purchase/trial,
provider contact, subagents, unattended automation, live evaluation or production deploy.
The current date/time is 2026-09-08 around 13:30 UTC; next scheduled US Open play is later.

### Review

Pending bounded acquisitions, evidence-supported interpretation and acceptance checks.


### T0–T4 review — reported WTA event timelines audited; physical qualification pending

- [x] T0: verified all 606 protected prior run files, 91 frozen package files, both
  model payloads and 377 prior program/web/workflow files; accepted checkouts preserved.
- [x] T1: current WTA US Open order/API captured at 13:32:46 UTC after the seven-hour
  gap; 124 main singles / 248 versions over two collections, zero revisions or gaps.
- [x] T2: six retained reads total, four 200s and two empty point-by-point 404s. WTA's
  Guadalajara final/semifinal event feeds contain 185/220 records and reported initial
  OnCourt/PlayersArrived/Warmup/InProgress transitions. No physical error bound established.
- [x] T3: external read-only event auditor at `f355253`; 59 new tests passed, 296 focused
  tests passed in 11.34s, lint and three real offline CLI replays passed. Full timelines
  have 255 scoring records and matching final games; no terminal F event was fabricated.
- [x] T4: thirteen prior checkouts clean; preservation rechecked; detailed review,
  acceptance manifest and exact next-session handoff recorded. 29 new run files produce
  a next protection count of 635. Large external inventories were not rehashed here.
- [ ] Remaining: independently justified physical timing/uncertainty, real live event
  versions, and sufficient new prospective pairs before live evaluation.

**Decision:** accept the reported-event source audit. Main API timestamp is 21–24 minutes
before reported InProgress in these samples; coarse LIVE includes warm-up. Internal clock
arithmetic alone does not qualify actual starts. Candidate unchanged/deferred, no new
forecast/fit/score, account, provider contact, automation, live pilot or production change.


## 2026-09-08 — official timing contract and qualification feasibility

User check-in: “Keep going” authorizes this bounded continuation from accepted `27cc95a`
in isolated `codex/model-timing-contract`, without another implementation check-in.

- [ ] Q0: verify the 635 retained run files, frozen models/package and accepted code.
- [ ] Q1: inspect current primary officiating/scoring-device documentation and WTA rules
  for the physical start trigger, timestamp provenance, clock synchronization/corrections
  and any defensible error bound. Initial budget four retained primary-document reads;
  no repeated match feeds or broad source shopping. Preserve exact relevant pages.
- [ ] Q2: map the documented claims to the actual Guadalajara fields; explicitly separate
  independent source evidence, inference and missing guarantees. Specify a concrete
  calibration/collection protocol and identify what can proceed now versus after play.
- [ ] Q3 conditional: implement a qualified producer only if the full existing contract
  is evidenced. Otherwise finish an explicit go/no-go decision and actionable handoff;
  do not add another generic auditor or weaken the primary gate to create progress.
- [ ] Q4: verify preservation, check any justified implementation, commit the research
  findings and mirror documents/append-only logs only into the original checkout.

No new fit, training copies, dependency install, account/trial/purchase, provider contact,
subagents, recurring automation, live pilot or production merge/push/deployment. Existing
schedule/event audits remain reusable. Clock consistency alone cannot establish accuracy.

### Review

Pending bounded primary-source investigation and qualification decision.


### Q0–Q4 review — primary documentation checked; independent witness still required

- [x] Q0: all 635 protected run files, 91 frozen package files, both models and 384
  inherited program/web/workflow files exact; fourteen prior accepted checkouts clean.
- [x] Q1: four retained primary-document reads succeeded; nine complete PDF pages were
  rendered/visually inspected. Physical first-serve semantics are defined, but no public
  WTA field-to-clock mapping or defensible physical timing error bound was established.
- [x] Q2: documented evidence/inference/missing guarantees, actual Guadalajara field
  mapping and a precise independent-witness protocol with sequential/parallel dependencies.
- [x] Q3: conditional implementation evaluated: no-go until qualifying evidence exists.
  No new producer, generic audit layer, program/test change or weakened eligibility rule.
- [x] Q4: two existing event reports reverified; exact result/review/handoff recorded.
  Prior 296-test pass is historical, not rerun. 29 new files bring protection to 664.
  Full large external inventories were last checked at 01:58:44 UTC, not rehashed here.
- [ ] Remaining: independently timed physical witness, real live event versions, then
  evidence-supported adapter/revision implementation and a sufficiently covered future run.

**Decision:** accept the bounded document/evidence review. Candidate unchanged/deferred;
zero qualified starts or new model-performance claims. More waiting helps only through
new observations and prospective pairs. No fit, training copy, account, provider contact,
automation, live pilot or production change. Follow the timing-contract handoff; avoid
repeating document surveys or generating another generic auditor without new evidence.


## 2026-09-08 — return to historical predictive improvement

User direction: diagnose tuning-year incumbent errors, choose two or three new mechanisms,
run bounded historical experiments, and deliver a tried/improved/failed comparison table.
This planning response records that direction; no fit or experiment has started.
Read `tasks/research/2026-09-08-historical-error-round-plan.md` before implementation.

- [x] P0: reconcile the accepted reference, predictive experiment history, backlog and
  evaluation rules; record the user's priority correction in committed lessons.
- [x] P1: write an executable plan with reference paths, tune-only diagnostics, novelty
  checks, bounded variants, a locked finalist, unchanged arbiter and exact result table.
- [ ] H0: create the next isolated research checkout, verify preserved artifacts and
  reproduce the corrected incumbent from saved walk-forward predictions.
- [ ] H1: diagnose systematic tuning-year probability errors with predefined slices,
  outcome-independent orientation, sample counts and year stability.
- [ ] H2: select up to three defensible mechanisms; freeze at most two variants each,
  budget/order/selection rules and serving-parity requirements before candidate validation.
- [ ] H3: run bounded tune-only experiments sequentially against the same incumbent;
  preserve all outcomes and select at most one overall finalist.
- [ ] H4: lock the finalist, run the full historical arbiter, report paired metrics,
  year consistency and uncertainty; retain incumbent unless replacement is justified.
- [ ] H5: produce the comparison table/CSV, update logs and verify preservation; commit
  isolated research and mirror documents only. Live confirmation remains separate.

### Planning review

The direction is adopted as the next research priority. Use historical walk-forward
predictions, not all-history fitted-model predictions. 2020+ has prior research exposure
and remains validation, not an untouched holdout. The plan caps model search, preserves
the formal gate and requires honest no-improvement outcomes. No new candidate result,
performance claim, network acquisition, dependency change or production change occurred.


## 2026-09-08 — historical error round execution

User check-in: “Okay get started” authorizes H0–H5 of the recorded plan. Started at
2026-09-08 14:50:33 UTC; three-hour cap, 45-minute diagnosis/selection checkpoint.
Checkout `codex/model-historical-errors` from `0214834`. No agents, downloads,
installs, production changes or new live-data work in this round.

- [ ] H0 verify reference and preservation.
- [ ] H1 tune-only systematic error diagnosis.
- [ ] H2 register a distinct fixed shortlist, maximum three mechanisms/two variants.
- [ ] H3 execute tune experiments and lock at most one finalist.
- [ ] H4 conditional complete arbiter; no new validation view before selection.
- [ ] H5 comparison table/CSV, tests/preservation, commits and document mirror.

### Review

Pending actual diagnostics and experiments.


### H0–H5 review — three predictive trials complete; incumbent retained

- [x] H0: verified 664 prior run files and both frozen models; fifteen accepted
  checkouts clean. All 26,794 WTA tuning predictions reproduced bit-for-bit.
- [x] H1: fixed tune-only error tables plus a registered first-appearance refinement.
  First recorded appearances show underconfidence; the aggregate is already calibrated.
- [x] H2: two distinct mechanisms, three exact variants registered before fitting.
  No closed sweep reopened; no new candidate validation viewed.
- [x] H3: completed all three five-bag tuning trials. Absence neutralization ΔLL
  -0.000061430; cap40 +0.000084255; cap80 -0.000025093. Exact uncertainty/year tables saved.
- [x] H4: conditional advancement decided: none qualifies. Cap 40 loses in 2015–2019;
  the other two lose overall. No 2020+ candidate evaluation or ATP trial was warranted.
- [x] H5: comparison/years/diagnostic CSVs, review, manifest and handoff recorded.
  60 focused tests pass, including 24 new; lint and 20 real parity/control checks pass.
  All prior artifacts preserved; 32 new run files bring protection to 696.

**Decision:** keep the corrected 42-column incumbent. Three actual predictive experiments
are complete, with no gain robust enough to advance. Preserve the old uncertainty shadow
as a separate deferred candidate. No final predictor fit, production change, live-data
read, download, installation or automation. Do not expand this grid or default back to
source infrastructure. Full large external inventories were not rehashed this round.


## 2026-09-08 — historical signal round

User check-in: “We can't try more things?” authorizes another bounded predictive round.
The previous three failures close their registered shortlist, not the research program.
Start 15:52:33 UTC; three-hour cap. New isolated branch from accepted `c658c71`.
No agents or external acquisition; original checkout receives documents only.

- [ ] S0: verify 696 retained files, sixteen accepted checkouts and the reference models.
- [ ] S1: predeclare and inspect tune-only residual associations for opponent-adjusted
  recent results, recent current-surface exposure, and ranking-points trajectory; audit
  novelty against rejected families before choosing at most three fixed candidates.
- [ ] S2: implement selected temporal states and saved-query mirrors with causal,
  serialization, orientation and real-prefix parity checks in the same source commit.
- [ ] S3: freeze code and trial registration; reproduce the incumbent; run up to three
  separate five-bag 2010–2019 trials. No combination sweep or adaptive variants.
- [ ] S4: select at most one finalist: positive pooled gain, at least six positive years,
  and positive gains in both tuning halves. Evaluate only that locked finalist on 2020+
  with the unchanged full arbiter; assess ATP separately if a WTA candidate survives.
- [ ] S5: report all trials, accuracy, yearly consistency and uncertainty; preserve
  incumbent unless justified, commit research and mirror the results and handoff.

### Review

Pending new diagnostics and experiments. Earlier 2020+ exposure remains validation,
not an untouched holdout. The earlier absence transform and 40/80-point caps stay closed.


### S0–S5 review — three further hypotheses, WTA surface candidate passes

- [x] S0: 696 earlier files, reference models and sixteen accepted checkouts verified.
- [x] S1: three preregistered temporal histories; tune residual evidence and fixed shortlist.
- [x] S2: external signal states, saved-query mirrors and orientation adapter committed
  with 17 new tests; no production package change.
- [x] S3: exact 26,794-row incumbent replay and three five-bag trials complete. Form
  +0.000230527 (5/10 positive years); surface +0.000697431 (8/10); rank +0.000392500 (8/10).
- [x] S4: surface locked before validation. WTA 2020+ +0.000532760 ± 0.000311990,
  5/7 positive years, formal gate passes. ATP tune −0.000047701, formal gate fails.
- [x] S5: complete metric/year/uncertainty tables, review, manifest and implementation
  handoff. 74 focused tests /1.14s, lint and six real-prefix saved queries pass.
  Thirty-seven new run files bring protection to 733; next accepted checkout count seventeen.

**Decision:** advance the fixed WTA surface candidate to saved-predictor serving assessment.
Incumbent artifact/defaults remain unchanged. Validation week95 spans zero, so report a
modest positive historical result. Ranking trend is an unvalidated eligible runner-up;
form fails year consistency. No new final predictor fit, source work, acquisition or deploy.
A completed shortlist is not an exhausted research program.

## 2026-09-11 — fixed WTA surface candidate on accepted production

Check-in: the user's “Keep going” continues the recorded surface-candidate handoff.
Proceed with the fixed candidate and its serving assessment. Production adoption is
a separate decision; this round will produce the concrete evidence for it.

- [ ] C0: isolate from accepted `origin/master` (`dda948c`), verify the 733 protected
  historical run files and 17 accepted research heads, and freeze copied population8
  source inputs, code, runtime, evaluator and acceptance rules before fitting.
- [ ] C1: rebuild identical WTA main/enriched inputs and test the unchanged 60-day
  `surface_recent_diff` alone. Five bags, threshold32, current tuned constants and
  calibration remain fixed. One candidate; no replacement hypothesis or parameter sweep.
  Tune 2010–2019 must improve pooled log loss, improve both five-year halves and win
  at least six years before any 2020+ scoring. Check the ordinary control against
  the accepted release's matching tuning rows. Retain match keys, fold outputs and hashes.
- [ ] C2: if C1 passes, run the fixed full arbiter and verify exact tuning replay.
  Report log loss, accuracy, Brier, annual consistency, paired SE and week/event
  uncertainty. The standing arbiter requires positive tuning delta and validation
  delta greater than minus its paired SE. Reused validation is not an untouched holdout.
- [ ] C3: if C2 passes, implement and fit one explicit offline saved WTA candidate
  with both temporal states, 43 ordered features and the normal final split/seed.
  Keep strict production artifact rejection; use a separate surface schema with
  pinned source/input provenance and bounded pre-deserialization validation.
- [ ] C4: prove historical query/state, selected-state, swap, scalar/components/evidence,
  matrix/permutation and save/load parity, including unseen players and inactivity.
  Preserve ordinary predictor behavior. Test artifact corruption, provenance and paths.
- [ ] C5: compare candidate/reference singles, 30-player matrices, artifact bytes and
  process memory using fixed representative populations and repeated measurements.
  Serving acceptance requires median latency, artifact size and peak process memory
  each at most 2x the paired reference; report p95 and absolute values as well.
- [ ] C6: run applicable full checks, reverify preserved evidence and source history,
  commit the isolated implementation, and record an adoption recommendation plus
  exact artifacts, results table and next-session handoff. Keep production unchanged.

Dependencies: C0 → C1 → C2 → C3 → C4/C5 → C6. Serving tests/cost fixtures may be
prepared during a registered fit; no parallel agents are requested or used. If a
numerical advancement gate fails, record the failure and stop dependent final fitting.

### Review

In progress. Full experiment and serving registrations will live in the new isolated
checkout and `.research/2026-09-11-wta-surface-evidence`; prior accepted runs are immutable.

### C0/C1 review — frozen comparison advances

- [x] C0: isolated from `dda948c`; numerical source freeze `61d822c`. Verified all
  733 protected run files and 17 historical heads; copied/hashes matched 294 raw files.
- [x] Prepared main/enriched populations: 129,228/146,424 rows. Six saved signal-state
  queries matched real historical prefixes exactly; raw inputs remained unchanged.
- [x] C1: 31 initial signal/probability/protocol tests passed. All 26,794 incumbent
  tuning probabilities exactly reproduce the accepted release control.
- [x] The sole candidate improves tuning log loss by 0.000809949 ± 0.000208925 SE;
  8/10 years and both halves positive. Accuracy −0.0261pp. It advances under the fixed rule.
- [ ] C2: fixed full validation running; require exact tuning replay and the standing arbiter.

The report is `research/2026-09-11-wta-surface-serving.md`. Future serving behavior/cost
criteria were registered before measurement; production defaults remain unchanged.

### C2/C3 review — historical gate and serving implementation accepted

- [x] C2: full arbiter passes. Validation improves log loss by 0.000561397 ±
  0.000321075 SE on 15,632 matches; five of seven years improve. Both tuning
  predictions replay exactly. Week-block 95% interval includes zero; event-block
  interval unavailable because event identity is missing. Accuracy falls 0.0128pp.
- [x] C3 implementation: separate 43-feature WTA class/artifact; ordinary predictor
  defaults and strict production rejection retained. Both real signal-state receipts
  match their ordinary state cutoff (2026-09-10).
- [x] 80 focused serving/artifact/probability tests and all 1,359 Python tests pass;
  repository Ruff and whitespace checks pass.
- [ ] Freeze serving code, then fit the single saved reference/candidate pair, complete
  real-data route parity and registered cost assessment. No production change.

### C3–C6 final review — offline WTA candidate accepted for integration

- [x] C3: source frozen at `0583aa0`; one reference and one candidate final fit,
  92,252 core / 2,424 calibration rows, seed12345. Candidate saved privately as
  `candidate.surface`, ID `03be4ad7-a36d-45cc-bd9d-280f3e1e24af`.
- [x] C4: 252 real saved matchup contexts pass exact feature/probability parity,
  both state routes, unseen players, inactivity, save/load and read-only queries;
  six historical prefix queries also match exactly. Ordinary 42-feature behavior retained.
- [x] C5: all 2x cost limits pass. Ratios: scalar median1.035x, 30-player matrix
  median1.308x, artifact bytes1.166x, peak process memory1.214x. Count-selected cohort
  includes inactive players; active traffic/evidence-route costs remain release work.
- [x] C6: 1,359 Python tests, 80 focused tests, repository Ruff and whitespace checks.
  Reverified 733 prior files, 17 accepted heads, all 294 original/copied raw files,
  frozen helper/source/prepared/numerical/final hashes. Retained 37 new evidence files.
- [x] Full comparison, result manifest and dependency-ordered production integration
  handoff recorded in `research/2026-09-11-wta-surface-{serving,next,result}` documents.

Review complete: recommend advancing this fixed WTA candidate to production integration.
Tune gain0.000809949 ±0.000208925 SE; validation gain0.000561397 ±0.000321075 SE.
Accuracy falls slightly; validation week95 includes zero. This round did not deploy
or change the live incumbent. The next work is the supported training/artifact/export,
cache/recovery and two release-gate integration described in the handoff, not another
predictive sweep or final fit into these accepted evidence directories.

## 2026-09-11 — authorized fixed WTA surface production integration

Check-in: the user's “Keep going” continues the completed assessment's explicit
production-integration recommendation. Implement and validate P0–P3 and prepare the
concrete P4 release decision; do not publish an unverified candidate. Detailed plan:
`research/2026-09-11-wta-surface-next.md`. No new model selection or parameter sweep.

- [ ] P0: isolate from fresh accepted origin/master, verify 770 evidence files and
  18 accepted research heads, copy/freeze population8 raw inputs and runtime.
- [ ] P1: support the exact 60-day surface signal in WTA training, both temporal
  states, final construction and all query routes; preserve ATP's 42-feature behavior.
- [ ] P2: integrate explicit tour schemas into strict artifacts, receipts, exports,
  feature caches, full/quick recovery and both release gates, with regression tests.
- [ ] P3a: exact frozen-population feature and 17-year candidate OOS replay; saved
  routes, selected states, boundaries, corruption and ordinary ATP parity.
- [ ] P3b: full applicable Python/web checks, both-tour full/quick actual builds,
  artifact reload, cache recovery, public mirror and local serving verification;
  measure active-player scalar/matrix/evidence costs without competing workloads.
- [ ] P4: reconcile source history, commit the concrete validated release and record
  results, model IDs, remaining limitations and rollback/deployment decision.

Dependencies: P0 → P1 → P2 → P3 → P4; gate fixtures can be prepared once the model
contract is fixed. No parallel agents are requested. Prior research remains immutable;
this original checkout receives only plans/reports. Review pending implementation.

### P0–P2 implementation review

- [x] P0: fresh accepted production remains `dda948c`; verified all 770 prior files,
  18 accepted heads and 294 raw input files before creating this integration.
- [x] P1: WTA has an explicit 43-column schema and schema6; ATP remains 42/schema5.
  The surface-only state is owned by each context bundle, so both production factories
  automatically carry the same main/enriched selection and temporal query behavior.
- [x] All 43 features match the accepted research candidate over both 129,228-row
  aligned frames and the selected frame. Every stored surface observation matches;
  2,400 query comparisons are exact. Unused form/rank state is omitted, with this
  full retained-history equivalence as its compaction proof.
- [x] P2 implementation: strict WTA artifact/state/policy contract, old-cache rejection,
  audit/feature-cache/backtest identities, tour-specific method/metadata/evidence,
  Python output gates and live verifier updated. Recent surface evidence has a plain
  label and player-oriented counts. Ordinary ATP artifact contract stays unchanged.
- [x] 1,333 Python tests pass under production Python3.12 with existing pinned deps;
  374 web tests, lint/types, repository Ruff and whitespace checks pass.
- [ ] P3: freeze source, replay all 17 WTA folds exactly, prove saved ATP parity,
  rebuild full/quick outputs, verify recovery/mirroring/browser serving and active costs.

Earlier integration runs exposed stale 42-feature test fixtures, a method-count
assumption, and one test using the legacy message-list collector. They are corrected;
failed logs are retained. No model fitting/selection was used to resolve those issues.

### P3a review and final state binding

- [x] Source `9091769` exactly reproduces all 42,426 WTA candidate probabilities
  across 2010–2026 and all selected 43-feature rows. The accepted saved ATP artifact
  remains loadable and reproduces its 36 independent witnesses exactly.
- [x] Final review adds an explicit main/enriched population tag to surface state,
  preventing a same-cutoff state swap from passing artifact validation. This is metadata
  only: all training/orientation/probability implementations remain unchanged; complete
  walks over 129,228 main and 146,424 enriched rows reproduce the frozen feature and
  history values exactly. The swap regression and 74 focused tests pass.
- [ ] P3b: current-source refresh, production-runtime full/quick rebuild and gates,
  public mirror/cache recovery, browser verification and active-player costs pending.

Preserve the completed numerical replay; the state-binding proof explicitly records
its later metadata-only source bridge. Do not rerun or overwrite accepted evidence.

### P3b migration finding — revised bounded implementation

The actual full build completed and saved witnesses matched, but its output gate
rejected 917 immutable WTA timeline observations because old models emitted seven
signals and the new current schema requires eight. Before continuing publication:

- [ ] Preserve the failed gate and full-build evidence; keep current-model signal checks strict.
- [ ] Validate historical evidence against its recorded inference schema; retain an explicit
  legacy path for unstamped prior generations only. Stamp new forecast records/timeline points.
- [ ] Carry surface match counts and their signed difference through backend timeline reversal.
- [ ] Add migration/current-corruption/reversal tests, rerun the real gate, then continue
  saved-model quick/recovery/mirror checks without changing fitted model parameters or bytes.

This is a compatibility correction within the approved P2/P3 scope, not a new experiment.

### P3b migration correction review

- [x] Exact legacy seven-group histories remain valid; newly stamped schema6 histories
  and the current WTA predictor generation require all eight groups.
- [x] Forecast logging and timeline export carry inference schema; backend reversal
  swaps surface counts and reverses their log difference without modifying saved records.
- [x] All 223 focused migration/forecast/gate tests pass; the actual full-output gate now
  passes. Saved model bytes and fitted probabilities are unchanged. The earlier 917
  findings and first test-driver collector mistake remain in private evidence.
- [ ] Commit this boundary fix, verify full local acceptance, then exercise the corrected
  quick export, saved-generation identity, recovery, mirror/browser and active costs.

### P3 final review and P4 release decision

- [x] Actual full and quick two-tour builds, strict saved witness replay, output gates,
  accepted mirrors, byte-identical model reuse and explicit post-fit source bridge.
- [x] Final clean source: 1,344 Python tests; 374 web tests plus lint/types/build; 36 current
  desktop/mobile checks and focused WTA/ATP evidence checks; local HTTP graph 462/18.
- [x] Restored both strict model artifacts and 290 raw archive files including all 11
  lower-history seasons; validated actual timeline orientation and current-schema rejection.
- [x] Active-cohort costs: +3.9% scalar, +10.6% probability-matrix, +13.8–15.7%
  explanation medians; +4.3% model bytes and +6.2% memory. All registered limits pass.
- [x] Verified 770 prior evidence files and 18 accepted heads. Preserved nine generated
  candidate records privately and restored accepted production ledgers in the branch.
- [x] P4 concrete decision/report: locally validated candidate; hold production deployment.
  The configured ATP statistics source still times out. Do not bypass strict download.
- [ ] Once the source recovers, follow `research/2026-09-11-wta-production-next.md` to
  reconcile production, establish this model release's push authorization, deploy through
  normal gates and verify the actual live generation. No master push occurred here.

### September 11 release-readiness follow-up review

The user's next “Keep going” authorized the remaining readiness investigation.
No implementation, prediction, source-ledger or workflow changes were made.

- [x] Bounded provider checks: five connection failures, including IPv4 and the
  production User-Agent. The published January GitHub archive is not a current fallback.
- [x] Fresh origin/master remains dda948c. Scheduled quick run34640536421 succeeded;
  source downloads still failed0/2. Independent incumbent live verifier passes22/22,
  with462 accepted public artifacts and matching retained model metadata.
- [x] Corrected the handoff: full strict-download failure is deliberately nonfatal
  until after deployment; this model's readiness hold is a release recommendation.
- [x] All1675 accepted evidence files remain byte-identical. Separate readiness
  evidence and exact next/rollback steps are recorded in research/2026-09-11-wta-readiness.md
  and its result manifest. No duplicate fit or numerical selection was run.
- [ ] New-model release remains pending source recovery and the concrete deployment
  decision. No source-ready full acquisition or model push is claimed.


Local implementation saved at `8080e34848a3f8b8362669125270cfe726e15c64` on `codex/model-foundation`.
The original checkout receives only this documentation handoff; model code and outputs
remain isolated. Start the next implementation session in the coordinator path recorded
in the Phase 1 review. No push or production merge was performed.

Local implementation saved at `8be9d74a5ba3d3411c92e9c89d0a3dbfb47dbcfe` on `codex/model-foundation`.
The original checkout receives only the documentation handoff. Resume implementation
in the isolated coordinator; the accepted freeze is `evaluator-freeze-v2.json`.

Local research record saved at `c5cd3669d94fb93b7b0914e96bb28253d9e990a4` on `codex/model-foundation`.
The original checkout receives documentation only. Resume Phase 4 from the isolated
coordinator and its preregistration; the corrected implementation remains `8be9d74`.

Local Phase 4 implementation and research record saved at `51c9eb1535dc296e1464fb7c1290a779f7f34c15` on
`codex/model-phase4`. This checkout receives documentation only. Resume from the
maintenance plan in the isolated Phase 4 checkout; coordinator remains frozen.

Pending. Model gains remain unestablished until the unchanged full arbiter gate is met.
- Maintenance implementation is now committed as `1fbe42a3e5c900b6b76594032e5f46b1054adbaa`
  in `.research/2026-09-06-model-foundation/worktrees/maintenance` on
  `codex/model-population-repair`. Read that checkout's
  `tasks/research/2026-09-06-maintenance-review.md` and live todo tail to resume.
  Full suite: 1,319 passed. `runs/maintenance/population-004` passes all three histories:
  ATP unchanged; WTA +255 real results, −23 duplicate copies and −1 exact self-match.
  Earlier Phase 4 absence counts are superseded. Original/coordinator/Phase 4 data,
  all 25,826 snapshot files and 56 Phase 3 run files passed preservation checks.
  New reference freeze: `1f531e2bf3ebb5e771a798e3eee3376a09794e94f721cd04f6230076a612c7ac`.
  ATP baseline completed all 46,195 rows with LL 0.5739541815713326. WTA rebuilding,
  normal final artifacts and the registered uncertainty screen remain in progress.
  User's follow-up “Keep going then” confirms continuation. No new input is required.


## 2026-09-06 — Round 4 and selected-model evaluation complete

This is the final documentation-only handoff for the user's continued Phase 4 work.
The maintenance rebuild, eight-setting screen and conditional Phase 5 arbiter all
finished successfully. The earlier pending statuses above are now superseded.

Implementation and final evidence are committed locally:
- Population repair: `1fbe42a3e5c900b6b76594032e5f46b1054adbaa`.
- Maintenance reference review: `975379b` on `codex/model-population-repair`.
- Candidate code/registration: `8c4792fa8fd418d29a60ef58f8d8c994fc6a5f68`.
- Candidate final evidence/handoff: `777a38e235755754e6175b294b47f48a70e90b31` on `codex/model-dynamic-screen`.

The original `codex/model-research-preparation` checkout mirrors the completed
reviews, result/hash JSONs, tables, registration, central plan and append-only logs.
No implementation or data files were copied into the original checkout. All reference
checkouts remain preserved. No prospective activation, production merge or push occurred.

Local implementation is committed as `250693c` and final evidence/handoff as
`64d62decfdc9d96e5777bb8017a29bb8d4c0993f` on `codex/model-dynamic-shadow`. This original checkout mirrors only the
research documents and append-only logs. No source/data files were copied here;
all completed reference checkouts remain clean and preserved. No deployment occurred.

Research implementation is committed as `89002bc909c16a06c734c921f8889e0c865c8ac3`;
final acceptance and handoff as `3cd780af13e364c04714f7ae1d7e0b9bb7c9ba1c` on
`codex/model-prospective-shadow`. This original checkout mirrors only the four new
handoff documents, central plan status and append-only log additions. Source/data
remain in the isolated research checkout; no live activation or production release.

Research commit receipt: source adapter/tests `c9b5b17`; final acceptance and handoff
`3f4e99d64af66461e11e6e96fb164813e4144bfd` on `codex/model-source-audit`.
The research checkout is clean. This original checkout carries only the matching
research documents and appended task/lesson/ledger entries; no source code was merged.

Research commit receipt: evaluator/tests `10c07ee726632f7186522e423205d661169123ce`;
final acceptance/handoff `129f811514cfd6b2a44edc087c42b26b45a475d4` on
`codex/model-time-evidence`. Research checkout clean. This checkout mirrors only
research documents and append-only logs; no implementation was merged or deployed.

Research commit receipt: source review and continuation plan `2e50cb560bb7ba394eae83883b76db9ad06ecff6` on
`codex/model-start-source`. Research checkout clean; this checkout mirrors only documents
and append-only logs. No implementation, training data or deployment was copied.

Research commit receipt: free-source review and scraper handoff `64e70227281c1433a825fa7032a131c9a95ceb12`
on `codex/model-free-source`. Research checkout clean. This checkout mirrors documents
and append-only logs only; no model, evaluator or production integration was copied.

Research commit receipt: implementation `cda539332c98f5983bf6950da999e74d03d02d5e`,
acceptance `70f5976cd9eb07ec5757674f5966c81b30c31477` on `codex/model-official-schedule`.
Research checkout clean. This checkout mirrors documents and append-only logs only;
collector code, test fixtures and archives remain in the isolated research paths.

Research commit receipt: source/tests `aab6ed05d66bac514e5b6d3903cb7924b06b6aff`,
acceptance `e10757fa432f08203642ef9e8fa784f77f906795` on `codex/model-official-link`.
Research checkout clean. This checkout mirrors documents and append-only logs only;
implementation, fixtures and raw archives remain in the isolated research paths.

Research acceptance receipt: `781d37b5d23b737f20ef185a25f094d32e3675d8` (`codex/model-wta-coverage`),
source/tests `b6df856dffa0f397b17f79b7511fe3bc5ff730f1`. Original checkout mirrors only this round's documents and
append-only logs; all implementation and retained evidence remain isolated.

Research acceptance receipt: `27cc95af1cb72aa56b316a6fcea30771a3d18094` (`codex/model-wta-lifecycle`),
source/tests `f355253f75071cfedeafe15adf67898d52aa36e2`. Original checkout mirrors only this round's
documents and append-only logs; implementation and raw evidence remain isolated.

Documentation mirror receipt: accepted isolated timing-contract research at `0214834d535654bd92da28180c0d74fb6d33b41b`. Research checkout is clean; original checkout receives the five research documents plus append-only logs only. No source or model was merged.

Research acceptance receipt: `c658c7149676a2e1f6032a1440e68f904bd692e6` (`codex/model-historical-errors`), source freeze `814def6`. Completed three registered trials; no finalist. Original checkout receives documents/tables/logs only; no experimental source or model was merged.

Research acceptance receipt: `1f3920aa6f1edb538a1d33e1d149b3d507086206` (`codex/model-historical-signals`), source freeze `755342d`. Three tune trials and the fixed two-tour arbiter are complete; WTA passes and ATP fails. Original checkout receives documents/logs only. Next is saved WTA candidate implementation and serving assessment, as documented in the signal handoff.

## 2026-09-10 — general-improvement release assessment

User asks whether to push general improvements before continuing model integration.
Recommendation: a focused correctness release first. See
`tasks/research/2026-09-10-general-improvements-release-plan.md` for scope and dependencies.

- [x] Compare research with production; fetch latest `origin/master` (`749f599`).
- [x] Identify general fixes, experimental exclusions and production repairs to preserve.
- [x] Preview integration: five conflicts; identify both branches' incompatible uses of
  population version7 and the inference schema migration.
- [x] Record a concrete release plan and validation requirements.
- [ ] On execution: isolated release branch, scoped integration and combined data version.
- [ ] Rebuilt ATP/WTA models, current full/quick/recovery checks and pre-upload gate.
- [ ] Reviewed release, production merge/push and post-deploy verification.

Assessment and plan complete. No push, production merge, implementation branch, model
rebuild or new test run. Existing production repairs and research evidence remain intact.
The WTA surface candidate remains separate from the proposed general correctness release.

## 2026-09-10 — authorized general correctness release execution

User check-in: “Okay push then” authorizes the scoped integration, validation, push to
production `master` and live verification. Follow the recorded release plan. Preserve
the experimental research branches; include general fixes and their complete dependencies.

- [ ] R0: isolated release checkout from current production; preserve inputs and rollback evidence.
- [ ] R1: integrate the reviewed fixes with production recovery, combined population8 and schema5.
- [ ] R2: fresh full tests/lint/build plus combined-population and migration regression checks.
- [ ] R3: rebuilt ATP/WTA artifacts; full/quick/recovery/mirror integrity and evaluation checks.
- [ ] R4: commit, reconcile current production, push authorized release and verify CI/live serving.
- [ ] R5: record final deployed commit/model generations and the remaining surface-candidate work.

Execution started; no further deployment confirmation is required within this scope.


### R0–R4 progress — scoped release pushed, production verification pending

- [x] Isolated release: `.research/2026-09-10-general-release`, branch
  `codex/general-correctness-release`, based on production `749f599`.
- [x] General fixes integrated; production recovery/identities preserved; population8,
  inference schema5. Experimental surface/ranking/uncertainty/collector code excluded.
- [x] 1,319 Python tests, 360 web tests, lint/types/build; 10 fixture and 8 real-data browser
  checks. Both full/quick gates report zero findings; actual cache recovery and 462 public
  artifacts / 18 absent paths verified; saved models preserve 36 exact witnesses per tour.
- [x] Both 2010–2026 corrected baselines measured. Historical predictions are exact across
  repeat full runs; metrics and source limitations are in the release report.
- [x] Pushed `c5dc31e2d17a312114efd0f246f81213ef9e4c30` to production `master`.
- [ ] Wait for production run `34549366788`, verify live serving and record deployed model IDs.

Run: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/34549366788
Report: [general release](research/2026-09-10-general-release.md).
Private evidence: `.research/2026-09-10-general-release-evidence`.

This research-document checkout remains separate from production source. Continue release
verification in the release worktree. Subsequent WTA surface-candidate work must start from
accepted production population8 and port the fixed candidate separately; do not merge all
historical research branches into production.


### R4/R5 review — scoped release deployed and independently verified

- [x] Production run `34549366788` succeeded for source
  `c5dc31e2d17a312114efd0f246f81213ef9e4c30`. CI passed 1,318 Python tests with one
  macOS-only skip, 360 web tests, ten browser checks, lint/types/build, both model
  rebuilds, pre-publication integrity and live serving checks.
- [x] Independent live verification passed 22/22 checks: 462 exact artifacts and
  18 required absent paths, health generation `2026-09-11T01:45:36Z`.
- [x] Accepted release `482db1ef-70bb-4d1c-8672-b004a63b458e`; ATP predictor
  `50b99b70-f87e-4b13-ab89-93c2ab8f6bb0`; WTA predictor
  `7879edcb-b3e3-4861-b0f3-4b8da81922bd`. Both serve population8/schema5/42 features;
  WTA threshold32, both state routes and all 528 reviewed results verified.
- [x] Health is good with zero warnings/errors; the same three informational source
  coverage notices present before deployment remain documented.
- [x] Retained the real production forecast/benchmark update (`00c123b`). Final report
  and `2026-09-10-general-release-deployment.json` contain the deployment receipt.
- [x] Updated the historical-signal handoff: next implementation starts from accepted
  `origin/master`, ports only the fixed WTA candidate, and revalidates on population8
  before saved-serving acceptance or any adoption.

Review complete: the authorized general correctness release is live at
https://deuce-forecast.web.app. Experimental research remains separate; no surface,
ranking, uncertainty or point-cap candidate was adopted. Continue new model work from
the production baseline while preserving the earlier accepted experimental evidence.

Accepted research checkout: `codex/wta-surface-serving` at
`a6771f8f10d299493706b11c90eeb062f5c753cb`, clean after the completion commit.
The original checkout receives only these reports and logs; production is unchanged.
Future preservation adds this accepted head and the result manifest's 37 run files
to the prior 17 heads / 733 files (18 heads / 770 files total).

### WTA integration completion review — September 11, 2026

- [x] P0–P3 local implementation and verification completed in the isolated integration
  branch; original checkout remains documentation-only. Final integration head: `3c8d41806c49df63d89393e137cf3649a65a32ac`.
- [x] WTA43/schema6 supported in both production factories, both tagged state histories,
  strict saved artifacts, exports and both release gates; ATP42/schema5 preserved.
- [x] Exact 42,426-row/17-fold replay, both-tour full/quick builds, saved witness and
  byte parity, legacy timeline migration, recovery, public mirror and HTTP/browser checks.
- [x] Final 1,344 clean Python tests and 374 web tests passed. Active-player cost checks
  passed: +3.9% scalar time, +10.6% matrices, +14–16% explanations, +6.2% memory.
- [x] All 770 prior files/18 heads preserved; nine candidate-generated records kept
  privately and excluded from source commits. Result manifest covers 1,675 evidence files.
- [x] Detailed report and exact handoff copied to `research/2026-09-11-wta-production-*`.
- [ ] P4 production deployment held: the ATP statistics endpoint still times out.
  Restore strict source readiness, reconcile master, establish authorization for this
  WTA model release, then deploy through normal gates and verify the live generation.
  No production push or new hypothesis selection occurred in this round.

## 2026-09-11 — WTA release readiness continuation

Check-in: the user's next “Keep going” continues the committed release-readiness
handoff. Investigate the remaining source hold, preserve the completed integration
evidence, and prepare a concrete deployment decision. No new model selection.

- [ ] R1: record bounded ATP provider connectivity and payload checks in a new
  evidence directory; verify whether the provider publishes a current alternate.
- [ ] R2: reconcile fresh origin/master and the latest scheduled production run;
  inspect actual serving health using the incumbent's contract.
- [ ] R3: reconcile the handoff with the workflow's actual source-failure behavior,
  record release/rollback prerequisites, and retry full strict acquisition only if
  bounded connectivity supports it.
- [ ] R4: commit the readiness report and exact next steps. Deployment remains a
  separate concrete decision after readiness; do not overwrite prior evidence.

Review pending. These steps are sequential where results determine the next action;
independent read-only source and production checks may run together.

### Release-readiness continuation review

- [x] R1: five bounded ATP provider probes failed before any HTTP response. The
  provider's GitHub file contains only 137 January matches, so it was rejected as a
  current fallback; published website paths reveal no separate current data host.
- [x] R2: origin/master remains dda948c. Scheduled quick run34640536421 succeeded,
  but still downloaded zero of two ATP statistics files. Independent live verification
  passed 22/22 checks over the incumbent's accepted 462-artifact release.
- [x] R3: corrected the handoff's CI claim. Full download failure can deploy retained
  data and fail afterward; holding the new model is a release recommendation, not that
  workflow's automatic gate. No full retry was justified while connections failed.
- [x] R4: preserved all 1,675 prior evidence files, recorded 37 new evidence files,
  and committed the documentation-only integration follow-up at 1c1131e. Results and
  exact remaining actions are in research/2026-09-11-wta-readiness.md and its result JSON.
- [ ] Production model release remains pending source recovery and its concrete
  deployment decision. No model, workflow or ledger changes; no production push.

The original checkout remains documentation-only. The implementation branch is
codex/wta-surface-production at 1c1131e; functional source remains d75b7ef and its
previous full tests/builds/replay still apply. Both earlier numerical evidence and
this continuation's source/production observations are preserved separately.

## 2026-09-11 — ATP statistics alternative-source assessment

Check-in: the user asked to check alternatives to the unavailable ATP statistics
provider. Inspect free and official sources first; test public access and actual
statistical coverage where possible. This authorizes source assessment, not replacing
the production feed or changing historical training data.

- [ ] A1: inventory the model's required raw statistics and previous source research.
- [ ] A2: inspect official ATP/event feeds and free downloadable alternatives; record
  live access, freshness, fields, identities and any account/manual-access requirements.
- [ ] A3: compare observed samples with retained match records where available;
  distinguish complete counts from rounded percentages and scores-only feeds.
- [ ] A4: commit a ranked recommendation and concrete implementation/validation steps,
  with raw evidence kept separately from accepted model experiments.

Read-only source inspections can run independently. Sample validation follows actual
access; integration would follow a supported recommendation. Review pending.

### ATP alternative-source assessment review

- [x] A1: verified the production point model consumes service points played and
  total first-plus-second service points won; previous research covered schedules,
  not the missing ATP statistical feed.
- [x] A2: official US Open detail feeds supplied 11/11 sampled ended matches without
  accounts. Official ATP statistics are browser-readable but ordinary HTTP returned
  403. TennisData.app advertises free CSVs; CSV contents/access remain unverified.
  Live Tennis API's free tier does not include the required detailed statistics.
- [x] A3: all eight recent men's main-draw rows passed identity, count, set-total and
  opponent-complement checks plus the actual production numeric-stat mask. Three
  preselected qualifying overlaps matched retained core point totals exactly; first/
  second-serve splits differed, so a wholesale raw-row replacement is unsupported.
- [x] A4: report, ranked sources, exact mappings and dependency-ordered implementation
  plan committed under research/2026-09-11-atp-source-alternatives*. New manifest covers
  60 private evidence files and 24 HTTP attempts, including failures. No production
  data, model, workflow, account, purchase, message or deployment changes.
- [ ] Next implementation: narrowly scoped official US Open missing-stat enrichment,
  with explicit provenance, identity/population/timing guards and existing release
  gates. Broader ATP transport and a real TennisData.app CSV sample remain separate.

Integration branch codex/wta-surface-production remains clean at 1c1131e. All source
assessment work lives in the root documentation branch and a new private evidence
directory; the validated WTA integration and earlier evidence remain untouched.

## 2026-09-15 — Issue #68: Monterrey coverage-only card

Initial investigation: GitHub issue #68 reports `output.event_coverage.shell_only`
for WTA `espn:341-2026`. Run 35025764676 completed quick generation but failed the
pre-deploy gate; publication was skipped. Root cause remains unconfirmed. This
checkout is the research documentation branch; local origin/master is cb53d9c,
including the September 14 deployment repair. Refresh remote state before repair.

- [x] Identify the latest open issue and inspect the failing run and existing gate.
- [ ] Establish an isolated repair checkout from current production, preserving research work.
- [ ] Recover incident source/output evidence and reproduce why Monterrey loses its
  full tournament card; trace event identity, retention, and projection decisions.
- [ ] Repair the responsible producer and add broken/clean incident replay coverage,
  preserving the shell-only invariant unless evidence demonstrates a contract error.
- [ ] Run targeted regressions and applicable integrity checks; verify regenerated
  artifacts and record the exact repair, validation results, and release readiness.

Check-in pending before implementation, as required by the global workflow rules.
Production deployment will be a separate concrete decision after validation.

Investigation and plan only so far; no implementation or deployment performed.

### Issue #68 implementation handoff

- [x] User approved implementation. The isolated production-based repair is committed
  at 296f43e on codex/issue-68-monterrey, checkout .research/2026-09-15-monterrey.
- [x] Root cause: September 17 ESPN results advanced projection retention past the
  September 15 coverage clock. Selection and cached-draw identity recovery now receive
  coverage's buildDate. The gate remains unchanged.
- [x] Reconstructed broken/clean replay and expiry boundaries pass; retained production
  predictor restores Monterrey's 28-player, 27-result completed card. All 1,342 Python
  tests pass; Ruff and whitespace checks pass.
- [x] Full review and snapshot limitations are recorded at the repair checkout's todo
  tail. No deployment or issue mutation; a fresh release must regenerate its audit.

## 2026-09-17 — Consolidate all branches onto master

User requested immediate consolidation and only the master branch. Check-in:
all 27 worktrees are clean; preserve their files and the two existing stashes.

- [ ] Save a recovery bundle and branch/worktree inventory before consolidation.
- [ ] Bring master current and merge remaining branch histories, resolving overlaps
  without losing production repairs or research evidence.
- [ ] Run Python and web validation; review the combined changes.
- [ ] Publish master, detach retained worktrees, and remove fully incorporated local
  and remote branch names so only master remains.

Pending consolidation and validation. A push to master triggers production deploy;
existing release readiness constraints must be checked before that step.


### M3 review — rebuilt reference accepted

- [x] Implementation `1fbe42a`, freeze `1f531e2bf3ebb5e771a798e3eee3376a09794e94f721cd04f6230076a612c7ac`.
- [x] ATP baseline: 46,195 scored, LL 0.5739541815713326; every probability identical
      to Phase 3. WTA: 42,422 scored, LL 0.5930618887966231. No unexplained omissions.
- [x] Both strict final artifacts pass reload, all-42-column OOS parity, 435 pair checks
      (max 1.11e-16), producer audit, and exact 2010/2026 five-bag reproduction.
- [x] Four full-prefix temporal probes pass with zero state-feature error, exact future
      append parity, nondestructive serialized queries and delayed-prior boundaries.
- [x] Common-result comparison separates 248 scored additions/23 removals from WTA's
      small common-match loss change. No candidate gain or adoption is claimed.
- [x] M4 has its own distinct copied inputs and tested adapter at `8c4792f` in
      `worktrees/dynamic-screen` (`codex/model-dynamic-screen`), ready for frozen parity
      and the original eight-setting screen. Continue there; leave this reference intact.

### 2026-09-17 consolidation — completed local review

- [x] Saved all original refs and worktree locations plus a Git recovery bundle at
  `.research/2026-09-17-branch-consolidation/` before changing branch ownership.
- [x] Merged all remaining histories onto current production `12c95c0`, including the
  separate maintenance report. Verified every local and fetched remote tip is an
  ancestor of master. Preserved population9, chronology-v2 and the Monterrey repair.
- [x] Reconciled WTA43 production feature validation with explicit research schemas.
  Research adapters retain their registered feature/evidence sets; updated synthetic
  state fixtures satisfy the production surface cutoff contract. No gate weakened.
- [x] Python: 1,712 passed on the initial full run; its 132 failing/error cases all pass
  after compatibility fixes. A further 23 orientation/signal tests pass. Web: 374 pass;
  ESLint, TypeScript, Ruff and whitespace checks pass. Logs retained in the backup folder.
- [x] Detached all 26 secondary clean worktrees, preserving their files. Removed all 28
  non-master local branch names only after ancestor checks. Both original stashes remain.
- [ ] Push master and delete the four already-incorporated remote branch names atomically;
  verify local/remote master agreement and a clean checkout.

The latest production refresh was already failing its pre-deploy integrity gate at
`12c95c0` (run 35222110499). This consolidation preserves that gate. Publishing the
combined source is not a claim that a new data generation or live deployment passed;
normal production checks still govern the WTA schema migration and publication.

### Publication blocked by automatic approval review

Automatic approval review rejected the combined production push and remote deletions:
it requires explicit authorization because pushing master deploys production and the
request did not clearly authorize that deployment plus remote cleanup. No remote
mutation occurred. Local consolidation and final validated fixes are ready for review.
The initial full-run failures were resolved: all 132 failed/error cases pass on rerun,
plus 23 affected orientation/signal tests; the remaining 1,712 full-run cases passed.

## 2026-09-17 — Authorized production consolidation and deploy repair

User explicitly approved “Merge and deploy,” then requested fixing the latest deploy
issue once consolidation is done. Proceed through publication and repair to live verification.

- [ ] Push the tested consolidated master and remove incorporated remote branches.
- [ ] Inspect the latest deployment failure and reproduce its specific cause.
- [ ] Repair the producer/contract with a regression in the appropriate release gate;
  preserve checks and existing model acceptance policy.
- [ ] Run relevant validation, deploy the repair, and verify production serving.

### Review

Remote master remains `12c95c0`; no remote changes since consolidation validation.

### Caldas diagnosis and repair check-in

The retained September 14 raw archive plus September 17 ESPN response reproduces the
missing Bandecchi quarterfinal feeder. Her August 26 US Open qualifying win over
Hruncakova has the identical 6-3 6-2 score and no round. The year-wide unknown-round
fallback merges it with the September 16 Caldas R16, donating qualification role and
removing the real main-event result. Nullable match keys also allow event-id donation
between unrelated unknown-round rows under pandas3. Repair both identity seams, keep
unknown rounds from borrowing across unproven editions, and replay source -> bracket
-> existing scheduled-match gate with the captured draw and results. Advance the
population contract because restored historical/lower rows affect predictor state.

### Caldas repair — validated for publication

- [x] Production archive plus retained ESPN response reproduced the lost feeder and
  widespread null-key event-ID donation. The fixed replay retains all 20 Caldas results,
  including Bandecchi–Hruncakova on September 16; older qualifying remains separate.
- [x] New source/identity and broken+clean gate replays: four pass. Running the same
  tests against the original producer gives three failures and one expected broken replay.
- [x] Full Python suite: 1,848 passed in 209.84 seconds. Expanded stale-population
  checks: four passed. Ruff and whitespace checks pass. No web changes in this repair.
- [x] Population10 forces a fresh predictor; reviewed result/quarantine contents are
  unchanged, with only population metadata and corresponding pinned hashes advanced.
- [x] Consolidation `8407c28` is on GitHub and the four remote branches were deleted.
  Its CI test jobs passed; the production full retrain is still running. Queue this
  validated repair through the normal serialized workflow, preserving release gates.
- [ ] Confirm the repaired production run passes the pre-upload and post-deploy gates,
  inspect the live Caldas bracket, and record issue recovery and model identities.

### Consolidation and Caldas repair — completed production review

- [x] All branch histories are incorporated in master. Only master remains locally and
  on GitHub; 28 local and four remote branch names were removed. All 26 secondary
  worktrees remain detached and intact, both stashes remain, and the pre-consolidation
  Git bundle is retained under `.research/2026-09-17-branch-consolidation/`.
- [x] Repair `94ae91e` deployed successfully in run `35231682637`. The superseded
  consolidation run `35230420903` was deliberately stopped before publication so the
  validated repair could rebuild next. The repair's full rebuild, integrity gate,
  accepted-release publication, Firebase deployment and all health reporters passed.
- [x] CI: 1,849 Python tests passed, one skipped; all 374 web tests, lint, type checks,
  static build and browser smoke passed. All 22 live serving checks passed, including
  464 exact release artifacts and 18 known-absent paths.
- [x] Independent public-data check confirms accepted release
  `2dd8e906-6c96-48e2-80e4-4b1f2564bc7e`, health generated at
  `2026-09-17T14:56:36Z`, and health `ok=true`. Both models are population10;
  ATP retains schema5/42 features and WTA serves schema6/43 features.
- [x] Live Caldas has 22 main-draw results, including Bandecchi's 6-3 6-2 R16 win
  over Hruncakova and the Bandecchi–Pigato QF. Issues #70 and #71 closed automatically
  after recovery. No remaining deployment warnings were reported.
- [x] Fast-forwarded local master to the workflow's forecast-log commit `380af66`.
  Durable model identities, release digest and recovery evidence are recorded in
  `tasks/deploy/2026-09-17-consolidation-repair.json`.

## 2026-09-20 — Korea Open blocked deployment repair

User requests fixing the deployment. Production is at `3a6b491`; failed refresh
`35536907277` stops at the pre-upload gate on two Korea Open pending matches
without probabilities (Yuan Yue–Dayeon Back and Yao Xinxin–Maya Joint).
Checked current Git history: changes since the prior repair are evaluation logs only.

- [x] Reproduce both missing predictions from source/draw and predictor evidence;
  independently diagnose the ATP source-age alert.
- [x] Repair the verified identity/state cause and add broken/clean producer-to-gate
  regression coverage, preserving release checks and model acceptance policy.
- [x] Run Python tests, exact CI lint, and relevant generated-output checks.
- [x] Publish the validated repair, verify the accepted live release and affected
  matches, and append the deployment review.

Plan check-in shared before implementation; investigation and evidence capture first.

### Diagnosis and implementation review

Both failures are exact reversed-name identity joins: ESPN's Yuan Yue (2916) and
Yao Xinxin (13682) correspond to archived Yue Yuan (WTA 324325) and Xinxin Yao
(WTA 331361). Their official WTA profiles show both orders; both proposals pass
`falsify()` against all 274 relevant retained raw archive rows. Dayeon Back's name
was already correct. The captured source has 16 first-round pairings under the stable
event `811-2026`; the fixture preserves those plus the live early draw's ordered seats.

The existing gate only checked missing probabilities once every draw slot was real.
The early live Korea draw therefore already exposed Yuan–Back without odds while four
qualifiers remained. The repair checks each real pending pair independently; named
qualifiers, byes, and undecided future-round slots remain correctly distinct.

Population11 invalidates saved predictors after the two verified aliases. Reviewed
ledger records and quarantines are byte-content equivalent except population metadata;
their pinned hashes advance accordingly. No feature/model selection or freshness
threshold changes. ATP source age (#72) is separate from the publication blockers and
coincides with the already recorded Sep 14–22 ATP calendar gap; the strict source
finding remains visible rather than being suppressed.

Focused validation: 164 tests pass, including broken/clean early and settled producer
replays. Ruff passes. Full Python validation and real production release verification
are next; local predictor artifacts predate the current production contract.

### Validated for production

- Full Python run: 1,852 passed; two failures were version-10 fixtures deliberately
  coupled to the population contract. Updated those fixtures for version11; all 45
  affected pipeline/replay/Korea tests pass. Expanded prior-population/cache-rejection
  checks pass (8 tests, now explicitly including version10). Ruff and whitespace pass.
- Exact live early-bracket replay against old/current gate: old misses Yuan–Back,
  repaired flags it. All ten published WTA brackets produce only that expected finding;
  the live ATP board has no retained brackets. Both repaired full/early source replays
  price every known pair and retain null probabilities only for unresolved entrants.
- The prior run `35544126784` finished with the same gate failure. Publish the repair
  through normal tests, full migration rebuild, semantic gate and live-serving checks.

### Re-plan after fresh Ankara evidence (2026-09-21 UTC)

Run `35544542147` passed CI and rebuilt population11 successfully. Both Korea findings
are gone. Publication then stopped on three newly captured Ankara pairs: Mert–Shinikova,
Altinel–Shi, and Falei–Tian. Retained history has no Mert or Altinel rows, while Tian
Fangran has a verified existing Fangran Tian history (WTA 329397). The strengthened gate
needs a truthful no-history state; requiring invented probabilities would be incorrect.

- [x] Add the verified Tian alias, advance the population contract, and retain all
  reviewed result/quarantine contents unchanged.
- [x] Export the model's complete rated-name inventory independently in metadata.
  Annotate genuinely unrated pending pairs; validate that evidence against the inventory
  in the gate. Missing inventory, rated players, and reversed-name candidates must still
  fail closed. Never infer an alias or fabricate a probability for a new entrant.
- [x] Show an explicit no-model-history label for those pairs, and replay Ankara's
  broken/clean states alongside Korea, including forged and stale unavailability evidence.
- [x] Run affected tests and CI lint, publish the completed repair, and verify the actual
  release and browser. Review the remaining ATP finding from fresh output.

Updated plan shared before implementation. The original release gate remains active.

### Ankara repair validation

- Full Python suite: 1,868 passed. Web suite: 375 passed. Ruff, TypeScript, and
  whitespace checks pass; web lint has only the existing React hook warnings.
- The captured Ankara producer/gate replay prices canonical Fangran Tian, retains two
  factual newcomer pairs with validated no-history evidence, and rejects the original
  reversed Tian name. Additional checks reject missing/malformed inventories, false
  rated-player claims, reversed-name candidates, and labels retained after pricing or
  completion. Repricing after history arrives removes the label.
- Population12 preserves all reviewed records and quarantines; only the population
  stamp and its corresponding file hashes change. Git history remains at the first
  repair `d8fa3a6` before publishing this follow-up. Production verification is pending.

### Live deployment review — 2026-09-21 UTC

- Repair `a995d72` deployed through run `35547383070`. CI passes: 1,867 Python tests
  with one skipped, 375 web tests, lint/type/build, and real-browser smoke checks.
  The full population12 rebuild, pre-upload integrity gate, accepted release publication,
  Firebase deployment, raw snapshot, and all 22 live-serving checks succeeded.
- Live accepted release `4b528647-46f1-4fc1-8091-36f9ca5f79f2` contains 463 exact
  artifacts; its health report was generated at `2026-09-21T01:07:59Z`. Independently
  verified its manifest digest, both population12 models, and four public artifact digests.
- Korea now prices Yue Yuan–Dayeon Back at 79.95% for Yuan and Xinxin Yao–Maya Joint
  at 18.18% for Yao. Ankara prices Falei–Fangran Tian at 51.5% for Falei. Mert and
  Altinel remain factual entrants with validated no-model-history labels. Browser checks
  confirm all three forecasts and both labels on the live site.
- Bracket incidents #73–#77 closed automatically. The sole remaining finding is existing
  ATP `source.results.stale` (#72): newest completed match is seven days old versus a
  five-day limit. Consequently `Report data health` makes the full workflow red **after
  successful deployment**; health `ok` remains false. No freshness policy was weakened.
- Synced the workflow's evaluation-log commit `d424a25` and reconciled Git history.
  Durable release/model identities, probabilities, browser checks, recovery, and the
  remaining alert are in `tasks/deploy/2026-09-20-korea-repair.json`.

## Latest deployment repair — 2026-09-22

Request: fix the latest deployment. HEAD is `82535b6`; refresh `35744062722`
stopped before publication on pending Zhang Zhizhen–Coleman Wong,
Juan Manuel Cerundolo–Zhou Yi, and Shi Han–Ayla Aksu probabilities plus
unverified no-history evidence. The watchdog also reports an inconsistent
last-success date. Plan check-in shared before implementation.

- [ ] Capture current source/failed-run evidence and verify the three candidate player
  aliases using official profiles and the retained raw-history falsifier.
- [ ] Repair verified identities, migrate the saved-predictor population contract, and
  add broken/clean producer-to-gate regression coverage for the actual failing pairs.
- [ ] Investigate the watchdog timestamp; repair and test a confirmed defect if present.
- [ ] Run full Python tests and CI lint, relevant web checks, and release validation.
- [ ] Publish through the normal workflow, verify accepted live artifacts and affected
  forecasts, and append the final review with any remaining findings.

### Diagnosis and validation review

- [x] The three exact reviewed aliases are Zhang Zhizhen → Zhizhen Zhang (ATP Z371),
  Zhou Yi → Yi Zhou (ATP Z0CQ), and Shi Han → Han Shi (WTA 329824). Official sources
  and all 788 relevant retained raw rows support the mappings; all three pass `falsify()`.
  The current source capture retains four matches, including Shi's completed first round
  and the next pending pairing. Evidence is in `tasks/deploy/2026-09-22-identity-repair.json`.
- [x] Population13 invalidates both saved predictors. Reviewed ATP/WTA records and
  quarantines are identical apart from the population stamp and corresponding hashes.
  Each captured pending pair reproduces both blocking findings before the correction
  and receives a model probability afterward; unresolved neighboring slots stay unpriced.
  The prior population12 artifact is explicitly rejected on both tours.
- [x] The watchdog's exact API query now returns Sep 21's successful run `35568559970`,
  not the August date reported in the failure. No script defect is reproducible, and
  even the correct success was over 26 hours old when it ran. No policy change is needed.
- Focused Python validation: 118 passed. Web: 375 passed. Ruff, TypeScript and whitespace
  checks pass; web lint has its nine existing React hook warnings. Full Python validation
  is running. HEAD remains `82535b6` before publishing this repair.

- [x] Full Python suite: 1,876 passed. All planned local checks are complete. The
  existing integrity gate remains unchanged and rejects the captured broken states.
  The production model rebuild, publication gate, and live verification are next.

### Production review — 2026-09-22 UTC

- [x] Repair `82a2e61` deployed successfully through refresh `35752757503`.
  CI passed 1,875 Python tests with one skipped, 375 web tests, lint, type checks,
  static build, and browser smoke checks. The full population13 rebuild, integrity
  gate, accepted publication, Firebase deploy, and all 22 live-serving checks passed.
- [x] Live health at `2026-09-22T17:07:23Z` is **ok=true**. Accepted release
  `1b998279-5e38-4d58-b17d-e18b874b5b3f` contains 464 artifacts. Independently
  verified its manifest digest, both population13 model metadata files, and both
  public bracket digests against that manifest.
- [x] Verified the actual published forecasts and browser views: Zhang–Wong prices
  Zhang at 34.84%; Cerundolo–Zhou prices Cerundolo at 70.94%; Shi–Aksu prices Shi
  at 45.32%. All three have model probabilities and no false no-history labels.
  Genuine newcomer Mert retains the validated no-model-history label in Ankara.
- [x] Data-health incidents #72 and #78–#83/#85–#86 closed automatically, including
  the prior ATP source-age alert. The release did not weaken a health threshold.
- Synced the workflow's forecast-ledger commit `7446340` and reconciled Git history.
  Full release identities, independent digest checks, forecasts and browser verification
  are in `tasks/deploy/2026-09-22-identity-repair.json`. Watchdog recovery is being
  checked through its existing workflow, run `35758906317`.

- [x] Watchdog run `35758906317` succeeded and closed #84. GitHub now has no open
  issues. Deployment repair, live verification, and alert recovery are complete.

## Latest deployment repair — 2026-09-23

Request: fix the latest deployment. Production HEAD is `c4654a4`; refresh
`35862622820` stopped before publication on Hangzhou's pending Cui Jie–Adolfo
Daniel Vallejo and Sun Fajing–Roman Safiullin pairings. Each has missing model
probability and unverified no-history findings (#87–#90). Plan check-in shared
before implementation; the existing integrity gate remains active.

- [ ] Capture current source evidence and verify both candidate aliases against official
  profiles and retained raw-history falsification.
- [ ] Add only verified aliases, migrate the saved-predictor population contract, and
  replay the captured broken/clean pairs through the producer and integrity gate.
- [ ] Run full Python validation, CI lint, and relevant web checks.
- [ ] Publish through the normal workflow, verify live accepted artifacts and both
  affected forecasts, and append the deployment review and alert recovery.

### Diagnosis and validation review

- [x] Official ATP profiles and Challenger coverage corroborate Cui Jie → Jie Cui
  (C0AJ) and Sun Fajing → Fajing Sun (SX90). All 340 relevant retained raw rows
  support the mappings; both pass `falsify()` with no opposing-player or conflicting-ID
  evidence. Captured ESPN R32 matches are `183350` and `183346`, event `1001-2026`.
- [x] The four new regressions failed before the alias correction. The repaired replay
  prices both exact pending pairs, removes false no-history labels, and leaves unresolved
  neighboring slots unpriced. Broken replays still trigger both blocking findings.
  Population14 rejects the prior saved state on both tours. Reviewed records and
  quarantines are identical apart from population stamps and corresponding hashes.
- Focused Python validation: 110 passed. Web: 375 passed. Ruff, TypeScript, and
  whitespace checks pass; web lint retains nine existing warnings. Full Python
  validation is running. Git history remains at `c4654a4` before publication.

- [x] Full Python suite: 1,882 passed. All planned local checks are complete.
  Newer refresh `35898522932` failed on the same four findings. The verified repair
  is ready for the production rebuild, publication gate, and live serving checks.

### Production review — 2026-09-23 UTC

- [x] All four plan items are complete. Repair `b650a77` deployed successfully through
  refresh `35915327594`. CI passed 1,881 Python tests with one skipped, 375 web tests,
  lint/type checks, static build, and browser smoke checks. The full population14
  rebuild, unchanged integrity gate, accepted publication, Firebase deployment, and
  all 22 live-serving checks succeeded.
- [x] Live health at `2026-09-23T21:15:25Z` is **ok=true**. Accepted release
  `5af00e46-d713-418a-a785-024a1f9c3d2f` contains 466 artifacts. Independently verified
  the manifest digest, both population14 model metadata files, and both public bracket
  digests. The live verifier checked the exact artifact graph and 18 known absent paths.
- [x] The published Hangzhou forecasts price Jie Cui–Adolfo Daniel Vallejo at 18.24%
  for Cui and Fajing Sun–Roman Safiullin at 21.40% for Sun. Browser checks show
  18 / 82 and 21 / 79, with no false no-model-history labels.
- [x] All four data-health alerts (#87–#90) closed through the normal reporter. GitHub
  has no open issues. Synced the workflow's forecast-ledger commit `b351a74` and
  reconciled Git history. Release identities, hashes, forecasts, and validation evidence
  are recorded in `tasks/deploy/2026-09-23-identity-repair.json`.

## Deployment repair — 2026-09-27

Request: fix the deploy. Production HEAD is `6282fd0`. Refresh `36324603903`
failed its integrity gate on China Open WTA draw size 126 and four Jingshan
pending pairs with unresolved player identities. Full-retrain incident #92 also
needs diagnosis. Plan check-in shared before implementation.

- [x] Capture current source evidence and the failed full-retrain traceback; reproduce
  China Open geometry and verify the four proposed identities against provider IDs
  and retained match history.
- [x] Repair the producers and saved-state contract as required; add broken/clean
  incident regressions while preserving the deployment gates.
- [x] Run focused and full validation, inspect the final diff, and reconcile Git history.
- [x] Deploy through the normal workflow; verify accepted live artifacts, affected
  events, full/quick recovery, and alert resolution. Append a review with evidence.

### Diagnosis and local review

- Captured Jingshan matches `184181`, `184178`, `184170`, and `184173` and the
  China Open Wikipedia source. Four reviewed WTA aliases pass `falsify()` against
  103 relevant retained rows. Official WTA IDs are 333741, 321329, 328426, and 324323.
- China Open's source declares 96 entrants, but its 128-position unfinished template
  proves only two byes and names only two players. The producer now preserves the
  declared size on a partial schedule card and withholds unresolved geometry.
  Fully named invalid fields still fail the original integrity gate.
- Full run `36222962228` failed because the independent prediction audit requested
  UTC midnight before a selected WTA state cutoff. Its common context now respects
  both saved cutoffs; direct requests to rewind the predictor remain rejected.
- Population15 rejects the prior predictor on both tours. Reviewed ledger contents
  are identical apart from the population stamp and corresponding hashes.
- Targeted incident/audit/gate validation: 39 passed. Web: 375 passed. Ruff,
  TypeScript, and whitespace checks pass; ESLint retains nine existing warnings.
  Full Python validation is running. Git history remains at `6282fd0` before release.

- [x] Full Python suite: 1,900 passed. All local checks are complete; the normal
  production rebuild, publication gate, and live checks are next.

### Production review — 2026-09-27 UTC

- [x] Repair `c589bcd` deployed successfully through refresh `36326438526`.
  The full rebuild, unchanged integrity gate, accepted publication, data health,
  Firebase deployment, and all 22 live-serving checks passed. Full-path alert #92
  and all nine data-health alerts (#94–#102) closed automatically.
- [x] Independently verified live health **ok=true** at `2026-09-27T15:30:34Z`,
  accepted release `939e04ce-5846-4a0f-9afb-f3fe82d0c435` with 457 artifacts,
  the manifest digest, both population15 model identities, both bracket digests,
  and the WTA tournament digest against the manifest.
- [x] The four Jingshan pairs now have model probabilities. Browser verification
  shows Rajecki–Wang 76/24, Yamaguchi–Zheng 59/41, Wei–Huang 42/58, and
  Yang–Ferro 19/81, without false no-history labels on those matches.
  China Open displays **96 draw** and **draw incomplete**, with title odds withheld.
- [x] CI passed 1,899 Python tests with one skipped, all 375 web tests, lint/type
  checks, static build, and browser smoke checks. Quick-refresh compatibility is
  covered by the shared-producer, cache-normalization, and saved-state tests;
  the verified production run used the required full rebuild.
- [x] Synced forecast-ledger commit `185b52e` and reconciled Git history. No issues
  remain open. Full source, validation, release, hash, and forecast evidence is in
  `tasks/deploy/2026-09-27-repair.json`.

## Deployment repair — 2026-09-29

Request: continue fixing the deployment. HEAD `68771d1`; refresh `36510586478`
fails ATP chronology for edition `2026-2971`. Existing WTA gate alerts #103–#108
identify three unresolved China Open identities. Plan check-in shared before edits.

- [ ] Capture and reconcile source dates/rounds for the ATP inversion and official
  identity evidence for the three WTA pairs; run the alias falsifier.
- [ ] Repair the shared producers/contracts and add broken/clean regression tests.
- [ ] Run appropriate validation, review the diff and reconcile Git history.
- [ ] Deploy normally, verify live output and alert recovery, and append a review.

### Diagnosis and local validation

- [x] Captured two complete San Diego draws (62 rows); the same source ID spans
  January and September. Edition windows preserve dates and membership while
  preventing false cross-edition inversions; genuine internal inversions still fail.
- [x] Verified Sun Xinran, Shao Yushan and Zhu Lin against WTA IDs 335958, 335219,
  317306 and 315 retained source rows. All three pass the alias falsifier.
- [x] Added paired broken/clean producer-to-gate identity replays and captured ATP
  chronology regression. Population16 forces rebuilding stale saved predictors;
  reviewed ledger content remains identical apart from its population stamp.
- [x] Focused validation: 119 passed. Full validation and production verification next.

- [x] Full Python suite: 1,909 passed; web suite: 375 passed; Ruff and whitespace
  checks passed. Full local ATP history (285,578 matches) passes chronology with
  both 31-match San Diego editions retained. Reviewed ledger records/quarantines
  are unchanged. Remote master remains `68771d1` before this deployment.

### Follow-up found during live review — 2026-09-29

The repaired full release passed all 22 live checks and closed #103–#108. Quick
verification run `36529046090` is in progress. Auditing every currently published
WTA entrant against the independent model inventory found one additional reversed
identity: `Qu Yihan` / `Yihan Qu`, WTA 333677. Her current opponent is unresolved,
so the pending-real-pair gate does not yet fire. Re-plan check-in shared before edits.

- [ ] Verify the fourth identity with retained source history and the falsifier;
  capture the unresolved source pair and add an identity normalization regression.
- [ ] Extend the reviewed aliases and population contract, validate, and deploy.
- [ ] Verify the final live release and saved-model quick refresh; append final review.

- [x] The first repaired full deployment `36521026718` and saved-model quick run
  `36529046090` both passed all 22 live checks. All seven original alerts closed.
  Independent hashes and browser checks confirm Sun/Shao/Zhu forecasts.
- [x] Verified Qu against WTA 333677 and three retained lower-tour rows; falsifier
  passes. Audited both tours' active bracket inventories: no other unresolved
  token-equivalent rated identities. Added a typed early identity finding and a
  broken/clean producer replay, preserving genuine newcomer and unknown-opponent
  behavior. Population17 forces the final reviewed-identity rebuild.
- [x] Follow-up focused tests: 259 passed after correcting the regression's optional
  probability-field assertion; Ruff and whitespace checks passed. Full suite running.

- [x] Final full Python suite: 1,913 passed. Ruff and whitespace checks pass.
  Git history reconciled with `e7798f0`. The final follow-up is ready to deploy.

### Source changed during final rebuild — 2026-09-29

Run `36552687009` rebuilt successfully but the publication gate caught a newly
announced China Open pair: Bai Zhuoxuan–Linda Fruhvirtova (#111–#113). The previous
healthy release stayed live. Re-plan check-in shared before further edits.

- [ ] Capture the latest main and qualifying fields; audit all current identity
  candidates, verify them with provider profiles and retained-history falsification.
- [ ] Add reviewed aliases and captured regressions, version the population, validate.
- [ ] Deploy and verify the final full/quick release and live alert recovery.

- [x] Captured the updated source and verified all 12 qualifiers plus two lucky
  losers against the model inventory after the Bai repair. Bai is the sole additional
  required main-draw alias; WTA 327196 and 63 retained rows corroborate it.
  Other audited eliminated/lower-field candidates were not adopted speculatively.
- [x] Added the captured Bai–Fruhvirtova replay; population18 rejects the cached
  population17 predictors. Focused validation: 118 passed; Ruff/whitespace pass.
  Full validation is running.

- [x] Population18 full Python validation: 1,917 passed. Remote history reconciled
  at `cd2d658`; the qualified-entrant repair is ready for guarded deployment.

### Final production review — 2026-09-29 UTC

- [x] All diagnosis, implementation, validation and deployment items above are complete.
  San Diego's two source editions retain all 62 matches with their original dates;
  internal inversions remain blocked. Five reviewed China Open identities resolve
  to model history, including qualifiers announced while rebuilding.
- [x] Final repair `d5113ec` passed full refresh `36576371340`, the integrity gate,
  accepted publication and all 22 live-serving checks. Local Python: 1,917 passed;
  CI: 1,916 passed / one skipped; web: 375 passed. Ruff, type/build checks and browser
  smoke passed; ESLint retained nine existing warnings.
- [x] Both subsequent saved-model quick refreshes succeeded: manually dispatched
  `36588526387` and scheduled `36593920183`. Each passed all 22 live checks.
  All original alerts (#103–#109) and newly caught Bai alerts (#111–#113) closed
  automatically. No issues remain open.
- [x] Independently verified health **ok=true** at `2026-09-29T15:59:41Z`, accepted
  release `d60221d0-c2e0-4c48-a7ec-44a0f88bac05`, 460 artifacts, manifest digest,
  both population18 model identities and public bracket/tournament hashes. This
  snapshot belongs to scheduled quick run `36593920183`, following the manual run.
- [x] Browser checks show Lys–Sun 85/15, Shao–Zakharova 16/84, Parks–Zhu 60/40,
  Dart–Qu 84/16 and Bai–Fruhvirtova 43/57. China Open has 96 entrants. The early
  identity gate now examines named entrants even before their opponents are known.
- [x] Synced ledger commit `15eb2c0` and reconciled Git history. Full source, identity,
  validation and release evidence is in `tasks/deploy/2026-09-29-repair.json`.
  Only the final review documents remain to commit; `tasks/**` is excluded from
  push-triggered production refreshes.

### Latest tournament identity audit — 2026-09-29 evening

- [ ] Capture current ATP/WTA public tournaments, draws and independent model inventories.
- [ ] Compare current source event IDs, names and entrants; review qualifier and unknown-opponent identities.
- [ ] Recheck prior identity repairs, document findings and any limits of verification.

### Tournament audit review — 2026-09-30 UTC

- [x] Captured the accepted 00:51:43Z release and fresh ESPN featured/date feeds.
  Audited five live/upcoming events, 224 first-round entrants, and both independent
  model inventories. Tournament names match ESPN under tour plus event ID.
- [x] Downloaded all five official draws. ATP China Open, Japan Open and Adana
  fields reconcile; shortened ATP PDF labels are not additional identity errors.
- [x] Confirmed one missed identity error: Jingshan's Lu Jia-Jing is official
  Jia-Jing Lu, represented in model history as Jia Jing Lu (59 retained appearances).
  Her R16 against Alexandra Shubladze has no forecast. The gate's whitespace-only
  normalization misses the hyphenated token reversal; this remains unfixed.
- [x] Confirmed a newer China Open replacement: the official 10:31 AM local draw
  lists lucky loser Yexin Ma instead of Mayar Sherif, also observed in fresh ESPN.
  The source revision postdates the accepted release. Ma's two model spellings
  need provider-ID review before merging; passing the falsifier alone is insufficient.
- [x] Confirmed Lin Yujun / Yu Jun Lin refers to the same published slot versus
  Storm Hunter. Neither spelling has model history; no forecast is expected, but
  display naming remains inconsistent. The five prior China Open aliases resolve.
- [x] Git history reconciled at 64828c7. Findings and source hashes saved in
  tasks/deploy/2026-09-30-tournament-audit.json. This was an audit only; no production
  code, aliases, model artifacts, or deployment changed.

### Tournament identity repair — 2026-09-30

- [ ] Corroborate Lu, Ma and Lin with official match/draw evidence; retain source captures.
- [ ] Add direct reviewed aliases, fix hyphen-aware identity validation, and replay
  the new lucky-loser replacement without inventing history for Lin.
- [ ] Version the changed match population, run Python/web checks, and deploy.
- [ ] Verify the live names, replacement and forecasts; check a saved-model refresh
  and append the final review.

- [x] Confirmed Lu via WTA 313225, Ma via current WTA 322417 and the exact official
  Wuhan 2024 RS021 record behind legacy 334089, and newcomer Lin via the same official
  draw slot/opponent and ESPN pairing. Lin has no retained history and stays unpriced.
- [x] Added three direct aliases, shared-name-key gate checks, captured regression
  replays and population19 contracts. The existing withdrawal resolver correctly
  replaces Sherif when the captured Ma–Kudermetova pairing is supplied.
- [x] Focused Python: 278 passed; web: 375 passed; Ruff and whitespace checks passed.
  Fresh source re-audit resolves every current entrant except genuine newcomer Lin.
  Full Python validation is running before the production push.

- [x] Full Python validation: 1,926 passed. Reviewed the final changes against
  64828c7; population19 invalidates the saved predictors so the deployment rebuilds
  before publishing the corrected identities and updated draw.

### Follow-up after publication — 2026-09-30

The full deployment passed, and live checks confirm Lu's repaired forecast and Lin's
consistent no-history label. Independent verification caught Sherif still in the China
Open draw despite the new Ma pairing. Re-plan shared before further implementation.

- [ ] Reproduce the draw acquisition/fallback behavior with the captured replacement.
- [ ] Repair the stale pre-start draw path and add a gate-backed regression.
- [ ] Deploy the follow-up, then verify all three outcomes and saved-model refresh.

- [x] Reproduced the cause: WTA calls China Open BEIJING, eighth among overlapping
  calendar candidates, beyond the six-request bound. Explicit source ID 1020 resolves
  the updated official draw with date evidence and 95/96 current players.
- [x] Added the reviewed locator and pre-start replacement recovery using current
  event-ID-scoped field and scheduled opponent. Absence alone never creates a walkover.
  Extended the schedule gate to catch a new opening-round entrant missing from the draw.
- [x] Producer-level broken/clean replay and negative controls pass: 235 focused
  Python tests, Ruff and whitespace checks. Full Python suite is running.

- [x] Follow-up full Python suite: 1,930 passed. The first release passed all 22
  serving checks and browser verification shows Shubladze–Lu 61/39; Lin remains
  honestly unpriced. Automated ledger e7375ef is the only remote advance. The draw
  follow-up reuses population19 models and is ready for guarded deployment.

### Final tournament repair review — 2026-09-30

- [x] All identity and replacement implementation, validation and deployment items
  above are complete. Identity repair c98b812 rebuilt population19 successfully in
  36663846324. Follow-up d9a87f3 passed saved-model deployment 36668508954 after
  the initial quick verification 36667007430.
- [x] Final local Python: 1,930 passed; final CI: 1,929 passed / one skipped; web:
  375 passed. Ruff, integrity gate and all 22 live-serving checks passed. No alerts
  remain open. Git history reconciled through d9a87f3 and ledger e7375ef.
- [x] Independently verified accepted release b761f9fb-d195-4d2e-9e43-856e4a00e813
  at 2026-09-30T04:53:44Z: 461 artifacts, manifest digest, six public artifact hashes,
  both population19 predictor identities, one Ma model identity and 96 China entrants.
- [x] Browser and JSON checks agree: Shubladze–Jia Jing Lu 61/39, Ye Xin Ma–Polina
  Kudermetova 42/58 in Sherif's former slot, and Yu Jun Lin–Storm Hunter explicitly
  unpriced with no model history. All five previous China Open identity repairs persist.
- [x] Final evidence saved in tasks/deploy/2026-09-30-repair.json. Only review documents
  remain to commit; tasks/** is excluded from push-triggered production refreshes.
- 2026-10-04 deploy repair plan (current round)
  - [ ] Reproduce Suzhou's blocked identities against official sources and retained history; audit current fields and qualifiers.
  - [ ] Add reviewed aliases, advance the predictor population contract, and replay broken/clean captured entrants through the existing gate.
  - [ ] Run validation, deploy, and independently verify the published data and serving checks.

- [x] Confirmed Suzhou's two blocked identities via the official 1147 draw, WTA
  profiles 323087/333415 and 60/5 retained appearances. The existing gate correctly
  blocks all six resulting findings; no invariant relaxation is needed.
- [x] Expanded the pre-rebuild audit to both tours' pending qualifiers. Shanghai
  adds Xiao Linang, Te Rigele and Zhang Tianhui; exact official 5014 qualifying
  pairings and retained IDs X01A/TG30/Z0D1 corroborate 29/105/9 appearances.
- [x] Added all five direct aliases, population20 contracts and captured producer/gate
  replays with known/unknown opponents. Focused final validation: 127 passed.
  Web: 375 passed; lint has nine existing warnings and no errors. Ruff passes.
  Both-tour pending audit now has no unresolved rated-player candidates; Samsun's
  Elvin Egribel remains genuinely absent from the published model inventory.
- [ ] Run the final full suite after the Shanghai additions, then publish and verify.

- [x] Final full Python suite: 1,947 passed. Git history reconciled through d2fbe0e;
  all remote changes since the last repair are automated ledger updates. The five
  reviewed mappings and population20 rebuild are ready for guarded production deploy.

### Final deploy repair review — 2026-10-04

- [x] All items in this round are complete. Repair 0515154 deployed successfully in
  full refresh 37238801743; retained the automated ledger commit be9f08a afterward.
- [x] Local Python: 1,947 passed. CI Python: 1,946 passed / one skipped. Web: 375
  passed. Ruff, build/browser checks, data integrity and all 22 live checks passed.
  An independent rerun of the live-serving suite also passed all 22 checks.
- [x] Verified live release a66981d7-9077-476f-a1e0-9f32c15082dc, generated
  2026-10-04T22:59:44Z: 460 artifacts, matching manifest and six core artifact hashes,
  repair-commit producers, both rebuilt population20 models, and all five identities.
- [x] Browser and JSON agree: Hanyu Guo–Aliona Falei 60/40 (p=.5959), Ruien
  Zhang–Tatiana Prozorova 8/92 (p=.0835); both are model forecasts. All six blocking
  alerts closed. Health is OK, with only the existing informational charting-age note.
- [x] Saved evidence in tasks/deploy/2026-10-04-repair.json and documented the
  both-source-index audit lesson. Git history reconciled through be9f08a; final
  changes are review documents only, excluded from push-triggered refreshes.

### Deployment repair — 2026-10-05

- [ ] Reproduce the Shanghai main-draw identity failure and audit all released draw entrants plus both tours' current source fields.
- [ ] Verify Wu's official identity and retained history; repair the versioned mapping and capture broken/clean gate replays.
- [ ] Diagnose the inaccurate watchdog timestamp, making a tested correction if reproduced.
- [ ] Validate, deploy, verify current public artifacts and forecasts, and reconcile the alerts.

- [x] Verified ATP WB32 against the official Shanghai main-draw slot 3 and retained
  history (371 Yibing Wu / four Wu Yibing appearances); the falsifier accepts the alias.
- [x] Audited six complete official draws, both tour scoreboards and unfinished
  qualifying fields. Wu is the sole unresolved rated identity; Elvin Egribel remains
  an unrated entrant. The full Shanghai replay covers both an unknown opponent and
  a counterfactual rated qualifier while preserving its 96-player/128-position shape.
- [x] Population21 mapping and rebuild contracts added. Focused Python: 132 passed;
  web: 375 passed, zero lint errors / nine existing warnings; Ruff passes.
- [x] Fresh watchdog API lookup correctly returns successful run 37249589100 from
  October 5 00:58 UTC. The reported September 29 timestamp is not reproducible;
  keep the existing reporter and verify it again after production recovery.

- [x] Final full Python suite: 1,952 passed. Final source re-audit has no unresolved
  rated entrants across the six official draws and both tour feeds. Git history
  remains 472d1fe; ready to deploy the population21 repair with all checks green.

### Final deploy repair review — 2026-10-05

- [x] All items in this round are complete. Repair 9cd829f deployed successfully in
  full refresh 37409076707; retained automated ledger commit b1e70fb afterward.
- [x] Local Python: 1,952 passed. CI Python: 1,951 passed / one skipped. Web: 375
  passed. Ruff, build/browser checks, data integrity and all 22 live checks passed.
  An independent live-serving rerun also passed all 22 checks.
- [x] Verified accepted release 1dd37c90-5e9a-4bd6-b8dc-b15ce1216969, generated
  2026-10-06T04:14:12Z: 463 artifacts, matching manifest and six core artifact hashes,
  repair-commit producers, and both rebuilt population21 models.
- [x] Browser and JSON agree: Shanghai's 96-player draw shows Yibing Wu in section
  one beside an unreleased qualifier, correctly unpriced until the opponent is known.
  The repaired identity is in the model inventory; the reversed spelling is absent.
- [x] Identity alert #121 closed automatically. Watchdog rerun 37412943381 passed,
  identified the current successful refresh and closed #122 without a reporter change.
  No open issues remain. Health is OK with only the existing charting-age info note.
- [x] Saved evidence in tasks/deploy/2026-10-05-repair.json. Git history reconciled
  through b1e70fb; final changes are review documents only, excluded from deployment.

### WTA schedule integrity repair — 2026-10-11

- [x] Rechecked remote master, runs, local worktrees and process list; no concurrent
  repair found. Isolated checkout preserves the original DEUCE project.
- [x] Reproduced five Lisboa duplicates from captured ESPN and complete-draw inputs:
  accented/reversed draw names survived raw-string deduplication, then canonical
  prediction and shard identities collided. The existing gate correctly blocked.
- [x] Canonicalize source-pair keys, retain distinct rounds, and enforce one final
  match identity after model-name/round resolution. ESPN keeps date/orientation
  precedence. Added captured producer/shard/gate replay and rematch coverage.
- [x] Verified Mallorca's official 2026 WTA 1128 draw (28 named entrants, October
  12–18, WTA 125) and added a tour/edition-scoped tier fallback for ESPN 1020-2026.
- [ ] Complete both-tour rebuild, full validation, guarded push/deployment and live
  release/forecast/health verification.

- [x] Final local validation: 1,955 Python tests; 375 web tests; Ruff and TypeScript
  pass; web lint has zero errors and nine existing warnings. Captured regression
  failed with 17 rows before repair and passes with all 12 real matches retained.
- [x] Refreshed both source caches locally. Stopped the isolated artifact rebuild
  after the Mac's old predictor envelope required a redundant full retrain; the
  production workflow will validate current cached models and all release gates.
- [x] Git history rechecked through 5c513bb; no intervening remote changes or repair
  runs. Ready for guarded production deployment.

- [x] First repair ce5dced passed CI (1,954 Python passed / one skipped; 375 web)
  and deployed in 38164431594. Independent live checks: 22/22, accepted release
  b7091218-0d30-45cd-b472-7ed9d7546b25 at 18:55:07Z, exact manifest and 18
  current-commit artifact hashes, 60 unique WTA matches, all 12 Lisboa pairs consistent.
  All 29 alerts (#123–151) closed automatically. The longer refresh was confirmed
  to be a parentless full public-graph bootstrap from the failed candidate cache.
- [x] Browser review caught a related Mallorca metadata error after that success:
  the same official draw says Clay, but name-matched historical grass surfaced in
  current forecasts. Added exact tour/edition surface evidence, carried the ID through
  scheduled/live/pre-start/fallback projections, and a blocking public-artifact invariant.
  Captured official-draw producer replay proves the old Grass card is rejected and
  the corrected Clay projection/schedule is retained; other tours/years stay unchanged.
- [ ] Complete follow-up full tests, deploy the Mallorca surface correction and repeat
  live verification before finalizing this repair.

- [x] Follow-up validation: 1,960 Python tests pass; 236 focused tests plus the
  strengthened five-case producer/gate replay pass; Ruff and diff checks pass.
  No frontend code changed; prior 375 web tests and CI browser/build checks passed.

### Final WTA integrity repair verification — 2026-10-11

- [x] Both repair phases complete. Commits ce5dced and 17245ed are pushed; final
  refresh 38166494377 succeeded, including integrity, data health, Firebase deployment
  and workflow reporting. CI: 1,959 Python passed / one skipped; 375 web tests;
  build, browser smoke and all 22 live checks passed.
- [x] Independent live verifier passed 22/22. Accepted release
  45b044ae-b102-49b6-94c5-32b0f20c75aa, generated 2026-10-11T19:29:18Z,
  has a matching manifest and 18 verified core/schedule/evidence artifact hashes,
  all produced by 17245ed. All 60 WTA match IDs are unique; orientation,
  current/history probabilities and bracket parity agree. All 12 Lisboa pairs remain.
- [x] Browser and JSON agree on Mallorca's Clay / WTA 125 metadata and Lisboa's
  12-match schedule. Health is OK with only the existing ATP charting-age info note.
  Issues #123–151 closed automatically; no open issues remain.
- [x] Saved evidence in tasks/deploy/2026-10-11-repair.json. Remote history rechecked
  through 17245ed; original DEUCE checkout and unrelated work remain unchanged.
  Final changes are review documents only, excluded from deployment. No blockers remain.

### Deployment repair — 2026-10-12

- [ ] Reproduce Lisboa's four missing scheduled pairings from current official draw and source evidence; inspect the unclassified WTA rows.
- [ ] Repair the responsible producer with captured broken/clean gate replays, preserving exact event and player identity rules.
- [ ] Run appropriate validation, deploy, verify the public bracket and forecasts, and record the final health review.

- [x] Captured Lisboa's full 32-slot cached draw, official 1168 PDF and current
  ESPN fields, schedules and results. Both draw sources still have four placeholders;
  exact R32 opponent evidence seats Lollia, Feistel, Serban and Nagy without results.
- [x] Added round-preserving, exact-event scheduled seating to live and pre-start
  projections, with one-to-one ambiguity guards and no bye/result invention. The
  pre-start path now shares existing event-field name reconciliation with the live path.
- [x] Traced the five unclassified rows to Mallorca's first results. Reused its
  committed WTA 125 edition review in ingestion; all five remain policy-excluded.
- [x] Captured producer/gate and scope tests pass (33 focused checks); 375 web tests
  pass and Ruff is clean. Both-tour current/upcoming field audit has no unresolved
  rated candidates; Rovereto's Gaia Maduzzi is absent from the model inventory.
- [ ] Finish full tests, publish and independently verify the repaired release.

- [x] Final local suite: 1,969 Python tests passed; 33 focused regression checks,
  375 web tests, Ruff and diff checks pass. Git history remains c930d74. Ready for
  guarded deployment; the existing integrity gate remains unchanged and enforced.

### Final deployment repair review — 2026-10-12

- [x] All items in this round are complete. Commit 4487cce deployed successfully in
  run 38293630471. The quick path regenerated the full public graph because the
  failed candidate cache had no accepted parent; the saved model population remains 21.
- [x] Local Python: 1,969 passed; 33 focused regressions; 375 web tests. CI Python:
  1,968 passed / one skipped; 375 web tests. Ruff, build/browser checks, integrity
  and all 22 live checks pass. Independent live verification also passed 22/22.
- [x] Verified accepted release 5efbb244-fd5a-4be3-9c55-249ffd3280d9, generated
  2026-10-12T19:12:06Z: 457 artifacts, matching manifest and ten core/schedule/evidence
  hashes, all produced by 4487cce. Lisboa's four restored R32 matches have matching
  oriented bracket/schedule probabilities and unique match/evidence identities.
- [x] Browser sections one and two confirm Semenistaja–Lollia 54/46,
  Feistel–Maristany 25/75, Freitas–Serban 22/78 and Nagy–Janicijevic 54/46.
  Mallorca remains Clay / WTA 125; no unclassified WTA live rows remain.
- [x] All five alerts (#59, #152–155) closed automatically; no open issues remain.
  Health is OK with only the existing ATP charting-age information note.
- [x] Saved final evidence in tasks/deploy/2026-10-12-repair.json. Git history
  reconciled through 4487cce; final changes are review documents only and do not
  trigger another deployment. No blockers remain.

### Current tournament audit — 2026-10-12

- [ ] Compare freshly captured ATP/WTA fields, qualifying entrants, schedules and results against the accepted public release by exact event ID.
- [ ] Cross-check released official draws and event metadata; review every named entrant against the saved model inventory and inspect match/result parity.
- [ ] Run live serving checks and record findings, including any genuine no-history players or source freshness differences.

Read-only audit check-in: inspect all five current events and their available official draws before proposing any implementation change.

### Audit follow-up: Shanghai walkover score — 2026-10-12

- [ ] Preserve ESPN's explicit walkover status as W/O during ingestion and prevent missing-score sentinels from appearing in brackets.
- [ ] Replay the captured de Minaur–Molcan result through the bracket producer; extend the pre-upload gate to reject invalid score text and priced walkovers.
- [ ] Validate and publish the correction, then rerun the tournament audit and live checks.

Check-in: the independent audit found an explicit ESPN STATUS_WALKOVER rendered as the literal string nan and assigned retrospective odds. The existing score parser already treats a missing numeric score as a walkover, so preserving W/O repairs published semantics without changing the model population policy.

### Tournament audit and result-status repair review — 2026-10-12

- [x] Reconciled all 248 named main-draw entrants in Shanghai (96), Wuhan (56), Mallorca,
  Rovereto and Lisboa (32 each) against newly downloaded official draws and both ESPN
  tour indexes. All official ordered seats match after existing name reconciliation.
- [x] Compared all published upcoming pairs and completed source results: no missing,
  duplicate or wrong-opponent pairs; one Rovereto result (Bronzetti–Barthel) completed
  after the accepted snapshot. All four Lisboa qualifier seats are now also confirmed
  by the updated official PDF. Surfaces and tournament tiers match official evidence.
- [x] Gaia Maduzzi is the sole unrated main-draw entrant, correctly named and already
  eliminated. Li Zongyu/Zongyu Li is an eliminated qualifying entrant, not a live
  main-draw identity gap; no unverified aliases were added.
- [x] Found and repaired an explicit Shanghai walkover rendered as `nan` with odds;
  preserved source retirement markers for Shanghai and Wuhan. Added typed blocking
  score/walkover invariants plus captured source → CSV → bracket/gate regression tests.
- [x] Full local Python suite: 1,983 passed. Final explicit retirement handling passes
  the targeted source/bracket regression suite. Pre-change public serving: 22/22 pass.
- [ ] Publish and verify corrected scores, refreshed matches and final live integrity.

History reconciled through 490dfb7 before this review. The repair changes source result
labels and presentation validation; no player aliases, dependencies or population policy change.

### Final tournament audit verification — 2026-10-12

- [x] All audit and repair items in this round are complete. Commit 27f07eb deployed
  successfully in run 38302239863, completed at 20:30:16Z. CI: 1,982 Python passed /
  one skipped, 375 web tests, lint, build/types/browser smoke and 22 live checks passed.
- [x] Independent live checks passed 22/22. Fresh accepted release
  5635138f-f135-42f7-9456-bbfd6bf63d9d, generated at 20:28:04Z, contains 457 artifacts;
  manifest and 18 core/schedule/evidence files matched their hashes and byte lengths.
- [x] Repeated the complete source-to-public audit: all 248 entrants, 62 scheduled
  matches and 106 completed results agree across Shanghai, Wuhan, Mallorca, Rovereto
  and Lisboa. All five official ordered draws match; no missing/duplicate opponents,
  wrong winners, score discrepancies, stale results or newly pending unmatched pairs.
- [x] Browser confirms Shanghai's de Minaur–Molcan W/O with no odds, Mannarino–Basilashvili
  6-3 2-2 RET, and Wuhan's Tauson–Bouzkova 6-1 2-0 RET. Bronzetti–Barthel is now correctly
  completed in Rovereto. Gaia Maduzzi remains correctly named with no model history.
- [x] Health is OK, with only the existing informational ATP charting-age note; no open
  issues remain. Saved before/after evidence in tasks/deploy/2026-10-12-tournament-audit.json.
  History reconciled through 27f07eb. Final changes are audit documents only.

### Automatic source-to-release tournament checks — 2026-10-12

- [ ] Persist an independent same-acquisition ESPN source witness for both tours, retaining raw names, competition rounds, winners and result status.
- [ ] Extend output_findings() to compare current source entrants, pairings, results and outcome markers with the candidate release by exact event ID; check cached draw entrants and duplicate identities while preserving genuine no-history players and qualifying scope.
- [ ] Add captured broken/clean replays, missing/corrupt/stale witness checks and acquisition/workflow coverage; validate the current five-event release, then publish and verify the guarded deployment.

Implementation check-in: add source-backed invariants to the existing pre-upload gate, which already runs before publishing in both modes. Reuse the acquisition snapshot used by the build so matches that finish during a rebuild do not create false mismatches. No automatic identity merges or tournament-name joins.

### Automatic tournament checks — implementation review, 2026-10-12

- [x] Preserve raw ESPN events before ingestion and bind their SHA-256/acquisition
  timestamp to the acquisition receipt and exported metadata. Missing, corrupt,
  stale or mixed-generation snapshots produce blocking typed findings.
- [x] Compare exact event IDs, entrants, cached ordered seats, source pairings and
  rounds, winners, set scores and explicit W/O/RET outcomes. Check unresolved rated
  name variants among main-draw and still-eligible qualifying players while allowing
  genuine newcomers and excluding eliminated qualifying-only names.
- [x] Captured Shanghai regressions include errors shared by schedule and bracket,
  plus acquisition, reader, cache ordering and both-mode workflow coverage. Adapted
  historical replay fixtures to supply isolated same-generation source contracts.
- [x] Current five-event public snapshot passes the independent source comparison
  for both tours. Final full local Python suite: 2,014 passed; focused health/live
  checks: 280 passed. Ruff and whitespace checks pass.
- [ ] Publish and verify the first deployment with the mandatory source audit.

History reconciled through 13587db. No identity aliases, model policy or dependencies
changed. The pre-upload gate blocks publication; the previous accepted release stays
live on failure. Existing post-deploy checks continue to validate serving integrity.

### Source audit first-run findings — revised plan, 2026-10-12

- [x] Run 38306813927 blocked publication on three genuine China Open RET omissions.
  The current result mirror uses an event-start date and omits retirement labels;
  its preferred rows overwrite the explicit outcome in the ESPN result copy.
- [ ] Preserve explicit live outcome labels across source preference only for a
  unique exact pair/round/games bucket inside the independently recorded event bounds.
  Keep existing score detail and statistics; refuse conflicting IDs and rematches.
- [ ] Replay the three captured provider/mirror pairs, extend negative cases, run
  regression checks and verify the guarded deployment succeeds without weakening the gate.

### China Open source-preference repair review — 2026-10-12

- [x] Captured the original ESPN China Open singles event and the mirror's three
  unlabeled, event-start-dated result rows. Their set scores and winners agree.
- [x] Preserve the explicit outcome across existing duplicate selection only with
  unique source copies, matching result keys, consistent event ID and independently
  bounded dates. Keep tiebreak details; cache fingerprints now include event evidence.
- [x] Captured broken bracket yields exactly three outcome findings; the real merge
  repairs all three and clears the unchanged source audit. Seven focused tests pass,
  including walkover carry-through and ambiguous/conflicting-match refusals. Full
  Python regression run: 2,020 passed; Ruff and whitespace checks pass.
- [ ] Redeploy and verify the mandatory audit and live serving checks.

History reconciled through 35fb95a. The first guarded deployment correctly left the
previous release live. This fixes result-label provenance; the gate remains strict.

### Completed-bracket audit scope — 2026-10-13 UTC

- [ ] Keep checking every published bracket still present in the provider snapshot,
  including completed events. An intervening scheduled run after UTC midnight exposed
  that a calendar-only audit scope could age the China Open findings out before repair.
- [ ] Add a next-day broken replay, validate both active and completed source comparisons,
  and verify the final deployment and the three corrected China Open labels.

Check-in: extend the same invariant across the retained source window rather than let
the date transition resolve a still-published mismatch.

- [x] Published completed brackets now remain in audit scope while their provider
  witness is available. The next-day China Open regression still reports the same
  three broken labels; the repaired merge clears them. All 260 health/outcome tests
  pass, as do Ruff and whitespace checks. The full captured WTA window exposes only
  those three known repair targets. History reconciled through 87f18c9.

### Outcome cache dependency refinement — 2026-10-13 UTC

- [ ] Fingerprint the exact event-bound evidence consumed by outcome reconciliation,
  excluding volatile registry observation timestamps so unchanged hourly data can
  reuse normalized results. Test timestamp stability and bound-change invalidation.
- [ ] Verify the final combined deployment after the serialized repair run completes.

Check-in: the new registry dependency must invalidate on changed edition evidence,
not on each acquisition's lastSeen update. This preserves the existing cache contract.

- [x] The fingerprint now includes only event start/end evidence, using the same
  bounds reader as reconciliation. All 12 cache/outcome tests pass, including unchanged
  observation times and changed event bounds; Ruff and whitespace checks pass.
  History reconciled through 3d77f23. Final deployment verification remains pending.

### Automatic tournament audit — final deployment review, 2026-10-13 UTC

- [x] All items in the automatic-check, outcome repair, completed-bracket scope and
  cache-dependency rounds are complete. Final production commit c2357b7 passed run
  38332304584, completed at 01:54:23Z. Both quick/full paths share the mandatory gate.
- [x] Final local Python suite: 2,023 passed. CI: 2,022 passed / one skipped, 375 web
  tests, lint, type/build/browser checks and 22/22 live serving checks passed. The
  unchanged gate rejected the three real China Open omissions before the repair.
- [x] Independent serving verification passed 22/22 against the exact accepted
  release 872a18d7-073c-4cd7-8d29-045f003ad810, generated at 01:52:25Z. Health is OK,
  both tour metadata hashes match the 457-artifact manifest, and both carry bound
  source-audit proofs from this acquisition. No open issues remain.
- [x] Live China Open labels are now Sun–Lys 6-1 3-0 RET, Kraus–Potapova 4-1 RET and
  Zheng–Kalinskaya 6-7(4) 6-4 3-0 RET. Completed brackets remain checked after the
  date rolls over while the provider continues to witness their results.
- [x] Saved final evidence in tasks/deploy/2026-10-13-source-audit.json. History
  reconciled through c2357b7 before this review. Remaining changes are records only.

### Recurring Shanghai result-chain failure — 2026-10-17

- [ ] Capture failed/recovered run evidence and reproduce the recurring Shanghai chain loss through the real producer.
- [ ] Repair the shared cause, preserving strict source checks, and add regression coverage for repeated refreshes and unaffected matches.
- [ ] Run required validation, deploy the repair, and verify the live release and next-refresh behavior.
- [ ] Record the root cause, evidence, review and lesson.

Check-in: investigate why the same results disappear and recover without a code change; a green later run alone does not establish that the recurrence is fixed. Repository history reconciled through e2d9369.

### Shanghai recurrence diagnosis and repair checkpoint — 2026-10-17

- [x] Reproduced the failure and apparent recovery through real merge/build entry points:
  a mirror-newer snapshot loses the Bu–Van Assche result plus four downstream results;
  adding the observed ESPN semifinals reverses source-group recency and hides the loss.
- [x] Reviewed Bu Yunchaokete → Yunchaokete Bu against ATP Y09V, both official name orders,
  435 retained source rows, and the identity falsifier. The explicit alias applies at
  shared ingest; population 22 invalidates saved predictors, with ledger metadata/hashes
  migrated without changing reviewed result evidence.
- [x] Extended source identity checks to rated/rated token-order splits. Added a captured
  replay covering both recency states, repeated repaired refreshes, complete bracket
  comparisons against the unchanged result gate, and raw-history falsification.
- [ ] Complete full validation and production verification. History reconciled through
  e2d9369; the previous claim of recovery did not establish a permanent repair.

- [x] Validation: 2,029 Python tests passed in 201s; repository Ruff and whitespace
  checks pass. Live ATP/WTA main-field inventory scan finds no other unreviewed token
  reorderings. Both ledgers differ only in populationVersion. Deployment follows.

### Shanghai recurrence repair — final review, 2026-10-17

- [x] All items in this repair round are complete. Repair commit 4ba5006 passed full
  production run 39051071900 and the already-queued scheduled quick run 39052916234.
- [x] CI passed 2,028 Python tests / one skip, 375 web tests, lint, type checks,
  build and browser checks. Local Python: 2,029 passed. The full and quick runs both
  passed the unchanged match-result integrity checks plus the extended identity gate.
- [x] Independent full-release verification passed 22/22; both deployments' live
  verifiers passed 22/22. The quick run hit both normalized caches, reused the same
  rebuilt ATP/WTA models, and published a new accepted generation at 17:39:17Z.
- [x] The final live inventory contains Yunchaokete Bu once, without Bu Yunchaokete;
  both model/data populations are 22. Verified the five formerly lost results
  (Bu–Van Assche and Ruud–Bu/Tien/Auger-Aliassime/Jodar), plus Jodar–Medvedev, with
  correct winners and scores. No open deployment/data-health alerts remain.
- [x] Evidence saved in tasks/deploy/2026-10-17-shanghai-identity-repair.json.
  History reconciled through 5e603a7 before this review; remaining changes are records only.

### Duplicate Lyon discovery blocks deployment — 2026-10-18

- [ ] Replay the current provider snapshot and retained registry/cache to establish why ESPN 110-2026 loses its draw to the empty 452-2026 listing.
- [ ] Repair discovery and cache recovery using explicit event evidence; preserve duplicate-source quarantine and add captured producer/gate regressions for both listing orders and repeated refreshes.
- [ ] Run validation, deliberately deploy, verify accepted live artifacts, and record the review and lesson.

Check-in: latest failed run 39168255062 quarantines one Wikipedia draw attached to IDs 110-2026 and 452-2026. The current source has real singles competitions under 110 and no groupings under 452. Investigate name-keyed discovery and registry backfill before changing attachment behavior; keep the independent missing-event gate strict. History reconciled through 8712a2a.

### Lyon discovery repair checkpoint — 2026-10-18

- [x] Replayed the pre-repair discovery function against the captured current source,
  actual Wikipedia draw and retained registry: it attaches the draw to 110 and 452,
  quarantines both, and produces the exact `output.source_audit.event_missing` failure.
- [x] Discovery now tracks all observed IDs, selects singles-bearing metadata before
  empty same-name listings, rejects cross-ID field/cache name fallbacks, and requires
  provider/field evidence before registry recovery. The missing-event gate is unchanged.
- [x] Captured regressions cover both listing orders, empty-listing disappearance,
  wrongly warmed caches, repeated refreshes, valid field-backed recovery, and a
  populated conflicting ID that must still fail the gate. Full validation is running.
- [ ] Complete deployment and independent live verification. History reconciled through
  8712a2a; current tests and source evidence are in test_health_lyon_discovery.py and
  fixtures/lyon_duplicate_listing_20261018.json.

- [x] Local validation passed: 2,041 full-suite tests; after restricting metadata
  preference to the exact same calendar window, all 57 focused tests passed (including
  the additional different-edition control). Repository Ruff and whitespace checks pass.
  No model population or prediction-state contract changed. Deployment follows.

### Lyon discovery repair — final review, 2026-10-18

- [x] All items in this repair round are complete. Repair eb9eef4 passed production
  run 39172869005; the quick refresh retained the real Lyon draw without a duplicate
  attachment, and the unchanged pre-deploy integrity gate passed at 22:44:39Z.
- [x] CI passed 2,041 Python tests / one skip, 375 web tests, lint, type checks,
  build and browser checks. CI and independent live verification both passed 22/22.
- [x] Independently verified accepted release 7cd72017-748e-425d-9248-2b3c45db08af,
  generated 22:44:54Z: Lyon appears once as ESPN 110-2026, with its 28-player draw
  and all eight scheduled matches joined to the bracket. Empty ID 452-2026 is absent.
- [x] Compared the live publication against the separately captured Lyon provider
  snapshot through the source audit: no findings. The health alert closed, and no
  open issues remain. Cold/warm and repeated refresh behavior is covered by regression.
- [x] Saved evidence in tasks/deploy/2026-10-18-lyon-discovery-repair.json and recorded
  the discovery/backfill lesson. History reconciled through eb9eef4 before this review;
  remaining changes are records only.

### Guangzhou qualifying identity blocks deployment — 2026-10-23

- [ ] Capture the failing qualifier and review both Wong name orders against official identity and retained match history.
- [ ] Repair the shared identity mapping, invalidate affected saved model state as required, and add broken/clean source-gate and ingestion regressions.
- [ ] Run validation, deploy, verify the accepted live release, and record the review; preserve the separate ATP model-drift advisory.

Check-in: latest run 39961633595 blocks on WTA `output.source_audit.player_identity_unresolved`, event 232-2026. ATP forecast drift is a warning, explicitly nonblocking in both the data gate and the serving verifier. Review the alias rather than weakening either gate or changing model parameters. History reconciled through cc131c3.

### Guangzhou identity repair checkpoint — 2026-10-23

- [x] Official WTA 326723 plus the identical Morvayova–Wong Hong Kong 2025 result
  corroborate both names; 17 captured source rows pass the alias falsifier. The real
  merge drops exactly one duplicate and preserves every other captured result.
- [x] Added the reviewed alias, advanced population 23, migrated only ledger metadata
  and hashes, and added source-gate/merge/stale-predictor regressions. 121 focused tests pass.
- [ ] Extend the weekly proposer's deterministic candidate scan to exact token reorderings;
  preserve model adjudication, match-evidence falsification, and separation from the pipeline.
- [ ] Complete full validation and deployment verification, keeping the ATP drift warning.

Check-in: the proposer's near-name predicate omits the same-token/different-order shape
that the production gate already detects. Add candidate discovery and rejection controls,
not automatic merging. History reconciled through cc131c3.

- [x] Validation: 2,050 Python tests passed; the final scanner implementation also
  passed all 39 focused proposer/Guangzhou tests. Repository Ruff and whitespace
  checks pass. Both tours' current/future calendars and retained published brackets
  have no unresolved token-order identities with the repair. Reviewed ledger payloads
  differ only in populationVersion. Deployment follows and requires a full rebuild.

### Deployment setup replan — 2026-10-23

- [x] Repair 7f93aeb passed Python CI; web tests, lint, types and static build passed.
- [ ] Browser runtime installation in run 39969403010 remains in progress after more
  than eight minutes, and neither the logs API nor the signed-out browser exposes its
  live output. Stop this pre-publication attempt to collect logs, diagnose the setup
  delay, and rerun all required affected checks before production work continues.

- [x] Retrieved the stopped browser job log: Ubuntu's Azure mirror was downloading
  packages at roughly 40 KB/s, with continuing progress. It was slow, not stalled;
  cancellation based on the unchanged stage alone was premature. No application or
  browser test had failed. Retrying affected jobs on a fresh runner with checks unchanged.

### Guangzhou release verification checkpoint — 2026-10-23

- [x] Repair 7f93aeb rebuilt both tours at population 23. Run 39969403010 attempt 2
  passed the data gate, published accepted release 7986b13f-4782-4e83-b9fc-512a119d797d
  at 15:07:47Z, and passed all 22 CI and independent live checks. The live WTA model
  contains Hong Yi Cody Wong once and no separate Wong Hong Yi Cody. No health errors remain.
- [x] Identity issue #172 and retry setup issue #173 closed. The full run's final status
  is failure solely because the existing reporter intentionally reds full runs with any
  active warning, including ATP forecast drift #170. Preserve that alert policy.
- [ ] Verify a normal quick refresh using the rebuilt saved models, then record the
  final release and checks. History reconciled through automatic forecast-log commit 8570d54.

Check-in: verify warm-state recurrence and the normal refresh path without changing
forecast thresholds, model parameters, or the reporter's documented full-run policy.

### Guangzhou identity repair — final review, 2026-10-23

- [x] All repair and verification items in this round are complete. The full rebuild
  published the corrected data; normal refresh 39976072659 then completed successfully
  using those saved models, with both population versions at 23 and unchanged training timestamps.
- [x] Final accepted release 3cc6083a-f0fa-4a77-a7a4-177320ea42cc, generated 15:16:03Z,
  passed the pre-upload gate and all 22 CI / 22 independent live checks. The canonical
  WTA identity occurs once; the reordered variant is absent. No health errors remain.
- [x] Validation: 2,050 local Python tests; final focused 39; CI 2,049 Python tests
  passed / one skipped; 375 web tests, lint, types, build and browser checks passed.
- [x] Issues #172 and #173 closed. Existing ATP forecast-drift warning #170 remains
  open and visible. Full-run reporting still deliberately returns failure for that
  warning; the subsequent normal refresh is green. No thresholds or alert policy changed.
- [x] Candidate discovery now covers exact name-token reorderings, with adjudication
  and evidence-based rejection retained. Saved fixture and regressions cover the gate,
  duplicate-result merge, repeat ingestion, and stale model rejection.
- [x] Evidence saved in tasks/deploy/2026-10-23-guangzhou-identity-repair.json. History
  reconciled through 8570d54; remaining changes are verification records and lessons only.

### Valle D'Aosta qualifying identity repair — 2026-10-25

- [x] Confirmed clean Mac checkout, fast-forwarded the sole remote ledger commit,
  and verified issue #174 remains open. Run 40146352944 blocks publication on WTA
  `output.source_audit.player_identity_unresolved` for ESPN 1081-2026 / Li Zongyu.
- [x] ESPN athlete 13680 and WTA 331259 share first/last names and 2003-05-27 DOB;
  ESPN's 2023 Ningbo loss to Xiaodi You, 6-3 7-5, exactly matches retained WTA history.
  Captured the pending qualifier, both identity records and all 11 retained appearances.
- [x] Added only the reviewed Li Zongyu -> Zongyu Li alias; advanced population 24,
  migrated reviewed-ledger version metadata/hashes without changing their records,
  and extended stale-predictor rejection to population 23. Integrity gates are unchanged.
- [x] Regression replays block the original source with one or both identities rated,
  pass after review, retain all history, collapse a cached reordered duplicate, and
  repeat identically. The full captured ESPN event also clears the original identity
  finding against the live model inventory after the alias.
- [x] Local validation: 2,056 full Python tests; 194 focused tests; four final hermetic
  incident tests; 37 alias/population checks; 375 web tests; Ruff, whitespace, web lint
  (nine existing warnings) and TypeScript passed. No local tests failed or skipped.
- [ ] Commit/push through the existing workflow, verify exact-commit CI and the
  accepted live release, then observe a normal refresh reusing rebuilt predictors.

History reconciled through 11ff728 before this checkpoint. Scope is #174 only;
#171 cache export remains untouched and #170 drift diagnostics/tuning remain out of scope.

### Paris special-exempt draw repair (2026-10-31)

- [x] Traced latest open issue #185 to refresh 41206623263: acquisition and quick export
  succeeded, then six Paris 13-2026 findings blocked publication. Issue #179 records eight
  repeated `Qualifier / Special Exempt` labels; #178/#180 report 56 slots versus 49 entrants,
  and #182–184 report missing Gea–Struff pairing/entrant evidence.
- [x] Extended the shared Python/browser vocabulary for Q/SE and added collision-free,
  repeatable placeholder numbering at the warm-cache boundary. Existing unique numbered
  seats, real names, byes, seeds and acquisition timestamps remain intact.
- [x] Reconstructed the incident geometry from the later official Paris PDF and issue
  evidence, explicitly documenting that the original failing acquisition is unavailable.
  Replaying the previous classifier reproduces all six blockers. Cold/warm and pre-start/live
  repaired replays preserve 56 entrants, eight byes, the exact Gea–Struff seat and pending price,
  and distinct unresolved opponents. No gate, model parameter or population version changed.
- [x] Four producer/gate incident replays, participant/cache checks, 375 web tests, TypeScript
  and Ruff passed. Web lint passes with nine existing warnings. The production build cannot
  fetch Google Fonts from this restricted environment; no application compile error reported.
- [ ] Full Python suite is running. Production deployment/recovery has not been verified.

History reconciled through 812ca03 before this entry. Scope is the Paris blocker behind #185;
existing WTA identity and odds-coverage incidents remain separate.

### Paris repair validation complete (2026-10-31)

- [x] Full Python suite completed: 2,063 passed in 228.46 seconds. Four final focused
  incident replays also pass after extending the fixture to audit every tournament,
  bracket and independent-source finding. Fixture field-overlap evidence is computed
  using the official resolver rather than bypassing the provenance gate.
- [x] Code and regression work is complete locally. Validation also includes 375 web
  tests, TypeScript, Ruff and web lint with nine existing warnings. Production build
  remains blocked on unavailable Google Fonts network access. No push or deployment
  was performed, so #185 recovery is not claimed. Local history remains 812ca03.

### Paris repair deployment — 2026-10-31

- [ ] Reconcile the remote head and pending repair, confirm recorded validation,
  and run the final focused regressions and whitespace checks.
- [ ] Commit the reviewed repair and push master to trigger the production refresh.
- [ ] Verify exact-commit CI, the accepted Firebase release and live serving checks;
  append the final deployment review and any remaining findings.

Check-in: the user explicitly requested pushing the current changes and redeploying.
Use the existing production workflow and preserve both deployment gates. History
reconciled through 812ca03 before this deployment round.

Deployment preflight: all 61 focused Python tests and 26 bracket tests pass; whitespace
checks are clean. Remote history through 4e45445 contains six automatic ledger-only
commits, with no overlap with the repair. Fast-forward before committing. The latest
scheduled refresh is already green (41230174924); still verify the repair's own push
run and live release before claiming this deployment complete.

### Paris repair deployment — final review, 2026-10-31

- [x] Reconciled the six automatic ledger commits through 4e45445, committed repair
  00bc75b and pushed master. Exact-commit refresh 41232082232 completed successfully;
  Python, web, refresh and terminal workflow-health jobs are all green.
- [x] CI passed 2,064 Python tests (one skipped), 375 web tests, lint, TypeScript,
  static export and real-browser smoke checks. Deployment preflight also passed
  61 focused Python tests, 26 bracket tests and whitespace checks.
- [x] The unchanged pre-upload gate passed. Firebase published accepted release
  12995af9-09e0-472e-9e5e-db00835c4507, generated 2026-10-31T19:12:03Z.
  CI and independent live verification each passed all 22 checks, including the exact
  473-artifact graph and 22 known-absent paths. Live health is ok, with no errors or
  warnings; the existing volunteer-charting coverage note is informational.
- [x] Independent live Paris inspection joins on 13-2026 and confirms one event,
  56 distinct entrants, 64 bracket slots, eight byes, and the opening-round Struff–Gea
  pairing with model probability 0.3444 for Struff. No raw Q/SE label remains.
- [x] Evidence saved in tasks/deploy/2026-10-31-paris-draw-repair.json. Deployment
  work is complete; this review/evidence update is documentation only. History was
  re-read and reconciled through 00bc75b before finalizing this record.

### Post-deploy GitHub issue reconciliation — 2026-10-31

- [ ] Read the open issue inventory and compare each claimed failure with the exact
  deployed repair, authoritative health report and successful workflow evidence.
- [ ] Close only issues whose resolution is supported by that evidence; preserve
  unrelated incidents and distinguish recoveries that predate this deployment.
- [ ] Verify final GitHub states and append the review with links and reasons.

Check-in: the user explicitly requested reviewing open issues and closing those
resolved by this deploy. Issue-state updates are authorized; no comments or messages
will be sent without approval of a finished draft. History reconciled through dbfa8f3.

### Post-deploy GitHub issue reconciliation — final review, 2026-10-31

- [x] Reviewed the complete open inventory through both the connector and direct GitHub
  issue listing: only #185 remained open. Its 38-hour liveness claim is superseded by
  successful refresh 41232082232, completed 19:14:24Z, within the watchdog's 26-hour window.
- [x] Closed #185 as completed at 20:04:27Z and read back the GitHub closure receipt.
  Live health still reports accepted release 12995af9-09e0-472e-9e5e-db00835c4507,
  ok=true, with no warning/error findings. No issue comments were sent.
- [x] Paris draw findings #178, #179, #180, #182, #183 and #184 were already closed
  automatically at 18:57–18:58Z, before repair deployment 41232082232. The unrelated
  market-coverage issue #181 was also already closed; no closure is attributed to this repair.
- [x] Final direct GitHub inventory contains zero open issues. Evidence is appended to
  tasks/deploy/2026-10-31-paris-draw-repair.json. Git history was re-read through dbfa8f3
  before finalizing this review; this update changes documentation only.

### Angola official-draw locator repair — 2026-11-01

- [x] Confirmed a clean master at 243d8b8, no competing active repair and no pending
  user changes. Issue #186 and run 41328275195 show exactly one pre-publication
  source-audit blocker, espn:1082-2026; the existing gate prevented deployment.
- [x] Independently captured ESPN's Angola event and WTA's nearby calendar. Official
  LUANDA 125 id 1176 is candidate ten, outside the six-PDF request budget. The PDF
  spans Nov 1–8, agrees with all 28 named ESPN entrants and has four distinct qualifier
  seats. SHA256: ec4f5be4376b8ca028cf3beaf15f8fb35c970390a9ca51e14f70ee1d1131700a.
- [x] Added only the reviewed 1082-2026 -> 1176 source locator, retaining all date,
  player, identity and publication checks. Captured broken/clean replays exercise
  acquisition, registry persistence, repeat refresh, pre-start card generation and
  the unchanged output gate; wrong-date and unrelated-field PDFs remain rejected.
- [ ] Complete validation, recheck concurrent changes, commit and push the narrow repair.
- [ ] Verify exact-commit CI, accepted release data, live Angola bracket and live checks.

Check-in: the standing personal-Gmail failure trigger authorizes repair, testing,
commit, push and deployment. This round covers #186 only; the withdrawn WTA patch,
restricted investigations, cache exports and odds repairs remain outside scope.
Git history reconciled through 243d8b8 before recording this round.

Angola pre-push review: all 2,069 Python tests pass locally (none skipped), including
the four incident replays; the focused draw/discovery set passes all 31 tests. Ruff,
375 web tests, TypeScript and whitespace checks pass. Web lint exits successfully
with nine pre-existing warnings. Build and real-browser smoke remain for CI. A fresh
fetch still shows master and origin/master at 243d8b8, and no other active DEUCE repair
or user changes were found. The staged repair contains no player-identity edits,
workflow/gate changes, cache exports or odds work.

### Angola official-draw locator repair — final review, 2026-11-01

- [x] Committed and pushed repair 7abcb4fa12e38ea152b70692883f5d6b5279157b.
  Remote master was read back at that exact SHA. No other repair was active and no
  user changes were overwritten. Exact-commit refresh 41331854783 succeeded,
  including both test jobs, refresh and terminal workflow-health reporting.
- [x] CI passed 2,068 Python tests with one macOS /tmp-alias test skipped on Linux;
  375 web tests, Ruff, web lint, TypeScript, static build and real-browser smoke passed.
  Local Python passed all 2,069 tests. Web lint retains nine existing warnings.
  This was the normal quick refresh; full retraining and the raw release snapshot
  were skipped by the existing workflow policy. No manual workflow rerun was started.
- [x] The unchanged integrity gate passed and accepted release
  1d634220-ce80-45cc-b576-9b60c0fc8244, generated 2026-11-01T17:56:12Z, was published
  to https://deuce-forecast.web.app. Both CI and independent live verification passed
  all 22 checks: 462 exact accepted artifacts and 22 known-absent paths. Live health
  is ok with no warnings/errors; only the existing volunteer-charting info remains.
- [x] Independent live inspection confirms one upcoming Angola card keyed 1082-2026,
  Hard / WTA 125, a real 32-position bracket from WTA 1176, all 28 named entrants
  in their captured official seats, four distinct qualifier seats, and no main-draw
  results invented from qualifying. Issue #186 was automatically closed as completed
  at 17:58:10Z by the existing reporter.
- [x] The same reporter also auto-closed old notices #176/#181. No odds code, data
  repair, cache export or manual issue mutation was performed; those automatic
  closures are not evidence that this patch repaired historical odds acquisition.
- [x] Evidence saved in tasks/deploy/2026-11-01-angola-draw-repair.json. History was
  re-read through 7abcb4f before this review. Keep this documentation-only receipt
  local so it does not start another production deployment; the repair itself is
  already pushed, deployed and verified. No deployment blocker remains.

### WTA 1007-2026 blocked deployment repair — 2026-11-03

- [x] Identify the latest failed refresh and distinguish publication failure from
  live-serving failure. Run 41688347340 at remote master 3dd412d stopped at the
  pre-upload integrity gate with four WTA 1007-2026 result/progression blockers;
  deployment was skipped and the last accepted release remains live.
- [x] Capture the provider event, ordered draw and relevant result records; reproduce
  the Alves–Perez Garcia result loss and missing Alves–Jeanjean R16 progression
  through the actual producer and existing health gate. Establish the exact cause.
- [x] Repair the responsible ingestion/draw/result join with captured broken and
  clean incident replays. Preserve the independent source and scheduled-match gates;
  extend a gate only if the investigation reveals an uncovered failure class.
- [x] Run the focused replays and appropriate Python/web checks; reconcile current
  remote history while preserving the local Angola deployment receipt commit.
- [x] Commit and push the reviewed repair, observe exact-commit CI and publication,
  then independently verify the accepted live release and corrected event bracket.
- [x] Append the final review with test results, deployment links and any remaining
  findings. Existing market-coverage alerts are separate from these four blockers.

Check-in: implementation awaits the user's plan review, as required by AGENTS.md.
Read-only diagnosis may continue while awaiting that response. Latest failed run:
https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/41688347340
Related incident findings: #188–#191. Git history re-read through local d735a19
and remote 3dd412d before recording this plan; the remote-only change is the daily
forecast/benchmark ledger update.

Implementation check-in: the user approved repair and production deployment. Current
ESPN and official WTA main-draw PDF agree that Alves beat Perez Garcia 6-1 6-0 in
R32; WTA API 1110/2026 incorrectly labels the same RS007 record qualifying. The
retained Q row outranks ESPN's stat-less result and propagates its qualifying role,
which the tournament builder correctly excludes. The exact edition/match correction
now covers fresh acquisition, resumed catalogue metadata and persisted-row ingestion.
The captured broken replay reproduces all four original gate findings; the repaired
producer passes them without any gate changes. Main-only and lower-enriched model
frames remain identical before/after; this corrects the excluded WTA 125 event view
without changing model population/version or requiring a retrain. History re-read
through d735a19/3dd412d before this update. Full validation is in progress.

Cali pre-push review: 2,077 Python tests passed in 266.18 seconds. The final focused
set passed 63 tests, including all 13 incident cases and five exact-key boundaries
added after full-suite collection. All 375 web tests, Ruff, TypeScript and whitespace
checks pass; web lint passes with nine existing warnings. Build/browser smoke remain
for exact-commit CI. Remote master was rechecked at 3dd412d, with no competing refresh
in progress. Merge f6df24d incorporates its ledger update and preserves local receipt
d735a19; history was re-read before this review. The correction changes no gates,
workflows, aliases, dependency pins or model populations. Evidence is saved in
tasks/deploy/2026-11-03-cali-role-repair.json. User approval covers the production push.

### WTA Cali blocked deployment repair — final review, 2026-11-03

- [x] Pushed repair f8e38a92d505347947631b17c1336f20afc55913 to master and read
  back that exact remote SHA. Exact-commit run 41692866798 completed successfully:
  both test jobs, refresh and terminal workflow-health reporter are green.
- [x] CI passed 2,081 Python tests with one platform-specific skip; all 375 web
  tests, Ruff, TypeScript, static export and 10/10 real-browser checks passed.
  Local full Python passed 2,077 tests; final focused validation passed 63 tests,
  including five extra exact-key cases added after full-suite collection. Web lint
  retains nine existing warnings. No dependency or workflow changes were needed.
- [x] The unchanged pre-upload gate passed. The normal quick refresh published
  accepted release c429b149-6984-4a05-8257-d9bee8902e89, generated
  2026-11-03T18:36:52Z. Full retraining and recovery snapshot were skipped by policy.
- [x] Both CI and independent live verification passed all 22 checks against that
  exact generation, including 460 exact artifacts, 22 known-absent paths and 426
  referenced shards. Live health is ok with no warnings/errors; only the existing
  informational volunteer-charting coverage note remains.
- [x] Independent public inspection joins on 1007-2026 and confirms the official
  WTA 1110 32-player bracket, Alves's 6-1 6-0 R32 win over Perez Garcia and the
  Jeanjean–Alves R16 pairing with model probability 0.8582 for Jeanjean. All nine
  main-draw results then observed remain represented. No gates were relaxed.
- [x] The existing reporter automatically closed #188–#191 at 18:38:43–18:38:56Z.
  No manual issue mutation or comments were sent. The prior market warnings also
  disappeared from the new authoritative snapshot; this repair changed no odds code
  and does not establish a historical odds-acquisition repair.
- [x] Evidence is saved in tasks/deploy/2026-11-03-cali-role-repair.json. Git history
  was re-read through f8e38a9 before finalizing this review. Keep this documentation-only
  receipt local, following the previous deployment-receipt convention; the repair itself
  is already pushed, deployed and verified. No deployment blocker remains.

Deployment: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/41692866798
Live site: https://deuce-forecast.web.app/

### WTA Finals blocked deployment repair, 2026-11-08

- [x] Trace the blocked refresh 42516442509 to ESPN edition 382-2026. ESPN round
  15 is Group Stage. WTA 808 confirms a hard-court Tour Finals with two groups
  and a knockout finish. Remote master 5d7736a differs from the checkout's remote
  base only by forecast and benchmark ledger updates.
- [x] Recognize RR in live results and scheduling. Publish factual fixtures and
  results on a round-robin card and validate those fixtures against the source
  witness before upload. Verify the original shell and mislabelled schedule still
  block. The event card withholds knockout-based title probabilities.
- [x] Confirm full validation, production publication and the live serving checks.

November 8 live replay follow-up (checkout 9d31e3d; remote 5d7736a, rechecked):

- [x] Replay the local patch with ESPN's current 382-2026 scoreboard. The card
  has all 12 real group fixtures, but ten future matches still fail the date
  gate: the card's `end` tracks November 8 play while the calendar runs through
  November 15.
- [x] Preserve the last-played date for the progress gate. Carry the witnessed
  calendar end separately and use it to bound the scheduled matches. Replay the
  staggered ESPN dates and confirm a match beyond the calendar still blocks.
- [x] Reconcile the repair with the current remote ledger, verify the final
  patch, then publish and check the exact GitHub Actions run and live Finals card.

Check-in: the local patch is already present. Await the user's review before
implementing the calendar follow-up. The November 7 accepted release remains live.

The user approved the calendar fix and production deployment. The current ESPN
replay now passes all Finals-specific findings with all 12 named group fixtures.
The regression test also rejects a match scheduled after the witnessed end date.

### WTA Finals blocked deployment repair — final review, 2026-11-08

- [x] Published commit 95bac1d4bede29281002c4c19b2bdfa5a4396f21 with the remote
  ledger history preserved. GitHub Actions run 42521528815 finished green in
  quick mode, including the Python and web jobs and both deployment gates.
- [x] Local checks passed 2,087 Python tests and 375 web tests. CI passed 2,086
  Python tests with one skip. The source replay exercised the staggered group
  schedule and kept the last-played date separate from the calendar end.
- [x] The accepted release 987cfd44-c9e0-41a7-ac7c-57ec566df003 was generated at
  2026-11-08T21:04:14Z. CI and independent live verification passed all 22 checks,
  including 454 exact artifacts and 420 referenced shards.
- [x] A desktop and mobile browser each opened the public WTA Finals card for
  ESPN 382-2026. The card showed Live, Nov 8–15, and all 12 named group fixtures.
  The published schedule contained all 12 priced pairings at verification time.
- [x] The live health report contains no WTA Finals findings. Its existing ATP
  forecast-drift advisory and informational charting note remain. History was
  rechecked through 95bac1d before recording this review.

Deployment: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/42521528815
Live card: https://deuce-forecast.web.app/?tour=wta

### WTA Finals duplicate-result deploy repair, 2026-11-10

- [x] Locate the blocker in refresh run 42869620524: the pre-upload gate reported
  duplicate completed results for Noskova–Kostyuk (issues #196 and #197). The
  last accepted release, generated at 2026-11-10T01:45:17Z, is still live.
- [x] Replay the completed match from WTA edition 808/2026 and ESPN edition
  382-2026. Identify how new and retained provider rows reach the public fixtures
  as separate results, then repair the input normalization or merge at that seam.
  Keep source statistics and preserve genuine group-stage/knockout rematches.
- [x] Add a regression replay that exercises the unchanged gate. Both populations
  now retain one stat-bearing result, and an ambiguous mirror payload still blocks.
- [x] Pass local tests and the branch CI on the repair tree, with remote ledger
  updates incorporated.
- [x] Promote the tested tree with the automatic quick run skipped, then explicitly
  dispatch a full refresh on master. Verify the gate, the rebuilt predictor, and
  the exact public release; record the outcome here.

WTA LS010 labels the 6-2 6-4 win with numeric round 1; ESPN 187373 explicitly
labels it Group Stage. WTA also uses numeric round 0 for another group match in
this edition. Checkout history was rechecked at db3e797; the GitHub comparison
shows remote e420179 differs from local base 95bac1d only by ledger updates.

The user approved implementation and deployment after checks pass. The captured
November 9 mirror has two otherwise identical rows for the match, with RR and a
blank round. The merge rejected cross-source reconciliation because the mirror
contributed twice; QF and RR then made the blank round ambiguous. The original
producer reproduces both gate findings. The repaired merge recognizes the mirror
copies only with one ESPN result and matching known round; genuinely distinct
known rounds stay separate. The failed November 10 full run 42794847744 saved a
predictor trained before the gate rejected those rows, so the repair must rebuild
the predictor before publishing. No model settings or gate rules change.

Retained-source follow-up: ESPN's results window rolls forward, so the repair
also records the confirmed RR round for the four exact WTA 808/2026 group matches
already completed. Both fresh WTA acquisition and saved source rows use that
reviewed round. The replay with no ESPN file still returns one Noskova–Kostyuk
result with its serve statistics. The earlier CI tree passed local full Python
(2,091 tests); re-run branch CI on the final tree. History rechecked through
97aeaff and remote e420179 before recording this follow-up.

Preflight: final branch CI 42874950552 passed on 23b392a (2,092 Python tests and
one platform skip, 375 web tests, lint, type-check, static export and browser
smoke). The identical tree passed 2,093 Python tests locally. Replayed all four
completed Finals matches from the current source feeds in both model populations.
Production master was updated to 3d1eb15 and the explicit full refresh is
42875932594. No production result has been claimed yet.

### WTA Finals duplicate-result deploy repair — review, 2026-11-10

- [x] Full run 42875932594 on 3d1eb15 passed the unchanged pre-upload gate and
  deployed accepted release 4295d2af-bf56-40fc-954f-3e61dffd3688, with health
  generation 2026-11-10T19:11:51Z. CI and an independent verification each
  passed 22/22 checks, including 455 exact artifacts and 417 referenced shards.
- [x] The public results and the Finals card each show one Noskova–Kostyuk
  group result (6-2 6-4, ESPN event 382-2026 and match 187373 on the card).
  The card has all four completed group matches. The new public WTA predictor
  dd308854-59c7-4a74-9783-4491d5e46450 was trained at 19:08:53Z. Its population
  version and match count agree with the prior accepted release (24, 129,733).
- [x] The authoritative reporter closed #196 and #197 automatically. The full
  run's only failed step was the full-mode data-health reporter, for the existing
  ATP forecast-drift and ATP/WTA odds coverage warnings. Neither gate was relaxed.
  Git history was reconciled through 079209c, the run's ledger-only follow-up.
- [x] Standard quick refresh 42883313953 ran on 079209c and finished green,
  including the terminal workflow-health reporter and all 22 live checks. Its
  accepted release 8017ba50-22c9-46c0-ad94-282ea90568aa is live at generation
  2026-11-10T19:21:40Z and names the verified full release as parent. Public
  readback confirmed the same rebuilt predictor and one correct group result.
  Remote master and Git history were rechecked through 079209c.

Full deployment: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/42875932594
Quick verification: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/42883313953

### November 15 deploy-health repair — plan, 2026-11-15

- [x] Inspect the latest production runs and independently verify the live release.
  Refresh 43716943043 is green; full refresh 43706952859 published successfully
  and failed only its data-health reporter. Independent live verification passed
  22/22 checks for release 6aaf39fd-b100-476d-b969-0fc83946ea4d, generated at
  2026-11-15T13:07:14Z, including 454 exact artifacts and 416 referenced shards.
- [x] After the user's implementation check-in, repair the verified tournament
  metadata: WTA ESPN 904-2026 is the clay-court WTA 125 LP Open, and ATP ESPN
  339-2026 is Tour Finals. Fix the Finals category normalizer and keep reviewed
  metadata keyed by tour and exact edition rather than mutable display names.
- [x] Reproduce Austin ESPN 1031-2026's late-live warning from captured provider
  evidence. Investigate the March official Austin draw apparently attached to the
  empty November ESPN calendar record; repair edition validation and lifecycle
  handling without inferring results from elapsed dates or admitting WTA 125 rows
  to the main model population.
- [x] Add broken/clean producer replays and extend the appropriate integrity gate
  for any newly established wrong-edition failure class. Preserve real upcoming
  events with unreleased fields and test retained draw caches as well as new fetches.
- [x] Confirm the odds outage and repair acquisition only if a supported equivalent
  source/transport is verified. The latest full run received HTTP 403 for both
  tours' 2025/2026 odds downloads and retained cached data. Keep truthful stale-odds
  findings while the source is unavailable. ATP forecast drift remains subject to
  the full walk-forward adoption gate; this repair does not change model settings.
- [x] Run relevant Python regressions, ruff and required CI checks; reconcile
  production's ledger-only commits, then deploy the tested tree after approval.
  Rebuild predictors if the repair changes admitted match inputs; otherwise use
  the appropriate standard refresh. Verify the exact accepted public release,
  repaired cards and issue recovery, then append the final review here.

The user approved implementation and deployment after checks pass. Production's
ledger-only commits through 3d07440 have been merged into the repair branch.

Latest green run: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/43716943043
Latest failed full run: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/43706952859
Reviewed LP Open edition: https://www.wtatennis.com/tournaments/2076/colina-125/2026/

Baseline verification: the 59 existing surface, Wikipedia category and draw tests
pass locally. Austin's unsupported card is created by the complete-draw upcoming
projector; an empty ESPN calendar record alone does not create it. The official
March event uses a distinct ESPN edition, 1063-2026, from November's 1031-2026.

Implementation preflight: the focused draw/edition suite passes 56 tests; metadata
producer replays pass, and the public Austin replay blocks both missing source
dates and the independently witnessed March dates. The existing all-source calendar
finding now guards Wikipedia too, and a reviewed-tier finding guards every public
prediction surface. Real-source verification rejected Austin's March 9–14 source
for November and preserved Valle D'Aosta's October 26–November 1 source. The 375 web
tests, lint, type-check and repository ruff checks pass. Full Python and branch CI
are pending. These projection/metadata repairs do not change admitted result inputs,
so deploy with the standard quick refresh and verify retained predictor identities.

Review: completed below after implementation checks and production verification.

Release preflight: final tree 9794f47 passed all 2,131 Python tests locally and
branch CI 43736642042, including Python lint/tests, 375 web tests, web lint,
type-check, static export and browser smoke. Historical Lyon/China replay binders
now explicitly supply reconstructed calendar evidence without relabeling their
original captures. Production master remains 3d07440 before promotion. Promote
the identical application tree with automatic CI skipped, then explicitly dispatch
a quick refresh on master; both publication gates still run. Production verification
is pending and no repair release has been claimed yet.

### November 15 deploy-health repair — review, 2026-11-15

- [x] Final application tree 9794f47 passed 2,131 Python tests locally. CI
  43736642042 passed 2,130 with one platform skip, repository ruff, 375 web tests,
  lint, type-check, static export and browser smoke. Promoted the identical
  application tree as 6985376 and dispatched quick production run 43737335223.
- [x] Production run 43737335223 finished green, including the pre-upload gate,
  Firebase deploy, all 22 live checks, both health reporters and terminal workflow
  health. Independent verification also passed 22/22 for accepted release
  19af2ee6-bbc9-4aaf-86f1-faba4dfb0d6c, generated at 2026-11-15T17:00:02Z:
  453 exact artifacts, 415 referenced shards, 18 known absent paths and all 15
  independently expected begun events. History was reconciled through 6985376.
- [x] Public readback confirms LP Open 904-2026 is Clay / WTA 125 in its card,
  bracket and all 12 priced pairings; ATP Finals 339-2026 is Tour Finals and has
  transitioned to live group play. Unsupported November Austin 1031-2026 is absent
  from cards, brackets and the lazy schedule index. The valid Valle D'Aosta bracket
  1081-2026 remains, with independently parsed source dates October 26–November 1.
- [x] The accepted ATP and WTA predictors are unchanged: f27ae087-eeac-49bf-8bb5-60a88191a390
  (trained 11:09:46Z) and cb9a4454-e954-43a1-aa22-d6f310df87d8 (trained 11:28:53Z).
  Population version stays 24. ATP acquired one new real result (287,643 matches);
  WTA remains 129,743. The long refresh was the normalized-input cache rebuild,
  including 578 seconds of WTA cleaning, rather than predictor retraining.
- [x] The authoritative reporter automatically closed #198, #199, #200 and #201;
  an independent connector read confirmed each is completed. Only the existing
  ATP forecast-drift and ATP/WTA stale-market warnings remain, plus charting info.
  Neither reporter policy nor warning thresholds were relaxed.

Retained-source limitation: a read-only audit of the older November 9 recovery
snapshot found Lisboa 1079-2026's combined article has separate women/men date
spans. That unsupported date dialect is safely withheld rather than assigned
guessed proof; the event ended October 19 and is outside current public coverage.
Current public Wikipedia sources were checked independently; Austin is rejected
and Valle is preserved. The historical snapshot is not the live Actions cache.

Deployment: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/43737335223
Preflight: https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/43736642042

### Remaining odds-source and ATP drift repair — plan, 2026-11-15

- [x] Inspect the remaining warnings, odds loader/comparison, drift grader and
  historical adoption protocol. History checked through 3979e33. Tennis-Data's
  last full-run downloads returned 403; retained odds end in August. Downloaded
  Valuebetennis's public 2026 CSV for assessment: 79,194 rows; main-event-category
  rows with both closing prices reach November 14 for ATP and WTA. These are raw
  provider counts, not yet validated model-match coverage.
- [ ] After the user's implementation check-in, integrate the attributed CC BY 4.0
  provider as an explicitly identified benchmark source. Preserve Tennis-Data's
  historical coverage and book/provider provenance. Use valid pre-match closing
  odds only, exact tour/population filters, canonical identities and unambiguous
  result/date/round joins; do not equate independent provider IDs or use odds as
  prediction features. Exclude invalid outcomes and conflicting/ambiguous records.
- [ ] Add validated atomic acquisition, dated source receipts, provider/book census,
  attribution in public benchmark output/UI, and recovery snapshot/CI support.
  Test missing/invalid prices, duplicates, identity collisions, failed acquisition,
  mixed providers, future-date contamination and a fresh file whose matched main
  sample is stale. Demonstrate genuine matched coverage recovery through the
  unchanged staleness check and add integrity findings for new failure classes.
- [ ] Reconstruct the ATP drift window from immutable forecasts and current results.
  Audit first-sighting selection, duplicate identities, exact event/round grading,
  walkovers/retirements, time eligibility and model cohorts before attributing the
  signal to model quality. Report confidence-bin, surface, tier, horizon and year
  slices with uncertainty. Repair any demonstrated measurement bug with paired
  broken/clean regressions; preserve original forecasts and legitimate losses.
- [ ] If drift is genuine, register a bounded predictive research round informed
  by those diagnostics and prior rejected experiments. Select candidates solely
  on 2010–19, including temporal stability checks; freeze a finalist before
  checking 2020+. Recent live results provide diagnosis, not a fitting target.
  Do not substitute infrastructure work or a failed small shortlist for predictive
  experimentation. Preserve negative results and register further rounds if needed.
- [ ] Adopt a model change only after the complete production walk-forward arbiter
  with five-bag fits, paired d±SE and per-year diagnostics passes the established
  gate. Ship any walk-time feature with prediction-time state and parity tests.
  Rebuild affected saved predictors and verify exact model identity after deploy.
  A retrain or version bump alone does not demonstrate drift recovery; preserve
  old-cohort evidence and require sufficient new evidence for a recovery claim.
- [ ] Run required Python/web/CI checks, publish the verified odds repair and any
  independently qualified model improvement, and verify exact public artifacts
  and authoritative issue transitions. Do not weaken thresholds or erase history
  to clear either warning. Append the final review and outstanding evidence here.

Source documentation: https://www.valuebetennis.com/en/donnees.htm
Methodology: https://www.valuebetennis.com/en/methodologie.htm
Downloaded assessment input: /tmp/deuce-remaining-warnings/valuebetennis-2026.csv

Check-in pending: no application code changed. Full model evaluation may require
extended compute; a real historical drift finding may remain visible until the
underlying defect is corrected or qualified future forecasts establish recovery.

Review: pending implementation, research evidence and production verification.


### Remaining warnings — approved implementation review, 2026-11-16

Approval received: “Approve implementation, research and deployment.” This supersedes
this round’s earlier pending check-in. Remote history was re-read: `fbc0306` only
updates immutable evaluation ledgers and will be retained before production promotion.

- [x] Integrate validated, attributed Valuebetennis closing-odds supplement with
  atomic receipts, strict identity joins, provider census, UI credit and source binding.
  Prior valid Tennis-Data quotes retain priority; odds remain evaluation-only.
- [x] Audit genuine ATP drift and repair contradictory known-event grading, with
  public grading evidence and a blocking pre-upload invariant. The frozen refreshed
  replay still signals drift: n=627, d=0.0544, SE=0.0198, t=2.75; no walkovers in-window.
  This is not the exact old production snapshot. Immutable forecasts remain intact.
- [x] Register two ATP hypotheses, select using 2010–19 only, freeze the residual-form
  finalist and complete the five-seed annual arbiter through 2026. Rank trajectory
  failed split stability. Selected d_tune=+0.0001838±0.0000865 SE;
  d_val=+0.0001624±0.0001034 SE. Record all trials and uncertainty under
  `tasks/research/2026-11-15-atp-recent-surprise/`.
- [x] Integrate the qualified ATP feature with saved prediction state and strict
  artifact contract. Full-history feature parity is bit-identical over 153,990 main
  rows; prefix/pickle/resume parity passes at three historical cutoffs.
- [x] Web: 375 tests, lint (nine existing warnings), and TypeScript checks pass.
- [ ] Finish Python/branch CI, publish a full rebuild, verify live artifact identities,
  genuine odds coverage recovery and issue transitions, then append final review.

The historical drift advisory must remain until the unchanged monitor has evidence
of recovery; neither a retrain nor this small backtest improvement establishes that.


Production promotion approved under the existing user authorization. Required branch
CI [43905449360](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/43905449360)
passed at tested commit `c2659f3`: Python3.12 2,155 passed/one skipped; web tests,
lint, TypeScript, static build and browser checks passed. Local Python3.13 passed
2,156 tests. The promotion changes documentation only from that tested application
tree. A full refresh is required to rebuild the ATP saved predictor and both market
scorecards. Production verification remains pending; this is not a recovery claim.


Remaining warnings release follow-up, 2026-11-16: full rebuild 43906413969 has
passed source acquisition and is retraining. A provider-only attribution edge case
was repaired in isolated commit `28ce67a`; full CI 43908591398 is green. It will
ship with a quick refresh after the full rebuild finishes. Final candidate odds
replay recovers coverage to November 13 with 769 supplement matches; the frozen
inputs and the final join result are preserved with the research record. The tier
audit reconstructs all 627 result tiers without changing grading or drift.


### Release retry plan after gate rejection — 2026-11-16

Full run 43906413969 completed both retrains and fresh market reports (both through
November 15), then correctly blocked publication on nine ATP timeline schema findings.
The separate timeline validator still hardcodes current ATP schema5 and rejects new
schema6 observations. No model-input defect was found. The cache saved both rebuilt
predictors and their new evaluation outputs; the last accepted production release is live.
Existing implementation/deployment authorization covers this migration repair.

- [ ] Derive current timeline schema from the canonical producer contract; retain
  explicit historical schema5 compatibility and reject stale current/unknown schemas.
- [ ] Add broken/clean ATP timeline replays, run focused checks and required branch CI.
- [ ] Promote the verified gate repair plus provider-label follow-up. Run a quick
  refresh from the completed model cache, verify parentless graph bootstrap if needed,
  and confirm neither model requires another fit merely for this validator repair.
- [ ] Verify live contracts, current odds, artifact closure and authoritative alerts;
  preserve the real historical drift advisory and append the final release review.


Retry-plan correction: inspection of `_remove_unproduced_bootstrap_evaluations`
shows a quick parentless bootstrap would omit newly computed optional market and
accuracy outputs. Use the standard **full** release path again, not a quick retry;
its complete evaluation graph is required for this odds repair. No alternate
acceptance path or relaxation of lineage checks is introduced.


Timeline repair `5860c3a` passed [required CI 43911355831](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/43911355831), including all Python and web checks. The focused migration/health run passed
211 tests. The first full candidate 43906413969 completed both retrains and current
market acquisition (ATP 20,286 matched, WTA 18,702; both through November 15) but
was never published: the separate forecast-timeline gate rejected valid ATP schema6
observations. The gate now derives current schema from the producer and retains
strict generation checks. A standard full retry preserves market/accuracy lineage;
a quick parentless bootstrap would omit those optional outputs.

Reproducibility check: research and CI use identical pinned NumPy2.5.0, pandas3.0.3,
XGBoost3.3.0 and scikit-learn1.9.0. Research ran Python3.13.14 on macOS; production
rebuilds on Python3.12.16/Linux. No model pickle is copied between these runtimes.
Production verification is still pending.


### Remaining odds and ATP drift repairs — final review, 2026-11-16

- [x] Implement attributed, validated odds acquisition and genuine matched-coverage
  recovery. ATP is current through November 15 against OOS November 16 (one day lag),
  WTA through November 15 against November 15. Both source-coverage alerts closed.
- [x] Repair contradictory known-event grading and preserve all immutable forecasts.
  Public proof covers 1,032 ATP / 1,051 WTA grades with zero known ID contradictions.
- [x] Complete registered tune-only selection, frozen finalist, full five-bag arbiter,
  model/state integration and exact production feature parity. Both saved predictors
  were rebuilt; the new ATP feature is live at 43 features/schema6.
- [x] Repair the separate timeline schema validator, test historical/current/unknown
  generations, and preserve rejected-candidate provenance through a standard full retry.
- [x] Final required CI: 2,165 Python tests passed/one skipped; all 375 web tests,
  lint, TypeScript, static build and browser checks passed. All 22 focused odds tests
  passed; fresh source files cannot conceal stale matched main-tour coverage.
- [x] Publish and independently verify the accepted full graph and a subsequent
  green quick refresh. Both phases passed 22/22 live checks, with 452 exact artifacts,
  414 referenced shards and 18 private/absent probes. Final generation 17:16:19Z,
  release `3d4af4e8-586a-435a-8d21-076c4b9f311c`; both rebuilt model IDs unchanged
  on the quick refresh. Odds #176/#181 and schema #202–210 closed automatically.

The full retry’s health-report step remained red solely for the legitimate ATP
historical drift warning; publication and serving passed. The final quick run is
fully green with that advisory still visible. #170 remains open (n=621, d=0.0540,
t=2.73), as approved: neither a backtest improvement nor a version reset establishes
future recovery. Research, negative trial, exact release identities and source receipts
are retained in `tasks/research/2026-11-15-atp-recent-surprise/`. Lessons are committed.

### November 23 — restore production refreshes after the ATP Finals

- [x] Confirm the production failure. Full run 45179096032 and quick run
  45219226300 both stopped before publication. In the quick run, ATP schedule
  pricing queried recent-surprise state with an invalid or earlier date. Tracking
  and forecast export skipped, then release sealing rejected the missing ATP
  upcoming index. Firebase still serves the November 22 generation; its ATP
  schedule has one fixture, the Alcaraz–Zverev final.
- [x] Trace the rejected row against the retained ESPN schedule, draw inputs,
  source receipt, and saved model cutoff. Reproduce the transition from the last
  pending fixture to a completed event in a regression test.
- [x] Repair the input that supplies the obsolete or invalid fixture. Cover an
  authoritative empty schedule, a provider outage, and valid pending fixtures.
  Preserve the model chronology guard and required release index.
- [x] Exercise tracking, index export, and release validation together. Run
  required CI, deploy the tested repair, and verify the new public generation
  and both tours' schedules. Record the production result here.

#### ATP repair review

Production's last accepted run cached one ATP fixture. The next complete ESPN
sweep observed the finished final and kept that old schedule. The reproduction
failed on the old writer. Replaying the published Alcaraz–Zverev row with 28/28
successful live requests per tour produced zero ATP and 11 WTA scheduled rows.
Required CI 45240041017 passed 2,167 Python tests (one skipped) and 375 web tests,
plus lint, build, type and browser checks. Master `0bae636` has the tested tree.
Full refresh 45240857519 exported the empty ATP schedule, graded 1,040 forecasts
and sealed 450 artifacts. Publication stopped at seven WTA coverage errors. The
November 22 release remains live.

#### Revised plan for the WTA publication blocker

- [x] Reproduce the seven November Billie Jean King Cup play-off ties from the
  candidate's source rows. Verify their competition format and how the coverage
  inventory admitted them to a board that expects individual tournament draws.
- [x] Apply the existing singles-board scope at the event producer. Preserve
  the underlying singles results and check adjacent supported tournaments,
  including the tour finals. Add an incident replay through the integrity gate.
- [x] Run required CI, rebuild the full release, and verify publication, both
  schedules and both tours' evaluation files against Firebase. Record the outcome.

The current WTA fresh CSV contains 23 singles rubbers across the seven ties,
all coded level D and round RR. Before the change the coverage inventory created
seven shells while the projector created zero tournaments. The replay now yields
zero shells and preserves all 23 rows. A real WTA Finals RR result remains
eligible. The new producer-to-gate regression failed on the original code;
all 240 focused tests and lint pass with the change.

#### Production review — November 23

- [Required CI](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/45259405053)
  passed on `e41a537` with 2,168 Python tests, one skipped, and 375 web tests.
  Lint, TypeScript, static build and browser checks passed.
- The [full rebuild](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/45260338041)
  passed the publication gate and all 22 live checks. Firebase served release
  `0d2c98a0-6c2e-4d4a-848c-25029dc26884`. Only the data-health reporter
  ended red for the standing ATP forecast-drift warning (#170); the existing
  full-path issue #213 awaits a wholly green full run.
- The [quick refresh](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/45268087779)
  completed green. Its verified release `27f79435-9899-41b9-aefa-a3f52f1cce71`
  descends from that full release. All 22 live checks passed for 450 artifacts.
  Direct checks matched both tours' schedules, cards, coverage and five evaluation
  file digests per tour to the manifest. The 21:25:26Z generation has zero ATP
  fixtures, 10 WTA Argentina Open fixtures, the completed WTA Finals card and zero
  coverage shells. The WTA coverage and quick-path alerts closed automatically.

### December 25 — ATP chronology failures (#243 and #244)

- [x] Check active repairs, refresh history, both failing stacks and the current master.
- [x] Reproduce the conflict from the current source, verify the draw and dates against
  independent records, and identify the smallest supported correction.
- [x] Recheck all current ATP overlays together. The first three log entries obscured
  other conflicting dates in the Challenger feed. Verify each against its own draw
  and dated results and preserve the distinct Tigre rematch before deduplication.
- [x] Reconcile exact ATP archive copies across New Year where updated TML match
  days and historical event stamps fall in different years. Test real rematches.
- [x] Fix the independent CI fixture that schedules January's cross-week test
  with December's season. Reproduce on unmodified master and keep all assertions.
- [x] Add an incident regression that preserves real results and still rejects bad
  chronology. Check the production loader, Python and web suites, lint, types and build.
- [x] Push the tested fix through master. Verify both refresh modes, public serving
  and alert disposition, then record the review separately from any drift advisory.

#### Source review

The [2009 Challenger file](https://stats.tennismylife.org/data/2009_challenger.csv)
dated the final one week early. That put four rounds for each finalist after the
final. [Quick](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51802301455)
and [full](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51737719753)
showed just the first three. A replay with the current ATP overlays exposed four
more misdated results and duplicate matches at New Year.

| ATP draw | Result | Recorded → verified day |
| --- | --- | --- |
| [Santiago](https://www.protennislive.com/posting/2009/6068/mds.pdf) | Schwank over Massú, final | [2009-10-18 → 2009-10-25](https://www.biobiochile.cl/noticias/2009/10/25/nicolas-massu-no-pudo-con-argentino-schwank-y-cayo-en-final-de-copa-petrobras.shtml) |
| [Soweto](https://www.protennislive.com/posting/2010/5055/mds.pdf) | Brown over Sluiter, QF | [2010-04-14 → 2010-04-15](https://tennissharp.com/en/tournaments/johannesburg-challenger-2010) |
| [Tallahassee](https://www.protennislive.com/posting/2010/692/mds.pdf) | Ball over González, R16 | [2010-04-20 → 2010-04-21](https://www.tennislive.net/atp/match/carsten-ball-VS-santiago-gonzalez/tallahassee-challenger-2010/) |
| [Tigre I](https://www.protennislive.com/posting/2026/9678/mds.pdf) | Olivieri over Ambrogi, R32, retirement | [2026-02-24 → 2026-02-17](https://www.lequipe.fr/Tennis/tigre/epreuve-simple-messieurs/annee-2026/match-direct/luciano-emanuel-ambrogi-genaro-alberto-olivieri-live/413773) |
| [Rio](https://www.protennislive.com/posting/2026/3181/mds.pdf) | Villanueva over Gómez, SF, retirement | [2026-12-05 → 2026-12-12](https://deportv.gob.ar/tenis/gonzalo-villanueva-vencio-gomez-metio-final-challenger-rio-janeiro-nid:19691) |

Correcting the raw stamps before same-day deduplication preserves the separate
[Tigre II](https://www.protennislive.com/posting/2026/9695/mds.pdf) 7-5 6-1 result.
The [historical archive](https://github.com/Tennismylife/TML-Database/blob/master/2019.csv)
and [TML overlay](https://stats.tennismylife.org/data/2019.csv) also placed identical
results in different calendar years. Brisbane match 3 has the same event, player IDs,
round and score on December 31 and January 1. In the local replay 140 exact copies
across 11 editions met the one-week, two-source rule. Both cold and cached loads
passed chronology on 288,723 rows, with 31 results in each of the six Challenger
draws above. The failing full job stopped before fitting a predictor.

Local checks passed on the proposed tree with 2,178 Python tests, Ruff, 375 web
tests, TypeScript, the static build and 10 browser checks. ESLint had nine existing
warnings and no errors. One existing date parsing warning appeared in the Python
suite. The cross-week fixture had reproduced a missing-context rejection on
unmodified master when a January match carried the previous season.

#### Production review

- [Push CI and quick refresh](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51823309507)
  passed on `652e84f` with the isolated fixture correction in `2c7df9e`. CI passed
  2,177 Python tests with one skipped, 375 web tests, both linters, type checking,
  static export and 10 browser checks. With no accepted parent in cache, quick
  rebuilt the file set from saved models. All 22 live checks passed on 443 files
  and #243 closed automatically. Accuracy and market files awaited the full run.
- The [full rebuild](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51825250795)
  trained both tours, passed the gate and all 22 live checks, and closed #244.
  Firebase served `e77f9a3f-6fb3-49e5-b7d2-b6eb4bd123b0` at 18:15:17 UTC.
  Direct checks confirmed 447 files in the manifest and verified all five
  evaluation file digests per tour. The live health page showed both tours passing.
  Both Tennis Abstract benchmark acquisitions reported an informational failure.
  The full run still published their evaluation files. No forecast-drift changes.
- The [quick refresh after retraining](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51828448654)
  hit both match caches and passed the integrity gate and all 22 live checks.
  Firebase served release `83083713-2424-410c-aa36-ee5cc762d78f` at 18:24:40 UTC,
  with the full release as parent. Both rebuilt predictor IDs and training times
  matched. All 447 artifacts passed verification, including both tours' accuracy
  and market files carried from full. The live metadata reported zero inversions
  for 288,721 ATP and 129,776 WTA matches. The public dashboard and completed ATP
  forecasts rendered in Chrome. Only completed events were in the tournament files.
  Quick skipped benchmark acquisition, so recovery of that upstream remains unverified.

## 2026-12-25 — Restore Tennis Abstract benchmark acquisition on both tours

- [x] Distinguish a skipped quick refresh from a full acquisition. Reproduce both
  failures against the configured HTTPS pages and compare the last good captures.
- [x] Normalize legacy Tennis Abstract profile links at HTML ingestion. Keep HTTPS
  transport, validation, immutable snapshots and the frozen benchmark intact.
- [x] Regress both tours, check invalid links and unchanged receipts, exercise real
  fetches and run the repository checks.
- [x] Push to master, verify push CI and a full refresh, then check the accepted
  Firebase release and both public benchmark reports.

### Review

- Both HTTPS responses had the two finalists, but the profile links used HTTP.
  `f78ca4d` upgrades those links on the configured host during parsing. The
  original validator still rejects HTTP in stored data. Both regression cases
  failed before the fix. Live requests returned `unchanged` after it, and all 18
  archived pages reproduced their saved snapshots and hashes.
- Ruff and 2,184 local Python tests passed. [Push CI](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51844342207)
  passed 2,183 Python tests with one skip, 375 web tests, lint, type checking,
  build and browser checks. The quick deploy skipped acquisition as expected.
- The [first full run](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51844978303)
  confirmed both fetches and deployed, then flagged eight missing charting
  downloads. All eight passed direct checks. The [full retry](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51847940216)
  fetched all 16 charting files, closed #245, and again logged `refresh=unchanged`
  for ATP and WTA. Optional 2025 and 2026 odds downloads still returned HTTP 403.
- Firebase served full release `db2b228d-50bf-441d-842e-55bfdb384c51` generated
  at 21:20:59 UTC. All 22 checks passed across 447 artifacts. Live health had no
  findings. Both benchmark reports matched their pre-fix bytes and the manifest.
  [Track Record](https://deuce-forecast.web.app/track/) displayed the correct
  source, score table and graded counts for ATP (28 of 31) and WTA (45 of 46).

## 2026-12-26 — Verify WTA statistics recovery for #246

- [x] Match the alert to the failed full job, identify the strict failures and
  check whether a later run exercised the same downloads.
- [x] Test the current-season WTA catalogue through the existing client.
- [x] Run the normal full refresh on master with all checks enabled. Investigate
  further if the failure persists and change code only for a demonstrated defect.
- [x] Verify both tours' retraining, the accepted live release and the full
  pipeline incident status. Record any remaining advisories.

### Review

- The [failed job](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51914911188/job/160508435721)
  reported one critical failure. The WTA statistics client exhausted five
  attempts on `/tournaments/` with HTTP 401. All 16 charting files downloaded.
  Two later quick runs skipped that request. The unchanged client returned 123
  events locally, and 141 download, WTA, cache and workflow tests passed.
- The [full retry](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/51982694124)
  on `ce3ff3c` passed strict downloads. The three recent WTA events added no
  rows, matching the previous successful full run (2,475 main and 3,775 lower).
  Both tours retrained, the integrity gate passed and GitHub closed #246.
  The 401 did not recur. Its upstream cause is unknown. No code changes.
- Firebase served full release `fb10ab66-78bd-4634-b116-d9d7cf5647c7` generated
  at 17:41:53 UTC. All 22 checks passed across 447 artifacts. Direct checks
  confirmed both new model IDs, zero chronology inversions, unchanged Tennis
  Abstract reports and no health findings. Optional 2025–26 odds spreadsheets
  still returned HTTP 403 for both tours. Valuebetennis 2025 failed its date check.

## 2026-12-29 — ATP Champaign chronology (#248 and #249)

- [x] Confirm both alerts, failed full and quick jobs, current issues and master.
- [x] Compare the ATP source copies, selected rows and cache paths. Check the
  complete inversion list and verify the draw and dates independently.
- [x] Address the additional blockers in the fresh TML backfill. Verify every
  affected match against the nine draws, including the two San Marino results
  attributed to the wrong French player, without introducing a global alias.
- [x] Reproduce the defect, add a focused regression and repair only the proven
  conflict. Preserve prior repairs and strict chronology on cold and cached loads.
- [x] Run the repository checks and push the tested change through master.
- [x] Verify push CI, both refresh modes, retraining, Firebase serving and incident
  closure. Record any remaining advisories.

### Source review

The [full job](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52493300392)
rebuilt ATP matches and cached them before the chronology check stopped feature
construction. The [next quick run](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52537361512)
and [its successor](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52581826197)
hit that cache. No predictor was fitted on the rejected rows.

Both copies of the [2025 TML file](https://stats.tennismylife.org/data/2025_challenger.csv)
had the same bytes locally. Compared with the December 25 capture, all 31
[Champaign results](https://www.protennislive.com/posting/2025/637/mds.pdf)
agreed on round, players and score. Seven R16s, three QFs and one SF reverted to
November 10. [Daily results](https://canaltenis.com/resultados-atp-challenger-champaign-2025/)
confirm November 12–15. The official draw confirms Cassone's 7-6(4) set against
Rosenkranz. The logged November 11 first rounds are unchanged.

A fresh pull of all 18 stats and 43 lower files also included nine draws absent
from the December 25 capture. These appeared in the local replay, outside the
three examples printed by CI. Sixteen results in those draws carried end-of-event
dates, including four feeder matches that would still be wrong after fixing only
the reported inversions. The regression fixtures preserve both stamps.

| Official draw | Dated evidence for the affected results |
| --- | --- |
| [Fergana](https://www.protennislive.com/posting/2011/603/mds.pdf) | May 2011, [Gasparyan 16](https://www.tennisexplorer.com/player/muzaev/?annual=2011), [Jun 17](https://tennissharp.com/en/tournaments/fergana-challenger-2011/results/2), [Matsukevich 16, 18 and 19](https://www.tennislive.net/atp/match/dieter-kindlmann-VS-denis-matsukevitch/gerry-weber-open-halle-2011/) |
| [Manta](https://www.protennislive.com/posting/2011/2121/mds.pdf) | [Barrientos, July 19, 2011](https://www.tennislive.net/atp/match/juan-sebastian-cabal-VS-nicolas-barrientos/medellin-challenger-2012/) |
| [St. Rémy](https://www.protennislive.com/posting/2011/6014/mds.pdf) | [Matsukevich, September 7 and 8, 2011](https://www.tennisexplorer.com/st-remy-challenger/2011/atp-men/) |
| [Bordeaux](https://www.protennislive.com/posting/2013/3824/mds.pdf) | [Bagnis, May 14, 2013](https://noproxy.tennisexplorer.com/match-detail/?id=1073978) |
| [Orléans](https://www.protennislive.com/posting/2014/2273/mds.pdf) | [Brown, September 23, 2014](https://en.tennistemple.com/match/matsukevich-brown-orleans-2014/197072/) |
| [Sibiu](https://www.protennislive.com/posting/2015/6590/mds.pdf) | [Apostol, September 22, 2015](https://www.digisport.ro/tenis/crivoi-ungur-si-apostol-s-au-calificat-in-optimile-turneului-challenger-sibiu-open-189350) |
| [Andria](https://www.protennislive.com/posting/2017/6911/mds.pdf) | [Setkic, November 21, 2017](https://www.tennislive.net/atp/denis-matsukevitch/) |
| [Oeiras](https://www.protennislive.com/posting/2023/9514/mds.pdf) | April 2023, [Diez over João Sousa on 18](https://www.raquetc.com/2023/04/18/joao-sousa-eliminado-na-primeira-ronda-do-oeiras-open-125/) and [Pedro Sousa over Diez on 22](https://www.raquetc.com/2023/04/22/pedro-sousa-vinga-joao-sousa-e-apura-se-para-as-meias-finais-do-oeiras-open-125/) |
| [San Marino](https://www.protennislive.com/posting/2023/9540/mds.pdf) | August 2023, [Jacquet over Cobolli on 1](https://www.lequipe.fr/Tennis/saint-marin/epreuve-simple-messieurs/annee-2023/match-direct/kyrian-jacquet-flavio-cobolli-live/344286) and [Fatic over Jacquet on 2](https://www.tennisexplorer.com/match-detail/?id=2418657) |

San Marino slot 15 was [Kyrian Jacquet](https://www.atptour.com/en/players/kyrian-jacquet/j0az/overview).
Only those two exact TML results replace J557 with J0AZ and discard Jacq's
personal fields before normal bio backfill. No global alias or gate change.
The local before/after replay retained 299,691 matches and all five earlier
date repairs. Inversions fell from 21 to zero on rebuild and cache hit.

### Review

- Both regression cases failed on the original code. Local verification passed
  2,186 Python tests, Ruff, 375 web tests, TypeScript, the static build and 10
  browser checks. ESLint had nine existing warnings and no errors. Three tests
  that require Git metadata also passed in a clean clone after an archive-only
  check couldn't run them.
- [Push CI and quick refresh](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52602777146)
  passed on `7dcd17f` with 2,185 Python tests and one skip. Quick rebuilt the ATP
  match cache, passed the integrity gate and all 22 live checks, and closed #249.
  With the parent manifest missing, it built release
  `ca72fe52-1459-42b9-a2c6-86dbe678d246` from the previous models. The 443 files
  excluded accuracy and market evaluations for both tours until retraining.
- [Full refresh](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52605378247)
  on the same commit passed strict downloads, trained both tours, passed the gate
  and 22 live checks, and closed #248. Firebase served
  `a46ed83b-af11-4400-8b3e-b8c543fe463c` generated at 20:41:02 UTC. Both model IDs
  changed. All 447 artifacts passed verification, including the four restored
  evaluations. Tennis Abstract returned unchanged for both tours. Optional ATP
  and WTA odds sheets for 2025–26 returned HTTP 403 and Valuebetennis 2025 failed
  date validation. Neither affected the integrity checks.
- [Quick refresh after retraining](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52609858217)
  ran on the workflow's ledger update `49b7c64`. It hit both normalized caches and
  passed the gate and all 22 live checks. Firebase served
  `fecc5d71-afe4-4020-9703-50fe8f381de8` at 20:46:12 UTC with the full release as
  parent. Direct checks verified both model IDs and training times against full,
  the manifest and all five evaluation digests per tour. The live metadata
  reported zero inversions for 299,690 ATP and 129,756 WTA matches. Live health
  had no findings, and both incidents remained closed.

## 2026-12-30 — ATP chronology failure (#250 and #251)

- [x] Match the four alerts to the full run and three quick runs on `3f0b3cc`.
  Compare the failed stages, cache lineage and current issue status.
- [x] Reproduce the entire inversion list with current inputs in isolation.
  Compare against the last successful inputs and verify disputed results.
- [x] If still broken, add a failing regression and correct only the proven
  defect. Retain original source dates, earlier repairs and the strict gate.
- [ ] Replay cold and cached paths, run repository checks, then deploy the
  tested repair through master.
- [ ] Check push CI, full retraining, quick reuse, Firebase and both incidents.
  Record the evidence and any remaining warnings in the review.

### Source review

The [full run](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52696284509)
failed during ATP feature construction, before fitting. The
[first quick run](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52757990386)
restored that cache and rebuilt the match frame. The
[second](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52778365093)
and [third](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/52843537348)
read cached matches. All four hit the same chronology exception.

Replayed 18 current [TML stats files](https://stats.tennismylife.org/data/2019.csv)
and 43 lower files against the December 29 capture. The daily dates already
existed. New serve totals made 32 daily records win over the
[archive](https://github.com/Tennismylife/TML-Database). Mixing match days
with the archive's single stamp per draw produced eight inversions.

| Draw and date evidence | Daily records selected | Ordering dates changed | Inversions |
| --- | ---: | ---: | ---: |
| [Atlanta 2019](https://www.protennislive.com/posting/2019/6116/mds.pdf) | 1 | 1 | 1 |
| [US Open 2020](https://www.usopen.org/en_US/news/articles/2020-04-13/frequently_asked_questions_2020_us_open.html) | 1 | 1 | 1 |
| [Antwerp 2020](https://www.protennislive.com/posting/2020/7485/mds.pdf) | 26 | 23 | 3 |
| [Zhuhai 2023](https://www.protennislive.com/posting/2023/9164/mds.pdf) | 1 | 1 | 1 |
| [Paris Olympics 2024](https://www.olympedia.org/results/2006500) | 2 | 2 | 1 |
| [Vienna 2024](https://www.protennislive.com/posting/2024/337/mds.pdf) | 1 | 1 | 1 |

Antwerp's only surviving archive row was the Dimitrov–Raonic walkover.
The Paris archive uses July 29 as its order stamp even though play began
July 27. The six draws retain the archive's prior ordering without inferring
played dates or statistics availability. The complete daily draw must pass
chronology independently. Both sources must agree on all 303 results by
edition, match number, ordered player IDs and names, round and exact score.

The regression reproduced the CI error before the change. The local rebuild
and cache hit now pass with zero inversions across 299,691 ATP rows. Comparing
by result preserved every field except the ordering date and its two audit
fields. All 351 rows in these editions, including qualifiers, match the prior
sequence. The 32 earlier exact date corrections remain in effect.

## January 1, 2027 — Brisbane missing on ATP and WTA (#259, #261)

- [x] Check runs 53064178520, 53113071706 and 53148915639, the incident
  state and the current production tree. Keep the local documentation commit separate.
- [x] Trace ESPN 970-2027 from raw rounds and dates through the event registry,
  provider draws and both tours' published output. Reproduce the missing cards.
- [x] Correct the demonstrated cause with broken and clean regression cases.
  Keep the source audit, eligibility, chronology and freshness rules strict.
- [ ] Run local checks and push the focused change through the production workflow.
- [ ] Check CI, full and quick generation, Firebase, live Brisbane data and incident
  status. Record the review and any independent upstream failures.

### Additional preflight check

- [x] On unchanged production code the synthetic adapter test combines its
  2026 fixture season with a start time two hours after the test runs. Keep
  the synthetic season and event ID consistent with that start, verify the
  actual 2026 mapping first and rerun CI checks. Leave real timing and
  source validation unchanged.

### Review before deployment

The [full](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/53113071706)
and [quick](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/53148915639)
failures repeated on [the next quick run](https://github.com/ARJUNVARMA2000/tennis-elo/actions/runs/53173560843).
ESPN moved the start from January 3 in the December 28 archive to December 31
while keeping the January 11 end and 970-2027 identity. The resolver fetched
the 2026 ATP PDF and found no overlapping WTA candidate for that year.
Switching years alone lost ATP 339 because its latest archive stamp was
January 11, eleven days around New Year from the start.

The repaired lookup preserves the ESPN bounds and requires the ID year to
agree with the crossover. Both original missing-event findings reproduced
before the change. A wrong-year draw with the same entrants still fails.
The official [ATP draw](https://www.protennislive.com/posting/2027/339/mds.pdf)
matched 26 named players and 11 pairs. The [WTA draw](https://wtafiles.wtatennis.com/pdf/draws/2027/800/MDS.pdf)
matched 42 and 10. Both have six unfilled qualifying places, January 3–10
provider calendars and no completed main-draw matches.

The local clean suite passed 2,192 tests. Ruff, 375 web tests, TypeScript,
static export and 10 browser checks passed. ESLint had nine existing warnings.
The local retrain passed the integrity gate. The separate strict downloader
reported six failures across five 2027 URLs returning 404. Both ATP overlays
request the same Challenger file. No download or freshness rule changed.
