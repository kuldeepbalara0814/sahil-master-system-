"""Sahil Lab web server (Flask).

Chalane ke liye:  gunicorn lab_server:app --workers 1 --threads 4 --timeout 120 --bind 0.0.0.0:$PORT
Env:  GITHUB_TOKEN (likhne ke liye), ADMIN_PIN (likhne wale kaam ka PIN), GITHUB_REPO, GITHUB_BRANCH,
      LAB_SYNC=0 (sirf local files), LAB_DATA_DIR
"""
import calendar
import datetime as dt
import hmac
import json
import os
import re
import shutil
import threading
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
SYNC_ON = os.environ.get("LAB_SYNC", "1") != "0" and bool(os.environ.get("GITHUB_REPO") or os.environ.get("RENDER"))
DATA_DIR = os.environ.get("LAB_DATA_DIR") or (os.path.join("/tmp", "sahil_lab_data") if SYNC_ON else os.path.join(ROOT, "data"))
os.makedirs(DATA_DIR, exist_ok=True)
if DATA_DIR != os.path.join(ROOT, "data"):                      # shuru ki files repo se
    for f in os.listdir(os.path.join(ROOT, "data")):
        if f.endswith((".csv", ".json")) and not os.path.exists(os.path.join(DATA_DIR, f)):
            shutil.copy(os.path.join(ROOT, "data", f), os.path.join(DATA_DIR, f))
os.environ["LAB_DATA_FILE"] = os.path.join(DATA_DIR, "results.csv")

from flask import Flask, Response, jsonify, request, send_file, send_from_directory   # noqa: E402
from werkzeug.exceptions import HTTPException                              # noqa: E402

from lab import active, card, mcp_endpoint, mcp_tools, reqbox, alerts, pockets, fetcher, ank_chal, help_bot, partial, tick, yaad, window, backtest, baar, band, data, dost_sheet, ds_rule, steps, testing, export_all, export_xlsx, friends, gamefiles, gapchain, gh, hits, idea, monitor, paper, picks, rank, scan_view, scanner, update            # noqa: E402

app = Flask(__name__, static_folder=os.path.join(ROOT, "lab_static"), static_url_path="/static")
ADMIN_PIN = os.environ.get("ADMIN_PIN", "")
SYNC = gh.Sync(DATA_DIR, os.environ.get("GITHUB_REPO", "kuldeepbalara0814/sahil-master-system-"),
               os.environ.get("GITHUB_BRANCH", "main"), os.environ.get("GITHUB_TOKEN", "")) if SYNC_ON else None
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_lock = threading.RLock()                                       # sirf rows ka cache
_run_lock = threading.RLock()                                   # lambi cheez (fetch/update): cache wali lock nahi rokti
_wlock = threading.RLock()                                      # JSON files ka padho-badlo-likho ek saath ek hi thread
_cache = {"key": None, "rows": None, "friends": None}
_yaad_lock = threading.Lock()
_fail, MAX_FAILS, WINDOW = {}, 8, 600


def err(msg, code=400):
    return jsonify({"error": msg}), code


def jpath(name):
    return os.path.join(DATA_DIR, name)


def jload(name, default):
    try:
        with open(jpath(name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def jsave(name, obj):
    update._save_json(jpath(name), obj)


SCAN_COOLDOWN = 30        # second (dono manual scan route ke liye ek hi ghadi)
_cool_t = {}


def cooldown(name, seconds):
    """Bina PIN wale bhari route par spam roko: hal hi me chala ho to 429. -> None (chalao) ya (jawab)."""
    now = time.time()
    last = _cool_t.get(name, 0)
    if now - last < seconds:
        return err(f"Abhi abhi hi scan hua hai. {int(seconds - (now - last)) + 1} second baad dobara dabao.", 429)
    _cool_t[name] = now
    return None


def _ts(s):
    """fetch_log ka samay: bina offset wala purana = UTC, +05:30 wala naya. Sorting ke liye ek hi paimane me."""
    try:
        t = dt.datetime.fromisoformat(str(s))
    except ValueError:
        return dt.datetime.min.replace(tzinfo=dt.timezone.utc)
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def last_fetch(flog):
    """Sabse naya fetch (file me 06:45 ke baad 04:07 likha ho to bhi 06:45 hi naya maana jaye)."""
    return max(flog, key=lambda x: _ts(x.get("time"))) if flog else None


def locked(fn):
    """Write route: padhna-badalna-likhna ek ke baad ek (do click ek saath aayen to ek ka badlav na khoye)."""
    def wrap(*a, **k):
        with _wlock:
            return fn(*a, **k)
    wrap.__name__ = fn.__name__
    return wrap


_updating = [0]                                                  # fetch/update chal raha ho to beech me pull nahi (files na dabein)


def refresh():
    """GitHub se taaza files (agar sync on ho)."""
    if SYNC and not _updating[0]:
        try:
            SYNC.pull()
        except gh.SyncError as e:
            app.logger.warning("sync: %s", e)


def state():
    refresh()
    rows = data.load(jpath("results.csv"))
    key = (len(rows), rows[-1][0])
    with _lock:
        if _cache["key"] != key:
            _cache.update(key=key, rows=rows, friends=friends.Friends(rows))
        return _cache["rows"], _cache["friends"]


def persist(names, message):
    """GitHub par save. Sync on ho aur token na ho to error (warna restart par data gayab ho jaata)."""
    if SYNC:
        SYNC.push(names, message)        # token na ho to SyncError
        return True
    return False


def check_write():
    if not ADMIN_PIN:
        if SYNC_ON:
            return {"error": "Server par ADMIN_PIN set nahi hai, isliye likhna band hai."}, 503
        return None
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "?").split(",")[-1].strip()     # aakhri entry proxy ki hai (pehli client nakli bhej sakta hai)
    now = time.time()
    if len(_fail) > 500:
        for k in [k for k, v in _fail.items() if not v or now - v[-1] >= WINDOW]:
            del _fail[k]
    _fail[ip] = [t for t in _fail.get(ip, []) if now - t < WINDOW]
    if len(_fail[ip]) >= MAX_FAILS:
        return {"error": "Bahut galat PIN. 10 minute baad try karo."}, 429
    if not hmac.compare_digest(request.headers.get("X-Admin-Pin", "").encode(), ADMIN_PIN.encode()):
        _fail[ip].append(now)
        return {"error": "PIN galat hai."}, 401
    return None


def guarded(fn):
    def wrap(*a, **k):
        denied = check_write()
        if denied:
            return jsonify(denied[0]), denied[1]
        return fn(*a, **k)
    wrap.__name__ = fn.__name__
    return wrap


def num(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if 0 <= n <= 99 else None


# ---------------- pages / status ----------------
@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/healthz")
def healthz():
    return jsonify({"status": "ok"})


STATE_FILES = ["results.csv", "paper_ledger.json", "active_log.json", "hit_log.json", "review_log.json", "play_log.json", "manual_results.json",
               "boards.json", "ideas.json", "fetch_log.json", "drift_log.json", "patterns_today.json", "window_log.json", "help_requests.json", "partial_results.json", "alerts.json", "tick_log.json", "pockets.json", "cards.json", "duet_requests.json"]


@app.get("/api/health")
def api_health():
    """Sehat ek nazar me: aakhri data tarikh, aakhri scan (kab/kaise), galtiyan, state files ka size (badhte to nahi?). Kuch likhta nahi."""
    return jsonify(health_data())


def health_data():
    """/api/health aur MCP 'sehat' tool dono ka ek hi hisaab (kuch likhta nahi)."""
    rows, _ = state()
    now = dt.datetime.now(IST)
    exp = expected_last(now)
    flog = jload("fetch_log.json", [])
    alog = jload("active_log.json", None) or {}
    scans = alog.get("scans") or []
    rep = jload("patterns_today.json", None) or {}
    sizes = {}
    for n in STATE_FILES:
        try:
            sizes[n] = os.path.getsize(jpath(n))
        except OSError:
            sizes[n] = None
    return {"ok": rows[-1][0] >= exp and not rep.get("errors"), "now_ist": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "last_date": rows[-1][0].isoformat(), "expected_last": exp.isoformat(), "behind_days": max(0, (exp - rows[-1][0]).days),
            "days": len(rows), "play_date": data.play_date(rows).isoformat(),
            "last_scan": scans[-1] if scans else None, "scan_asof": rep.get("asof"), "scan_errors": rep.get("errors") or [],
            "last_fetch": last_fetch(flog), "github": bool(SYNC), "can_write": bool(SYNC and SYNC.can_write) or not SYNC_ON,
            "data_problems": data.validate(rows)[:10], "file_bytes": sizes,
            "partial": cur_partial(rows), "due": tick.due(now, rows, cur_partial(rows)), "auto_last": _auto.get("last")}


_auto = {"t": 0.0, "running": False}
_pings = []                                    # bahar ki ghadi (cron-job.org) ke aakhri ping ka waqt (memory me; restart par khali)


def expected_last(now):
    """Is waqt tak jiski poori line (DS samet, subah 5:30 ko khulta hai) aa chuki honi chahiye."""
    d = now.date() - dt.timedelta(days=1 if (now.hour, now.minute) >= (5, 45) else 2)
    while data.is_last_day(d):                        # mahine ke aakhri din chhuti, line nahi
        d -= dt.timedelta(days=1)
    return d


def _run_update(stake=5):
    """Site se result lao aur sab hisaab (pull -> update). Is dauran doosra pull ya likhna beech me nahi aata. -> (rep, kuch badla?)"""
    with _run_lock:
        if SYNC:
            SYNC.pull(force=True)
        _updating[0] += 1
        try:
            with _wlock:
                rep = update.run(fetch=True, stake=stake, data_dir=DATA_DIR, pause=1.0)
        finally:
            _updating[0] -= 1
            _cache["key"] = None
        changed = bool(rep["added"] or rep["settled"] or rep["new_bets"] or rep.get("partial_new") or rep.get("alert"))
        return rep, changed


def _tick_note(entry):
    """Server ki auto-fetch koshish ka pakka record (app so jaye to bhi pata rahe). Ek hi ghante me wahi haal dobara ho to nahi likhte."""
    log = jload("tick_log.json", [])
    last = log[-1] if log else {}
    same = (not entry.get("changed") and last.get("errors") == entry.get("errors") and last.get("due") == entry.get("due")
            and last.get("time", "")[:13] == entry["time"][:13])          # [:13] = tarikh + ghanta
    if same:
        return
    log.append(entry)
    jsave("tick_log.json", log[-60:])
    try:
        persist(["tick_log.json"], "auto fetch koshish ka record")
    except Exception as e:
        app.logger.warning("tick log: %s", e)


def _auto_run():
    changed = False
    try:
        baaki = _auto.get("due") or []
        rep, changed = _run_update()
        _auto["last"] = {"due": baaki, "time": rep["time"], "added": rep["added"], "new": rep.get("partial_new") or [], "errors": [str(e)[:160] for e in rep["errors"]][:3]}
        if rep["errors"] and not changed:                        # server se site nahi khuli: GitHub Action se turant mangao
            code, _ = SYNC.dispatch()
            _auto["last"]["action_chalayi"] = code == 204
        if changed:
            with _run_lock:
                persist(gh.FILES, f"auto fetch {rep['last_date']} {' '.join(rep.get('partial_new') or [])}".strip())
    except Exception as e:
        app.logger.exception("auto fetch fail")
        _auto["last"] = {"time": dt.datetime.now(IST).isoformat(timespec="seconds"), "errors": [f"{type(e).__name__}: {str(e)[:160]}"]}
    finally:
        _auto["running"] = False
        if _auto.get("last"):
            _tick_note({k: v for k, v in dict(_auto["last"], changed=changed).items()})


def maybe_auto_fetch(rows):
    """App ki apni ghadi: koi result aa jana chahiye tha aur nahi hai to server khud le aata hai (10 min me ek baar).
    GitHub ka schedule der karta hai/chhod deta hai, isliye uske bharose nahi. -> True agar abhi koshish shuru hui."""
    if not (SYNC and SYNC.can_write) or _auto["running"] or time.time() - _auto["t"] < tick.GAP:
        return False
    baaki = tick.due(dt.datetime.now(IST), rows, cur_partial(rows))
    if not baaki:
        return False
    _auto["t"], _auto["running"], _auto["due"] = time.time(), True, baaki
    threading.Thread(target=_auto_run, daemon=True).start()
    return True


_diag = {"t": 0.0, "out": None}


@app.get("/api/diag/site")
def api_diag_site():
    """Kya ye server result wali site khol pa raha hai? (sirf jaanch; kuch save nahi). 10 minute me ek baar hi asli koshish."""
    if _diag["out"] is None or time.time() - _diag["t"] >= 600:
        _diag["t"] = time.time()
        now = dt.datetime.now(IST)
        try:
            fetcher.parse_month(fetcher.fetch_month(now.year, now.month, timeout=20, retries=0), now.year, now.month)
            _diag["out"] = {"khuli": True, "time": now.isoformat(timespec="seconds")}
        except Exception as e:
            _diag["out"] = {"khuli": False, "time": now.isoformat(timespec="seconds"), "galti": str(e)[:200]}
    return jsonify(_diag["out"])


@app.get("/api/tick")
def api_tick():
    """Bahar ki ghadi (jaise cron-job.org) yahan ping kare to app jaagta hai aur baaki result le aata hai. Koi PIN/data nahi;
    andar 10 minute ki rok hai, isliye zyada ping se kuch nahi hota."""
    _pings.append(dt.datetime.now(IST).isoformat(timespec="seconds"))
    del _pings[:-30]
    rows, _ = state()
    started = maybe_auto_fetch(rows)
    return jsonify({"started": started, "running": _auto["running"], "due": tick.due(dt.datetime.now(IST), rows, cur_partial(rows)),
                    "last": _auto.get("last"), "pings": _pings[-5:], "pings_count": len(_pings)})


@app.get("/api/status")
def status():
    rows, _ = state()
    fetching = maybe_auto_fetch(rows)
    flog = jload("fetch_log.json", [])
    return jsonify({"last_date": rows[-1][0].isoformat(), "days": len(rows), "play_date": data.play_date(rows).isoformat(),
                    "github": bool(SYNC), "can_write": bool(SYNC and SYNC.can_write) or not SYNC_ON, "pin_required": bool(ADMIN_PIN),
                    "last_fetch": last_fetch(flog), "auto_fetching": fetching, "last_ping": _pings[-1] if _pings else None,
                    "expected_last": expected_last(dt.datetime.now(IST)).isoformat(), "behind_days": max(0, (expected_last(dt.datetime.now(IST)) - rows[-1][0]).days), "today_ist": dt.datetime.now(IST).date().isoformat()})


# ---------------- dost ----------------
@app.get("/api/friends/<int:x>")
def api_friends(x):
    if not 0 <= x <= 99:
        return err("0 se 99 ka number")
    _, fr = state()
    return jsonify(fr.table(x))


@app.get("/api/drift")
def api_drift():
    refresh()                                   # GitHub se taaza drift_log
    log = jload("drift_log.json", [])
    return jsonify(log[-14:][::-1])


@app.get("/api/overview/<period>")
def api_overview(period):
    """Har number ka sabse bada dost (poora / pichle 3 mahine / is mahina) - ek nazar me."""
    if period not in ("poora", "last3m", "month"):
        return err("period galat")
    _, fr = state()
    out = []
    for x in range(100):
        t = friends.top_friends(fr.cnt[period], x, 3)
        out.append({"number": x, "top": [{"n": f["n"], "together": f["together"]} for f in t], "seen": int(fr.cnt[period][2][x])})
    return jsonify(out)


# ---------------- record (range + Excel) ----------------
def _range():
    try:
        a = dt.date.fromisoformat(request.args["from"]) if request.args.get("from") else None
        b = dt.date.fromisoformat(request.args["to"]) if request.args.get("to") else None
    except ValueError:
        return None, None, "Tarikh galat (YYYY-MM-DD)"
    if a and b and a > b:
        return None, None, "'Se' tarikh 'Tak' se badi hai"
    return a, b, None


@app.get("/api/record")
def api_record():
    a, b, e = _range()
    if e:
        return err(e)
    rows, _ = state()
    sel = export_xlsx.select(rows, a, b)
    return jsonify({"first": rows[0][0].isoformat(), "last": rows[-1][0].isoformat(), "count": len(sel),
                    "rows": [[d.isoformat(), *v] for d, v, _ in sel]})


def _gap(rows):
    """?gaps=3,4,5&days=15&show=all  -> gapchain natija (gaps na ho to None)."""
    if request.args.get("gaps") is None:
        return None
    try:
        gaps = [int(x) for x in request.args["gaps"].split(",") if x.strip()]
        days = int(request.args.get("days", 15))
    except ValueError:
        raise ValueError("gaps/days sankhya hone chahiye")
    if not gaps:
        raise ValueError("Kam se kam ek gap chuno")
    return gapchain.find(rows, gaps, days, show=request.args.get("show", "all"))


@app.get("/api/baar/all")
def api_baar_all():
    """Saatho din ki tokri (Ravi se Shani) ek saath, kab-kab aaya samet."""
    rows, _ = state()
    try:
        days = int(request.args.get("days", 365))
    except ValueError:
        return err("days sankhya hona chahiye")
    if days not in (0, 365, 1095, 1825):
        return err("days 365, 1095, 1825 ya 0 (poora) hona chahiye")
    r = baar.all_days(rows, days)
    r["play_date"] = data.play_date(rows).isoformat()
    r["today_weekday"] = data.play_date(rows).weekday()
    return jsonify(r)


@app.get("/api/baar")
def api_baar():
    """?weekday=0..6 (nahi diya to aaj khelne ki tarikh ka) &days=365|1095|0(poora). Is baar ki tokri (6 number + palat)."""
    rows, _ = state()
    play = data.play_date(rows)
    try:
        wd = int(request.args.get("weekday", play.weekday()))
        days = int(request.args.get("days", 365))
    except ValueError:
        return err("weekday aur days sankhya hone chahiye")
    if not 0 <= wd <= 6 or days not in (0, 365, 1095, 1825):
        return err("weekday 0-6 (Somvar=0) aur days 365, 1095, 1825 ya 0 (poora) hona chahiye")
    r = baar.tokri(rows, wd, days)
    r["play_date"] = play.isoformat()
    r["is_today"] = wd == play.weekday()
    return jsonify(r)


@app.get("/api/band")
def api_band():
    try:
        m = max(1, min(int(request.args.get("min", 15)), 400))
    except ValueError:
        return err("min sankhya hona chahiye")
    rows, _ = state()
    r = band.status(rows, m)
    r["history"] = band.history(rows, m)
    return jsonify(r)


# ---------------- pattern window (lamba mahine-jorna table + rang save) ----------------
def _months(start, n):
    out, y, m = [], start.year, start.month
    for _ in range(n):
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


@app.get("/api/pattern/sheet")
def api_pattern_sheet():
    """?from=YYYY-MM&months=3[&gaps=3,4&days=15] -> har calendar din ki ek row (mahine upar-niche jude)."""
    rows, _ = state()
    try:
        if request.args.get("from"):
            y, m = [int(x) for x in request.args["from"].split("-")[:2]]
            start = dt.date(y, m, 1)
        else:
            start = None
        n = max(1, min(int(request.args.get("months", 3)), 12))
        gap = _gap(rows)
    except (ValueError, TypeError) as e:
        return err(str(e) or "from/months galat")
    if start is None:                                         # pichle n mahine (aakhri line ka mahina samet)
        ly, lm = rows[-1][0].year, rows[-1][0].month
        k = ly * 12 + lm - 1 - (n - 1)
        start = dt.date(k // 12, k % 12 + 1, 1)
    if not 1990 <= start.year <= 2100:
        return err("from saal 1990 se 2100 ke beech ho")
    by = {d: v for d, v, _ in rows}
    out = []
    for y, m in _months(start, n):
        for day in range(1, calendar.monthrange(y, m)[1] + 1):
            d = dt.date(y, m, day)
            out.append([d.isoformat(), by.get(d)])
    res = {"from": start.strftime("%Y-%m"), "months": n, "last": rows[-1][0].isoformat(), "days": out}
    if gap:
        res["gap"] = {k: gap[k] for k in ("start", "end", "gaps", "legend", "chains")}
        res["marks"] = gapchain.marks(gap)
    return jsonify(res)


@app.get("/api/pattern/boards")
def api_boards():
    return jsonify(jload("boards.json", []))


@app.post("/api/pattern/save")
@guarded
@locked
def api_board_save():
    b = request.get_json(silent=True) or {}
    cells = b.get("cells") or {}
    if not isinstance(cells, dict) or len(cells) > 4000:
        return err("Rang wale cell galat ya bahut zyada")
    clean = {}
    for k, c in cells.items():
        try:
            d, g = str(k).split("|")
            dt.date.fromisoformat(d)
            assert int(g) in range(4) and re.fullmatch(r"[0-9A-Fa-f]{6}", str(c))
        except (ValueError, AssertionError):
            return err("Cell ya rang galat: " + str(k)[:20])
        clean[f"{d}|{int(g)}"] = str(c).upper()
    boards = jload("boards.json", [])
    name = str(b.get("name") or "Mera pattern")[:60]
    bid = b.get("id")
    try:
        months = max(1, min(int(b.get("months", 3)), 12))
    except (TypeError, ValueError):
        return err("months sankhya hona chahiye")
    item = {"id": bid or int(time.time() * 1000), "name": name, "from": str(b.get("from", ""))[:7], "months": months,
            "cells": clean, "saved": dt.datetime.now(IST).isoformat(timespec="minutes")}
    if bid and any(x.get("id") == bid for x in boards):
        boards = [item if x.get("id") == bid else x for x in boards]
    else:
        if len(boards) >= 40:
            return err("40 se zyada pattern save nahi ho sakte. Purane hata do.")
        boards.insert(0, item)
    jsave("boards.json", boards)
    try:
        persist(["boards.json"], "pattern: save")
    except gh.SyncError as e:
        return err(str(e), 502)
    return jsonify({"ok": True, "id": item["id"], "count": len(boards)})


@app.get("/api/pattern/xlsx")
def api_board_xlsx():
    """Save kiye hue board ka Excel: ?id=<board id>"""
    rows, _ = state()
    bid = request.args.get("id", "")
    b = next((x for x in jload("boards.json", []) if str(x.get("id")) == bid), None)
    if not b:
        return err("Ye pattern save kiya hua nahi mila", 404)
    name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in str(b.get("name", "Pattern")))[:60] or "Pattern"
    return Response(export_all.board_xlsx(rows, b), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"'})


@app.post("/api/pattern/delete")
@guarded
@locked
def api_board_delete():
    bid = (request.get_json(silent=True) or {}).get("id")
    boards = [x for x in jload("boards.json", []) if x.get("id") != bid]
    jsave("boards.json", boards)
    try:
        persist(["boards.json"], "pattern: delete")
    except gh.SyncError as e:
        return err(str(e), 502)
    return jsonify({"ok": True, "count": len(boards)})


# ---------------- pattern scan (sikhaye hue pattern roz apne aap) ----------------
def save_scan(rep, source="auto", push=False):
    """Scan save karo + active_log me milao. push=True (manual) to GitHub par bhi (galti response na roke)."""
    with _wlock:
        _save_scan(rep, source, push)


def _save_scan(rep, source, push):
    names = ["patterns_today.json"]
    try:                                                       # merge pehle: wo items par "new" nishan lagata hai
        jsave("active_log.json", active.close_dropped(active.merge(jload("active_log.json", None) or active.new_log(), rep, source=source), rep, state()[0]))
        names.append("active_log.json")
    except Exception:
        app.logger.exception("active log merge fail")
    try:                                                       # hit hue map: pehle purane andaze ka hisaab, phir naye andaze rakho
        rws, _ = state()
        hs = jload("hit_log.json", None) or hits.new_state()
        hits.settle(hs, rws, partial.merged_results(jload("manual_results.json", {}), cur_partial(rws)), active.now_ist().date())
        hits.archive(hs, rep)
        jsave("hit_log.json", hs)
        names.append("hit_log.json")
    except Exception:
        app.logger.exception("hit log fail")
    try:                                                       # har list ka kagaz ka pocket (din me ek baar lock)
        rws, _ = state()
        ps = jload("pockets.json", None) or pockets.new_state()
        if pockets.record(ps, rep, rws, partial.merged_results(jload("manual_results.json", {}), cur_partial(rws))):
            jsave("pockets.json", ps)
            names.append("pockets.json")
    except Exception:
        app.logger.exception("pocket fail")
    try:                                                       # Meri Window: us din ki tokri (naye Naksha + top 30) ek baar lock
        rws, _ = state()
        wl = jload("window_log.json", None) or window.new_state()
        if window.record(wl, rep, rws, partial.merged_results(jload("manual_results.json", {}), cur_partial(rws))):
            jsave("window_log.json", wl)
            names.append("window_log.json")
    except Exception:
        app.logger.exception("window log fail")
    try:                                                       # roz ka card (017): DS ke baad ki lock tokri se, din me ek baar
        rws, _ = state()
        cs = jload("cards.json", None) or card.new_state()
        if card.make(cs, rws, rep, jload("pockets.json", None))[0]:
            jsave("cards.json", cs)
            names.append("cards.json")
    except Exception:
        app.logger.exception("card fail")
    jsave("patterns_today.json", rep)
    if push:
        try:
            persist(names, "pattern scan (manual)")
        except Exception as e:
            app.logger.warning("scan persist: %s", e)


def cur_partial(rows):
    """Aaj ki aadhi line (jo game aa chuke) ya None."""
    return partial.clean(jload("partial_results.json", None), rows[-1][0])


def scan_today(rows):
    """Aaj ka scan (saved agar taaza ho, warna abhi chalao; ye 'auto' gina jaata hai). Sirf poori lines se: mapping DS ke baad hi badalti hai."""
    rep = jload("patterns_today.json", None)
    if not rep or rep.get("asof") != rows[-1][0].isoformat() or rep.get("schema") != scanner.SCHEMA:
        rep = scanner.run(rows)
        save_scan(rep, "auto")
    return rep


def active_payload(rep):
    log = jload("active_log.json", None) or active.new_log()
    out = active.view(log, request.args.get("days", 3), report=rep)
    out["patterns"] = [dict({"id": p["id"], "key": p["key"], "naam": p["naam"], "summary": p.get("summary", "")}, **({"errors": [e["error"] for e in rep["errors"] if e["pattern"] == p["naam"]]} if any(e["pattern"] == p["naam"] for e in rep["errors"]) else {}))
                       for p in rep["patterns"]]
    out["errors"] = rep["errors"]
    return out


@app.get("/api/active")
def api_active():
    rows, _ = state()
    rep = scan_today(rows)
    return jsonify(active_payload(rep))


@app.post("/api/active/scan")
def api_active_scan():
    """Manual scan: chalao, active log me milao, GitHub par save, wahi jawab."""
    c = cooldown("scan", SCAN_COOLDOWN)
    if c:
        return c
    rows, _ = state()
    try:
        rep = scanner.run(rows)
    except Exception as e:
        app.logger.exception("active scan fail")
        return err(f"Script chali hi nahi: {type(e).__name__}: {str(e)[:200]}", 500)
    save_scan(rep, "manual", push=True)
    return jsonify(active_payload(rep))


@app.get("/api/scanner")
def api_scanner():
    rows, _ = state()
    return jsonify(scan_today(rows))


@app.post("/api/scanner/run")
def api_scanner_run():
    """Manual: script abhi chalao. Galti aaye to 'errors' me dikhegi."""
    c = cooldown("scan", SCAN_COOLDOWN)
    if c:
        return c
    rows, _ = state()
    try:
        rep = scanner.run(rows)
    except Exception as e:
        app.logger.exception("scanner run fail")
        return err(f"Script chali hi nahi: {type(e).__name__}: {str(e)[:200]}", 500)
    save_scan(rep, "manual", push=True)
    return jsonify(rep)


PATTERN_DIRS = {"001": "001_copy_pattern", "002": "002_mapping_pattern", "002b": "002_mapping_pattern", "003": "003_family_pattern", "004": "004_baar_tokri", "007": "007_puzzle_steps", "009": "009_ank_chal"}


def _readme(pid):
    try:
        with open(os.path.join(ROOT, "patterns", PATTERN_DIRS.get(pid, "x"), "README.md"), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return "(README abhi is server par nahi mila)"


@app.get("/api/patterns/index")
def api_patterns_index():
    """Pattern ki index: naam, kya hai, README (kaise bana), kitne abhi chal rahe hain."""
    rows, _ = state()
    rep = scan_today(rows)
    out = []
    for p in rep["patterns"]:
        txt = _readme(p["id"])
        out.append({"id": p["id"], "key": p["key"], "naam": p["naam"], "about": p["about"], "pushti": p.get("pushti", False), "readme": txt,
                    "count": len(p["items"]), "aaj": sum(1 for i in p["items"] if i["status"] == "aaj")})
    out.append({"id": "004", "key": "baar", "naam": "Baar Tokri", "pushti": False, "count": 0, "aaj": 0, "readme": _readme("004"),
                "about": "Har weekday ke sabse zyada aaye 6 number + palat. Aaj ki jodi me jo us baar ki tokri me hon unko highlight (sirf hint)."})
    return jsonify(out)


@app.get("/api/scanner/months")
def api_scanner_months():
    """Ek pattern ke jitne bhi chal rahe hain: har ek ki alag copy (mahine ki sheet), alag rang. scope=recent (abhi chalte) ya month (poore mahine ke)."""
    rows, _ = state()
    key = request.args.get("key", "family")
    scope = request.args.get("scope", "recent")
    rep = scan_today(rows)
    pat = [p for p in rep["patterns"] if p["key"] == key]
    if not pat:
        return err("Pattern nahi mila")
    items = {i["id"]: i for i in pat[0]["items"]}
    total = len(items)
    try:
        if scope == "month":
            ids, total = scanner.ids_for_month(rows, key, rows[-1][0].year, rows[-1][0].month)
        else:
            ids = list(items)[:24]
            total = len(items)
    except ValueError as e:
        return err(str(e))
    by = {d: v for d, v, _ in rows}
    copies, months = [], {}
    for n, pid in enumerate(ids):
        try:
            v = scan_view.view(rows, pid)
        except (ValueError, IndexError):
            continue
        cells = []
        for r in v["blocks"][0]["rows"]:
            for g in range(4):
                if r["kind"][g]:
                    cells.append({"date": r["date"], "g": g, "kind": r["kind"][g], "text": r["txt"][g] or ""})
        yms = sorted({c["date"][:7] for c in cells})
        for ym in yms:
            if ym not in months:
                y, m = int(ym[:4]), int(ym[5:])
                months[ym] = {"label": f"{calendar.month_abbr[m]} {y}", "days": [[(dt.date(y, m, d)).isoformat(), by.get(dt.date(y, m, d))]
                                                                                for d in range(1, calendar.monthrange(y, m)[1] + 1)]}
        it = items.get(pid)
        copies.append({"id": pid, "name": v["title"].split(":")[0], "title": v["title"], "remark": "\n".join(it["lines"]) if it else v["note"],
                       "status": it["status"] if it else "", "color": scanner.COPY_COLORS[n % len(scanner.COPY_COLORS)], "ym": yms, "cells": cells})
    return jsonify({"key": key, "scope": scope, "total": total, "shown": len(copies), "capped": total > len(copies), "months": months, "copies": copies})


def _game_args():
    g = (request.args.get("g") or "DS").upper()
    if g not in gamefiles.GAMES:
        raise ValueError("g FB, GB, GL ya DS hona chahiye")
    basis = "khula" if request.args.get("basis") == "khula" else "line"
    return g, basis


@app.get("/api/record/game")
def api_record_game():
    """Ek game ka chart (31 din x 12 mahine) ek saal ka. ?g=DS&year=2026&basis=line|khula"""
    try:
        g, basis = _game_args()
    except ValueError as e:
        return err(str(e), 400)
    rows, _ = state()
    ser = gamefiles.series(rows, g, basis)
    ys = gamefiles.years(ser)
    try:
        year = int(request.args.get("year") or ys[-1])
    except ValueError:
        return err("year number hona chahiye", 400)
    if year not in ys:
        return err(f"{g} ka {year} ka record nahi hai ({ys[0]}-{ys[-1]})", 404)
    note = "DS us tarikh ki line me (agli subah ka Desawar), baaki sab game jaise hain." if g == "DS" and basis == "line" else ("DS khulne ki tarikh par (site jaisa)." if g == "DS" else "")
    marks = None
    if g == "DS":                                   # rang: 2 = roz-1 rule se pass (hara), 1 = sirf roz-4 rule (narangi); naya result aate hi apne aap
        fl = ds_rule.mark_flags(gamefiles.series(rows, g, "line"))
        marks = [[0] * 12 for _ in range(31)]
        for d, f in fl.items():
            dd = d + dt.timedelta(days=1) if basis == "khula" else d
            if dd.year == year:
                marks[dd.day - 1][dd.month - 1] = f
    return jsonify({"g": g, "basis": basis, "years": ys, "year": year, "grid": gamefiles.grid(ser, year), "first": ser[0][0].isoformat(), "last": ser[-1][0].isoformat(),
                    "count": len(ser), "note": note, "months": gamefiles.MONTHS, "marks": marks})


@app.get("/api/record/game.xlsx")
def api_record_game_xlsx():
    try:
        g, basis = _game_args()
    except ValueError as e:
        return err(str(e), 400)
    rows, _ = state()
    return Response(gamefiles.xlsx_bytes(rows, g, basis), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{g}_record.xlsx"'})


@app.get("/api/record/game.csv")
def api_record_game_csv():
    try:
        g, basis = _game_args()
    except ValueError as e:
        return err(str(e), 400)
    rows, _ = state()
    return Response(gamefiles.csv_bytes(rows, g, basis), mimetype="text/csv", headers={"Content-Disposition": f'attachment; filename="{g}_record.csv"'})


@app.get("/api/hits")
def api_hits():
    """Hit hue map (pichle 1-3 din): jin map ka andaza wala number aaya."""
    hs = jload("hit_log.json", None) or hits.new_state()
    out = hits.view(hs, request.args.get("days", 3), active.now_ist().date())
    out["mismatch"] = hs.get("mismatch", [])[-5:]
    return jsonify(out)


@app.get("/api/result/manual")
def api_result_manual_get():
    rows, _ = state()
    pd = data.play_date(rows).isoformat()
    man = jload("manual_results.json", {}) or {}
    done = (jload("hit_log.json", None) or hits.new_state()).get("done", {})
    games = {g: ({"n": done[f"{pd}:{g}"]["n"], "src": done[f"{pd}:{g}"]["src"]} if f"{pd}:{g}" in done else None) for g in hits.GAMES}
    return jsonify({"date": pd, "games": games, "manual": {d: man[d] for d in sorted(man)[-5:]}})


@app.post("/api/result/manual")
@guarded
@locked
def api_result_manual_set():
    """Hath se result: jaise FB aate hi dalo. Us din ke andaze se turant milaya jata hai (kaun se map hit hue)."""
    b = request.get_json(silent=True) or {}
    g = str(b.get("game", "")).upper().replace("FD", "FB")
    n = num(b.get("number"))
    if g not in hits.GAMES or n is None or not 0 <= n <= 99:
        return err("game (FB/GB/GL/DS) aur number (0 se 99) sahi dalo", 400)
    rows, _ = state()
    try:
        date = dt.date.fromisoformat(b["date"]) if b.get("date") else data.play_date(rows)
    except ValueError:
        return err("tarikh YYYY-MM-DD likho", 400)
    man = jload("manual_results.json", {}) or {}
    man.setdefault(date.isoformat(), {})[g] = n
    for old in sorted(man)[:-14]:
        del man[old]
    jsave("manual_results.json", man)
    hs = jload("hit_log.json", None) or hits.new_state()
    replaced = hits.unset(hs, date.isoformat(), g)                 # pehle hath se dala tha to badal do (galti sudhaar)
    already = f"{date.isoformat()}:{g}" in hs.get("done", {})       # ab bhi hai to site ka result hai
    new = [] if already else hits.evaluate(hs, date.isoformat(), g, n, "manual", active.now_ist().date())
    jsave("hit_log.json", hs)
    try:
        persist(["manual_results.json", "hit_log.json"], "result (hath se)")
    except Exception as e:
        app.logger.warning("manual persist: %s", e)
    return jsonify({"date": date.isoformat(), "game": g, "number": n, "already": already, "replaced": replaced, "has_archive": date.isoformat() in hs.get("archive", {}),
                    "new_hits": [{"id": x["id"], "name": x["name"], "title": x["title"], "pattern": x["pattern"]} for x in new], "n_new": len(new)})


@app.post("/api/result/manual/delete")
@guarded
@locked
def api_result_manual_delete():
    """Galat dala hua hath ka result hatao (site wala nahi hatta)."""
    b = request.get_json(silent=True) or {}
    g = str(b.get("game", "")).upper().replace("FD", "FB")
    date = str(b.get("date", ""))
    man = jload("manual_results.json", {}) or {}
    hs = jload("hit_log.json", None) or hits.new_state()
    gone = hits.unset(hs, date, g)
    if g in man.get(date, {}):
        del man[date][g]
        if not man[date]:
            del man[date]
        gone = True
    jsave("manual_results.json", man)
    jsave("hit_log.json", hs)
    try:
        persist(["manual_results.json", "hit_log.json"], "result (hath se) hataya")
    except Exception as e:
        app.logger.warning("manual persist: %s", e)
    return jsonify({"ok": True, "removed": gone})


# ---------------- Sahil Lab Help (chatbot, Phase 1: sirf sawaal-jawaab) ----------------
def _help_live(rows):
    """Bot ko aaj ki sahi sthiti (galat number na bataye): tarikh, aakhri line, DS rule aur 009 ke aaj ke number."""
    now = dt.datetime.now(IST)
    play = data.play_date(rows)
    four = ds_rule.numbers_for(rows, len(rows), ds_rule.MODES["four"])
    one = ds_rule.numbers_for(rows, len(rows), ds_rule.MODES["one"])
    ank = [f"{g} {pos} {ank_chal.next_ank(rows, gi, pos)}" for gi, pos in ank_chal.PICKS for g in [ank_chal.NAMES[gi]]]
    return (f"Aaj ki tarikh (IST): {now:%Y-%m-%d %H:%M}. Record me aakhri line: {rows[-1][0].isoformat()} (kul {len(rows)} din). Khelne (agli) tarikh: {play.isoformat()}.\n"
            f"DS rule (008) ke aaj ke number: roz-4 mode {', '.join(f'{n:02d}' for n in four)}; roz-1 mode {', '.join(f'{n:02d}' for n in one)}.\n"
            f"009 Ank-Chal ke aaj ke ank: {'; '.join(ank)}.")


@app.get("/api/help/status")
def api_help_status():
    return jsonify(help_bot.config())                           # sirf set hai/nahi (value kabhi nahi)


@app.post("/api/help/unlock")
def api_help_unlock():
    b = request.get_json(silent=True) or {}
    ok, msg, code = help_bot.check_pin(b.get("pin"))
    return jsonify({"ok": True}) if ok else err(msg, code)


@app.post("/api/help/request")
def api_help_request():
    """Badlav/bug request (Phase 2a): sirf likh kar rakhti hai (PIN se). Koi file/data nahi badalti; Claude (QC) jaanch kar lagata hai."""
    if len(request.get_data(cache=True) or b"") > 8000:
        return err("Request bahut badi hai.", 413)
    b = request.get_json(silent=True) or {}
    ok, msg, code = help_bot.check_pin(request.headers.get("X-Help-Pin") or b.get("pin"))
    if not ok:
        return err(msg, code)
    with _wlock:
        items = jload("help_requests.json", []) or []
        item, e = help_bot.new_request(items, b.get("text"), b.get("tab"), b.get("history"))
        if e:
            return err(e, 400)
        jsave("help_requests.json", items)
        try:
            persist(["help_requests.json"], "help: badlav request")
        except Exception as ex:
            app.logger.warning("help request persist: %s", ex)
    return jsonify({"ok": True, "id": item["id"]})


@app.get("/api/help/requests")
def api_help_requests():
    ok, msg, code = help_bot.check_pin(request.headers.get("X-Help-Pin"))
    if not ok:
        return err(msg, code)
    return jsonify({"requests": (jload("help_requests.json", []) or [])[-30:][::-1]})


@app.post("/api/help")
def api_help():
    if len(request.get_data(cache=True) or b"") > 8000:
        return err("Sawaal bahut bada hai.", 413)
    b = request.get_json(silent=True) or {}
    if not help_bot.config()["key_set"]:                         # key na ho to PIN ki zaroorat nahi: kuch kharcha hota hi nahi
        return err(help_bot.NO_KEY_MSG, 503)
    ok, msg, code = help_bot.check_pin(request.headers.get("X-Help-Pin") or b.get("pin"))
    if not ok:
        return err(msg, code)
    rows, _ = state()
    ans, e, code, via = help_bot.ask(b.get("question"), b.get("history"), _help_live(rows), force_ai=bool(b.get("force_ai")))
    if e:
        return err(e, code)
    return jsonify({"answer": ans, "via": via})                  # via: faq (taiyar) | docs (README/HANDOFF) | cache | ai


@app.get("/api/window")
def api_window():
    """Meri Window: naye Naksha pattern ki jodi, top 30 jodi, do pocket ki paper trading (patterns/010_meri_window/README.md)."""
    rows, fr = state()
    rep = scan_today(rows)                                       # aaj ka scan (tokri isi se lock hoti hai)
    wl = jload("window_log.json", None) or window.new_state()
    out = window.view(wl, rows, partial.merged_results(jload("manual_results.json", {}) or {}, cur_partial(rows)))
    out["steps007"] = window.steps007(rep)                       # card 007 ke aaj ke aur aage ke number
    try:                                                         # top 30 ke har number ke saath: kaun-kaun se pattern ('Pattern 03 (Family)') se aaya
        rk = rank.build(rep, rows, fr)
        allg = next(g for g in rk["groups"] if g["key"] == "all")
        mp = {r["n"]: r["maps"] for r in allg["lists"]["ALL"]}
        for x in out["top30"]:
            x["maps"] = mp.get(x["n"], [])
        out["dost_baar"] = window.dost_baar(rk)                  # dost + baar ke aaj ke number (sirf dikhane ke liye)
        out["naksha_all"] = window.naksha_all(rk)                # aaj ke SAB Naksha (purane + naye, Rashi samet) number, sirf dikhane ke liye
    except Exception:
        app.logger.exception("window top30 maps")
    return jsonify(out)


@app.get("/api/alerts")
def api_alerts():
    """Upar ki banner khabar: result ke baad kaun se current pattern naye active hue + aadhi line (aaj ke aa chuke game)."""
    rows, _ = state()
    maybe_auto_fetch(rows)                                       # app khuli ho to har minute yahi ghadi
    log = jload("alerts.json", None) or {"items": []}
    return jsonify({"items": log.get("items", [])[:5], "partial": cur_partial(rows),
                    "khatra": tick.khatra(dt.datetime.now(IST), rows, jload("patterns_today.json", None), jload("pockets.json", None))})


@app.get("/api/yaad")
def api_yaad():
    """Naksha ke aaj / kal ke box (pehle bane naksha samet). Ginti bhari hai, isliye Meri Window se alag mangi jati hai."""
    rows, _ = state()
    with _yaad_lock:                                             # ek hi baar ginein, baaki cache se
        return jsonify(yaad.view(rows, partial.merged_results(jload("manual_results.json", {}) or {}, cur_partial(rows))))


@app.get("/api/window/pdf")
def api_window_pdf():
    """Meri Window: aaj ke Naksha maps (naye + pehle bane) aur/ya card 007 ke aaj wale pattern, ek hi PDF me."""
    what = request.args.get("what", "dono")
    if what not in ("naksha", "007", "dono"):
        return err("what: naksha / 007 / dono")
    rows, _ = state()
    play = data.play_date(rows).isoformat()
    with _yaad_lock:                                             # bhari kaam: ek baar me ek
        parts = []
        if what in ("naksha", "dono"):
            parts.append(("Naksha", export_all.naksha_aaj(rows, yaad.view(rows)["aaj"])))
        if what in ("007", "dono"):
            parts.append(("Card 007", export_all.steps_aaj(rows, scan_today(rows))))
        blob = export_all.aaj_pdf(parts, play)
    name = {"naksha": "Naksha", "007": "Card_007", "dono": "Naksha_007"}[what] + f"_{play}.pdf"
    return Response(blob, mimetype="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"'})


def _pocket_data():
    rows, _ = state()
    return (jload("pockets.json", None) or pockets.new_state(), rows, partial.merged_results(jload("manual_results.json", {}) or {}, cur_partial(rows)))


@app.get("/api/pockets")
def api_pockets():
    """Auto paper pockets: har list ka apna Rs 15,000 ka kagaz ka hisaab (patterns/015_auto_pockets/README.md)."""
    scan_today(state()[0])                                       # aaj ki tokri lock ho jaye (agar scan purana ho)
    return jsonify(pockets.view(*_pocket_data()))


@app.get("/api/testing")
def api_testing():
    """Testing window: naye vichar alag kagaz pocket me (kuch likhta nahi)."""
    return jsonify(testing.view(state()[0]))


@app.get("/api/hafta")
def api_hafta():
    """Hafte ka tracker (scripts/hafta_jaanch.py ka roz likha report). Sirf padhne ke liye."""
    try:
        with open(jpath("hafta_report.txt"), encoding="utf-8") as f:
            return jsonify({"text": f.read()})
    except OSError:
        return jsonify({"text": ""})


@app.get("/api/pockets.xlsx")
def api_pockets_xlsx():
    blob = pockets.xlsx(*_pocket_data())
    return Response(blob, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="Pocket_statement_{state()[0][-1][0].isoformat()}.xlsx"'})


_card_jpg = {}


def card_state(rows):
    """cards.json + aaj ka card abhi tak na bana ho aur shartein poori hon to abhi lock (GitHub par bhi, koshish bhar)."""
    rep = scan_today(rows)                                       # tokri aur card isi scan se lock hote hain
    with _wlock:
        cs = jload("cards.json", None) or card.new_state()
        made, _, _ = card.make(cs, rows, rep, jload("pockets.json", None))
        if made:
            jsave("cards.json", cs)
            try:
                persist(["cards.json"], "roz ka card")
            except Exception as e:
                app.logger.warning("card persist: %s", e)
    return cs, rep


@app.get("/api/card")
def api_card():
    """Roz ka card (patterns/017_roz_ka_card/README.md): aaj ka haal (bana / kyun nahi) + pichle card."""
    rows, _ = state()
    cs, rep = card_state(rows)
    return jsonify(card.view(cs, rows, rep, jload("pockets.json", None)))


@app.get("/api/card/<date>.jpg")
def api_card_jpg(date):
    """Locked card ki JPG. ?download=1 = file ki tarah. Card na bana ho to 404 (purane data par kabhi nahi banta)."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return err("tarikh YYYY-MM-DD me do")
    rows, _ = state()
    cs, _ = card_state(rows)
    day = cs.get("days", {}).get(date)
    if not day:
        return err(f"{date} ka card abhi nahi bana (DS ke baad subah ki tokri lock hone par banta hai)", 404)
    key = (date, tuple(day["solid"]), tuple(day["spot"]))
    if key not in _card_jpg:
        if len(_card_jpg) > 20:
            _card_jpg.clear()
        _card_jpg[key] = card.render(date, day["solid"], day["spot"])
    headers = {"Cache-Control": "public, max-age=3600"}
    if request.args.get("download"):
        headers["Content-Disposition"] = f'attachment; filename="Sahil_Lab_card_{date}.jpg"'
    return Response(_card_jpg[key], mimetype="image/jpeg", headers=headers)


@app.get("/api/ank")
def api_ank():
    """009 Ank-Chal card (Active tab): aaj ke ank, 8 line ki table, kagaz ka khata (patterns/009_ank_chal/README.md)."""
    rows, _ = state()
    return jsonify(ank_chal.view(rows))


@app.get("/api/dsrule")
def api_dsrule():
    """DS Recency paper forward test (patterns/008_ds_recency/README.md)."""
    rows, _ = state()
    return jsonify(ds_rule.view(rows))


@app.get("/api/rank")
def api_rank():
    """Number Rank: aaj ke saare map ke vote, score ke hisab se (HANDOFF item 22)."""
    rows, fr = state()
    return jsonify(rank.build(scan_today(rows), rows, fr))


@app.get("/api/review")
def api_review_get():
    """Aaj ke batch me kaun se pattern 'dekh liye'. Roz naya din = naya batch (kal ke dekhe hue aaj ginti me nahi)."""
    day = active.now_ist().date().isoformat()
    log = jload("review_log.json", {}) or {}
    return jsonify({"date": day, "ids": log.get("days", {}).get(day, [])})


@app.post("/api/review")
@locked
def api_review_set():
    b = request.get_json(silent=True) or {}
    raw = b.get("ids") or []
    if not isinstance(raw, list):
        return err("ids ek list honi chahiye")
    ids = [str(i)[:120] for i in raw][:2000]
    day = active.now_ist().date().isoformat()
    log = jload("review_log.json", {}) or {}
    days = log.setdefault("days", {})
    cur = set(days.get(day, []))
    cur = (cur | set(ids)) if b.get("done", True) else (cur - set(ids))
    days[day] = sorted(cur)
    for old in sorted(days)[:-45]:                       # sirf pichle 45 din
        del days[old]
    jsave("review_log.json", log)
    try:
        persist(["review_log.json"], "pattern review")
    except Exception as e:
        app.logger.warning("review persist: %s", e)
    return jsonify({"date": day, "ids": days[day]})


@app.get("/api/scanner/plays")
def api_scanner_plays():
    return jsonify(jload("play_log.json", {}))


@app.post("/api/scanner/play")
@guarded
@locked
def api_scanner_play():
    """Aap ne kis pattern par kis game me kaun se number khele (manual note). plays={'FB':{'numbers':[..],'stake':10}}; khaali plays = hata do."""
    b = request.get_json(silent=True) or {}
    pid = str(b.get("id", ""))[:80]
    plays = b.get("plays") or {}
    if not pid or not isinstance(plays, dict):
        return err("Pattern id aur plays chahiye")
    clean = {}
    for g, v in plays.items():
        if g not in ("FB", "GB", "GL", "DS"):
            return err("Game galat: " + str(g)[:10])
        try:
            nums = sorted({int(x) for x in (v.get("numbers") or [])})
            stake = int(v.get("stake", 10))
        except (TypeError, ValueError, AttributeError):
            return err("Number ya stake galat")
        if any(not 0 <= x <= 99 for x in nums) or not 5 <= stake <= 500 or stake % 5:
            return err("Number 0-99 aur stake 5 ke multiple me (5 se 500) chahiye")
        if nums:
            clean[g] = {"numbers": nums, "stake": stake}
    log = jload("play_log.json", {})
    if clean:
        if len(log) >= 400 and pid not in log:
            return err("Bahut zyada purane note hain")
        log[pid] = {"plays": clean, "note": str(b.get("note", ""))[:200], "saved": dt.datetime.now(IST).isoformat(timespec="minutes")}
    else:
        log.pop(pid, None)
    jsave("play_log.json", log)
    try:
        persist(["play_log.json"], "pattern play note")
    except gh.SyncError as e:
        return err(str(e), 502)
    return jsonify({"ok": True, "count": len(log)})


def _steps_cdate(pid):
    """Beeta hua (log me rakha) Puzzle-Steps design: uski Step 3 ki shuruat log ke title se, taaki purana design bhi wahi dikhe jo tab tha."""
    if not pid.startswith("steps:"):
        return None
    it = ((jload("active_log.json", None) or {}).get("items") or {}).get(pid)
    return steps.c_from_title((it or {}).get("title"), pid) if it else None


@app.get("/api/scanner/view")
def api_scanner_view():
    rows, _ = state()
    try:
        pid = request.args.get("id", "")
        return jsonify(scan_view.view(rows, pid, None, _steps_cdate(pid)))
    except (ValueError, IndexError) as e:
        return err(str(e) or "Pattern nahi mila")


@app.get("/api/scanner/month_view")
def api_scanner_month_view():
    """Family pattern ka poora mahina, har rashi alag rang."""
    rows, _ = state()
    try:
        return jsonify(scan_view.family_month(rows, request.args.get("id", "")))
    except (ValueError, IndexError) as e:
        return err(str(e) or "Pattern nahi mila")


@app.get("/api/scanner/xlsx")
def api_scanner_xlsx():
    rows, _ = state()
    try:
        pid = request.args.get("id", "")
        blob, title = scan_view.family_month_xlsx(rows, pid) if pid.startswith("family:") else scan_view.xlsx(rows, pid, _steps_cdate(pid))
    except (ValueError, IndexError) as e:
        return err(str(e) or "Pattern nahi mila")
    name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in title)[:60] + ".xlsx"
    return Response(blob, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/api/scanner/bulk")
def api_scanner_bulk():
    """Ek pattern ke aaj ke saare items ek file me: ?key=naksha&fmt=pdf|jpg|xlsx&status=all|aaj&limit=120"""
    rows, _ = state()
    try:
        limit = int(request.args.get("limit", 120))
        blob, mime, name = export_all.build(rows, scan_today(rows), request.args.get("key", ""), request.args.get("fmt", "pdf"),
                                            request.args.get("status", "all"), limit)
    except (ValueError, IndexError) as e:
        return err(str(e) or "Bulk download nahi ban paya")
    return Response(blob, mimetype=mime, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.post("/api/scanner/to_board")
def api_scanner_to_board():
    """Pattern ko Pattern paint window ke board me badlo (kuch save nahi hota)."""
    rows, _ = state()
    pid = str((request.get_json(silent=True) or {}).get("id", ""))
    try:
        name = ""
        for p in scan_today(rows)["patterns"]:
            for it in p["items"]:
                if it["id"] == pid:
                    name = it.get("name", "")
        return jsonify({"boards": export_all.to_board(rows, pid, name)})
    except (ValueError, IndexError, KeyError) as e:
        return err(str(e) or "Pattern nahi mila")


@app.get("/api/gaps")
def api_gaps():
    rows, _ = state()
    try:
        res = _gap(rows) or gapchain.find(rows)
    except ValueError as e:
        return err(str(e))
    res["marks"] = gapchain.marks(res)
    return jsonify(res)


@app.get("/api/export/record.xlsx")
def api_export():
    a, b, e = _range()
    if e:
        return err(e)
    rows, _ = state()
    sel = export_xlsx.select(rows, a, b)
    if not sel:
        return err("Is range me koi din nahi")
    try:
        gap = _gap(rows)
    except ValueError as e:
        return err(str(e))
    blob = export_xlsx.build(rows, a, b, gap)
    name = f"SahilLab_Record_{sel[0][0].isoformat()}_to_{sel[-1][0].isoformat()}.xlsx"
    return Response(blob, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


# ---------------- lab (idea backtest) ----------------
_lab_cache = {}


@app.post("/api/lab/parse")
def lab_parse():
    text = str((request.get_json(silent=True) or {}).get("text", ""))[:400]
    return jsonify(idea.parse(text))


@app.post("/api/lab/test")
def lab_test():
    raw = (request.get_json(silent=True) or {}).get("spec") or {}
    try:
        spec = idea.clean(raw)
    except (ValueError, TypeError, KeyError) as e:
        return err(str(e))
    rows, _ = state()
    key = (json.dumps(spec, sort_keys=True), len(rows), rows[-1][0], tuple(rows[-1][1]))   # aakhri line ka number badle to cache bhi badle
    with _lock:
        res = _lab_cache.get(key)
    if res is None:
        res = backtest.run(rows, spec)
        with _lock:
            if len(_lab_cache) > 40:
                _lab_cache.clear()
            _lab_cache[key] = res
    return jsonify({"spec": spec, "explain": idea.explain(spec), "result": res, "asof": rows[-1][0].isoformat()})


@app.get("/api/lab/ideas")
def lab_ideas():
    refresh()
    return jsonify(jload("ideas.json", []))


@app.post("/api/lab/save")
@guarded
@locked
def lab_save():
    b = request.get_json(silent=True) or {}
    try:
        spec = idea.clean(b.get("spec") or {})
    except (ValueError, TypeError, KeyError) as e:
        return err(str(e))
    ideas = jload("ideas.json", [])
    if len(ideas) >= 60:
        return err("60 se zyada idea save nahi ho sakte. Purane hata do.")
    name = str(b.get("name") or idea.explain(spec))[:80]
    ideas.insert(0, {"id": int(time.time() * 1000), "name": name, "text": str(b.get("text", ""))[:300], "spec": spec,
                     "saved": dt.datetime.now(IST).isoformat(timespec="minutes"), "summary": b.get("summary")})
    jsave("ideas.json", ideas)
    try:
        persist(["ideas.json"], "lab: idea save")
    except gh.SyncError as e:
        return err(str(e), 502)
    return jsonify({"ok": True, "count": len(ideas)})


@app.post("/api/lab/delete")
@guarded
@locked
def lab_delete():
    iid = (request.get_json(silent=True) or {}).get("id")
    ideas = [x for x in jload("ideas.json", []) if x.get("id") != iid]
    jsave("ideas.json", ideas)
    try:
        persist(["ideas.json"], "lab: idea delete")
    except gh.SyncError as e:
        return err(str(e), 502)
    return jsonify({"ok": True, "count": len(ideas)})


# ---------------- aaj ki list ----------------
@app.get("/api/today")
def api_today():
    rows, fr = state()
    known = [num(v) for v in request.args.get("known", "").split(",") if v.strip() != ""]
    if None in known or len(known) > 3:
        return err("aaj ke result (FD, GB, GL) 0-99 ke number me")
    return jsonify(today_plan(rows, fr, known))


def today_plan(rows, fr, known):
    """/api/today aur MCP 'aaj_ki_list' tool dono ka ek hi hisaab (kuch likhta nahi)."""
    plan = picks.daily_plan(rows, known)
    plan["known"] = known
    plan["ds_rule"] = {"numbers": ds_rule.numbers_for(rows, len(rows), ds_rule.MODES["four"]), "lags": list(ds_rule.MODES["four"]),
                       "note": "DS ka apna sabse mazboot signal (008): pichle 2-5 DS result ke number. Ye 10-number list me alag se ginta nahi hota."}
    plan["last_line"] = {"date": rows[-1][0].isoformat(), "results": dict(zip(data.GAMES, rows[-1][1]))}
    # dost jodi: kal ke (aur aaj ke aaye) result ke top-3 dost, teeno samay me
    srcs = [("kal", g, n) for g, n in zip(data.GAMES, rows[-1][1])] + [("aaj", data.GAMES[i], n) for i, n in enumerate(known)]
    plan["dost"] = [{"when": w, "game": g, "number": n,
                     "top": {per: [{"n": f["n"], "together": f["together"]} for f in friends.top_friends(fr.cnt[per], n, 3)] for per in fr.cnt}}
                    for w, g, n in srcs]
    return plan


@app.get("/api/dost_sheet.xlsx")
def api_dost_sheet():
    """Kal ke 4 number, har ek ki alag sheet me 6 mahine ke dost (sirf dekhne ke liye)."""
    rows, fr = state()
    return Response(dost_sheet.xlsx(rows, fr), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="Dost_sheet_{rows[-1][0].isoformat()}.xlsx"'})


# ---------------- paper trading ----------------
def ledger():
    return jload("paper_ledger.json", None) or paper.new_ledger()


@app.get("/api/paper")
def api_paper():
    rows, _ = state()
    with _wlock:                                       # settle badle to file me bhi likho (pehle sirf dikhta tha, save nahi hota tha)
        L = ledger()
        if paper.settle(L, rows):
            try:
                _save_ledger(L, "paper: bet settle (page kholne par)")
            except Exception:                           # GitHub na mile to bhi page khule (file local me save ho chuki)
                app.logger.exception("paper settle save")
    recent = sorted(L["bets"], key=lambda b: (b["date"], b["game"]), reverse=True)[:60]
    return jsonify({"capital": L["capital"], "strategies": paper.STRATEGIES, "summary": paper.summary_all(L), "recent": recent})


def _save_ledger(L, msg):
    jsave("paper_ledger.json", L)
    return persist(["paper_ledger.json"], msg)


@app.post("/api/paper/place")
@guarded
@locked
def paper_place():
    b = request.get_json(silent=True) or {}
    rows, _ = state()
    L = ledger()
    play = data.play_date(rows).isoformat()
    try:
        stake = int(b.get("stake", 5))
        added = 0
        if b.get("strategy") == "manual":
            ns = [num(v) for v in b.get("numbers", [])]
            if not ns or None in ns:
                return err("numbers 0-99 me do")
            for g in b.get("games", []):
                for n in ns:
                    added += paper.place(L, "manual", play, g, n, stake)
        elif b.get("strategy") == "auto":
            added = paper.auto_place(L, rows, stake)
        elif b.get("strategy") == "list10":
            known = [num(v) for v in b.get("known", [])]
            if None in known:
                return err("known galat")
            added = paper.place_sequential(L, rows, known, stake)
        else:
            return err("strategy galat")
    except ValueError as e:
        return err(str(e))
    try:
        saved = _save_ledger(L, f"paper: {added} bet {play}")
    except gh.SyncError as e:
        return err(str(e), 502)
    return jsonify({"added": added, "play_date": play, "saved_to_github": saved})


# ---------------- monitor ----------------
@app.get("/api/monitor")
def api_monitor():
    rows, _ = state()
    m = jload("monitor.json", None)
    if not m or m.get("asof") != rows[-1][0].isoformat():
        m = monitor.health(rows)
        with _wlock:
            jsave("monitor.json", m)
    return jsonify(m)


# ---------------- fetch / download ----------------
@app.post("/api/fetch")
@guarded
def api_fetch():
    stake = int((request.get_json(silent=True) or {}).get("stake", 5))
    try:
        paper.check_stake(stake)
        with _run_lock:
            rep, changed = _run_update(stake)
            rep["saved_to_github"] = persist(gh.FILES, f"manual fetch {rep['last_date']}") if changed else False
        if rep["errors"] and not rep["added"] and SYNC and rep["last_date"] < expected_last(dt.datetime.now(IST)).isoformat():
            code, body = SYNC.dispatch()                 # site se seedha nahi aaya: GitHub Action se mangao
            rep["errors"].append("Server se seedha fetch nahi hua, isliye GitHub Action chalane ki koshish: " +
                                 ("chal gaya, 1-2 minute baad dobara dekho" if code == 204 else f"nahi chala (code {code}) {body}"))
    except (ValueError, gh.SyncError) as e:
        return err(str(e), 502)
    except Exception as e:
        app.logger.exception("manual fetch fail")
        return err(f"Fetch me galti: {type(e).__name__}: {str(e)[:200]}", 500)
    _cache["key"] = None
    return jsonify(rep)


@app.get("/api/download/results.csv")
def download():
    state()
    return send_file(jpath("results.csv"), mimetype="text/csv", as_attachment=True, download_name="results.csv")


# ---------------- MCP (Claude connector) ----------------
# Pata: /mcp/<MCP_KEY>. MCP_KEY sirf Render dashboard me (24+ akshar); na ho to ye pata band (404).
# Saare tool SIRF PADHTE hain: koi bet, fetch, scan-save ya GitHub push nahi. Isliye ye un /api route ko nahi bulate
# jo kholne par kuch save karte hain (/api/paper settle save, /api/monitor, /api/active scan, /api/status auto-fetch).
MCP_KEY = os.environ.get("MCP_KEY", "")


def _mcp_results(din=7):
    rows, _ = state()
    return {"days_total": len(rows), "results": [{"date": d.isoformat(), **dict(zip(data.GAMES, v))} for d, v, *_ in rows[-din:]]}


def _mcp_today(known=""):
    rows, fr = state()
    ks = [num(v) for v in known.split(",") if v.strip() != ""]
    if None in ks or len(ks) > 3:
        raise ValueError("known me aaj ke 0-3 result (FD, GB, GL ke kram me), 0-99, comma se: jaise '12,47'")
    return today_plan(rows, fr, ks)


def _mcp_paper():
    import copy
    rows, _ = state()
    L = copy.deepcopy(ledger())
    paper.settle(L, rows)                                      # sirf copy par (dikhane ke liye); file/GitHub par kuch nahi likhta
    summ = paper.summary_all(L)
    for s in summ.values():
        s["curve"] = s["curve"][-10:]                          # poora curve lamba hai; aakhri 10 din kaafi
    recent = sorted(L["bets"], key=lambda b: (b["date"], b["game"]), reverse=True)[:20]
    return {"note": "Paper trading: asli paisa nahi.", "capital": L["capital"], "summary": summ, "recent": recent}


def _mcp_monitor():
    rows, _ = state()
    m = jload("monitor.json", None)
    if not m or m.get("asof") != rows[-1][0].isoformat():
        m = monitor.health(rows)                               # taaza nahi tha: gin lo, par save nahi
    return m


def _mcp_ds_rule():
    rows, _ = state()
    return ds_rule.view(rows)


def _mcp_ank():
    rows, _ = state()
    return ank_chal.view(rows)


def _mcp_active(din=3):
    rows, _ = state()
    rep = jload("patterns_today.json", None) or {}
    log = jload("active_log.json", None) or active.new_log()
    out = active.view(log, din, report=rep or None)            # naya scan nahi chalata (wo save karta hai); aakhri save hua scan
    out["patterns"] = [{"id": p["id"], "naam": p["naam"], "summary": p.get("summary", "")} for p in rep.get("patterns", [])]
    out["scan_asof"] = rep.get("asof")
    out["scan_purana"] = rep.get("asof") != rows[-1][0].isoformat()
    out["scan_errors"] = rep.get("errors") or []
    out["alerts"] = (jload("alerts.json", None) or {}).get("items", [])[:5]
    out["partial"] = cur_partial(rows)
    return out


_DIN = {"type": "integer", "minimum": 1, "maximum": 60, "description": "Kitne din (1-60)"}
MCP_TOOLS = {t.name: t for t in [
    mcp_endpoint.Tool("sehat", "Sahil Lab ki sehat",
                      "App ki sehat: aakhri data tarikh, kitne din peeche, aakhri fetch aur scan, galtiyan. Pehle yahi dekho.", mcp_tools.mohar(health_data)),
    mcp_endpoint.Tool("aakhri_result", "Aakhri result",
                      "Pichle kuch din ke result (FD, GB, GL, DS), naye sabse neeche.", mcp_tools.mohar(_mcp_results),
                      {"din": dict(_DIN, description="Kitne din (1-60, default 7)")}),
    mcp_endpoint.Tool("aaj_ki_list", "Aaj ki list",
                      "Aaj ki kagaz wali list (kalpnik puzzle khel): single jodi, 10-number list, DS rule 008 ke number, dost jodi.", mcp_tools.mohar(_mcp_today),
                      {"known": {"type": "string", "description": "Aaj ke aa chuke result FD,GB,GL ke kram me, comma se (jaise '12,47'). Khali chhod sakte ho."}}),
    mcp_endpoint.Tool("paper_khata", "Paper trading khata",
                      "Paper trading (asli paisa nahi): har strategy ka hisaab (bet, jeet, net, ROI, drawdown) aur aakhri 20 bet.", mcp_tools.mohar(_mcp_paper)),
    mcp_endpoint.Tool("monitor", "Monitor (backtest)",
                      "Backtest monitor: poore, pichle 12 mahine aur 30 din ka hit % har strategy ke liye, random se tulna.", mcp_tools.mohar(_mcp_monitor)),
    mcp_endpoint.Tool("ds_rule_008", "DS rule 008",
                      "DS Recency (pattern 008) ka paper forward test: aaj ke number aur ab tak ka khata.", mcp_tools.mohar(_mcp_ds_rule)),
    mcp_endpoint.Tool("ank_009", "Ank-Chal 009",
                      "Ank-Chal (pattern 009): aaj ke ank, 8 line ki table aur kagaz ka khata.", mcp_tools.mohar(_mcp_ank)),
    mcp_endpoint.Tool("active_patterns", "Active patterns aur alerts",
                      "Aakhri save hue scan ke active pattern (aaj, pass, fail), alerts aur aaj ki aadhi line.", mcp_tools.mohar(_mcp_active),
                      {"din": {"type": "integer", "minimum": 1, "maximum": 3, "description": "Kitne din ka pass/fail (1-3, default 3)"}}),
]}
_mcp_reader = mcp_tools.Reader(lambda: state(), lambda n, d: jload(n, d),
                               lambda rows: partial.merged_results(jload("manual_results.json", {}) or {}, cur_partial(rows)))


def _mcp_request(kism, title, vivran):
    """Connector ka akela likhne wala kaam: request box me ek line (aur GitHub par save). Aur kuch nahi badalta."""
    refresh()
    with _wlock:
        box = jload(reqbox.FILE, None) or reqbox.new_box()
        item = reqbox.add(box, kism, title, vivran, secret=MCP_KEY)
        before = jload(reqbox.FILE, None)
        jsave(reqbox.FILE, box)
        try:
            persist([reqbox.FILE], f"duet request {item['id']}")
        except Exception:
            jsave(reqbox.FILE, before or reqbox.new_box())       # GitHub par na gaya to likha hua mat maano (restart par mit jata)
            raise
    return {"likh_diya": item["id"], "agla": "Ruflo (Claude Code) agle session me dekhega; badlav user ki haan ke baad hi."}


MCP_TOOLS.update({t.name: t for t in mcp_tools.tools(_mcp_reader, mcp_endpoint.Tool, _mcp_request)})


@app.route("/mcp/<key>", methods=["POST", "GET", "DELETE"])
def mcp(key):
    if not mcp_endpoint.key_ok(key, MCP_KEY):
        return err("Not found", 404)
    if request.method != "POST":                               # stream (GET) aur session (DELETE) nahi rakhe
        return Response(status=405, headers={"Allow": "POST"})
    code, out = mcp_endpoint.handle(request.get_data(), MCP_TOOLS, log=lambda name, e: app.logger.warning("mcp %s: %r", name, e))
    if out is None:
        return Response(status=code)
    return Response(json.dumps(out, ensure_ascii=False, default=str), status=code, mimetype="application/json")


@app.errorhandler(Exception)
def on_error(e):
    if isinstance(e, HTTPException):
        return err(e.description, e.code or 500)
    app.logger.exception("server error")
    return err("Server me galti aayi. Dobara try karo.", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
