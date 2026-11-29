"""Testing window (user, 30 Nov 2026): AI-sujhav wale vichar ALAG kagaz pocket me parakh me. Purane pocket, 30 jodi, rank kuch nahi chhedta.
Koi file nahi likhta: har din ki tokri sirf us din se PEHLE ki line se dobara banti hai (aage ka data nahi), isliye lock ki zarurat nahi.
Sirf kagaz ka hisaab; salah ya bhavishyavani nahi."""
import datetime as dt

from . import data, paper, pockets

CAPITAL = 15000
START = pockets.START
FLAT = (10, 15, 20, 25)


def _palat(n):
    return n % 10 * 10 + n // 10


def newest(rows, k):
    """Sabse naye k alag number, sabse naya pehle."""
    out = []
    for _, v, _ in reversed(rows):
        for n in reversed(v):
            if n not in out:
                out.append(n)
        if len(out) >= k:
            break
    return out[:k]


def murda(rows):
    s = {n for _, v, _ in rows[-3:] for n in v}
    return sorted(s | {_palat(n) for n in s})


def _flat(numbers, games=(0, 1, 2, 3), stakes=FLAT):
    return [(g, {n: st for n in numbers}) for g, st in zip(games, stakes)]


def _weighted(numbers):
    base = {n: (15 if i < 15 else 10 if i < 22 else 5) for i, n in enumerate(numbers)}
    return [(g, {n: s * m for n, s in base.items()}) for g, m in enumerate((1, 1.5, 2, 2.5))]


POCKETS = [
    ("t_murda", "T1 Murda (pichhle 3 din, palat samet)", lambda r: _flat(murda(r))),
    ("t_haal15", "T2 Haal wali 15", lambda r: _flat(newest(r, 15))),
    ("t_haal_nofd", "T3 Haal wali 30, FB chhod kar", lambda r: _flat(newest(r, 30), (1, 2, 3), (10, 15, 20))),
    ("t_haal_wt", "T4 Haal wali 30, daanv 15/10/5", lambda r: _weighted(newest(r, 30))),
]


def day(plan, results, balance):
    """Ek din. pass = list ka koi number khele jaane wale game me aaya (paise se farak nahi)."""
    passed = any(results[g] in stakes for g, stakes in plan)
    hits = sum(results[g] in stakes for g, stakes in plan)
    spent, won, status = 0, 0, "no_hit"
    for g, stakes in plan:
        cost = sum(stakes.values())
        if balance - spent < cost:
            status = "low"
            break
        spent += cost
        if results[g] in stakes:
            won, status = stakes[results[g]] * paper.PAYOUT, "hit"
            break
    return {"passed": passed, "hits": hits, "games": len(plan), "spent": spent, "won": won, "net": won - spent, "status": status}


def _book(build, rows):
    bal, lines, weeks = CAPITAL, [], {}
    tot = {"days": 0, "pass_days": 0, "expected_pass": 0.0, "hits": 0, "results": 0, "expected_hits": 0.0, "fail_now": 0, "fail_max": 0}
    for i, (d, results, _) in enumerate(rows):
        if d < START:
            continue
        plan = build(rows[:i])
        size = len(plan[0][1])
        x = day(plan, results, bal)
        bal += x["net"]
        tot["days"] += 1
        tot["pass_days"] += x["passed"]
        tot["expected_pass"] += 1 - (1 - size / 100) ** len(plan)
        tot["hits"] += x["hits"]
        tot["results"] += x["games"]
        tot["expected_hits"] += x["games"] * size / 100
        tot["fail_now"] = 0 if x["passed"] else tot["fail_now"] + 1
        tot["fail_max"] = max(tot["fail_max"], tot["fail_now"])
        lines.append({"date": d.isoformat(), "balance": bal, **x})
        monday = (d - dt.timedelta(days=d.weekday())).isoformat()
        w = weeks.setdefault(monday, {"week": monday, "days": 0, "pass_days": 0, "net": 0})
        w["days"] += 1
        w["pass_days"] += x["passed"]
        w["net"] += x["net"]
    tot["expected_pass"] = round(tot["expected_pass"], 1)
    tot["expected_hits"] = round(tot["expected_hits"], 1)
    return bal, tot, lines, list(weeks.values())


def view(rows):
    play = data.play_date(rows)
    out = []
    for key, naam, build in POCKETS:
        bal, tot, lines, weeks = _book(build, rows)
        plan = build(rows)
        out.append({"key": key, "naam": naam, "balance": bal, "totals": tot, "weeks": weeks[-8:][::-1], "lines": lines[-14:][::-1],
                    "today": list(plan[0][1]), "stop": tot["fail_now"] >= 2})
    return {"start": START.isoformat(), "capital": CAPITAL, "play_date": play.isoformat(), "started": play >= START, "pockets": out}
