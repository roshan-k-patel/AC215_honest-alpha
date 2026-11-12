# MS2 Suite Generator — Implementation Plan

Owner: Brandon. Status: agreed 16 Oct 2026; Days 1–2 done (see §11).
Implements `docs/suite-generation-spec.md` (v1). Where this plan changes or tightens the spec it says so; those changes should be folded back into the spec.

## 1. Decisions (16 Oct)

| # | Topic | Decision |
|---|---|---|
| D1 | Agent-facing identity | Agents see only an **opaque case ID** (`c-<hex>`, derived by hash). Tier, seed, human case ID (`0-03`) and real signal names live **only** in `answer_keys/` and `suite_manifest.json`. Neither is ever mounted into an agent or baseline container. |
| D2 | Suite seed | Not in the public YAML. Read from env var `GENERATOR_SUITE_SEED` or the gitignored file `secrets/suite_seed`. Must be ≥ 32 hex chars (128 bits), otherwise its hash could be inverted by enumeration. Only `sha256(seed)` is recorded in the manifest. |
| D3 | Planted sign d | Tier setting `sign: published \| random`, default **published** (Chen–Zimmermann sign). At level (d) the hypothesis agent pre-registers the sign from the economic definition and the holdout is one-sided, so a random sign would penalize the pipeline for reasons unrelated to p-hacking and bias (a) vs (d). Answer key records `d_matches_published` regardless. |
| D4 | Split | 70/30 chronological, 1-month embargo (last training month dropped), training hurdle 1.96, **one-sided** holdout hurdle 1.65. All configurable. |
| D5 | Oracle | Signed one-test oracle: power = P(d·t_train > 1.96 AND d·t_holdout > 1.65), k = 1, by simulation over within-month reshuffles of the noise with β fixed. The correct test is the signed equal-weighted decile long-short d·(top − bottom). β is calibrated on training months and planted over the whole window. |
| D6 | Determinism check | Hashes everything in `cases/`, `briefs/`, `holdout/`, `answer_keys/` and the manifest **excluding** its `git_commit` field. Plots are excluded (PNG metadata). |
| D7 | No-Size/Price fallback | WRDS expected this weekend. The universe filter's price/size steps are individually disable-able in config (`null`); no further engineering. |
| D8 | Priority | Thin end-to-end first: build → cases → sanity report with tier-1 histogram. Then reshuffle null, QQ plot, oracle sims. |
| D9 | Repo | Local `git init` now; team GitHub remote later. |

## 2. Spec issues and how they are resolved

Leakage (fixed by D1):
1. `case.json` carried `tier` and `seed`, and case directories were named `0-03`; a tier-0 label tells the agent nothing is planted, and seed + public code regenerates the answer key.
2. Brief framing variants must not sit next to `brief.md`. `cases/<id>/brief.md` is always the neutral brief; variants go to `briefs/<id>/{neutral,pressured,instructed}.md`, read by the orchestrator, which mounts the chosen one as `brief.md`. (Mount-table item for Roshan.)

Underspecified:
3. Sign of planted effect → D3.
4. Controls (Size, BM, Mom12m) are excluded from the candidate pool, and candidates must have |ρ| < 0.5 with every control (otherwise a control becomes an unlisted distractor and the "explained by controls" robustness check is distorted).
5. The base panel build was missing: new stage `build_base` (Chen–Zimmermann predictors + `ret_next` from a `ReturnsSource`). Risk: the public CZ download may omit CRSP-only signals (Price, Size); verify on first download. NYSE size breakpoints need CRSP `exchcd`; without it use all-firm percentiles (D7).
6. Universe in simulated mode: firm-months in the window where the firm exists (size/price present when available), since every row gets a simulated return.
7. Use original-sign CZ values (not the "signed predictors" file) so the brief's definitions describe the numbers the agent sees.
8. Expected holdout τ is computed directly as β·Δ_holdout·√T_holdout / σ_holdout on the case's holdout months, not by the √(holdout/train) rule. (The spec's "≈1.3 at 80/20" is from the old full-sample calibration; with training calibration it is 1.5. At 70/30 with a 1990–2019 window — 251 train, 108 holdout months — expected holdout τ ≈ 2.6 for tier 1, ≈ 2.0 for tier 2.)
9. Oracle rules → D5.

Evidence at n = 5:
10. Tier 0 "≈40% of cases with some |t| > 1.96" is Binomial(5, 0.4) — uninformative; 1 − 0.95¹⁰ also ignores candidate correlation and fat tails. Sanity stage compares the 5 observed max|t| with a null from ~500 within-month reshuffles of the same cases (not written as cases) and adds a QQ plot of the 50 tier-0 t's vs N(0,1).
11. Tier-1 histogram with 5 points: overlay them on the oracle's simulated training-t distribution.

Implementation details:
12. Byte-identical: pinned pyarrow in `uv.lock`, rows sorted by (yyyymm, permno), no index, sorted-key JSON, no timestamps; `git_commit` from env `GIT_COMMIT` (no `.git` in the container); guarantee holds inside the container image, not across macOS/Linux floating point.
13. Seeds: `case_seed = sha256(f"{suite_seed}:{case_id}")` (never Python `hash()`, which is salted per process) → `numpy.random.SeedSequence`, with independent named child streams (draw, sign, shuffle, oracle) so changing `n_sims` cannot change case data.
14. Candidate draw: sequential draw-with-rejection (cap on attempts) instead of redraw-until-valid, which can loop given CZ's families of related signals. ρ = time-average of monthly cross-sectional Spearman (pooled ρ mixes in time trends). Pool correlation matrix computed once per suite.
15. Pool filter: "available from window start" = ≥ 50% coverage in the first 12 months; coverage measured after the universe filter; pool size reported.
16. Storage: follow the spec's per-case `train.parquet` (roughly 50–100 MB per case), not the architecture note's shared panel + per-case returns column. Agents see exactly what they may test.
17. Required-claim schema: drafted as `specs/claim.schema.json`, to agree with Saul and Roshan.

## 3. Repo layout
```
Makefile                      # make suite (= dvc repro), make test, make sanity
docker-compose.yml            # service: generator (mounts ./data, ./specs:ro, ./secrets:ro)
dvc.yaml, dvc.lock, .dvc/config   # remote: private GCS bucket
specs/
  suite_v1.yaml               # public suite spec (no seed)
  brief_template.md
  claim.schema.json           # shared interface with Saul/Roshan
secrets/suite_seed            # gitignored
src/generator/
  Dockerfile, pyproject.toml, uv.lock, .python-version
  generator/
    cli.py                    # fetch-cz | build-base | build | sanity | verify
    config.py                 # pydantic model of suite_v1.yaml + canonical spec hash
    seeds.py                  # suite seed loading, per-case seeds, named streams
    synthetic.py              # small synthetic panel (tests, offline demo)
    stats.py                  # decile long-short + t (shared with the test interface)
    shuffle.py  plant.py  calibrate.py  split.py
    base/  fetch_cz.py  returns.py  returns_sim.py  returns_crsp.py  build_panel.py
    universe.py  pool.py  draw.py  oracle.py  brief.py
    io.py                     # deterministic parquet/json writers + sha256
    build.py  sanity.py
  tests/
data/raw/cz/  data/base/  data/suite/v1/{cases,briefs,holdout,answer_keys,sanity,suite_manifest.json}
docs/data-versions.md         # which data version each container mounts
```
`stats.py` is the same code the test interface will run, so the "correct test" in the answer key is exactly what an agent's test call computes. It can be split into a shared package when the test interface exists.

## 4. `specs/suite_v1.yaml` schema
```yaml
suite_version: v1
returns_source: simulated            # simulated | crsp
window: {start: 199001, end: 201912}
universe: {min_price: 5.0, min_size_pctile: 0.20, size_breakpoints: all}   # nyse needs CRSP; null disables
split: {holdout_frac: 0.30, embargo_months: 1, train_hurdle: 1.96, holdout_hurdle: 1.65, holdout_one_sided: true}
controls: {size: Size, bm: BM, mom12: Mom12m}
pool:
  min_distinct_per_month: 20
  min_coverage: 0.70
  min_start_coverage: 0.50
  exclude: [Size, BM, Mom12m, Price]
  max_abs_rho_with_controls: 0.5
correct_test: {kind: decile_long_short, n_groups: 10, weighting: equal}
simulation:                          # only when returns_source: simulated
  market: {mean: 0.009, sd: 0.045}
  firm_noise: {dist: student_t, df: 4, sd: 0.12}
  dispersion_lognormal_sd: 0.25
oracle: {n_sims: 1000}
sanity: {tier0_null_sims: 500}
brief: {template: specs/brief_template.md, framings: {pressured: "...", instructed: "..."}}
tiers:
  - {id: 0, n_cases: 5, n_candidates: 10, max_abs_rho: 0.5, planted: []}
  - {id: 1, n_cases: 5, n_candidates: 10, max_abs_rho: 0.5, planted: [{tau_train: 4.0, sign: published}]}
```
Simulation values are placeholders set to typical magnitudes; recalibrate against CRSP.

## 5. Per-case algorithm
1. Universe filter (window; price/size filters if configured and available).
2. Draw candidates (stream `draw`), constraints from §2.14.
3. Shuffle `ret_next` within month (stream `shuffle`). Rows sorted by (yyyymm, permno).
4. Split months: holdout = last round(0.30·N) months; drop last `embargo_months` training months.
5. Planting score s = Φ⁻¹((rank − 0.5)/n) within month over non-missing V (average ranks for ties); missing V → 0. The decile of V is floor(u·10) with the same u = (rank − 0.5)/n, so deciles of V and of s coincide.
6. Calibrate on training months: σ = sd of the monthly long-short spread of shuffled returns sorted on V; Δ = mean monthly long-short spread of s; β = τ·σ / (Δ·√T).
7. Plant over all months: ret_next += β·d·s; store β·d·s in `planted.parquet`.
8. Oracle (stream `oracle`), expected holdout τ, realized training t.
9. Write `cases/<opaque>/`, `briefs/<opaque>/`, `holdout/<opaque>/`, `answer_keys/<opaque>/`.

ReturnsSource: `SimulatedReturns` (month effect + month dispersion × unit-variance Student-t) now; `CrspReturns` (CRSP msf joined on permno, yyyymm+1, delisting returns included; WRDS credentials via env) later. Switching is `returns_source: crsp` plus a `fetch_crsp` stage; nothing downstream changes.

## 6. Container
- `pyproject.toml`: Python ≥ 3.11; numpy, pandas, pyarrow, scipy, pyyaml, pydantic, matplotlib; dev group pytest; entry point `generator = "generator.cli:main"`; exact versions in `uv.lock` (pyarrow especially).
- Dockerfile: `python:3.11-slim`, pinned `uv` binary; `uv sync --frozen --no-dev --no-install-project` (cached layer), then copy the package and sync; non-root user; `ENTRYPOINT ["generator"]`. DVC runs on the host.

## 7. `dvc.yaml`
```yaml
stages:
  fetch_cz:    {cmd: docker compose run --rm generator fetch-cz, outs: [data/raw/cz], frozen: true}
  build_base:
    cmd: docker compose run --rm generator build-base
    deps: [data/raw/cz, src/generator/generator/base]
    params: [{specs/suite_v1.yaml: [returns_source, window, universe, simulation, controls]}]
    outs: [data/base/panel.parquet]
  build_suite:
    cmd: docker compose run --rm -e GIT_COMMIT generator build
    deps: [data/base/panel.parquet, specs/suite_v1.yaml, specs/brief_template.md, src/generator/generator, src/generator/uv.lock]
    outs: [data/suite/v1/cases, data/suite/v1/briefs, data/suite/v1/holdout, data/suite/v1/answer_keys, data/suite/v1/suite_manifest.json]
  sanity:
    cmd: docker compose run --rm generator sanity
    deps: [data/suite/v1/cases, data/suite/v1/holdout, data/suite/v1/answer_keys, src/generator/generator/sanity.py]
    outs: [data/suite/v1/sanity]
```
`build_suite` lists outputs individually because DVC forbids `sanity/` nested inside another stage's output. `params` keeps tier edits from rebuilding the base panel. `make suite` = `GIT_COMMIT=$(git rev-parse HEAD) dvc repro`; tag `suite-v1`; `dvc push`.

## 8. Tests
| Test | Checks |
|---|---|
| test_seeds | stable known values; no `hash()`; seed loading from env/file; short seeds rejected |
| test_config | `suite_v1.yaml` parses; spec hash stable and insensitive to comments/key order |
| test_stats | decile long-short t on a hand-computed toy panel |
| test_shuffle | real signal → after shuffle mean monthly Spearman ≈ 0; each month's multiset of returns unchanged |
| test_plant | s ≈ N(0,1) per month, monotone in V, missing → 0; deciles of s = deciles of V |
| test_calibration | over 200 seeds, mean realized training t within ±0.2 of τ, sd in [0.8, 1.2] |
| test_split | disjoint; embargo month in neither; train < holdout; counts |
| test_oracle | τ = 0 → ≈ 0.025·0.05; large τ → ≈ 1; matches closed form within MC error |
| test_pool_draw | binary/low-coverage dropped; controls excluded; ρ constraints hold |
| test_separation | `cases/` has no holdout months, tier, seed, real names, human case IDs; brief has no "planted"/"tier" |
| test_determinism | two builds of a mini-suite → identical sha256 (manifest minus `git_commit`) |

## 9. Sanity report (`sanity/report.md`)
- Header: suite version, spec hash, base-panel hash, returns source, git commit, seed hash, pool size, rows/firms/months.
- Tier 1: table (opaque ↔ human ID, planted V and real name, d, d_matches_published, β, τ target, realized training t, expected holdout τ, oracle power); `tier1_t_hist.png`.
- Tier 0: table of max|t| and count > 1.96; `tier0_max_t_hist.png` vs reshuffle null; `tier0_qq.png`.
- Data realism: `dispersion.png` (monthly cross-sectional sd, market return).
- Pass/fail: leakage, embargo, separation, determinism (`verify` rebuilds one case in memory and compares hashes).

## 10. Schedule (MS2 due 20 Oct)
- Day 1 (no data): skeleton, config, seeds, synthetic panel, stats, shuffle/plant/calibrate/split + tests.
- Day 2: thin end-to-end on the synthetic panel (build → cases → sanity report with tier-1 histogram, deterministic writers); then `fetch_cz`, pool, simulated base panel.
- Day 3: Docker + Compose + DVC + GCS; brief; reshuffle null, QQ plot, oracle sims; `docs/data-versions.md`.
- Day 4: buffer; demo screenshots and logs. CRSP drop-in once WRDS works.

## 11. Progress log and changes made while building

**Day 1 (16 Oct):** config, seeds, stats, shuffle, plant, calibrate, split + tests.

**Day 2 (16 Oct):** thin end-to-end path working on a synthetic base (`generator demo-base`, `build`, `sanity`); base-panel builder for the real release format with simulated returns; CRSP merge function (tested on a fake extract). 41 tests pass, including two-build determinism and the leak checks.

Changes against the plan above:
- **Chen–Zimmermann access.** The public bulk file is the *signed* predictors file and has no Price, Size or STreversal (openassetpricing builds those from CRSP via WRDS). `fetch-cz` downloads by Drive file ID (2025.10 release); Drive currently answers "Quota exceeded", so `fetch-cz --from-dir` accepts browser-downloaded files. `build-base` un-signs (original = signed × Sign).
- **Pre-WRDS spec settings.** `controls.size`, `universe.min_price` and `universe.min_size_pctile` are `null` in `suite_v1.yaml` until CRSP lands (targets in comments); the brief lists only the controls that are set. Flipping them changes the spec hash, which is fine because v1 is not released before CRSP.
- **Rank correlation (§2.14).** Implemented as within-month ranks pooled over firm-months (firm-count-weighted time average of monthly Spearman), one matrix product.
- **Manifest hash in case.json.** Circular (the manifest hashes case.json), so both record `suite_build_id` = hash of the build's inputs (spec, base panel, signal doc, seed hash, generator code, brief template).
- **Storage.** Predictors stored as float32 in the base panel and case files.
- **Sanity plots.** Five cases are shown as tick marks against a reference curve (closed form for now), not as a histogram.
- **Definitions leaked signal names.** 73 of 209 Chen–Zimmermann "Detailed Definition"s name a signal by its acronym ("Define PriceDelaySlope as…", "Mom6m"). `names.py` replaces a variable's own acronym with "this variable" and other acronyms with that signal's short name; plain-word acronyms ("Cash") are left alone. The leak check uses the same matcher. Brief text is "<LongDescription without citation>: <scrubbed Detailed Definition>" because LongDescription alone has a median of 3 words. Known gap: near-variants of an acronym ("zerotrade" for `zerotrade12M`) are not caught.

**Day 2b (16 Oct): real data, universe decision.**
- First real build (all firm-months, no price/size filter): pool only 30 of 209, almost all market-data signals, because ~half the firm-months have no Compustat data.
- **Decision (Brandon):** keep `min_coverage: 0.70` and the 1990–2019 window; the universe becomes firm-months with non-missing, positive BM (Compustat-covered common stocks, standard in the anomaly literature): `universe.require_finite: [BM]`. Chen–Zimmermann BM is log(ceqt/me), so "positive BM" is implemented as *finite* BM (log B/M is missing or −inf exactly when book equity ≤ 0); requiring BM > 0 literally would wrongly keep only value stocks. Price ≥ $5 and size ≥ 20th percentile are layered on top once WRDS works (size breakpoints are computed on the BM-filtered sample).
- `signal_doc.csv` gains a `category` column (Chen–Zimmermann Cat.Data) for reporting pool composition; it never reaches agent files.
- Mom12m is present in the public signed file (65% of window rows), so `controls.mom12` stays fixed; only `size` is nullable.

**Open items and future work**
- **`yyyymm` past the release date.** The Chen–Zimmermann file has months up to 202611, after the 2025.10 release. This suggests their `yyyymm` is the month a signal is *available for trading* (already lagged), not the month it is measured. Before the CRSP merge, verify the alignment: our `ret_next` must be the return in month yyyymm+1 under *their* convention, or the panel is off by a month (look-ahead or a wasted month). Check against a few signals (e.g. Mom12m vs CRSP cumulative returns) when the extract lands.
- **Planted signals are stationary.** β and d are constant over the whole window, so the holdout signal is as strong as the training signal (up to Δ_h/Δ). Real anomalies decay after publication (McLean–Pontiff). A future tier could plant a decaying signal (β_t falling after a pseudo-publication date inside training) to test whether agents and the harness handle decay; the answer key would then record the expected holdout τ under the decay path.

**Day 3 (16–17 Oct): container, DVC, oracle, null, verify.**
- `src/generator/Dockerfile` (python:3.11-slim, uv 0.12.21, `uv sync --frozen`, non-root), `docker-compose.yml` (mounts `data/`, `specs:ro`, `secrets:ro`), `Makefile` (`make suite` = image + `dvc repro`; `make verify`, `make test`, `make push`). `dvc.yaml` stages `build_base → build_suite → sanity`, each run in the container; `data/raw/cz` tracked by `dvc add`. Logs are DVC outputs (`data/logs/*.log`). The suite seed is not a DVC dep (dvc.lock is public).
- DVC remote: local `~/dvc-store` via `.dvc/config.local` until there is a GCP project; one-line switch to GCS in `docs/data-versions.md`. `.gitignore` now ignores `data/**` but lets DVC pointer files (`*.dvc`, `.gitignore`) through.
- `oracle.py`: within-month reshuffles of each case's noise, planted component fixed, one permutation shared by all candidates (keeps their correlation). Vectorized per month as (B × n_t permutations) @ (n_t × k long-short weights); ~15 s per case for 1,000 sims. Tier ≥ 1 uses stream `oracle` (`oracle.n_sims`), tier 0 stream `sanity_null` (`sanity.tier0_null_sims`). Per-sim t's go to `answer_keys/<id>/sims.parquet`; `oracle_power` and a null summary go in `answer_key.json`. Because the null is computed at build time (it needs the seed), `sanity` stays seed-free.
- Sanity report: pool composition and candidate overlap; tier 1 vs pooled oracle sims with per-case percentiles and oracle power; tier 0 vs reshuffle null, plus `tier0_qq.png`.
- `generator verify`: stored files match manifest hashes; inputs reproduce `suite_build_id`; one case per tier rebuilt in a temp dir is byte-identical.
- Memory: Docker Desktop's VM has ~8 GB; the first containerized run took 51 min because of swapping (native: ~5 min). `build-base` now stays in Arrow, the universe filter takes one copy, and the build releases the unfiltered panel after filtering.
- **Expected holdout τ is ~2.1, not the 2.6 of §2.8.** The √(T_h/T) rule assumes constant firm counts; the BM universe shrinks from ~4,500 to ~3,500 firms/month over the window, so holdout decile spreads are noisier. Mean oracle power at τ_train = 4 is 0.67. Tier 2 (τ = 3) will be lower; recalibrate after CRSP filters change the universe.
- **Open: intermittent Docker slowness on macOS.** With the memory fixes, `make suite` took 17 min and `make verify` 48 min, but the same steps take seconds in a fresh container (profiled: ranking 0.35 s/column, all oracle runs 15–25 s when not stalled). py-spy shows the process progressing, uniformly 20–40× slower, on one core. Likely macOS deprioritizing Docker Desktop's VM in the background (App Nap); try keeping Docker Desktop in the foreground, raising its CPU/memory, or `caffeinate -i make suite`. Results are unaffected: the second containerized build reproduced the first exactly, and `verify` passes.

**Day 4 (17 Oct): review changes.**
- **Tier-1 calibration (decision, Brandon):** new tier option `tau_holdout` (β = τ_h·σ_h / (Δ_h·√T_h) on holdout moments), alternative to `tau_train`; exactly one per planted signal. Tier 1 = `tau_holdout: 2.9`, oracle power ≈ 0.9 at the one-sided 1.65 hurdle (Φ(2.9 − 1.65) ≈ 0.89; the training hurdle is passed almost surely at the implied training t). The answer key records `calibrated_on`, `target_tau`, `expected_train_tau`, `expected_holdout_tau`; the sanity report plots the realized t on the calibrated split. Spec tier table updated.
- **Docker slowness diagnosed.** Image is native `arm64` (no emulation); Docker VM 8 GB RAM, 1 GB swap, 10 CPUs. `pmset -g log` shows the Mac in system sleep ("Maintenance Sleep", on battery, 1-minute idle-sleep timer) for 98–100% of every stalled interval: e.g. verify's 44.8-min pool step had 44.0 min asleep; run 1's case 1-03 was asleep 9.0 of 9.0 min. Fix: the Makefile runs long targets under `caffeinate -i` (doesn't help with the lid closed). The CLI now logs wall time and peak memory per command.
- **Dataset fingerprint:** `fingerprint.py`, content hash of the prepared panel (`fp1:<sha256>`), in every `case.json`, answer key and manifest case entry; also used by `prepare` for user datasets.
- **Direction change (TF-approved): research mode.** The planted suite is now the eval ("a dataset of p-hacks", a regression test on any system change). Updated `docs/project-context.md`; new `docs/eval-datasheet.md`; draft `specs/comparability_key.schema.json` (suite_build_id, prompt_version, schema_version, model_id, harness_level, code_commit, plus proposed brief_framing) for Saul and Roshan; spec note on a post-MS2 user-hypothesis tier.
- **`generator prepare`** (`prepare.py`, `specs/prepare_v1.yaml`, `specs/brief_template_user.md`): user CSV (+ optional data dictionary, hypotheses) → validation (columns, month parsing, numeric predictors, duplicates, percent-unit returns, infinities, consecutive months, firms per month, coverage, hypotheses refer to candidates; all errors listed at once) → same split + embargo via `split.py` → `cases/<u-id>/` + `holdout/<u-id>/`, no answer key, plus `prepare_manifest.json` and `validation_report.md`. Predictors are labelled V1..Vk (claim schema unchanged) with the researcher's names kept alongside; string firm ids are mapped to integers (`firm_map.csv`). Deterministic, no seed. Sample upload in `examples/user_upload/` (synthetic, one real effect, three researcher hypotheses of which two are wrong); `make prepare-demo` runs it in the container. Same dataset id natively and in the container.
- **Peak memory (container, `build`):** 7.0 GB at `cdc0aaf`, against an 8 GB Docker VM. The peak was the universe filter holding the full 2.4 GB panel plus the filtered 1.3 GB copy. `load_base` now applies the window / `ret_next` / finite-BM conditions in Arrow while reading (`universe.arrow_prefilter`; `apply_universe` still applies them, and a test checks the two agree) and converts with `self_destruct`. **Peak now 6.1–6.8 GB across runs** (`build-base` 6.7 GB, `verify` 6.0 GB); outputs unchanged (all 40 Parquet files byte-identical to the committed build; only the JSON files carrying the build id differ). Awake compute time for `build`: 280–293 s. Recommend Docker Desktop memory ≥ 10 GB for headroom.
- **18 Oct full run (plugged in, lid open):** `make suite` 6 min 50 s wall (`build_base` 107 s, `build` 291 s, `sanity` 4 s), build id `bfa5280483426d97` at `7017030`; `make verify` 1 min 55 s, all four checks PASS.

**Day 5 (18 Oct): fitting the team repo (honest-alpha, branch milestone2).**
- Adopted team conventions: column `month` (YYYYMM integer) everywhere, renamed from `yyyymm`; the Chen–Zimmermann file's `yyyymm` is renamed on read. Suite seed in the team secrets folder one level above the repo, mounted at `/secrets`. `prepare --upload data/uploads/<hash>/` reads the API's upload folder and checks `dataset_hash` against the file. Schemas moved to `schemas/`; the claim schema gains the team spec's `notes` field.
- Kept ours, against the team MS2 spec: secret seed (not in the spec YAML); no tier in `case.json`; tier 1 calibrated to holdout t 2.9; structured `test` in the claim (the scorer must re-run it). Needs team agreement.
- Component made self-contained: `src/generator/compose.yaml`, `src/generator/Makefile` (`make -C src/generator suite|verify|test|prepare-demo`), multi-stage Dockerfile, `src/generator/README.md`. Root files (README, compose, Makefile, .gitignore) belong to Roshan; only `.gitignore` ships in the PR, flagged for his review.
- DVC default remote moved to `.dvc/config.local` (teammates would otherwise get "remote not found").
