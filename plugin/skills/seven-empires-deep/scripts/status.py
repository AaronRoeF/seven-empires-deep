"""What the player sees of how the party stands: the hit point line with its bar, the `status` block, and the card
that says the player can change how the game plays. Standard library only.

The game master copies these lines whole. A foe never gets a number or a bar: nothing here takes a foe.
"""
import re

import limits
import xp

FULL, EMPTY, SEGMENTS = "▰", "▱", 10
GREEN, YELLOW, RED = "🟢", "🟡", "🔴"

# Shown once, on its own lines above the choices: after the first scene of episode 1 ends, or at the first opening
# of a book made by an earlier build (task 6 of 0.7.0, note 13).
CARD = ("You can change how this game plays at any time. Say **settings** to see the choices: the tone, the pace "
        "(brisk, steady or slow), what to keep out, and what you enjoy most. Say **help** for what else you can say, "
        "and **status** for how your hero stands.")
# The row in How you like to play that says the card has been shown. A book with no such row has not been shown it.
CARD_ROW = ("Settings card", "shown")

HP, HP_MAX, TEMP = "hp", "hp max", "temp hp"
_SLOTS = re.compile(r"^level ([1-9]) slots$")


def number(v):
    """A whole number from a sheet cell (`12`, `"12"`), or None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str) and re.fullmatch(r"\s*-?\d+\s*", v):
        return int(v)
    return None


def filled(hp: int, most: int) -> int:
    """How many of the ten segments are full: hit points over maximum, times ten, rounded half up; never 0 while
    the hero stands, never all ten while any is lost, none at 0."""
    if hp <= 0:
        return 0
    if hp >= most:
        return SEGMENTS
    n = (hp * SEGMENTS * 2 + most) // (most * 2)
    return min(SEGMENTS - 1, max(1, n))


def bar(hp: int, most: int) -> str:
    n = filled(hp, most)
    return FULL * n + EMPTY * (SEGMENTS - n)


def colour(hp: int, most: int) -> str:
    """As telling.md has them: green more than half, yellow half or less, red a quarter or less."""
    if hp * 4 <= most:
        return RED
    if hp * 2 <= most:
        return YELLOW
    return GREEN


def hp_line(name: str, hp, most=None, temp=None):
    """`🟡 **Hardrek** 8 of 11 hit points ▰▰▰▰▰▰▰▱▱▱`. Temporary hit points are not drawn; any are said after the
    bar. With no maximum there is no colour and no bar; with no hit points, no line (None); with a cell that is not
    a number, a line that says so."""
    raw, (hp, most, temp) = hp, (number(hp), number(most), number(temp))
    if not str(name or "").strip() or raw is None or str(raw).strip() in ("", "-"):
        return None
    name = " ".join(str(name).split())
    if hp is None:
        return f"**{name}**: the sheet's hit points cannot be read as a number"
    if most is None or most <= 0:
        line = f"**{name}** {hp} hit points"
    else:
        line = f"{colour(hp, most)} **{name}** {hp} of {most} hit points {bar(hp, most)}"
    if temp and temp > 0:
        line += f" plus {temp} temporary hit points"
    return line


def is_hp_field(field: str) -> bool:
    """A sheet field that moves a hit point line: the hero's `hp`, `hp max`, `temp hp`, or a companion's."""
    f = " ".join(str(field).split())
    return any(f == k or f.endswith(" " + k) for k in (HP, HP_MAX, TEMP))


def party_lines(hero, companions, sheet: dict) -> list:
    """One hit point line for the hero, then one for each companion, from the sheet's values as named on Your hero
    and companions (a companion's carry its name first: `Wren hp`)."""
    out = [hp_line(hero, sheet.get(HP), sheet.get(HP_MAX), sheet.get(TEMP))] if hero else []
    for c in companions or []:
        out.append(hp_line(c, sheet.get(f"{c} {HP}"), sheet.get(f"{c} {HP_MAX}"), sheet.get(f"{c} {TEMP}")))
    return [line for line in out if line]


def _slots(sheet: dict):
    found = []
    for field, v in sheet.items():
        m = _SLOTS.match(" ".join(str(field).split()))
        if m:
            n = limits.count(v)
            found.append((int(m[1]), str(v).strip() if n is None else str(n)))
    if not found:
        return None
    return "Spell slots left: " + ", ".join(f"{n} at level {lvl}" for lvl, n in sorted(found))


def _conditions(given):
    if isinstance(given, str):
        given = [given] if given.strip() not in ("", "-", "none") else []
    items = [" ".join(str(c).split()) for c in (given or []) if str(c).strip()]
    return f"Conditions: {', '.join(items)}" if items else None


def block(hero, companions, sheet: dict, conditions=None) -> list:
    """`hugh.py status`: how the hero stands, each line only when there is something to say. Hit points, spell
    slots left by level, conditions, Heroic Inspiration, experience, and a level waiting for a long rest (task 4's
    words), then each companion's hit point line. Nothing of a foe, a stake, a clock or the notes tab."""
    lines = party_lines(hero, [], sheet)
    for line in (_slots(sheet), _conditions(conditions if conditions is not None else sheet.get("conditions"))):
        if line:
            lines.append(line)
    if str(sheet.get(limits.INSPIRATION, "")).strip().lower() == "yes":
        lines.append("Heroic Inspiration: once, you may roll one of your dice again and keep the new roll.")
    total, level = number(sheet.get("xp")), number(sheet.get("level"))
    if total is not None and level is not None and level >= 1:
        waits = xp.waiting(total, level)
        lines.append(f"Experience: {total:,}" if waits else f"Experience: {xp.standing(total, level)}")
        if waits:
            phrase = xp.row_phrase(total, level)
            lines.append(phrase[0].upper() + phrase[1:] + ".")
    lines += party_lines(None, companions, sheet)
    return lines


def command(sheet_arg, conditions_arg) -> dict:
    """`hugh.py status`: the block of how the hero stands, from this chat's record and the values given. It costs
    no save and writes nothing."""
    import book
    import session
    party = session.party() or {}
    given = book.json_arg(sheet_arg, "--sheet") if sheet_arg is not None else {}
    if not isinstance(given, dict):
        raise ValueError("--sheet is a JSON object of the sheet's values")
    if not party and not given:
        raise ValueError("this chat keeps no record of the sheets: give --sheet, the hero's values as the sheet "
                         'holds them, with "name"')
    hero = given.get("name") or party.get("hero")
    companions = given.get("companions", party.get("companions") or [])
    sheet = {**(party.get("sheet") or {}), **{k: v for k, v in given.items() if k not in ("name", "companions")}}
    conditions = book.json_arg(conditions_arg, "--conditions") if conditions_arg is not None else None
    lines = block(hero, companions, sheet, conditions)
    return {"lines": lines, "say": "\n".join(lines)}
