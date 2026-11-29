# Sahil Lab: second independent audit (Opus), 29 Nov 2026

Scope: branch `payout-95` (22 commits on top of `origin/main` as sms95 last fetched it), the statistical claims in `patterns/018_merit_sudhar/README.md`, the four external reviews, and the app's structure. Paper-only research. This is a code and statistics audit, not advice.

All work was done in my own clone: `/tmp/claude-0/-root-myproject/d4afdbac-f07c-47bf-ad35-3dfa8ff63430/scratchpad/opus_clone` (rebased onto sms95's `origin/main` = 0814111). I did not touch sms95. My scripts are in `.../scratchpad/opus_stats/` (s1 to s5), and the lock simulation is `.../scratchpad/sim_lock.py`.

---

## 1. Verdicts

**(a) Push tonight: YES, but only after a one-line fix.** As it stands, HEAD fails the CI test suite (1 failure). `render.yaml` uses `autoDeployTrigger: checksPass`, so Render would **not** deploy. The GitHub Action, meanwhile, runs whatever code is on main. The result would be split-brain: the Action locks the baskets with the new code (haal30, 95x) while the live app keeps serving the old code (no haal30 pocket, 90x for lists of 40 or more). Fix `patterns/018_merit_sudhar/README.md:248`, re-run the tests, rebase, and push. Everything else that goes live checked out (details in section 2).

**(b) Second pre-registered measure before 1 Dec: YES, with two corrections to how it was proposed.**
- For a fixed 30-number list played flat on all 4 games, flat-stake ROI = 95·h/30 − 1. It is just a rescaling of the per-result hit %, not a second piece of evidence. Report it, but treat it as one measure.
- The baseline should be the **analytic 30 %** (and break-even 31.58 %), not the Random-30 pocket. The Random-30 pocket is itself a noisy sample (about ±3 pt over 240 results). Comparing against it roughly doubles the variance and adds nothing, because any list fixed before the results has an expected hit rate of exactly 30 % under the null. Keep Random 30 on screen as a sanity check only.
- Suggested wording is in section 6.

**(c) Must change before the 1 Dec lock (or at least before the first 1 Dec result, about 18:30 IST):**
1. **Blocker:** replace "satta" at `patterns/018_merit_sudhar/README.md:248` (for example "Asli paise wala daanv ghair-kanooni hai"). This is what fails `tests.test_lab.HelpBotHybridTests.test_docs_index_covers_handoff_readme_and_glossary`. The README's own claim "223 tests pass" is stale: the line was added later, in commit 1d3a58d.
2. **Strongly recommended (a rule change, but before any data, so it is legitimate):** fix the haal30 rule in `patterns/015_auto_pockets/README.md`:
   - (i) Say explicitly that the per-result hit % is computed from the locked list on every play day **regardless of pocket balance** (low/"paisa kam" days count, late days don't).
   - (ii) Drop "balance > Random 30" as a pass condition, or demote it to information only. My simulation shows the Random-30 ladder pocket hits "low" at some point in a 12-month run about 87 % of the time, and a true-33.2 % haal30 pocket does so about 38 % of the time. The balance comparison then mostly measures who went broke first. It cuts the rule's power from about 72 % to about 55 %.

---

## 2. Code diff that goes live: bug hunt

**Tests (my clone, after rebase):** `python -m unittest tests.test_lab tests.test_core tests.test_fetcher tests.test_paper tests.test_server tests.test_mcp tests.test_card tests.test_hafta` gives **223 run, 1 FAIL**.
- The failing test is `test_docs_index_covers_handoff_readme_and_glossary`. The help-bot docs index includes every `patterns/*/README.md`, and 018's README line 248 contains "satta".
- This is deterministic: CI will fail the same way.

**Safeguard:** `scripts/safeguard.py --base upstream/main` gives `PEHREDAAR: THEEK`. Ruff (E9/F63/F7/F82) also passes.

**Rebase:** clean. The branch touches no `data/` files, so further bot commits on GitHub's main cannot conflict either. Do a fresh `git fetch && git rebase origin/main` right before pushing (sms95's `origin/main` copy is from 09:07 UTC and GitHub has probably moved since). Re-run the tests after rebasing.

**1 Dec lock simulation** (copy of `data/`, a fake 29 Nov row appended, `update.run(fetch=False, today=2026-11-30)`):
- `pockets.json` gets `2026-12-01` with all 13 lists including `haal30` (30 numbers). Not late, `scan_errors` empty, card made.
- `top30` was identical to the old code's top30 in this simulation.
- The Dana fix removed 11 stale numbers from the `dana` list (9, 46, 64, 78, 79, 87, 88, 89, 90, 97, 98). With the real 29 Nov row the top30 could differ; that is expected and is the purpose of the fix.

**Workflow:** `hafta_jaanch.py --likho`, then `selfcheck --data`, then `safeguard --records-only` all pass in sequence. The script runs in about 2 s, is guarded by `|| echo`, and writes only `data/hafta_report.txt`, which changes about once a day. It cannot block the data commit.

**Lookahead:**
- `pockets.haal30(rows)` uses complete lines only (`data.load` never contains partial lines). DS of row d−1 is drawn on the morning of d, before the 07:00 IST lock and before FD of d. No lookahead.
- It is the same definition as the research scripts (`purana.py`, `review_jaanch.py`): reverse order, DS first.
- `hafta_jaanch.computed` uses only `rows[:i]`, and `baar.tokri(..., asof=d)` respects asof.

**Dana fix** (`lab/dana_farak.py:117`): `end < play` is equivalent to the old `last >= end` on normal days, and correctly closes boxes that end on the month-end holiday. Correct.

**Payout 95:** no remaining 90x code paths (grepped for `<40`, `roi_90x`, `BREAKEVEN_90`, `1/90`). Window and pocket statements are recomputed from the lock lists. In theory past balances change retroactively, but no stored day has had a list of 40 or more numbers, so nothing changes in practice. `paper_ledger` nets stay as stored.

**Pre-existing bugs that matter for the Dec–Jan measurement (not new in this diff):**
- `lab/pockets.py:96-108` (`statement`): a day whose ladder runs out of money partway through (status `low`) still applies its partial loss to the balance, but is excluded from `days / hit_days / spent / net`. A day that hits at FB before the money runs out is counted.
  - Effect 1: the app's displayed hit days are biased upward for near-broke pockets.
  - Effect 2: `totals.net` no longer matches the balance.
  - Effect 3: it contradicts the 015 rule "pocket me paisa tha ya nahi, isse farak nahi".
  - Practical fix: evaluate the 28/30 and hit-% rules from the lock lists directly. `hafta_jaanch.locked()` already does this, independent of money. Do not read them off the pocket screen.
- `pockets.record` is wrapped in a broad `try/except` (`lab/update.py:148-156`). Any exception in `baskets()` silently skips **all** pocket locks for that day, including the pre-registered `top30` pocket, and only logs a `scan_errors` line. haal30 cannot raise on normal rows, but it would be worth a health alert if the `2026-12-01` lock is missing after the 01:30 UTC run.

**Timing note:** the lock happens on the first Action run after the 29 Nov DS is merged. That is the 01:30 UTC = **07:00 IST** cron (retry 03:30 UTC), not 05:00. GitHub can delay it. A Render "Abhi scan karo" press on old code before that could also lock first, which is another reason not to leave CI red.

---

## 3. Independent statistical verification (own code, `opus_stats/s1-s5.py`)

| Claim (018) | My result | Verdict |
|---|---|---|
| haal30 per-result 33.2 % (2013–Nov 2024) | 33.18 % (n=16,716, z=+9.0); all 33.16 % (z=+9.7); Dec24–Aug26 33.21 % (z=+3.5); Sep–Nov26 32.18 % (z=+0.9) | Confirmed |
| 12/12 years above 30 % | Every year 2013–2026 is above 30 (min 31.3 % in 2023). But 2020–2023 = 31.7 / 31.8 / 31.4 / 31.3, and 2026 YTD = 32.1 | Confirmed; recent years weaker |
| Per game FD 31.7 / GB 31.9 / GL 33.3 / DS 35.8 | 31.65 / 31.88 / 33.33 / 35.79 | Confirmed |
| Ladder ROI +2.6 %, 2020–23 −4 to −10 % | Ladder +2.5 % all; 2020 −4.0, 2021 −6.7, 2022 −9.7, 2023 −6.2. Flat ROI +5.0 % all, 2020–23 +0.4 / +0.7 / −0.6 / −0.9 | Confirmed. Gemini's "+5.1 % expected" is right for **flat** staking |
| Why ladder < flat | With equal per-game hit rates, ladder ROI = flat ROI exactly. The gap exists because hits cluster within days: P(hit at a game given earlier games missed) is FD 31.7, GB 31.3, GL 32.5, DS 34.5, each lower than the unconditional rate. The ladder puts its biggest stakes on exactly those miss-days | New explanation |
| Shuffle test (structure is in the ordering, not number frequencies) | Whole-row permutation (keeps same-day structure): mean 30.09, max 30.69 over 30 runs. Shuffling rows within each month: mean 31.62 (half the effect survives because short lags survive) | Confirmed |
| Lag curve 1.24 / 1.15 / ~1.1 / 1.0 at 7 days / 0.88 at 30 days | 1.24, 1.15, 1.09, 1.11, 1.11, 1.05, 0.99 (lag 7), … **0.86–0.94 at lags 20–30** | Confirmed, plus a new finding: a multi-week **anti-repeat** dip at 20–30 days |
| Rank bands 1–5 1.21 … 31–50 1.00 | 1.206, 1.106, 1.168, 1.072, 1.041, 0.998 | Confirmed |
| Baar-point / duplicate-vote test (X) | Re-ran `baar_dedupe.py` against my clone: A reproduces the app 705/705. P +0.20 ± 0.42, Q −0.97 ± 0.80, R −0.28 ± 0.81 (Tune); Sep–Nov as reported | Reproduced exactly; "no ranking change" follows from the pre-registered rule |
| Dec 28/30 probability | Day-pass 0.760 → 1.43 %; 0.766 → 1.71 %; 0.80 (true 33.2 % edge) → 4.42 %; Dec and Jan both: 0.23 % (null) / 1.13 % (edge) | Confirmed (Gemini and Sarvam numbers right) |
| 12-month haal30 rule ≥ 32.4 % | Under the null, P(pass) ≈ 2 %. With a true 33.2 %, P(hit ≥ 32.4) ≈ 72 %, but with the AND-balance condition only ≈ 55 %. Historically, 6 of 14 calendar years were below 32.4 % even in-sample | **Not caught before:** the balance condition halves the effective power |

**Additional data observations nobody reported:**
- Same-day cross-game duplicates: 410 days vs 289 expected, about 1.4x. This holds in every era and nearly every game pair. It is not a single-column copy bug: the same-game lag-1 repeat rate is 1.01 %, i.e. normal, so there is no forward-fill.
- Together with the 20–30-day dip, this fits "results are chosen by people, not a machine": recently seen numbers are favoured, numbers from 3–4 weeks ago are avoided.
- **Hypothesis, untested:** Baar (most frequent numbers on the same weekday over 365 days, so mostly lags of 14, 21, 28 days) may sit in that dip zone. That would explain its 0.87 without any code bug.
- Selection bias: the k=30 size was fixed by the app, not tuned. Recency came from one prior idea (murda). With z ≈ 9.7, multiple testing cannot explain the existence of the effect.
- What remains unproven is whether the edge is *profitable and stable*. Flat it is about +5 % on a 95x structure, but 2020–2023 sat at or below break-even. Agree with the earlier work: only the forward record decides.

---

## 4. The four reviews: right, wrong, and what the earlier work missed

**Right:**
- All four: Dec 28/30 is far too strict (about 1–2 % even with a real edge).
- All four: haal and murda are one effect.
- Gemini and Claude: flat staking should be the research metric.
- Gemini: the ladder is a within-day progression, which conflicts with the "don't raise after a loss" budget rule.
- Gemini: tracker 1.145 ≈ always-murda 1.147, so the tracker adds no edge.
- Gemini and Sarvam: 13 pockets create a multiple-comparison trap.
- Claude: compare against the **analytic 30 %**, not a running Random-30 list, because that list is noise. The earlier work's §W/§V suggestion ("vs Random 30") partly missed this.
- Sarvam: 5 consecutive fail days = −10,500, which empties the pocket. I quantified this as ruin risk (§1c).
- Muse: an all-time-frequent-30 control. Already tested: 30.35 %, effectively random.

**Wrong:**
- Sarvam's digit bias of 12.2/12.7 % is ank_chal's hit rate, not the digit share (earlier work correct).
- Sarvam: "2b ROI −18 %" is wrong; it is about −5 % (earlier work correct).
- Sarvam: the DS date "shift" does not cause lookahead here. DS of row d is drawn the next morning, but haal30 only uses rows before d, which are all drawn before FD of d.
- Gemini and Muse: "static bias / data bug" is refuted by the shuffle test and the lag-1 same-game rate.
- Gemini: "Baar 0.87 = code bug?" Not shown. The dip hypothesis above is more likely.
- Claude review: "+2.6 % … 4 years loss" is true for the ladder only; flat was roughly break-even.

**What the earlier work missed or got wrong:**
1. "223 tests pass": false at HEAD (the 'satta' failure), and that failure blocks the Render deploy.
2. The haal30 rule's balance-vs-Random condition destroys power and is dominated by ruin. The hit measure's treatment of low days is unspecified.
3. Flat ROI is redundant with hit % for fixed 30-number lists, so "two measures" is really one.
4. The pocket statement excludes low days, so the measurement in the app does not match the 015 rule.
5. Lock time is 07:00 IST, not 05:00 (harmless).
6. HANDOFF 85, "purane hisaab nahi badle": window and pocket balances *are* recomputed. True only because no list has yet had 40 or more numbers.

---

## 5. Whole-app structural risks (top real ones)

1. **Code/data skew between the Action and Render.** The Action always runs main's code. Render deploys only when checks pass. Any red CI (like tonight) means two different code versions writing and reading the same `data/` files.
2. **The pre-registered measurement is not implemented as written.** The app's pocket view uses ladder money and drops low days. The rule says money doesn't matter. Nothing in the app computes "December pass days vs Random 30" independent of money. Write a small read-only script, or extend `hafta_jaanch`, before the end of December.
3. **Pocket ruin.** A 30-number ladder pocket at −5 % EV has about a 19 % chance of hitting "low" within December and about 42 % by the end of January. A broke pocket stops producing ladder data, and every balance comparison becomes noise.
4. **Freeze not enforced.** The Dec–Jan test needs `rank.py` and every voting pattern frozen, but no guard enforces it (the Dana fix shows how easily a pattern change shifts top30). Suggest a `safeguard.py` warning for diffs under `lab/` scanner/rank/pattern modules between 1 Dec and 31 Jan.
5. **Evidence not reproducible from the repo.** `research/merit_sudhar/*.py` use scratchpad paths (`../sms/...`, `merit2/raw_*.jsonl`). The raw jsonl (about 15 MB) lives only in the scratchpad, which can be wiped.
6. **Help bot indexes every pattern README.** Personal working notes (018: user tasks, budget, psychology) are served by a public chat bot, and the word filter is only a test, not a runtime guard. Consider excluding working-note READMEs or adding a runtime filter.
7. **Many pockets** invite after-the-fact winner picking. Pre-register that only top30 and haal30 are tests; the other 11 are descriptive.

---

## 6. Suggested wording for patterns/015 (add before the first 1 Dec result; keep the 28/30 and 26/30 rules unchanged)

```
## Doosra paimana: 30 jodi (top30) aur Haal wali 30 (29 Nov 2026 raat; 1 Dec ke pehle result se pehle likha)
Pehla niyam (Dec 28/30, Jan 26/30, Random se aage) waisa hi rahega; ye uske saath alag likha jayega.
- Kya ginte hain: lock hui tokri me ek-ek result ka hit % = (tokri me aaye result) / (gine gaye result).
  Har khel din ginta hai, pocket me paisa ho ya na ho ("paisa kam" din bhi). Late tokri wala din nahi.
- Aadhar: 30.0% (ganit: pehle se tay 30 jodi ka random hit) aur 31.58% (95 guna par barabar).
  Random 30 pocket sirf saath me dikhane ke liye; faisla 30% ke aadhar se.
- Flat ROI = 95 x hit% / 30 - 1 (har game par barabar daanv). 30 jodi par ye hit% se hi nikalta hai, alag saboot nahi.
- Dec-Jan (~240 result): sirf likhna. Is daur me jhool +/-3 point hai, isliye na saabit na radd.
- Faisla 12 mahine par (Dec 2026 - Nov 2027, ~1440 result): hit% 32.4% ya zyada = "kuch hai, aage dekho";
  kam = "random se alag saabit nahi". Haal wali 30 me balance sirf jaankari, shart nahi.
- Parakh sirf top30 aur haal30 ki. Baaki pocket sirf jaankari (kai pocket me koi ek kismat se aage dikh sakta hai).
- Beech me 30 jodi ka tarika badla to top30 ki ginti usi din se dobara.
```

---

## 7. What I did NOT check

- The browser job (`tests/ui_smoke.py`, Playwright), which is also part of CI checksPass.
- Gitleaks.
- The real GitHub `origin/main`: I used sms95's copy from 09:07 UTC and did not fetch from the network.
- Render's runtime behaviour with LAB_SYNC.
- The rest of the 13 pocket generators beyond haal30, dana and top30.
- Whether the help bot serves 018 notes in a harmful way.
- The `murda`, `GB+GL`, tracker-window and per-Naksha claims (§K–§S). I re-ran only the X test; I did not re-run `score.py`/`track.py`.
- The real 29 Nov row: the simulation used a fake row.
