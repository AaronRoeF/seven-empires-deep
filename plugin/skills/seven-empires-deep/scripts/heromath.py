"""A hero's numbers worked out from the open rules, for a hero brought in from another game (task 9b of 0.7.0): the
most hit points a class allows, the fixed hit points, the proficiency bonus, armour, each weapon's to-hit and
damage, attacks a turn, spell slots and the class's features by level. Standard library only.

Everything is read from the rules files the skill ships (reference/rules/), never typed here: the class files'
traits and features tables, the equipment tables, the species' speeds and the magic items' names. A card's own
attack, damage or armour numbers are never taken; these are.
"""
import re
from functools import lru_cache
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "reference" / "rules"
ABILITIES = ("str", "dex", "con", "int", "wis", "cha")
ABILITY_NAMES = {"str": "Strength", "dex": "Dexterity", "con": "Constitution", "int": "Intelligence",
                 "wis": "Wisdom", "cha": "Charisma"}
TOP_BONUS = 3     # the open rules' magic weapons and armour go to +3 (Weapon, +1, +2, or +3)


def _text(name: str) -> str:
    return (RULES / name).read_text(encoding="utf-8")


def _plain(v) -> str:
    return " ".join(str(v).replace("’", "'").split())


def _key(v) -> str:
    return _plain(v).lower()


def _cells(line: str) -> list:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def mod(score: int) -> int:
    """An ability modifier: the score minus 10, halved, rounded down (rules/core.md)."""
    return (int(score) - 10) // 2


def signed(n: int) -> str:
    return f"+{n}" if n >= 0 else str(n)


# ---------------------------------------------------------------- classes

@lru_cache(maxsize=1)
def classes() -> dict:
    """Each class by its name in lower case: its name, Hit Point Die, weapon and armour training, its subclass's
    name, and its features table by level (each row a dict of the table's head to the cell)."""
    out = {}
    for path in sorted(RULES.glob("class-*.md")):
        text = path.read_text(encoding="utf-8")
        name = text.splitlines()[0].lstrip("#").strip()
        die = int(re.search(r"\*\*Hit Point Die\*\*: D(\d+)", text)[1])
        weapons = re.search(r"\*\*Weapon Proficiencies\*\*: (.+)", text)[1].strip()
        armour = re.search(r"\*\*Armor Training\*\*: (.+)", text)[1].strip()
        sub = re.search(r"^## \w+ Subclass: (.+)$", text, re.M)
        table = {}
        lines = text.splitlines()
        start = next(i for i, line in enumerate(lines) if line.startswith("| Level | Proficiency Bonus"))
        head = _cells(lines[start])
        for line in lines[start + 2:]:
            if not line.startswith("|"):
                break
            row = _cells(line)
            if row and row[0].isdigit():
                table[int(row[0])] = dict(zip(head, row))
        out[name.lower()] = {"name": name, "die": die, "weapons": weapons, "armour": armour,
                             "subclass": sub[1].strip() if sub else None, "head": head, "table": table}
    return out


def find_class(name):
    """A class the rules hold, by its name as written (`fighter`, `Fighter`), or None."""
    return classes().get(_key(name))


def class_names() -> list:
    return [c["name"] for c in classes().values()]


def prof(level: int) -> int:
    """The proficiency bonus at a level (this game's level table, rules.json)."""
    import rules
    return next(r["prof"] for r in rules.data()["xp"]["levels"] if r["level"] == level)


def hp_most(cls: dict, level: int, con: int, people: str = "", subclass: str = "") -> int:
    """The most hit points the rules allow for this class, level and Constitution: the Hit Point Die's highest face
    at every level, with the Constitution modifier each level (at least 1 a level). A Dwarf adds 1 a level
    (Dwarven Toughness, rules/species.md); a Draconic Sorcery sorcerer from level 3 adds 1 a level (Draconic
    Resilience, rules/class-sorcerer.md)."""
    per = max(1, cls["die"] + mod(con))
    most = per * level
    if _key(people).startswith("dwarf"):
        most += level
    if subclass and _key(subclass) == _key(cls.get("subclass") or "") and "Draconic" in (cls.get("subclass") or "") \
            and level >= 3:
        most += level
    return most


def hp_fixed(cls: dict, level: int, con: int, people: str = "", subclass: str = "") -> int:
    """The hit points by the rules' fixed values: the die's highest face at level 1, then the Fixed Hit Points by
    Class figure (half the die, plus 1) each later level, the Constitution modifier each level (at least 1)."""
    c = mod(con)
    total = max(1, cls["die"] + c) + (level - 1) * max(1, cls["die"] // 2 + 1 + c)
    extra = hp_most(cls, level, con, people, subclass) - max(1, cls["die"] + c) * level
    return total + extra


def attacks(cls: dict, level: int) -> int:
    """How many attacks one Attack action makes: 2 from the level the class gains Extra Attack."""
    gained = any("Extra Attack" in row.get("Class Features", "") for lv, row in cls["table"].items() if lv <= level)
    return 2 if gained else 1


def features(cls: dict, level: int) -> list:
    """The class's features to this level, by name, from its features table; the subclass's are named once."""
    out = []
    for lv in sorted(cls["table"]):
        if lv > level:
            break
        for f in cls["table"][lv].get("Class Features", "").split(","):
            f = f.strip()
            if f and f not in ("—", "-") and not f.startswith("Ability Score Improvement") \
                    and "Subclass feature" not in f and not f.endswith("Subclass") and f not in out:
                out.append(f)
    return out


def slots(cls: dict, level: int) -> dict:
    """Spell slots at this level, as the sheet names them: {"level 1 slots": 4, ...}; {} for a class with none.
    The features table's spell slot columns follow "Spell Slots per Spell Level: 1"; a Warlock's are "Spell Slots"
    at its "Slot Level"."""
    row, head = cls["table"].get(level, {}), cls["head"]
    out = {}
    first = next((i for i, h in enumerate(head) if h.startswith("Spell Slots per Spell Level")), None)
    if first is not None:
        cells = [row.get(h, "") for h in head]
        for n, cell in enumerate(cells[first:], 1):
            if cell.strip().isdigit():
                out[f"level {n} slots"] = int(cell)
        return out
    if "Spell Slots" in head and "Slot Level" in head:
        n, at = row.get("Spell Slots", ""), row.get("Slot Level", "")
        if n.strip().isdigit() and at.strip().isdigit():
            out[f"level {int(at)} slots"] = int(n)
    return out


# ---------------------------------------------------------------- equipment

def _table_after(text: str, title: str) -> list:
    lines = text.splitlines()
    i = next(n for n, line in enumerate(lines) if line.strip() == f"**{title}**")
    while not lines[i].startswith("|"):
        i += 1
    rows = []
    for line in lines[i + 2:]:
        if not line.startswith("|"):
            break
        rows.append(_cells(line))
    return rows


@lru_cache(maxsize=1)
def weapons() -> dict:
    """Each weapon by its name in lower case: name, dice, damage type, properties, category (Simple or Martial) and
    whether it is a ranged weapon."""
    out, cat = {}, None
    for row in _table_after(_text("equipment.md"), "Weapons"):
        name, damage, props = row[0], row[1], row[2]
        if not damage:
            cat = name                       # a section row: Simple Melee Weapons and the rest
            continue
        dice, _, kind = damage.partition(" ")
        props = [p.strip() for p in re.split(r",\s*(?![^()]*\))", props) if p.strip() and p.strip() != "—"]
        out[name.lower()] = {"name": name, "dice": dice, "type": kind.lower(), "props": props,
                             "category": cat.split()[0], "ranged": "Ranged" in cat}
    return out


@lru_cache(maxsize=1)
def armours() -> dict:
    """Each armour by its name in lower case: name, base, the most Dexterity it adds (None for no cap, 0 for none),
    and its kind: light, medium, heavy or shield."""
    out, kind = {}, None
    for row in _table_after(_text("equipment.md"), "Armor"):
        name, ac = row[0], row[1]
        if not ac:
            kind = name.split()[0].lower()   # Light, Medium, Heavy, Shield
            continue
        m = re.match(r"([+]?\d+)(?: \+ Dex modifier(?: \(max (\d+)\))?)?", ac)
        if kind == "shield":
            out[name.lower()] = {"name": name, "base": int(m[1]), "dex": 0, "kind": "shield"}
            continue
        dex = 0 if "Dex" not in ac else (int(m[2]) if m[2] else None)
        out[name.lower()] = {"name": name, "base": int(m[1]), "dex": dex, "kind": kind}
    return out


def _longest(name: str, table: dict):
    """The table's entry whose name is the longest found in `name` as whole words, or None."""
    k = _key(name)
    best = None
    for key, row in table.items():
        if re.search(rf"(?<![a-z]){re.escape(key)}(?:e?s)?(?![a-z])", k) and (best is None or len(key) > len(best[0])):
            best = (key, row)
    return best[1] if best else None


def find_weapon(name):
    return _longest(name, weapons())


def find_armour(name):
    a = _longest(name, armours())
    if a is None and re.search(r"(?<![a-z])shield(?![a-z])", _key(name)):
        return armours().get("shield")
    return a


BONUS = re.compile(r"(?<![\w+])\+\s?([1-9])\b")


def bonus_in(text: str) -> int:
    """A magic +1, +2 or +3 written in a thing's name (`Longsword +1`, `+2 Shield`), or 0."""
    m = BONUS.search(str(text))
    return int(m[1]) if m else 0


def proficient(cls: dict, weapon: dict) -> bool:
    """Whether the class trains this weapon: Simple, Martial, or Martial with a named property."""
    training = cls["weapons"]
    if weapon["category"] == "Simple":
        return "Simple" in training
    if re.search(r"Simple and Martial", training):
        return True
    m = re.search(r"Martial weapons that have the (.+?) propert", training)
    if m:
        wanted = [w.strip() for w in re.split(r",| or ", m[1]) if w.strip()]
        return any(any(p.startswith(w) for p in weapon["props"]) for w in wanted)
    return False


def attack(weapon: dict, scores: dict, level: int, cls: dict, bonus: int = 0) -> dict:
    """A weapon's attack worked out: the ability it uses (Strength; Dexterity for a ranged weapon; the better of the
    two with Finesse), the proficiency bonus when the class is trained in it, and a magic bonus to hit and damage.
    Gives {"to_hit", "damage", "line", "does"}."""
    s, d = mod(scores["str"]), mod(scores["dex"])
    finesse = any(p.startswith("Finesse") for p in weapon["props"])
    use = max(s, d) if finesse else (d if weapon["ranged"] else s)
    to_hit = use + (prof(level) if proficient(cls, weapon) else 0) + bonus
    dmg = use + bonus
    dice = weapon["dice"]
    damage = dice if not re.match(r"\d*d\d+$", dice) else f"{dice}{signed(dmg) if dmg else ''}"
    versatile = next((re.search(r"\((\d*d\d+)\)", p) for p in weapon["props"] if p.startswith("Versatile")), None)
    two = f", or {versatile[1]}{signed(dmg) if dmg else ''} with both hands" if versatile else ""
    reach = next((p for p in weapon["props"] if p.startswith(("Ammunition", "Thrown"))), None)
    rng = re.search(r"Range (\d+)/(\d+)", reach or "")
    far = (f", thrown {rng[1]} feet ({rng[2]} at a disadvantage)" if reach.startswith("Thrown")
           else f", {rng[1]} feet ({rng[2]} at a disadvantage)") if rng else ""
    name = weapon["name"] + (f" +{bonus}" if bonus else "")
    return {"name": name, "to_hit": to_hit, "damage": damage,
            "line": f"{name}: {signed(to_hit)} to hit, {damage} {weapon['type']}{two}{far}",
            "does": f"{signed(to_hit)} to hit, {damage} damage{two}{far}."}


def armour_class(worn: list, scores: dict, cls: dict, bonus: int = 0) -> int:
    """Armour from what is worn: a suit's base and the Dexterity it allows, a shield's +2, any magic bonus in their
    names (at most +3), and `bonus` from other magic things. With no suit, 10 and Dexterity, or a Barbarian's or a Monk's
    Unarmored Defense (rules/class-barbarian.md, rules/class-monk.md)."""
    dex = mod(scores["dex"])
    suit = shield = None
    for thing in worn:
        a = find_armour(thing)
        if a is None:
            continue
        b = min(bonus_in(thing), TOP_BONUS)           # the open rules' magic armour and shields go to +3
        if a["kind"] == "shield":
            shield = shield or (a, b)
        else:
            suit = suit or (a, b)
    if suit:
        a, b = suit
        ac = a["base"] + (dex if a["dex"] is None else min(dex, a["dex"])) + b
    elif cls["name"] == "Barbarian":
        ac = 10 + dex + mod(scores["con"])
    elif cls["name"] == "Monk" and not shield:
        ac = 10 + dex + mod(scores["wis"])
    else:
        ac = 10 + dex
    if shield:
        ac += shield[0]["base"] + shield[1]
    return ac + bonus


# ---------------------------------------------------------------- species and magic items

@lru_cache(maxsize=1)
def species() -> dict:
    """Each species by its name in lower case: name and speed in feet."""
    text, out = _text("species.md"), {}
    for m in re.finditer(r"^## (.+)$([\s\S]*?)(?=^## |\Z)", text, re.M):
        speed = re.search(r"\*\*Speed:\*\* (\d+) feet", m[2])
        if speed:
            out[m[1].strip().lower()] = {"name": m[1].strip(), "speed": int(speed[1])}
    return out


def find_species(name):
    return _longest(name, species())


@lru_cache(maxsize=1)
def magic_items() -> list:
    """The magic items' names, as the magic items files head them (`Cloak of Protection`, `Weapon, +1, +2, or +3`)."""
    out = []
    for path in sorted(RULES.glob("magic-items-*.md")):
        out += [m[1].strip() for m in re.finditer(r"^## (.+)$", path.read_text(encoding="utf-8"), re.M)]
    return out


@lru_cache(maxsize=1)
def _magic_texts() -> dict:
    """Each magic item's text by its name in lower case: the type line and the description under its heading."""
    out = {}
    for path in sorted(RULES.glob("magic-items-*.md")):
        for m in re.finditer(r"^## (.+)$([\s\S]*?)(?=^## |\Z)", path.read_text(encoding="utf-8"), re.M):
            out[_key(m[1])] = m[2]
    return out


_AC = re.compile(r"[^.]*\+(\d) bonus to Armor Class[^.]*\.")
_KIND = re.compile(r"^\*\*\*([^*(]+?)\s*\([^)]*\)\.\*\*\*(.*)$", re.M)


def _kinds(head: str) -> dict:
    """The kinds an item's text holds, each by its name in lower case (Ioun Stone: `awareness`, `protection`, ...),
    with its own paragraph; {} for an item of one kind."""
    return {_key(m[1]): m[2] for m in _KIND.finditer(_magic_texts().get(head, ""))}


def _item(name: str, line: str = "") -> tuple:
    """(the item's heading in lower case, the kind named) for a thing as a card names it: the kind is None for an item
    of one kind, "" when the card names none of its kinds or more than one, read from the name and the first words
    of its line (`Ioun Stone of Protection`, `Ioun Stone (Protection)`, `Ioun Stone: Protection, ...`); (None, None)
    for a thing the rules lack."""
    texts, k = _magic_texts(), _key(name)
    head = k if k in texts else max((h for h in texts if _kinds(h) and re.search(rf"\b{re.escape(h)}\b", k)),
                                    key=len, default=None)
    if head is None:
        return None, None
    kinds = _kinds(head)
    if not kinds:
        return head, None
    said = k.replace(head, " ") + " " + re.split(r"[,.;:]", _key(line))[0]
    named = [kd for kd in kinds if re.search(rf"\b{re.escape(kd)}\b", said)]
    return head, (named[0] if len(named) == 1 else "")


def has_kinds(name: str) -> bool:
    """Whether the rules' item of this name holds more than one kind (Ioun Stone)."""
    head, _ = _item(name)
    return bool(head and _kinds(head))


def item_armour(name: str, worn: list, line: str = "") -> int:
    """The bonus to Armor Class an open-rules magic item that is not itself armour, a shield or a weapon gives, read
    from its own text (`Cloak of Protection`: "You gain a +1 bonus to Armor Class ... while you wear this cloak"),
    never from any line a card gives it; 0 for an item the rules lack, for one whose bonus holds only against some
    attacks, and for one whose condition what is worn breaks (Bracers of Defense: no armour and no shield). An item of
    many kinds (Ioun Stone) gives only the number of the kind the card names, by its name or `line`; 0 when it names
    none."""
    head, named = _item(name, line)
    if head is None:
        return 0
    text = _magic_texts()[head]
    kind = re.search(r"^\*([^*]+)\*", text.strip())
    if kind and re.match(r"(Armor|Weapon)\b", kind[1]):
        return 0
    if named is not None:
        if not named:
            return 0
        text = _kinds(head)[named]
    m = _AC.search(text)
    if m is None or re.search(r"\bagainst\b", m[0]):
        return 0
    found = [find_armour(w) for w in worn]
    suit, shield = any(a and a["kind"] != "shield" for a in found), any(a and a["kind"] == "shield" for a in found)
    if (re.search(r"no armor", m[0], re.I) and suit) or (re.search(r"no Shield", m[0], re.I) and shield):
        return 0
    return int(m[1])


def is_magic_item(name: str) -> bool:
    """Whether the rules hold a magic item of this name: as headed, or a +1, +2 or +3 weapon, armour, shield or
    ammunition (`Longsword +1`, `+2 Chain Mail`)."""
    k = _key(BONUS.sub("", name)).strip(" ,")
    heads = {_key(h) for h in magic_items()}
    if k in heads:
        return True
    if bonus_in(name):
        return bool(find_weapon(name) or find_armour(name) or re.search(r"\b(arrows?|bolts?|ammunition)\b", k))
    return _item(name)[0] is not None                  # an item of many kinds, with its kind in its name
