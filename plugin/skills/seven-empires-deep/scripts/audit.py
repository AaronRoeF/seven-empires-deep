"""The softness audit and the close check (rules sheet sections 3 and 10).

Reads Chronicle entries (the rows of the book) and reports, in numbers, whether the game has been going
easy on the player, whether every planned moment was rolled or openly skipped, and what the closing card
says. It reports. It never moves a rung, a target or a roll.

What it reads from an entry's roll record: `fail` (the chance of failing, a whole percent), `success`
(True or False for a d20 test, None for any other roll), `rung`, `against` (what a roll off the ladder was
against: `armour 16`, `a stated 13`, `a contest of 14`), `planned` (a plan moment's id) and
`bypass` (the reason a planned moment was settled without a roll). A cost is recorded as a change to a
field named `cost <what>`: it goes from nothing to `stated`, and later to `landed` or `not landed`.
It also flags the same roll twice in a row (two adjacent entries, nothing changed, the same text, a roll with
the same label, difficulty and chance to fail, other dice): a sign the dice were rolled again.
A note for the maker (kind `feedback`) is no play: every count here passes over it, and two rows of play with a
note between them are still one after the other.
Every number comes from rules.json, key `audit`.
"""
import math
import re

import entry
import feedback
import rules
import worldturn
import xp


def _a() -> dict:
    return rules.data()["audit"]


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _text_or_none(v) -> bool:
    return v is None or isinstance(v, str)


def _check_rows(rows) -> list:
    """Every key this file reads, checked up front: a wrong type or a missing key is a plain error naming the row."""
    if not isinstance(rows, list):
        raise ValueError("rows must be a list of entries")
    for i, e in enumerate(rows, 1):
        where = f"row {i}"
        if not isinstance(e, dict):
            raise ValueError(f"{where}: an entry must be an object")
        if not isinstance(e.get("rolls"), list) or not isinstance(e.get("changes"), list):
            raise ValueError(f"{where}: an entry needs a list of rolls and a list of changes")
        for key in ("episode", "scene"):
            if key in e and not _int(e[key]):
                raise ValueError(f"{where}: {key} must be a whole number")
        for j, r in enumerate(e["rolls"], 1):
            at = f"{where}, roll {j}"
            if not isinstance(r, dict):
                raise ValueError(f"{at}: a roll must be an object")
            if r.get("fail") is not None and not (_num(r["fail"]) and 0 <= r["fail"] <= 100):
                raise ValueError(f"{at}: fail must be a number from 0 to 100 (or left out), not {r['fail']!r}")
            if r.get("success") is not None and not isinstance(r["success"], bool):
                raise ValueError(f"{at}: success must be true or false (or left out)")
            for key in ("rung", "against", "planned", "bypass"):
                if not _text_or_none(r.get(key)):
                    raise ValueError(f"{at}: {key} must be text (or left out)")
            if r.get("against") is not None:
                try:
                    entry.against_sort(r["against"])
                except ValueError as e:
                    raise ValueError(f"{at}: {e}") from None
        for j, c in enumerate(e["changes"], 1):
            at = f"{where}, change {j}"
            if not isinstance(c, dict):
                raise ValueError(f"{at}: a change must be an object")
            if not isinstance(c.get("field"), str) or not c["field"]:
                raise ValueError(f"{at}: a change needs a field name")
            if "before" not in c or "after" not in c:
                raise ValueError(f"{at}: a change needs before and after")
    return rows


def _check_plans(plans) -> list:
    if not isinstance(plans, list):
        raise ValueError("plans must be a list of plans")
    for i, p in enumerate(plans, 1):
        _check_plan(p, f"plan {i}")
    return plans


def _check_plan(plan, where="plan") -> dict:
    if not isinstance(plan, dict):
        raise ValueError(f"{where} must be a plan")
    for key in ("moments", "vow_cost"):
        items = plan.get(key, [])
        if not isinstance(items, list):
            raise ValueError(f"{where}: {key} must be a list")
        for j, m in enumerate(items, 1):
            if not isinstance(m, dict) or not isinstance(m.get("id"), str) or not isinstance(m.get("rung"), str):
                raise ValueError(f"{where}: {key} item {j} needs a text id and a text rung")
    if "lasting_step" in plan and not isinstance(plan["lasting_step"], dict):
        raise ValueError(f"{where}: lasting_step must be an object")
    return plan


def _rung(r):
    """A roll's rung as lower case text, or None."""
    return str(r["rung"]).strip().lower() if r.get("rung") else None


def _against(r):
    """What a roll off the ladder was against (`armour`, `stated`, `contest`), or None: on the ladder, or a row
    written before rows said."""
    return entry.against_sort(r["against"]) if r.get("against") else None


def _tests(rows) -> list:
    """Every d20 test in the rows: a chance of failing and a known result."""
    return [r for e in rows for r in e["rolls"] if r.get("fail") is not None and r.get("success") is not None]


def _moments(plan: dict) -> list:
    return list(plan.get("moments", [])) + list(plan.get("vow_cost", []))


def _over(count: int, total: int, share: list) -> bool:
    """True when count is more than the share (a [numerator, denominator] pair) of total."""
    return total > 0 and count * share[1] > total * share[0]


def _episodes_window(rows) -> set:
    eps = sorted({e.get("episode", 0) for e in rows})
    return set(eps[-_a()["bypass_episodes"]:])


# A shown d20 line: `Label: d20 (14) + 5 = 19`, or with two dice `Label: d20 (4, 17 → 17) + 3 = 20`.
_SHOWN = re.compile(r"^(?P<label>.+): (?P<expr>\d*d\d+(?:[+-]\d+)?) \((?P<dice>[^()]*)\)")


def _same_roll_keys(e) -> list:
    """(label, difficulty, chance to fail, dice) for each pass-or-fail roll of an entry. The book keeps a roll's
    difficulty and its chance to fail, not its target: the two together stand for the target."""
    out = []
    for r in e["rolls"]:
        m = _SHOWN.match(str(r.get("line", "")))
        if m and r.get("fail") is not None:
            out.append((" ".join(m["label"].split()).lower(), _rung(r), r.get("against"), r["fail"],
                        " ".join(m["dice"].split())))
    return out


def repeated_rolls(rows: list) -> list:
    """Pairs of entry numbers, one after the other, where the second makes again a roll the first made: the same
    label and the same target (the same difficulty and chance to fail) with other dice, and nothing between them
    changed (neither entry changes a value, and what is now true is the same). A run of `turn` made again to mend
    a mistake looks like this; the chain cannot tell it from an honest second roll."""
    out = []
    for i, (a, b) in enumerate(zip(rows, rows[1:]), 1):
        if a["changes"] or b["changes"] or " ".join(str(a.get("true", "")).split()) != " ".join(
                str(b.get("true", "")).split()):
            continue
        first = _same_roll_keys(a)
        if any(k[:4] == j[:4] and k[4] != j[4] for k in _same_roll_keys(b) for j in first):
            out.append((a.get("n", i), b.get("n", i + 1)))
    return out


def softness(rows: list, plans: list) -> dict:
    """Failures against the odds, bypasses, easy rungs and the average chance of failing.

    `plans` are the plans of the episodes being judged (the last few; the newest last). The
    failure, easy-rung and average checks need at least the minimum number of rolls; the bypass
    check does not, since it counts planned moments over the last episodes.
    """
    a = _a()
    rows = entry.play_rows(_check_rows(rows))
    _check_plans(plans)
    all_tests = _tests(rows)
    tests = all_tests[-a["window_rolls"]:]
    n = len(tests)
    failures = sum(1 for r in tests if not r["success"])
    chances = [r["fail"] / 100 for r in tests]
    expected = sum(chances)
    sd = math.sqrt(sum(p * (1 - p) for p in chances))
    flags = []
    enough = n >= a["min_rolls"]

    if enough and expected - failures > a["gap_deviations"] * sd:
        flags.append(f"{expected:.0f} failures expected over {n} rolls, {failures} seen: that is more than "
                     f"{a['gap_deviations']} standard deviations short. Audit the rungs set, rolls not called and "
                     "costs that never landed.")

    window = _episodes_window(rows)
    bypassed = {(e.get("episode", 0), r["planned"]) for e in rows if e.get("episode", 0) in window
                for r in e["rolls"] if r.get("planned") and r.get("bypass")}
    if plans:
        planned_total = sum(len(_moments(p)) for p in plans[-a["bypass_episodes"]:])
    else:
        planned_total = len({(e.get("episode", 0), r["planned"]) for e in rows if e.get("episode", 0) in window
                             for r in e["rolls"] if r.get("planned")})
    if len(plans) >= a["bypass_episodes"] and _over(len(bypassed), planned_total, a["bypass_share"]):
        flags.append(f"{len(bypassed)} of {planned_total} planned moments were skipped over the last "
                     f"{a['bypass_episodes']} episodes: more than {a['bypass_share'][0]} in {a['bypass_share'][1]}. "
                     "Audit why each one needed no roll.")

    unplanned = [r for r in tests if not r.get("planned") and _rung(r)]
    off = [r for r in tests if not r.get("planned") and not _rung(r)]  # off the ladder
    attacks = sum(1 for r in off if _against(r) == "armour")  # in the averages above; not a missing difficulty
    stated = sum(1 for r in off if _against(r) in ("stated", "contest"))
    no_rung = sum(1 for r in off if _against(r) is None)  # rows written before rows said what they were against
    easy = sum(1 for r in unplanned if _rung(r) == a["easy_rung"])
    if no_rung:
        flags.append(f"{no_rung} pass-or-fail rolls were made with no difficulty recorded, so they are not in the "
                     "easy count. Audit what each was set at.")
    if stated:
        flags.append(f"{stated} rolls were made against a stated number or a contest rather than the difficulty "
                     "ladder: check each number came from the rules.")
    if enough and _over(easy, len(unplanned), a["easy_share"]):
        flags.append(f"{easy} of {len(unplanned)} unplanned rolls were set at easy: more than "
                     f"{a['easy_share'][0]} in {a['easy_share'][1]}. Audit the reasons written for them.")

    repeats = repeated_rolls(rows)
    for a_n, b_n in repeats:
        flags.append(f"The same roll appears twice in a row: entries {a_n} and {b_n}, with nothing changed between "
                     "them. Audit whether the dice were rolled again.")

    average = round(100 * expected / n) if n else None
    low, high = a["fail_band"]
    if enough and not low <= 100 * expected / n <= high:
        flags.append(f"The average chance of failing was {average} in 100 over {n} rolls, outside the range "
                     f"{low} to {high}. Audit the rungs set.")

    return {"rolls": n, "expected_failures": round(expected, 1), "failures": failures, "flags": flags,
            "counts": {"planned_moments": planned_total, "planned_bypassed": len(bypassed),
                       "unplanned_rolls": len(unplanned), "unplanned_easy": easy, "unplanned_without_rung": no_rung,
                       "unplanned_attacks": attacks, "unplanned_off_ladder": stated,
                       "total_rolls": len(all_tests), "window_rolls": n, "repeated_rolls": len(repeats),
                       "average_fail_percent": average, "minimum_rolls_met": enough}}


def _costs(rows) -> dict:
    """Each stated cost and the last thing said about it."""
    prefix, last = _a()["cost_prefix"], {}
    for e in rows:
        for c in e["changes"]:
            if c["field"].startswith(prefix):
                last[c["field"][len(prefix):]] = c["after"]
    return last


def plan_audit(plan: dict, rows: list) -> dict:
    """Every planned moment needs a roll at its rung or a logged bypass; every stated cost needs marking."""
    rows = entry.play_rows(_check_rows(rows))
    _check_plan(plan)
    rolls = [r for e in rows for r in e["rolls"] if r.get("planned")]
    rolled, bypassed, unsettled = [], [], []
    for m in _moments(plan):
        mine = [r for r in rolls if r["planned"] == m["id"]]
        if any(r.get("bypass") for r in mine):
            bypassed.append(m["id"])
        elif any(_rung(r) == str(m["rung"]).lower() for r in mine):
            rolled.append(m["id"])
        else:
            unsettled.append(m["id"])
    stated = _a()["cost_stated"]
    return {"unsettled": unsettled, "rolled": rolled, "bypassed": bypassed,
            "costs_not_marked": sorted(c for c, v in _costs(rows).items() if v == stated)}


def _gains(rows, field) -> list:
    """The numeric rises of one field, entry by entry."""
    out = []
    for e in rows:
        for c in e["changes"]:
            if c["field"] == field:
                try:
                    out.append(int(c["after"]) - int(c["before"] or 0))
                except (TypeError, ValueError, OverflowError):
                    pass
    return out


def _unsaved(rows, narrated) -> list:
    """Narrated awards the rows do not show. Each row change answers at most one narrated item."""
    unmatched = []
    seen = {}
    for e in rows:
        for c in e["changes"]:
            seen.setdefault(c["field"], []).append(c)
    for item in narrated or []:
        if not isinstance(item, dict) or len(item) != 1:
            raise ValueError('each narrated award is one field and its amount, e.g. {"xp": 150}')
        (field, value), = item.items()
        pool, hit = seen.get(field, []), None
        for i, c in enumerate(pool):
            try:
                same = isinstance(value, int) and int(c["after"]) - int(c["before"] or 0) == value
            except (TypeError, ValueError, OverflowError):
                same = False
            if same or (not isinstance(value, int) and str(c["after"]) == str(value)):
                hit = i
                break
        if hit is None:
            unmatched.append(item)
        else:
            pool.pop(hit)
    return unmatched


def _level_in_effect(rows, plan, level):
    """The level on Start here when the caller gives it; else the last `level` the rows wrote; else the plan's, which
    was drawn at the level in effect."""
    if level is not None:
        return xp.in_effect({}, level)
    for e in reversed(rows):
        for c in reversed(e["changes"]):
            if c["field"] == "level":
                try:
                    return xp.in_effect({}, int(c["after"]))
                except (TypeError, ValueError, OverflowError):
                    break
    return plan["level"]


def _card(rows, plan, audit, episode, level=None) -> dict:
    a = _a()
    gained = sum(g for g in _gains(rows, a["xp_field"]) if g > 0)
    ends = [c["after"] for e in rows for c in e["changes"] if c["field"] == a["xp_field"]]
    try:
        total = int(ends[-1]) if ends else None
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"the last {a['xp_field']} entry is not a whole number: {ends[-1]!r}")
    before = total - gained if total is not None else None
    step = plan.get("lasting_step", {})
    held = _level_in_effect(rows, plan, level)
    return {"episode": episode, "scenes_played": len({e.get("scene", 0) for e in rows}),
            "experience_gained": gained, "experience_total": total,
            "level": xp.level_for(total) if total is not None else None,
            "level_gained": bool(total is not None and xp.level_for(total) > xp.level_for(before)),
            "level_in_effect": held, "next_level": xp.standing(total, held) if total is not None else None,
            "carry": xp.carry(held, episode, gained, worldturn.is_opening(plan)),   # the budget it was paid against
            "moments_rolled": audit["rolled"], "moments_bypassed": audit["bypassed"],
            "lasting_step_offered": {"kind": step.get("kind"), "text": step.get("text")}}


def close_check(rows: list, sheet: dict, plan: dict, narrated=None, plans=None, anchor=None, level=None) -> dict:
    """The chain check, the plan audit, the softness audit and the closing card's facts, from the rows.

    `rows` are the Chronicle as just read; the last entry of play's episode is the one closing. `level` is the level
    on Start here, the level in effect: the card's `next_level` says how far the next one is, or that one waits. `plans` are the
    plans of the last few episodes for the bypass count (the closing plan alone when not given). The chain is
    checked whole, notes for the maker included; everything else reads the play alone. The card's
    `before_the_question`, when the maker's line can be made, is the line for the notes this close sends.
    """
    _check_rows(rows)
    if not rows:
        raise ValueError("there are no entries to check")
    if not isinstance(sheet, dict):
        raise ValueError("sheet must be an object")
    _check_plan(plan)
    if not _int(plan.get("level")):
        raise ValueError("plan: level must be a whole number")
    if plans is not None:
        _check_plans(plans)
    if narrated is not None and not isinstance(narrated, list):
        raise ValueError("narrated must be a list of awards")
    episode = (entry.play_rows(rows) or rows)[-1].get("episode", 0)
    episode_rows = [e for e in rows if e.get("episode", 0) == episode]
    mine = entry.play_rows(episode_rows)
    audit = plan_audit(plan, mine)
    card = _card(mine, plan, audit, episode, level)
    notes = _closing_notes(rows, episode)
    if notes is not None:
        card["before_the_question"] = notes["show"]
    return {"verify": entry.verify(rows, sheet, anchor), "plan_audit": audit,
            "softness": softness(rows, plans if plans is not None else [plan]), "card": card,
            "save_in_players_favour": _unsaved(mine, narrated), "feedback": notes}


def _closing_notes(rows: list, episode) -> dict:
    """The notes sent at this close: every note after the last moment of the episode before the closing one (the
    closing episode's own, and any left between the last close and its first moment). None when the maker's line
    cannot be made (data/maker.json missing or damaged): the card is whole without it."""
    first = next((i for i, e in enumerate(rows) if not entry.is_feedback(e) and e.get("episode", 0) == episode),
                 len(rows))
    start = max((i + 1 for i, e in enumerate(rows[:first]) if not entry.is_feedback(e)), default=0)
    try:
        return feedback.send(feedback.notes(rows[start:]))
    except Exception:  # noqa: BLE001 - the close never fails for the maker's line
        return None


def audit_command(rows: list, plan_refs: list) -> dict:
    if not isinstance(plan_refs, list) or not all(isinstance(r, str) for r in plan_refs):
        raise ValueError("plans must be a list of plan references")
    _check_rows(rows)
    return softness(rows, [worldturn.read_plan(r) for r in plan_refs])


def close_command(rows: list, sheet: dict, plan_ref: str, narrated, plan_refs: list, anchor, level=None) -> dict:
    _check_rows(rows)
    if not isinstance(sheet, dict):
        raise ValueError("sheet must be an object")
    if not isinstance(plan_refs, list) or not all(isinstance(r, str) for r in plan_refs):
        raise ValueError("plans must be a list of plan references")
    if not isinstance(plan_ref, str):
        raise ValueError("plan must be a plan reference")
    plans = [worldturn.read_plan(r) for r in plan_refs] if plan_refs else None
    return close_check(rows, sheet, worldturn.read_plan(plan_ref), narrated, plans, anchor, level)
