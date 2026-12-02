"""Hafta jaanch: jo cheez chal rahi thi, kya wo badal rahi hai? Sirf padhta hai - app, tokri, data kuch nahi badalta.

  python scripts/hafta_jaanch.py                 # aaj tak
  python scripts/hafta_jaanch.py --tak 2026-11-28
  python scripts/hafta_jaanch.py --likho         # report data/hafta_report.txt me bhi (daily.yml har update par)

Guna = asli hit / random umeed (utni hi jodi). 1.00 = random.
Niyam (pehle se tay; badlo to HANDOFF me likho):
  haal  : pichle 182 din; guna-2SE > 1 = AAGE, guna+2SE < 1 = PEECHE, warna random jaisa (60 din se kam = data kam)
  BADLAV: pichle 56 din banaam unse pehle ke 365 din me farak 2.5 SE ya zyada, YA haal pichle hafte se alag
Alarm ka matlab "dobara parakho" hai, "tarika badlo" nahi. Badlav sirf user ki haan se (Dec-Jan ki 30 jodi parakh chal rahi hai).
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import baar, data, pockets  # noqa: E402
from lab import window as meri_window  # noqa: E402   (is file me "window" naam ka apna function hai)

HAAL_DIN, NAYE_DIN, PURANE_DIN, MIN_HAAL, ALARM_Z = 182, 56, 365, 60, 2.5


def pal(n):
    return (n % 10) * 10 + n // 10


def murda3(past):
    return {x for _, vals, _ in past[-3:] for n in vals for x in (n, pal(n))}


def computed(rows, since):
    """Sirf results se banne wali cheezein: har din sirf us din se pehle ka data. -> {naam: [(din, jodi, result)]}"""
    out = {"haal wali 30": [], "murda (3 din, palat)": [], "baar ki jodi": []}
    for i, (d, vals, _) in enumerate(rows):
        if d < since or i < 30:
            continue
        past = rows[:i]
        out["haal wali 30"].append((d, pockets.haal30(past), vals))
        out["murda (3 din, palat)"].append((d, murda3(past), vals))
        out["baar ki jodi"].append((d, set(baar.tokri(past, d.weekday(), asof=d)["numbers"]), vals))
    return out


def locked(rows, window_log, state):
    """App ki us din lock hui tokri (jo sach me pehle bani thi)."""
    res = {d: vals for d, vals, _ in rows}
    out = {}

    def add(name, day, nums):
        d = dt.date.fromisoformat(day)
        if d in res and nums:
            out.setdefault(name, []).append((d, set(nums), res[d]))

    # 30 jodi: window_log (150 din tak) + pockets.json (kabhi kaata nahi jata); result ke baad bani (late / 25 Nov se pehle) tokri nahi ginti
    top = {day: [x["n"] for x in v.get("top30", [])] for day, v in window_log.get("days", {}).items() if day >= meri_window.START.isoformat() and not v.get("late")}
    top.update({day: v["lists"]["top30"] for day, v in state.get("days", {}).items() if not v.get("late") and v.get("lists", {}).get("top30")})
    for day in sorted(top):
        add("lock: 30 jodi", day, top[day])
    for day, v in sorted(state.get("days", {}).items()):
        if v.get("late"):
            continue
        for key, nums in v.get("lists", {}).items():
            if key != "top30":
                add(f"lock: {key}", day, nums)
    return out


def guna(items):
    hit = exp = var = 0.0
    for _, nums, vals in items:
        p = len(nums) / 100
        hit += sum(x in nums for x in vals)
        exp += len(vals) * p
        var += len(vals) * p * (1 - p)
    if not exp:
        return None, None
    return hit / exp, var ** 0.5 / exp


def window(items, end, days):
    return [x for x in items if end - dt.timedelta(days=days) < x[0] <= end]


def haal(items, end):
    w = window(items, end, HAAL_DIN)
    g, se = guna(w)
    if len(w) < MIN_HAAL or g is None:
        return "data kam"
    return "AAGE" if g - 2 * se > 1 else "PEECHE" if g + 2 * se < 1 else "random jaisa"


def ladi(flags):
    """-> (sabse lambi pass, sabse lambi fail, abhi: +n pass / -n fail)"""
    best = {True: 0, False: 0}
    run, last = 0, None
    for f in flags:
        run = run + 1 if f == last else 1
        last = f
        best[f] = max(best[f], run)
    return best[True], best[False], run if last else -run


def check(items, end):
    items = [x for x in items if x[0] <= end]
    if not items:
        return None
    recent = window(items, end, NAYE_DIN)
    before = window(items, end - dt.timedelta(days=NAYE_DIN), PURANE_DIN)
    z = None
    if len(recent) >= 28 and len(before) >= 180:
        (a, sa), (b, sb) = guna(recent), guna(before)
        z = (a - b) / (sa ** 2 + sb ** 2) ** 0.5
    now, old = haal(items, end), haal(items, end - dt.timedelta(days=7))
    why = []
    if z is not None and abs(z) >= ALARM_Z:
        why.append(f"pichle {NAYE_DIN} din {'upar' if z > 0 else 'neeche'} (z {z:+.1f})")
    if now != old and "data kam" not in (now, old):
        why.append(f"haal {old} -> {now}")
    p, f, cur = ladi([any(x in nums for x in vals) for _, nums, vals in window(items, end, HAAL_DIN)])
    return {"din": len(items), "naye": guna(recent)[0], "haal_guna": guna(window(items, end, HAAL_DIN))[0],
            "saal": guna(window(items, end, PURANE_DIN))[0], "haal": now, "lambi_pass": p, "lambi_fail": f, "abhi": cur, "alarm": why}


def load_json(name):
    path = ROOT / "data" / name
    return json.loads(path.read_text()) if path.exists() else {}


def report(end):
    """-> report ka text (end tarikh tak)."""
    out = []
    say = out.append
    rows = data.load()
    end = end or rows[-1][0]
    rows = [r for r in rows if r[0] <= end]
    things = computed(rows, end - dt.timedelta(days=HAAL_DIN + PURANE_DIN + 14))
    things.update(locked(rows, load_json("window_log.json"), load_json("pockets.json")))
    say(f"HAFTA JAANCH - {end:%d %b %Y} tak (guna 1.00 = random; ladi pichle 6 mahine ki; sirf kagaz ka puzzle)\n")
    alarms = []
    fmt = lambda v: "  - " if v is None else f"{v:.2f}"  # noqa: E731
    for name, items in things.items():
        r = check(items, end)
        if not r:
            continue
        cur = f"{abs(r['abhi'])} {'pass' if r['abhi'] > 0 else 'fail'}"
        say(f"{name}\n  din {r['din']} | 8 hafte {fmt(r['naye'])} | 6 mahine {fmt(r['haal_guna'])} | 1 saal {fmt(r['saal'])} | {r['haal']}"
              f"\n  lambi pass {r['lambi_pass']} | lambi fail {r['lambi_fail']} | abhi lagatar {cur}")
        alarms += [f"{name}: {w}" for w in r["alarm"]]
    say("\nBADLAV KE ISHARE:" if alarms else "\nBADLAV KA ISHARA: koi nahi")
    for a in alarms:
        say("  ! " + a)

    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tak", help="is tarikh tak (YYYY-MM-DD)")
    ap.add_argument("--likho", action="store_true", help="data/hafta_report.txt me bhi likho")
    args = ap.parse_args()
    text = report(dt.date.fromisoformat(args.tak) if args.tak else None)
    print(text, end="")
    if args.likho:
        (ROOT / "data" / "hafta_report.txt").write_text(text)


if __name__ == "__main__":
    main()
