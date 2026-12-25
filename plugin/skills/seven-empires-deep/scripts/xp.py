"""Experience: the episode budget and ceiling, awards, and levels (rules sheet section 10)."""
import rules


def _x() -> dict:
    return rules.data()["xp"]


def level_for(total: int) -> int:
    """The SRD's Character Advancement table: the highest level whose threshold the total has reached."""
    return max(r["level"] for r in _x()["levels"] if total >= r["xp"])


def next_level_xp(level: int):
    """The experience that reaches the level after this one, or None at the top of the table."""
    return next((r["xp"] for r in _x()["levels"] if r["level"] == level + 1), None)


def _threshold(level: int) -> int:
    return next(r["xp"] for r in _x()["levels"] if r["level"] == level)


def _table(level: int, rung: str) -> int:
    row = rules.pick(_x()["budget_per_character"], str(level), "level")
    return rules.pick(row, rung, "rung")


def budget(level: int, episode: int) -> int:
    """What an episode's story pays: episode 1 is fixed; later, a multiple of the Moderate figure at the hero's level.
    Fights are not in it: they always pay (Aaron, 2026-12-22: "Cap the story xp. Not battles.")."""
    if episode == 1:
        return _x()["episode_one"]["total"]
    return _x()["budget_multiple_of_moderate"] * _table(level, "moderate")


def ceiling(level: int, episode: int, scenes_played: int) -> int:
    """What planned moments may pay in one episode so far."""
    steps = _x()["ceiling_by_scene"]
    share = 0 if scenes_played < 1 else steps[str(min(scenes_played, max(map(int, steps))))]
    return int(budget(level, episode) * share)


def carry(level: int, episode: int, paid_this_episode: int) -> int:
    """The shortfall against the episode's budget, to be made up in richer planned moments: 0 up to one budget."""
    full = budget(level, episode)
    return max(0, min(full, full - paid_this_episode))


def _line(paid: int, total: int) -> str:
    level = level_for(total)
    top = max(r["level"] for r in _x()["levels"])
    tail = f"{total:,}, top level" if level == top else f"{total:,} of {_threshold(level + 1):,} to level {level + 1}"
    return f"+{paid:,} experience ({tail})"


def award(state: dict, kind: str, amount_or_rung, level: int, weight: float = 1) -> dict:
    """Pay experience. Returns paid, new_total, line, note and the new `state`.

    kind "fight": amount is the enemies' experience, paid divided by `weight`. "planned" and
    "thread": amount is a rung (low, moderate, high) read at `level`. "opening-scene": episode 1 only; with no
    amount (None) it pays its fixed share, episode_one.per_scene, and with "last", the fourth scene's, whatever is
    left of episode 1's total, so the hero always ends the episode at level 2. Any other kind needs its amount.
    A fight pays in full in any scene of any episode, and is no part of the story's ceiling.
    Whether a thread was opened by a plan or a lost fight in an earlier episode is the caller's to know.
    """
    if not isinstance(state, dict):
        raise ValueError("state must be a JSON object")
    s = {"total": 0, "episode": 1, "scenes_played": 0, "paid_this_episode": 0, "threads_paid_this_episode": 0,
         "fights_paid_this_episode": 0, **state}
    kinds = ("fight", "planned", "thread", "opening-scene")
    if kind not in kinds:
        raise ValueError(f"kind must be one of {', '.join(kinds)}: {kind!r}")
    if amount_or_rung is None and kind != "opening-scene":
        raise ValueError(f"award --kind {kind} needs --amount")
    if not (isinstance(weight, (int, float)) and weight > 0):
        raise ValueError("weight must be a number above 0")
    note = ""
    ep1 = _x()["episode_one"]
    if kind == "fight":
        if isinstance(amount_or_rung, bool) or not isinstance(amount_or_rung, (int, float)) or amount_or_rung < 0:
            raise ValueError("a fight's amount is its experience, a number of 0 or more")
    elif kind in ("planned", "thread"):
        _table(level, amount_or_rung)
    if kind == "fight":
        return _result(s, int(amount_or_rung // weight), "", "fight")
    if s["episode"] == 1 and kind == "thread":
        raise ValueError("a thread pays only in an episode after the one that opened it: episode 1 has none")
    # episode 1's planned moments pay up to its total, less one scene's share kept for the last scene
    cap = (budget(level, 1) - ep1["per_scene"] if s["episode"] == 1
           else ceiling(level, s["episode"], s["scenes_played"]))
    outside = kind == "thread"
    if kind == "opening-scene":
        if s["episode"] != 1:
            raise ValueError("opening scenes pay only in episode 1")
        if amount_or_rung not in (None, ep1["per_scene"], "last"):
            raise ValueError(f"an opening scene pays {ep1['per_scene']}, and the last the rest of episode 1's total")
        want = room = ep1["per_scene"]
        if amount_or_rung == "last":  # what is left to the total, fights counted; never less than a scene's share
            want = room = max(ep1["per_scene"], budget(level, 1) - s["paid_this_episode"]
                              - s["fights_paid_this_episode"])
    else:
        want = _table(level, amount_or_rung)
        room = cap - s["paid_this_episode"]
        if outside:
            room = want if s["threads_paid_this_episode"] < _x()["threads_per_episode"] else 0
            if room == 0:
                note = f"{_x()['threads_per_episode']} threads have already paid this episode"
        elif room < want:
            note = (f"the story's ceiling for this episode so far is {cap} and {s['paid_this_episode']} is paid, "
                    + ("so this pays nothing" if room <= 0 else f"so this pays {room} of {want}"))
    return _result(s, max(0, min(want, room)), note, "thread" if outside else "story")


def _result(s: dict, paid: int, note: str, sort: str = "story") -> dict:
    s = dict(s)
    s["total"] += paid
    if sort == "thread":
        s["threads_paid_this_episode"] += 1 if paid else 0
    elif sort == "fight":
        s["fights_paid_this_episode"] += paid
    else:
        s["paid_this_episode"] += paid
    line = _line(paid, s["total"])
    if level_for(s["total"]) > level_for(s["total"] - paid):
        line += f". Level {level_for(s['total'])} reached"
    return {"paid": paid, "new_total": s["total"], "line": line, "note": note, "state": s}


def carry_command(level: int, episode: int, paid_this_episode: int) -> dict:
    return {"carry": carry(level, episode, paid_this_episode)}


def award_command(state: dict, kind: str, amount, level: int, weight: float = 1) -> dict:
    """`amount` arrives as text from the command line: a whole number, a rung, or None when it was left out."""
    if amount is not None and amount.lstrip("-").isdigit():
        amount = int(amount)
    return award(state, kind, amount, level, weight)
