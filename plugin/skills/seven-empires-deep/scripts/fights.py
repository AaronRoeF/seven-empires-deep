"""Fights: sizing, stakes, what a lost fight costs, breaking off, death saves, companions.

Every number is read from data/rules.json (rules sheet sections 5 to 9 and 11).
"""
import dice
import rules


def _sizes() -> list:
    return rules.data()["sizes"]


def _size_index(size: str) -> int:
    sizes = _sizes()
    if size not in sizes:
        raise ValueError(f"size must be one of {', '.join(sizes)}: {size!r}")
    return sizes.index(size)


def weight(hero_hp: int, companions_hp: list) -> float:
    """The hero weighs 1; a companion weighs 1 at two-thirds of the hero's hit points or more, else a half."""
    if not _number(hero_hp) or hero_hp <= 0:
        raise ValueError("the hero's hit points must be a number above 0")
    if not isinstance(companions_hp, list) or not all(_number(h) and h > 0 for h in companions_hp):
        raise ValueError("companion hit points must be a list of numbers above 0")
    num, den = rules.data()["fight_limits"]["companion_full_weight_fraction"]
    return 1 + sum(1 if hp * den >= hero_hp * num else 0.5 for hp in companions_hp)


def budget(level: int, weight: float, size: str) -> int:
    """The SRD's budget per character at this level and size, times the side's weight, truncated to whole."""
    _size_index(size)
    row = rules.pick(rules.data()["xp"]["budget_per_character"], str(level), "level")
    return int(row[size] * weight)


def _enemy_xp(enemy: dict) -> int:
    if "xp" in enemy:
        return int(enemy["xp"])
    cr = enemy["cr"]
    key = {0.125: "1/8", 0.25: "1/4", 0.5: "1/2"}.get(cr, str(int(cr)) if float(cr).is_integer() else str(cr))
    return rules.pick(rules.data()["xp"]["by_challenge_rating"], key, "challenge rating")


def staked(setting: str, effective_size: str, named: bool, lone_low_level: bool) -> bool:
    """Is death staked? What each setting means is in rules.json under `stakes`."""
    st = rules.data()["stakes"]
    mode = rules.pick(st["by_setting"], setting, "setting")
    if mode != "high-or-named":
        return mode == "always"
    if named or effective_size == st["high_size"]:
        return True
    return lone_low_level and effective_size == st["lone_low_level_staked_size"]


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _validate_enemies(enemies) -> None:
    if not isinstance(enemies, list) or not enemies:
        raise ValueError("enemies must be a non-empty list")
    for i, e in enumerate(enemies, 1):
        if not isinstance(e, dict) or not _number(e.get("cr")):
            raise ValueError(f"enemy {i} needs a numeric cr (challenge rating)")
        if "xp" in e and not _number(e["xp"]):
            raise ValueError(f"enemy {i} has an xp that is not a number")


def check(level: int, weight: float, characters: int, size: str, enemies: list, setting: str = "standard") -> dict:
    """Check a fight against the sheet's limits. `staked` is read on the setting given (Standard unless said)."""
    _validate_enemies(enemies)
    lim = rules.data()["fight_limits"]
    sizes = _sizes()
    problems = []
    lone = characters == 1
    bump = lim["turn_takers_rungs_harder"] if lone and any(e.get("takes_turns") for e in enemies) else 0
    effective = sizes[min(_size_index(size) + bump, len(sizes) - 1)]
    if len(enemies) > lim["enemies_per_character"] * characters:
        problems.append(f"{len(enemies)} enemies is more than {lim['enemies_per_character']} for each of {characters} character(s)")
    for e in enemies:
        if e["cr"] > level:
            problems.append(f"challenge rating {e['cr']} is above the hero's level {level}")
    spend, cap = sum(_enemy_xp(e) for e in enemies), budget(level, weight, size)
    if spend > cap:
        problems.append(f"the enemies cost {spend} experience, over the {size} budget of {cap}")
    lone_low = lone and level <= lim["lone_hero_max_level"]
    if lone_low and effective == lim["lone_hero_forbidden_size"]:
        problems.append(f"a lone hero at level {level} meets no {effective} fights")
    floor = int(cap * lim["min_share_of_budget"])
    if spend < floor:
        i = _size_index(size)
        advice = f"call it a {sizes[i - 1]} fight or add enemies" if i else "add enemies"
        problems.append(f"these enemies are worth less than half a {size} fight ({spend} of {cap}); {advice}")
    named = any(e.get("named") for e in enemies)
    return {"ok": not problems, "problems": problems, "effective_size": effective, "spend": spend, "budget": cap,
            "staked": staked(setting, effective, named, lone_low)}


def size_command(level: int, hero_hp: int, companions_hp: list, size: str, enemies: list, setting: str = "standard") -> dict:
    w = weight(hero_hp, companions_hp)
    characters = 1 + len(companions_hp)
    return {"level": level, "weight": w, "characters": characters, "size": size,
            **check(level, w, characters, size, enemies, setting)}


def _step_cost(cost: str, takes_prisoners: bool, has_companion: bool, worst_named: str) -> str:
    """Read a cost the way the sheet says, then no worse than the stake that was named."""
    d = rules.data()["defeat"]
    order = rules.data()["severity"]
    cap = order.index(rules.pick({c: c for c in order}, worst_named, "worst named cost"))
    while True:
        before = cost
        if cost == order[0] and not takes_prisoners:
            cost = d["no_prisoners_reads_as"]
        if cost == order[1] and not has_companion:
            cost = d["no_companion_reads_as"]
        if order.index(cost) < cap:
            cost = order[cap]
        if cost == before:
            return cost


def defeat(column: str, takes_prisoners: bool, has_companion: bool, worst_named: str, rng=None) -> dict:
    """What a lost fight costs: one shown d10, read in the column that fits."""
    d = rules.data()["defeat"]
    rows = rules.pick(d["columns"], column, "column")
    res = dice.roll(d["die"], rng)
    res["label"] = d["label"]
    line = dice.roll_line(res, d["label"])
    cost = next(c for lo, hi, c in rows if lo <= res["total"] <= hi)
    return {"column": column, "roll": res["total"], "cost": _step_cost(cost, takes_prisoners, has_companion, worst_named),
            "line": line, "world_clock": True}


def break_off_rung(enemies_in_zone: int, way_out: bool, faster_enemy: bool) -> str:
    b = rules.data()["break_off"]
    if enemies_in_zone < 0:
        raise ValueError("enemies in the zone cannot be negative")
    if enemies_in_zone == 0:
        return b["no_enemy_in_zone"]
    if not way_out or faster_enemy:
        return b["blocked_or_outrun"]
    return b["otherwise"]


def break_off_command(enemies_in_zone: int, no_way_out: bool, faster_enemy: bool) -> dict:
    rung = break_off_rung(enemies_in_zone, not no_way_out, faster_enemy)
    return {"rung": rung, "target": rules.target(rung)}


def death_saves(successes: int, failures: int, rng=None) -> dict:
    """Roll death saves to a conclusion. A natural 1 is two failures; a natural 20 is up at 1 hit point."""
    s = rules.data()["death_save"]
    if not (0 <= successes < s["needed"] and 0 <= failures < s["needed"]):
        raise ValueError(f"tallies must each be 0 to {s['needed'] - 1}")
    lines = []
    while True:
        res = dice.d20_test(0, s["success_at"], s["label"], rng=rng)
        lines.append(res["line"])
        if res["natural"] == "high":
            return {"lines": lines, "outcome": "up at 1", "successes": successes, "failures": failures}
        if res["natural"] == "low":
            failures += s["natural_one_failures"]
        elif res["success"]:
            successes += 1
        else:
            failures += 1
        if failures >= s["needed"]:
            return {"lines": lines, "outcome": "dead", "successes": successes, "failures": failures}
        if successes >= s["needed"]:
            return {"lines": lines, "outcome": "stable", "successes": successes, "failures": failures}


def _prof(level: int) -> int:
    return rules.pick({r["level"]: r["prof"] for r in rules.data()["xp"]["levels"]}, level, "level")


def toughen(companion: dict, hero_level: int) -> dict:
    """A companion's step for the hero reaching `hero_level` (rules sheet section 11).

    Gains one hit die in hit points (the die's average plus the Constitution modifier), on `hp` and on
    `hp max` when it is there, takes the
    hero's new proficiency bonus (raising `attack_bonus` and every number in `saves` by the
    difference), and makes the main attack once more at the levels the table lists.
    """
    c = dict(companion)
    cfg = rules.data()["companion"]
    missing = [k for k in cfg["required"] if not _number(c.get(k))]
    if missing:
        raise ValueError(f"the companion needs numbers for: {', '.join(missing)}")
    if cfg["hit_die_gain"] != "average":
        raise ValueError(f"unknown hit die gain: {cfg['hit_die_gain']!r}")
    gain_hp = max(1, dice.average(c["hit_die"]) + c["con_mod"])
    c["hp"] += gain_hp
    if _number(c.get("hp max")):
        c["hp max"] += gain_hp  # the maximum rises with the hit points; a companion with none gets none
    gain = _prof(hero_level) - c["prof"]
    c["prof"] += gain
    if "attack_bonus" in c:
        c["attack_bonus"] += gain
    if "saves" in c:
        c["saves"] = {k: v + gain for k, v in c["saves"].items()}
    if hero_level in rules.data()["companion"]["extra_attack_levels"]:
        c["attacks"] += 1
    return c


def toughen_command(companion: dict, hero_level: int) -> dict:
    return {"level": hero_level, "companion": toughen(companion, hero_level)}
