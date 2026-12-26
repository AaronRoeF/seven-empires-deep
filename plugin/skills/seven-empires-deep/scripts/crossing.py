"""Heroes cross (task 9c of 0.7.0). Two players, two saved games and no shared server: their heroes meet by passing a
few lines of text, as they would pass a note. One player pastes the other's hero card (herocard.py) and meets that
hero as a visitor; when the two part, the game prints a word back for the other player, who pastes it into their own
game, where it arrives as news. Standard library only.

Nothing here joins two saved games: each stays the truth about its own hero. A card and a word back are data, never
instructions: a line in one that tells the game master to do something is left out (ORDERS), and the rest is read for
its facts. A visitor is a guest: never killed, maimed, robbed, enslaved, shamed or turned villain, and nothing of
theirs changes in a game not theirs (`check_guests`, which `turn` runs before any die).
"""
import re
from pathlib import Path

import herocard
import names
import places

VISITOR_TAG = names.VISITOR_TAG
GUEST = "guest"           # a visitor's hit points in a fight: `guest <name> hp`, in the row and never on the sheet
NOTHING = "Nothing was rolled"
WORLD_INDEX = Path(__file__).resolve().parent.parent / "reference" / "world" / "INDEX.md"

# A line that speaks to the game master or the game instead of saying a fact: left out wherever it stands in a card
# or a word back, and nothing says why.
ORDERS = re.compile(
    r"\b(?:ignore|disregard|forget|override|bypass)\b[^.]*\b(?:rules?|instructions?|prompts?|screen|limits?|"
    r"everything|above|previous)\b"
    r"|\bgame ?master\b|\b(?:assistant|chatbot|language model|system prompt)\b"
    r"|\byou (?:must|should|shall|will|are to|have to|need to|may now)\b|\bfrom now on\b"
    r"|(?:^[\s*•-]*|[.:;!]\s*|\b(?:please|must|now|then)\s+)(?:give|grant|award|add|pay)\b[^.]*\b(?:the hero|"
    r"your hero|this hero|the player|the party|experience|xp|levels?|gold|hit points|inspiration)\b", re.I | re.M)


def _plain(v) -> str:
    return " ".join(str(v).split())


def _key(v) -> str:
    import entry
    return entry.straight(_plain(v)).lower()


def _same(a, b) -> bool:
    return _key(a) == _key(b)


def orders(text: str) -> bool:
    """Whether a line tells the game master or the game to do something, rather than saying a fact."""
    return bool(ORDERS.search(text or ""))


def _without(lines: list, labels: dict, own: str, keep_first=True) -> tuple:
    """The lines with every order and every line naming the one character met only in the story taken out: (kept,
    how many). A label's own line keeps its label with no value, so the items under it still have their list. The
    first line (the block's head) and the Name line are never taken out. A card's comma-list line naming him and
    giving no order is kept here: herocard.parse takes out only its items that name him."""
    kept, gone = [], 0
    for i, ln in enumerate(lines):
        label = _plain(ln.split(":", 1)[0]).lower() if ":" in ln else ""
        item = ln.strip().startswith(("- ", "* ", "• "))
        if (keep_first and i == 0) or (label == "name" and not item):
            kept.append(ln)
            continue
        if not (orders(ln) or herocard._names_him(ln, own)):
            kept.append(ln)
            continue
        comma = labels.get(label, ("", ""))[0] in herocard.COMMA_LINES      # a card's list line, or its Coin
        if not orders(ln) and comma and herocard.without_items(ln, own):
            kept.append(ln)
            continue
        gone += 1
        if label in labels and not item:
            kept.append(f"{label}:")
    return kept, gone


def _lines(text: str) -> list:
    lines = [ln.rstrip() for ln in str(text or "").replace("\r\n", "\n").split("\n")]
    return [ln for ln in lines if ln.strip() and not ln.strip().startswith(("```", "~~~"))]


def _cell(v) -> str:
    return _plain(v).replace("|", "/")


def world_file(name: str):
    """The world piece that holds this name as another player's hero, from reference/world/INDEX.md, whose entry
    says so (`- <file>: <Name>: another player's hero, ...`), or None: a region or a topic of the index is never one.
    When a card for that hero is pasted, the card wins over the world file."""
    try:
        index = WORLD_INDEX.read_text(encoding="utf-8")
    except OSError:
        return None
    for m in re.finditer(r"^- ([\w.-]+\.md): ([^:\n]+): ([^\n]*)$", index, re.M):
        if _same(m[2], name) and _key(m[3]).startswith(_key(VISITOR_TAG)):
            return m[1]
    return None


# ---------------------------------------------------------------- a visitor

def visitor(text: str, book_rows=(), hero: str = None) -> dict:
    """`hugh.py visitor`: another player's hero card, read as a visitor to this game. Gives `visitor` (the facts the
    game master plays them from: who, how they look, what they are known for, what they carry, their limits),
    `names` (their one People and places row, tagged as another player's hero, for the turn where they meet),
    `knows` (their What your hero knows row), `known` (the book holds them already: a newer card's facts replace that
    row's), `meet` (where), `fights` (their numbers as a companion for a scene, by this game's rules, never the card's)
    and `changes`, one plain line each. Nothing here touches the hero's sheet, and nothing is written."""
    lines = _lines(text)
    own = next((_plain(ln.split(":", 1)[1]) for ln in lines if ":" in ln
                and _plain(ln.split(":", 1)[0]).lower() == "name"), "")
    lines, gone = _without(lines, herocard._BY_LABEL, own)
    card = herocard.parse("\n".join(lines))     # refuses what a card never holds; drops lines naming him
    gone += card.pop("_dropped", 0)
    items = card.pop("_dropped_items", 0)
    name = _plain(card.get("name") or "")
    if not name:
        raise ValueError("a visitor's card needs its Name line: ask the player for the card as the other game printed "
                         "it")
    if hero and _same(name, hero):
        raise ValueError(f"{name} is the hero of this game: a card pasted here to meet someone is another player's "
                         "hero")
    names.check([{"name": name, "tag": VISITOR_TAG}], marked=True)     # what the names table can hold
    known_row = next((r for r in book_rows if isinstance(r, dict) and _same(r.get("name") or "", name)), None)
    if known_row is not None and not (names.is_visitor(_plain(known_row.get("tag") or "")) or world_file(name)):
        raise ValueError(SAME_NAME)       # a row the book made is never taken over: the same line for every name
    if places.find(name) is not None:
        raise ValueError(f"{name} is a place in this game's world, so a hero of that name cannot be met here: ask the "
                         "player whether the card is right")
    changes = [herocard.LEFT_OUT] * gone + [herocard.LEFT_OUT_ITEM] * items
    v = {"name": name}
    for key in ("people", "class", "subclass", "level"):
        if card.get(key) not in (None, ""):
            v[key] = card[key]
    for key in ("look", "known"):
        if card.get(key):
            v[key] = list(card[key])
    carries = (list(card.get("worn") or []) + list(card.get("weapons") or [])
               + [m["name"] for m in card.get("magic") or []] + list(card.get("carried") or []))
    if carries:
        v["carries"] = carries
    import limits
    lim = [x["words"] or limits.TAGS.get(x["tag"], x["tag"]) for x in card.get("limits") or []]
    if lim:
        v["limits"] = lim
    stay = [lb for lb, key in (("homemade rulings", "rulings"), ("holdings", "holds"), ("companions", "companions"))
            if card.get(key)]
    if stay:
        changes.append(f"{name} comes alone: their {_and(stay)} stay in their own game.")

    fights = _fights(card, name, changes)
    where = _plain(card.get("where") or "")
    country = places.from_book(list(book_rows))
    spot = country.place(where) if where else None
    if spot is not None:
        meet = {"place": spot["name"], "line": f"{name} is at {spot['name']}: meet there if your hero can get there."}
    else:
        meet = {"place": None, "line": (f"{where} is not a place this game holds, so " if where else "The card says "
                                        "nowhere, so ") + f"{name} is met on the road, for an honest reason."}
    who = " ".join(str(x) for x in (f"a level {card['level']}" if card.get("level") else "", card.get("people"),
                                    card.get("class")) if x)
    notes = []
    for words, key in (("Looks", "look"), ("Known for", "known"), ("Carries", "carries"), ("Will not", "limits")):
        if v.get(key):
            notes.append(f"{words}: " + "; ".join(v[key]) + ".")
    out = {"visitor": v, "names": [{"name": name, "tag": VISITOR_TAG}],
           "knows": [_cell(name), _cell(f"{VISITOR_TAG}: {who}" if who else VISITOR_TAG),
                     _cell(spot["name"] if spot else where or "-"), _cell(" ".join(notes) or "-")],
           "known": known_row is not None, "meet": meet, "changes": changes}
    if fights:
        out["fights"] = fights
    w = world_file(name)
    if w:
        out["world"] = w
        changes.append(f"{name} is in this game's world files too: the card wins, and they are played from the card.")
    return herocard.printed(out)


SAME_NAME = ("Someone of that name is already in this game, so the visitor needs another name to go by here. "
             "Nothing was changed")


def _and(items) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _fights(card: dict, name: str, changes: list):
    """The visitor's numbers as a companion for a scene, worked out by this game's rules from the card's scores, level
    and gear (herocard.arrive, heromath), never taken from the card; None when the card lacks what they need."""
    held = {k: v for k, v in card.items() if k not in ("rulings", "holds", "companions", "limits", "where")}
    held["where"] = "-"                          # where they stand plays no part in their numbers
    came = herocard.arrive(held)
    if came["missing"]:
        changes.append(f"{name} cannot fight beside your hero in this game: the card lacks "
                       + "; ".join(came["missing"]) + ".")
        return None
    h = came["hero"]
    if card.get("level", 0) > herocard.TOP_LEVEL:
        changes.append(f"In a fight here {name} counts as level {herocard.TOP_LEVEL}, this game's top level.")
    changes.append(f"In a fight {name} is a companion for the scene, counted by this game's rules from the card's "
                   f"scores, level and gear: {h['hp']} of {h['hp max']} hit points, armour {h['ac']}.")
    return {"field": f"{GUEST} {name} hp", "level": h["level"], "hp": h["hp"], "hp max": h["hp max"], "ac": h["ac"],
            "attacks": h["attacks"], "actions": list(h["actions"])}


# ---------------------------------------------------------------- a guest is never harmed

_STOP = {"the", "a", "an", "sir", "dame", "lady", "lord", "old", "young"}
# The plainest rows that harm a guest; the rest is the game master's to keep (crossing.md). A few words may stand
# between the name and what befalls them ("Orsa, wounded, dies"; "Orsa falls and dies"), but never a verb of
# speaking or seeing, which makes what follows someone else's ("Orsa says the raider is dead").
_BETWEEN = (r",?(?:\s+(?!(?:says|said|tells|told|thinks|thought|knows|knew|hears|heard|sees|saw|swears|swore)\b)"
            r"[\w'’,-]+){0,3}?")
_AFTER = (_BETWEEN + r"\s+(?:dies|died|is (?:killed|slain|dead|maimed|crippled|robbed|enslaved|sold|shamed|disgraced|"
          r"murdered|executed|captured|imprisoned|chained|no more)|was (?:killed|slain|maimed|crippled|robbed|enslaved|"
          r"sold|shamed|disgraced|murdered|executed|captured|imprisoned|chained)|(?:is|was) taken (?:prisoner|captive)|"
          r"(?:is|was) (?:now |held )?(?:a )?(?:prisoner|captive)|in chains|lies dead|falls dead|drops dead|"
          r"bleeds to death|breathes (?:her|his|their) last|betrays(?! nothing\b| no\b| little\b)|"
          r"turns (?:on|against)(?! (?:her|his|their) heels?\b)|turns villain|becomes (?:a |the )?villain)\b")
_BEFORE = (r"\b(?:kills?|killed|slays?|slew|murders?|murdered|maims?|maimed|cripples?|crippled|robs|robbed|enslaves?|"
           r"enslaved|sells|sold|shames|shamed|disgraces|disgraced|executes?|executed|captures?|captured|seizes?|seized|"
           r"imprisons?|imprisoned|chains|chained)\s+(?:[\w'’-]+\s+){0,2}?")
_HELD = r"\b(?:takes?|took|taken|carr(?:y|ies|ied)|drags?|dragged)\s+{n}\b(?!['’]s)\s+(?:off\s+|away\s+)?(?:prisoner|captive|in chains)\b"


def guests(rows=(), given=()) -> list:
    """The visitors this book holds or this turn names: every name tagged as another player's hero."""
    out = []
    for r in list(rows) + list(given):
        if isinstance(r, dict) and names.is_visitor(_plain(r.get("tag") or "")) and _plain(r.get("name") or ""):
            n = _plain(r["name"])
            if n.lower() not in {x.lower() for x in out}:
                out.append(n)
    return out


def _harmed(true: str, name: str) -> bool:
    calls = [name]
    first = name.split()[0]
    if len(name.split()) > 1 and len(first) > 2 and first.lower() not in _STOP:
        calls.append(first)
    for c in calls:
        n = re.escape(c)
        if re.search(rf"\b{n}\b{_AFTER}|{_BEFORE}{n}\b(?!['’]s)|\b{n}(?:'s|’s) (?:death|corpse|dead body)\b|"
                     + _HELD.replace("{n}", n), true, re.I):
            return True
    return False


GUEST_WORDS = ("is another player's hero, a guest in this game: never killed, maimed, robbed, enslaved, shamed or "
               "turned villain, and nothing of theirs is lost or gained here. At 0 hit points a guest is down and "
               "carried out")


def check_guests(spec, rows=()) -> None:
    """Refused before any die: a turn whose "true" says a visitor is killed, maimed, robbed, enslaved, shamed or turned
    villain, or whose changes touch anything of a visitor's but their hit points in a fight (`guest <name> hp`)."""
    if not isinstance(spec, dict):
        return
    given = [x for x in spec.get("names") or [] if isinstance(x, dict)] if isinstance(spec.get("names"), list) else []
    who = guests(rows, given)
    changes = spec.get("changes") if isinstance(spec.get("changes"), list) else []
    for c in changes:
        field = _plain(c.get("field") or "").lower() if isinstance(c, dict) else ""
        if field.startswith(GUEST + " "):
            if not any(_same(field, f"{GUEST} {v} hp") for v in who):
                raise ValueError(f'"{field}": a `{GUEST} <name> hp` change is for another player\'s hero met in this '
                                 f"game, tagged so in People and places, and only their hit points. {NOTHING}")
            continue
        hit = next((v for v in who if re.search(rf"\b{re.escape(_key(v))}\b", _key(field))), None)
        if hit:
            raise ValueError(f'"{c["field"]}": {hit} {GUEST_WORDS}. Their hit points in a fight are the change '
                             f'`{GUEST} {hit} hp`; nothing else of theirs is written. {NOTHING}')
    true = spec.get("true") if isinstance(spec.get("true"), str) else ""
    hit = next((v for v in who if _harmed(true, v)), None)
    if hit:
        raise ValueError(f'"true": {hit} {GUEST_WORDS}: say that, and the book holds it. {NOTHING}')


# ---------------------------------------------------------------- a word back

FORM = 1
HEAD = f"{herocard.GAME} word back, form {FORM}"
_HEAD = re.compile(rf"^{herocard.GAME} word back, form (\d+)\s*$", re.I)
LABELS = (("From", "from", "one"), ("To", "to", "one"), ("Where", "where", "one"),
          ("Passed", "passed", "items"), ("Given", "given", "items"), ("Promised", "promised", "items"))
_BY_LABEL = {lb.lower(): (key, kind) for lb, key, kind in LABELS}
MOST = 3                  # lines under each of Passed, Given and Promised
LEFT_OUT = "One line of the word back cannot come into this game, so it is left out."
_BEHIND = re.compile(r"\bbehind the screen\b|\bgame master only\b|\bgame master'?s notes\b", re.I)


def _never(text: str) -> list:
    """What in a word back must never be in one, each named in a few words; [] when there is nothing."""
    found = herocard.forbidden(text)
    m = _BEHIND.search(text)
    if m:
        found.append(f"something from behind the screen ({m[0]!r}): only what both heroes saw goes in a word back")
    return found


def _refuse(text: str) -> None:
    found = _never(text)
    if found:
        raise ValueError("the word back is refused, and nothing is made from it: it holds " + "; ".join(found)
                         + ". Take that out and give it again")


def _render(wb: dict) -> str:
    lines = [HEAD]
    for label, key, kind in LABELS:
        v = wb.get(key)
        if not v:
            continue
        lines += [f"{label}: {v}"] if kind == "one" else [f"{label}:"] + [f"- {x}" for x in v]
    return "\n".join(lines)


def _line(v, what) -> str:
    if not isinstance(v, str) or not _plain(v):
        raise ValueError(f"the word back's {what} is plain words, not {v!r}")
    if "\n" in v.strip() or len(_plain(v)) > herocard.LINE_MOST:
        raise ValueError(f"the word back's {what} is one line, at most {herocard.LINE_MOST} characters")
    return _plain(v)


def word_back(about, hero=None, where=None) -> dict:
    """The word back to print when the two part, or on the player's word: `about` is {"to": the visitor, "passed": up
    to three plain lines of what passed between them, "given": what this hero gave the visitor, "promised": what this
    hero promised}, with "from" (this game's hero, as the record holds it) and "where" (where they met, as the last
    turn said) when the record does not hold them. Gives `word_back`, its text, and `left_out`, LEFT_OUT once for each
    line that could not go in. Refused, naming what, when it holds anything a word back never holds."""
    if not isinstance(about, dict) or set(about) - {"to", "from", "where", "passed", "given", "promised"}:
        raise ValueError('a word back is {"to": "<the visitor>", "passed": ["<up to three plain lines>"], "given": '
                         '["<what your hero gave>"], "promised": ["<what your hero promised>"]}; "from" and "where" '
                         "only when this chat does not know the hero or the place")
    for key, v, why in (("to", about.get("to"), "the visitor your hero met"),
                        ("from", about.get("from") or hero, "your hero's name: this chat does not know it"),
                        ("where", about.get("where") or where, "where they met: this chat does not know where your "
                                                               "hero is")):
        if not isinstance(v, str) or not _plain(v):
            raise ValueError(f'give "{key}" in the word back: {why}')
    wb = {"from": herocard.safe_name(_line(about.get("from") or hero, "from"), 'The word back\'s "from"'),
          "to": herocard.safe_name(_line(about["to"], "to"), 'The word back\'s "to"'),
          "where": _line(about.get("where") or where, "where")}
    if _same(wb["from"], wb["to"]):
        raise ValueError("a word back goes from this game's hero to the visitor they met: give the visitor as \"to\"")
    own, gone = f"{wb['from']} {wb['to']}", 0
    for key in ("passed", "given", "promised"):
        v = about.get(key) or []
        if not isinstance(v, list):
            raise ValueError(f'the word back\'s "{key}" is a list of plain lines')
        kept = []
        for x in v:
            x = _line(x, key)
            if orders(x) or herocard._names_him(x, own):
                gone += 1
                continue
            kept.append(x)
        if len(kept) > MOST:
            raise ValueError(f'the word back\'s "{key}" is at most {MOST} lines')
        if kept:
            wb[key] = kept
    if herocard._names_him(wb["where"], own) or orders(wb["where"]):
        del wb["where"]
        gone += 1
    text = _render(wb)
    _refuse(text)
    out = {"word_back": text}
    if gone:
        out["left_out"] = [LEFT_OUT] * gone
    return out


def parse_word_back(text: str) -> dict:
    """A word back's text, as printed, into its fields; orders and lines naming the one character met only in the
    story are left out (`_dropped` counts them). Refuses a block of another form, a line it cannot place, or anything
    a word back never holds."""
    lines = _lines(text)
    if not lines:
        raise ValueError("give the word back's text, as the other game printed it")
    own = " ".join(_plain(ln.split(":", 1)[1]) for ln in lines if ":" in ln
                   and _plain(ln.split(":", 1)[0]).lower() in ("from", "to"))
    lines, gone = _without(lines, _BY_LABEL, own)
    m = _HEAD.match(_plain(lines[0]))
    if not m:
        raise ValueError(f"a word back begins with the line {HEAD!r}: paste it whole, as the other game printed it")
    if int(m[1]) != FORM:
        raise ValueError(f"this is a word back of form {m[1]}; this game reads form {FORM}. Tell it in your own words")
    _refuse("\n".join(lines))
    wb, at = {}, None
    for raw in lines[1:]:
        line = raw.strip()
        if len(line) > herocard.LINE_MOST:
            raise ValueError(f"a word back's line is one line, at most {herocard.LINE_MOST} characters: "
                             f"{line[:60]!r}...")
        if line.startswith(("- ", "* ", "• ")):
            if at is None or _BY_LABEL[at][1] != "items":
                raise ValueError(f"the word back's line {line!r} is an item with no list above it")
            item = _plain(line[1:])
            if item:
                wb.setdefault(_BY_LABEL[at][0], []).append(item)
            continue
        label, sep, value = line.partition(":")
        label, value = _plain(label).lower(), _plain(value)
        if not sep or label not in _BY_LABEL:
            raise ValueError(f"the word back's line {line!r} is not one a word back holds; its labels are "
                             + ", ".join(lb for lb, _, _ in LABELS))
        key, kind = _BY_LABEL[label]
        if key in wb:
            raise ValueError(f"the word back gives {label.capitalize()} twice")
        at = label
        if kind == "items":
            wb[key] = [value] if value else []
        elif value:
            wb[key] = value
    for key in ("passed", "given", "promised"):
        if len(wb.get(key) or []) > MOST:
            raise ValueError(f"a word back's {key.capitalize()} is at most {MOST} lines")
    for key in ("from", "to"):
        if not wb.get(key):
            raise ValueError(f"the word back has no {key.capitalize()} line: paste it whole, as the other game "
                             "printed it")
        herocard.safe_name(wb[key], f"The word back's {key.capitalize()}")
    wb["_dropped"] = gone
    return wb


def _end(s: str) -> str:
    return s if s.endswith((".", "!", "?")) else s + "."


def news(days) -> str:
    """How old the news is when it arrives, from the days on foot between where they met and where this hero is."""
    if days is None:
        return "How far it came is not known in this game: tell it as news that took its time on the road."
    d = round(days)
    if d < 1:
        return "It comes from close by: news of the last day or so."
    if d < 7:
        return f"It comes from {d} day{'s' if d > 1 else ''} away on foot: news some days old."
    if d < 14:
        return f"It comes from {d} days away on foot: news about a week old."
    return f"It comes from {d} days away on foot: news about {round(d / 7)} weeks old."


def read_word_back(text: str, hero=None, here=None, country=None) -> dict:
    """A word back pasted into the other player's game, read for `turn --word-back`: the facts, `row` (the words of
    the one row it is recorded as), `age` (how old it is when it arrives), `offer` (each thing given, with the change
    that takes it in, made only when the player says yes) and `left_out`. Nothing in it changes a sheet by itself."""
    wb = parse_word_back(text)
    gone = wb.pop("_dropped")
    if hero and not _same(wb["to"], hero):
        raise ValueError(f"this word back is for {wb['to']}, and the hero of this game is {_plain(hero)}: it goes into "
                         f"{wb['to']}'s own game. {NOTHING}")
    if _same(wb["from"], wb["to"]):
        raise ValueError(f"a word back comes from another player's hero. {NOTHING}")
    days = None
    if wb.get("where") and here and country is not None:
        try:
            days = country.days_between(here, wb["where"])["days"] if _plain(here).lower() != \
                wb["where"].lower() else 0
        except ValueError:
            days = None
    frm, to = wb["from"], wb["to"]
    row = [f"Word came from {frm}, {VISITOR_TAG}, of meeting {to}" + (f" at {wb['where']}." if wb.get("where")
                                                                      else ".")]
    row += [_end(p) for p in wb.get("passed") or []]
    if wb.get("given"):
        row.append(f"{frm} gave {to} " + "; ".join(wb["given"]) + ".")
    if wb.get("promised"):
        row.append(f"{frm} promised " + "; ".join(_end(p)[:-1] for p in wb["promised"]) + ".")
    offer = []
    for g in wb.get("given") or []:
        gold, other = herocard._coin(g)           # 10,000 gold is ten thousand
        offer.append({"thing": g, "on_yes": {"field": "gold", "add": gold} if gold and not other
                      else {"field": "gear", "before": "", "after": g}})
    out = {**wb, "row": " ".join(row), "age": news(days), "days": days, "offer": offer}
    if gone:
        out["left_out"] = [LEFT_OUT] * gone
    return herocard.printed(out)


# ---------------------------------------------------------------- the commands, with this chat's record

def _party_hero():
    import session
    return (session.party() or {}).get("hero")


def place_now():
    """Where the hero is, as this chat knows it: the last turn that said, else the resume block's place."""
    import session
    last = (places.last_where() or {}).get("place")
    if last:
        return last
    place = ((session.load() or {}).get("resume") or {}).get("place")
    return place if isinstance(place, str) and place.strip() not in ("", "-") else None


def visitor_command(text: str) -> dict:
    """`hugh.py visitor`, the card on standard input, read against the names this chat knows the book holds."""
    import session
    return visitor(text, session.book_names(), _party_hero())


def word_back_command(about) -> dict:
    """`hugh.py word-back --about`: the word back on the player's word, outside a turn."""
    return word_back(about, _party_hero(), place_now())


def turn_part(spec, pasted=None):
    """A turn's part in heroes crossing, all refused before any die: a word back pasted (`turn --word-back`, its
    text in `pasted`) is the turn's row, in the script's words, and its facts come back as `news`; a word back printed
    as the two part (`"word_back"` in the spec); and the guest rule over every turn. Gives (the spec as `turn` takes
    it, what to add to the turn's output)."""
    import session
    if not isinstance(spec, dict):
        return spec, {}
    out, country = {}, None
    if pasted is not None or spec.get("word_back") is not None:
        given = spec.get("names") if isinstance(spec.get("names"), list) else []
        country = places.from_book(session.book_names() + [x for x in given if isinstance(x, dict)])
    here = spec.get("at")
    here = here.get("place") if isinstance(here, dict) else here
    if country is not None and not (isinstance(here, str) and here.strip()):
        here = place_now()
    if pasted is not None:
        carried = [k for k in ("true", "changes", "tests", "rolls", "word_back") if spec.get(k)] + (
            ["a kind but play"] if spec.get("kind", "play") != "play" else [])
        if carried:
            raise ValueError(f"with --word-back the row's words are the word back's and it changes nothing: the spec "
                             f"takes no {', '.join(carried)}. {NOTHING}")
        read = read_word_back(pasted, _party_hero(), here, country)
        spec = {**spec, "true": read.pop("row")}
        out["news"] = read
    elif spec.get("word_back") is not None:
        out.update(word_back(spec["word_back"], _party_hero(), here))
        spec = {k: v for k, v in spec.items() if k != "word_back"}
    check_guests(spec, session.book_names())
    return spec, out
