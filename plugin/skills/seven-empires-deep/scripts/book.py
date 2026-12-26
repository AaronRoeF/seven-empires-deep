"""The campaign book: its layout, a new book, the resume block, and reading a tab back. Standard library only.

The book is a Claude doc of eight tabs. This file writes the Markdown for a new book and reads a tab's
Markdown back, as the game master pastes it from a document read. It never reads or writes the book
itself: the game master does that with the document tools (reference/book.md has the exact calls).
"""
import json
import re
from pathlib import Path

_PLAIN = re.compile(r"^[+-]?\d+$")
_GROUPED = re.compile(r"^[+-]?\d{1,3}(,\d{3})+$")
# The skill folder's own copy (byte-equal to the plugin root's, which people read): a host that installs the
# skill folder alone still has it.
ATTRIBUTION = Path(__file__).resolve().parents[1] / "ATTRIBUTION.md"
# The plugin's manifest: the one place the version is written. Every script reads it through `version`.
MANIFEST = Path(__file__).resolve().parents[3] / ".claude-plugin" / "plugin.json"
# What the game master says once when the book was last saved by a newer version than the one running.
NEWER = ("This saved game was last played with a newer version of Seven Empires Deep than the one installed here. "
         "It will still play; updating is best.")


def version() -> str:
    """The plugin's version, from its manifest; `unknown` for a skill folder installed without it."""
    try:
        v = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError, TypeError):
        return "unknown"
    return v if isinstance(v, str) and v.strip() else "unknown"


def _version_key(v):
    """A version as numbers to compare (`0.10.0` after `0.4.1`), or None for one that is not numbers and dots."""
    parts = str(v).split(".") if v else []
    return tuple(int(p) for p in parts) if parts and all(p.isdigit() for p in parts) else None


def newer_than_running(book_version) -> bool:
    """Whether the book was last saved by a newer version than the one running. A book that says none (made
    before 0.4.0), or a version either side cannot read as numbers, is never newer."""
    mine, theirs = _version_key(version()), _version_key(book_version)
    return mine is not None and theirs is not None and theirs > mine


# Task 10 of 0.7.0. A book last saved before 0.7.0 may hold rulings its game master made up on matters this build
# settles by rule; they would now fight the rules. At its first opening under this build the check gives one Ruling,
# word for word, and one plain sentence for the player; the first save writes the Ruling after any the book holds,
# under its own topic (session.py, `talk_ops`), and the same save writes this build's version, so it is given once.
RETIRED_FROM = "0.7.0"
RETIRED_TOPIC = "Settled by the rules"
RETIRED = ("From build 0.7.0 the game's own rules settle experience and what pays it, when a level takes hold, a foe "
           "driven off, a foe leaving reach, gunpowder, and when a dungeon is offered. Earlier rulings on these no "
           "longer apply.")
UPDATED = "This game has been updated, and some rulings made along the way are now part of the game itself."
_NO_RULINGS_YET = "None yet. Each ruling is one line, under a heading for its topic."
_RULINGS_HOW = "Each ruling is one line, under a heading for its topic."


def retired_owed(book_version, talk=None) -> bool:
    """Whether the book is owed the Ruling: it was last saved before 0.7.0, or says no version (before 0.4.0) or one
    that is not numbers, and the choices table, when read, does not already name the Ruling's topic on its Rulings
    row (a book this build saved and an older build saved again)."""
    theirs = _version_key(book_version)
    if theirs is not None and theirs >= _version_key(RETIRED_FROM):
        return False
    cell = rulings_cell(talk)
    return not (cell and RETIRED_TOPIC.lower() in cell[1].lower())


def rulings_cell(talk):
    """The Rulings row of a choices table as read: (its row number counted from 1 below the heading, its cell's text),
    or None."""
    for i, r in enumerate((talk or {}).get("rows") or [], 1):
        if r and " ".join(str(r[0]).split()) == RULINGS_ON:
            return i, " ".join(str(r[1] if len(r) > 1 else "").split())
    return None


def retired_ops(talk) -> tuple:
    """The ops on How you like to play that write the Ruling, as `talk_ops` takes them, and the Rulings row's cell
    after them (None when it is not written). No op in them can be refused by the book's text, whatever shape the
    book is in (task 10, fix round 1):
    - the heading and the Ruling go at the end of the tab, after every ruling the book holds; that op finds no text;
    - the Rulings cell is written only from its words exactly as the read showed them (`rulings`, from
      `rulings_read`), never a copy with its spaces closed up: a cell that says there are none (`none yet`,
      `None yet.`, `-`, in any case) becomes the topic; any other gets the topic after its last words, found by
      the shortest end of the cell that is there once; a cell the read did not show, or one no such end can be
      found in, is left as it is;
    - the sentence that says there are none is replaced only when the read showed it (`sentence`);
    - after a save that carried the Ruling went missing (`plain`), the Ruling goes again by the first op alone.
    No ruling the book holds is changed or removed."""
    talk = talk or {}
    insert = {"op": "insert", "target": {"kind": "root"}, "side": "end", "source": {"as": "markdown", "from": {
        "kind": "inline", "content": f"### {RETIRED_TOPIC}\n\n{RETIRED}"}}}
    if talk.get("plain") or not talk.get("id"):
        return [insert], None
    ops, after, cell = [], None, rulings_cell(talk)
    found = _rulings_find(talk.get("rulings")) if cell else None
    if found:
        text, content, after = found
        ops.append({"op": "replace", "target": {"kind": "find", "text": text, "within": {
            "kind": "cell", "table": talk["id"], "row": cell[0], "col": 1}},
            "with": {"from": {"kind": "inline", "content": content}, "as": "text"}})
    if talk.get("sentence"):
        ops.append({"op": "replace", "target": {"kind": "find", "text": _NO_RULINGS_YET},
                    "with": {"from": {"kind": "inline", "content": _RULINGS_HOW}, "as": "text"}})
    return ops + [insert], after


_BREAK = re.compile(r"\s|\\n")     # a space, or a line break as a read may show it in a cell ("\n")


def _rulings_find(paras):
    """From the Rulings cell's paragraphs as read: (the text to find, word for word as read; what it becomes; the
    cell after, its spaces closed up), or None to leave the cell alone. A cell that says there are none is found
    whole and becomes the topic; any other is found by the shortest end of its last paragraph, cut where a word
    starts, that is in the cell once and holds no line break, and gets the topic after it."""
    if not paras or not isinstance(paras, list):
        return None
    whole = "".join(str(p) for p in paras)
    words = " ".join(_BREAK.sub(" ", whole).split())
    if not words:
        return None
    last = str(paras[-1])
    if words.lower() in (NO_RULINGS, NO_RULINGS + ".", "-"):
        bare = last.strip()
        if len(paras) == 1 and bare and "\n" not in bare and "\\n" not in bare:
            return bare, RETIRED_TOPIC, RETIRED_TOPIC
    tail = last.rstrip()
    for at in sorted({m.end() for m in _BREAK.finditer(tail)} | {0}, reverse=True):
        end = tail[at:]
        if "\n" in end or "\\n" in end:
            break
        if end and whole.count(end) == 1:
            return end, f"{end}, {RETIRED_TOPIC}", f"{words}, {RETIRED_TOPIC}"
    return None


def normalise(cell: str):
    """Cell text to a comparable value: a whole number becomes an int, anything else stays text.

    "300" and "1,200" are numbers, " 12 " is 12, "12 of 20" stays text, and an empty cell
    is an error (a blank where a value belongs is a mistake worth stopping on).
    """
    text = str(cell).replace(" ", " ").strip()
    if not text:
        raise ValueError("the cell is empty")
    if _PLAIN.match(text) or _GROUPED.match(text):
        return int(text.replace(",", ""))
    return text


# ---------------------------------------------------------------- the tabs

# The design's names for the tabs (design 6.6) and the names a player sees, in book order.
TAB = {
    "Where you stand": "Start here",
    "Party": "Your hero and companions",
    "Chronicle": "What happened",
    "Threads": "Unfinished business",
    "World": "People and places",
    "Story so far": "The story so far",
    "Table talk": "How you like to play",
    "Behind the screen": "Game master's notes, in code",
}
ORDER = {name: f"a{i}" for i, name in enumerate(TAB.values())}
CHRONICLE = TAB["Chronicle"]

FIRST_LINE = {
    "Start here": "This is your saved game for Seven Empires Deep. You don't need to do anything here: the game keeps "
                  "it up to date. To play, go back to your Claude chat and type: continue.",
    "Your hero and companions": "Who is in your party, what they carry and how they are doing right now.",
    "What happened": "What happened in your game, one numbered line for each moment the game saved.",
    "Unfinished business": "The quests, promises and debts still open, and what finishing each one is worth.",
    "People and places": "The people, places and groups your hero has met so far.",
    "The story so far": "Your adventure told as a story, a paragraph for each finished episode.",
    "How you like to play": "What you have told the game about how you like to play, and the rulings made along the way.",
    "Game master's notes, in code": "These are the game master's notes, written in code so the story isn't spoiled. "
                                    "Nothing here is for you to read or change.",
}
GM_HEADING = "For the game master (ignore this)"
# The Rulings row of the choices table names the headings under Rulings, so an opening reads the headings
# without reading the rulings themselves (design save rule 4).
RULINGS_ON = "Rulings so far, by topic"
NO_RULINGS = "none yet"

# The column heads of a Chronicle table, as a player sees them, and the cell each one holds.
CHRONICLE_HEAD = {"#": "#", "What is now true": "Now true", "Dice": "Rolls", "What changed": "Changed",
                  "Kind": "Kind", "Check": "Stamp"}
SHEET_HEAD = ("Saved as", "Now", "What it means")
# The quick reference at the top of Your hero and companions, for a player planning a turn: every weapon, spell and
# item that can be used, what it costs, and what it does (the owner, 2026-12-22). It holds nothing that changes in play
# (that is in the sheet's own table below it), so it is written at the making and at a level or a new item only.
QUICK = "Ready for a fight"
QUICK_HEAD = ("What", "Costs", "What it does")
SHEET_TAB = "Your hero and companions"

# What a sheet row means, for the fields every hero has. A companion's fields carry the companion's
# name first ("Wren hp"), so each field name is used once in the whole book (ruling R17).
MEANS = {
    "level": "Level: the level in effect, which makes the hero stronger; a new level takes hold after a long rest",
    "xp": "Experience points, earned in play",
    "hp": "Hit points: harm the hero can take; at 0 they fall",
    "hp max": "The most hit points there can be",
    "ac": "Armor: the number an attack must reach to hit",
    "speed": "How far the hero can move in one turn, in feet",
    "str": "Strength", "dex": "Dexterity", "con": "Constitution",
    "int": "Intelligence", "wis": "Wisdom", "cha": "Charisma",
    "prof": "Added to every roll the hero is trained for",
    "species": "The people the hero comes from", "class": "What the hero is trained to do",
    "background": "What the hero did before the story began",
    "gold": "Gold pieces carried", "gear": "What the hero carries", "attuned": "Magic items bound to the hero",
    "actions": "What they can do in a fight", "wants": "What they want for themselves",
    "features": "What the hero can do beyond attacking",
    "pamphlet": "Brother Hugh's hand-lettered pamphlet. Once between long rests, read a line of it aloud before an "
                "ability check and roll that check with advantage. - until he gives it; ready, used, or not working",
    "bond": "How close they are to the hero, from 0 to 5",
    "weight": "How much they count when a fight is sized: 1, or a half",
    "inspiration": "Heroic Inspiration: yes while the hero has it. Spend it to roll one die again and keep the new "
                   "roll; there is never more than one",
    # A hero brought in on a hero card (task 9b of 0.7.0, herocard.py) has these rows too.
    "subclass": "The path the hero took in their class",
    "attacks": "How many attacks one Attack action makes, by the rules",
    "magic": "Magic things carried, each with what it does",
    "spells": "The spells the hero has ready",
    "look": "How the hero looks",
    "known for": "What the hero is known for",
}
_PROGRESS = ("level", "xp")


def _cell(v) -> str:
    """Text that is safe inside a Markdown table cell: one line, no pipe."""
    if isinstance(v, (list, tuple)):
        v = ", ".join(str(x) for x in v)
    text = " ".join(("" if v is None else str(v)).replace("|", "/").split())
    return text or "-"


def _table(head, rows) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join(" --- " for _ in head) + "|"]
    lines += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def _field(name) -> str:
    name = " ".join(str(name).split())
    if not name or ": " in name or ";" in name or "|" in name:
        raise ValueError(f"not a usable field name: {name!r}")
    return name


def _sheet_rows(fields: dict, prefix: str = "") -> list:
    rows = []
    for key, value in fields.items():
        if key in ("name",):
            continue
        rows.append((_field(prefix + key), value, MEANS.get(key, "")))
    return rows


def _quick_rows(quick) -> list:
    if not isinstance(quick, list) or not all(
            isinstance(q, dict) and set(q) == {"what", "costs", "does"}
            and all(isinstance(v, str) and v.strip() for v in q.values()) for q in quick):
        raise ValueError('the hero\'s "quick" is a list of {"what", "costs", "does"}, each in words: one for each '
                         "weapon, spell and item that can be used")
    return [(q["what"], q["costs"], q["does"]) for q in quick]


def attribution() -> str:
    """The attribution, copied from ATTRIBUTION.md, never retyped."""
    if not ATTRIBUTION.is_file():
        raise ValueError(f"ATTRIBUTION.md is missing at {ATTRIBUTION}")
    return ATTRIBUTION.read_text(encoding="utf-8").strip()


# ---------------------------------------------------------------- the resume block

# (state key, label in the book, type). The order is the block's order.
RESUME = (
    ("episode", "episode", int),
    ("status", "episode is", str),
    ("place", "place", str),
    ("scene", "scene", int),
    ("situation", "situation", str),
    ("question", "question left open", str),
    ("fight", "in a fight", str),
    ("last_entry", "last entry", int),
    ("last_stamp", "last stamp", str),
    ("save", "save number", int),
    ("close_stamp", "stamp at last close", str),
    ("carry", "experience carried", int),
    ("owed", "experience held", list),
    ("chronicle", "chronicle tab", str),
    ("table", "episode table", str),
    ("threads", "open business table", str),
    ("names", "names table", str),
    ("talk", "choices table", str),
    ("story_from", "story from", str),
    ("versions", "tab versions", dict),
    ("game_version", "game version", str),
)
# episode table, open business table, names table, choices table and story from are the ids the opening
# reads narrowly (design save rule 4; see opening_batch). "-" means: read that tab whole, and write the id
# in at the next save.
# save number counts the saves of this book. tab versions holds each tab's revision as the last accepted
# write or read before this save left it, by node id (the document tools keep one revision per tab, none for
# the whole doc): "node rev, node rev". Both from design 6.6.
# experience held (0.7.0) is the experience record's `owed`: the half of a fight's pay held under a foe that got away
# or was got past, as `the bandit: 113; the toll guards: 100`; a book made before 0.7.0 has no such line, and holds none.
# game version is the plugin's version that last saved the book: written at its making and at every save and close
# by the script (never by the game master), so a later build can tell an old book. A book made before 0.4.0 has no
# such line: it reads as None, and its first save writes it.
# A hero brought in on a card (0.7.0, task 9b) has no line of its own here: what it holds that the rules have no
# place for (a town, a ship) is said once in its first situation, `HOLDS_SAID`, and kept as People and places rows,
# so every block, old and new, keeps the same lines.
HOLDS_SAID = "Beyond the sheet the hero holds {}."
# Start here's words above the roads: a book that plays the opening, and one begun with a hero brought in, whose roads
# open at episode 1's close.
ROADS_FROM = ("After the opening, from the end of episode 3, three roads are open. Each says what it could bring you, "
              "what it could cost, and what may happen if you leave it alone. Before then the table is a first draw, "
              "made again when episode 3 ends.")
ROADS_FROM_CARD = ("From the end of episode 1, three roads are open. Each says what it could bring you, what it could "
                   "cost, and what may happen if you leave it alone. Before then the table is a first draw, made again "
                   "when episode 1 ends.")
_LABEL = {label: (key, kind) for key, label, kind in RESUME}
RESUME_OPEN = "```text"
RESUME_CLOSE = "```"
_ID_KEYS = ("table", "threads", "names", "talk", "story_from")


def full_id(value):
    """Every doc node id the game master hands this script is written in full: a read's short id (`.323`) is
    good only inside that read, so one given here is refused before anything is built from it."""
    if isinstance(value, str) and value.strip().startswith("."):
        raise ValueError(f"short id '{value.strip()}': write the full id, the read's prefix and this part")
    return value


def resume_block(state: dict) -> str:
    """The resume block's text: one fenced block of `label: value` lines, overwritten whole at every save.

    It records the stamp at the last close (`close_stamp`), the anchor for the next episode's check, and the
    experience an episode fell short of its budget (`carry`), which the next plan spends.
    """
    if not isinstance(state, dict):
        raise ValueError("the state must be an object")
    unknown = set(state) - {k for k, _, _ in RESUME}
    if unknown:
        raise ValueError(f"unknown resume keys: {sorted(unknown)}")
    lines = [RESUME_OPEN]
    for key, label, kind in RESUME:
        v = state.get(key)
        if v is None:
            text = "-"
        elif kind is int:
            if isinstance(v, bool) or not isinstance(v, int):
                raise ValueError(f"{key} must be a whole number")
            text = str(v)
        elif kind is dict:
            text = _versions_text(v) or "-"
        elif kind is list:
            text = _owed_text(v) or "-"
        else:
            text = " ".join(str(full_id(v) if key in _ID_KEYS else v).replace("`", "'").split()) or "-"
        lines.append(f"{label}: {text}")
    lines.append(RESUME_CLOSE)
    return "\n".join(lines)


def _versions_text(v) -> str:
    if not isinstance(v, dict):
        raise ValueError("versions must be an object of tab node id to revision")
    parts = []
    for node, rev in v.items():
        node = str(full_id(node)).strip()
        if not node or " " in node or "," in node or isinstance(rev, bool) or not isinstance(rev, int):
            raise ValueError(f"not a usable tab version: {node!r} {rev!r}")
        parts.append(f"{node} {rev}")
    return ", ".join(parts)


def _owed_text(v) -> str:
    """`experience held`: each foe's name and the experience held under it, `the bandit: 113; the toll guards: 100`."""
    import xp
    if not isinstance(v, list):
        raise ValueError("experience held must be a list of {\"name\", \"amount\"}")
    return "; ".join(f"{o['name'].replace('`', chr(39))}: {o['amount']}" for o in xp.owed_list(v))


def _read_owed(value: str):
    import xp
    out = []
    for part in value.split(";"):
        name, _, amount = part.strip().rpartition(":")
        try:
            out.append({"name": name.strip(), "amount": int(amount.strip().replace(",", ""))})
        except ValueError:
            raise ValueError(f"the resume block's experience held cannot be read at {part.strip()!r}") from None
    try:
        return xp.owed_list(out) or None
    except ValueError:
        raise ValueError(f"the resume block's experience held cannot be read: {value!r}") from None


def _read_versions(value: str) -> dict:
    out = {}
    for part in value.split(","):
        node, _, rev = part.strip().rpartition(" ")
        try:
            out[node] = int(rev)
        except ValueError:
            raise ValueError(f"the resume block's tab versions cannot be read at {part.strip()!r}") from None
        if not node:
            raise ValueError(f"the resume block's tab versions cannot be read at {part.strip()!r}")
    return out


def resume_text(state: dict, new_versions: dict = None) -> dict:
    """The resume block two ways: `block`, the fenced Markdown a new book holds, and `text`, what a replace of
    the block takes `"as": "text"` (the lines without the fence, which keeps the block's id); and `state`, the
    values it holds. `new_versions`, when given, are merged into the state's own, the new winning (as
    `turn --resume` does)."""
    if new_versions is not None:
        if not isinstance(state, dict):
            raise ValueError("the state must be an object")
        state = {**state, "versions": merge_versions(state.get("versions"), new_versions)}
    block = resume_block(state)
    return {"block": block, "text": "\n".join(block.splitlines()[1:-1]), "state": state}


def close_resume(state: dict, new_versions: dict) -> dict:
    """`hugh.py resume-block`, the close's block: as `resume_text`, but a block with no tab versions is
    refused, as at a save, and `save number` is filled in as `turn` fills it, one more than the block's: the
    close is a save. `state` is the block as the book holds it, with the close's lines changed. Its
    `state.versions` go to `saved` on the close's reply, and its `state` is the next save's --resume."""
    if not isinstance(state, dict):
        raise ValueError("--state must be an object, as parse-book gives the resume block")
    if not new_versions:
        raise ValueError(f"the resume block's tab versions would be left out of date: {VERSIONS_FROM}")
    save = state.get("save")
    if save is not None and (isinstance(save, bool) or not isinstance(save, int)):
        raise ValueError(f"--state: save must be a whole number, not {save!r}")
    return resume_text({**state, "save": (save or 0) + 1, "game_version": version()}, new_versions)


def _read_resume(lines) -> dict:
    out = {}
    for raw in lines:
        label, sep, value = _unescape(raw).strip().partition(": ")
        if not sep and raw.strip().endswith(":"):
            label, value = raw.strip()[:-1], ""
        label = " ".join(label.split())
        if label not in _LABEL:
            continue
        key, kind = _LABEL[label]
        value = " ".join(value.split())
        if value in ("", "-"):
            out[key] = None
        elif kind is int:
            try:
                out[key] = int(value.replace(",", ""))
            except ValueError:
                raise ValueError(f"the resume block's {label!r} is not a whole number: {value!r}") from None
        elif kind is dict:
            out[key] = _read_versions(value)
        elif kind is list:
            out[key] = _read_owed(value)
        else:
            out[key] = value
    return out


# ---------------------------------------------------------------- a new book


def _weight(companions) -> float:
    return 1 + sum(float(c.get("weight", 1)) for c in companions)


def _roads(level: int, weight: float, rng) -> list:
    """Three leads, each with a plan; one of them always offers an item (the rumoured item)."""
    import worldturn
    return worldturn.roads(level, weight, 1, {}, rng)


def rumoured_item(roads: list) -> dict:
    """The first road that offers an item: its name and rarity, never the row's text, and the road's number."""
    n = next(i for i, r in enumerate(roads, 1) if r["plan"]["lasting_step"]["kind"] == "item")
    step = roads[n - 1]["plan"]["lasting_step"]
    return {"name": step["name"], "rarity": step["rarity"], "road": n}


def rumour(item: dict) -> str:
    """The line under "A rumoured item" on Start here."""
    return f"Rumour names a find: {_cell(item['name'])} ({item['rarity']}), somewhere along Road {item['road']}."


def redraw_roads(tab: str, markdown: str, level: int, weight: float, episode: int, book_rows: dict, carry: int,
                 vow: str, keep: list, rng) -> dict:
    """`hugh.py roads`: the roads of the notes tab's Plans table, the kept ones as they are and the others drawn
    again (worldturn.roads). Each road's Clock cell stays as it is, so only Code cells change. Gives the changed
    Code cells as `changes` (field `Road N`), the three lead cards, the rumoured item and its line."""
    import worldturn
    notes = TAB["Behind the screen"]
    if tab != notes:
        raise ValueError(f"the roads are read from the {notes!r} tab, not {tab!r}")
    plans = next((t for t in parse(tab, markdown)["tables"] if t["heading"] == "Plans"
                  and {"Road", "Code", "Clock"} <= set(t["head"])), None)
    if plans is None:
        raise ValueError("the notes have no Plans table (Road, Code, Clock)")
    codes = {" ".join(str(r["Road"]).split()): r["Code"] for r in plans["rows"]}
    names = [f"Road {n}" for n in range(1, worldturn.ROADS + 1)]
    missing = [n for n in names if not codes.get(n)]
    if missing:
        raise ValueError(f"the Plans table has no {', '.join(missing)} row with a code")
    if not isinstance(keep, list):
        raise ValueError("keep must be a list of roads, like Road 2")
    kept = {}
    for road in keep:
        road = " ".join(str(road).split())
        if road not in names:
            raise ValueError(f"there is no {road} to keep: the roads are {', '.join(names)}")
        kept[names.index(road) + 1] = codes[road]
    roads = worldturn.roads(level, weight, episode, kept, rng, book_rows, carry, vow)
    changes = [{"field": name, "before": codes[name], "after": r["ref"]}
               for name, r in zip(names, roads) if r["ref"] != codes[name]]
    item = rumoured_item(roads)
    return {"changes": changes, "cards": [worldturn.lead_card(r["plan"]) for r in roads],
            "rumoured_item": item, "rumour": rumour(item)}


READY_HERO = Path(__file__).resolve().parent / "data" / "ready_hero.json"
# The ready hero's settings; every other setting is the default.
READY_SETTINGS = {"stakes": "standard"}


def ready_book(settings: dict, rng) -> dict:
    """`hugh.py new-book --ready`: the book for the ready hero, who plays alone. Only the file's `hero` reaches the
    book; its `check` (the scores before the background's increases) is for the tests. `settings` are laid over
    READY_SETTINGS."""
    if not isinstance(settings, dict):
        raise ValueError("settings must be an object")
    hero = json.loads(READY_HERO.read_text(encoding="utf-8"))["hero"]
    return new_book(hero, [], {**READY_SETTINGS, **settings}, rng,
                    set_by_game=tuple(k for k in READY_SETTINGS if k not in settings))


# A setting the player never chose (the ready hero's How dangerous) is labelled so: the settings card and the
# `settings` reply leave it out (task 6 of 0.7.0).
BY_GAME = " (set by the game)"


def new_book(hero: dict, companions: list, settings: dict, rng, set_by_game=(), arrival: dict = None) -> dict:
    """A new campaign book: {"title", "tabs"}, the tabs an ordered map of tab name to Markdown. `set_by_game`: the
    settings the player did not choose, labelled so in How you like to play. `arrival`: what a hero brought in on a
    card holds besides its sheet (herocard.arrive's `book`): rulings, People and places rows, the line for what it
    holds beyond the sheet, and where it stands."""
    import dice
    import hughvisits
    import names
    import rules
    import threats
    import worldturn
    if not isinstance(hero, dict) or not str(hero.get("name", "")).strip():
        raise ValueError("the hero needs a name")
    if not isinstance(companions, list) or not all(isinstance(c, dict) and c.get("name") for c in companions):
        raise ValueError("companions must be a list of objects, each with a name")
    if len(companions) > 2:
        raise ValueError("a party is the hero and up to two companions")
    if any(c.get("weight", 1) not in (1, 0.5) or isinstance(c.get("weight", 1), bool) for c in companions):
        raise ValueError("a companion's weight is 1 or 0.5")
    if not isinstance(settings, dict):
        raise ValueError("settings must be an object")
    name = " ".join(str(hero["name"]).split())
    level = int(hero.get("level", 1))
    total = int(hero.get("xp", 0))
    # When Brother Hugh comes is never the player's to set or to see (the owner, 2026-12-16: "a spontaneous
    # surprise"). A chat still running the older text may pass the old "hugh" setting: it is dropped.
    settings = {k: v for k, v in settings.items() if k != "hugh"}
    roads = _roads(level, _weight(companions), rng)
    full = rules.data()["clocks"]["full_at"]

    # Start here
    import xp
    nxt = xp.next_level_xp(level)
    progress = [("level", level, MEANS["level"]),
                ("xp", total, MEANS["xp"] + (f"; {nxt:,} reaches level {level + 1}" if nxt else f"; {xp.TOP}"))]
    cards = [worldturn.lead_card(r["plan"]) for r in roads]
    lead_rows = [(f"Road {i}", c["offers"], c["risks"], c["cost_of_ignoring"]) for i, c in enumerate(cards, 1)]
    item = rumoured_item(roads)
    state = {"episode": 1, "status": "open", "place": settings.get("start_place"), "scene": 0,
             "situation": "The game has not started yet.", "question": None, "fight": "none",
             "last_entry": 0, "last_stamp": "START", "save": 0, "close_stamp": "START", "carry": 0,
             "chronicle": CHRONICLE, "table": None, "threads": None, "names": None, "talk": None,
             "story_from": None, "versions": None,  # versions: first written at the first save
             "game_version": version()}
    arrival = arrival or {}
    if arrival.get("place"):
        state["place"] = arrival["place"]
    if arrival.get("holds"):
        state["situation"] += " " + HOLDS_SAID.format(arrival["holds"])
    start = "\n\n".join([
        FIRST_LINE["Start here"],
        "## Your progress",
        _table(SHEET_HEAD, progress),
        "## Where you could go next",
        (ROADS_FROM_CARD if arrival.get("card") else ROADS_FROM),
        _table(("Road", "What it offers", "What it risks", "If you leave it alone"), lead_rows),
        "## A rumoured item",
        rumour(item),
        "## Standing, training and dangers",
        "Nothing yet. Friends made, skills practised and dangers discovered will be listed here.",
        "## Where the rules come from",
        attribution(),
        f"## {GM_HEADING}",
        resume_block(state),
    ])

    # Your hero and companions. Every hero carries the pamphlet row from the start, empty until Brother Hugh gives
    # it, so giving it is an ordinary change of a cell that is already there.
    # The hero's limits (limits.py) are lines under the hero's table, `Limit: <tag>: <plain words>`, never rows; and
    # every hero has an inspiration row. A new hero starts with what the open rules give its kind: "Human characters
    # start each day with Heroic Inspiration" (rules/core.md, Heroic Inspiration; Resourceful, rules/species.md), so
    # a Human starts `yes` and any other `no`, unless the hero object says otherwise.
    import limits
    pamphlet = rules.data()["pamphlet"]
    lines = limits.sheet_lines(hero.get("limits"))
    hero_fields = {k: v for k, v in hero.items()
                   if k not in _PROGRESS and k not in (pamphlet["field"], "quick", "limits", limits.INSPIRATION)}
    human = re.match(r"human\b", str(hero.get("species", "")).strip().lower()) is not None
    hero_fields[limits.INSPIRATION] = hero.get(limits.INSPIRATION, "yes" if human else "no")
    hero_fields[pamphlet["field"]] = pamphlet["states"][0]
    quick = [f"## {QUICK}", _table(QUICK_HEAD, _quick_rows(hero["quick"]))] if hero.get("quick") else []
    party = [FIRST_LINE["Your hero and companions"], *quick, f"## {name}", _table(SHEET_HEAD, _sheet_rows(hero_fields)),
             *lines]
    for c in companions:
        cname = " ".join(str(c["name"]).split())
        party += [f"## {cname}", _table(SHEET_HEAD, _sheet_rows(c, prefix=cname + " "))]

    chronicle = "\n\n".join([FIRST_LINE["What happened"], "## Episode 1", _table(tuple(CHRONICLE_HEAD), [])])
    threads = "\n\n".join([
        FIRST_LINE["Unfinished business"],
        "## Open",
        _table(("What", "Status", "Worth", "Since episode"), []),
        "## Finished",
        _table(("What", "How it ended", "Episode"), []),
    ])
    world = "\n\n".join([FIRST_LINE["People and places"],
                         "## Everyone so far", _table(tuple(h for h, _ in names.COLUMNS), arrival.get("names", [])),
                         "## What your hero knows", _table(("Name", "Who or what", "Where", "Notes"),
                                                           arrival.get("knows", []))])
    story = "\n\n".join([FIRST_LINE["The story so far"], "Nothing yet: the story begins with your first episode."])

    labels = {"tone": "Tone", "pace": "Pace", "stakes": "How dangerous",
              "avoid": "Things you don't want in your game", "enjoys": "What you enjoy"}
    talk_rows = [(labels.get(k, k) + (BY_GAME if k in set_by_game else ""), v) for k, v in settings.items()
                 if k not in ("start_place",)]
    import herocard
    brought = [" ".join(str(r).split()) for r in arrival.get("rulings", []) if str(r).strip()]
    talk_rows.append((RULINGS_ON, herocard.RULINGS_TOPIC if brought else NO_RULINGS))
    rulings = (["Each ruling is one line, under a heading for its topic.", f"### {herocard.RULINGS_TOPIC}", *brought]
               if brought else ["None yet. Each ruling is one line, under a heading for its topic."])
    talk = "\n\n".join([FIRST_LINE["How you like to play"], _table(("About", "Your choice"), talk_rows),
                        "## Rulings", *rulings])

    sealed = json.loads((Path(__file__).resolve().parent / "data" / "sealed.json").read_text(encoding="utf-8"))
    ladder = hughvisits.ladder(rng)
    if arrival.get("card"):
        # A hero brought in (the owner's ruling, 2026-12-26): no opening at Hopstone. Episode 1 is a plan drawn at the
        # hero's level, as any later episode's is, and the roads open at its close.
        opening = [{"episode": 1, **worldturn.draw_plan(level, _weight(companions), 1, {}, 0, "none", rng)}]
    else:
        taker = dice.draw(6, rng) + 1  # who takes the stones: drawn last, so the roads and the ladder keep their draws
        opening = worldturn.opening_plans(taker, _weight(companions))
    opened = threats.open_clocks(rng)  # the slow threats this game opens: drawn after everything else
    letters = "ABC"[:len(opened)]
    notes = "\n\n".join([
        FIRST_LINE["Game master's notes, in code"],
        "## Plans",
        _table(("Road", "Code", "Clock"), [(f"Episode {e['episode']}", e["ref"], "-") for e in opening]
               + [(f"Road {i}", r["ref"], f"Clock {letters[(i - 1) % len(letters)]}") for i, r in enumerate(roads, 1)]),
        "## Counts",
        _table(("Label", "Now"), [(f"Clock {letter}", f"0 of {full}") for letter in letters]
               + [(rules.data()["days"]["label"], rules.data()["days"]["first"]), ("Count E", 0), ("Count V", 0)]),
        "## Steps",
        # Playing, Played and Signs are kept by the game master: the plan in play, the two before it (older
        # first) and the signs a close printed that are not yet played. None of them draws a die.
        _table(("Label", "Code"), [("Ladder", ladder),
                                   ("Clocks", ".".join(f"{letter}{t}" for letter, t in zip(letters, opened))),
                                   ("Playing", opening[0]["ref"]), ("Played", "-"), ("Signs", "-")]),
        "## Sealed notes",
        _table(("Label", "Opened"), [(f"Note {i}", "no") for i in range(1, len(sealed) + 1)]),
    ])
    tabs = {
        "Start here": start,
        "Your hero and companions": "\n\n".join(party),
        CHRONICLE: chronicle,
        "Unfinished business": threads,
        "People and places": world,
        "The story so far": story,
        "How you like to play": talk,
        "Game master's notes, in code": notes,
    }
    return {"title": f"Seven Empires Deep saved game: {name} (keep this; play in the chat)", "tabs": tabs}


def episodes_per_chronicle_tab() -> int:
    import rules
    return int(rules.data()["episodes_per_chronicle_tab"])


def _episode(episode) -> int:
    if not isinstance(episode, int) or isinstance(episode, bool) or episode < 1:
        raise ValueError("episode must be a whole number, 1 or more")
    return episode


def chronicle_tab_name(episode: int) -> str:
    """The Chronicle tab an episode is written in: a new one every ten episodes (rules.json)."""
    per = episodes_per_chronicle_tab()
    k = (_episode(episode) - 1) // per
    if k == 0:
        return CHRONICLE
    lo = k * per + 1
    return f"{CHRONICLE}, episodes {lo} to {lo + per - 1}"


def chronicle_tab_order(episode: int) -> str:
    """Its place in the tab tray: right after the Chronicle tabs before it."""
    k = (_episode(episode) - 1) // episodes_per_chronicle_tab()
    return ORDER[CHRONICLE] if k == 0 else f"{ORDER[CHRONICLE]}{k:02d}"


def chronicle_tab(episode: int, doc: str = "<the doc>") -> dict:
    """`hugh.py chronicle-tab`: the tab an episode is written in, and, when that episode opens a new tab, the
    four members that add it, to go at the front of the closing batch of the episode before."""
    full_id(doc)
    name, order = chronicle_tab_name(episode), chronicle_tab_order(episode)
    new = episode > 1 and (episode - 1) % episodes_per_chronicle_tab() == 0
    out = {"episode": episode, "name": name, "order": order, "new_tab": new}
    if new:
        birth = f"tab{order}.ldoc"
        content = "\n\n".join([FIRST_LINE[CHRONICLE], f"## Episode {episode}", _table(tuple(CHRONICLE_HEAD), [])])
        out["members"] = [
            {"$lid": "f", "verb": "create", "object": "file", "payload": {"value": {"birthName": birth}}},
            {"$lid": "n", "verb": "create", "object": "node", "engine": "prose",
             "payload": {"parent": {"object": "file", "id": "$lid:f"},
                         "source": {"as": "markdown", "from": {"kind": "inline", "content": content}}}},
            {"verb": "update", "ref": {"object": "file", "id": "$lid:f"},
             "payload": {"kind": "value", "value": {"birthName": birth, "content": {"kind": "node", "id": "$lid:n"}}}},
            {"verb": "update", "ref": {"object": "project", "id": doc},
             "payload": {"kind": "patch", "patch": [
                 {"op": "set", "path": ["tabs", "$lid:f"], "value": {"name": name, "order": order}}]}},
        ]
    return out


def birth_call(book: dict) -> dict:
    """The one `batch` call that creates the book: every tab born, named and placed in order."""
    names = list(book["tabs"])
    first, rest = names[0], names[1:]
    members, patch = [], [{"op": "set", "path": ["tabs", "$lid:f"], "value": {"name": first, "order": ORDER[first]}}]
    for i, tab in enumerate(rest, 2):
        f, n = f"f{i}", f"n{i}"
        birth = f"tab{i}.ldoc"
        members += [
            {"$lid": f, "verb": "create", "object": "file", "payload": {"value": {"birthName": birth}}},
            {"$lid": n, "verb": "create", "object": "node", "engine": "prose",
             "payload": {"parent": {"object": "file", "id": f"$lid:{f}"},
                         "source": {"as": "markdown", "from": {"kind": "inline", "content": book["tabs"][tab]}}}},
            {"verb": "update", "ref": {"object": "file", "id": f"$lid:{f}"},
             "payload": {"kind": "value", "value": {"birthName": birth, "content": {"kind": "node", "id": f"$lid:{n}"}}}},
        ]
        patch.append({"op": "set", "path": ["tabs", f"$lid:{f}"], "value": {"name": tab, "order": ORDER[tab]}})
    members.append({"verb": "update", "ref": {"object": "project", "id": "$lid:p"},
                    "payload": {"kind": "patch", "patch": patch}})
    return {"container": {"kind": "project", "create": {"name": book["title"], "doc": {"markdown": book["tabs"][first]}}},
            "batch": members}


def row_blocks(cells: dict) -> list:
    """One Chronicle row as the document tool's row blocks, ready to insert at the end of the table."""
    return [{"type": "row", "content": [
        {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": cells[key] or "-"}]}]}
        for key in CHRONICLE_HEAD.values()]}]


# ---------------------------------------------------------------- reading a tab back

_ESCAPE = re.compile(r"\\([!-/:-@\[-`{-~])")
_SEPARATOR = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$")


def _unescape(text: str) -> str:
    """Undo the backslash escapes a Markdown export adds (\\| \\[ \\* \\_ ...), and inline line breaks."""
    text = re.sub(r"<br\s*/?>", " ", str(text), flags=re.I)
    return _ESCAPE.sub(r"\1", text).replace(" ", " ")


def as_read_back(text: str) -> str:
    """The words as every read gives them back: inline line breaks and backslash escapes undone (a Markdown
    read), a written \\n made a space (an xml read), whitespace collapsed; repeated until nothing changes. A row
    is stamped over these words, so its stamp still holds once the row is read back."""
    text = " ".join(str(text).split())
    while True:
        back = " ".join(_unescape(text).replace("\\n", " ").split())
        if back == text:
            return text
        text = back


def _split_row(line: str) -> list:
    """The cells of one pipe-table line. A pipe escaped as \\| stays in the cell."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, i = [], "", 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            cur += s[i:i + 2]
            i += 2
            continue
        if s[i] == "|":
            cells.append(cur)
            cur = ""
        else:
            cur += s[i]
        i += 1
    cells.append(cur)
    return [" ".join(_unescape(c).split()) for c in cells]


def _head(cell: str) -> str:
    return cell.strip().strip("*_").strip()


_DOC = re.compile(r"<doc[\s>][\s\S]*?</doc>")


def _xml_docs(text: str) -> list:
    """The <doc ...>...</doc> parts of a pasted document read, parsed. A read pasted as its result shows it
    (JSON string escapes such as \\n, \\" and \\u2192 in it) is unescaped first."""
    import xml.etree.ElementTree as ET
    docs = []
    for seg in _DOC.findall(text):
        tries = [seg]
        if re.search(r'\\(?:u[0-9a-fA-F]{4}|["\\/nrt])', seg):
            try:
                tries.insert(0, json.loads('"' + seg.replace("\n", "\\n").replace("\t", "\\t") + '"'))
            except ValueError:
                pass
        for attempt in tries:
            try:
                docs.append(ET.fromstring(attempt))
                break
            except ET.ParseError:
                continue
        else:
            raise ValueError("a <doc> in the pasted read could not be read: paste the read's xml as it came")
    return docs


def _xml_text(el) -> str:
    """The words of an element, its runs joined as they stand; text proposed for deletion is left out."""
    if el.tag == "gap":
        raise ValueError("the read folded part of a table (<gap/>): read it in full, not as an outline")
    if el.tag in ("del", "comment"):
        return el.tail or ""
    out = el.text or ""
    if el.tag == "mention":
        out += el.get("label", "")
    for child in el:
        out += _xml_text(child)
    return out + (el.tail or "")


def _xml_blocks(docs) -> list:
    out = []
    for doc in docs:
        for el in doc:
            if el.tag == "gap":
                continue
            if el.tag == "table":
                if el.find(".//gap") is not None:
                    raise ValueError("the read folded part of a table (<gap/>): read it in full, not as an outline")
                head, rows = None, []
                for n, row in enumerate(el.iter("row"), 1):
                    cells = [" ".join(" ".join(_xml_text(p).replace("\\n", " ").split())
                                      for p in cell) for cell in row.findall("cell")]
                    if head is None and row.find("cell") is not None and row.find("cell").get("header") == "true":
                        head = [_head(c) for c in cells]
                    else:
                        rows.append((n, cells))
                out.append(("table", head or [], rows, 0))
            elif el.tag == "codeBlock":
                text = (el.text or "") + "".join(_xml_text(c) for c in el)
                out.append(("code", text.replace("\\n", "\n").split("\n")))
            elif el.get("heading"):
                out.append(("heading", " ".join(_xml_text(el).split())))
            else:
                text = " ".join(_xml_text(el).replace("\\n", " ").split())
                if text:
                    out.append(("text", text))
    return out


def _blocks(markdown: str) -> list:
    """The tab as a list of blocks: ("heading", text), ("table", head, rows, line), ("code", lines), ("text", text).

    Takes a document read as it comes (its xml, or the whole result) or Markdown. In Markdown, blank lines
    between the rows of one table are allowed, and backslash escapes are undone.
    """
    if _DOC.search(str(markdown)):
        return _xml_blocks(_xml_docs(str(markdown)))
    lines = str(markdown).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("```") or s.startswith("~~~"):
            fence, body, i = s[:3], [], i + 1
            while i < len(lines) and not lines[i].strip().startswith(fence):
                body.append(lines[i])
                i += 1
            out.append(("code", body))
            i += 1
            continue
        if re.match(r"^#{1,6}\s", s):
            out.append(("heading", _unescape(s.lstrip("#").strip())))
            i += 1
            continue
        nxt = i + 1
        while nxt < len(lines) and not lines[nxt].strip():
            nxt += 1
        if s.startswith("|") and nxt < len(lines) and _SEPARATOR.match(lines[nxt].strip()):
            head = [_head(c) for c in _split_row(s)]
            rows, start, i = [], i + 1, nxt + 1
            while i < len(lines):
                t = lines[i].strip()
                if not t:
                    i += 1
                    continue
                if not t.startswith("|"):
                    break
                after = i + 1
                while after < len(lines) and not lines[after].strip():
                    after += 1
                if after < len(lines) and _SEPARATOR.match(lines[after].strip()):
                    break  # this line heads the next table
                rows.append((i + 1, _split_row(t)))
                i += 1
            out.append(("table", head, rows, start))
            continue
        out.append(("text", _unescape(s)))
        i += 1
    return out


def _value(text: str):
    t = text.strip()
    if t in ("", "-"):
        return ""
    return normalise(t)


def _tables(blocks) -> list:
    out, heading = [], None
    for b in blocks:
        if b[0] == "heading":
            heading = b[1]
        elif b[0] == "table":
            _, head, rows, _ = b
            out.append({"heading": heading, "head": head,
                        "rows": [dict(zip(head, (_value(c) for c in cells))) for _, cells in rows]})
    return out


def _sheet(blocks) -> dict:
    sheet = {}
    for b in blocks:
        if b[0] == "table" and b[1][:2] == list(SHEET_HEAD[:2]):
            for _, cells in b[2]:
                if len(cells) >= 2 and cells[0].strip():
                    sheet[" ".join(cells[0].split())] = _value(cells[1])
    return sheet


def _chronicle(blocks) -> dict:
    import entry
    rows, problems, episode = [], [], None
    for b in blocks:
        if b[0] == "heading":
            episode = b[1]
        if b[0] != "table" or not {"#", "Check"} <= set(b[1]):
            continue
        keys = [CHRONICLE_HEAD.get(h, h) for h in b[1]]
        for line, cells in b[2]:
            c = dict(zip(keys, cells))
            label = c.get("#") or f"line {line}"
            missing = [h for h, k in CHRONICLE_HEAD.items() if k not in keys]
            if missing:
                problems.append(f"row {label}: the table has no {', '.join(repr(h) for h in missing)} column; "
                                "the table was damaged or edited by hand")
                continue
            if len(cells) != len(keys):
                problems.append(f"row {label}: it has {len(cells)} cells where the table has {len(keys)}; "
                                "the row was damaged or edited by hand")
                continue
            try:
                rows.append(entry.from_cells(c))
            except (ValueError, KeyError, TypeError) as e:
                problems.append(f"row {label}: {e}")
    return {"rows": rows, "problems": problems}


def _resume_from(blocks, markdown: str):
    """The resume block in a paste, or None."""
    resume = None
    for b in blocks:
        if b[0] == "code" and any(_unescape(x).strip().startswith("episode:") for x in b[1]):
            resume = _read_resume(b[1])
    if resume is None:
        # no fenced block survived the read: take label lines anywhere after the heading
        lines, on = [], False
        for line in markdown.splitlines():
            if line.strip().lstrip("#").strip() == GM_HEADING:
                on = True
            elif on:
                lines.append(line)
        resume = _read_resume(lines) or None
    return None if resume is None else {k: resume.get(k) for k, _, _ in RESUME}


def _id_tables(text: str) -> list:
    """Every table in the reads of a paste, with its full id and its rows' full ids (the heading row first):
    [{"id", "head", "rows", "row_ids"}]. A read's short ids (`.357`) take that read's prefix. Markdown has no ids,
    so a paste with no xml gives []."""
    if not _DOC.search(str(text)):
        return []
    out = []
    for doc in _xml_docs(str(text)):
        prefix = next((el.get("id").split(".")[0] for el in doc.iter()
                       if el.get("id") and not el.get("id").startswith(".")), "")

        def full(i):
            return (prefix + i) if i and i.startswith(".") else i
        for table in doc.iter("table"):
            if table.find(".//gap") is not None:
                continue
            head, rows, ids = [], [], []
            for row in table.iter("row"):
                cells = [" ".join(" ".join(_xml_text(par).replace("\\n", " ").split()) for par in cell)
                         for cell in row.findall("cell")]
                ids.append(full(row.get("id")))
                if not head and not rows and row.find("cell") is not None and row.find("cell").get("header") == "true":
                    head = [_head(c) for c in cells]
                else:
                    rows.append(cells)
            out.append({"id": full(table.get("id")), "head": head, "rows": rows, "row_ids": ids})
    return out


NAMES_HEAD, KNOWS_COL, TALK_HEAD = "Name", "Who or what", ("About", "Your choice")


def _is_names(table) -> bool:
    return bool(table["head"]) and table["head"][0] == NAMES_HEAD and KNOWS_COL not in table["head"]


def names_table(text: str, table_id=None):
    """The names table (People and places, Everyone so far) in a paste: by the resume block's id when it is
    there, else the one table headed Name without Who or what. Rows as lists of cells; None when not read."""
    tables = _id_tables(text)
    found = [t for t in tables if table_id and t["id"] == table_id and _is_names(t)] or \
        [t for t in tables if _is_names(t)]
    if found:
        return found[0]
    for b in _blocks(text):                       # Markdown: no ids, so nothing can be written from it
        if b[0] == "table" and b[1] and b[1][0] == NAMES_HEAD and KNOWS_COL not in b[1]:
            return {"id": None, "head": list(b[1]), "rows": [cells for _, cells in b[2]], "row_ids": []}
    return None


def talk_table(text: str, table_id=None):
    """The choices table on How you like to play, as names_table reads the names table."""
    tables = [t for t in _id_tables(text) if tuple(t["head"][:2]) == TALK_HEAD]
    found = [t for t in tables if table_id and t["id"] == table_id] or tables
    if found:
        return found[0]
    for b in _blocks(text):
        if b[0] == "table" and tuple(b[1][:2]) == TALK_HEAD:
            return {"id": None, "head": list(b[1]), "rows": [cells for _, cells in b[2]], "row_ids": []}
    return None


def _inner(el) -> str:
    """An element's words as the read shows them, without the text after it."""
    return (el.text or "") + "".join(_xml_text(child) for child in el)


def rulings_read(text: str):
    """The choices table's Rulings cell in a paste, word for word as read (its paragraphs' text, nothing closed up),
    for the Ruling's op (task 10, fix round 1); None when the paste shows no such cell with ids."""
    if not _DOC.search(str(text)):
        return None
    for doc in _xml_docs(str(text)):
        for table in doc.iter("table"):
            rows = table.findall("row")
            if not rows or table.find(".//gap") is not None:
                continue
            head = [" ".join(_inner(c).split()) for c in rows[0].findall("cell")]
            if tuple(head[:2]) != TALK_HEAD:     # one choices table in a book: found by its heading row
                continue
            for row in rows[1:]:
                cells = row.findall("cell")
                if len(cells) > 1 and " ".join(_inner(cells[0]).split()) == RULINGS_ON:
                    return [_inner(par) for par in cells[1]] or [_inner(cells[1])]
    return None


def sentence_shown(text: str) -> bool:
    """Whether a paste shows, word for word in one paragraph, the sentence that says there are no rulings yet."""
    if _NO_RULINGS_YET not in str(text):
        return False
    return any(_NO_RULINGS_YET in _inner(el) for doc in _xml_docs(str(text)) for el in doc.iter()
               if el.tag not in ("doc", "table", "row", "cell"))


STEPS_HEAD, DUNGEON_ROW = ("Label", "Code"), "Dungeon"


def steps_table(text: str):
    """The notes tab's Steps table in a paste, with its id and rows, for the Dungeon row (task 9 of 0.7.0); None
    when the paste holds no ids."""
    found = [t for t in _id_tables(text) if tuple(t["head"][:2]) == STEPS_HEAD]
    return found[0] if found else None


def dungeon_cell(tab: str, markdown: str):
    """The Dungeon row's Code in the notes tab as pasted, or None: a book that has never been offered a dungeon has
    no such row."""
    for t in parse(tab, markdown)["tables"]:
        if t["heading"] == "Steps":
            for r in t["rows"]:
                if " ".join(str(r.get("Label") or "").split()) == DUNGEON_ROW:
                    return " ".join(str(r.get("Code") or "").split()) or None
    return None


def party(text: str):
    """Who the sheets in a paste belong to: the hero (the heading over the table holding `hp`), the companions
    (each heading over a table holding `<heading> hp`), and every sheet value. None with no hero's table."""
    hero, companions, heading = None, [], None
    for b in _blocks(text):
        if b[0] == "heading":
            heading = b[1]
        elif b[0] == "table" and b[1][:2] == list(SHEET_HEAD[:2]) and heading:
            fields = {" ".join(c[0].split()) for _, c in b[2] if c}
            if "hp" in fields and hero is None:
                hero = heading
            elif f"{heading} hp" in fields and heading not in companions:
                companions.append(heading)
    if hero is None:
        return None
    return {"hero": hero, "companions": companions, "sheet": _sheet(_blocks(text))}


def limit_tags(markdown: str) -> list:
    """The tags of the hero's limit lines (`Limit: <tag>: <plain words>`) in a paste, in order; [] when it holds
    none, as in any book made before 0.7.0."""
    import limits
    return limits.read_lines(b[1] for b in _blocks(markdown) if b[0] == "text")


def is_chronicle_tab(name: str) -> bool:
    """What happened, or one of its later tabs ("What happened, episodes 11 to 20")."""
    return name == CHRONICLE or str(name).startswith(CHRONICLE + ", episodes ")


def parse(tab_name: str, markdown: str) -> dict:
    """Read one tab's Markdown, as pasted from a document read.

    Every tab gives `tables` (rows as dicts, cells through `normalise`; `-` and empty give ""). By tab:
      Start here: `sheet` (level, xp), `leads`, `rumoured_item`, `resume` (the resume block, or None)
      Your hero and companions: `sheet` (field name to value; companions' fields carry their name first)
      What happened (any of its tabs): `rows` (entries, ready for verify) and `problems` (rows that could not
        be read, each named, never a traceback). Sheet tables pasted after it are read into `sheet` too.
    """
    if not isinstance(markdown, str):
        raise ValueError("the tab's text must be text")
    blocks = _blocks(markdown)
    out = {"tab": tab_name, "tables": _tables(blocks), "sheet": _sheet(blocks)}
    if tab_name == "Start here":
        out["resume"] = _resume_from(blocks, markdown)
        out["leads"] = [r for t in out["tables"] if t["head"][:1] == ["Road"] and "What it offers" in t["head"]
                        for r in t["rows"]]
        item = None
        for i, b in enumerate(blocks):
            if b[0] == "heading" and b[1] == "A rumoured item":
                item = next((x[1] for x in blocks[i + 1:i + 2] if x[0] == "text"), None)
        out["rumoured_item"] = item
    elif is_chronicle_tab(tab_name):
        out.update(_chronicle(blocks))
    return out


def after_anchor(rows: list, anchor) -> list:
    """The rows after the one stamped `anchor`. The opening read starts at the last closed episode's table,
    so it holds rows the anchor already covers; without that row, all of them."""
    at = [i for i, e in enumerate(rows) if e.get("stamp") == anchor] if anchor is not None else []
    return rows[at[-1] + 1:] if at else rows


def read_chronicle(tab_name: str, text: str) -> dict:
    """The one reader behind verify, audit and close-check with --tab: a What happened tab as pasted, with any
    sheet tables and the resume block pasted beside it. Refuses a name that is not a What happened tab, and
    a paste that holds no What happened table (an empty table, as on a new tab, counts)."""
    if not is_chronicle_tab(tab_name):
        raise ValueError(f"{tab_name!r} is not a What happened tab: give --tab {CHRONICLE!r} (or the later one "
                         "the resume block names) and paste that tab's read, with any others")
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"paste the {tab_name!r} read on standard input (nothing came)")
    blocks = _blocks(text)
    if not any(b[0] == "table" and {"#", "Check"} <= set(b[1]) for b in blocks):
        raise ValueError(f"the paste holds no {CHRONICLE} table (one with # and Check columns): paste the read of "
                         f"{tab_name!r} as it came")
    got = _chronicle(blocks)
    return {"rows": got["rows"], "problems": got["problems"], "sheet": _sheet(blocks),
            "resume": _resume_from(blocks, text)}


def entries(tab_name: str, text: str, anchor: str = None):
    """(entries after the anchor, sheet) for audit and close-check. A row that cannot be read stops the
    command with its problem named."""
    got = read_chronicle(tab_name, text)
    if got["problems"]:
        raise ValueError("; ".join(got["problems"]))
    return after_anchor(got["rows"], anchor), got["sheet"]


def close_inputs(tab_name: str, text: str, anchor: str = None, sheet: dict = None, rows: list = None):
    """(entries, sheet) for close-check: from a pasted tab (the sheet read from the paste, with the values
    given on top), or from entries given as they are."""
    if sheet is not None and not isinstance(sheet, dict):
        raise ValueError("sheet must be an object")
    if rows is not None:
        return rows, dict(sheet or {})
    rows, read = entries(tab_name, text, anchor)
    return rows, {**read, **(sheet or {})}


_DOC_REV = re.compile(r"<doc node=\\?['\"]([^'\"\\]+)\\?['\"] rev=\\?['\"](\d+)")


def versions(text: str) -> dict:
    """Each tab's revision, by node id, from the reads in a paste (`<doc node='...' rev='N'>`)."""
    out = {}
    for node, rev in _DOC_REV.findall(str(text)):
        out[node] = max(int(rev), out.get(node, 0))
    return out


NO_RESUME_BLOCK = "the chain is unbroken, but the paste holds no resume block to confirm where it ends"


# Never `ok` without the sheets, as never without the resume block; `chain_ok` and `versions` still come, so a
# read made only for the versions (a chat that reads Start here and the What happened tab alone) still works.
NO_SHEETS = ("the paste holds no Your hero and companions read, so there are no sheets to check the entries "
             "against: paste the whole results of calls 2 and 3, every ack in them, as they came")


def verify_tab(markdown: str, anchor: str = None, sheet: dict = None, tab: str = CHRONICLE) -> dict:
    """`hugh.py verify --tab`: the Chronicle as pasted, checked; rows that cannot be read are problems.

    `ok` means the book is whole: the chain checks, and the resume block in the paste (the opening's calls 2 and
    3) confirms where it ends. Its anchor, when not given, is the block's `stamp at last close`, and the chain's
    end must be its `last stamp` and `last entry`. A paste with no resume block, or with no Your hero and
    companions read (no sheets to check the entries against, unless `--sheet` gives them), is never `ok`;
    `chain_ok` is the chain's own result either way. Also gives each tab's revision read (`versions`), for the
    next save; `game_version`, the version the book was last saved with and the one running; and `note`, only when
    the book's is the newer, to say to the player once. A book last saved before 0.7.0 (`retired_owed`) also gets
    `ruling`, the one Ruling its first save writes, and `note` is then the plain sentence UPDATED.
    """
    import entry
    if sheet is not None and not isinstance(sheet, dict):
        raise ValueError("sheet must be an object")
    got = read_chronicle(tab, markdown)
    resume = got["resume"]
    if anchor is None and resume and resume.get("close_stamp"):
        anchor = resume["close_stamp"]
    rows = after_anchor(got["rows"], anchor)
    res = entry.verify(rows, {**got["sheet"], **(sheet or {})}, anchor)
    problems = got["problems"] + res["problems"]
    chain_ok = not problems
    if not resume:
        problems.append(NO_RESUME_BLOCK if chain_ok else "the paste holds no resume block to confirm where the "
                        "chain ends")
    else:
        end = got["rows"][-1]["stamp"] if got["rows"] else (anchor or entry.START)
        if resume.get("last_stamp") and end != resume["last_stamp"]:
            problems.append(f"the book's last row is stamped {end}, but the resume block says the last stamp is "
                            f"{resume['last_stamp']}: a save was cut short or the block is out of date")
        if got["rows"] and resume.get("last_entry") is not None and got["rows"][-1]["n"] != resume["last_entry"]:
            problems.append(f"the book's last row is number {got['rows'][-1]['n']}, but the resume block says "
                            f"the last entry is {resume['last_entry']}")
    if "hp" not in got["sheet"] and not sheet:  # fault N: one ack of call 3 alone holds no sheets to check against
        problems.append(NO_SHEETS)
    res["problems"] = problems
    res["ok"] = not problems
    res["chain_ok"] = chain_ok
    res["unreadable_rows"] = len(got["problems"])
    res["anchor"] = anchor or entry.START
    res["checked_against_resume"] = bool(resume)
    res["versions"] = versions(markdown)
    res["limits"] = limit_tags(markdown)  # the sheet's limit tags, for each turn's "limits" and award's --limits
    # The version that last saved the book and the one running, for the scripts (never said); a plain note to say
    # once when the book's is newer. A later build that must mend an old book at the opening reads it here.
    res["game_version"] = {"book": (resume or {}).get("game_version"), "running": version()}
    if newer_than_running(res["game_version"]["book"]):
        res["note"] = NEWER
    elif resume and retired_owed(res["game_version"]["book"], talk_table(markdown)):
        res["ruling"] = RETIRED      # task 10: the first save's talk_ops write it (session.py)
        res["note"] = UPDATED
    return res


# ---------------------------------------------------------------- a save


VERSIONS_FROM = ("pass --versions: each tab's revision, from the opening's check (`verify --tab` gives "
                 "`versions`) or from the last `saved`")


def merge_versions(block, new) -> dict:
    """The block's tab versions and the new ones, together, the new winning. An opening reads only the current
    What happened tab, so its check leaves the earlier ones out; replacing would drop them for good."""
    for v, what in ((block, "the resume block's versions"), (new, "--versions")):
        if v is not None and not isinstance(v, dict):
            raise ValueError(f"{what} must be an object of tab node id to revision")
    merged = {**(block or {}), **(new or {})}
    _versions_text(merged)  # refuses a value that cannot be written
    return merged


def json_arg(text, what):
    """A command-line JSON value, or a plain refusal naming the option."""
    try:
        return json.loads(text)
    except (TypeError, ValueError) as e:
        raise ValueError(f"{what} is not JSON: {e}") from None


def turn_inputs(resume_text_arg, versions_text_arg):
    """`turn`'s --resume and --versions, read and checked before any die is rolled: (resume, versions). A
    --resume needs --versions, as a save writes them into the block; the block that would be written is
    rendered once here, with stand-in values for what `turn` fills in, so a value it cannot write is refused
    now and not after the roll."""
    resume = None if resume_text_arg is None else json_arg(resume_text_arg, "--resume")
    versions = None if versions_text_arg is None else json_arg(versions_text_arg, "--versions")
    if versions is not None:
        merge_versions(None, versions)
    if resume is None:
        return None, versions
    if not isinstance(resume, dict):
        raise ValueError("--resume must be an object, as parse-book gives the resume block")
    if not versions:
        raise ValueError(f"the resume block's tab versions would be left out of date: {VERSIONS_FROM}")
    save = resume.get("save")
    if save is not None and (isinstance(save, bool) or not isinstance(save, int)):
        raise ValueError(f"--resume: save must be a whole number, not {save!r}")
    resume_block({**resume, "last_entry": 1, "last_stamp": "0" * 10, "save": (save or 0) + 1,
                  "versions": merge_versions(resume.get("versions"), versions)})
    return resume, versions


def turn_rows(out: dict, resume: dict = None, new_versions: dict = None) -> dict:
    """`hugh.py turn`'s output, with the rows to append to the episode's table as the document tool takes them,
    and, when it says to save and the resume block is given (as the book holds it, with any lines to change),
    the save number and the block's next text. The block's `tab versions` are its own merged with
    `new_versions`, which a save must give: there is no save without an opening before it, and the opening's
    check gives them, so no case writes the block with none."""
    import entry
    out["rows"] = [r for e in out["pending"] for r in row_blocks(entry.cells(e))]
    if out.get("save_now"):
        if resume is None:
            out["save_number"] = None
            out["note"] = "pass --resume (the resume block as the book holds it) for the save number and its text"
        else:
            if not isinstance(resume, dict):
                raise ValueError("--resume must be an object, as parse-book gives the resume block")
            if not new_versions:
                raise ValueError(f"the resume block's tab versions would be left out of date: {VERSIONS_FROM}")
            last = out["pending"][-1]
            n = (resume.get("save") or 0) + 1
            state = {**resume, "last_entry": last["n"], "last_stamp": last["stamp"], "save": n,
                     "versions": merge_versions(resume.get("versions"), new_versions), "game_version": version()}
            out["save_number"] = n
            out["resume"] = {**resume_text(state), "state": state}
    return out


def saved(prev_versions: dict, text: str) -> dict:
    """`hugh.py saved`: from the batch sent and its reply, pasted together, each tab's new revision (by node id)
    and the guard for the next replace of the resume block (`ifRev`, `ifHash`). `prev_versions` are the versions
    the block this batch wrote holds; the result is those and the reply's, the reply's winning, so a tab the save
    did not touch (an earlier What happened tab) keeps its version."""
    if prev_versions is not None and not isinstance(prev_versions, dict):
        raise ValueError("versions must be an object of tab node id to revision")
    objs = _results(text)
    sent = next((o for o in objs if isinstance(o.get("batch"), list)), None)
    reply = next((o for o in objs if "verdict" in o and ("acks" in o or "reason" in o)), None)
    if sent is None or reply is None:
        raise ValueError("paste the batch you sent and its reply, both as they are")
    if reply.get("verdict") != "allow":
        raise ValueError(f"the save was refused ({reply.get('reason')}): nothing of it was written. Read Start "
                         "here and the episode's table again before anything else")
    acks = reply.get("acks") or []
    if len(acks) != len(sent["batch"]):
        raise ValueError("the reply does not answer every member of the batch: paste the whole reply")
    out, guard = merge_versions(prev_versions, None), None
    for m, a in zip(sent["batch"], acks):
        rev = a.get("rev", (a.get("data") or {}).get("rev"))
        node = full_id((m.get("ref") or {}).get("id")) if (m.get("ref") or {}).get("object") == "node" else a.get("id")
        if rev is None or not node or str(node).startswith("$lid"):
            continue
        out[node] = rev
        if any("ifHash" in op for op in (m.get("payload") or {}).get("ops", [])):
            h = re.search(r"<codeBlock id=['\"][^'\"]*['\"](?: rev=['\"]\d+['\"])? h=['\"](\w+)", a.get("xml", ""))
            guard = {"ifRev": rev, "ifHash": h.group(1) if h else None}
    return {"versions": out, "guard": guard}


# ---------------------------------------------------------------- the opening

# The opening is three calls, always (design save rule 4): (1) read the doc, (2) read Start here whole,
# (3) one batch of read members, built by `opening_batch` from what (1) and (2) returned. Each member reads
# no more than the rule names, so the opening does not grow with the campaign.
OPENING_CALLS = 3
OPENING_READS = 9


def _results(text: str) -> list:
    """The JSON objects in a paste of tool results (anything between them is skipped)."""
    out, dec, i = [], json.JSONDecoder(), 0
    while True:
        i = text.find("{", i)
        if i < 0:
            return out
        try:
            obj, end = dec.raw_decode(text, i)
        except ValueError:
            i += 1
            continue
        if isinstance(obj, dict):
            out.append(obj)
        i = end


def _project(text: str):
    """(doc id, {tab name: node id}) from a pasted read of the doc."""
    for obj in _results(text):
        value = obj.get("value") if isinstance(obj.get("value"), dict) else {}
        # the read gives the tabs as `files` beside `value` (as returned live), or inside it
        files = obj.get("files") if isinstance(obj.get("files"), list) else value.get("files")
        if isinstance(files, list):
            slug = ((value.get("artifact") or {}).get("slug") or (obj.get("frame") or {}).get("slug")
                    or (obj.get("artifact") or {}).get("slug"))
            nodes = {f["name"]: f["content"]["id"] for f in files
                     if isinstance(f, dict) and isinstance(f.get("content"), dict) and "id" in f["content"]}
            if slug and nodes:
                return slug, nodes
    raise ValueError("paste the read of the doc (its result lists the tabs as files) with the Start here read")


def _read(node: str, view: dict) -> dict:
    return {"verb": "read", "ref": {"object": "node", "id": node}, "engine": "prose", "payload": view}


def opening_batch(text: str) -> dict:
    """The third call of an opening: one `batch` of read members, from the first two reads pasted together.

    Whole: Your hero and companions; Game master's notes, in code. Narrow, by the ids the resume block keeps:
    the chronicle tab from the episode's table (after a close that is the old table, then the new heading and
    its empty table), the open business table, the names table, the choices table (its Rulings row names the
    rulings' topics) and The story so far from the second-to-last paragraph. An id given as `-` reads that
    tab whole; write the id in at the next save.
    """
    doc, nodes = _project(text)
    resume = parse("Start here", text).get("resume")
    if not resume:
        raise ValueError("no resume block in the paste: paste the Start here read with the read of the doc")
    chronicle = resume.get("chronicle") or CHRONICLE
    plan = [("Your hero and companions", None, None), (chronicle, "table", "from"),
            ("Unfinished business", "threads", "parentId"), ("People and places", "names", "parentId"),
            ("The story so far", "story_from", "from"), ("How you like to play", "talk", "parentId"),
            ("Game master's notes, in code", None, None)]
    batch = []
    for tab, key, how in plan:
        if tab not in nodes:
            raise ValueError(f"the doc has no tab named {tab!r}")
        view = {"kind": "view"}
        if key and resume.get(key) and not str(resume[key]).startswith("."):  # a short id reads whole, as "-" does
            view[how] = resume[key]
        batch.append(_read(nodes[tab], view))
    return {"container": {"kind": "project", "id": doc}, "batch": batch}


def sheet_link(text: str):
    """The link that opens the book on the hero's sheet: the doc's own link and the tab's file id. From the read of
    the doc; None when that read gives no link."""
    for obj in _results(text):
        files = obj.get("files") if isinstance(obj.get("files"), list) else (obj.get("value") or {}).get("files") \
            if isinstance(obj.get("value"), dict) else None
        url = (obj.get("frame") or {}).get("artifactUrl") or (obj.get("frame") or {}).get("url")
        tab = next((f.get("id") for f in files or [] if isinstance(f, dict) and f.get("name") == SHEET_TAB), None)
        if url and tab:
            return f"{url}#{tab}"
    return None
