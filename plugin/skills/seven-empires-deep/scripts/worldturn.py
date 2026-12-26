"""The world's turn: an episode's plan drawn from tables, the twist check and the journey.

A plan is drawn once, before an episode, and stored as a short reference (`ref`). `read_plan` rebuilds the
same plan from the reference alone, so a new chat mid-episode gets the same culprit and twist.

TABLE ROW SHAPES (data/tables.json). Task 9 fills the tables with real rows and keeps these shapes.
Row numbers are 1-based positions in a table's list, and a reference stores only numbers.

  problems, culprits, twists, moments, vow_moments, journey
      {"text": str}
  fights
      {"size": "low" | "moderate" | "high",       # the size the row is written for (a name in rules.json "sizes")
       "ground": str,                             # where it happens
       "aim": str,                                # what the enemies want
       "takes_prisoners": bool,                   # what the aim means for a lost fight
       "creatures": [{"name": str, "cr": number, "xp": int, "takes_turns": bool, "named": bool}],
       "from_level": int}                         # optional, 1 when absent: the lowest level the world bands it at
      A row is drawn only at from_level or above, and only when fights.check passes it at the hero's level
      and weight.
  gold
      {"text": str, "per_level": int}             # the figure is per_level times the hero's level
  lasting_steps
      {"kind": "item" | "standing" | "bond" | "mark", "text": str,
       "name": str,                               # item rows only: the magic item's heading in reference/rules,
                                                  # all the rumour on Start here says of it, with its rarity
       "concerns": str,                           # whom it concerns; the lead card shows this and the kind
       "rarity": "common" | "uncommon" | "rare" | null}     # rare is never drawn before rules.json plan.rare_item_min_level
  hugh_steps
      {"steps": [str]}                            # one ladder of steps for the campaign
  hugh_wants
      {"label": str}                              # the label of an entry in sealed.json; the text is never here
  opening
      {"problem": int, "culprits": [6 ints],      # the stolen stones: one problem; the takers in the piece's d6 order
       "episodes": [{"level": int, "twist": int, "fights": [[int, size], ...], "moments": [[int, rung], ...],
                     "gold": int, "lasting": int}, x3]}
      Episodes 1 to 3 are fixed, not drawn. The rows they name followed each table's drawable rows at 0.6.0 and are never drawn;
      rows added since come after them, and are drawn (the fights from row 48 open at level 6 or later).

REFERENCE FORM (letters, digits, dots and hyphens only):
  L2W10.P3.C7.T2.F4-low.F9-mod.M2-mod.M5-hard.V3-hard.G3.L2.Sw14.K150
  header level and weight x 10 | problem | culprit | twist | fights (row-size) | moments (row-rung)
  | the vow moment, if any | gold row | lasting step row | book slot (category letter, row) | carry spent
The header is the one segment of the form L<digits>W<digits>; the lasting step is L<digits> alone.
"""
import json
import math
import re
from functools import lru_cache
from pathlib import Path

import dice
import fights
import rules
import xp

TABLES = Path(__file__).resolve().parent / "data" / "tables.json"


@lru_cache(maxsize=1)
def tables() -> dict:
    return json.loads(TABLES.read_text(encoding="utf-8"))


def _cfg() -> dict:
    return rules.data()["plan"]


def _row(table: str, number: int) -> dict:
    rows = tables()[table]
    if not 1 <= number <= len(rows):
        raise ValueError(f"row {number} is not in the {table} table")
    return rows[number - 1]


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _abbrev(word: str) -> str:
    return rules.pick(_cfg()["abbrev"], word, "name")


def _unabbrev(short: str, allowed: list) -> str:
    for word in allowed:
        if _abbrev(word) == short:
            return word
    raise ValueError(f"{short!r} is not one of {', '.join(_abbrev(w) for w in allowed)}")


def _characters(weight: float) -> int:
    """Each companion weighs a half or a whole, so the head count is the weight rounded up."""
    return math.ceil(weight)


def _pay(level: int, rung: str) -> int:
    """What a planned moment at this difficulty pays, from the experience table at the hero's level."""
    pay_rung = rules.pick(_cfg()["moment_pay"], rung, "rung")
    return rules.pick(rules.pick(rules.data()["xp"]["budget_per_character"], str(level), "level"), pay_rung, "rung")


# ---- building a plan from its parts (the one place a plan is made, so a drawn plan and a read one agree) ----

def _build(c: dict) -> dict:
    level, weight = c["level"], c["weight10"] / 10
    fight_list = []
    for row, size in c["fights"]:
        r = _row("fights", row)
        if r["size"] != size:
            raise ValueError(f"fight row {row} is a {r['size']} fight, not {size}")
        fight_list.append({
            "row": row, "size": size, "ground": r["ground"], "aim": r["aim"],
            "takes_prisoners": r["takes_prisoners"], "enemies": r["creatures"],
            "check": fights.check(level, weight, _characters(weight), size, r["creatures"]),
        })
    moments = [{"id": f"M{row}", "row": row, "text": _row("moments", row)["text"], "rung": rung,
                "pay": rules.pick(_cfg()["moment_pay"], rung, "rung")} for row, rung in c["moments"]]
    vow = [{"id": f"V{row}", "row": row, "text": _row("vow_moments", row)["text"], "rung": rung,
            "pay": rules.pick(_cfg()["moment_pay"], rung, "rung")} for row, rung in c["vow"]]
    gold = _row("gold", c["gold"])
    step = dict(_row("lasting_steps", c["lasting"]), row=c["lasting"])
    slots = [{"category": cat, "row": row} for cat, row in c["slot"]]
    return {
        "level": level, "weight": weight,
        "problem": _row("problems", c["problem"])["text"], "culprit": _row("culprits", c["culprit"])["text"],
        "twist": _row("twists", c["twist"])["text"],
        "fights": fight_list, "moments": moments, "vow_cost": vow,
        "gold": {"row": c["gold"], "text": gold["text"], "amount": gold["per_level"] * level},
        "lasting_step": step, "book_slots": slots, "carry_spent": c["carry"],
        "rows": {"problem": c["problem"], "culprit": c["culprit"], "twist": c["twist"]},
    }


def _encode(c: dict) -> str:
    cats = _cfg()["book_categories"]
    parts = [f"L{c['level']}W{c['weight10']}", f"P{c['problem']}", f"C{c['culprit']}", f"T{c['twist']}"]
    parts += [f"F{row}-{_abbrev(size)}" for row, size in c["fights"]]
    parts += [f"M{row}-{_abbrev(rung)}" for row, rung in c["moments"]]
    parts += [f"V{row}-{_abbrev(rung)}" for row, rung in c["vow"]]
    parts += [f"G{c['gold']}", f"L{c['lasting']}"]
    parts += [f"S{cats[cat]}{row}" for cat, row in c["slot"]]
    parts.append(f"K{c['carry']}")
    return ".".join(parts)


def _decode(ref: str) -> dict:
    if not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9.\-]+", ref):
        raise ValueError(f"not a plan reference: {ref!r}")
    cfg = _cfg()
    cats = {v: k for k, v in cfg["book_categories"].items()}
    ladder = list(rules.data()["ladder"])
    c = {"fights": [], "moments": [], "vow": [], "slot": []}
    segments = ref.split(".")
    m = re.fullmatch(r"L([1-9]\d*)W([1-9]\d*)", segments[0])
    if not m:
        raise ValueError(f"a plan reference starts with its level and weight, like L2W10: {ref!r}")
    c["level"], c["weight10"] = int(m.group(1)), int(m.group(2))
    singles = {"P": "problem", "C": "culprit", "T": "twist", "G": "gold", "L": "lasting", "K": "carry"}
    for seg in segments[1:]:
        if m := re.fullmatch(r"([PCTGL])([1-9]\d*)|(K)(0|[1-9]\d*)", seg):
            letter, num = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            m = (letter, num)
            if singles[m[0]] in c:
                raise ValueError(f"{seg!r} appears twice in the plan reference")
            c[singles[m[0]]] = int(m[1])
        elif m := re.fullmatch(r"F([1-9]\d*)-([a-z]+)", seg):
            c["fights"].append((int(m.group(1)), _unabbrev(m.group(2), rules.data()["sizes"])))
        elif m := re.fullmatch(r"M([1-9]\d*)-([a-z]+)", seg):
            c["moments"].append((int(m.group(1)), _unabbrev(m.group(2), ladder)))
        elif m := re.fullmatch(r"V([1-9]\d*)-([a-z]+)", seg):
            c["vow"].append((int(m.group(1)), _unabbrev(m.group(2), ladder)))
        elif m := re.fullmatch(r"S([a-z])([1-9]\d*)", seg):
            if m.group(1) not in cats:
                raise ValueError(f"{seg!r} names no book category")
            c["slot"].append((cats[m.group(1)], int(m.group(2))))
        else:
            raise ValueError(f"{seg!r} is not part of a plan reference")
    missing = [k for k in singles.values() if k not in c]
    if missing or not c["fights"] or not c["moments"] or len(c["vow"]) > 1 or len(c["slot"]) > 1:
        raise ValueError(f"the plan reference is incomplete or has too many parts: {ref!r}")
    _check_parts(c, ref)
    return c


def _check_parts(c: dict, ref: str) -> None:
    """A reference comes from a stored book, so it is checked as a plan before it is believed."""
    rules.pick(rules.data()["xp"]["budget_per_character"], str(c["level"]), "level")
    for name, rows in (("fight", [r for r, _ in c["fights"]]), ("moment", [r for r, _ in c["moments"]])):
        if len(set(rows)) != len(rows):
            raise ValueError(f"the plan reference uses the same {name} row twice: {ref!r}")
    ladder = list(rules.data()["ladder"])
    top = ladder.index(_cfg()["carry_max_rung"])
    room = sum(max(0, _pay(c["level"], ladder[top]) - _pay(c["level"], ladder[0])) for _ in c["moments"])
    if c["carry"] > room:
        raise ValueError(f"the carry in the plan reference is more than its moments could have spent: {ref!r}")


def read_plan(ref: str) -> dict:
    """The same plan, from its reference alone."""
    return _build(_decode(ref))


# ---- the opening: episodes 1 to 3, fixed ----

def opening_rows() -> dict:
    """Table name to the row numbers the opening reserves; a drawn plan never uses them."""
    o = tables()["opening"]
    eps = o["episodes"]
    return {"problems": {o["problem"]}, "culprits": set(o["culprits"]),
            "twists": {e["twist"] for e in eps},
            "fights": {row for e in eps for row, _ in e["fights"]},
            "moments": {row for e in eps for row, _ in e["moments"]},
            "gold": {e["gold"] for e in eps},
            "lasting_steps": {e["lasting"] for e in eps}}


def is_opening(plan) -> bool:
    """Whether a plan (its reference, or as read) is one of the opening's episodes: they alone use the opening's
    problem, which a drawn plan never draws (opening_rows). A book begun with a hero brought in plays none."""
    problem = (_decode(plan)["problem"] if isinstance(plan, str)
               else (plan.get("rows") or {}).get("problem") if isinstance(plan, dict) else None)
    return problem in opening_rows()["problems"]


def _check_weight(weight) -> None:
    if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
        raise ValueError("weight must be a number above 0")


def opening_plans(taker: int, weight: float) -> list:
    """The three opening episodes for this taker (a d6, 1 to 6, the stolen-stones piece's order) and party weight.

    Each is {"episode", "ref", "plan"}: the episode's level, the opening problem, this taker as culprit, the episode's
    twist, moments, gold and lasting step, and the first of its fights banded at its level that the sheet's limits
    pass at this weight.
    """
    if not _is_int(taker) or not 1 <= taker <= 6:
        raise ValueError("the taker is a d6, 1 to 6")
    _check_weight(weight)
    o = tables()["opening"]
    weight10 = round(weight * 10)
    w = weight10 / 10
    out = []
    for e, ep in enumerate(o["episodes"], 1):
        level = ep["level"]
        fit = next(((row, size) for row, size in ep["fights"]
                    if _row("fights", row).get("from_level", 1) <= level
                    and fights.check(level, w, _characters(w), size, _row("fights", row)["creatures"])["ok"]), None)
        if fit is None:
            raise ValueError(f"no opening fight fits episode {e} at weight {weight}")
        c = {"level": level, "weight10": weight10, "problem": o["problem"], "culprit": o["culprits"][taker - 1],
             "twist": ep["twist"], "fights": [fit], "moments": [(row, rung) for row, rung in ep["moments"]],
             "vow": [], "gold": ep["gold"], "lasting": ep["lasting"], "slot": [], "carry": 0}
        out.append({"episode": e, "ref": _encode(c), "plan": _build(c)})
    return out


# ---- drawing ----

def _free(table: str) -> list:
    """The row numbers of a table a plan may draw: every row the opening does not reserve."""
    reserved = opening_rows().get(table, set())
    return [i for i in range(1, len(tables()[table]) + 1) if i not in reserved]


def _take(rows: list, rng):
    """Draw one of rows and remove it, so a plan never draws the same row twice."""
    return rows.pop(dice.draw(len(rows), rng))


def _check_book_rows(book_rows) -> dict:
    cats = _cfg()["book_categories"]
    if not isinstance(book_rows, dict) or set(book_rows) - set(cats):
        raise ValueError(f"book_rows must be an object with some of: {', '.join(cats)}")
    for cat, rows in book_rows.items():
        if not isinstance(rows, list) or not all(_is_int(r) and r >= 1 for r in rows):
            raise ValueError(f"{cat} must be a list of row numbers, 1 or more")
    return book_rows


def _enrich(level: int, moments: list, allowance: int) -> tuple:
    """Spend a carried shortfall by raising planned moments one rung at a time; returns (moments, spent)."""
    ladder = list(rules.data()["ladder"])
    top = ladder.index(_cfg()["carry_max_rung"])
    moments, spent, moved = list(moments), 0, True
    while moved:
        moved = False
        for i, (row, rung) in enumerate(moments):
            at = ladder.index(rung)
            if at >= top:
                continue
            cost = _pay(level, ladder[at + 1]) - _pay(level, rung)
            if spent + cost <= allowance:
                moments[i], spent, moved = (row, ladder[at + 1]), spent + cost, True
    return moments, spent


def draw_plan(level: int, weight: float, episode: int, book_rows: dict, carry: int, vow: str, rng) -> dict:
    """Draw an episode's plan. Returns {"ref", "plan"}.

    `carry` is the shortfall xp.carry reports; at most one episode's budget of it is spent, as richer planned
    moments. `vow` is none, taken (the plan always carries one vow moment) or tested (it sometimes does).
    No pick draws a row the opening reserves (opening_rows).
    """
    cfg = _cfg()
    rules.pick(rules.data()["xp"]["budget_per_character"], str(level), "level")
    _check_weight(weight)
    if not _is_int(episode) or episode < 1:
        raise ValueError("episode must be a whole number, 1 or more")
    if not _is_int(carry) or carry < 0:
        raise ValueError("carry must be a whole number, 0 or more")
    if vow not in cfg["vow_choices"]:
        raise ValueError(f"vow must be one of {', '.join(cfg['vow_choices'])}: {vow!r}")
    book_rows = _check_book_rows(book_rows)
    t = tables()
    c = {"level": level, "weight10": round(weight * 10)}
    for key, table in (("problem", "problems"), ("culprit", "culprits"), ("twist", "twists")):
        rows = _free(table)
        c[key] = rows[dice.draw(len(rows), rng)]

    # fights: only rows the world bands at this level or below, and the sheet's limits pass at this weight
    pool = [i for i in _free("fights")
            if t["fights"][i - 1].get("from_level", 1) <= level
            and fights.check(level, weight, _characters(weight), t["fights"][i - 1]["size"],
                            t["fights"][i - 1]["creatures"])["ok"]]
    if not pool:
        raise ValueError(f"no fight in the tables fits level {level} at weight {weight}")
    count = min(cfg["fights_per_plan"][dice.draw(len(cfg["fights_per_plan"]), rng)], len(pool))
    c["fights"] = []
    for _ in range(count):
        row = _take(pool, rng)
        c["fights"].append((row, t["fights"][row - 1]["size"]))

    # planned moments, richer by what an earlier episode fell short
    rungs = cfg["moment_rungs"]
    pool = _free("moments")
    n = cfg["moments_per_plan"][dice.draw(len(cfg["moments_per_plan"]), rng)]
    moments = [(_take(pool, rng), rungs[dice.draw(len(rungs), rng)]) for _ in range(n)]
    allowance = min(carry, xp.budget(level, episode))
    c["moments"], c["carry"] = _enrich(level, moments, allowance)

    # the vow's moment
    c["vow"] = []
    if vow == "taken" or (vow == "tested" and dice.one_in(cfg["vow_tested_one_in"], rng)):
        c["vow"] = [(dice.draw(len(t["vow_moments"]), rng) + 1, rungs[dice.draw(len(rungs), rng)])]

    gold = _free("gold")
    c["gold"] = gold[dice.draw(len(gold), rng)]
    allowed = [i for i in _free("lasting_steps")
               if not (t["lasting_steps"][i - 1].get("rarity") == "rare" and level < cfg["rare_item_min_level"])]
    c["lasting"] = _take(allowed, rng)

    kinds = [k for k in cfg["book_categories"] if book_rows.get(k)]
    c["slot"] = []
    if kinds:
        kind = kinds[dice.draw(len(kinds), rng)]
        c["slot"] = [(kind, book_rows[kind][dice.draw(len(book_rows[kind]), rng)])]
    return {"ref": _encode(c), "plan": _build(c)}


# ---- the three roads ----

ROADS = 3


def _offers_item(road: dict) -> bool:
    return road["plan"]["lasting_step"]["kind"] == "item"


def roads(level: int, weight: float, episode: int, keep: dict, rng, book_rows: dict = None, carry: int = 0,
          vow: str = "none") -> list:
    """The three roads, in order: each a {"ref", "plan"}. A road in `keep` (road number to its plan reference) stays
    as it is; the others are drawn, the carried shortfall going to the first of them only. One road always offers
    an item: while none does, the last road not kept is drawn again (100 tries)."""
    book_rows = {} if book_rows is None else book_rows
    drawn = [n for n in range(1, ROADS + 1) if n not in keep]
    kept = {n: {"ref": ref, "plan": read_plan(ref)} for n, ref in keep.items()}  # read before any die
    out = [kept[n] if n in kept else draw_plan(level, weight, episode, book_rows, carry if n == drawn[0] else 0,
                                               vow, rng)
           for n in range(1, ROADS + 1)]
    tries = 0
    while not any(_offers_item(r) for r in out):
        tries += 1
        if tries > 100 or not drawn:
            raise ValueError("no lead in the tables offers an item")
        last = drawn[-1]
        out[last - 1] = draw_plan(level, weight, episode, book_rows, carry if last == drawn[0] else 0, vow, rng)
    return out


# ---- the world's rolls ----

def twist(scene: int, already: bool, rng) -> dict:
    """The check as each scene opens: the chance rises every scene until the twist fires, and is certain by scene 6."""
    cfg = rules.data()["twist"]
    if not _is_int(scene) or scene < 1:
        raise ValueError("scene must be a whole number, 1 or more")
    if already:
        return {"log": [], "fires": False}
    r = dice.roll(cfg["die"], rng)["total"]
    return {"log": [dice.hidden_line(f"{rules.data()['clocks']['label']} {cfg['letter']}", r)],
            "fires": r <= cfg["start"] + cfg["step"] * (scene - 1)}


# What a road risks, in words the player is shown: how much fighting, from the number of fights, and how much
# danger, from the hardest moment's difficulty. No count and no rating reaches the telling (0.3.0). A book that
# already holds the older wording keeps it.
_DANGER = {"easy": "little danger", "moderate": "real danger", "hard": "grave danger", "formidable": "grave danger"}


def _fighting(n: int) -> str:
    return "no fighting expected" if n == 0 else "some fighting" if n == 1 else "much fighting"


def lead_card(plan: dict) -> dict:
    """What the player may see of a lead: the kind of lasting step and whom it concerns, never how; what it risks
    in words, never as counts or ratings."""
    step = plan["lasting_step"]
    concerns = step.get("concerns")
    ranks = list(rules.data()["ladder"])
    hardest = max((m["rung"] for m in plan.get("moments", [])), key=ranks.index, default=None)
    risks = f"{_fighting(len(plan.get('fights', [])))}, and {_DANGER.get(hardest, 'little danger')}"
    article = "an" if step["kind"][:1].lower() in "aeiou" else "a"
    return {"offers": f"{article} {step['kind']}" + (f", concerning {concerns}" if concerns else ""),
            "risks": risks, "cost_of_ignoring": plan.get("problem", "")}


def journey(rng, days: int = 0) -> dict:
    """A journey, behind the screen: one roll for its one event, then a road die for each day of `days`. A day the die
    brings a meeting gets a row of the meetings table (the owner, 2026-12-22: "use random encounters while players
    travel"). Gives `meetings`, each {"day", "meets"}: the day counted from setting out, never said as a number."""
    if not _is_int(days) or not 0 <= days <= 60:
        raise ValueError("days must be a whole number, from 0 to 60")
    cfg, rows = rules.data()["journey"], tables()["journey"]
    res = dice.roll(f"d{len(rows)}", rng)
    lines, meetings = [dice.roll_line(res, cfg["label"])], []
    for day in range(1, days + 1):
        road = dice.roll(cfg["road_die"], rng)
        lines.append(dice.roll_line(road, "Road die"))
        if road["total"] in cfg["meets_on"]:
            met = dice.roll(f"d{len(cfg['meetings'])}", rng)
            lines.append(dice.roll_line(met, "Met on the road"))
            meetings.append({"day": day, "meets": cfg["meetings"][met["total"] - 1]})
    return {"row": res["total"], "event": rows[res["total"] - 1]["text"], "meetings": meetings,
            **({"line": lines[0]} if len(lines) == 1 else {"lines": lines})}


# ---- command-line entry points ----

def read_plan_command(ref: str) -> dict:
    return {"ref": ref, "plan": read_plan(ref)}


def leads_command(ref: str) -> dict:
    return {"ref": ref, "card": lead_card(read_plan(ref))}
