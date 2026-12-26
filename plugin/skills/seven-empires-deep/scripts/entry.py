"""Chronicle entries and the stamp chain. Standard library only.

An entry is one row of the Chronicle in the campaign book. Each carries a stamp: a short
fingerprint of the entry's own text and of the stamp before it. Lose a row, change a row or
write two rows with one number, and the chain no longer adds up. `verify` finds it.

The stamp is computed over the rendered cell texts (what the book shows), so a row read back
from the book can be checked without any other record.

Section 2 keeps the small state file between calls in one chat, and `turn`, the call that
rolls, records and says whether to save now. This script never reads or writes the book.
"""
import hashlib
import itertools
import json
import os
import re
import tempfile
from pathlib import Path

import book
import dice
import limits
import rules

START = "START"
STAMP_RE = re.compile(r"[0-9a-f]{10}")  # what `_stamp` makes: the first ten hex digits of a SHA-256
FEEDBACK = "feedback"  # a note for the game's maker: the player's words, never play (reference/feedback.md)
KINDS = ("play", "correction", "player-edit", "player-rolled", FEEDBACK)
# A note's row begins `Feedback (<version>): ` from 0.4.0, the version it was left under; `Feedback: ` before. Both
# read alike, everywhere.
_FEEDBACK_HEAD = re.compile(r"^Feedback(?: \((?P<version>[0-9A-Za-z.+-]+)\))?: ")
FEEDBACK_MAX = 600  # the player's words are cut here, with a trailing "…"
_SAID_FEEDBACK = re.compile(r"^feedback\s*:\s*", re.I)
HP_FIELD = "hp"
# The slow threats' clocks and the counts live on the Game master's notes tab, out of the player's sight: a cell
# there is written straight, never as a change in What happened. So are the Steps rows the game master keeps,
# and a sealed note's Opened cell, however it is named (`hugh.py open` prints it as "Sealed notes, Note 10, ...").
_NOTES_FIELD = re.compile(r"^(Clock [A-Z]|Count [A-Z]|Playing|Played|Signs)$|^(Sealed notes\b|Note \d+\b)")
RULES = Path(__file__).resolve().parent / "data" / "rules.json"

# ---------------------------------------------------------------- 1. entries

_NUM_CELL = re.compile(r"^(?P<n>\d+) \(episode (?P<ep>\d+), scene (?P<sc>\d+)\)$")
# A roll in the Rolls cell: the shown line, then, in brackets, only the notes that apply, in plain words and
# this order (R16, reworded so a player can read it; R18):
#   difficulty <rung> | against <what>; <NN>% chance to fail; passed|failed; planned moment <id>;
#   no roll needed: <reason>
# A pass-or-fail roll made now says one of the first two: the difficulty from the ladder, or what a roll off the
# ladder was against (`against armour 16`, `against a stated 13`, `against a contest of 14`). Rows written before
# the against-note have neither, and still read.
_ROLL_ITEM = re.compile(r"^(?P<line>[^\[\]]*?)(?: \[(?P<notes>[^\[\]]*)\])?$")
_NOTE_RUNG = "difficulty "
_NOTE_AGAINST = "against "
_AGAINST = re.compile(r"^(?P<sort>armour|a stated|a contest of) (?P<n>\d+)$")
_AGAINST_SORTS = {"armour": "armour", "a stated": "stated", "a contest of": "contest"}
SORT_WORDS = {"armour": "armour {}", "stated": "a stated {}", "contest": "a contest of {}"}
_NOTE_FAIL = re.compile(r"^(\d+)% chance to fail$")
_NOTE_PLANNED = "planned moment "
_NOTE_BYPASS = "no roll needed: "


def _ws(text) -> str:
    """Each run of whitespace becomes one space, ends stripped (R14): harmless reflow by the
    document app must not break the chain."""
    return " ".join(str(text).split())


def _flat(text):
    """Text that is safe inside a table cell and inside the cell's own separators."""
    return _ws(str(text).replace(";", ",").replace("[", "(").replace("]", ")").replace("|", "/"))


# The document tools turn a straight quote mark into a curly one as a row is saved, so a row stamped over straight
# marks failed its check on the next read (the owner's game, entries 129 to 389). `curl` writes them curly before the
# stamp is made; `_holds` still reads the rows made before 0.5.0.
_OPENS = re.compile(r"(^|[\s(\[{“‘/-])(['\"])")
_STRAIGHT = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})
_SINGLE, _DOUBLE = str.maketrans({"’": "'", "‘": "'"}), str.maketrans({"“": '"', "”": '"'})


def curl(text) -> str:
    """The text with every straight quote mark written as the book keeps it. Text already curly is unchanged."""
    text = _OPENS.sub(lambda m: m[1] + ("‘" if m[2] == "'" else "“"), str(text))
    return text.replace("'", "’").replace('"', "”")


def straight(text) -> str:
    return str(text).translate(_STRAIGHT)


def _true(text) -> str:
    """The "Now true" text: a pipe would split a table cell, so it is written as "/"."""
    return _ws(str(text).replace("|", "/"))


def _opt(text):
    t = "" if text is None else _flat(text)
    return None if t in ("", "-") else t


def _success(v):
    """Whether a d20 test passed: True, False, or None for a roll that is not a test (a damage or world roll)."""
    return None if v is None else bool(v)


def against_sort(text) -> str:
    """What a roll off the ladder was against, from its note's words: `armour`, `stated` or `contest`."""
    m = _AGAINST.match(str(text)) if isinstance(text, str) else None
    if not m:
        raise ValueError(f"not what a roll was against: {text!r} (expected `armour 16`, `a stated 13` or "
                         "`a contest of 14`)")
    return _AGAINST_SORTS[m["sort"]]


def feedback_true(words) -> str:
    """The "What is now true" of a note for the maker: `Feedback (<the version running>): `, then the player's words
    as said, whitespace collapsed, the `feedback:` they began with left out once, and cut at 600 characters with a
    trailing `…`."""
    said = _ws(_SAID_FEEDBACK.sub("", _ws(words), count=1))
    if not said:
        raise ValueError('a feedback note needs the player\'s words in "true": none came. Nothing was rolled')
    return f"Feedback ({book.version()}): " + (said[:FEEDBACK_MAX].rstrip() + "…" if len(said) > FEEDBACK_MAX else said)


def feedback_words(true: str) -> str:
    """The player's words of a note, without the `Feedback (<version>): ` or the older `Feedback: ` its row
    begins with."""
    t = _ws(true)
    m = _FEEDBACK_HEAD.match(t)
    return t[m.end():] if m else t


def feedback_version(true: str):
    """The version a note was left under, as its row says; None for a note saved before 0.4.0."""
    m = _FEEDBACK_HEAD.match(_ws(true))
    return m["version"] if m else None


def is_feedback(e) -> bool:
    return isinstance(e, dict) and e.get("kind") == FEEDBACK


def play_rows(rows) -> list:
    """The rows that are play: every row but the notes for the maker, which are in the chain and count as nothing
    that happened (no turn, scene, exchange, roll or round)."""
    return [e for e in rows if not is_feedback(e)]


def _roll(r: dict) -> dict:
    """A roll record in its one canonical shape (R4: rung, against, planned and bypass are None when absent)."""
    if "line" not in r or not str(r["line"]).strip():
        raise ValueError("a roll needs its shown line")
    fail = r.get("fail")
    rung, against = _opt(r.get("rung")), _opt(r.get("against"))
    if against is not None:
        against_sort(against)
        if rung is not None:
            raise ValueError(f"a roll records its difficulty or what it was against, not both: {r['line']!r}")
    return {
        "line": _flat(r["line"]),
        "rung": rung,
        "against": against,
        "fail": None if fail is None else int(fail),
        "planned": _opt(r.get("planned")),
        "bypass": _opt(r.get("bypass")),
        "success": _success(r.get("success")),
    }


def _value(v):
    """A changed value as the book would give it back: ints stay ints, the rest is text.

    Empty and None are one value, "" (nothing there: a new field, a used-up item). In a cell it
    is shown as `-`, so "-" read back means "" too. The separators cannot survive inside a value:
    ";" becomes ",", "|" becomes "/" and the arrow becomes "->", so a value never corrupts a read-back.
    """
    text = "" if v is None else _ws(str(v).replace(";", ",").replace("|", "/").replace("→", "->"))
    if text in ("", "-"):
        return ""
    return book.normalise(text)


def _change(c: dict) -> dict:
    field = str(c["field"]).strip()
    if not field or ": " in field or ";" in field or "|" in field:
        raise ValueError(f"not a usable field name: {field!r}")
    if _NOTES_FIELD.match(field):
        raise ValueError(f"{field} lives on the Game master's notes tab, out of the player's sight: write its cell "
                         "there, never in What happened")
    return {"field": field, "before": _value(c["before"]), "after": _value(c["after"])}


def _notes(r: dict) -> list:
    notes = []
    if r["rung"]:
        notes.append(_NOTE_RUNG + r["rung"])
    if r["against"]:
        notes.append(_NOTE_AGAINST + r["against"])
    if r["fail"] is not None:
        notes.append(f"{r['fail']}% chance to fail")
    if r["success"] is not None:
        notes.append("passed" if r["success"] else "failed")
    if r["planned"]:
        notes.append(_NOTE_PLANNED + r["planned"])
    if r["bypass"]:
        notes.append(_NOTE_BYPASS + r["bypass"])
    return notes


def _rolls_cell(rolls) -> str:
    out = []
    for r in map(_roll, rolls):
        notes = _notes(r)
        out.append(r["line"] + (f" [{'; '.join(notes)}]" if notes else ""))
    return "; ".join(out)


def _split_rolls(cell: str) -> list:
    """The Rolls cell's items: split at "; " outside brackets (a shown line holds no ";" or brackets)."""
    items, cur, depth = [], "", 0
    i = 0
    while i < len(cell):
        ch = cell[i]
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if depth == 0 and cell.startswith("; ", i):
            items.append(cur)
            cur, i = "", i + 2
            continue
        cur += ch
        i += 1
    items.append(cur)
    return items


def _read_roll(item: str) -> dict:
    m = _ROLL_ITEM.match(item)
    if not m or not m["line"].strip():
        raise ValueError(f"cannot read the Rolls cell: {item!r}")
    r = {"line": m["line"], "rung": None, "against": None, "fail": None, "success": None, "planned": None,
         "bypass": None}
    order = ["rung", "fail", "success", "planned", "bypass"]  # `against` stands where `rung` does
    at = 0
    for note in (m["notes"].split("; ") if m["notes"] is not None else []):
        if note.startswith(_NOTE_RUNG):
            key, value = "rung", note[len(_NOTE_RUNG):]
        elif note.startswith(_NOTE_AGAINST):
            key, value = "against", note[len(_NOTE_AGAINST):]
            if not _AGAINST.match(value):
                raise ValueError(f"cannot read the Rolls cell: {note!r} in {item!r}")
        elif _NOTE_FAIL.match(note):
            key, value = "fail", int(_NOTE_FAIL.match(note).group(1))
        elif note in ("passed", "failed"):
            key, value = "success", note == "passed"
        elif note.startswith(_NOTE_PLANNED):
            key, value = "planned", note[len(_NOTE_PLANNED):]
        elif note.startswith(_NOTE_BYPASS):
            key, value = "bypass", note[len(_NOTE_BYPASS):]
        else:
            raise ValueError(f"cannot read the Rolls cell: {note!r} in {item!r}")
        slot = order.index("rung" if key == "against" else key)
        if slot < at:
            raise ValueError(f"cannot read the Rolls cell, its notes are out of order (a roll has a difficulty or "
                             f"what it was against, not both): {item!r}")
        at = slot + 1
        r[key] = value
    return r


def _shown(v) -> str:
    return "-" if v == "" else str(v)


def _changed_cell(changes) -> str:
    return "; ".join(f"{c['field']}: {_shown(c['before'])} → {_shown(c['after'])}" for c in map(_change, changes))


def _stamp(prev, n, episode, scene, now_true, rolls_cell, changed_cell, kind) -> str:
    body = json.dumps(
        [prev, n, episode, scene, _ws(now_true), _ws(rolls_cell), _ws(changed_cell), _ws(kind)],
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:10]


def _holds(prev: str, e: dict) -> bool:
    """Whether the row's stamp is the one its words give. A row made before 0.5.0 was stamped over the quote marks as
    typed, and the book may have curled either sort in any of its three cells: each is tried each way. Only quote
    marks are forgiven; any other change to a row still fails."""
    if _stamp_of(prev, e) == e["stamp"]:
        return True
    cells_ = (e["true"], _rolls_cell(e["rolls"]), _changed_cell(e["changes"]))
    return any(_stamp(prev, e["n"], e.get("episode", 0), e.get("scene", 0), *tried, e["kind"]) == e["stamp"]
               for tried in itertools.product(*(dict.fromkeys((c, straight(c), c.translate(_SINGLE), c.translate(_DOUBLE)))
                                                for c in cells_)))


def _stamp_of(prev: str, e: dict) -> str:
    return _stamp(prev, e["n"], e.get("episode", 0), e.get("scene", 0), e["true"],
                  _rolls_cell(e["rolls"]), _changed_cell(e["changes"]), e["kind"])


def _curled_roll(r: dict) -> dict:
    r = _roll(r)
    return {**r, "line": curl(r["line"]), "bypass": None if r["bypass"] is None else curl(r["bypass"])}


def _curled_change(c: dict) -> dict:
    return {k: curl(v) if isinstance(v, str) else v for k, v in _change(c).items()}


def mint(prev: str, n: int, true: str, rolls: list, changes: list, kind: str = "play",
         episode: int = 0, scene: int = 0) -> dict:
    """Make entry `n`, stamped over `prev` (the stamp before it; `START` for the first)."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}: {kind!r}")
    if kind == FEEDBACK and (rolls or changes):
        raise ValueError("a feedback note is the player's words for the game's maker: it carries no rolls and no "
                         "changes")
    e = {
        "n": int(n), "episode": int(episode), "scene": int(scene), "true": curl(book.as_read_back(_true(true))),
        "rolls": [_curled_roll(r) for r in rolls], "changes": [_curled_change(c) for c in changes], "kind": kind,
    }
    e["stamp"] = _stamp_of(prev, e)
    return e


def cells(e: dict) -> dict:
    """The entry as the cell texts of one Chronicle row."""
    return {"#": f"{e['n']} (episode {e.get('episode', 0)}, scene {e.get('scene', 0)})", "Now true": e["true"], "Rolls": _rolls_cell(e["rolls"]) or "-",
            "Changed": _changed_cell(e["changes"]) or "-", "Kind": e["kind"], "Stamp": e.get("stamp", "")}


def from_cells(c: dict) -> dict:
    """Rebuild an entry from one row's cell texts. The "#" cell carries n, episode and scene:
    `41 (episode 2, scene 3)`. Whitespace in every cell is collapsed first (R14)."""
    c = {k: _ws(v) for k, v in c.items()}
    m = _NUM_CELL.match(c.get("#", ""))
    if not m:
        raise ValueError(f"cannot read the # cell: {c.get('#')!r} (expected '41 (episode 2, scene 3)')")
    missing = [k for k in ("Now true", "Rolls", "Changed", "Kind", "Stamp") if k not in c]
    if missing:
        raise ValueError(f"the row has no {', '.join(missing)} cell")
    rolls = [_read_roll(item) for item in (_split_rolls(c["Rolls"]) if c.get("Rolls", "") not in ("", "-") else [])]
    changes = []
    cell = c.get("Changed", "")
    for item in cell.split("; ") if cell not in ("", "-") else []:
        field, sep, rest = item.partition(": ")
        before, sep2, after = rest.partition(" → ")
        if not sep or not sep2:
            raise ValueError(f"cannot read the Changed cell: {item!r}")
        changes.append({"field": field, "before": before, "after": after})
    return {
        "n": int(m["n"]), "episode": int(m["ep"]), "scene": int(m["sc"]),
        "true": _true(c["Now true"]), "rolls": [_roll(r) for r in rolls], "changes": [_change(x) for x in changes],
        "kind": c["Kind"], "stamp": c["Stamp"],
    }


def _same(a, b) -> bool:
    def norm(v):
        if isinstance(v, str):
            try:
                return book.normalise(straight(v))
            except ValueError:
                return ""
        return v
    return norm(a) == norm(b)


def _is_gear(field: str) -> bool:
    """What a character carries is a list in one cell, and a row says what joined or left it (`gear: - → a rope`),
    never the whole of it: so it has no one value to follow from row to row, or to find on the sheet."""
    return field == "gear" or field.endswith(" gear")


def verify(rows: list, sheet: dict, anchor: str = None) -> dict:
    """Check numbering, every stamp, every change's `before` against the last `after`, and the end
    values against `sheet`. `anchor` is the stamp at the last close, in place of `START`, so one
    episode's table can be checked on its own."""
    problems = []
    prev = anchor if anchor is not None else START
    expected = 1 if anchor is None else None
    last = {}
    for e in rows:
        n = e["n"]
        if expected is None:
            expected = n
        if n > expected:
            gap = ", ".join(str(i) for i in range(expected, min(n, expected + 5)))
            problems.append(f"entry {gap}{'...' if n - expected > 5 else ''} missing")
        elif n < expected:
            problems.append(f"entry {n} appears twice or out of order")
        expected = n + 1
        if e["kind"] not in KINDS:
            problems.append(f"entry {n}: unknown kind {e['kind']!r}")
        if not _holds(prev, e):
            problems.append(f"entry {n}: the stamp does not match (a row was changed, lost or added before it)")
        prev = e["stamp"]
        if is_feedback(e) and (e["rolls"] or e["changes"]):
            problems.append(f"entry {n}: a feedback note carries rolls or changes; it is never play")
            continue
        for c in e["changes"]:
            f = straight(c["field"])
            if _is_gear(f):
                continue
            if f in last and not _same(last[f], c["before"]):
                problems.append(f"entry {n}: {f} was {last[f]} but the entry says it was {c['before']}")
            last[f] = c["after"]
    sheet = {straight(k): v for k, v in sheet.items()}
    for f, v in last.items():
        if f in sheet and not _same(v, sheet[f]):
            problems.append(f"{f}: the entries end at {v} but the sheet says {sheet[f]}")
    return {"ok": not problems, "problems": problems, "entries": len(rows),
            "last_stamp": rows[-1]["stamp"] if rows else (anchor if anchor is not None else START)}


# ---------------------------------------------------------------- 2. state and turn


def _cadence() -> int:
    data = json.loads(RULES.read_text(encoding="utf-8"))
    if "fight_save_every_rounds" not in data:
        raise ValueError("rules.json has no fight_save_every_rounds")
    return int(data["fight_save_every_rounds"])


def state_path() -> Path:
    return Path(os.environ.get("BROTHER_HUGH_STATE") or Path(tempfile.gettempdir()) / "brother-hugh-state.json")


def load_state():
    try:
        return json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _save_state(st: dict) -> None:
    p = state_path()
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


# ---- rolls made outside `turn`
#
# `roll`, `test`, `fate`, `defeat`, `death-saves` and `journey` show a roll the moment it is made, and the world's
# out-of-sight rolls (`clocks`, `twist`, `hugh-due`) log theirs as `World roll A: 4`. Each line is kept in a small
# file beside the state, anchored at the stamp the state ended at when it was made (START with no state), and the
# next `turn` or `mint` writes it into its row, after its own rolls. That call compares each anchor with the stamp
# the state ended at when the call began, by the same rule, never with the stamp it chains on: a resumed chat's
# first turn chains on the book's stamp with no state, and a remint re-derives it. A line anchored anywhere else
# belonged to an exchange already saved: it is dropped, and said.


def made_path() -> Path:
    """The file of rolls made since the last row: the state file's path with `.made` added to its name."""
    p = state_path()
    return p.with_name(p.name + ".made")


def _read_made() -> list:
    try:
        records = json.loads(made_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [r for r in records if isinstance(r, dict) and isinstance(r.get("line"), str) and r["line"].strip()] \
        if isinstance(records, list) else []


def record_made(lines: list, hidden: bool = False, success=None, behind: bool = False) -> None:
    """Keep each line just printed for the next row: shown, behind the screen (`behind`: saved whole, never shown) or,
    `hidden`, logged out of the player's sight as a world roll. Its anchor is the stamp the chain ends at now:
    the state's last stamp, or START with no state. `success` is a free `test`'s outcome: it had a target, so its
    item says passed or failed (R18), with no difficulty or chance to fail."""
    if not lines:
        return
    anchor = made_anchor(load_state())
    said = {"success": success} if isinstance(success, bool) and not hidden else {}
    records = _read_made() + [{"anchor": anchor, "line": str(line), **({"hidden": True} if hidden else {}),
                               **({"behind": True} if behind and not hidden else {}), **said}
                              for line in lines]
    p = made_path()
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def kept(out: dict, key: str, hidden: bool = False, success=None) -> dict:
    """A command's output, after keeping what it printed under `key` (a line or a list of lines) for the next row,
    with a free test's outcome when `success` is given. What it printed under `behind` is behind the screen. Its
    shown form (`dice.SHOWN`) is for the player alone, never kept."""
    out[key] = [curl(x) for x in out[key]] if isinstance(out[key], list) else curl(out[key])  # said as saved
    if dice.SHOWN in out:
        out[dice.SHOWN] = curl(out[dice.SHOWN])  # its label as the line says it
    printed = out[key]
    record_made(printed if isinstance(printed, list) else [printed], hidden=bool(hidden), success=success,
                behind=key == BEHIND)
    return out


BEHIND = "behind"  # a roll behind the screen: made and saved whole, never shown (reference/game-master.md)
# Whose a test or roll is, said by every one in a `turn` and every free `roll` or `test`: the player's side (the
# hero, a companion) is shown; any other (a foe, a bystander, the world) is behind the screen. One that does not
# say is refused before any die, so a forgotten mark never shows a roll.
SIDE, SIDES, PLAYER, OTHER = "side", ("player", "other"), "player", "other"
# An initiative roll and a death save are behind the screen whoever's they are: who acts first is told as story,
# and a death save shown would tell the player that death was staked. Known by their label.
# "death saving throw" is the same save. A label that only speaks of the word ("Mara takes the initiative with the
# clerk (Persuasion)") names the skill it is, in brackets, and is an ordinary check.
ALWAYS_BEHIND = re.compile(r"(?i)\binitiative\b(?!.*\((?:[^()]*\b)?(?:Persuasion|Deception|Intimidation|Insight|"
                           r"Performance|Athletics|Acrobatics|Perception|Investigation|History|Survival|Stealth)\b)"
                           r"|\bdeath sav(?:es?|ing throws?)\b")


def behind(out: dict) -> dict:
    """A command's output with its roll or rolls behind the screen: its `line` (or `lines`) printed as `behind`, so
    it is never shown, and no shown form."""
    out[BEHIND] = out.pop("line") if "line" in out else out.pop("lines")
    out.pop(dice.SHOWN, None)
    return out


def check_side(side, hidden: bool, label) -> str:
    """Whose a roll is, `player` or `other`, before any die; a hidden roll (the world's) is never the player's."""
    if side is None:
        raise ValueError(f'{label}: say whose roll it is: "side": "player" for the hero\'s or a companion\'s, which '
                         'is shown, or "side": "other" for anyone else\'s, which is behind the screen (a free roll or '
                         "test takes --side player or --side other). Nothing was rolled")
    if side not in SIDES:
        raise ValueError(f'{label}: "side" must be "player" or "other", not {side!r}. Nothing was rolled')
    if side == PLAYER and isinstance(label, str) and ALWAYS_BEHIND.search(label):
        raise ValueError(f'{label}: an initiative roll or a death save is always behind the screen, the hero\'s and '
                         'a companion\'s too: give it "side": "other" (--side other). Nothing was rolled')
    if hidden and side == PLAYER:
        raise ValueError(f'{label}: a hidden roll is the world\'s, never the player\'s side: give it "side": '
                         '"other" (--side other). Nothing was rolled')
    return side


def made_anchor(st) -> str:
    """The stamp a roll made now is anchored at, and a row taken now looks for: the state's last stamp, or START
    with no state."""
    return st["last_stamp"] if st else START


def take_made(anchor):
    """(records, dropped): the rolls anchored at `anchor` (made_anchor of the state as the call began), as roll
    records for the next row (each with `hidden` for a roll logged out of sight), and how many made before an
    earlier save were dropped. The file is removed: call this only after every refusal."""
    records, dropped = [], 0
    for r in _read_made():
        if r.get("anchor") == anchor:
            records.append({"line": r["line"], "hidden": r.get("hidden") is True, "behind": r.get("behind") is True,
                            "success": r["success"] if isinstance(r.get("success"), bool) else None})
        else:
            dropped += 1
    try:
        made_path().unlink()
    except FileNotFoundError:
        pass
    return records, dropped


def _folded(out: dict, made: list, dropped: int) -> dict:
    out["folded"] = len(made)
    if dropped:
        said = (f"{dropped} roll(s) made before the last save were not written: they belonged to an exchange "
                "already saved.")
        out["message"] = f"{out['message']} {said}" if out.get("message") else said
    return out


def _lost_rounds(fight_round, every: int) -> int:
    """Rounds that must have been held when the state file is gone: those after the last round the
    normal cadence would have saved. An estimate (a drop to zero or a forced save is not known)."""
    if not fight_round or fight_round <= 1:
        return 0
    saved = [r for r in range(1, fight_round) if r == 1 or r % every == 0]
    return (fight_round - 1) - max(saved)


def _remint(unsaved: list, prev: str, n: int):
    out = []
    for e in unsaved:
        m = mint(prev, n, e["true"], e["rolls"], e["changes"], e["kind"], e["episode"], e["scene"])
        out.append(m)
        prev, n = m["stamp"], n + 1
    return out, prev, n


def _span(entries) -> str:
    ns = [e["n"] for e in entries]
    return f"entry {ns[0]}" if len(ns) == 1 else f"entries {ns[0]} to {ns[-1]}"


# A save this chat sent and the book does not hold: one refused because another chat wrote first, or one whose
# reply never came and did not land. A new `turn` would write its moment a second time (final review, finding 1).
_NOT_LANDED = ("the last save this chat sent ({entries}) is not in the book, whose last stamp is {stamp}: it was "
               "refused or did not land. Send it again with `turn --resend` (book.md, \"A refused save\"); if the "
               "book has moved past it, drop it with `state --drop`. A new `turn` would write that moment twice. "
               "Nothing was rolled")


def _open_chain(st, doc_rev, prev_from_book, n, fight_round, every):
    """Settle where the next entry chains on. Returns (st_base, prev, next_n, unsaved, lost_rounds)."""
    lost = None
    if prev_from_book is not None:
        s = prev_from_book.strip()
        if s != START and not STAMP_RE.fullmatch(s):
            raise ValueError(f"--prev-from-book takes START or a stamp as the book's Check column shows it (ten "
                             f"characters, 0-9 and a-f), not {s!r}")
        if st is None:
            if n is None and s != START:
                raise ValueError("no saved state and the book's last stamp is not START: pass --n, the number of the entry to write")
            lost = _lost_rounds(fight_round, every)
            return s, s, (n if n is not None else 1), [], lost
        unsaved = list(st.get("unsaved", []))
        stamps = [e["stamp"] for e in unsaved]
        if st.get("awaiting_rev") and s != st["last_stamp"] and s not in stamps:
            raise ValueError(_NOT_LANDED.format(entries=_span(unsaved), stamp=s))
        if s == st["last_stamp"]:
            unsaved, base, new_n = [], s, st["last_n"] + 1
        elif s in stamps:
            unsaved, base, new_n = unsaved[stamps.index(s) + 1:], s, st["last_n"] + 1
        elif s == st.get("base_stamp"):
            base, new_n = s, st["last_n"] + 1
        else:
            if n is None:
                raise ValueError("the book's last stamp is not one this chat made: pass --n, the number "
                                 "of the first entry to write, to re-stamp the unsaved ones after it")
            unsaved, prev, new_n = _remint(unsaved, s, n)
            return s, prev, new_n, unsaved, None
        if n is not None and n != new_n:
            raise ValueError(f"--n {n} does not follow the chain: the next entry is {new_n}")
        return base, (unsaved[-1]["stamp"] if unsaved else s), new_n, unsaved, None
    if st is None:
        raise ValueError("no saved state: read the last stamp from the book and pass --prev-from-book STAMP")
    if doc_rev:
        unsaved = [] if st.get("awaiting_rev") else list(st.get("unsaved", []))
        base = st["last_stamp"] if not unsaved else st["base_stamp"]
    else:
        if st.get("awaiting_rev"):
            raise ValueError("the last entry is waiting to be saved: pass --landed (that save's reply), or --doc-rev (the revision the write "
                             "returned) or --prev-from-book STAMP (read back from the book)")
        unsaved, base = list(st.get("unsaved", [])), st["base_stamp"]
    if n is not None and n != st["last_n"] + 1:
        raise ValueError(f"--n {n} does not follow the chain: the next entry is {st['last_n'] + 1}")
    return base, st["last_stamp"], st["last_n"] + 1, unsaved, None


def _state(base, entry, unsaved, awaiting, doc_rev, inspired=None):
    """The record kept between calls. `inspired` is the [episode, scene] a limit kept at a cost last gave Heroic
    Inspiration in, so it is given once a scene; a new chat starts without it."""
    st = {"base_stamp": base, "last_stamp": entry["stamp"], "last_n": entry["n"],
          "episode": entry["episode"], "scene": entry["scene"], "awaiting_rev": awaiting,
          "doc_rev": doc_rev, "unsaved": unsaved}
    if inspired:
        st["inspired"] = inspired
    return st


def _json_arg(value, what):
    if not isinstance(value, list):
        raise ValueError(f"{what} must be a list")
    return value


def mint_command(true, rolls, changes, kind="play", episode=None, scene=None, n=None,
                 doc_rev=None, prev_from_book=None) -> dict:
    """Mint one entry from rolls already made. Refuses unless told where the chain stands."""
    if kind == FEEDBACK:
        raise ValueError("a feedback note is made by turn, with \"kind\": \"feedback\" (reference/feedback.md), "
                         "never by mint")
    if doc_rev is None and prev_from_book is None:
        raise ValueError("mint needs --doc-rev (the revision the last write returned) or "
                         "--prev-from-book STAMP (the stamp just read back from the book)")
    st = load_state()
    base, prev, next_n, unsaved, _ = _open_chain(st, doc_rev, prev_from_book, n, None, _cadence())
    if unsaved:
        raise ValueError(f"{len(unsaved)} held entries are not written yet: finish them with turn --force-save first")
    ep = episode if episode is not None else (st or {}).get("episode", 0)
    sc = scene if scene is not None else (st or {}).get("scene", 0)
    rolls, changes = _json_arg(rolls, "rolls"), _json_arg(changes, "changes")
    mint(prev, next_n, true, rolls, changes, kind, ep, sc)  # every refusal, before the made rolls are taken
    made, dropped = take_made(made_anchor(st))
    e = mint(prev, next_n, true, rolls + [{"line": r["line"], "success": r["success"]} for r in made], changes, kind,
             ep, sc)
    _save_state(_state(base, e, [e], True, doc_rev))
    return _folded({"entry": e, "cells": cells(e)}, made, dropped)


# The last six are task 5 of 0.7.0 (limits.py): a fight round names "limits", "leaves" and "casts"; in a chat whose
# opening ran under this build every turn names "limits"; a chat begun under an older build may leave them out
# outside a fight.
# "names" is task 6's (names.py): the names this exchange adds to People and places, or offers with no tag yet.
# "at" is task 8's (places.py): where the hero is, a place name or {"place", "spot"}.
# "dungeon" is task 9's (dungeon.py): what the hero does in an open dungeon, read by hugh.py before any die.
_SPEC_KEYS = {"tests", "rolls", "true", "changes", "kind", "episode", "scene",
              "limits", "acts", "agreed", "kept", "leaves", "casts", "names", "at", "dungeon"}
_NEW_KEYS = ("limits", "acts", "agreed", "kept", "leaves", "casts")


def _whole_number(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _flag(item, key, label) -> bool:
    """A true-or-false flag of a test or roll: absent is false; anything but true or false is refused by name."""
    v = item.get(key, False)
    if not isinstance(v, bool):
        raise ValueError(f'{label}: "{key}" must be true or false, not {v!r}')
    return v


def _text_or_none(item, key, label):
    v = item.get(key)
    if v is not None and not isinstance(v, str):
        raise ValueError(f'{label}: "{key}" must be text, not {v!r}')
    return v


# The keys a test and a roll may carry. A roll that is not a pass-or-fail test (damage, a world roll) has no
# difficulty, target or sort, so those keys on it are refused, as is any key neither knows.
TEST_KEYS = {"label", "mod", "score", "prof", "rung", "target", "attack", "against", "mode", "hidden", "neutral",
             "planned", "bypass", "rolled", "free_attack", SIDE}
ROLL_KEYS = {"label", "expr", "hidden", "neutral", "planned", "bypass", "rolled", "damage", SIDE}
# A planned moment's id (`M31`, a vow moment's `V2`): it belongs in the Dice cell's notes, never in a label, which is
# the line the player may be shown.
_MOMENT_ID = re.compile(r"\b[MV]\d+\b")
PLAYER_ROLLED = "player-rolled"
# What the Dice cell cannot hold as typed (`_flat` writes them otherwise), so a label holding one would be shown
# to the player as one text and saved as another.
UNSAVABLE = {"[": "an opening bracket", "]": "a closing bracket", ";": "a semicolon", "|": "a vertical bar",
             "\n": "a line break", "\t": "a tab"}


def _label(item, what, keys, n=None) -> str:
    if not isinstance(item, dict):
        raise ValueError(f"each {what} in the spec must be an object")
    label = item.get("label")
    if not isinstance(label, str) or not label.strip():
        raise ValueError(f'each {what} in the spec needs a "label": the words shown before its dice')
    if item.get(SIDE) == OTHER or item.get("hidden") is True:   # behind the screen: first, so nothing repeats it
        where = f"{what} {n} in the spec" if n is not None else f"a {what} in the spec"
        dice.check_neutral(label, where, '"label":')
        if item.get("neutral") is not None:
            dice.check_neutral(item["neutral"], where, '"neutral":')
    for key in ("label", "neutral"):
        text = item.get(key)
        for ch, name in UNSAVABLE.items():
            if isinstance(text, str) and ch in text:
                raise ValueError(f'{label!r}: its "{key}" holds {name} ({ch!r}), which the book cannot hold as '
                                 "typed: what the player is shown and what is saved would differ. Leave it out")
    unknown = sorted(set(item) - keys)
    if unknown:
        if what == "roll" and set(unknown) <= TEST_KEYS:
            raise ValueError(f'{label}: a roll that is not a pass-or-fail test (damage, a world roll) has no '
                             f'difficulty, target or sort, but it gives {unknown}; a d20 test goes in "tests"')
        raise ValueError(f"{label}: unknown {what} keys {unknown}; a {what} takes {sorted(keys)}")
    if _MOMENT_ID.search(label):
        raise ValueError(f"{label!r}: its label holds a planned moment's id ({_MOMENT_ID.search(label).group()}), "
                         'which is never said: give it as "planned" and leave it out of the label. Nothing was rolled')
    if SIDE in item and item[SIDE] is None:
        raise ValueError(f'{label}: "side" must be "player" or "other", not None. Nothing was rolled')
    check_side(item.get(SIDE), _flag(item, "hidden", label), label)
    return label


def _on_the_ladder(t, n=None) -> dict:
    """A test settled before any die is rolled (rules sheet section 3), every field checked. A test that names
    a difficulty (`rung`) is a roll against the ladder: its target comes from rules.json, filled in when the
    spec leaves it out and refused when the spec gives another number. A test with no difficulty is a roll
    against a number the rules give elsewhere (an attack against a creature's armour, a saving throw against a
    stated number, a contest): it gives its target, which is taken as it stands, and says which it is."""
    label = _label(t, "test", TEST_KEYS, n)
    # the sheet's ability score (and "prof") in place of "mod": the modifier is worked out, never by hand (12d)
    t = {**{k: v for k, v in t.items() if k not in ("score", "prof")},
         "mod": dice.modifier(t.get("mod"), t.get("score"), t.get("prof"), ('"mod"', '"score"', '"prof"'), label)}
    if not _whole_number(t.get("mod")):
        raise ValueError(f'{label}: "mod" must be a whole number, not {t.get("mod")!r}')
    attack, hidden = _flag(t, "attack", label), _flag(t, "hidden", label)
    dice.check_hidden(hidden, t.get("neutral"))
    mode = t.get("mode", "normal")
    if mode not in ("normal", "adv", "dis"):
        raise ValueError(f'{label}: "mode" must be normal, adv or dis, not {mode!r}')
    for key in ("planned", "bypass"):
        _text_or_none(t, key, label)
    if t.get("rung") is None:
        if t.get("target") is None:
            raise ValueError(f"{label}: give its difficulty (\"rung\": easy, moderate, hard or formidable) for a check "
                             "against the ladder, or its \"target\" for a roll against a number the rules give "
                             "(an armour class, a stated number)")
        if not _whole_number(t["target"]) or t["target"] < 1:
            raise ValueError(f"{label}: its \"target\" must be a whole number, 1 or more, not {t['target']!r}")
        return {**t, "against": SORT_WORDS[_sort_of(t, label)].format(t["target"])}
    if attack:
        raise ValueError(f"{label}: an attack is against the creature's armour, so it gives that as its \"target\"; "
                         f"it names no difficulty (it gives \"attack\": true and \"rung\": {t['rung']!r})")
    if t.get("against") is not None:
        raise ValueError(f"{label}: a test with a difficulty is against the ladder; leave \"against\" out")
    ladder = rules.data()["ladder"]
    rung = str(t["rung"]).strip().lower()
    want = rules.pick(ladder, rung, "a difficulty (\"rung\")")
    given = t.get("target")
    if given is not None and (not _whole_number(given) or given != want):
        raise ValueError(f"{label}: the difficulty {rung} has the target {want}, but the spec gives the target "
                         f"{given}. Leave the target out (the script fills it in), or leave the difficulty out "
                         "if the number comes from elsewhere (an armour class, a stated number)")
    return {**t, "rung": rung, "target": want, "against": None}


def _sort_of(t, label) -> str:
    """What a test off the ladder is against: an attack against armour (`"attack": true`), or, for any other
    test, the `"against"` it names: `stated` (a saving throw or check against a number the rules state) or
    `contest`."""
    against = t.get("against")
    if t.get("attack"):
        if against is not None:
            raise ValueError(f"{label}: an attack is against armour; leave \"against\" out")
        return "armour"
    if against in ("stated", "contest"):
        return against
    said = "it names none" if against is None else f"not {against!r}" + (
        " (an attack against armour says \"attack\": true)" if against == "armour" else "")
    raise ValueError(f"{label}: a test with no difficulty says what its target is: \"attack\": true for an attack "
                     "against armour; otherwise \"against\": \"stated\" for a saving throw or check against a "
                     f"number the rules state, or \"against\": \"contest\" for a contest; {said}. Nothing was rolled")


def _a_roll(r, n=None) -> dict:
    """A roll that is not a test (damage, a world roll), checked before any die is rolled."""
    label = _label(r, "roll", ROLL_KEYS, n)
    dice.parse(r.get("expr"))
    dice.check_hidden(_flag(r, "hidden", label), r.get("neutral"))
    _flag(r, "damage", label)  # shown as damage; nothing saved says it
    for key in ("planned", "bypass"):
        _text_or_none(r, key, label)
    return r


def _episode_and_scene(spec: dict):
    """Both from the spec, each 1 or more: a row with no episode is written as episode 0, and a turn run again
    to mend it rolls the dice a second time."""
    for key, where in (("episode", "the resume block's episode"), ("scene", "the scene being played")):
        v = spec.get(key)
        if not _whole_number(v) or v < 1:
            got = "it is missing" if key not in spec else f"it is {v!r}"
            raise ValueError(f'the spec needs "{key}": a whole number, 1 or more ({where}); {got}. Nothing was '
                             "rolled")
    return spec["episode"], spec["scene"]


def _list(spec, key) -> list:
    v = spec.get(key, [])
    if not isinstance(v, list):
        raise ValueError(f'the spec\'s "{key}" must be a list')
    return v


class Fixed:
    """The player's own dice, given to `dice` in place of a random source: each `randint(a, b)` takes the next
    value, which must be on the die. `finish` refuses values left over."""

    def __init__(self, values, label):
        self.values, self.label = list(values), label

    def randint(self, a, b):
        if not self.values:
            raise ValueError(f'{self.label}: "rolled" gives too few dice for this roll')
        v = self.values.pop(0)
        if not a <= v <= b:
            raise ValueError(f"rolled value {v} is not on a d{b}")
        return v

    def finish(self):
        if self.values:
            raise ValueError(f'{self.label}: "rolled" gives too many dice for this roll ({len(self.values)} left over)')


def _rolled(item, label) -> list:
    """A test's or roll's `rolled`: one whole number, or a list of them (two for advantage or disadvantage, an
    expression's dice in order)."""
    v = item["rolled"]
    values = v if isinstance(v, list) else [v]
    if not values or not all(_whole_number(x) for x in values):
        raise ValueError(f'{label}: "rolled" must be a whole number, or a list of whole numbers (the dice the '
                         f"player rolled, in order), not {v!r}")
    return values


def _fixed(item):
    """The player's dice for this item, or None when the script rolls it."""
    return Fixed(_rolled(item, item["label"]), item["label"]) if "rolled" in item else None


def _player_dice(kind, tests, rolls) -> None:
    """`rolled` is on every test and roll of a player-rolled turn, and on none of any other; each is rolled once
    here with the player's dice, so a value off the die, too few or too many is refused before any state is
    read."""
    for item in tests + rolls:
        if (kind == PLAYER_ROLLED) != ("rolled" in item):
            raise ValueError(f'{item["label"]}: ' + (
                'a player-rolled turn gives the dice the player rolled, as "rolled", on every test and roll'
                if kind == PLAYER_ROLLED else
                f'"rolled" is only for a turn of kind {PLAYER_ROLLED!r}, when the player rolls their own dice'))
    if kind != PLAYER_ROLLED:
        return
    for t in tests:
        fixed = _fixed(t)
        dice.d20_test(t["mod"], t["target"], t["label"], t.get("mode", "normal"), attack=bool(t.get("attack")),
                      rng=fixed)
        fixed.finish()
    for r in rolls:
        fixed = _fixed(r)
        dice.roll(r["expr"], fixed)
        fixed.finish()


def settle_spec(spec, fight_round=None, marked=False, tags=None) -> dict:
    """Everything `turn` will refuse, refused here, before any die is rolled or the state file is read: the
    spec's keys, what is now true, episode and scene, kind, each change, each test and roll whole, and the fight
    rules and limits (limits.py; a fight round, `fight_round`, must name them). Gives the tests with their targets
    settled, the rolls, the changes as they will be written, `kept`, a limit kept at a cost (or None), and `notes`
    for the game master. `marked`: this chat's opening ran under this build (session.py), so every turn says
    "limits", and "casts" whenever a slot count goes down. `tags`: whether a name in "names" needs its tag (by
    default as `marked`; session.py says no once the document tool refused the names table in this chat)."""
    if not isinstance(spec, dict) or not isinstance(spec.get("true"), str) or not spec["true"].strip():
        raise ValueError('the spec needs "true": what is now true in the scene')
    extra = set(spec) - _SPEC_KEYS
    if extra:
        raise ValueError(f"unknown spec keys: {sorted(extra)}")
    ep, sc = _episode_and_scene(spec)
    kind = spec.get("kind", "play")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}: {kind!r}")
    true = spec["true"]
    if kind == FEEDBACK:
        carried = [k for k in ("tests", "rolls", "changes", *_NEW_KEYS, "names") if spec.get(k)]
        if carried:
            raise ValueError(f"a feedback note is the player's words for the game's maker, never play: it takes no "
                             f"{', '.join(carried)}. Play the action in a turn of its own. Nothing was rolled")
        true = feedback_true(true)
    _no_day_number(kind, true)
    import names
    named = names.check(spec.get("names"), marked=marked if tags is None else tags)
    changes = []
    for c in _list(spec, "changes"):
        if not isinstance(c, dict) or not {"field", "before", "after"} <= set(c):
            raise ValueError(f'each change needs "field", "before" and "after": {c!r}')
        changes.append(_change(c))
    tests = [_on_the_ladder(t, n) for n, t in enumerate(_list(spec, "tests"), 1)]
    rolls = [_a_roll(r, n) for n, r in enumerate(_list(spec, "rolls"), 1)]
    _player_dice(kind, tests, rolls)
    # a note for the maker is never a round: `turn` refuses one with --fight-round (_note_flags)
    fought = limits.settle(spec, None if kind == FEEDBACK else fight_round, tests, changes,
                           marked=marked and kind != FEEDBACK)
    return {"episode": ep, "scene": sc, "kind": kind, "true": true, "changes": changes, "tests": tests,
            "rolls": rolls, "kept": fought["kept"], "notes": fought["notes"], "names": named}


# "Don't show a day number" (the owner, 2026-12-22): What happened is the player's to read, so its rows say when in plain
# words too. The count of days stays on the notes tab.
_DAY_NUMBER = re.compile(r"(?i)\bday \d+\b")


def _no_day_number(kind: str, true: str) -> None:
    if kind != FEEDBACK and _DAY_NUMBER.search(true):
        raise ValueError(f'"true" gives a day number ({_DAY_NUMBER.search(true).group()!r}): say when in plain words '
                         "(tonight, the next morning, in three days, on market day). Nothing was rolled")


def _make_rolls(settled: dict, rng):
    """The dice, for a spec `settle_spec` has passed: nothing here refuses. A roll the player sees has its shown
    form in `shown`, in the order of `lines`; it is never saved."""
    records, lines, results, shown = [], [], [], []

    def done(res, item, fail):
        hidden = bool(item.get("hidden"))
        screened = hidden or item.get(SIDE) != PLAYER  # a foe's, a bystander's or the world's: saved, never shown
        if not screened:
            shown.append(curl(dice.shown_test(res, bool(item.get("attack"))) if fail is not None
                              else dice.shown_roll(res, bool(item.get("damage")))))
        line = curl(dice.hide(res, hidden, item.get("neutral"))["line"])  # as it will be saved
        records.append({"line": line, "rung": item.get("rung"),
                        "against": item.get("against") if fail is not None else None, "fail": fail,
                        "success": res["success"] if fail is not None else None,
                        "planned": item.get("planned"), "bypass": item.get("bypass")})
        if not screened:
            lines.append(line)
        results.append({**res, "line": line, "hidden": hidden, BEHIND: screened})

    for t in settled["tests"]:
        res = dice.d20_test(t["mod"], t["target"], t["label"], t.get("mode", "normal"),
                            attack=bool(t.get("attack")), rng=_fixed(t) or rng)
        done(res, t, round(100 * res["fail_chance"]))
    for r in settled["rolls"]:
        res = dice.roll(r["expr"], _fixed(r) or rng)
        res["label"] = r["label"]
        res["line"] = dice.roll_line(res, r["label"])
        done(res, r, None)
    return records, lines, results, shown


def _is_hp(field: str) -> bool:
    """The hero's hit points are `hp`; a companion's carry their name first, `Wren hp` (R17)."""
    return field == HP_FIELD or field.endswith(" " + HP_FIELD)


def _drops_to_zero(changes) -> bool:
    return any(_is_hp(c["field"]) and _same(c["after"], 0) and not _same(c["before"], 0) for c in changes)


def _play_saves(st, unsaved: list, e: dict) -> bool:
    """Whether an exchange outside a fight is saved now: every second one (rules.json, `play_save_every`), and at once
    whenever losing it would hurt: the first of a chat, a new scene or episode, any row that is not ordinary play,
    and a change to experience or level (the owner, 2026-12-22: "save every other turn if possible")."""
    if st is None or e["kind"] != "play" or (st.get("episode"), st.get("scene")) != (e["episode"], e["scene"]):
        return True
    if any(c["field"] in ("xp", "level") for c in e["changes"]):
        return True
    if any(is_feedback(x) for x in unsaved):  # a note held for this exchange is written with it
        return True
    return _held(unsaved) >= int(rules.data()["play_save_every"])


def sheet_changes(pending: list) -> list:
    """The cells a save writes for the rows it holds, in order: a field changed more than once, each change going on
    from the last, is one change from its first value to its last."""
    out, at = [], {}
    # a player's own edit is in the cell already; a cost at stake, and a planned moment or fight paid (the award's
    # mark), are the row's alone, never on a sheet; so are another player's hero's hit points in a fight (`guest <name>
    # hp`, crossing.py), who has no table on this book's sheet
    for c in (c for e in pending if e["kind"] != "player-edit" for c in e["changes"]
              if not c["field"].startswith(("cost ", "planned moment ", "planned fight ", "dungeon group ", "guest "))):
        i = None if _is_gear(c["field"]) else at.get(c["field"])
        if i is not None and _same(out[i]["after"], c["before"]):
            out[i] = {**out[i], "after": c["after"]}
        else:
            at[c["field"]] = len(out)
            out.append(dict(c))
    return [c for c in out if not _same(c["before"], c["after"])]


def _held(unsaved) -> int:
    """The moments held for the next save: a note for the maker held with them is not one."""
    return len(play_rows(unsaved))


def _note_flags(note: bool, fight_round, force_save, hold) -> None:
    if note and fight_round is not None:
        raise ValueError("a feedback note is not a round of a fight: give it no --fight-round. Nothing was rolled")
    if hold and not note:
        raise ValueError("--hold is only for a feedback note whose message also holds an action (reference/"
                         "feedback.md); a fight's rounds are held by --fight-round. Nothing was rolled")
    if hold and force_save:
        raise ValueError("--hold keeps the note for the action's save; --force-save saves it now: give one. "
                         "Nothing was rolled")


def _ready(spec, n, doc_rev, prev_from_book, fight_round, force_save, hold, marked, tags):
    """Every refusal `turn` makes, in its order, reading the state and writing nothing: the spec settled whole, the
    note's flags, and the chain opened. Gives (settled, note, cadence, state, the chain)."""
    settled = settle_spec(spec, fight_round, marked, tags)
    note = settled["kind"] == FEEDBACK
    _note_flags(note, fight_round, force_save, hold)
    every = _cadence()
    st = load_state()
    return settled, note, every, st, _open_chain(st, doc_rev, prev_from_book, n, fight_round, every)


def check_turn(spec: dict, n=None, doc_rev=None, prev_from_book=None, fight_round=None, force_save=False,
               hold=False, marked=False, tags=None) -> None:
    """Refuse now whatever `turn_command` would refuse with these arguments, rolling and writing nothing: for a
    caller that rolls its own dice into this turn's row first (a dungeon's wandering check)."""
    _ready(spec, n, doc_rev, prev_from_book, fight_round, force_save, hold, marked, tags)


def turn_command(spec: dict, n=None, doc_rev=None, prev_from_book=None, fight_round=None,
                 force_save=False, rng=None, hold=False, marked=False, tags=None) -> dict:
    """Roll everything an exchange needs, mint the entry, and say whether to save now. Every refusal comes
    before the first die and before the state file is written: the spec is settled whole, then the chain is
    opened (which reads the state, and writes nothing), and only then are the dice rolled.

    A note for the maker (kind `feedback`) rolls nothing and takes no rolls made since the last row: they are
    kept for the next row of play. It is saved now, or, with `hold`, kept for the save of the action its message
    also holds, which writes it first."""
    settled, note, every, st, (base, prev, next_n, unsaved, lost) = _ready(spec, n, doc_rev, prev_from_book,
                                                                           fight_round, force_save, hold, marked, tags)
    inspired = (st or {}).get("inspired")
    gained, inspiration, no_inspiration = limits.grant(settled["kept"], inspired, settled["episode"], settled["scene"])
    if gained:
        settled["changes"].append(_change(gained))
        inspired = [settled["episode"], settled["scene"]]
    records, lines, results, shown = _make_rolls(settled, rng)
    made, dropped = ([], 0) if note else take_made(made_anchor(st))
    records += [{"line": r["line"], "success": r["success"]} for r in made]  # after the turn's own rolls; a folded
    # line is not shown again, and a folded test says passed or failed, with no difficulty or chance
    results += [{"line": r["line"], "hidden": r["hidden"], BEHIND: r["hidden"] or r["behind"], "folded": True}
                for r in made]
    e = mint(prev, next_n, settled["true"], records, settled["changes"], settled["kind"], settled["episode"],
             settled["scene"])
    if note:
        _reanchor_made(made_anchor(st), e["stamp"])  # the next row of play still takes them
    unsaved.append(e)
    due = _play_saves(st, unsaved, e) if fight_round is None else fight_round == 1 or fight_round % every == 0
    save = not hold and (due or force_save or _drops_to_zero(e["changes"]))
    _save_state(_state(base, e, unsaved, save, doc_rev, inspired))
    out = {"lines": lines, dice.SHOWN: shown, "entry": e, "save_now": save, "pending": list(unsaved) if save else [],
           "held": 0 if save else _held(unsaved), "results": results}
    if inspiration:
        out["inspiration"] = inspiration
    if no_inspiration:
        out["no_inspiration"] = no_inspiration
    if settled["notes"]:
        out["notes"] = settled["notes"]
    if save:
        out["sheet_changes"] = sheet_changes(unsaved)
    hint = _episode_length(st, e)
    if hint:
        out["episode_length"] = hint
    if lost is not None:
        out["lost_rounds"] = lost
        if lost:
            out["message"] = (f"The script's record of this fight was lost, so {lost} held round(s) were never written. "
                              "Tell the player plainly and carry on from the book.")
    return _folded(out, made, dropped)


def _episode_length(st, e):
    """A word to the game master, as a new scene opens, once an episode has run its length (the owner, 2026-12-22: his
    episode 5 ran 21 scenes and "should have ended back ... before the beetle")."""
    cfg, scene = rules.data()["episode_scenes"], e["scene"]
    if is_feedback(e) or scene < cfg["look_to_close"] or (st and (st.get("episode"), st.get("scene"))
                                                          == (e["episode"], scene)):
        return None
    if scene >= cfg["close_now"]:
        return (f"scene {scene}: this episode has run long. Close it at the end of this scene; what is unfinished "
                "opens the next one")
    return f"scene {scene}: close this episode at the next natural stop (a goal met, a danger past, a place left)"


def _reanchor_made(old: str, new: str) -> None:
    """Rolls made since the held entry, kept for the next row: anchored at the entry's new stamp once it is
    re-stamped, so the next `turn` still takes them."""
    records = _read_made()
    if old == new or not records:
        return
    records = [{**r, "anchor": new} if r.get("anchor") == old else r for r in records]
    p = made_path()
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def resend_command(tab: str, text: str, given: dict) -> dict:
    """`turn --resend <tab>`: the save this chat sent and the book refused, because another chat wrote first,
    built again on the book as read after the refusal (`text`: the opening's calls 2 and 3, pasted as for the
    check). The entries it holds are re-stamped onto the book's last stamp and numbered from its last entry + 1,
    their rolls as they were: no entry is made and no die is rolled. When they are in the book already, that
    save landed and nothing is sent. `given` is the `--resume` block, which must be the one the book holds now.
    Every refusal comes before the state file is written. What the other chat wrote is not known here: whether
    the held moment still fits the book is the game master's to judge, and `state --drop` drops it."""
    got = book.read_chronicle(tab, text)
    if got["problems"]:
        raise ValueError(f"the paste holds rows that cannot be read ({'; '.join(got['problems'])}): run the check "
                         "and mend the book first")
    block = got["resume"]
    if block is None:
        raise ValueError("the paste holds no resume block: paste the results of the opening's calls 2 and 3 again, "
                         "whole, as for the check")
    s, last_n = block.get("last_stamp") or START, block.get("last_entry") or 0
    rows = got["rows"]
    if rows and (rows[-1]["stamp"], rows[-1]["n"]) != (s, last_n):
        raise ValueError("the book's last row and its resume block disagree: run the check and mend the book first")
    if (given.get("last_stamp") or START, given.get("last_entry") or 0, given.get("save")) != \
            (s, last_n, block.get("save")):
        raise ValueError(f"--resume is not the block the book holds now (save number {given.get('save')}, last "
                         f"entry {given.get('last_entry')}; the book's: save number {block.get('save')}, last entry "
                         f"{last_n}): give it the block from this read (parse-book --tab \"Start here\"), with "
                         "this moment's lines")
    st = load_state()
    if st is None:
        raise ValueError("no saved state: this chat holds no save to send again. Play from the book: give the next "
                         "turn --prev-from-book <its last stamp> and --n <its last entry + 1>")
    held = list(st.get("unsaved", []))
    out = {"lines": [], dice.SHOWN: [], "results": [], "held": 0, "folded": 0}
    if not st.get("awaiting_rev") and not held:
        # nothing of this chat's is unsent: a close batch holds no rows, and one refused or lost a second time
        # finds the first --resend's work done. The chat is set to where the book ends, as that one set it.
        if st["last_stamp"] != s:
            _save_state({**st, "base_stamp": s, "last_stamp": s, "last_n": last_n, "doc_rev": None})
            _reanchor_made(st["last_stamp"], s)
        return {**out, "entry": None, "save_now": False, "pending": [], "resent": 0,
                "note": "this chat holds no rows to send again, and ends where the book does. A close batch is "
                        f"built again with `resume-block`; the next turn takes --prev-from-book {s}"}
    if not st.get("awaiting_rev") or not held:
        raise ValueError(f"nothing was sent: this chat's last turn was not due a save ({_held(held)} round(s) held "
                         "for the next one). --resend is for a save the book refused")
    in_book = {r["stamp"] for r in rows}
    landed = [e for e in held if e["stamp"] in in_book]
    if landed:
        if len(landed) != len(held):
            raise ValueError(f"only part of what this chat sent is in the book ({_span(landed)} of {_span(held)}): "
                             "run the check")
        _save_state({"base_stamp": s, "last_stamp": s, "last_n": last_n, "episode": held[-1]["episode"],
                     "scene": held[-1]["scene"], "awaiting_rev": False, "doc_rev": None, "unsaved": []})
        _reanchor_made(st["last_stamp"], s)
        return {**out, "entry": None, "save_now": False, "pending": [], "resent": 0,
                "note": f"{_span(held)} is in the book already: that save landed, and this chat now ends where the "
                        f"book does. Send none of its rows again; the next turn takes --prev-from-book {s}"}
    pending = _remint(held, s, last_n + 1)[0]
    _save_state(_state(s, pending[-1], pending, True, None, st.get("inspired")))
    _reanchor_made(st["last_stamp"], pending[-1]["stamp"])
    return {**out, "entry": pending[-1], "save_now": True, "pending": pending, "resent": len(pending),
            "sheet_changes": sheet_changes(pending)}


def drop_command() -> dict:
    """`state --drop`: forget what this chat holds unwritten, the held entries and the rolls made since the last
    row, so the next `turn` starts from the book (`--prev-from-book` and `--n`). For a held moment the book has
    moved past in another chat. `dropped` counts the moments; a note for the maker held with them is no moment,
    and its words are given back as `feedback`, to be saved again (reference/feedback.md)."""
    st = load_state()
    held, rolls = (list(st.get("unsaved", [])) if st else []), len(_read_made())
    for p in (state_path(), made_path()):
        try:
            p.unlink()
        except FileNotFoundError:
            pass
    out = {"dropped": _held(held), "rolls_dropped": rolls, "exists": False}
    notes = [{"episode": e["episode"], "scene": e["scene"], "words": feedback_words(e["true"])}
             for e in held if is_feedback(e)]
    if notes:
        out["feedback"] = notes
        out["save_again"] = ("the notes for the maker under `feedback` were dropped with the moment, and are no "
                             "part of it: save each again, with a feedback turn (reference/feedback.md)")
    return out


def state_summary() -> dict:
    st = load_state()
    if st is None:
        return {"exists": False}
    return {"exists": True, "last_stamp": st["last_stamp"], "last_n": st["last_n"],
            "awaiting_rev": st["awaiting_rev"], "unsaved": _held(st.get("unsaved", []))}
