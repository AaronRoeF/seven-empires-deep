"""The hero card (task 9b of 0.7.0): a hero brought in from another game, and the card this game prints for its own
hero, so a hero can cross to another player's game (task 9c). Standard library only.

A card is one block of plain text a player can copy on a phone. The script prints it and the script reads it:

    Seven Empires Deep hero card, form 1
    Name: Ivo Thorn
    People: Human
    Class: Fighter
    Subclass: Champion
    Level: 7
    ...

Each line is `Label: value`; a list label stands alone and its items follow, one a line, each `- item`. What a card
holds is LABELS, in order. What it never holds (FORBIDDEN): anything of the game master's notes, anything behind
the screen, the game's feedback address or any email address, a player's real name, and anything of the one
character a player meets only in the story. A card that holds any of these is refused, naming what, and nothing is
made from it.

A card that arrives (`arrive`) is held to this game: a level from 1 to 10, experience inside its level's range,
hit points no higher than the rules allow; armour, attacks and damage worked out by the rules (heromath.py), never
taken from the card. What changed is said in `changes`, one plain line each. Homemade rulings arrive as rulings;
what the rules have no place for (a town held, a ship) arrives as story, in People and places.
"""
import json
import re
from pathlib import Path

import heromath
import places
import rules

GAME = "Seven Empires Deep"
FORM = 1
HEAD = f"{GAME} hero card, form {FORM}"
_HEAD = re.compile(rf"^{GAME} hero card, form (\d+)\s*$", re.I)
TOP_LEVEL = rules.TOP_LEVEL
MAKER = Path(__file__).resolve().parent / "data" / "maker.json"

# (label on the card, key, kind). kind: one (a value on the line), list (comma-separated on the line), items (one a
# line under the label, `- item`), pairs (items each `name: one line`).
LABELS = (
    ("Name", "name", "one"),
    ("People", "people", "one"),
    ("Class", "class", "one"),
    ("Subclass", "subclass", "one"),
    ("Level", "level", "one"),
    ("Experience", "xp", "one"),
    ("Scores", "scores", "one"),
    ("Hit points", "hp", "one"),
    ("Worn", "worn", "list"),
    ("Weapons", "weapons", "list"),
    ("Magic", "magic", "pairs"),
    ("Coin", "coin", "one"),
    ("Carried", "carried", "list"),
    ("Spells", "spells", "list"),
    ("Look", "look", "items"),
    ("Where", "where", "one"),
    ("Known for", "known", "items"),
    ("Holds", "holds", "pairs"),
    ("Companions", "companions", "pairs"),
    ("Limits", "limits", "pairs"),
    ("Rulings", "rulings", "items"),
)
_BY_LABEL = {label.lower(): (key, kind) for label, key, kind in LABELS}
MOST = {"look": 2, "known": 3}
LINE_MOST = 240       # characters in one line of a card: a line, not a paragraph
NEEDED = ("name", "people", "class", "level", "scores", "where")
NEED_WORDS = {"name": "the hero's name", "people": "the people the hero comes from (Human, Elf, Dwarf...)",
              "class": "the class, one the open rules hold", "level": "the level", "scores":
              "all six ability scores", "where": "where the hero is now"}
# Labels a card never holds, and the words for why: a player's own name above all.
NEVER_LABELS = {"player": "the player's name", "played by": "the player's name", "real name": "the player's name",
                "owner": "the player's name", "email": "an email address", "address": "an email address"}

# Tags for the rows a card's story makes in People and places (two to six plain words, names.py).
COMPANION_TAG = "a companion from before"
HOLD_TAG = "held by the hero"
PLACE_TAG = places.UNMAPPED_TAG        # a card place the map lacks: on no road (places.py)
RULINGS_TOPIC = "Brought in with the hero"
COINS = ("platinum", "gold", "electrum", "silver", "copper")
_COIN = re.compile(r"^\s*([\d,]+)\s*(pp|gp|ep|sp|cp|platinum|gold|electrum|silver|copper)?(?: pieces?)?\s*$", re.I)
_SHORT_COIN = {"pp": "platinum", "gp": "gold", "ep": "electrum", "sp": "silver", "cp": "copper"}
_SCORE = re.compile(r"(strength|dexterity|constitution|intelligence|wisdom|charisma|str|dex|con|int|wis|cha)\.?\s*:?\s*"
                    r"(\d{1,2})", re.I)


def _plain(v) -> str:
    return " ".join(str(v).split())


def _split(value: str, numbers=False) -> list:
    """A comma list, commas inside brackets kept: `Chain Mail, Gaming Set (dice, cards)`. With `numbers`, a comma
    between two digits is part of a number, as in `1,500 gold`, wherever coin is read."""
    out, depth, cur = [], 0, ""
    for i, ch in enumerate(value):
        depth += ch == "(" or ch == "["
        depth -= ch == ")" or ch == "]"
        if numbers and ch == "," and value[i - 1:i].isdigit() and value[i + 1:i + 2].isdigit():
            cur += ch
        elif ch == "," and depth <= 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x for x in (_plain(x) for x in out) if x and x not in ("-", "none", "nothing")]


def _whole(text, what) -> int:
    t = _plain(text).replace(",", "")
    if not re.fullmatch(r"-?\d+", t):
        raise ValueError(f"the card's {what} is not a whole number: {text!r}")
    return int(t)


# ---------------------------------------------------------------- what a card never holds

_CODE = re.compile(r"\b[A-Z]{1,2}\d+[-a-z]*(?:\.[A-Z]{1,2}\d+[-a-z]*)+\b|\bT\d+\.\d+\b")
_NOTES = re.compile(r"\b(Count [DEV]|Clock [A-C]|Note \d{1,2}|Sealed notes?|(?:World|Foe) roll(?: [A-Z\d]+)?)\b")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_HIM = re.compile(r"\bhugh\b", re.I)    # the one character met only in the story (SKILL.md): never on a card
LEFT_OUT = "One line of the card cannot come into this game, so it is left out."
LEFT_OUT_ITEM = "One thing on the card cannot come into this game, so it is left out."


# A name the game master may paste into a later command (the JSON of `turn --spec`, `word-back --about`) holds none
# of these marks, so it is always safe inside single quotes; a straight quote mark in anything printed for the game
# master is curled, as the book curls it (`printed`).
_NAME_MARKS = re.compile(r"[`$\\;<>|\x00-\x1f\x7f]")
NAME_MARKS = "a mark a name cannot have"


def safe_name(name, what: str):
    """Refuses a name holding a mark a name cannot have; gives the name back as it is otherwise."""
    if _NAME_MARKS.search(str(name or "")):
        raise ValueError(f"{what} holds {NAME_MARKS} (` $ \\ ; < > | or a control mark): ask the player for it "
                         "without that mark. Nothing was changed")
    return name


def printed(v):
    """What a command prints for the game master, every straight quote mark curled as the book keeps it, so nothing
    in it can close the quoting of a later command it is pasted into."""
    import entry
    if isinstance(v, dict):
        return {k: printed(x) for k, x in v.items()}
    if isinstance(v, list):
        return [printed(x) for x in v]
    return entry.curl(v) if isinstance(v, str) else v


def _names_him(text: str, own: str = "") -> bool:
    """True when the text names the one character met only in the story. The hero's own name is never checked:
    its words are taken out first. Such a line is left out, never refused, and nothing says why."""
    for w in re.findall(r"[^\W\d_]+", own or ""):
        text = re.sub(rf"\b{re.escape(w)}\b", " ", text, flags=re.I)
    return bool(_HIM.search(text))


# The lines a card writes as a comma list: each label of kind list, and Coin, which `_coin` splits the same way.
COMMA_LINES = {key for _, key, kind in LABELS if kind == "list"} | {"coin"}


def without_items(line: str, own: str = ""):
    """A comma-list line of a card (Worn, Weapons, Carried, Spells, and Coin) that names the one character met only in
    the story, with only the items naming him taken out: (the line, how many), or None for any other line, which is
    left out whole."""
    label, sep, value = line.partition(":")
    key = _BY_LABEL.get(_plain(label).lower(), ("", ""))[0]
    if not sep or key not in COMMA_LINES or line.strip().startswith(("- ", "* ", "• ")):
        return None
    items = _split(value, numbers=key == "coin")
    keep = [x for x in items if not _names_him(x, own)]
    if len(keep) == len(items):
        return None
    return f"{_plain(label)}: {', '.join(keep)}", len(items) - len(keep)


def _sealed_texts() -> list:
    """The sealed notes' texts, for the check alone: never printed, never returned."""
    import cipher
    path = Path(__file__).resolve().parent / "data" / "sealed.json"
    out = []
    for i in range(1, len(json.loads(path.read_text(encoding="utf-8"))) + 1):
        try:
            out.append(_plain(cipher.open_label(cipher.note_label(f"Note {i}", path), path).get("text", "")).lower())
        except (ValueError, KeyError):
            continue
    return [t for t in out if t]


def _holds_sealed(text: str) -> bool:
    words = _plain(text).lower().split()
    runs = {" ".join(words[i:i + 6]) for i in range(max(0, len(words) - 5))}
    return any(any(r in note for r in runs) for note in _sealed_texts()) if runs else False


def forbidden(text: str) -> list:
    """What in this text a card must never hold, each named in a few words; [] when there is nothing."""
    found = []
    if _EMAIL.search(text):
        found.append("an email address (the game's feedback address and a player's own never go on a card)")
    m = _CODE.search(text) or _NOTES.search(text)
    if m:
        found.append(f"something from the game master's notes ({m[0]!r}): what is behind the screen never goes on "
                     "a card")
    if _holds_sealed(text):
        found.append("words from the game master's sealed notes")
    for line in text.splitlines():
        label = _plain(line.split(":", 1)[0]).lower() if ":" in line else ""
        if label in NEVER_LABELS:
            found.append(NEVER_LABELS[label])
    return found


def refuse_forbidden(text: str, what="the card") -> None:
    found = forbidden(text)
    if found:
        raise ValueError(f"{what} is refused, and nothing is made from it: it holds " + "; ".join(found)
                         + ". Take that out and give it again")


# ---------------------------------------------------------------- reading and printing a card

def parse(text: str) -> dict:
    """A card's text, as printed or as the game master filled it, into its fields. Every label is optional here;
    `missing` says what a hero needs. Refuses a card of another form, a line it cannot place, or anything FORBIDDEN."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("give the card's text")
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    lines = [ln for ln in lines if ln.strip() and not ln.strip().startswith(("```", "~~~"))]
    own = next((_plain(ln.split(":", 1)[1]) for ln in lines if ":" in ln
                and _plain(ln.split(":", 1)[0]).lower() == "name"), "")
    kept, dropped, items = lines[:1], 0, 0
    for ln in lines[1:]:
        if not _names_him(ln, own):
            kept.append(ln)
            continue
        listed = without_items(ln, own)
        if listed:                            # a comma list keeps every item but the ones naming him
            kept.append(listed[0])
            items += listed[1]
            continue
        dropped += 1
        label = _plain(ln.split(":", 1)[0]).lower() if ":" in ln else ""
        if label in _BY_LABEL and not ln.strip().startswith(("- ", "* ", "• ")):
            kept.append(f"{label}:")          # the label stays, so the items under it still have their list
    lines = kept
    refuse_forbidden("\n".join(lines))
    m = _HEAD.match(_plain(lines[0])) if lines else None
    if not m:
        raise ValueError(f"a card begins with the line {HEAD!r}: write it first, then the card's lines")
    if int(m[1]) != FORM:
        raise ValueError(f"this is a card of form {m[1]}; this game reads form {FORM}. Print the card again from a "
                         "game of this version, or give the hero in your own words")
    card, at = {}, None
    for raw in lines[1:]:
        line = raw.strip()
        if len(line) > LINE_MOST:
            raise ValueError(f"a card's line is one line, at most {LINE_MOST} characters: {line[:60]!r}...")
        if line.startswith(("- ", "* ", "• ")) or line in ("-", "*"):
            item = _plain(line[1:])
            if at is None or _BY_LABEL[at][1] not in ("items", "pairs"):
                raise ValueError(f"the card's line {line!r} is an item with no list above it")
            if item and item.lower() not in ("none", "nothing"):
                card.setdefault(_BY_LABEL[at][0], []).append(item)
            continue
        label, sep, value = line.partition(":")
        label, value = _plain(label).lower(), _plain(value)
        if not sep or label not in _BY_LABEL:
            raise ValueError(f"the card's line {line!r} is not one a card holds; its labels are "
                             + ", ".join(lb for lb, _, _ in LABELS))
        key, kind = _BY_LABEL[label]
        at = label
        if key in card:
            raise ValueError(f"the card gives {label.capitalize()} twice")
        if kind in ("items", "pairs"):
            card[key] = [] if value.lower() in ("", "-", "none", "nothing") else [value]
            continue
        if value.lower() in ("", "-", "none", "nothing"):
            continue
        card[key] = _split(value) if kind == "list" else value
    out = _fields(card)
    safe_name(out.get("name"), "The card's name")
    safe_name(out.get("where"), "The card's Where")
    for key, what in (("companions", "A companion's name"), ("holds", "The name of a thing the hero holds")):
        for x in out.get(key) or []:
            safe_name(x["name"], what)
    if dropped:
        out["_dropped"] = dropped
    if items:
        out["_dropped_items"] = items
    return out


def _pair(item: str, what: str) -> dict:
    name, sep, line = item.partition(":")
    if not _plain(name):
        raise ValueError(f"each of the card's {what} is `name: one line`, not {item!r}")
    return {"name": _plain(name), "line": _plain(line) if sep else ""}


def _fields(card: dict) -> dict:
    out = {k: v for k, v in card.items() if k in ("name", "people", "class", "subclass", "where", "coin")}
    if "level" in card:
        out["level"] = _whole(card["level"], "level")
    if "xp" in card:
        out["xp"] = _whole(card["xp"], "experience")
    if "scores" in card:
        found = {}
        for name, n in _SCORE.findall(card["scores"]):
            key = name.lower()[:3]
            if key in found:
                raise ValueError(f"the card gives {heromath.ABILITY_NAMES[key]} twice in its scores")
            found[key] = int(n)
        if not found:
            raise ValueError(f"the card's scores cannot be read: {card['scores']!r}. Write them as Strength 16, "
                             "Dexterity 14, and so on")
        out["scores"] = found
    if "hp" in card:
        m = re.fullmatch(r"(\d+)(?:\s*(?:of|/)\s*(\d+))?", card["hp"].replace(",", ""))
        if not m:
            raise ValueError(f"the card's hit points cannot be read: {card['hp']!r}. Write them as 52 of 64, or 64")
        now, most = int(m[1]), int(m[2]) if m[2] else int(m[1])
        out["hp"], out["hp max"] = now, most
    for key in ("worn", "weapons", "carried", "spells"):
        if card.get(key):
            out[key] = card[key]
    for key in ("look", "known", "rulings"):
        if card.get(key):
            out[key] = card[key]
            if key in MOST and len(card[key]) > MOST[key]:
                raise ValueError(f"a card's {dict((k, lb) for lb, k, _ in LABELS)[key]} is at most {MOST[key]} lines")
    for key in ("magic", "holds", "companions"):
        if card.get(key):
            out[key] = [_pair(x, dict((k, lb) for lb, k, _ in LABELS)[key]) for x in card[key]]
    if card.get("limits"):
        out["limits"] = [{"tag": p["name"].lower(), "words": p["line"]} for p in
                         (_pair(x, "limits") for x in card["limits"])]
    return out


def _score_text(scores: dict) -> str:
    return ", ".join(f"{heromath.ABILITY_NAMES[k]} {scores[k]}" for k in heromath.ABILITIES if k in scores)


def render(card: dict) -> str:
    """A card's fields as its text: the head, then each label the card has, in LABELS order."""
    lines = [HEAD]
    for label, key, kind in LABELS:
        v = card.get(key)
        if v in (None, "", [], {}):
            continue
        if key == "scores":
            v = _score_text(v)
        elif key == "hp":
            v = f"{card['hp']} of {card.get('hp max', card['hp'])}"
        elif key == "xp":
            v = f"{v:,}"
        if kind == "one":
            lines.append(f"{label}: {v}")
        elif kind == "list":
            lines.append(f"{label}: {', '.join(v)}")
        elif kind == "items":
            lines += [f"{label}:"] + [f"- {x}" for x in v]
        else:
            items = ([f"{x['tag']}: {x['words']}" for x in v] if key == "limits"
                     else [f"{x['name']}: {x['line']}" if x.get("line") else x["name"] for x in v])
            lines += [f"{label}:"] + [f"- {x}" for x in items]
    text = "\n".join(lines)
    refuse_forbidden(text)
    return text


def missing(card: dict) -> list:
    """What a hero needs that the card lacks, each in plain words; a class the rules do not hold counts."""
    out = []
    for key in NEEDED:
        if key == "class" and card.get("class") and heromath.find_class(card["class"]) is None:
            out.append(f"a class the open rules hold ({', '.join(heromath.class_names())}): "
                       f"{card['class']} is not one; ask which is closest")
        elif key == "scores" and card.get("scores") and len(card["scores"]) < 6:
            gone = [heromath.ABILITY_NAMES[k] for k in heromath.ABILITIES if k not in card["scores"]]
            out.append("the ability scores it lacks: " + ", ".join(gone))
        elif not card.get(key):
            out.append(NEED_WORDS[key])
    if card.get("level") is not None and card["level"] < 1:
        out.append("a level of 1 or more")
    for k, n in (card.get("scores") or {}).items():
        if not 1 <= n <= 30:
            out.append(f"a {heromath.ABILITY_NAMES[k]} score from 1 to 30, not {n}")
    return out


# ---------------------------------------------------------------- a hero arrives

# A ruling that would change one of the rules the game never bends (SKILL.md) is not kept; each kind with its
# words for the player.
REFUSED = (
    # Who rolls, and only that: one's own dice, the player rolling and saying the result, a roll or result chosen,
    # no roll at all. A move written in the first person ("I roll a d6 extra damage when I charge") is not one.
    (re.compile(r"\b(own dice|roll(?:s)? (?:my|his|her|their) own|player rolls?\b[^.]*\b(?:says?|tells?|reports?|"
                r"calls?|announces?)\b|no (?:dice|rolls?)\b|never rolls?\b|choose(?:s)? (?:the |my |their )?"
                r"(?:rolls?|results?|dice|die)\b|automatically (?:succeed|pass|hit)s?\b"
                r"|always (?:succeeds?|passes|hits)\b)", re.I),
     "the game rolls every die, and a roll is never chosen or skipped"),
    (re.compile(r"\b(?:show|tell|see|know)s?\b[^.]*\b(?:foe|enemy|enemies|monster)s?'?\b[^.]*\b(?:hit points|numbers|"
                r"rolls|stats|armou?r)\b|\b(?:foe|enemy|enemies|monster)s?'? (?:hit points|numbers|rolls|stats) "
                r"(?:are )?(?:shown|told)", re.I),
     "a foe's numbers and rolls stay behind the screen"),
    (re.compile(r"\b(?:don't|do not|never|no need to|skip)\s+sav(?:e|ing)\b(?! throws?)", re.I),
     "the game saves itself, every time"),
)
# A ruling that touches something a script counts: kept as the player wrote it, and the count is the rules'.
COUNTED = (
    ("attacks", re.compile(r"\b(?:attacks?|strikes?|swings?|hits?)\b[^.]*\b(?:twice|three times|four times|\d+ times)\b"
                           r"|\b(?:two|three|four|five|\d+) (?:attacks|strikes|swings)\b|\bextra attacks?\b", re.I)),
    ("the to-hit numbers", re.compile(r"\+\s?\d+\s*(?:to hit|to attack|on attacks?|attack bonus)", re.I)),
    ("armour", re.compile(r"\+\s?\d+\s*(?:to )?(?:armou?r|ac\b|armou?r class)|\barmou?r class\b|\bac\b", re.I)),
    ("damage", re.compile(r"\b(?:extra|additional|bonus|more|double|triple)\b[^.]*\bdamage\b|\+\s?\d+\s*(?:to )?damage",
                          re.I)),
    ("hit points", re.compile(r"\bhit points?\b|\bhp\b", re.I)),
    ("spell slots", re.compile(r"\bspell slots?\b|\bslots?\b", re.I)),
    ("experience and levels", re.compile(r"\bexperience\b|\bxp\b|\blevels?\b", re.I)),
    ("free attacks and reactions", re.compile(r"\breactions?\b|\bfree attacks?\b|\bopportunity attacks?\b", re.I)),
    ("dying", re.compile(r"\b(?:cannot|can't|never|won't) (?:die|be killed)\b|\bdeath saves?\b|\bimmortal\b", re.I)),
)


def _quote(text: str) -> str:
    return f"\u201c{_plain(text)}\u201d"


def _by_rules(kind: str, attacks: int, level: int) -> str:
    if kind == "attacks":
        return f"{attacks} attack{'s' if attacks > 1 else ''} with each Attack action at level {level}"
    if kind == "dying":
        return "How dangerous, which you choose, says whether a fight can kill"
    return "as the rules give them"


def rulings(given: list, attacks: int, level: int) -> tuple:
    """The card's rulings: (kept, lines). Each kept as the player wrote it, unless it would change a rule the game
    never bends; one that touches a number a script counts is kept with a line saying the count is the rules'."""
    kept, lines = [], []
    for r in given or []:
        r = _plain(r)
        why = next((w for rx, w in REFUSED if rx.search(r)), None)
        if why:
            lines.append(f"Not kept: your ruling {_quote(r)}, because {why}.")
            continue
        kept.append(r)
        for kind, rx in COUNTED:
            if rx.search(r):
                lines.append(f"Your ruling {_quote(r)} is in the book; for {kind} the game counts by the rules: "
                             f"{_by_rules(kind, attacks, level)}.")
                break
    return kept, lines


def _coin(text):
    """Gold pieces, and any other coin as things carried: `120 gold, 35 silver` is (120, ["35 silver"])."""
    gold, other = 0, []
    for part in _split(text or "", numbers=True):
        m = _COIN.match(part)
        if not m:
            other.append(part)
            continue
        n, kind = int(m[1].replace(",", "")), (m[2] or "gold").lower()
        kind = _SHORT_COIN.get(kind, kind)
        if kind == "gold":
            gold += n
        else:
            other.append(f"{n} {kind}")
    return gold, other


def _band(level: int) -> tuple:
    import xp
    lo = next(r["xp"] for r in xp._x()["levels"] if r["level"] == level)
    nxt = xp.next_level_xp(level)
    return lo, (nxt - 1 if nxt else None)


def _capped(name: str, got: int, lines: list) -> int:
    top = heromath.TOP_BONUS
    if got > top:
        lines.append(f"{name}'s +{got} is more than the open rules' highest, +{top}, so it counts as +{top}.")
    return min(got, top)


def _magic(items: list, worn: list) -> tuple:
    """What the magic things add that a script counts, from the rules alone: (an armour bonus, lines, the things the
    rules do not hold). A +N weapon, armour or shield named as such (`Longsword +1`) is carried as that thing, its
    bonus in its name (heromath.attack, heromath.armour_class), at most +3. An open-rules item that is none of those
    adds the number its own text gives (heromath.item_armour), once, however often it is listed; the number in the
    card's line is never read. A thing the rules lack counts nothing."""
    ac, lines, unknown, seen = 0, [], [], set()
    for x in items:
        name = x["name"]
        if not heromath.is_magic_item(name):
            unknown.append(x)
            continue
        if heromath.has_kinds(name) and not heromath.item_armour(name, worn, x.get("line") or ""):
            unknown.append({**x, "kinds": True})       # many kinds, and none named that the game counts
            continue
        w, a, b = heromath.find_weapon(name), heromath.find_armour(name), heromath.bonus_in(name)
        if b and (w or a):
            b = _capped(name, b, lines)
            lines.append(f"{name}'s +{b} is counted in its " + ("armour." if a else "to-hit and damage."))
            continue
        key = _plain(name).lower()
        n = heromath.item_armour(name, worn, x.get("line") or "")
        if n and key not in seen:
            seen.add(key)
            ac += n
            lines.append(f"{name}'s +{n} to armour is counted in your armour, as the open rules give it.")
    return ac, lines, unknown


def _with_magic(plain: list, items: list, find) -> list:
    """The things worn or wielded, each +N magic one of `items` in place of a plain one of the same kind."""
    out = list(plain)
    for x in items:
        thing = find(x["name"])
        if thing is None or not heromath.bonus_in(x["name"]) or x["name"] in out:
            continue
        same = next((p for p in out if find(p) is thing and not heromath.bonus_in(p)), None)
        if same is not None:
            out[out.index(same)] = x["name"]
        else:
            out.append(x["name"])
    return out


def arrive(card: dict) -> dict:
    """A card held to this game. Gives `card` (as it arrives), `changes` (one plain line each), `missing` (what a
    hero needs and the card lacks: nothing is made until it is given) and, when nothing is missing, `hero` (the
    object `new-book` takes) and `book` (the rulings, rows, the words for its first situation and where it stands, which the new book holds besides)."""
    card = {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v) for k, v in card.items()}
    changes = [LEFT_OUT] * card.pop("_dropped", 0) + [LEFT_OUT_ITEM] * card.pop("_dropped_items", 0)
    gone = missing(card)
    if gone:
        return {"card": render(card), "missing": gone, "changes": changes}
    cls = heromath.find_class(card["class"])
    card["class"] = cls["name"]
    level = card["level"]
    if level > TOP_LEVEL:
        changes.append(f"Level {level} is above this game's top level, {TOP_LEVEL}, so your hero arrives at level "
                       f"{TOP_LEVEL}.")
        level = card["level"] = TOP_LEVEL
    lo, hi = _band(level)
    total = card.get("xp")
    if total is None or total < lo or (hi is not None and total > hi):
        said = "No experience was given" if total is None else f"Experience {total:,} is outside level {level}'s range"
        changes.append(f"{said} ({lo:,} to {hi:,}), so it is set to {lo:,}, the start of level {level}."
                       if hi is not None else f"{said}, so it is set to {lo:,}, the start of level {level}.")
        total = lo
    card["xp"] = total
    scores, people, sub = card["scores"], card["people"], card.get("subclass", "")
    most = heromath.hp_most(cls, level, scores["con"], people, sub)
    if card.get("hp max") is None:
        card["hp max"] = card["hp"] = heromath.hp_fixed(cls, level, scores["con"], people, sub)
        changes.append(f"No hit points were given, so they are worked out by the rules: {card['hp max']}.")
    elif card["hp max"] > most:
        changes.append(f"Hit points {card['hp max']} are more than a level {level} {cls['name']} with Constitution "
                       f"{scores['con']} can have, so they are cut to {most}.")
        card["hp max"] = most
    if card["hp"] > card["hp max"]:
        card["hp"] = card["hp max"]
    sp = heromath.find_species(people)
    if sp is None:
        changes.append(f"{people} is not a people the open rules hold, so your hero's speed is 30 feet, the usual.")
    speed = sp["speed"] if sp else 30

    magic = card.get("magic") or []
    worn = _with_magic(card.get("worn") or [], magic, heromath.find_armour)
    wielded = _with_magic(card.get("weapons") or [], magic, heromath.find_weapon)
    carried, weapons = list(card.get("carried") or []), []
    ac_bonus, magic_lines, unknown = _magic(magic, worn)
    said_in_magic = {x["name"] for x in magic}
    for name in worn + wielded:                       # a +N above +3 on a Worn or Weapons line: cut, and said once
        if name not in said_in_magic and (heromath.find_armour(name) or heromath.find_weapon(name)):
            _capped(name, heromath.bonus_in(name), magic_lines)
    att = heromath.attacks(cls, level)
    actions, quick = [], []
    if att > 1:
        actions.append(f"Attack: {att} attacks with each Attack action (Extra Attack)")
    for name in wielded:
        w = heromath.find_weapon(name)
        if w is None:
            changes.append(f"{name} is not a weapon the open rules hold: it is carried, with no attack worked out.")
            carried.append(name)
            continue
        weapons.append(name)
        base = _plain(heromath.BONUS.sub("", name)).lower()
        if base not in (w["name"].lower(), f"{w['name'].lower()}s"):
            changes.append(f"{name} is used as a {w['name']}.")
        a = heromath.attack(w, scores, level, cls, min(heromath.bonus_in(name), heromath.TOP_BONUS))
        actions.append(f"{name}: {a['line'].split(': ', 1)[1]}")
        quick.append({"what": name, "costs": "your action" + (f", {att} attacks" if att > 1 else ""), "does": a["does"]})
    ac = heromath.armour_class(worn, scores, cls, ac_bonus)
    changes.insert(0, f"Armour {ac}, attacks and damage are worked out by this game's rules from the scores, level "
                      "and what is carried, never taken from the card.")
    changes += magic_lines

    gold, coins = _coin(card.get("coin"))
    kept, rule_lines = rulings(card.get("rulings"), att, level)
    extra_rulings = []
    for x in unknown:
        extra_rulings.append(f"{x['name']}: {x['line']}" if x.get("line") else x["name"])
        said = (f"{x['name']} is carried, and what it does is kept as a ruling: the open rules hold several such "
                "things, and the card names none the game counts." if x.get("kinds") else
                f"{x['name']} is not a magic item of the open rules: it is carried, and what it does is kept as a "
                "ruling.")
        kind = next((k for k, rx in COUNTED if rx.search(x.get("line") or "")), None)
        if kind:
            said += f" For {kind} the game counts by the rules: {_by_rules(kind, att, level)}."
        changes.append(said)
    changes += rule_lines
    card["rulings"] = kept + [r for r in extra_rulings if r not in kept]

    import places
    names, knows = [], []
    for c in card.get("companions") or []:
        names.append([c["name"], COMPANION_TAG, "-", "-"])
        knows.append([c["name"], c.get("line") or "-", "-", "Came with the hero from another game"])
    if card.get("companions"):
        who = ", ".join(c["name"] for c in card["companions"])
        changes.append(f"{who} {'come' if len(card['companions']) > 1 else 'comes'} as someone your hero knows, "
                       "not as a companion in fights; make them a companion in play if you like.")
    for h in card.get("holds") or []:
        names.append([h["name"], HOLD_TAG, "-", "-"])
        knows.append([h["name"], h.get("line") or "-", "-", "Held by the hero: story, not the sheet"])
    holds_line = None
    if card.get("holds"):
        holds_line = ", ".join(h["name"] for h in card["holds"]) + " (People and places)"
        changes.append(f"{', '.join(h['name'] for h in card['holds'])}: the game keeps these as story, in People and "
                       "places, with nothing on the sheet.")
    where = places.find(card["where"])
    if where is None:
        names.append([card["where"], PLACE_TAG, "-", "-"])
        knows.append([card["where"], "Where the hero stood when they came into this game", "-", "-"])
        changes.append(f"{card['where']} is not on this game's map: it is written in People and places, and the "
                       "game opens there.")
    else:
        card["where"] = where["name"]
    seen = [n[0].lower() for n in names]
    twice = next((n[0] for n in names if seen.count(n[0].lower()) > 1), None)
    if twice:
        raise ValueError(f"the card names {twice} twice (in companions, holds and where): give each once")

    import limits
    lim = card.get("limits") or []
    for x in lim:
        if x["tag"] not in limits.TAGS:
            changes.append(f"The limit {_quote(x['words'] or x['tag'])} is kept in your own words.")
            x["words"] = _plain(f"{x['tag']} {x['words']}") if x["tag"] not in limits.TAGS else x["words"]
            x["tag"] = limits.OTHER
    limits.sheet_lines(lim or None)

    hero = {"name": _plain(card["name"]), "level": level, "xp": total, "species": people, "class": cls["name"]}
    if sub:
        hero["subclass"] = sub
    hero.update({k: scores[k] for k in heromath.ABILITIES})
    hero.update({"prof": heromath.prof(level), "hp": card["hp"], "hp max": card["hp max"], "ac": ac, "speed": speed,
                 "attacks": att, "gold": gold, "gear": worn + weapons + carried + coins})
    if card.get("magic"):
        hero["magic"] = "; ".join(f"{x['name']}: {x['line']}" if x.get("line") else x["name"] for x in card["magic"])
    if card.get("spells"):
        hero["spells"] = card["spells"]
    hero.update(heromath.slots(cls, level))
    hero["actions"] = actions
    hero["features"] = heromath.features(cls, level) + ([f"{sub}: its features to level {level}"] if sub else [])
    if sub and heromath._key(sub) != heromath._key(cls.get("subclass") or ""):
        changes.append(f"{sub} is not a subclass in this game's rules, so your hero keeps it by name on the sheet, and "
                       "nothing of it counts in armour, attacks, hit points or spell slots.")
    if card.get("look"):
        hero["look"] = "; ".join(card["look"])
    if card.get("known"):
        hero["known for"] = "; ".join(card["known"])
    if quick:
        hero["quick"] = quick
    if lim:
        hero["limits"] = lim
    out_card = {**card, "level": level, "xp": total}
    return {"card": render(out_card), "changes": changes, "missing": [], "hero": hero,
            "book": {"card": True, "rulings": card["rulings"], "names": names, "knows": knows, "holds": holds_line,
                     "place": card["where"]}}


def read_command(text: str) -> dict:
    """`hugh.py hero-card --read`: a card checked and held to this game, to show the player before the book is made."""
    out = arrive(parse(text))
    shown = {"card": out["card"], "changes": out["changes"]}
    if out["missing"]:
        shown["missing"] = out["missing"]
    return printed(shown)


# ---------------------------------------------------------------- the card for the book in play

def _gear_split(gear: list) -> tuple:
    worn, weapons, carried, coins = [], [], [], []
    for g in gear:
        if _COIN.match(g) and not re.fullmatch(r"\s*[\d,]+\s*", g):
            coins.append(g)
        elif heromath.find_armour(g):
            worn.append(g)
        elif heromath.find_weapon(g):
            weapons.append(g)
        else:
            carried.append(g)
    return worn, weapons, carried, coins


def _list_cell(v) -> list:
    if isinstance(v, list):
        return [_plain(x) for x in v if _plain(x)]
    return _split(str(v or ""))


def _semi(v) -> list:
    return [x for x in (_plain(x) for x in str(v or "").split(";")) if x and x != "-"]


def _rulings_in(blocks) -> list:
    """Every ruling line on How you like to play: the text under each topic heading after "Rulings"."""
    out, on, topic = [], False, None
    for b in blocks:
        if b[0] == "heading":
            if b[1] == "Rulings":
                on, topic = True, None
            elif on:
                topic = b[1]
        elif on and topic and b[0] == "text":
            out.append(_plain(b[1]))
    return out


def from_book(text: str, about: dict = None) -> dict:
    """`hugh.py hero-card`: the card for the hero of the book in play, from a read of Start here, Your hero and
    companions, People and places and How you like to play pasted whole. `about` may give `look` (two lines),
    `known` (up to three) and `where`, and `companions`, a line for each by name. A ruling no card may hold is
    left out, and so is any line naming the one character met only in the story: `left_out` holds LEFT_OUT once for
    each, and never says why."""
    import book
    import limits
    about = about or {}
    if not isinstance(about, dict) or set(about) - {"look", "known", "where", "companions"}:
        raise ValueError('--about is an object: {"look": [two facts], "known": [up to three lines], "where": "...", '
                         '"companions": {"<name>": "one line"}}')
    party = book.party(text)
    if not party:
        raise ValueError("paste a read of Your hero and companions, with Start here, People and places and How you "
                         "like to play, whole")
    sheet, blocks = party["sheet"], book._blocks(text)
    resume = book._resume_from(blocks, text) or {}
    card = {"name": party["hero"]}
    for key, field in (("people", "species"), ("subclass", "subclass")):
        if _plain(sheet.get(field, "")):
            card[key] = _plain(sheet[field])
    if _plain(sheet.get("class", "")):
        card["class"] = re.sub(r"\s+\d+$", "", _plain(sheet["class"]))
    for key in ("level", "xp"):
        if isinstance(sheet.get(key), int):
            card[key] = sheet[key]
    scores = {k: sheet[k] for k in heromath.ABILITIES if isinstance(sheet.get(k), int)}
    if scores:
        card["scores"] = scores
    if isinstance(sheet.get("hp"), int):
        card["hp"] = sheet["hp"]
        card["hp max"] = sheet["hp max"] if isinstance(sheet.get("hp max"), int) else sheet["hp"]
    worn, weapons, carried, coins = _gear_split(_list_cell(sheet.get("gear")))
    for key, v in (("worn", worn), ("weapons", weapons), ("carried", carried)):
        if v:
            card[key] = v
    gold = sheet.get("gold")
    coin = ([f"{gold} gold"] if isinstance(gold, int) and gold else
            [_plain(gold)] if isinstance(gold, str) and _plain(gold) else []) + coins
    if coin:
        card["coin"] = ", ".join(coin)
    magic = _semi(sheet.get("magic")) or _list_cell(sheet.get("attuned"))
    if magic:
        card["magic"] = [_pair(m, "magic things") for m in magic]
    if _list_cell(sheet.get("spells")):
        card["spells"] = _list_cell(sheet.get("spells"))
    look = about.get("look") or _semi(sheet.get("look"))
    known = about.get("known") or _semi(sheet.get("known for"))
    if look:
        card["look"] = [_plain(x) for x in look]
    if known:
        card["known"] = [_plain(x) for x in known]
    where = about.get("where") or resume.get("place")
    if where:
        card["where"] = _plain(where)
    names = book.names_table(text, resume.get("names"))
    knows = next(([r for _, r in b[2]] for b in blocks if b[0] == "table" and b[1][:2] == ["Name", book.KNOWS_COL]), [])
    line_of = {_plain(r[0]).lower(): _plain(r[1]) for r in knows if len(r) > 1 and _plain(r[1]) not in ("", "-")}
    tag_of = {_plain(r[0]).lower(): _plain(r[1]) for r in (names or {}).get("rows", [])
              if len(r) > 1 and _plain(r[1]) not in ("", "-")}
    given = about.get("companions") or {}
    # The party's companions, then the people a card brought in as companions from before (COMPANION_TAG).
    before = [_plain(r[0]) for r in (names or {}).get("rows", []) if len(r) > 1 and _plain(r[1]).lower() == COMPANION_TAG]
    who = party["companions"] + [c for c in before if c.lower() not in {x.lower() for x in party["companions"]}]
    if who:
        card["companions"] = [{"name": c, "line": _plain(given.get(c) or line_of.get(c.lower())
                                                         or tag_of.get(c.lower()) or "a companion")} for c in who]
    holds = [r for r in (names or {}).get("rows", []) if len(r) > 1 and _plain(r[1]).lower() == HOLD_TAG]
    if holds:
        card["holds"] = [{"name": _plain(r[0]), "line": line_of.get(_plain(r[0]).lower(), "")} for r in holds]
    lim = [m.groupdict() for m in (limits.LINE.match(_plain(b[1])) for b in blocks if b[0] == "text") if m]
    if lim:
        card["limits"] = [{"tag": x["tag"], "words": x["words"]} for x in lim]
    every = _rulings_in(blocks)
    rulings = [r for r in every if not forbidden(r)]
    left_out = [LEFT_OUT] * (len(every) - len(rulings))
    if rulings:
        card["rulings"] = rulings
    own = card["name"]
    for key in [k for k in card if k != "name"]:
        v = card[key]
        if isinstance(v, str) and _names_him(v, own):
            del card[key]
            left_out.append(LEFT_OUT)
        elif isinstance(v, list):
            keep = [x for x in v if not _names_him(x if isinstance(x, str) else " ".join(map(str, x.values())), own)]
            left_out += [LEFT_OUT] * (len(v) - len(keep))
            if keep:
                card[key] = keep
            else:
                del card[key]
    for key in ("look", "known"):
        if len(card.get(key) or []) > MOST[key]:
            raise ValueError(f"--about's {key} is at most {MOST[key]} lines")
    out = {"card": render(card)}
    if left_out:
        out["left_out"] = left_out
    return out
