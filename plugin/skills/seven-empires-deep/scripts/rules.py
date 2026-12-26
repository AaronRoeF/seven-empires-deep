"""The rules sheet's small rules: the target ladder and the fate roll.

Every number is read from data/rules.json; none is typed here.
"""
import json
from functools import lru_cache
from pathlib import Path

import dice

RULES = Path(__file__).resolve().parent / "data" / "rules.json"
# The highest level this game plays (the owner). The level table in rules.json runs on to 20 so a book an earlier build
# carried past 10 still opens; no level above this one is earned, waits for a long rest or takes hold (xp.py), and a
# hero card above it arrives at it (herocard.py).
TOP_LEVEL = 10


@lru_cache(maxsize=1)
def data() -> dict:
    """The whole rules table. Treat the result as read-only."""
    return json.loads(RULES.read_text(encoding="utf-8"))


def pick(table: dict, key: str, what: str):
    """table[key], or a ValueError naming the choices."""
    if key not in table:
        raise ValueError(f"{what} must be one of {', '.join(map(str, table))}: {key!r}")
    return table[key]


def target(rung: str) -> int:
    return pick(data()["ladder"], rung, "rung")


def target_command(rung: str) -> dict:
    return {"rung": rung, "target": target(rung)}


def fate(odds: str, rng=None) -> dict:
    """Answer a yes-or-no question. A natural 20 adds "and", better; a natural 1 adds "and", worse."""
    need = pick(data()["fate"]["odds"], odds, "odds")
    res = dice.d20_test(0, need, f"{data()['fate']['label']}, {odds} odds", attack=True, rng=rng)
    twist = "and" if res["natural"] else None
    return {"odds": odds, "need": need, "roll": res["kept"], "answer": "yes" if res["success"] else "no",
            "twist": twist, "line": res["line"]}
