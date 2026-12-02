"""007 Puzzle-Steps: 3 mahine ek lambi sheet par step 1 / step 2 / step 3 ka design (patterns/007_puzzle_steps/README.md).

Step 1 = (current mahine - 2) ki boundary, Step 2 = (current mahine - 1) ki boundary, Step 3 = current mahine ki boundary (abhi adhuri).
Boundary = design ke pehle cell se aakhri cell tak box (row) ginti, dono sire samet; har step me wahi boundary (L box).
Link = (repeat: wahi number ya palat, boundary ke pehle cell se i-ve box ki location a  ->  j-ve box ki location b). Jo link step 1 me wahi step 2 me, wahi jagah.
Ek link = ek rang. Indicator = ek hi number (laal), har boundary me kahin bhi. Sirf paas ka data; ye khoj hai, pakka pattern nahi.
"""
import datetime as dt

from . import data, partial as partial_mod

GAMES = ("FB", "GB", "GL", "DS")
COLS = ["FFB74D", "CE93D8", "80DEEA", "A5D6A7", "F48FB1", "FFF176", "90CAF9", "BCAAA4"]
RED = "FF5252"
LS = (8, 10, 12)


def cls(n):
    if n is None:                       # aadhi line me abhi na aaya hua game: kisi se mel nahi khata
        return -1
    return min(n, (n % 10) * 10 + n // 10)


def pal(n):
    return (n % 10) * 10 + n // 10


def _keyed(vals, s, L):
    """boundary [s, s+L) ke repeat link: {(i, a, j, b): ((row1, a), (row2, b))}. Sirf jaha dono cell maujood."""
    out, N = {}, len(vals)
    for i in range(L):
        if s + i >= N:
            break
        for j in range(i, L):
            if s + j >= N:
                break
            for a in range(4):
                for b in range(4):
                    if i == j and a >= b:
                        continue
                    if cls(vals[s + i][a]) == cls(vals[s + j][b]):
                        out[(i, a, j, b)] = ((s + i, a), (s + j, b))
    return out


def future_days(last, until):
    """last ke baad ke kaam ke din until tak (mahine ka aakhri din chhuti)."""
    out, d = [], last
    while True:
        d += dt.timedelta(days=1)
        if d > until:
            return out
        if not data.is_last_day(d):
            out.append(d)


def _month_end(d):
    return (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)


def _prev_ym(ym):
    return (ym[0] - (ym[1] == 1), 12 if ym[1] == 1 else ym[1] - 1)


def _months(D, ym=None):
    cur = ym or (D[-1].year, D[-1].month)
    prev1 = _prev_ym(cur)
    prev2 = _prev_ym(prev1)
    idx = lambda m: [i for i, d in enumerate(D) if (d.year, d.month) == m]
    return idx(prev2), idx(prev1), idx(cur)


FUT_EXTRA = 16      # din: Step 3 ki boundary mahine ke aakhir ke baad agle mahine tak bhi chal sakti hai (12 box ~ 14 din)


def _fut(last):
    """last ke baad ke kaam ke din: mahine ke aakhir ke baad agle mahine me bhi (boundary aage chalti rahe)."""
    return future_days(last, _month_end(last) + dt.timedelta(days=FUT_EXTRA))


def _indicator(vals, a, b, c, L, N, avoid):
    """Teeno boundary me aaya ek hi number (class). Har boundary me sirf EK cell (pehla). -> (cls, [cell, cell, cell]) ya None."""
    wins = [range(a, a + L), range(b, b + L), range(c, min(N, c + L))]
    cnts = []
    for w in wins:
        d = {}
        for r in w:
            for v in vals[r]:
                d[cls(v)] = d.get(cls(v), 0) + 1
        cnts.append(d)
    common = set(cnts[0]) & set(cnts[1]) & set(cnts[2])
    if not common:
        return None
    k = sorted(common, key=lambda x: (sum(d[x] for d in cnts), x))[0]
    cells = []
    for w in wins:
        pick = None
        for r in w:
            for g in range(4):
                if cls(vals[r][g]) == k:
                    if (r, g) not in avoid:
                        pick = (r, g)
                        break
                    pick = pick or (r, g)
            if pick and pick not in avoid:
                break
        cells.append(pick)
    return k, cells


def _same_box(vals, c, k, N):
    """Copy (shuruat c) me link k: pehle cell ka number/palat THEEK usi doori wale box par (game koi bhi; pehle design wala game).
    -> (pehla class, hit cell ya None). pehla None = abhi aaya hi nahi."""
    i, aa, j, bb = k
    if c + i >= N or cls(vals[c + i][aa]) == -1:
        return None, None
    first = cls(vals[c + i][aa])
    row = c + j
    if row < N:
        for g in [bb] + [g for g in range(4) if g != bb]:
            if i == j and g == aa:                       # flat link: wahi cell dobara nahi
                continue
            if cls(vals[row][g]) == first:
                return first, (row, g)
    return first, None


def analyse(vals, D, a, b, c, L, part=False):
    """Ek (a, b, c, L) ka poora hisaab. Step 3 (aur aage) Step 1 ki HU-BA-HU copy: link ka doosra number usi box (doori) par.
    (user, 25 Nov 2026: "jitni step 1 me ho utni hi step 2, 3, 4 me"; pehle boundary me kahin bhi aane par gin leta tha - galat.)"""
    N = len(vals)
    ka, kb = _keyed(vals, a, L), _keyed(vals, b, L)
    common = sorted(set(ka) & set(kb))
    if len(common) < 2:
        return None
    present, pend, pend2, found, missed, off = [], [], [], {}, [], {}
    for k in common:
        i, aa, j, bb = k
        first, hit = _same_box(vals, c, k, N)
        if first is None:
            pend2.append(k)
        elif hit:
            present.append(k)
            found[k] = hit
        elif c + j >= N or (part and c + j == N - 1):    # doosra box abhi poora nahi: intezaar
            pend.append((k, first))
        else:                                            # box beet gaya, number wahan nahi
            missed.append(k)
            for rr in range(c + i + 1, min(N, c + L)):   # boundary me kahin aur aaya? (sirf bataane ko, copy me nahi ginte)
                if any(cls(vals[rr][g]) == first for g in range(4)):
                    off[k] = rr
                    break
    link_cells = set()
    for k in common:
        i, aa, j, bb = k
        for s0 in (a, b):
            link_cells |= {(s0 + i, aa), (s0 + j, bb)}
        if k in present:
            link_cells |= {(c + i, aa), found[k]}
    ind = _indicator(vals, a, b, c, L, N, link_cells)
    return {"L": L, "a": a, "b": b, "c": c, "common": common, "present": present, "found": found, "pend": pend, "pend2": pend2,
            "missed": missed, "off": off, "ind": ind, "end_idx": c + L - 1, "copies": []}


def extra_copies(vals, r):
    """Step 2 ke baad aur chal rahi copy se pehle jitni baar design dobara bana (kam se kam 2 link usi box par, ek dusre par chadhe bina).
    -> [(shuruat, mile link, {link: cell})] - ye Step 3, 4, 5... bante hain, chal rahi copy aakhri."""
    out, c, L = [], r["b"] + r["L"], r["L"]
    while c + L <= r["c"]:
        found = {}
        for k in r["common"]:
            _, hit = _same_box(vals, c, k, len(vals))
            if hit:
                found[k] = hit
        if len(found) >= 2:
            out.append((c, [k for k in r["common"] if k in found], found))
            c += L
        else:
            c += 1
    return out


def _windows(rows):
    D = [r[0] for r in rows]
    vals = [list(r[1]) for r in rows]
    i2, i1, i0 = _months(D)
    return D, vals, i2, i1, i0


def window_start(D):
    """Khidki (user, 30 Nov 2026): khelne wale din ka mahina + pichhle 2. December aate hi September gaya."""
    play = data.play_date([(D[-1], None, None)])
    m = _prev_ym(_prev_ym((play.year, play.month)))
    return dt.date(m[0], m[1], 1)


def _search(vals, D, N, rem, Ls, only, part, closed=False):
    """Khidki ke andar S1 aur S2 KAHIN BHI (ek mahine me bhi, bina ek dusre par chadhe); S3 unke baad, box abhi khula.
    S1 wala mahina khidki se bahar gaya to design khatam (Oct ka S1 Dec ke ant tak, Nov ka Jan tak). -> {(L, x, y): (score, r)}"""
    first = window_start(D)
    w0 = 0 if only else next((i for i, d in enumerate(D) if d >= first), N)      # kholne par (purana design bhi) poora data
    best = {}
    for L in Ls:
        if only and only[0] != L:
            continue
        starts = range(w0, N - L + 1)
        keys = {x: _keyed(vals, x, L) for x in starts}
        for x in starts:
            lx = keys[x]
            if len(lx) < 2 or (only and only[1] != x):
                continue
            for y in range(x + L, N - L + 1):
                if only and only[2] != y:
                    continue
                if len(set(lx) & set(keys[y])) < 2:
                    continue
                fixed = only is not None and len(only) > 3
                for c in ([only[3]] if fixed else range(y + L if closed else max(y + L, N - L), N)):   # S3: S2 ke baad (aam taur par box me aaj / aage ka din bacha ho)
                    if not (fixed or closed) and (c + L - 1 < N - 1 or c + L - 1 > N - 1 + len(rem)):
                        continue
                    r = analyse(vals, D, x, y, c, L, part)
                    if not r or (not only and not (r["present"] or r["pend"] or r["pend2"])):       # kholne par: sab link chhoot gaye ho tab bhi dikhao
                        continue
                    ended = c + L - 1 < N - 1 if part else c + L - 1 <= N - 1
                    sc = (len(r["common"]), not ended, len(r["present"]), len(r["present"]) + len(r["pend"]), r["ind"] is not None)
                    key = (L, x, y)
                    if key not in best or sc > best[key][0]:
                        best[key] = (sc, r)
    return best


def _pick(best, top, only):
    out = []
    for sc, r in sorted(best.values(), key=lambda t: t[0], reverse=True):
        if only:
            return [r]
        if all(r["L"] != q["L"] or abs(r["a"] - q["a"]) > 3 or abs(r["b"] - q["b"]) > 3 for q in out):
            out.append(r)
        if len(out) >= top:
            break
    return out


def find(rows, Ls=LS, top=8, only=None, part=False):
    """-> list of analyse() dict (sabse achhe `top`). Khidki: khelne wala mahina + pichhle 2 (window_start); usse purana design nahi."""
    D = [r[0] for r in rows]
    vals = [list(r[1]) for r in rows]
    N = len(vals)
    rem = _fut(D[-1])
    out = _pick(_search(vals, D, N, rem, Ls, only, part), top, only)
    if not out and only and len(only) == 3:                  # beeta hua (box poora) design: S3 ki shuruat wahi jo sabse achhi baithe
        out = _pick(_search(vals, D, N, rem, Ls, only, part, closed=True), top, only)
    for r in out:
        r["copies"] = extra_copies(vals, r)
    return out


def pid(r, D):
    return f"steps:{r['L']}:{D[r['a']].isoformat()}:{D[r['b']].isoformat()}"


def parse_pid(p, rows):
    _, L, da, db = p.split(":")
    D = [r[0] for r in rows]
    return int(L), D.index(dt.date.fromisoformat(da)), D.index(dt.date.fromisoformat(db))


def status_of(r, N, part=False):
    ended = r["end_idx"] < N - 1 if part else r["end_idx"] <= N - 1      # aadhi line (DS baaki) ho to boundary uski tarikh par bhi khuli maani jaati hai
    if not ended:
        return "aaj"
    return "pass" if len(r["present"]) == len(r["common"]) else "fail"


def _cd(D, idx, N, fut):
    return D[idx] if idx < N else fut[idx - N]


def item(r, rows, today, part=False):
    D = [x[0] for x in rows]
    vals = [list(x[1]) for x in rows]
    N = len(vals)
    L = r["L"]
    fut = _fut(D[-1])
    st = status_of(r, N, part)
    end_d = _cd(D, r["end_idx"], N, fut)
    n_live = 3 + len(r["copies"])                                # chal rahi copy ka step number
    copies = "".join(f", Step {3 + x} {D[cc]:%d %b} se {D[cc + L - 1]:%d %b} ({len(ks)} link ki copy bani)" for x, (cc, ks, _) in enumerate(r["copies"]))
    lines = [f"Boundary {L} box (har step me barabar): Step 1 {D[r['a']]:%d %b} se {D[r['a'] + L - 1]:%d %b}, Step 2 {D[r['b']]:%d %b} se {D[r['b'] + L - 1]:%d %b}{copies}, Step {n_live} {D[r['c']]:%d %b} se {end_d:%d %b}.",
             f"{len(r['common'])} link (wahi number/palat, wahi jagah) Step 1 aur Step 2 me; Step {n_live} me USI BOX par {len(r['present'])} mila."]
    tg, aage, hint = [], [], []
    for k, cl in r["pend"]:
        i, aa, j, bb = k
        dd = _cd(D, r["c"] + j, N, fut)
        nums = sorted({cl, pal(cl)})
        one = {"game": GAMES[bb], "numbers": nums}
        if dd == today:
            tg.append(one)
        else:
            aage.append(dict(one, date=dd.isoformat()))
        hint.append(f"{'/'.join(f'{x:02d}' for x in nums)}: {'AAJ ' if dd == today else ''}{dd:%d %b} ke box me aana chahiye (box {j + 1}; design me {GAMES[bb]}, kisi bhi game me aaye to link bana).")
    for k in r["missed"]:
        i, aa, j, bb = k
        extra = f" (boundary me {D[r['off'][k]]:%d %b} ko aaya, par box alag: copy me nahi gina)" if k in r["off"] else ""
        hint.append(f"Link box {i + 1} -> box {j + 1}: {_cd(D, r['c'] + j, N, fut):%d %b} ke box me number nahi aaya{extra}.")
    if r["pend2"]:
        hint.append(f"{len(r['pend2'])} link ka pehla box abhi aage ki tarikh me (jamuni '?' box); jab pehla aaye to uska number/palat doosre box ke liye banega.")
    lines += hint
    if r["ind"]:
        k, cells = r["ind"]
        lines.append(f"Indicator (laal): {k:02d}/{pal(k):02d} har boundary me aaya (ek hi cell mark).")
    else:
        lines.append("Indicator: koi ek number teeno boundary me nahi mila (zaroori nahi, pattern phir bhi ban sakta hai).")
    lines.append("Ye khoj hai, pakka pattern nahi: random data me bhi aise 3 link mil jate hai (patterns/007_puzzle_steps/README.md).")
    if st == "pass":
        lines.append(f"PASS: Step {n_live} me saare link apne-apne box par ban gaye.")
    elif st == "fail":
        lines.append("FAIL: boundary poori hui, saare link apne box par nahi bane.")
    return {"id": pid(r, D), "kind": "steps", "name": f"Steps-{D[r['a']]:%d%b}-{D[r['b']]:%d%b}-{L}box", "status": st, "strength": "info",
            "title": f"{L} box | {len(r['common'])} link | 3 mahine ({D[r['a']]:%d %b} / {D[r['b']]:%d %b} / {D[r['c']]:%d %b})",
            "lines": lines, "end": end_d.isoformat() if st != "aaj" else None, "targets": tg if st == "aaj" else [], "aage": aage if st == "aaj" else [],
            "target": {"date": today.isoformat(), "games": ", ".join(sorted({t["game"] for t in tg})) or "aaj koi box nahi (aage)", "numbers": sorted({x for t in tg for x in t["numbers"]})} if st == "aaj" and (tg or aage or r["pend2"]) else None}


def scan(rows, asof, partial=None):
    """partial = lab.partial ka dict (aaj ke aa chuke FB/GB/GL) ya None. Aadhi line sirf is scan ke liye judti hai, record me nahi."""
    today = data.play_date(rows)
    part = partial_mod.clean(partial, rows[-1][0]) if partial else None
    prow = [partial_mod.as_row(part)] if part else []
    rows2 = list(rows) + prow
    res = find(rows2, part=bool(prow))
    items = [item(r, rows2, today, bool(prow)) for r in res]
    live = sum(1 for i in items if i["status"] == "aaj")
    extra = f" Aadhi line judi hai ({', '.join(part['results'])} aa chuke)." if part else ""
    summary = (f"3 mahine ki khidki (khelne wala mahina + pichhle 2): S1, S2 kahin bhi, S3 unke baad: {len(items)} design mile, {live} abhi chal rahe. "
               "Ye khoj hai; random data me bhi aise milan aate hai, isliye pass/fail se parkho." + extra)
    return {"summary": summary, "items": items}


# ---------------------------------------------------------------- view (3 block + ek sheet)
def c_from_title(title, pid):
    """Item ke title '(03 Sep / 18 Oct / 19 Nov)' se Step 3 ki shuruat ki tarikh (saal Step 2 ki tarikh se)."""
    import re
    m = re.search(r"\((\d{2} \w{3}) / (\d{2} \w{3}) / (\d{2} \w{3})\)", title or "")
    if not m:
        return None
    b = dt.date.fromisoformat(pid.split(":")[3])
    for y in (b.year, b.year + 1):
        try:
            d = dt.datetime.strptime(f"{m.group(3)} {y}", "%d %b %Y").date()
        except ValueError:
            continue
        if d >= b:
            return d
    return None


def view(rows, p, partial=None, c_date=None):
    from .scan_view import _row, _lt
    part = partial_mod.clean(partial, rows[-1][0]) if partial else None
    if part:
        try:
            return _view(list(rows) + [partial_mod.as_row(part)], p, True, c_date)
        except ValueError:                                       # aadhi line ke saath nahi mila: poori lines se
            pass
    return _view(rows, p, False, c_date)


def _view(rows, p, part, c_date=None):
    from .scan_view import _row, _lt
    L, a, b = parse_pid(p, rows)
    ci = next((i for i, x in enumerate(rows) if x[0] == c_date), None) if c_date else None
    res = find(rows, only=(L, a, b) + ((ci,) if ci is not None else ()), part=part)
    if not res:
        raise ValueError("Ye steps pattern ab nahi mila")
    r = res[0]
    D = [x[0] for x in rows]
    vals = [list(x[1]) for x in rows]
    N = len(vals)
    fut = _fut(D[-1])
    starts = [r["a"], r["b"]] + [cc for cc, _, _ in r["copies"]] + [r["c"]]
    last_w = len(starts) - 1                                     # chal rahi copy
    colour = [{} for _ in starts]
    for n, k in enumerate(r["common"]):
        col = COLS[n % len(COLS)]
        i, aa, j, bb = k
        for w in range(2):
            colour[w][(starts[w] + i, aa)] = col
            colour[w][(starts[w] + j, bb)] = col
        for x, (cc, _, f) in enumerate(r["copies"]):
            if k in f:
                colour[2 + x][(cc + i, aa)] = col
                colour[2 + x][f[k]] = col
        if k in r["present"]:
            colour[last_w][(r["c"] + i, aa)] = col
            colour[last_w][r["found"][k]] = col
    pend = {}
    for k, cl in r["pend"]:
        col = COLS[r["common"].index(k) % len(COLS)]
        i, aa, j, bb = k
        colour[last_w][(r["c"] + i, aa)] = col
        row = r["c"] + j
        if row < N and vals[row][bb] is not None:                # aadhi line: design wala game aa chuka, baaki koi khali game
            bb = next((g for g in range(4) if vals[row][g] is None), None)
        if bb is not None:                                       # beet chuki tarikh par asli number ke upar '?' nahi likhna
            pend[(row, bb)] = (col, "%02d?" % cl if cl == pal(cl) else "%02d/%02d?" % (cl, pal(cl)))
    for k in r["pend2"]:
        col = COLS[r["common"].index(k) % len(COLS)]
        i, aa, j, bb = k
        pend[(r["c"] + i, aa)] = (col, "?")
        pend[(r["c"] + j, bb)] = (col, "?")
    indc = set()
    if r["ind"]:
        for cell in r["ind"][1]:
            if cell:
                indc.add(cell)

    def rowfor(idx, w):
        known = idx < N
        dd = D[idx] if known else fut[idx - N]
        c, kind, txt = [None] * 4, [None] * 4, [None] * 4
        ind = [False] * 4
        half = part and idx == N - 1                              # aadhi line: jo aaye wo txt me, baaki khali
        for g in range(4):
            cell = (idx, g)
            if cell in colour[w]:
                c[g], kind[g] = colour[w][cell], "step"
            if w == last_w and cell in pend:
                c[g], kind[g], txt[g] = _lt(pend[cell][0]), "light", pend[cell][1]
            if cell in indc and known:
                ind[g] = True
                if c[g] is None:
                    c[g], kind[g] = RED, "step"
        if half:
            for g in range(4):
                if vals[idx][g] is not None:
                    txt[g] = "%02d" % vals[idx][g]
        return dd, (None if half else (vals[idx] if known else None)), c, kind, txt, ind

    blocks = []
    for w in range(len(starts)):
        rr = []
        for i in range(L):
            dd, v, c, kind, txt, ind = rowfor(starts[w] + i, w)
            rr.append(_row(dd.isoformat(), v, c, kind, txt))
        nm = f"STEP {w + 1}" + (" (chal rahi)" if w == last_w else "")
        blocks.append({"label": f"{nm}: {D[starts[w]]:%d %b} se, {L} box", "rows": rr})
    # ek sheet: teeno mahine upar-neeche
    first_month = (D[r["a"]].year, D[r["a"]].month)
    srows = []
    stepof = {}
    for w in range(len(starts)):
        for i in range(L):
            stepof[starts[w] + i] = (w + 1, i)
    idxs = [i for i, d in enumerate(D) if (d.year, d.month) >= first_month]
    last_idx = max(idxs[-1], r["c"] + L - 1)
    for idx in range(idxs[0], last_idx + 1):
        w = stepof.get(idx)
        dd, v, c, kind, txt, ind = rowfor(idx, (w[0] - 1) if w else last_w)
        edge = ""
        if w:
            edge = "startend" if L == 1 else ("start" if w[1] == 0 else ("end" if w[1] == L - 1 else ""))
        srows.append({"date": dd.isoformat(), "v": v, "c": c, "kind": kind, "txt": txt, "step": w[0] if w else 0, "edge": edge, "ind": ind})
    # baaki mahine ke baache hue future din (mahine ke aakhir tak)
    for dd in [d for d in fut[max(0, last_idx - (N - 1)):] if d <= _month_end(D[-1])]:         # baaki mahine ke din (agle mahine ke sirf utne jo boundary ko chahiye)
        srows.append({"date": dd.isoformat(), "v": None, "c": [None] * 4, "kind": [None] * 4, "txt": [None] * 4, "step": 0, "edge": "", "ind": [False] * 4})
    legend = [{"color": COLS[n % len(COLS)], "text": f"Link {n + 1}: boundary ke {k[0] + 1}-ve box ki {GAMES[k[1]]} -> {k[2] - k[0]} box baad {GAMES[k[3]]} (wahi number/palat)"} for n, k in enumerate(r["common"])]
    if r["ind"]:
        legend.append({"color": RED, "text": f"Indicator {r['ind'][0]:02d}/{pal(r['ind'][0]):02d} (har boundary me ek cell)"})
    note = ("Step 1 upar, phir uski copy Step 2, 3... niche; aakhri step chal rahi copy. Moti border = boundary (har step me %d box). "
            "Ek link = ek rang, aur har step me wahi doori (box). Laal = indicator. Halka rang '?' = aane wala box.") % L
    title = f"Puzzle-Steps: {L} box, {len(r['common'])} link"
    if r["pend"] or r["pend2"]:
        legend.append({"color": "#9e9e9e", "text": "'?' = aane wale din ka box (abhi result nahi). Beet chuki tarikh par '?' nahi likhte: wahan asli number dikhta hai."})
    return {"id": p, "title": title, "note": note, "blocks": blocks, "stack": {"rows": srows, "legend": legend, "note": note}}
