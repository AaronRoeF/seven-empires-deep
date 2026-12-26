"""The hero's limits, and the fight rules `hugh.py turn` keeps: the free attack on a creature that leaves a foe's
reach, and one spell slot a creature a turn. Standard library only; nothing here reads or writes a file.

A limit is a thing this hero will not do. The sheet (Your hero and companions) holds up to three, one line each,
`Limit: <tag>: <plain words>`, the tag from TAGS. A `turn` spec carries the sheet's tags as "limits", and what the
hero does here that a limit would forbid as "acts", by the same tags. An act that breaks one of the hero's limits
is refused until "agreed" says the player was asked, knowing what it breaks, and said yes. "kept" says the hero kept
a limit and it cost something real: the hero gains Heroic Inspiration, if not held already, once a scene.

Every check here refuses before any die is rolled; each message ends "Nothing was rolled".
"""
import re

# The tags and what each means, in the words the instructions' table gives (reference/book.md, "The character
# sheet"). `mercy` is the tag `xp.py` reads: a foe driven off pays in full. `other` is a limit in the player's own
# words that no script can check: it is never an act.
TAGS = {
    "unseen-strike": "never strikes a foe who has not seen the hero",
    "mercy": "spares a foe who yields or runs",
    "no-lies": "never tells a lie",
    "keeps-word": "never breaks a promise once given",
    "no-abandon": "never leaves the helpless in danger",
    "no-theft": "takes nothing that is not the hero's",
    "no-innocents": "never harms someone who is no threat",
    "no-flight": "never runs from a fight while a friend still stands",
    "other": "a limit in the player's own words, which no script can check",
}
OTHER = "other"
MOST = 3                       # limits on one sheet
LINE = re.compile(r"^Limit: (?P<tag>[a-z]+(?:-[a-z]+)*): (?P<words>\S.*)$")
COST_MAX = 80                  # characters: a cost is said in a few words
INSPIRATION = "inspiration"    # the hero's sheet field: yes while the hero has Heroic Inspiration
HAS = ("yes", "no", "-")
INSPIRED = ("Heroic Inspiration: keeping your limit cost you, so once you may roll one of your dice again and keep "
            "the new roll.")
NOTHING = "Nothing was rolled"

MERCY = "mercy"
LEAVE_KEYS = {"who", "left", "seen", "careful", "reaction", "declined", "runs_from_hero"}
REACTIONS = ("ready", "spent", "held")
CAST_KEYS = {"who", "spell", "slot", "turn", "casting", "side"}
NO_SLOT = "none"
SIDES = ("player", "other")
FOE_SLOT = re.compile(r"^level [1-9]$")    # a foe's slot: its level only, never a count the player could read
KEPT_KEYS = {"limit", "cost", "inspiration"}
SLOT_FIELD = re.compile(r"(?:^|.* )level [1-9] slots$")  # the sheet's slot counts: `level 1 slots`, `Wren level 1 slots`
# A count as an older book may have written it: `2`, `2 of 3`, `2/3`, `2 left`, `2 remaining`.
COUNT = re.compile(r"^\s*(\d+)\s*(?:(?:of|/)\s*\d+|left|remaining)?\s*$", re.IGNORECASE)


def _text(item, key, what) -> str:
    v = item.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f'{what} needs "{key}": in words, not {v!r}. {NOTHING}')
    return " ".join(v.split())


def _bool(item, key, what) -> bool:
    if key not in item or not isinstance(item[key], bool):
        raise ValueError(f'{what} needs "{key}": true or false' + (f", not {item[key]!r}" if key in item else "")
                         + f". {NOTHING}")
    return item[key]


def _objects(spec, key) -> list:
    v = spec.get(key, [])
    if not isinstance(v, list) or not all(isinstance(x, dict) for x in v):
        raise ValueError(f'the spec\'s "{key}" must be a list of objects. {NOTHING}')
    return v


def _unknown(item, keys, what) -> None:
    extra = sorted(set(item) - keys)
    if extra:
        raise ValueError(f"{what}: unknown keys {extra}; it takes {sorted(keys)}. {NOTHING}")


def tag_list(value, what, allow_other=True) -> list:
    """A list of known tags, each once."""
    if not isinstance(value, list) or not all(isinstance(t, str) for t in value):
        raise ValueError(f'{what} must be a list of limit tags, like ["mercy"]. {NOTHING}')
    tags = [t.strip().lower() for t in value]
    if tags.count(OTHER) > 1:               # several limits in the player's own words are one tag here
        tags = [t for i, t in enumerate(tags) if t != OTHER or tags.index(OTHER) == i]
    for t in tags:
        if t not in TAGS:
            raise ValueError(f"{what}: {t!r} is not a limit tag; the tags are {', '.join(TAGS)}. {NOTHING}")
        if t == OTHER and not allow_other:
            raise ValueError(f'{what}: "other" is a limit no script can check, so it is never an act: read the '
                             f"limits before any act that might touch one, and ask. {NOTHING}")
    if len(set(tags)) != len(tags):
        raise ValueError(f"{what} names a tag twice. {NOTHING}")
    return tags


# ---------------------------------------------------------------- the sheet

def sheet_lines(items) -> list:
    """The sheet's limit lines for a new hero's `limits`: up to three of {"tag", "words"}."""
    if items is None:
        return []
    if not isinstance(items, list) or not all(isinstance(x, dict) for x in items):
        raise ValueError('the hero\'s "limits" is a list of {"tag", "words"}: up to three things this hero will not do')
    if len(items) > MOST:
        raise ValueError(f"a hero has at most three limits, not {len(items)}")
    lines = []
    for x in items:
        if set(x) != {"tag", "words"}:
            raise ValueError('each of the hero\'s limits is {"tag", "words"}: its tag and, in plain words, what the '
                             f"hero will not do; not {x!r}")
        tag = tag_list([x["tag"]], "a limit's tag")[0] if isinstance(x["tag"], str) else None
        words = " ".join(str(x["words"]).split()) if isinstance(x["words"], str) else ""
        if tag is None or not words:
            raise ValueError(f"a limit needs its tag and its words: {x!r}")
        lines.append(f"Limit: {tag}: {words}")
    tags = [line.split(": ")[1] for line in lines if line.split(": ")[1] != OTHER]
    if len(set(tags)) != len(tags):
        raise ValueError("a hero's limits name each tag once, but for other, a limit in the player's own words")
    return lines


def read_lines(texts) -> list:
    """The tags of the limit lines among a tab's text lines, in order."""
    out = []
    for t in texts:
        m = LINE.match(" ".join(str(t).split()))
        if m and m["tag"] in TAGS and m["tag"] not in out:
            out.append(m["tag"])
    return out


# ---------------------------------------------------------------- the turn

def settle(spec: dict, fight_round, tests: list, changes: list, marked: bool = False) -> dict:
    """Every check of the three rules, before any die: gives the kept limit (or None) and `notes` for the game master.
    A fight round names who left whom ("leaves"), what was cast ("casts") and the sheet's limits ("limits"), each a
    list that may be empty. A chat whose opening ran under this build (`marked`) says "limits" in every turn, and
    "casts" whenever a slot count goes down; a chat begun under an older build may leave them out outside a fight."""
    if fight_round is not None:
        missing = [k for k in ("limits", "leaves", "casts") if k not in spec]
        if missing:
            raise ValueError("a fight round's spec says " + ", ".join(f'"{k}"' for k in missing) + " too, each a list "
                             "that may be empty: \"limits\", the sheet's limit tags; \"leaves\", every creature that "
                             "left a foe it fought hand to hand; \"casts\", every spell cast (book.md, \"In a fight\"). "
                             + NOTHING)
    elif marked and "limits" not in spec:
        raise ValueError('every turn says "limits": the sheet\'s limit tags, as the opening\'s check printed them '
                         '(`limits`), [] for a hero with none (book.md, "What `hugh.py turn` is given"). ' + NOTHING)
    kept = _limits(spec, changes)
    reacted, notes = _casts(spec, changes, checked=marked or fight_round is not None or "casts" in spec)
    _leaves(spec, tests, reacted)
    return {"kept": kept, "notes": notes}


def _limits(spec, changes):
    held = tag_list(spec["limits"], 'the spec\'s "limits"') if "limits" in spec else None
    if held is not None and len(held) > MOST:
        raise ValueError(f'the spec\'s "limits" are the sheet\'s, at most three, not {len(held)}. {NOTHING}')
    acts = tag_list(spec["acts"], 'the spec\'s "acts"', allow_other=False) if "acts" in spec else None
    agreed = tag_list(spec["agreed"], 'the spec\'s "agreed"', allow_other=False) if "agreed" in spec else []
    kept = spec.get("kept")
    if held is None and (acts or agreed or kept is not None):
        raise ValueError('"acts", "agreed" and "kept" go with "limits", the sheet\'s limit tags ([] for a hero with '
                         f"none). {NOTHING}")
    if held and acts is None and any(t != OTHER for t in held):
        raise ValueError('with limits a script can check, the spec says "acts": the tags of every limit what the hero '
                         f"does here would break, whether this hero holds it or not ([] for none). {NOTHING}")
    acts = acts or []
    for t in agreed:
        if t not in acts or t not in held:
            raise ValueError(f'"agreed" names {t!r}, but no act here breaks a limit of this hero\'s by that tag. '
                             + NOTHING)
    for t in acts:
        if held and t in held and t not in agreed:
            raise ValueError(f'this breaks the hero\'s limit "{t}" ({TAGS[t]}): stop and ask the player, saying what '
                             f'it breaks, as the reply\'s one decision. If they say yes, give "agreed": ["{t}"]. '
                             + NOTHING)
    if kept is None:
        return None
    if not isinstance(kept, dict):
        raise ValueError(f'"kept" is one object: {{"limit", "cost", "inspiration"}}. {NOTHING}')
    _unknown(kept, KEPT_KEYS, '"kept"')
    limit = _text(kept, "limit", '"kept"').lower()
    if limit not in held:
        raise ValueError(f'"kept" names {limit!r}, which is not one of this hero\'s limits ({", ".join(held) or "none"}). '
                         + NOTHING)
    if limit in agreed:
        raise ValueError(f'"kept" names {limit!r}, but "agreed" says the hero broke it here. {NOTHING}')
    cost = _text(kept, "cost", '"kept"')
    if len(cost) > COST_MAX:
        raise ValueError(f'"kept": say its "cost" in a few words ({COST_MAX} characters at most). {NOTHING}')
    has = kept.get("inspiration")
    if has not in HAS:
        raise ValueError('"kept" needs "inspiration": the sheet\'s inspiration cell now, "yes" or "no", or "-" for a '
                         f"sheet with no such row; not {has!r}. {NOTHING}")
    if any(c["field"] == INSPIRATION for c in changes):
        raise ValueError(f'with "kept", leave the inspiration change out: the script writes it. {NOTHING}')
    return {"limit": limit, "cost": cost, "inspiration": has}


def grant(kept, inspired_at, episode, scene):
    """(the change, the line, why none) for a limit kept at a cost: Heroic Inspiration unless the hero has it already
    or gained it this way already in this scene (as this chat's record holds it)."""
    if kept is None:
        return None, None, None
    if kept["inspiration"] == "yes":
        return None, None, "the hero already has Heroic Inspiration: there is never more than one, so none is gained"
    if inspired_at == [episode, scene]:
        return None, None, "Heroic Inspiration was already gained this way in this scene: none is gained again"
    before = "" if kept["inspiration"] == "-" else kept["inspiration"]
    return {"field": INSPIRATION, "before": before, "after": "yes"}, INSPIRED, None


def _held_limits(spec) -> tuple:
    """(the sheet's tags, the agreed tags), as `_limits` has passed them."""
    held = tag_list(spec["limits"], 'the spec\'s "limits"') if "limits" in spec else []
    agreed = tag_list(spec["agreed"], 'the spec\'s "agreed"', allow_other=False) if "agreed" in spec else []
    return held, agreed


def _leaves(spec, tests, reacted) -> None:
    """Each leave that gives a free attack (seen, not with care, not declined, the one left with its reaction ready)
    has its attack among the tests, marked with "free_attack" and the leaver's name; no free attack is left over; a
    creature takes at most one free attack a round, and none once its reaction went on a spell (`reacted`). For a
    hero whose limits hold `mercy`, a free attack on a foe running from the hero is an act against it: declined
    unless the player agreed."""
    held, agreed = _held_limits(spec)
    mercy = MERCY in held
    owed, spared, by_left = {}, set(), {}
    for x in _objects(spec, "leaves"):
        what = "each leave"
        who, left = _text(x, "who", what), _text(x, "left", what)
        what = f"{who} leaving {left}"
        _unknown(x, LEAVE_KEYS, what)
        seen, careful = _bool(x, "seen", what), _bool(x, "careful", what)
        reaction = x.get("reaction", "ready")
        if reaction not in REACTIONS:
            raise ValueError(f'{what}: "reaction" is "ready" (the default), "spent" (used this round: a free attack '
                             f'already, a reaction spell, a held action; or it cannot act) or "held" (a standing order '
                             f'keeps it for something else), not {reaction!r}. ' + NOTHING)
        declined = None
        if "declined" in x:
            declined = _text(x, "declined", what)
            if len(declined) > COST_MAX:
                raise ValueError(f'{what}: say why the free attack was declined in a few words ({COST_MAX} characters '
                                 f"at most): the player's choice, a standing order, a limit. {NOTHING}")
        runs = None
        if mercy:
            runs = _bool(x, "runs_from_hero", what + ' (the hero\'s limits hold "mercy", so each leave says '
                         '"runs_from_hero": whether it is a foe running from the hero)')
        elif "runs_from_hero" in x:
            runs = _bool(x, "runs_from_hero", what)
        if not seen or careful or reaction != "ready" or declined:
            continue
        if left.lower() in reacted:
            raise ValueError(f"{left} spent its one reaction this round on {reacted[left.lower()]}, so it takes no free "
                             f'attack on {who}: give that leave "reaction": "spent". {NOTHING}')
        if mercy and runs and MERCY not in agreed:
            spared.add(who.lower())     # declined by default: the hero spares a foe that runs
            continue
        if left.lower() in by_left:
            raise ValueError(f"{left} has one reaction a round, so at most one free attack: it takes it on one of "
                             f"{by_left[left.lower()]} and {who}. Give the other leave \"reaction\": \"spent\", or "
                             f'"declined" with why. {NOTHING}')
        by_left[left.lower()] = who
        owed.setdefault(who.lower(), []).append((who, left))
    given = {}
    for t in tests:
        on = t.get("free_attack")
        if on is None:
            continue
        if not isinstance(on, str) or not on.strip():
            raise ValueError(f'{t["label"]}: "free_attack" is the name of the one that left, in words. {NOTHING}')
        if not t.get("attack"):
            raise ValueError(f'{t["label"]}: a free attack is an attack, against armour: give it "attack": true. '
                             + NOTHING)
        given[" ".join(on.split()).lower()] = given.get(" ".join(on.split()).lower(), 0) + 1
    for key, pairs in owed.items():
        have = given.pop(key, 0)
        for who, left in pairs[have:]:
            raise ValueError(f"{left} gets a free attack on {who}, who left its reach, seen and not with care: add "
                             f'it to "tests", an attack ("attack": true) with "free_attack": "{who}"; or, if {left} '
                             'has no reaction left or a standing order holds it, give that leave "reaction": "spent" '
                             f'or "held"; or, if it is not taken, "declined" with why in a few words. {NOTHING}')
        if have > len(pairs):
            given[key] = have - len(pairs)
    for key, n in given.items():
        if key in spared:
            raise ValueError(f'the hero\'s limit "{MERCY}" ({TAGS[MERCY]}): a free attack on {key}, running from the '
                             f'hero, is an act against it. Either leave the attack out, and the hero spares it (give '
                             f'that leave "declined": "mercy"); or stop and ask the player, saying what it breaks, and '
                             f'if they say yes give "acts": ["{MERCY}"] and "agreed": ["{MERCY}"] with the attack. '
                             + NOTHING)
        raise ValueError(f'{n} free attack(s) on {key!r}, but no leave in "leaves" gives one: a free attack comes '
                         f"only when a foe it fought hand to hand leaves, seen and not with care. {NOTHING}")


def count(v):
    """A slot count as a whole number: a number, or text an older book wrote (`2 of 3`, `2/3`, `2 left`); None
    when it cannot be read."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    m = COUNT.match(v) if isinstance(v, str) else None
    return int(m[1]) if m else None


def _casts(spec, changes, checked) -> tuple:
    """One spell slot a creature a turn (whose turn: "turn", the caster's own when left out; outside a fight an
    exchange is one turn), and every slot the player's side spends shown among the changes as its count going down
    by one; a slot spent by a feature ("casting": false) is counted but casts nothing. A foe's cast ("side":
    "other") names its slot's level and changes nothing. With `checked`, a slot count going down with no cast is
    refused. Gives (who spent a reaction on a spell this round, by name: the spell; notes for the game master)."""
    per_turn, spent, reacted, notes = {}, {}, {}, []
    for x in _objects(spec, "casts"):
        who = _text(x, "who", "each cast")
        _unknown(x, CAST_KEYS, f"{who}'s cast")
        spell = _text(x, "spell", f"{who}'s cast")
        what = f"{who}'s {spell}"
        slot = _text(x, "slot", what)
        side = x.get("side", "player")
        if side not in SIDES:
            raise ValueError(f'{what}: "side" is "player" (the default: the hero or a companion) or "other" (a foe), '
                             f"not {side!r}. {NOTHING}")
        casting = x.get("casting", True)
        if not isinstance(casting, bool):
            raise ValueError(f'{what}: "casting" is false for a slot a feature spends without casting a spell, or left '
                             f"out. {NOTHING}")
        turn = " ".join(str(x.get("turn") or who).split())
        if turn.lower() != who.lower():
            reacted[who.lower()] = spell     # a spell on another's turn is the caster's reaction
        if slot.lower() == NO_SLOT:
            if not casting:
                raise ValueError(f'{what}: a feature that spends no slot is not a cast; leave it out. {NOTHING}')
            continue
        if side == "other":
            if not FOE_SLOT.match(slot.lower()):
                raise ValueError(f"{what}: a foe's slot counts are never written anywhere the player reads: give its "
                                 f'level only, "slot": "level 1", and no change. {NOTHING}')
            if not casting:
                continue
        if casting:
            key = (who.lower(), turn.lower())
            if key in per_turn:
                raise ValueError(f"{who} spends a second spell slot in one turn ({per_turn[key]}, then {spell}): a "
                                 "creature can spend only one spell slot a turn to cast a spell. A spell cast with no "
                                 'slot (a cantrip) is "slot": "none"; a slot a feature spends is "casting": false. '
                                 + NOTHING)
            per_turn[key] = spell
        if side == "player":
            spent[slot] = spent.get(slot, 0) + 1
    for field, n in spent.items():
        steps = [c for c in changes if c["field"] == field]
        if not steps:
            raise ValueError(f'a slot is spent from "{field}": its count going down by one must be among "changes" '
                             f'({field}: <now> → <one less>). A foe\'s cast is "side": "other", with its level only, '
                             f'"slot": "level 1", and no change. {NOTHING}')
        counts = [(count(c["before"]), count(c["after"])) for c in steps]
        if any(None in pair for pair in counts):
            notes.append(f'"{field}" is written in a way the script cannot count ({steps[0]["before"]!r}), so the slot '
                         f"spent was taken as given: in this save, write that row's Now as a number, the count left.")
            continue
        for (before, after), c in zip(counts, steps):
            if after >= before:
                raise ValueError(f'"{field}" goes {c["before"]} → {c["after"]}: a slot spent takes its count down by '
                                 f"one. {NOTHING}")
        if counts[0][0] < n or counts[-1][1] < 0:
            raise ValueError(f'"{field}" has no slot left to spend ({steps[0]["before"]}): no spell is cast from it. '
                             + NOTHING)
        if counts[0][0] - counts[-1][1] != n:
            raise ValueError(f'"{field}" goes {steps[0]["before"]} → {steps[-1]["after"]}, but {n} slot(s) are spent '
                             f"from it: each slot spent takes its count down by one. {NOTHING}")
    if checked:
        for c in changes:
            before, after = count(c["before"]), count(c["after"])
            if SLOT_FIELD.match(c["field"]) and c["field"] not in spent and before is not None \
                    and after is not None and after < before:
                raise ValueError(f'"{c["field"]}" goes down, but no cast in "casts" spends from it: name the spell (or '
                                 f'the feature, with "casting": false), who spent it and its slot. {NOTHING}')
    return reacted, notes
