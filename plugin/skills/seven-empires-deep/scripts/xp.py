"""Experience: the episode budget and ceiling, awards, levels and the long rest (rules sheet section 10).

The experience record (`--state`) is what the game master passes in and gets back:

    total, episode, scenes_played, paid_this_episode, fights_paid_this_episode, threads_paid_this_episode
    level                       the level in effect (0.7.0). A record without it, from an earlier build, takes it
                                once from the level argument. It rises only at a long rest, never goes down, and is
                                the level every pay is read at. `level_for(total)` is the level earned.
    owed                        a list of {"name", "amount"}: the half of a fight's pay held under a foe that got away
                                or was got past, paid when that foe is dealt with. Kept in the resume block's
                                `experience held` line between chats.
    moments_paid_this_episode   the ids of the planned moments (M, V) and planned fights got past (F) paid this
                                episode; each pays once.
    plan                        this episode's plan (the notes tab's Playing code). Only it pays planned moments and
                                fights got past; a record without it takes it from the first that does.

Every field but total and episode may be missing: it reads as 0, empty, or (level) the argument.
"""
import fights
import rules

KINDS = ("fight", "planned", "thread", "opening-scene", "held")
FIGHT_OUTCOMES = ("won", "driven-off", "bypassed")
HELD_OUTCOMES = ("killed", "captured", "peace")
EARNED = "⭐ Level {} earned. It takes hold after your next long rest."
TAKES_HOLD = "⭐ Level {} takes hold."
MERCY = "mercy"                 # the one limit tag a script acts on here (limits.TAGS, the sheet's limits)
EARNED_FROM = "moderate"        # a planned moment pays for a shown roll at this rung or harder
COST_MAX = 80                   # characters: a cost is named in a few words
TOP = "this game's top level"   # said at rules.TOP_LEVEL, where no figure for a next level is printed


def _x() -> dict:
    return rules.data()["xp"]


def level_for(total: int) -> int:
    """The level earned: the highest level in this game's table (rules.json) whose figure the total has reached, and
    never above this game's top level (rules.TOP_LEVEL): experience adds up past its figure, and earns nothing more."""
    return min(rules.TOP_LEVEL, max(r["level"] for r in _x()["levels"] if total >= r["xp"]))


def next_level_xp(level: int):
    """The experience that reaches the level after this one, or None at this game's top level and above."""
    if level >= rules.TOP_LEVEL:
        return None
    return next((r["xp"] for r in _x()["levels"] if r["level"] == level + 1), None)


def _threshold(level: int) -> int:
    return next(r["xp"] for r in _x()["levels"] if r["level"] == level)


def _top() -> int:
    """The table's last level: a level a book may hold (one an earlier build carried past the top level opens as it
    is), never one that can be earned now."""
    return max(r["level"] for r in _x()["levels"])


def _table(level: int, rung: str) -> int:
    row = rules.pick(_x()["budget_per_character"], str(level), "level")
    return rules.pick(row, rung, "rung")


def budget(level: int, episode: int, opening: bool = None) -> int:
    """What an episode's story pays: the opening's episode 1 is fixed; later, a multiple of the Moderate figure at the
    hero's level. Fights are not in it: they always pay (the owner, 2026-12-22: "Cap the story xp. Not battles.").
    `opening`: whether this episode plays the opening's plan (worldturn.is_opening); a book begun with a hero brought
    in has a drawn episode 1, paid as any later episode (task 9b). Not given, episode 1 is the opening's, as before."""
    if episode == 1 and opening is not False:
        return _x()["episode_one"]["total"]
    return _x()["budget_multiple_of_moderate"] * _table(level, "moderate")


def ceiling(level: int, episode: int, scenes_played: int, opening: bool = None) -> int:
    """What planned moments may pay in one episode so far."""
    steps = _x()["ceiling_by_scene"]
    share = 0 if scenes_played < 1 else steps[str(min(scenes_played, max(map(int, steps))))]
    return int(budget(level, episode, opening) * share)


def carry(level: int, episode: int, paid_this_episode: int, opening: bool = None) -> int:
    """The shortfall against the episode's budget, to be made up in richer planned moments: 0 up to one budget."""
    full = budget(level, episode, opening)
    return max(0, min(full, full - paid_this_episode))


# ---------------------------------------------------------------- the level in effect

def _whole(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _a_level(v, what: str) -> int:
    if not _whole(v) or not 1 <= v <= _top():
        raise ValueError(f"{what} must be a level, 1 to {_top()}: {v!r}")
    return v


def in_effect(state: dict, level) -> int:
    """The level in effect: the record's `level`, or, for a record from an earlier build, the level given."""
    held = state.get("level")
    if held is None:
        if level is None:
            raise ValueError("give --level, the level on Start here: this record has no level in effect yet")
        return _a_level(level, "--level")
    held = _a_level(held, "the record's level")
    if level is not None and _a_level(level, "--level") > held:
        raise ValueError(f"the level in effect is {held} (the record's level), and a new level takes hold only at a "
                         f"long rest (hugh.py rest --long): --level {level} is refused. Give the record's level, "
                         "or leave --level out")
    return held  # a lower --level is a stale one: the level in effect never goes down


def waiting(total: int, level: int) -> list:
    """The levels earned that have not yet taken hold."""
    return list(range(level + 1, level_for(total) + 1))


def standing(total: int, level: int) -> str:
    """How far the next level is, at the level in effect: `8,017 of 17,750 to level 6`, or the waiting words."""
    w = waiting(total, level)
    if len(w) == 1:
        return f"{total:,}: level {w[0]} waits for a long rest"
    if w:
        return f"{total:,}: levels {w[0]} {'and' if len(w) == 2 else 'to'} {w[-1]} wait for a long rest"
    if level >= rules.TOP_LEVEL:
        return f"{total:,}, {TOP}"
    return f"{total:,} of {_threshold(level + 1):,} to level {level + 1}"


def row_phrase(total: int, level: int) -> str:
    """The end of Start here's xp row meaning, after its `;`: `17,750 reaches level 6`, the waiting words, or
    this game's top level (TOP). A book made before this build holds the open rules' figure there until it is written
    over; one an earlier build carried past the top level, or made with no `;` there, is played as it is."""
    w = waiting(total, level)
    if len(w) == 1:
        return f"level {w[0]} waits for a long rest"
    if w:
        return f"levels {w[0]} {'and' if len(w) == 2 else 'to'} {w[-1]} wait for a long rest"
    if level >= rules.TOP_LEVEL:
        return TOP
    return f"{_threshold(level + 1):,} reaches level {level + 1}"


def _line(paid: int, total: int, level: int) -> str:
    return f"+{paid:,} experience ({standing(total, level)})"


# ---------------------------------------------------------------- the record

def _name(v, what="--foe") -> str:
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"{what} is the foe's name, as People and places has it")
    name = " ".join(v.split())
    if ";" in name or len(name) > 60:
        raise ValueError(f"{what} is a name of up to 60 characters with no ';': {v!r}")
    return name


def _key(name: str) -> str:
    return " ".join(name.split()).casefold()


def owed_list(v) -> list:
    if v is None:
        return []
    if not isinstance(v, list):
        raise ValueError("the record's owed must be a list of {\"name\", \"amount\"}")
    out = []
    for o in v:
        if not isinstance(o, dict) or not _whole(o.get("amount")) or o["amount"] < 1:
            raise ValueError(f"each owed is {{\"name\", \"amount\"}} with a whole amount above 0: {o!r}")
        out.append({"name": _name(o.get("name"), "an owed name"), "amount": o["amount"]})
    return out


def _record(state, level) -> dict:
    if not isinstance(state, dict):
        raise ValueError("state must be a JSON object")
    s = {"total": 0, "episode": 1, "scenes_played": 0, "paid_this_episode": 0, "threads_paid_this_episode": 0,
         "fights_paid_this_episode": 0, **state}
    s["level"] = in_effect(state, level)
    s["owed"] = owed_list(state.get("owed"))
    paid = state.get("moments_paid_this_episode") or []
    if not isinstance(paid, list) or not all(isinstance(m, str) for m in paid):
        raise ValueError("the record's moments_paid_this_episode must be a list of moment ids")
    s["moments_paid_this_episode"] = [m.strip().upper() for m in paid]   # an id is the same id in any case
    bound = state.get("plan")
    if bound is not None and (not isinstance(bound, str) or not bound.strip()):
        raise ValueError("the record's plan is this episode's plan reference, the notes tab's Playing code")
    if bound is not None:
        s["plan"] = bound.strip()
    return s


def _opening(s: dict) -> bool:
    """Whether this record's episode plays the opening: episode 1 with the opening's plan, or with no plan bound yet
    (a record begun before plans were bound, read as before)."""
    import worldturn
    return s["episode"] == 1 and (s.get("plan") is None or worldturn.is_opening(s["plan"]))


def _bind(s: dict, plan) -> dict:
    """The plan named, read, once it is this episode's: the record's plan, or the first named if it has none."""
    import worldturn
    ref = plan.strip()
    bound = s.get("plan")
    if bound is not None and bound != ref:
        raise ValueError(f"this episode's plan is {bound} (the record's plan): --plan {ref} is refused. A plan pays "
                         "only in the episode that plays it")
    found = worldturn.read_plan(ref)
    s["plan"] = ref
    return found


# ---------------------------------------------------------------- awards

def award(state: dict, kind: str, amount_or_rung=None, level: int = None, weight: float = None, outcome: str = None,
          foe: str = None, limits=None, plan: str = None, moment: str = None, roll: str = None,
          cost: str = None, fight: str = None, group: dict = None) -> dict:
    """Pay experience. Returns paid, new_total, line, level_line, xp_row (`row_phrase`), note, changes and the new
    `state`; and `set`, the resume block's line to write, when what is held changed.

    Pay is read at the level in effect (`in_effect`). Kinds:
    - "fight": amount is the enemies' experience, divided by `weight` (the party's, 1 or more; 1 when not given),
      and `outcome` says how it ended: won (killed, captured, surrendered or won over) pays it all; driven-off pays
      half and holds half under `foe`, or all of it when `limits` (the sheet's limit tags) hold "mercy"; bypassed,
      a planned fight got past, names `plan` and its `fight` (like F42) and takes both its experience and its weight
      from the plan, then pays half and holds half; a dungeon's group got past (`group`: its experience, the
      dungeon's weight and its letter, from hugh.py) is paid the same way. A planned fight, won or driven off, may
      name them too; named,
      it pays once an episode whatever the outcome. Nothing is held when the half is 0. A fight won against a foe
      already owed pays that foe's held half too.
    - "held": the half held under `foe`, paid once when that foe is dealt with: `outcome` killed, captured or peace.
    - "planned": the moment `moment` of the plan `plan` (as read-plan gives them), at the rung the plan gives, once
      an episode, and only if settled by a shown roll at moderate or harder (`roll`, its rung) or by a choice that
      cost the hero something (`cost`, in a few words); else it pays nothing and `note` says why.
    - "thread": amount is a rung (low, moderate, high). From episode 2, up to two an episode, outside the ceiling.
    - "opening-scene": episode 1 only; with no amount it pays episode_one.per_scene, and with "last", the fourth
      scene's, whatever is left of episode 1's total, so the hero always ends the episode at level 2 earned.
    Planned moments share the story's ceiling; fights and held halves are no part of it.
    Whether a thread was opened by a plan or a lost fight in an earlier episode is the caller's to know.
    """
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}: {kind!r}")
    s = _record(state, level)
    lvl = s["level"]
    if weight is not None and not (isinstance(weight, (int, float)) and not isinstance(weight, bool) and weight >= 1):
        raise ValueError(f"--weight is the party's weight, 1 or more: the hero counts 1 and each companion a whole or a "
                         f"half, as size-fight printed: {weight!r}")
    if kind == "fight":
        return _fight(s, amount_or_rung, weight, outcome, foe, limits, plan, fight, group)
    if group is not None:
        raise ValueError("--group is for a fight: --kind fight --outcome bypassed")
    if kind == "held":
        if amount_or_rung is not None:
            raise ValueError("award --kind held takes no --amount: it pays what is held under the foe's name")
        return _held(s, foe, outcome)
    if kind == "planned":
        return _planned(s, amount_or_rung, plan, moment, roll, cost)
    if amount_or_rung is None and kind != "opening-scene":
        raise ValueError(f"award --kind {kind} needs --amount")
    note = ""
    ep1 = _x()["episode_one"]
    if kind == "thread":
        _table(lvl, amount_or_rung)
        if s["episode"] == 1:
            raise ValueError("a thread pays only in an episode after the one that opened it: episode 1 has none")
        want = _table(lvl, amount_or_rung)
        room = want if s["threads_paid_this_episode"] < _x()["threads_per_episode"] else 0
        if room == 0:
            note = f"{_x()['threads_per_episode']} threads have already paid this episode"
        return _result(s, max(0, min(want, room)), note, "thread")
    if s["episode"] != 1:
        raise ValueError("opening scenes pay only in episode 1")
    if not _opening(s):
        raise ValueError("opening scenes pay only in the opening's episode 1: this episode's plan is drawn, so its "
                         "scenes are paid as any later episode's, by fights, planned moments and threads")
    if amount_or_rung not in (None, ep1["per_scene"], "last"):
        raise ValueError(f"an opening scene pays {ep1['per_scene']}, and the last the rest of episode 1's total")
    pay = ep1["per_scene"]
    if amount_or_rung == "last":  # what is left to the total, fights counted; never less than a scene's share
        pay = max(ep1["per_scene"], budget(lvl, 1) - s["paid_this_episode"] - s["fights_paid_this_episode"])
    return _result(s, pay, note, "story")


def _story_room(s: dict, want: int):
    """(pay, note) for a planned moment under the story's ceiling."""
    lvl = s["level"]
    # the opening's planned moments pay up to its total, less one scene's share kept for the last scene
    cap = (budget(lvl, 1) - _x()["episode_one"]["per_scene"] if s["episode"] == 1 and _opening(s)
           else ceiling(lvl, s["episode"], s["scenes_played"], opening=False if s["episode"] == 1 else None))
    room = cap - s["paid_this_episode"]
    if room >= want:
        return want, ""
    return max(0, room), (f"the story's ceiling for this episode so far is {cap} and {s['paid_this_episode']} is paid, "
                          + ("so this pays nothing" if room <= 0 else f"so this pays {room} of {want}"))


def _planned(s: dict, amount, plan, moment, roll, cost) -> dict:
    if amount is not None:
        raise ValueError("award --kind planned takes no --amount: the plan gives the moment's rung")
    if not isinstance(plan, str) or not plan.strip():
        raise ValueError("award --kind planned needs --plan, the plan's reference (the notes tab's Playing code)")
    if not isinstance(moment, str) or not moment.strip():
        raise ValueError("award --kind planned needs --moment, the moment's id as read-plan gives it (like M12)")
    found = _bind(s, plan)
    mid = moment.strip().upper()
    m = next((x for x in found["moments"] + found["vow_cost"] if x["id"] == mid), None)
    if m is None:
        ids = ", ".join(x["id"] for x in found["moments"] + found["vow_cost"])
        raise ValueError(f"the plan has no moment {mid}: its moments are {ids}")
    if mid in s["moments_paid_this_episode"]:
        raise ValueError(f"planned moment {mid} has already been paid this episode: a moment pays once")
    ladder = rules.data()["ladder"]
    how = []
    if roll is not None:
        rung = str(roll).strip().lower()
        rules.pick(ladder, rung, "--roll, the shown roll's difficulty")
        if ladder[rung] >= ladder[EARNED_FROM]:
            how.append(f"a {rung} roll")
    if cost is not None and not isinstance(cost, str):
        raise ValueError("--cost is what the choice cost the hero, in a few words")
    if cost is not None and cost.strip():
        words = " ".join(cost.split())
        if len(words) > COST_MAX:
            raise ValueError(f"--cost is what the choice cost the hero, in a few words ({COST_MAX} characters at most)")
        how.append(f"cost: {words}")
    if not how:
        said = f"by an {roll.strip().lower()} roll" if roll is not None else "with no shown roll and no cost to the hero"
        return _result(s, 0, f"planned moment {mid} was settled {said}: a planned moment pays only for a shown roll at "
                             f"{EARNED_FROM} or harder, or a choice that cost the hero something, so this pays nothing",
                       "story")
    pay, note = _story_room(s, _table(s["level"], m["pay"]))
    s["moments_paid_this_episode"] = s["moments_paid_this_episode"] + [mid]
    mark = {"field": f"planned moment {mid}, episode {s['episode']}", "before": "-", "after": "paid: " + ", ".join(how)}
    return _result(s, pay, note, "story", [mark])


def _limits(limits) -> set:
    if limits is None:
        return set()
    if not isinstance(limits, list) or not all(isinstance(t, str) for t in limits):
        raise ValueError('--limits is a JSON list of the sheet\'s limit tags, like ["mercy"]')
    return {t.strip().lower() for t in limits}


def _hold(s: dict, name: str, amount: int) -> None:
    for o in s["owed"]:
        if _key(o["name"]) == _key(name):
            o["amount"] += amount
            return
    s["owed"].append({"name": name, "amount": amount})


def _take_held(s: dict, name: str):
    """The held entry under this name, taken out of the record, or None."""
    for i, o in enumerate(s["owed"]):
        if _key(o["name"]) == _key(name):
            return s["owed"].pop(i)
    return None


HOW = {"won": "won", "driven-off": "driven off", "bypassed": "got past"}


def _planned_fight(s: dict, plan, fight, outcome) -> tuple:
    """(the plan's fight, the plan's weight, the row mark) for a fight named in the plan; it pays once an episode,
    whatever the outcome. Only a fight the plan holds can be named."""
    if not isinstance(plan, str) or not plan.strip():
        raise ValueError("a fight bypassed pays only if it was planned: give --plan, the plan's reference (the notes "
                         "tab's Playing code). An unplanned fight avoided pays nothing" if outcome == "bypassed" else
                         "--fight names a planned fight: give --plan too, the plan's reference (the notes tab's "
                         "Playing code)")
    if not isinstance(fight, str) or not fight.strip():
        raise ValueError("a planned fight needs --fight, its id in the plan's code (like F42)")
    fid = fight.strip().upper()
    found = _bind(s, plan)
    f = next((x for x in found["fights"] if f"F{x['row']}" == fid), None)
    if f is None:
        ids = ", ".join(f"F{x['row']}" for x in found["fights"])
        raise ValueError(f"the plan has no fight {fid}: " + (f"its fights are {ids}" if ids else "it has none")
                         + (". An unplanned fight avoided pays nothing" if outcome == "bypassed" else ""))
    if fid in s["moments_paid_this_episode"]:
        raise ValueError(f"planned fight {fid} has already been paid this episode: a planned fight pays once, "
                         "whatever the outcome. If it was driven off, its held half is paid by award --kind held "
                         "--foe '<the name>' --outcome killed, captured or peace, once that foe is dealt with")
    s["moments_paid_this_episode"] = s["moments_paid_this_episode"] + [fid]
    mark = {"field": f"planned fight {fid}, episode {s['episode']}", "before": "-", "after": HOW[outcome]}
    return f, found["weight"], mark


def _fight(s: dict, amount, weight, outcome, foe, limits, plan=None, fight=None, group=None) -> dict:
    if amount is None and outcome != "bypassed":
        raise ValueError("award --kind fight needs --amount")
    if outcome == "lost":
        raise ValueError("a lost fight pays nothing: give it no award")
    if outcome not in FIGHT_OUTCOMES:
        raise ValueError(f"award --kind fight needs --outcome: {', '.join(FIGHT_OUTCOMES)} (a lost fight pays nothing)")
    marks = []
    if group is not None:                # a dungeon's group got past: never fought, so its own experience and weight
        if plan is not None or fight is not None or amount is not None:
            raise ValueError("award --group takes no --plan, --fight or --amount: the dungeon gives the group's "
                             "experience")
        if weight is not None and weight != group["weight"]:
            raise ValueError(f"a group got past is divided by the weight its dungeon was drawn for, "
                             f"{group['weight']:g}: --weight {weight:g} is refused. Leave --weight out")
        amount, weight = group["amount"], group["weight"]
        marks = [{"field": f"dungeon group {group['letter']}, episode {s['episode']}", "before": "-",
                  "after": HOW[outcome]}]
    elif outcome == "bypassed" or plan is not None or fight is not None:
        f, drawn, mark = _planned_fight(s, plan, fight, outcome)
        marks = [mark]
        if outcome == "bypassed":  # never fought, so never sized: the plan's experience at the plan's weight
            if amount is not None:
                raise ValueError("award --kind fight --outcome bypassed takes no --amount: the plan gives the fight's "
                                 "experience")
            if weight is not None and weight != drawn:
                raise ValueError(f"a fight got past is divided by the weight its plan was drawn for, {drawn:g}: "
                                 f"--weight {weight:g} is refused. Leave --weight out")
            amount, weight = sum(e["xp"] for e in f["enemies"]), drawn
    weight = 1 if weight is None else weight
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount < 0:
        raise ValueError("a fight's amount is its experience, a number of 0 or more")
    tags = _limits(limits)
    name = None if foe is None else _name(foe)
    s["owed"] = [dict(o) for o in s["owed"]]
    total = int(amount // weight)
    if outcome == "won":
        held = _take_held(s, name) if name else None
        note = "" if not held else f"this pays the {held['amount']} held under {held['name']} too"
        return _result(s, total + (held["amount"] if held else 0), note, "fight", marks, owed_changed=bool(held))
    if outcome == "driven-off" and MERCY in tags:
        return _result(s, total, "mercy is this hero's way: a foe driven off pays in full", "fight", marks)
    if name is None:
        raise ValueError(f"a fight {outcome} holds half its pay under the foe's name: give --foe")
    now = total // 2
    if total - now == 0:  # a fight that pays nothing holds nothing: an owed amount is always above 0
        return _result(s, 0, "this fight pays no experience, so nothing is held", "fight", marks)
    _hold(s, name, total - now)
    return _result(s, now, f"{total - now} is held under {name}, paid once {name} is killed, captured or makes peace "
                           "(award --kind held)", "fight", marks, owed_changed=True)


def _held(s: dict, foe, outcome) -> dict:
    if outcome not in HELD_OUTCOMES:
        raise ValueError("award --kind held needs --outcome: how the foe was dealt with, killed, captured or peace. "
                         "Chasing a foe pays nothing")
    name = _name(foe)
    s["owed"] = [dict(o) for o in s["owed"]]
    held = _take_held(s, name)
    if held is None:
        names = ", ".join(o["name"] for o in s["owed"])
        raise ValueError(f"no experience is held under {name!r}: " + (f"it is held under {names}" if names
                                                                        else "none is held"))
    return _result(s, held["amount"], f"the half held under {held['name']} is paid: {outcome}", "fight",
                   owed_changed=True)


def _result(s: dict, paid: int, note: str, sort: str, more: list = (), owed_changed: bool = False) -> dict:
    s = dict(s)
    before = s["total"]
    s["total"] += paid
    if sort == "thread":
        s["threads_paid_this_episode"] += 1 if paid else 0
    elif sort == "fight":
        s["fights_paid_this_episode"] += paid
    else:
        s["paid_this_episode"] += paid
    lvl = s["level"]
    earned = range(max(lvl, level_for(before)) + 1, level_for(s["total"]) + 1)
    changes = ([{"field": "xp", "before": before, "after": s["total"]}] if paid else []) + list(more)
    out = {"paid": paid, "new_total": s["total"], "line": _line(paid, s["total"], lvl),
           "level_line": "\n".join(EARNED.format(n) for n in earned), "xp_row": row_phrase(s["total"], lvl),
           "note": note, "changes": changes, "state": s}
    if owed_changed:
        out["set"] = {"owed": s["owed"]}
    return out


# ---------------------------------------------------------------- the long rest

def rest(state: dict, level: int = None, companions: list = None) -> dict:
    """A long rest: the only thing that raises the level in effect. Every level waiting takes hold, one line each,
    and each companion given is toughened once for each. With none waiting, nothing changes."""
    if not isinstance(state, dict):
        raise ValueError("state must be a JSON object")
    if companions is not None and not (isinstance(companions, list) and all(isinstance(c, dict) for c in companions)):
        raise ValueError("each --companion is a JSON object of the companion's numbers")
    lvl = in_effect(state, level)
    total = state.get("total", 0)
    if not _whole(total) or total < 0:
        raise ValueError("the record's total must be a whole number, 0 or more")
    s = {**state, "level": lvl}
    w = waiting(total, lvl)
    companions = list(companions or [])
    if not w:
        return {"state": s, "gains": False, "levels": [], "level_line": "", "changes": [], "companions": companions,
                "xp_row": row_phrase(total, lvl), "note": f"No level is waiting: {standing(total, lvl)}. Nothing changes."}
    for n in w:
        companions = [fights.toughen(c, n) for c in companions]
    s["level"] = w[-1]
    return {"state": s, "gains": True, "levels": w, "level_line": "\n".join(TAKES_HOLD.format(n) for n in w),
            "changes": [{"field": "level", "before": lvl, "after": w[-1]}], "companions": companions,
            "xp_row": row_phrase(total, w[-1]), "note": ""}


# ---------------------------------------------------------------- command-line entry points

def carry_command(level: int, episode: int, paid_this_episode: int, plan: str = None) -> dict:
    import worldturn
    opening = None if plan is None else worldturn.is_opening(plan)
    return {"carry": carry(level, episode, paid_this_episode, opening)}


def award_command(state: dict, kind: str, amount, level: int, weight: float = None, **more) -> dict:
    """`amount` arrives as text from the command line: a whole number, a rung, or None when it was left out."""
    if amount is not None and amount.lstrip("-").isdigit():
        amount = int(amount)
    return award(state, kind, amount, level, weight, **more)
