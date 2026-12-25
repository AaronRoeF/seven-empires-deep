"""Dice for Seven Empires Deep. Standard library only.

Every roll the player sees is shown as `Label: d20 (14) + 5 = 19`.
"""
import random
import re

_EXPR = re.compile(r"^(\d*)d(\d+)(?:([+-])(\d+))?$")
_MODES = ("normal", "adv", "dis")
D20 = 20  # the faces that matter on a d20 are the top one and 1; stated here once


def average(sides: int) -> int:
    """The usual average of a die, rounded up: 5 for a d8."""
    return sides // 2 + 1


def _rng(rng):
    return rng if rng is not None else random.SystemRandom()


def parse(expr: str):
    """(count, sides, modifier) of `NdS`, `NdS+M`, `NdS-M` or `dS`, rolling nothing. A bad expression raises
    ValueError."""
    m = _EXPR.match(expr.strip().replace(" ", "")) if isinstance(expr, str) else None
    if not m:
        raise ValueError(f"not a dice expression: {expr!r}")
    count = int(m.group(1)) if m.group(1) else 1
    sides = int(m.group(2))
    if count < 1 or sides < 1:
        raise ValueError(f"not a dice expression: {expr!r}")
    return count, sides, int(m.group(4) or 0) * (-1 if m.group(3) == "-" else 1)


def roll(expr: str, rng=None) -> dict:
    """Roll `NdS`, `NdS+M`, `NdS-M` or `dS`. A bad expression raises ValueError."""
    count, sides, mod = parse(expr)
    r = _rng(rng)
    dice = [r.randint(1, sides) for _ in range(count)]
    return {"expr": expr, "dice": dice, "mod": mod, "total": sum(dice) + mod}


def _single_fail(mod: int, target: int, attack: bool) -> float:
    fails = 0
    for d in range(1, 21):
        if attack and d == 1:
            fails += 1
        elif attack and d == D20:
            continue
        elif d + mod < target:
            fails += 1
    return fails / 20


def fail_chance(mod: int, target: int, mode: str, attack: bool = False) -> float:
    """Chance the test fails, 0..1. Naturals matter only when `attack` is set."""
    if mode not in _MODES:
        raise ValueError(f"mode must be one of {_MODES}: {mode!r}")
    p = _single_fail(mod, target, attack)
    if mode == "adv":
        return p * p
    if mode == "dis":
        return 1 - (1 - p) * (1 - p)
    return p


def _signed(mod: int) -> str:
    if mod > 0:
        return f" + {mod}"
    if mod < 0:
        return f" - {-mod}"
    return ""


def roll_line(res: dict, label: str) -> str:
    """The shown line for a `roll` result: `Label: 2d6+1 (3, 4) + 1 = 8`."""
    shown = ", ".join(map(str, res["dice"]))
    return f"{label}: {res['expr'].strip()} ({shown}){_signed(res['mod'])} = {res['total']}"


def hidden_line(neutral: str, total) -> str:
    """The logged line for a roll the player does not see: `World roll A: 4`."""
    return f"{neutral}: {total}"


def d20_test(mod: int, target: int, label: str, mode: str = "normal", attack: bool = False, rng=None) -> dict:
    if mode not in _MODES:
        raise ValueError(f"mode must be one of {_MODES}: {mode!r}")
    r = _rng(rng)
    rolls = [r.randint(1, 20) for _ in range(1 if mode == "normal" else 2)]
    kept = max(rolls) if mode == "adv" else min(rolls) if mode == "dis" else rolls[0]
    total = kept + mod
    crit = attack and kept == D20
    if attack and kept == 1:
        success = False
    elif crit:
        success = True
    else:
        success = total >= target
    shown = ", ".join(map(str, rolls)) + (f" → {kept}" if len(rolls) > 1 else "")
    return {
        "label": label,
        "rolls": rolls,
        "kept": kept,
        "mod": mod,
        "total": total,
        "target": target,
        "success": success,
        "crit": crit,
        "natural": "high" if kept == D20 else "low" if kept == 1 else None,
        "fail_chance": fail_chance(mod, target, mode, attack),
        "line": f"{label}: d20 ({shown}){_signed(mod)} = {total}",
    }


def mode_of(adv: bool = False, dis: bool = False) -> str:
    """The d20 mode from the two flags. Both together cancel and one d20 is rolled (rules/core.md, "Advantage
    and Disadvantage": "If circumstances cause a roll to have both Advantage and Disadvantage, the roll has
    neither of them, and you roll one d20")."""
    return "adv" if adv and not dis else "dis" if dis and not adv else "normal"


def check_hidden(hidden, neutral) -> None:
    """The hidden-roll rule, before anything is rolled: a roll the player does not see is logged under a neutral
    label, so it needs one."""
    if neutral is not None and not isinstance(neutral, str):
        raise ValueError(f"a neutral label must be text, not {neutral!r}")
    if hidden and not (isinstance(neutral, str) and neutral.strip()):
        raise ValueError("a hidden roll needs a neutral label to log (--neutral, or \"neutral\" in a spec)")
    if neutral is not None and not hidden:
        raise ValueError("a neutral label is only for a hidden roll: give it with --hidden (\"hidden\": true in a "
                         "spec), or leave it out")


def hide(result: dict, hidden: bool, neutral) -> dict:
    """A roll the player does not see: its line becomes the neutral label and the total (`World roll A: 4`)."""
    check_hidden(hidden, neutral)
    if hidden:
        result["line"] = hidden_line(neutral, result["total"])
    return result


def roll_command(expr: str, label: str = "Roll", hidden: bool = False, neutral=None, rng=None) -> dict:
    """`hugh.py roll`: the roll, its label and its shown (or hidden) line."""
    check_hidden(hidden, neutral)
    res = roll(expr, rng)
    res["label"] = label
    res["line"] = roll_line(res, label)
    return hide(res, hidden, neutral)


def modifier(mod=None, score=None, prof=None, names=("--mod", "--score", "--prof"), label="the test") -> int:
    """The number added to the d20. The sheet holds ability scores, so a hero's or a companion's ability roll gives
    the score (and the proficiency bonus, when trained) and the modifier is worked out here: (score - 10) // 2.
    A number already recorded as a modifier (a to-hit, an enemy's) is given as it is. Exactly one of the two."""
    m, s, p = names
    if (mod is None) == (score is None):
        raise ValueError(f"{label}: give exactly one of {m} (a number already recorded as a modifier) and {s} (an "
                         f"ability score as the sheet shows it), not " + ("both" if mod is not None else "neither"))
    if score is None:
        if prof is not None:
            raise ValueError(f"{label}: {p} goes only with {s}; a {m} already holds everything added to the d20")
        return mod
    whole = lambda v: isinstance(v, int) and not isinstance(v, bool)  # noqa: E731
    if not whole(score) or not 1 <= score <= 30:
        raise ValueError(f"{label}: {s} is an ability score, a whole number from 1 to 30, not {score!r}")
    if prof is not None and (not whole(prof) or prof < 0):
        raise ValueError(f"{label}: {p} is the proficiency bonus, a whole number, not {prof!r}")
    return (score - 10) // 2 + (prof or 0)


def test_command(mod: int, target: int, label: str, adv: bool = False, dis: bool = False, attack: bool = False,
                 hidden: bool = False, neutral=None, rng=None) -> dict:
    """`hugh.py test`: one d20 test against a target, shown or hidden."""
    check_hidden(hidden, neutral)
    return hide(d20_test(mod, target, label, mode_of(adv, dis), attack=attack, rng=rng), hidden, neutral)


def draw(count: int, rng=None) -> int:
    """A fair draw from `count` things: a zero-based index, made by rolling one die."""
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ValueError("there is nothing to draw from")
    return roll(f"d{count}", rng)["total"] - 1


def one_in(n: int, rng=None) -> bool:
    """True about one time in n."""
    return draw(n, rng) == 0
