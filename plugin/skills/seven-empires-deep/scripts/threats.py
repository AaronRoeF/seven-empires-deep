"""Slow threats: the clocks the script fills out of the player's sight, and the hero's days.

Five threats are written, one per world piece `reference/world/threat-*.md`; data/threats.json holds each one's six
boxes (what the hero sees, and where) and what ends it. A new book opens two or three of them (open_clocks), and the
game master's notes tab holds them:

  Counts   `Clock A`, `Clock B` (and `Clock C`), each a cell in the grammar below; `Count D`, the hero's day
  Steps    `Clocks`, each open clock's letter and threat number, like A3.B1.C5; beside it the rows the game master
           keeps (`Playing`, `Played`, `Signs`), which no clock call reads

CELL GRAMMAR (no ";", which entry.py rewrites):
  `N of 6`                         N boxes filled
  `N of 6, held in episode E`      a deed held a box back in episode E: that episode's rolls do not move it
  `N of 6, ended`                  a deed ended the threat; its filled boxes stay filled
`6 of 6` is full: the threat has changed the world for good, and nothing changes the clock again.

Every clock call takes the notes as read_notes gives them and returns
  {"clocks": {letter: cell}, "changes": [{"field": "Clock A", "before", "after"}],
   "log": ["World roll A: 4", ...], "signs": [{"clock", "ref", "sees", "where"}], "filled": [letter], "gated": [letter]}
`changes` are cells of the notes tab's Counts table, written there in the exchange's save batch, never through
`mint` or `turn` (entry.py refuses them). `log` has one hidden line per roll, the same for a held clock as for any
other; `hugh.py clocks` keeps those lines, and nothing else, for the next row. Each advance brings the new box's
sign (its reference is T<threat>.<box>). Below rules.json clocks.fill_from_level an advance to the last box
stays one short, and the clock is listed in `gated`, with no sign.
A hold belongs to its episode, and only that episode's close spends it: a set-back or a tick keeps it, and
close and one drop a hold from another episode only when they advance the clock. A full clock holds nothing.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

import book
import dice
import rules

THREATS = Path(__file__).resolve().parent / "data" / "threats.json"
NOTES = book.TAB["Behind the screen"]
_SIGN = re.compile(r"T([1-9]\d*)\.([1-9]\d*)")


@lru_cache(maxsize=1)
def data() -> list:
    """The five threats, in threat-number order (threat 1 is the first)."""
    return json.loads(THREATS.read_text(encoding="utf-8"))


def _cfg() -> dict:
    return rules.data()["clocks"]


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _check_whole(value, what: str) -> None:
    if not _is_int(value) or value < 1:
        raise ValueError(f"{what} must be a whole number, 1 or more")


# ---- opening a game's clocks ----

def open_clocks(rng) -> list:
    """How many threats this game opens (rules.json clocks.open_counts, by a draw), then which: distinct threat
    numbers, in the order they open as clocks A, B and C."""
    counts = _cfg()["open_counts"]
    n = counts[dice.draw(len(counts), rng)]
    pool = list(range(1, len(data()) + 1))
    return [pool.pop(dice.draw(len(pool), rng)) for _ in range(n)]


# ---- reading the notes tab ----

def cell(state: dict) -> str:
    """A clock's cell text: `2 of 6`, `2 of 6, held in episode 4` or `2 of 6, ended`."""
    text = f"{state['at']} of {_cfg()['full_at']}"
    if state["ended"]:
        return text + ", ended"
    if state["held"] is not None:
        return text + f", held in episode {state['held']}"
    return text


def _read_cell(letter: str, threat: int, value) -> dict:
    full = _cfg()["full_at"]
    m = re.fullmatch(rf"(\d) of {full}(?:, held in episode ([1-9]\d*)|(, ended))?", " ".join(str(value).split()))
    if not m or int(m.group(1)) > full or (int(m.group(1)) == full and (m.group(2) or m.group(3))):
        raise ValueError(f"the Clock {letter} row is not like '2 of {full}', '2 of {full}, held in episode 3' or "
                         f"'2 of {full}, ended' (a full clock is '{full} of {full}' alone): {value!r}")
    return {"threat": threat, "at": int(m.group(1)), "held": int(m.group(2)) if m.group(2) else None,
            "ended": bool(m.group(3))}


def _rows(tables: list, heading: str, column: str) -> dict:
    out = {}
    for t in tables:
        if t["heading"] == heading and "Label" in t["head"] and column in t["head"]:
            for r in t["rows"]:
                out[" ".join(str(r["Label"]).split())] = r[column]
    return out


def read_notes(md: str) -> dict:
    """The open clocks and the hero's day, from the notes tab's Markdown as pasted from a document read.

    Returns {"clocks": {letter: {"threat", "at", "held", "ended"}}, "day"}. A missing or unreadable row is a
    ValueError that names it.
    """
    tables = book.parse(NOTES, md)["tables"]
    counts, steps = _rows(tables, "Counts", "Now"), _rows(tables, "Steps", "Code")
    if "Clocks" not in steps:
        raise ValueError("the notes have no Clocks row under Steps")
    code = str(steps["Clocks"])
    parts = [re.fullmatch(r"([A-Z])([1-9]\d*)", p) for p in code.split(".")]
    if not all(parts) or any(int(m.group(2)) > len(data()) for m in parts):
        raise ValueError(f"the Clocks row is not like A3.B1.C5 (a clock letter and a threat number, 1 to "
                         f"{len(data())}, for each open clock): {code!r}")
    opened = {m.group(1): int(m.group(2)) for m in parts}
    if len(opened) != len(parts) or len(set(opened.values())) != len(parts):
        raise ValueError(f"the Clocks row names a clock letter or a threat twice: {code!r}")
    clocks = {}
    for letter, threat in opened.items():
        label = f"Clock {letter}"
        if label not in counts:
            raise ValueError(f"the notes have no {label} row under Counts")
        clocks[letter] = _read_cell(letter, threat, counts[label])
    for label in counts:
        m = re.fullmatch(r"Clock ([A-Z])", label)
        if m and m.group(1) not in opened:
            raise ValueError(f"the notes have a {label} row, but the Clocks row ({code}) opens no clock {m.group(1)}")
    days_label, first = rules.data()["days"]["label"], rules.data()["days"]["first"]
    if days_label not in counts:
        raise ValueError(f"the notes have no {days_label} row under Counts")
    day = counts[days_label]
    if not _is_int(day) or day < first:
        raise ValueError(f"the {days_label} row is not a day, {first} or more: {day!r}")
    return {"clocks": clocks, "day": day}


# ---- the clocks ----

def _clock(notes: dict, letter) -> dict:
    if letter not in notes["clocks"]:
        raise ValueError(f"no clock {letter} is open in this game (the open clocks are "
                         f"{', '.join(sorted(notes['clocks']))})")
    return notes["clocks"][letter]


def _changeable(notes: dict, letter) -> dict:
    """An open clock a deed may change: not full, not ended."""
    state = _clock(notes, letter)
    if state["at"] >= _cfg()["full_at"]:
        raise ValueError(f"clock {letter} is full: it has changed the world for good")
    if state["ended"]:
        raise ValueError(f"clock {letter} has ended")
    return state


def _live(state: dict) -> bool:
    return state["at"] < _cfg()["full_at"] and not state["ended"]


def _box(threat: int, box: int) -> dict:
    return data()[threat - 1]["boxes"][box - 1]


def _advance(letter: str, state: dict, level: int, out: dict, keep_hold: bool = False) -> dict:
    """One box more, with its sign; one short of full, and gated, below clocks.fill_from_level. The hold is kept
    only when `keep_hold` is set and the clock is not full."""
    cfg = _cfg()
    to = state["at"] + 1
    if to >= cfg["full_at"] and level < cfg["fill_from_level"]:
        out["gated"].append(letter)
        return state
    box = _box(state["threat"], to)
    out["signs"].append({"clock": letter, "ref": f"T{state['threat']}.{to}",
                         "sees": box["sees"], "where": box["where"]})
    if to >= cfg["full_at"]:
        out["filled"].append(letter)
    return {**state, "at": to, "held": state["held"] if keep_hold and to < cfg["full_at"] else None}


def _roll(letter: str, state: dict, episode: int, level: int, need: int, rng, out: dict) -> dict:
    """One hidden d10 for a clock, logged like every other; a clock held in this episode never advances, and an
    advance drops a hold from another episode."""
    cfg = _cfg()
    r = dice.roll(cfg["die"], rng)["total"]
    out["log"].append(dice.hidden_line(f"{cfg['label']} {letter}", r))
    if state["held"] == episode or r < need:
        return state
    return _advance(letter, state, level, out)


def _empty() -> dict:
    return {"log": [], "signs": [], "filled": [], "gated": []}


def _result(notes: dict, new: dict, out: dict) -> dict:
    clocks = {letter: cell(new[letter]) for letter in sorted(new)}
    changes = [{"field": f"Clock {letter}", "before": cell(notes["clocks"][letter]), "after": clocks[letter]}
               for letter in sorted(new) if clocks[letter] != cell(notes["clocks"][letter])]
    return {"clocks": clocks, "changes": changes, **out}


def close(notes: dict, episode: int, level: int, passed: list, rng) -> dict:
    """The world's turn at an episode's close: one hidden d10 for each clock not full or ended, in letter order.

    A clock in `passed` (its lead was there and the hero took another road) advances on clocks.passed_lead_advance_at
    or more; any other on clocks.advance_at or more.
    """
    _check_whole(episode, "episode")
    _check_whole(level, "level")
    if not isinstance(passed, list):
        raise ValueError("passed must be a list of clock letters")
    for letter in passed:
        _clock(notes, letter)
    cfg, out = _cfg(), _empty()
    new = dict(notes["clocks"])
    for letter in sorted(new):
        if _live(new[letter]):
            need = cfg["passed_lead_advance_at"] if letter in passed else cfg["advance_at"]
            new[letter] = _roll(letter, new[letter], episode, level, need, rng, out)
    return _result(notes, new, out)


def one(notes: dict, episode: int, level: int, rng) -> dict:
    """One live clock, drawn, rolled at clocks.advance_at: for a long rest or a lost fight."""
    _check_whole(episode, "episode")
    _check_whole(level, "level")
    out = _empty()
    new = dict(notes["clocks"])
    live = [letter for letter in sorted(new) if _live(new[letter])]
    if live:
        letter = live[dice.draw(len(live), rng)]
        new[letter] = _roll(letter, new[letter], episode, level, _cfg()["advance_at"], rng, out)
    return _result(notes, new, out)


def hold(notes: dict, letter: str, episode: int) -> dict:
    """A deed holds a box back: this episode's rolls do not move the clock. Once an episode."""
    _check_whole(episode, "episode")
    state = _changeable(notes, letter)
    if state["held"] == episode:
        raise ValueError(f"clock {letter} is already held in episode {episode}")
    return _result(notes, {**notes["clocks"], letter: {**state, "held": episode}}, _empty())


def back(notes: dict, letter: str) -> dict:
    """A deed sets the clock back one box. A hold stays as it is."""
    state = _changeable(notes, letter)
    if state["at"] == 0:
        raise ValueError(f"clock {letter} is at 0: there is no box to set back")
    return _result(notes, {**notes["clocks"], letter: {**state, "at": state["at"] - 1}}, _empty())


def end(notes: dict, letter: str, level: int, step=None) -> dict:
    """The deed that ends the threat (threats.json `ends`): a hero of a level, or a step with a faction. Filled
    boxes stay filled."""
    _check_whole(level, "level")
    if step is not None:
        _check_whole(step, "step")
    state = _changeable(notes, letter)
    need = data()[state["threat"] - 1]["ends"]
    if "level" in need and level < need["level"]:
        raise ValueError(f"ending clock {letter} needs level {need['level']}")
    if "step" in need and (step is None or step < need["step"]):
        raise ValueError(f"ending clock {letter} needs step {need['step']} with the {need['faction']}")
    return _result(notes, {**notes["clocks"], letter: {**state, "ended": True, "held": None}}, _empty())


def tick(notes: dict, letter: str, level: int) -> dict:
    """A deed ticks one box at once, under the same gate as a roll. A hold stays as it is (unless the tick fills
    the clock)."""
    _check_whole(level, "level")
    state = _changeable(notes, letter)
    out = _empty()
    return _result(notes, {**notes["clocks"], letter: _advance(letter, state, level, out, keep_hold=True)}, out)


def sign(ref) -> dict:
    """What a box shows: a sign reference T<threat>.<box>, like T3.6."""
    m = _SIGN.fullmatch(ref) if isinstance(ref, str) else None
    full = _cfg()["full_at"]
    if not m or int(m.group(1)) > len(data()) or int(m.group(2)) > full:
        raise ValueError(f"not a sign reference (T1.1 to T{len(data())}.{full}): {ref!r}")
    threat, box = int(m.group(1)), int(m.group(2))
    b = _box(threat, box)
    return {"ref": ref, "threat": threat, "box": box, "sees": b["sees"], "where": b["where"],
            "piece": data()[threat - 1]["piece"]}


# ---- the hero's days ----

def days(notes: dict, add: int, since=None) -> dict:
    """The hero's day, `add` days on; with `since` (a day), the whole seasons from it to the new day."""
    cfg = rules.data()["days"]
    if not _is_int(add) or add < 0:
        raise ValueError("the days to add are a whole number, 0 or more")
    day = notes["day"] + add
    if since is not None and (not _is_int(since) or not cfg["first"] <= since <= day):
        raise ValueError(f"since is a day, from {cfg['first']} to the hero's day ({day})")
    changes = [{"field": cfg["label"], "before": notes["day"], "after": day}] if add else []
    return {"day": day, "changes": changes, "seasons_since": None if since is None else (day - since) // cfg["season"]}


# ---- command-line entry points ----

def read_tab(tab: str, text: str) -> dict:
    """The notes, from the tab named on the command line; any other tab is refused."""
    if tab != NOTES:
        raise ValueError(f"the clocks and the days are read from the {NOTES!r} tab, not {tab!r}")
    return read_notes(text)


def clocks_command(notes: dict, episode: int, level: int, passed, one_clock: bool, rng) -> dict:
    if one_clock and passed:
        raise ValueError("--one rolls one clock, for a long rest or a lost fight: give it without --passed-lead")
    if one_clock:
        return one(notes, episode, level, rng)
    return close(notes, episode, level, list(passed or []), rng)
