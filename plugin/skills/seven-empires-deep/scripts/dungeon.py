"""Dungeons (0.7.0, task 9): a ruin the world names, explored room by room over more than one sitting.

A dungeon is drawn from one of this game's twelve patterns (data/dungeons.json), a ruin, the hero's level and weight,
and dice, and kept as a short reference, like `DF5W10.R0.P3.S4821`: D, then L (a lair, one level) or F (a full
dungeon, two or three), the level, the weight times ten, the ruin, the pattern and a seed. The reference rebuilds the
same dungeon every time: the layout is spread from the seed by this file's own generator, never Python's, so a
reference written in a book today rebuilds the same rooms on any Python. Every draw is checked, and drawn again
from the next seed when a check fails (`problems`).

What the hero has done there is the notes tab's Dungeon cell (`State`): the reference, then where the hero is, the
rooms seen, the ways taken, the groups' standing, and the Map tab's ids. `turn` moves the hero (`act`), and its save
writes the cell and the Map tab's rows (`map_members`). The dungeon itself is never written where the player can
read ahead: the Map holds only rooms the hero has seen.
"""
import json
import re
from collections import deque
from pathlib import Path

import dice
import fights
import herocard
import names
import rules

DATA = Path(__file__).resolve().parent / "data" / "dungeons.json"
TABLES = Path(__file__).resolve().parent / "data" / "tables.json"
_CACHE = {}
NOTHING = "Nothing was rolled"

REF = re.compile(r"D(?P<kind>[LF])(?P<level>\d{1,2})W(?P<weight>\d{2,3})\.R(?P<ruin>\d)\.P(?P<pattern>\d{1,2})"
                 r"\.S(?P<seed>\d{1,6})")
KIND = {"L": "lair", "F": "full"}
LETTER = {v: k for k, v in KIND.items()}
OUTSIDE = 0
SHAPES = ("ring", "hub", "eight", "ladder", "line", "court", "nested", "tree", "spiral", "halves")
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east", "northeast": "southwest",
            "southwest": "northeast", "northwest": "southeast", "southeast": "northwest"}
QUALITIES = ("north", "south", "east", "west", "low", "narrow", "long", "round", "cold", "dark", "small", "wide",
             "far", "near", "broken", "quiet", "high", "old")


def data() -> dict:
    if "data" not in _CACHE:
        _CACHE["data"] = json.loads(DATA.read_text(encoding="utf-8"))
    return _CACHE["data"]


def _creatures() -> dict:
    """Each creature of the fight tables: its numbers and the lowest level a table row holding it starts at."""
    if "creatures" not in _CACHE:
        out = {}
        for row in json.loads(TABLES.read_text(encoding="utf-8"))["fights"]:
            start = row.get("from_level") or 1
            for c in row["creatures"]:
                was = out.get(c["name"])
                out[c["name"]] = {**c, "from": min(start, was["from"]) if was else start}
        _CACHE["creatures"] = out
    return _CACHE["creatures"]


def creature_from(name: str) -> int:
    return _creatures()[name]["from"]


def rank(rarity: str) -> int:
    return data()["rarity_order"].index(rarity)


class _Spread:
    """This file's own generator (splitmix64): the same seed spreads the same dungeon on any Python."""
    MASK = (1 << 64) - 1

    def __init__(self, seed: int):
        self.s = (seed * 0x9E3779B97F4A7C15 + 0x632BE59BD9B4E019) & self.MASK

    def _next(self) -> int:
        self.s = (self.s + 0x9E3779B97F4A7C15) & self.MASK
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self.MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self.MASK
        return z ^ (z >> 31)

    def below(self, n: int) -> int:
        return self._next() % n

    def between(self, lo: int, hi: int) -> int:
        return lo + self.below(hi - lo + 1)

    def pick(self, seq):
        return seq[self.below(len(seq))]

    def shuffled(self, seq) -> list:
        out = list(seq)
        for i in range(len(out) - 1, 0, -1):
            j = self.below(i + 1)
            out[i], out[j] = out[j], out[i]
        return out


# ---------------------------------------------------------------- the shapes of a level
# Each gives the ways of one level of k rooms (0 to k - 1), joined, with at least one loop: room 0 is where the
# level is entered.

def _spurs(edges, start, k, attach, sp):
    for i in range(start, k):
        edges.append((sp.pick(attach), i))
        attach = attach + [i]
    return edges


def _ring(k, sp):
    c = max(4, k - k // 3)
    return _spurs([(i, (i + 1) % c) for i in range(c)], c, k, list(range(c)), sp)


def _hub(k, sp):
    spokes = [0] + list(range(2, k))
    s = max(3, min(len(spokes), (2 * (k - 1)) // 3 + 1))
    used = spokes[:s]
    edges = [(1, x) for x in used]
    edges += [(used[i], used[i + 1]) for i in range(0, len(used) - 1, 2)]
    return _spurs(edges, s + 1, k, used, sp)


def _eight(k, sp):
    a = max(3, (k + 1) // 2)
    first = list(range(a))
    second = [1] + list(range(a, min(k, a + max(2, k - a))))
    edges = [(first[i], first[(i + 1) % len(first)]) for i in range(len(first))]
    if len(second) >= 3:
        edges += [(second[i], second[(i + 1) % len(second)]) for i in range(len(second))]
        return edges
    return _spurs(edges, a, k, first, sp)


def _ladder(k, sp):
    r = k // 2
    left, right = list(range(r)), list(range(r, 2 * r))
    edges = [(left[i], left[i + 1]) for i in range(r - 1)] + [(right[i], right[i + 1]) for i in range(r - 1)]
    edges += [(left[i], right[i]) for i in range(0, r, 2)]
    if (r - 1) % 2:
        edges.append((left[-1], right[-1]))
    return _spurs(edges, 2 * r, k, left + right, sp)


def _line(k, sp):
    edges = [(i, i + 1) for i in range(k - 1)]
    edges += [(i, i + 2) for i in range(0, k - 2, 3)]
    return edges


def _court(k, sp):
    others = [0] + list(range(2, k))
    dead = sp.shuffled(others[1:])[:max(1, (k - 2) // 4)]
    ring = [x for x in others if x not in dead]
    edges = [(1, x) for x in ring if sp.below(4)] + [(1, 0)]
    edges += [(ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]
    edges += [(sp.pick(ring), x) for x in dead]
    return sorted(set(tuple(sorted(e)) for e in edges))


def _nested(k, sp):
    o = max(4, (k * 3 + 4) // 5)
    inner = list(range(o, k))
    edges = [(i, (i + 1) % o) for i in range(o)]
    if len(inner) >= 3:
        edges += [(inner[i], inner[(i + 1) % len(inner)]) for i in range(len(inner))]
        edges += [(0 if o > 2 else 1, inner[0]), (o // 2, inner[len(inner) // 2])]
        return edges
    return _spurs(edges, o, k, list(range(o)), sp)


def _tree(k, sp):
    edges = [(sp.below(i), i) for i in range(1, k)]
    near = _distances(k, edges)
    pairs = [(a, b) for a in range(k) for b in range(a + 1, k) if near[a].get(b, 99) >= 2]
    for a, b in sp.shuffled(pairs)[:2]:
        edges.append((a, b))
    return edges


def _spiral(k, sp):
    edges = [(i, i + 1) for i in range(k - 1)]
    edges += [(i - 4, i) for i in range(4, k, 3)]
    return edges


def _halves(k, sp):
    h = k // 2
    a, b = list(range(h)), list(range(h, k))
    edges = [(a[i], a[(i + 1) % len(a)]) for i in range(len(a))]
    edges += [(b[i], b[(i + 1) % len(b)]) for i in range(len(b))]
    edges.append((a[len(a) // 2], b[0]))
    return edges


_SHAPE = {"ring": _ring, "hub": _hub, "eight": _eight, "ladder": _ladder, "line": _line, "court": _court,
          "nested": _nested, "tree": _tree, "spiral": _spiral, "halves": _halves}


def _distances(k, edges) -> list:
    """The steps from each room to each other, by these ways."""
    nbr = {i: set() for i in range(k)}
    for a, b in edges:
        nbr[a].add(b)
        nbr[b].add(a)
    out = []
    for s in range(k):
        dist, todo = {s: 0}, deque([s])
        while todo:
            x = todo.popleft()
            for y in sorted(nbr[x]):
                if y not in dist:
                    dist[y] = dist[x] + 1
                    todo.append(y)
        out.append(dist)
    return out


# ---------------------------------------------------------------- fights from the ruin's creatures

def _characters(weight: float) -> int:
    """The fewest characters a party of this weight can be: the hero, and companions of a whole or a half."""
    extra = weight - 1
    return 1 + int(extra) + (1 if extra - int(extra) > 1e-9 else 0)


def _fights_of(names: tuple, level: int, weight: float, size: str) -> list:
    """Every group of these creatures that `fights.check` passes at this level, weight and size: the creatures a
    level may meet (a table row's starting level, and no challenge above the level), at most the sheet's number."""
    key = ("fights", names, level, weight, size)
    if key in _CACHE:
        return _CACHE[key]
    pool = [_creatures()[n] for n in names if _creatures()[n]["from"] <= level and _creatures()[n]["cr"] <= level]
    chars = _characters(weight)
    most = rules.data()["fight_limits"]["enemies_per_character"] * chars
    out = []

    def grow(start, chosen):
        if chosen:
            enemies = [{"name": c["name"], "cr": c["cr"], "xp": c["xp"], "takes_turns": c.get("takes_turns", False),
                        "named": False} for c in chosen]
            if fights.check(level, weight, chars, size, enemies)["ok"]:
                out.append(enemies)
        if len(chosen) == most:
            return
        for i in range(start, len(pool)):
            grow(i, chosen + [pool[i]])
    grow(0, [])
    _CACHE[key] = out
    return out


def _sizes_for(names, level, weight) -> list:
    return [s for s in ("low", "moderate", "high") if _fights_of(tuple(names), level, weight, s)]


def _ruin(name: str):
    for i, r in enumerate(data()["ruins"]):
        if r["name"] == name:
            return i, r
    return None, None


def _groups_at(r: dict, level: int, weight: float) -> list:
    return [g for g in r["groups"] if _sizes_for(g["creatures"], level, weight)]


def eligible(kind: str, level: int, weight: float) -> list:
    """The ruins that can hold this dungeon: two groups or more that can be fought at this level, one of them a
    group to talk to, and for a full dungeon two levels or more."""
    out = []
    for r in data()["ruins"]:
        groups = _groups_at(r, level, weight)
        if len(groups) < 2 or not any(_talks(g, level, weight) for g in groups):
            continue
        if kind == "full" and len(r["levels"]) < 2:
            continue
        out.append(r["name"])
    return out


def _talking(names, level, weight, size) -> list:
    """The fights of these creatures, at this size, that hold one who can be talked to."""
    return [f for f in _fights_of(tuple(names), level, weight, size)
            if any(e["name"] in data()["talkers"] for e in f)]


def _talks(g, level, weight) -> bool:
    return any(_talking(g["creatures"], level, weight, s) for s in ("low", "moderate", "high"))


def kind_for(level: int):
    d = data()
    return "full" if level >= d["full_from"] else "lair" if level >= d["lair_from"] else None


# ---------------------------------------------------------------- the reference

def _weight_code(weight) -> int:
    if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight < 1 or (weight * 2) % 1:
        raise ValueError(f"the weight is 1 or more, in halves: {weight!r}. {NOTHING}")
    return int(round(weight * 10))


def ref_of(kind, level, weight, ruin, pattern, seed) -> str:
    return f"D{LETTER[kind]}{level}W{_weight_code(weight)}.R{ruin}.P{pattern}.S{seed}"


def parse_ref(ref: str) -> dict:
    m = REF.fullmatch(str(ref or "").strip())
    if not m:
        raise ValueError(f"{ref!r} is not a dungeon's reference (like DF5W10.R0.P3.S4821)")
    kind, level, weight = KIND[m["kind"]], int(m["level"]), int(m["weight"]) / 10
    ruin, pattern, seed = int(m["ruin"]), int(m["pattern"]), int(m["seed"])
    d = data()
    if not (d["lair_from"] if kind == "lair" else d["full_from"]) <= level <= 20:
        raise ValueError(f"{ref}: a {kind} is drawn from level {d['lair_from'] if kind == 'lair' else d['full_from']}")
    if str(min(level, 10)) not in d["sizes"][kind]:
        raise ValueError(f"{ref}: no {kind} size for level {level}")
    if ruin >= len(d["ruins"]) or pattern >= len(d["patterns"]) or weight < 1 or (weight * 2) % 1:
        raise ValueError(f"{ref}: no such ruin, pattern or weight")
    return {"kind": kind, "level": level, "weight": weight, "ruin": ruin, "pattern": pattern, "seed": seed}


def draw(kind: str, level: int, weight: float, ruin: str, rng) -> str:
    """Draw a dungeon: a pattern and a seed by the dice, then the first seed on from it whose dungeon passes every
    check. Gives its reference."""
    if kind not in LETTER:
        raise ValueError(f"a dungeon is a lair or full, not {kind!r}. {NOTHING}")
    i, r = _ruin(ruin)
    if r is None:
        raise ValueError(f"{ruin!r} is not a ruin a dungeon is drawn in: {', '.join(x['name'] for x in data()['ruins'])}")
    if ruin not in eligible(kind, level, weight):
        raise ValueError(f"{ruin} cannot hold a {kind} at level {level}: too few groups there to fight or talk to")
    _weight_code(weight)
    pattern = dice.draw(len(data()["patterns"]), rng)
    seed = dice.draw(100000, rng)
    for step in range(400):
        ref = ref_of(kind, level, weight, i, pattern, (seed + step) % 1000000)
        if not problems(build(ref)):
            return ref
    raise ValueError(f"no {kind} at level {level} in {ruin} passed its checks")


def build(ref: str) -> dict:
    """The whole dungeon from its reference: the same every time."""
    p = parse_ref(ref)
    key = ("build", ref)
    if key not in _CACHE:
        _CACHE[key] = _generate(ref, p)
    return json.loads(json.dumps(_CACHE[key]), object_hook=_int_keys)


def _int_keys(obj):
    return {int(k) if isinstance(k, str) and k.isdigit() else k: v for k, v in obj.items()}


def _split(n: int, levels: int) -> list:
    base = [n // levels] * levels
    for i in range(n - sum(base)):
        base[levels - 1 - i] += 1
    return base


def _generate(ref: str, p: dict) -> dict:
    d = data()
    sp = _Spread(p["seed"])
    r = d["ruins"][p["ruin"]]
    pat = d["patterns"][p["pattern"]]
    level, weight, kind = p["level"], p["weight"], p["kind"]
    want_levels, lo, hi = d["sizes"][kind][str(min(level, 10))]
    levels = 1 if kind == "lair" else max(2, min(want_levels, len(r["levels"])))
    n = sp.between(lo, hi)
    counts = _split(n, levels)

    # the rooms and the ways
    areas, edges, by_level, nxt = {OUTSIDE: {"id": OUTSIDE, "name": "outside", "depth": -1, "is": "outside"}}, [], [], 1
    for depth, k in enumerate(counts):
        ids = list(range(nxt, nxt + k))
        nxt += k
        by_level.append(ids)
        for a in ids:
            areas[a] = {"id": a, "depth": depth}
        for a, b in _SHAPE[pat["shape"]](k, sp):
            edges.append({"a": ids[a], "b": ids[b], "secret": False, "stair": False})
    first = by_level[0][0]
    for depth in range(1, levels):
        top, here = by_level[depth - 1], by_level[depth]
        entry = first if depth == 1 else by_level[depth - 1][0]
        dist = _dist_from(entry, edges)
        down = max((a for a in top if a != entry), key=lambda a: (dist.get(a, 0), -a))
        edges.append({"a": down, "b": here[0], "secret": False, "stair": True})
        if pat["cross"]:
            u = sp.pick([a for a in top if a not in (down, entry)] or top)
            v = sp.pick([a for a in here if a != here[0]] or here)
            edges.append({"a": u, "b": v, "secret": False, "stair": True})
    edges = _unique(edges)
    ins = [first]
    if pat["second"] == "deep" and levels > 1:
        dist = _dist_from(by_level[1][0], edges)
        ins.append(max((a for a in by_level[1] if a != by_level[1][0]), key=lambda a: (dist.get(a, 0), -a)))
    else:
        dist = _dist_from(first, edges)
        ins.append(max((a for a in by_level[0] if a != first), key=lambda a: (dist.get(a, 0), -a)))
    stairs = {e[x] for e in edges if e["stair"] for x in ("a", "b")}
    da, db = _dist_from(ins[0], edges), _dist_from(ins[1], edges)
    last = by_level[-1]
    choices = [a for a in last if a not in ins and a not in stairs] or [a for a in last if a not in ins] or last
    deep = max(choices, key=lambda a: (min(da.get(a, 0), db.get(a, 0)), da.get(a, 0) + db.get(a, 0), -a))

    deg = _degrees(edges)
    meeting = max((a for a in areas if a not in (OUTSIDE, deep)), key=lambda a: (deg.get(a, 0), -areas[a]["depth"], -a))
    landmarks = []
    for depth, ids in enumerate(by_level):
        inner = [e for e in edges if e["a"] in ids and e["b"] in ids]
        if pat["landmark"] == "busiest":
            at = max(ids, key=lambda a: (deg.get(a, 0), -a))
        else:
            ecc = {a: max(_dist_from(a, inner).values()) for a in ids}
            at = min(ids, key=lambda a: (ecc[a], a))
        dist = _dist_from(at, inner)
        lm = r["levels"][depth]["landmark"]
        landmarks.append({"area": at, "name": lm["name"], "sense": lm["sense"],
                          "from": sorted(a for a, s in dist.items() if 0 < s <= 2)})
    marked = {deep, meeting, *ins, *(m["area"] for m in landmarks)} | stairs
    rest_pool = [a for a in areas if a != OUTSIDE and a not in marked] or \
        [a for a in areas if a not in (OUTSIDE, deep, *ins)]
    want_deg = 1 if pat["rest"] == "dead end" else 2
    rest = min(rest_pool, key=lambda a: (abs(deg.get(a, 0) - want_deg), deg.get(a, 0), a))

    # the secret way: never the only way anywhere
    adj = {(e["a"], e["b"]) for e in edges} | {(e["b"], e["a"]) for e in edges}
    whole = _dist_from(ins[0], edges)
    if pat["secret"] == "shortcut":
        near = [a for a, s in whole.items() if 1 <= s <= 2] or [ins[0]]
        far = [a for a, s in _dist_from(deep, edges).items() if 0 < s <= 2] or [deep]
        pairs = [(u, v) for u in near for v in far if u != v and (u, v) not in adj]
    else:
        pairs = []
        for u in areas:
            if u == OUTSIDE:
                continue
            du = _dist_from(u, edges)
            pairs += [(u, v) for v, s in du.items() if u < v and 2 <= s <= 3 and areas[v]["depth"] == areas[u]["depth"]]
    if not pairs:
        pairs = [(u, v) for u in areas for v in areas if OUTSIDE not in (u, v) and u < v and (u, v) not in adj]
    u, v = sp.pick(sorted(pairs))
    edges.append({"a": u, "b": v, "secret": True, "stair": areas[u]["depth"] != areas[v]["depth"]})

    _directions(edges, areas, r, sp)
    _names(areas, by_level, r, ins, deep, landmarks, sp)
    groups, rooms_of = _stock(areas, r, level, weight, kind, levels, ins, deep, rest, sp)
    clues = _clues(areas, groups, deep, by_level, sp)
    wandering = []
    for letter in sp.shuffled(sorted(groups)) * 3:
        g = groups[letter]
        low = _fights_of(tuple(g["creatures"]), level, weight, "low")
        if low:
            wandering.append({"group": letter, "fight": sp.pick(low)})
        if len(wandering) == 6:
            break
    for i, e in enumerate(edges):
        e["id"] = i + 1
    return {"ref": ref, "kind": kind, "level": level, "weight": weight, "ruin": r["name"], "kind_of_place": r["kind"],
            "pattern": pat["name"], "areas": areas, "edges": edges, "ins": ins,
            "outs": {ins[0]: r["ins"][0]["name"], ins[1]: r["ins"][1]["name"]}, "deep": deep, "meeting": meeting,
            "rest": rest, "landmarks": landmarks, "groups": groups, "clues": clues, "wandering": wandering,
            "levels": [lv["name"] for lv in r["levels"][:levels]]}


def _unique(edges) -> list:
    seen, out = set(), []
    for e in edges:
        k = tuple(sorted((e["a"], e["b"])))
        if k in seen or e["a"] == e["b"]:
            continue
        seen.add(k)
        out.append(e)
    return out


def _dist_from(start, edges, secret=True) -> dict:
    nbr = {}
    for e in edges:
        if e.get("secret") and not secret:
            continue
        nbr.setdefault(e["a"], []).append(e["b"])
        nbr.setdefault(e["b"], []).append(e["a"])
    dist, todo = {start: 0}, deque([start])
    while todo:
        x = todo.popleft()
        for y in sorted(nbr.get(x, [])):
            if y not in dist:
                dist[y] = dist[x] + 1
                todo.append(y)
    return dist


def _degrees(edges) -> dict:
    deg = {}
    for e in edges:
        if not e["secret"]:
            deg[e["a"]] = deg.get(e["a"], 0) + 1
            deg[e["b"]] = deg.get(e["b"], 0) + 1
    return deg


def _directions(edges, areas, r, sp) -> None:
    """Each way gets a name at each end: a direction and the level's word for a way (a stair is up or down)."""
    free = {a: list(data()["directions"]) for a in areas}
    pairs = set()
    for e in edges:                       # the first stair between two levels is the stair; any other, the second
        da, db = areas[e["a"]]["depth"], areas[e["b"]]["depth"]
        if da != db:
            hi = e["a"] if da < db else e["b"]
            key = tuple(sorted((da, db)))
            e["way"] = "hidden stair" if e["secret"] else "second stair" if key in pairs else "stair"
            pairs.add(key) if not e["secret"] else None
            e["name_a"] = f"the {e['way']} {'down' if e['a'] == hi else 'up'}"
            e["name_b"] = f"the {e['way']} {'down' if e['b'] == hi else 'up'}"
    for e in sp.shuffled(range(len(edges))):
        e = edges[e]
        da = areas[e["a"]]["depth"]
        if "way" in e:
            continue
        word = "hidden way" if e["secret"] else sp.pick(r["levels"][da]["ways"])
        fa, fb = free[e["a"]], free[e["b"]]
        both = [x for x in fa if OPPOSITE[x] in fb]
        if both:
            x = sp.pick(both)
            y = OPPOSITE[x]
        else:
            x = sp.pick(fa) if fa else None
            y = sp.pick([z for z in fb]) if fb else None
        for z, f in ((x, fa), (y, fb)):
            if z in f:
                f.remove(z)
        e["way"] = word
        e["name_a"] = f"the {x} {word}" if x else f"the {word} {e['b']}"
        e["name_b"] = f"the {y} {word}" if y else f"the {word} {e['a']}"


def _names(areas, by_level, r, ins, deep, landmarks, sp) -> None:
    used = set()

    def give(a, name):
        areas[a]["name"] = name
        used.add(name.lower())
    give(ins[0], r["ins"][0]["name"])
    give(ins[1], r["ins"][1]["name"])
    give(deep, r["deep"]["name"])
    for m in landmarks:
        if "name" not in areas[m["area"]]:
            give(m["area"], m["name"])
    for depth, ids in enumerate(by_level):
        nouns = r["levels"][depth]["rooms"]
        plain = [f"the {x}" for x in sp.shuffled(nouns)]
        more = [f"the {q} {x}" for x in nouns for q in QUALITIES if q not in x.split()]
        more = sp.shuffled(more)
        for a in ids:
            if "name" in areas[a]:
                continue
            for name in plain + more:
                if name.lower() not in used:
                    give(a, name)
                    break


def _stock(areas, r, level, weight, kind, levels, ins, deep, rest, sp):
    d = data()
    groups_all = _groups_at(r, level, weight)
    talkers = [g for g in groups_all if _talks(g, level, weight)]
    count = 2 if len(groups_all) == 2 else sp.between(2, min(3, len(groups_all)))
    chosen = [sp.pick(talkers)]
    for g in sp.shuffled(groups_all):
        if len(chosen) == count:
            break
        if g is not chosen[0]:
            chosen.append(g)
    chosen.sort(key=lambda g: r["groups"].index(g))
    groups = {}
    for letter, g in zip("ABC", chosen):
        sizes = _sizes_for(g["creatures"], level, weight)
        size = "moderate" if "moderate" in sizes else sizes[0]
        fight = sp.pick(_fights_of(tuple(g["creatures"]), level, weight, size))
        groups[letter] = {"name": g["name"], "talks": _talks(g, level, weight), "want": g["want"], "sign": g["sign"],
                          "depth": min(g["level"], levels - 1), "creatures": list(g["creatures"]), "size": size,
                          "fight": fight, "xp": sum(e["xp"] for e in fight)}
    deep_letter = max(groups, key=lambda x: (groups[x]["depth"], len(_sizes_for(groups[x]["creatures"], level, weight)),
                                             x))
    rare_from = rules.data()["plan"]["rare_item_min_level"]
    items = [i for i in r["items"] + [x for x in d["items_anywhere"] if x not in r["items"]]
             if i["rarity"] != "rare" or level >= rare_from]
    best = max(items, key=lambda i: (rank(i["rarity"]), -items.index(i)))
    per = sorted({row["per_level"] for row in json.loads(TABLES.read_text(encoding="utf-8"))["gold"]})
    rooms_of = {x: [] for x in groups}

    g = groups[deep_letter]
    dsize = next(s for s in ("high", "moderate", "low") if _fights_of(tuple(g["creatures"]), level, weight, s))
    areas[deep].update({"is": "deep", "group": deep_letter, "size": dsize,
                        "fight": sp.pick(_fights_of(tuple(g["creatures"]), level, weight, dsize)),
                        "items": [best], "coin": level * sp.pick(per) * 2})
    rooms_of[deep_letter].append(deep)
    areas[rest]["is"] = "rest"
    for a in ins:
        areas[a]["is"] = "way in"
    stock = d["stocking"]
    traps = [t for t in d["traps"] if t["severity"] == "nuisance"]
    for a in sorted(areas):
        if a == OUTSIDE or "is" in areas[a]:
            continue
        roll = sp.between(1, stock["die"])
        what = next(row["is"] for row in stock["rows"] if roll <= row["to"])
        depth = areas[a]["depth"]
        if what == "work out or talk":
            talking = [x for x in groups if groups[x]["talks"]]
            what = "talk" if talking and sp.below(2) else "work out"
        if what in ("creatures", "creatures with treasure", "talk"):
            pool = [x for x in groups if groups[x]["depth"] == depth and (what != "talk" or groups[x]["talks"])] or \
                [x for x in groups if what != "talk" or groups[x]["talks"]]
            x = sp.pick(sorted(pool))
            size = "moderate" if what != "talk" and sp.below(stock["moderate_in"]) == 0 else "low"
            if what == "talk":
                size = next(s for s in ("low", "moderate", "high") if _talking(groups[x]["creatures"], level, weight, s))
                areas[a].update({"is": what, "group": x, "size": size,
                                 "fight": sp.pick(_talking(groups[x]["creatures"], level, weight, size))})
                rooms_of[x].append(a)
                continue
            fl = _fights_of(tuple(groups[x]["creatures"]), level, weight, size) or \
                next(_fights_of(tuple(groups[x]["creatures"]), level, weight, s) for s in ("low", "moderate", "high")
                     if _fights_of(tuple(groups[x]["creatures"]), level, weight, s))
            size = size if _fights_of(tuple(groups[x]["creatures"]), level, weight, size) else next(
                s for s in ("low", "moderate", "high") if _fights_of(tuple(groups[x]["creatures"]), level, weight, s))
            areas[a].update({"is": what, "group": x, "size": size, "fight": sp.pick(fl)})
            rooms_of[x].append(a)
            if what == "creatures with treasure":
                areas[a]["coin"] = level * sp.pick(per)
        elif what == "trap":
            pool = d["traps"] if kind == "full" and depth == levels - 1 else traps
            t = sp.pick(pool)["name"]
            areas[a].update({"is": "trap", "trap": t, "sign": d["trap_signs"][t]})
        elif what == "work out":
            areas[a].update({"is": "work out", "puzzle": sp.pick(d["work_out"])})
        else:
            areas[a]["is"] = "empty"
    for x, g in groups.items():          # every group holds a room of its own
        if rooms_of[x]:
            continue
        pool = [a for a in sorted(areas) if areas[a].get("is") == "empty" and areas[a]["depth"] == g["depth"]] or \
            [a for a in sorted(areas) if areas[a].get("is") in ("empty", "work out", "trap")] or \
            [a for a in sorted(areas) if areas[a].get("is") in ("creatures", "creatures with treasure", "talk")
             and len(rooms_of[areas[a]["group"]]) > 1]
        a = sp.pick(pool)
        if areas[a].get("group"):
            rooms_of[areas[a]["group"]].remove(a)
        fl = next(_fights_of(tuple(g["creatures"]), level, weight, s) for s in ("low", "moderate", "high")
                  if _fights_of(tuple(g["creatures"]), level, weight, s))
        for k in ("trap", "sign", "puzzle"):
            areas[a].pop(k, None)
        areas[a].update({"is": "creatures", "group": x, "size": next(
            s for s in ("low", "moderate", "high") if _fights_of(tuple(g["creatures"]), level, weight, s)),
            "fight": sp.pick(fl)})
        rooms_of[x].append(a)
    for i in items:                     # the rest of the ruin's things, in rooms with treasure or a group's
        if i is best or i in d["items_anywhere"]:
            continue
        pool = [a for a in sorted(areas) if areas[a].get("is") == "creatures with treasure"] or \
            [a for a in sorted(areas) if areas[a].get("is") in ("creatures", "talk")]
        if pool:
            areas[sp.pick(pool)].setdefault("items", []).append(i)
    for a in sorted(areas):
        if areas[a].get("is") == "creatures with treasure" and not areas[a].get("items") and sp.below(2):
            areas[a]["items"] = [dict(d["items_anywhere"][0])]
    return groups, rooms_of


def _clues(areas, groups, deep, by_level, sp) -> list:
    g = groups[areas[deep]["group"]]
    picked = []
    for ids in by_level:
        pool = [a for a in ids if a != deep and a not in picked]
        if pool and len(picked) < 3:
            picked.append(sp.pick(pool))
    rest = [a for a in sorted(areas) if a not in (OUTSIDE, deep) and a not in picked]
    while len(picked) < 3:
        x = sp.pick(rest)
        rest.remove(x)
        picked.append(x)
    texts = sp.shuffled(data()["clues"])[:3]
    return [{"area": a, "text": t.format(danger=g["name"], sign=g["sign"])} for a, t in zip(picked, texts)]


def problems(d: dict) -> list:
    """What a drawn dungeon breaks, or nothing: two ways in, a loop on every level, a secret way, a landmark seen or
    heard from several areas, three clues in three areas pointing at the deep place, every area reachable without a
    secret way, and no more areas than the most."""
    out = []
    areas = [a for a in d["areas"] if a != OUTSIDE]
    if len(areas) > data()["most_areas"]:
        out.append(f"{len(areas)} areas is more than {data()['most_areas']}")
    if len(set(d["ins"])) != 2:
        out.append("not two ways in")
    plain = [e for e in d["edges"] if not e["secret"]]
    for a in d["ins"]:
        if set(_dist_from(a, plain)) != set(areas):
            out.append("an area cannot be reached without a secret way")
            break
    for depth in sorted({d["areas"][a]["depth"] for a in areas}):
        rooms = {a for a in areas if d["areas"][a]["depth"] == depth}
        if len([e for e in plain if e["a"] in rooms and e["b"] in rooms]) < len(rooms):
            out.append(f"no loop on level {depth + 1}")
    if not any(e["secret"] for e in d["edges"]):
        out.append("no secret way")
    if not any(len(m["from"]) >= 3 for m in d["landmarks"]):
        out.append("no landmark seen or heard from several areas")
    clues = {c["area"] for c in d["clues"]}
    if len(d["clues"]) != 3 or len(clues) != 3 or d["deep"] in clues:
        out.append("not three clues in three areas outside the deep place")
    if not 2 <= len(d["groups"]) <= 3 or not any(g["talks"] for g in d["groups"].values()):
        out.append("not two or three groups with one to talk to")
    names = [d["areas"][a].get("name", "").lower() for a in areas]
    if len(set(names)) != len(names) or "" in names:
        out.append("two rooms share a name")
    for a in areas:
        exits = [e for e in d["edges"] if a in (e["a"], e["b"])]
        said = [e["name_a"] if e["a"] == a else e["name_b"] for e in exits]
        if len(set(said)) != len(said):
            out.append("two ways from one room share a name")
            break
    return out


# ---------------------------------------------------------------- what the hero has done there: the Dungeon cell
# One line in the notes tab's Steps table, row `Dungeon`, column Code, like
# `DF5W10.R0.P3.S4821 E o5 n2 w1 a3 t12 v1 u0 s1-2-3 k1-4 h- r- gA1g-B0hd $- m.89 Mebb4706c-7010 for Old Tam`:
# the reference; the status (O offered, E open, X finished, L let go); the episode it was offered at; the road it
# rode on; the want; the area the hero is in (0 outside); dungeon turns; visits; wandering groups met; the rooms seen,
# in order; the ways taken; the hidden ways found; the rooms searched; each group's letter, standing with the hero
# (0 hostile to 3 friendly), strength (g whole, h hurt, x gone) and how it was settled (- not, w won, d driven off,
# b got past, p talked round); the groups whose getting past is paid; the Map's table and node (- none yet, ? made
# and its id not yet given); and whose reason it is.

STATUS = {"O": "offered", "E": "open", "X": "finished", "L": "let go"}
SETTLED = {"won": "w", "driven-off": "d", "bypassed": "b", "dealt": "p"}
SETTLED_WORDS = {"w": "beaten", "d": "driven off", "b": "got past", "p": "talked round"}
STANCE = ("hostile", "wary", "neutral", "friendly")
DIDS = ("helped", "harmed", "dealt", "won", "driven-off", "bypassed", "turned")


def _ids(text) -> list:
    return [] if text in ("", "-") else [int(x) for x in text.split("-")]


def _idtext(ids) -> str:
    return "-".join(str(x) for x in ids) if ids else "-"


class State:
    def __init__(self, ref, status="O", o=0, n=0, w=0, a=0, t=0, v=0, u=0, s=(), k=(), h=(), r=(), g=None,
                 paid="", m="-", M="-", person="", z="-", q=()):
        self.ref, self.status, self.o, self.n, self.w = ref, status, o, n, w
        self.a, self.t, self.v, self.u = a, t, v, u
        self.s, self.k, self.h, self.r = list(s), list(k), list(h), list(r)
        self.g = dict(g or {})
        self.z, self.q = z, list(q)          # the deep place's own fight: settled how, or -; the traps the hero knows
        self.paid, self.m, self.M, self.person = paid, m, M, person

    @classmethod
    def fresh(cls, ref, episode, road, want, person, node="-"):
        d = build(ref)
        g = {x: [1 if v["talks"] else 0, "g", "-"] for x, v in d["groups"].items()}
        return cls(ref, "O", episode, road, want, g=g, M=node, person=person)

    @classmethod
    def parse(cls, text: str) -> "State":
        text = " ".join(str(text or "").split())
        head, _, person = text.partition(" for ")
        parts = head.split(" ")
        if len(parts) < 2 or not REF.fullmatch(parts[0]) or parts[1] not in STATUS:
            raise ValueError(f"the Dungeon cell does not read as a dungeon: {text!r}")
        st = cls(parts[0], parts[1], person=person.strip())
        for p in parts[2:]:
            key, val = p[0], p[1:]
            if key in "onwatvu":
                setattr(st, key, int(val))
            elif key in "skhrq":
                setattr(st, key, _ids(val))
            elif key == "z":
                st.z = val
            elif key == "g":
                st.g = {val[i]: [int(val[i + 1]), val[i + 2], val[i + 3]] for i in range(0, len(val), 4)}
            elif key == "$":
                st.paid = "" if val == "-" else val
            elif key in "mM":
                setattr(st, key, val)
        return st

    def text(self) -> str:
        g = "".join(f"{x}{v[0]}{v[1]}{v[2]}" for x, v in sorted(self.g.items()))
        return (f"{self.ref} {self.status} o{self.o} n{self.n} w{self.w} a{self.a} t{self.t} v{self.v} u{self.u} "
                f"s{_idtext(self.s)} k{_idtext(self.k)} h{_idtext(self.h)} r{_idtext(self.r)} g{g} z{self.z} "
                f"q{_idtext(self.q)} "
                f"${self.paid or '-'} m{self.m} M{self.M} for {self.person}")

    def copy(self) -> "State":
        return State.parse(self.text())


# ---------------------------------------------------------------- moving about

def _key(text) -> str:
    t = " ".join(str(text or "").lower().replace("’", "'").split())
    for lead in ("go ", "take ", "the ", "a ", "an ", "to "):
        if t.startswith(lead):
            t = t[len(lead):]
    return t


def _exits(d, st, area) -> list:
    """The ways from a room the hero can use: every way, a hidden one once found. [(edge, name here, other room)]"""
    out = []
    for e in d["edges"]:
        if area not in (e["a"], e["b"]) or (e["secret"] and e["id"] not in st.h):
            continue
        here, other = ("name_a", e["b"]) if e["a"] == area else ("name_b", e["a"])
        out.append((e, e[here], other))
    return out


def ways_on(d, st) -> str:
    """The printed line of ways on from where the hero is: a way not yet taken says so; a way taken names the room
    it leads back to. Outside, the ways in the hero can see."""
    if st.a == OUTSIDE:
        return "Ways in: " + " · ".join(d["outs"][a] for a in d["ins"])
    parts = []
    for e, name, other in _exits(d, st, st.a):
        parts.append(f"back to {d['areas'][other]['name']}" if e["id"] in st.k else f"{name} (not yet taken)")
    if st.a in d["outs"]:
        parts.append(f"out by {d['outs'][st.a]}")
    return "Ways on: " + " · ".join(parts)


def _known_path(d, st, start, goal):
    """The rooms from start to goal by ways taken or hidden ways found, or None."""
    nbr = {}
    for e in d["edges"]:
        if e["id"] in st.k or e["id"] in st.h:
            nbr.setdefault(e["a"], []).append((e["b"], e))
            nbr.setdefault(e["b"], []).append((e["a"], e))
    prev, todo = {start: None}, deque([start])
    while todo:
        x = todo.popleft()
        if x == goal:
            break
        for y, e in sorted(nbr.get(x, []), key=lambda p: p[0]):
            if y not in prev:
                prev[y] = (x, e)
                todo.append(y)
    if goal not in prev:
        return None
    path, x = [], goal
    while prev[x] is not None:
        x0, e = prev[x]
        path.append((e, x))
        x = x0
    return list(reversed(path))


def _resolve(d, st, target):
    """Where a `go` leads: [(edge or None, next room), ...], or a refusal naming the ways."""
    want = _key(target)
    if st.a == OUTSIDE:
        for a in d["ins"]:
            if want in ("in", "down", _key(d["outs"][a]), _key(d["areas"][a]["name"])):
                return [(None, a)]
        raise ValueError(f"from outside, the hero goes in by one of the ways in. {ways_on(d, st)}. {NOTHING}")
    if want in ("out", "outside", "leave"):
        best = None
        for a in d["ins"]:
            p = [] if a == st.a else _known_path(d, st, st.a, a)
            if p is not None and (best is None or len(p) < len(best)):
                best = p
        if best is None:
            raise ValueError(f"the hero knows no way back to a way out from here: go back the way they came. "
                             f"{ways_on(d, st)}. {NOTHING}")
        return best + [(None, OUTSIDE)]
    for e, name, other in _exits(d, st, st.a):
        k = _key(name)
        words = k.split()
        if want in (k, " ".join(words[:1]), " ".join(words[1:]), f"{' '.join(words[1:])} {words[0]}"):
            return [(e, other)]
        if e["id"] in st.k and want in (_key(d["areas"][other]["name"]), f"back to {_key(d['areas'][other]['name'])}"):
            return [(e, other)]
    for a in st.s:
        if want in (_key(d["areas"][a]["name"]), _key("back to " + d["areas"][a]["name"])):
            if a == st.a:
                raise ValueError(f"the hero is in {d['areas'][a]['name']} already. {NOTHING}")
            p = _known_path(d, st, st.a, a)
            if p is None:
                raise ValueError(f"no way the hero has taken leads to {d['areas'][a]['name']} from here. "
                                 f"{ways_on(d, st)}. {NOTHING}")
            return p
    raise ValueError(f"no way from here is called {target!r}: give one of the ways on, or a room the hero has seen. "
                     f"{ways_on(d, st)}. {NOTHING}")


def _check(d, st, roll, out, meet_on=None) -> bool:
    """A wandering check: one die. Gives whether a wandering group is met."""
    w = data()["wandering"]
    n = roll()
    out["checks"].append(n)
    if n <= (w["meet"] if meet_on is None else meet_on):
        live = [x for x in d["wandering"] if st.g.get(x["group"], [0, "g"])[1] != "x"]
        if live:
            met = live[st.u % len(live)]
            st.u += 1
            g = d["groups"][met["group"]]
            out["met"] = {"group": met["group"], "name": g["name"], "fight": met["fight"], "size": "low",
                          "wants": g["want"], "talks": g["talks"]}
            return True
    elif meet_on is None and n == w["sign"]:
        live = [x for x in sorted(d["groups"]) if st.g.get(x, [0, "g"])[1] != "x"]
        if live:
            out["sign"] = d["groups"][live[st.t % len(live)]]["sign"]
    return False


def _tick(d, st, roll, out) -> bool:
    """One dungeon turn, ten minutes; every second turn a wandering check. Gives whether a group was met."""
    st.t += 1
    out["minutes"] += data()["turn_minutes"]
    if st.t % data()["wandering"]["every"] == 0:
        return _check(d, st, roll, out)
    return False


def _enter(d, st, area, out) -> None:
    if st.a == OUTSIDE and area != OUTSIDE:
        st.v += 1
        if st.v > 1:                      # back after leaving: a hurt group has regrouped
            for x, v in st.g.items():
                if v[1] == "h":
                    v[1] = "g"
                    out.setdefault("regrouped", []).append(d["groups"][x]["name"])
        if st.status == "O":
            st.status = "E"
    st.a = area
    if area != OUTSIDE and area not in st.s:
        st.s.append(area)
        out["new"] = True


def act(d: dict, st: State, action: dict, roll) -> tuple:
    """One exchange in the dungeon. `action` is the turn spec's "dungeon": {} (look), {"go": a way or a room seen
    or "out"}, {"search": true}, {"rest": "short" or "long"}, {"group": letter, "did": ..., "against": letter} or
    {"leave": "for good"}. `roll` rolls one d6 for a wandering check. Gives the new state and what the hero meets."""
    st = st.copy()
    out = {"checks": [], "minutes": 0}
    if st.status in ("X", "L"):
        raise ValueError(f"this dungeon is {STATUS[st.status]}: nothing more is played in it. {NOTHING}")
    if "go" in action:
        steps = _resolve(d, st, action["go"])
        for e, area in steps:
            if e is not None and e["id"] not in st.k:
                st.k.append(e["id"])
            _enter(d, st, area, out)
            if area == OUTSIDE:
                break
            if _tick(d, st, roll, out):
                break
        if st.a == OUTSIDE and st.z != "-":    # finished only by what the hero did in the deep place
            st.status = "X"
    elif action.get("search"):
        _inside(st, "search")
        if st.a not in st.r:              # a room's treasure is found, told and taken at its first search only
            st.r.append(st.a)
            out["searched"] = True
        if d["areas"][st.a]["is"] == "trap" and st.a not in st.q:
            st.q.append(st.a)
        found = [e for e in d["edges"] if e["secret"] and st.a in (e["a"], e["b"]) and e["id"] not in st.h]
        for e in found:
            st.h.append(e["id"])
        out["found_hidden"] = [e["name_a"] if e["a"] == st.a else e["name_b"] for e in found]
        _tick(d, st, roll, out)
    elif "rest" in action:
        _inside(st, "rest")
        rest = data()["rest"].get(action["rest"])
        if rest is None:
            raise ValueError(f'"rest" is "short" or "long", not {action["rest"]!r}. {NOTHING}')
        meet_on = rest["meet_on_in_the_rest_place"] if st.a == d["rest"] else rest["meet_on"]
        out["rest"], each = "held", rest["turns"] // rest["checks"]
        for _ in range(rest["checks"]):
            st.t += each
            out["minutes"] += each * data()["turn_minutes"]
            if _check(d, st, roll, out, meet_on):
                out["rest"] = "broken"
                break
    elif "group" in action:
        _group(d, st, action, out)
    elif action.get("sprung"):
        _inside(st, "spring a trap")
        if d["areas"][st.a]["is"] != "trap":
            raise ValueError(f"there is no trap in {d['areas'][st.a]['name']}. {NOTHING}")
        if st.a not in st.q:
            st.q.append(st.a)
    elif action.get("leave") == "for good":
        st.status, st.a = "X", OUTSIDE
        out["left"] = "for good"
    elif action:
        raise ValueError(f'"dungeon" takes one of go, search, rest, group (with did), sprung or leave: {action!r}. '
                         f'{NOTHING}')
    return st, out


def _inside(st, what):
    if st.a == OUTSIDE:
        raise ValueError(f"the hero is outside the dungeon: go in before they {what}. {NOTHING}")


def _group(d, st, action, out) -> None:
    x, did = action.get("group"), action.get("did")
    if x not in st.g:
        raise ValueError(f'"group" is one of {", ".join(sorted(st.g))}, the letters the dungeon printed. {NOTHING}')
    if did not in DIDS:
        raise ValueError(f'"did" is one of {", ".join(DIDS)}. {NOTHING}')
    v = st.g[x]
    if did == "helped":
        v[0] = min(3, v[0] + 1)
    elif did == "harmed":
        v[0] = max(0, v[0] - 1)
    elif did == "turned":
        y = action.get("against")
        if y not in st.g or y == x:
            raise ValueError(f'"turned" needs "against": another group\'s letter. {NOTHING}')
        st.g[y][1] = "h" if st.g[y][1] == "g" else st.g[y][1]
        v[0] = min(3, v[0] + 1)
        out["turned"] = {"group": x, "against": y}
    elif st.a == d["deep"] and x == d["areas"][d["deep"]]["group"]:     # the deep place's own fight
        if st.z == "w" or (st.z != "-" and did != "won"):
            raise ValueError(f"{d['groups'][x]['name']} in {d['areas'][d['deep']]['name']} is settled already "
                             f"({SETTLED_WORDS[st.z]}). {NOTHING}")
        st.z = SETTLED[did]
    else:
        if v[2] != "-" and did != "won":
            raise ValueError(f"{d['groups'][x]['name']} is settled already ({SETTLED_WORDS[v[2]]}). {NOTHING}")
        v[2] = SETTLED[did]
        if did == "won":
            v[1] = "x"
        elif did == "driven-off":
            v[1] = "h"
        elif did == "dealt":
            v[0] = max(v[0], 2)
    out["group"] = {"letter": x, "name": d["groups"][x]["name"], "standing": STANCE[v[0]],
                    "strength": {"g": "whole", "h": "hurt", "x": "gone"}[v[1]],
                    "settled": SETTLED_WORDS.get(st.z if st.a == d["deep"] and x == d["areas"][d["deep"]]["group"]
                                                 else v[2], "not yet")}


def here(d, st, out) -> dict:
    """What the hero meets where they stand, to tell in your own words; and what stays behind the screen."""
    if st.a == OUTSIDE:
        return {"room": "outside", "ruin": d["ruin"], "kind_of_place": d["kind_of_place"]}, {}
    a = d["areas"][st.a]
    seen = {"room": a["name"], "level": d["levels"][a["depth"]], "first_time": bool(out.get("new"))}
    behind = {}
    for m in d["landmarks"]:
        if m["area"] == st.a:
            seen["landmark"] = f"{m['name']}, here"
        elif st.a in m["from"] and "landmark" not in seen:
            seen["landmark"] = f"{m['name']}, {m['sense']} from here"
    clue = next((c["text"] for c in d["clues"] if c["area"] == st.a), None)
    if clue:
        seen["clue"] = clue
    x = a.get("group")
    deep = st.a == d["deep"]              # the deep place's fight answers only to what was done there
    if x and (st.z not in ("w", "d") if deep else st.g[x][1] != "x"):
        g = d["groups"][x]
        seen["group"] = {"letter": x, "name": g["name"], "wants": g["want"], "standing": STANCE[st.g[x][0]],
                         "can_talk": g["talks"] and any(e["name"] in data()["talkers"] for e in a["fight"]),
                         "how_many": len(a["fight"]) if deep or st.g[x][1] == "g" else max(1, len(a["fight"]) // 2),
                         "settled": SETTLED_WORDS.get(st.z if deep else st.g[x][2], "not yet")}
        if not deep or st.z == "-":
            behind["fight"], behind["size"] = a["fight"], a["size"]
            behind["xp"] = sum(e["xp"] for e in a["fight"])
            behind["pay"] = PAY.format(behind["xp"])
    if a["is"] == "trap" and out.get("new"):
        seen["sign"] = a["sign"]
        behind["trap"] = a["trap"]
    if a["is"] == "trap" and st.a in st.q:
        seen["trap"] = a["trap"]
    if a["is"] == "work out":
        seen["work_out"] = a["puzzle"]
    if a["is"] == "rest":
        behind["rest_place"] = "a room with few ways in: a rest here is less likely broken"
    if a["is"] == "deep":
        behind["deep"] = "the deep place: the great danger and the best treasure"
    things = _treasure(a)
    if things and out.get("searched"):  # told once, in the turn that searched; taken from then on
        seen["found"] = things
    elif things and st.a in st.r:       # searched before (in a book saved before this mark, too): already taken
        behind["treasure"] = "already taken: " + "; ".join(things)
    elif things:
        behind["treasure"] = "here, found by searching"
    return seen, behind


def _treasure(area) -> list:
    return [i["name"] for i in area.get("items", [])] + ([f"{area['coin']} tavars"] if area.get("coin") else [])


# ---------------------------------------------------------------- the Map tab

MAP_TAB, MAP_ORDER = "Map", "a601"
MAP_HEAD = ("Room", "What was found", "Ways not yet taken")
MAP_FIRST = ("Every room your hero has seen in a dungeon, what was found there and the ways not yet taken. The game "
             "writes it, and nothing here is ahead of what your hero has seen.")


def map_rows(d, st) -> list:
    """One row for each room seen, in the order seen: only what the hero has seen."""
    rows = []
    for a in st.s:
        area = d["areas"][a]
        found = []
        for m in d["landmarks"]:
            if m["area"] == a:
                found.append(m["name"])
        kind = area["is"]
        if kind == "way in":
            found.append("a way in")
        elif a == d["deep"]:
            g = d["groups"][area["group"]]["name"]
            found.append(g if st.z == "-" else f"{g} ({SETTLED_WORDS[st.z]})")
        elif area.get("group"):
            v = st.g[area["group"]]
            g = d["groups"][area["group"]]["name"]
            found.append(g if v[1] != "x" and v[2] == "-" else f"{g} ({SETTLED_WORDS.get(v[2], 'gone')})")
        elif kind == "trap":
            found.append("a trap" if a in st.q else area["sign"])
        elif kind == "work out":
            found.append(area["puzzle"])
        if a in st.r:                      # a room searched: its treasure was found and taken
            found += [f"{x} (taken)" for x in _treasure(area)]
        ways = [name for e, name, other in _exits(d, st, a) if e["id"] not in st.k]
        rows.append([area["name"], "; ".join(found) or "nothing", ", ".join(ways) or "none"])
    return rows


def _table_md(rows) -> str:
    lines = ["| " + " | ".join(MAP_HEAD) + " |", "| --- | --- | --- |"]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows])


def _cell(text):
    return {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": text}]}]}


def map_members(d, before: State, now: State, doc: str) -> tuple:
    """The members a save adds for the Map tab: the tab made with this dungeon's table, or a new table for a later
    dungeon, or rows added and cells changed. Gives (members, the state with the Map's ids as they now stand)."""
    rows = map_rows(d, now)
    old = map_rows(d, before) if before is not None and before.ref == now.ref else []
    if rows == old:
        return [], now
    now = now.copy()
    heading = f"## {d['ruin']}, from episode {now.o}"
    if now.m in ("-", "") and now.M in ("-", ""):
        birth = "tabmap.ldoc"
        content = "\n\n".join([MAP_FIRST, heading, _table_md(rows)])
        members = [
            {"$lid": "mf", "verb": "create", "object": "file", "payload": {"value": {"birthName": birth}}},
            {"$lid": "mn", "verb": "create", "object": "node", "engine": "prose",
             "payload": {"parent": {"object": "file", "id": "$lid:mf"},
                         "source": {"as": "markdown", "from": {"kind": "inline", "content": content}}}},
            {"verb": "update", "ref": {"object": "file", "id": "$lid:mf"},
             "payload": {"kind": "value", "value": {"birthName": birth, "content": {"kind": "node", "id": "$lid:mn"}}}},
            {"verb": "update", "ref": {"object": "project", "id": doc},
             "payload": {"kind": "patch", "patch": [
                 {"op": "set", "path": ["tabs", "$lid:mf"], "value": {"name": MAP_TAB, "order": MAP_ORDER}}]}}]
        now.m, now.M = "?", "?"
        return members, now
    if now.m in ("-", ""):
        now.m = "?"
        return [{"verb": "update", "ref": {"object": "node", "id": now.M}, "engine": "prose", "payload": {"ops": [
            {"op": "insert", "target": {"kind": "root"}, "side": "end",
             "source": {"as": "markdown", "from": {"kind": "inline", "content": heading + "\n\n" + _table_md(rows)}}}]}}], now
    if now.m == "?" or now.M == "?":
        raise ValueError("the Map's table id from the save that made it is still to give: add \"map\" to the "
                         "dungeon's spec before anything else changes there")
    ops = []
    for i, row in enumerate(rows):
        if i >= len(old):
            ops.append({"op": "insert", "target": {"kind": "blocks", "ids": [now.m]}, "side": "end",
                        "source": {"as": "blocks", "from": {"kind": "inline", "content": [
                            {"type": "row", "content": [_cell(c) for c in row]}]}}})
            continue
        for col, (was, cell) in enumerate(zip(old[i], row)):
            if was != cell:
                ops.append({"op": "replace", "target": {"kind": "find", "text": was, "within": {
                    "kind": "cell", "table": now.m, "row": i + 1, "col": col}},
                    "with": {"from": {"kind": "inline", "content": cell}, "as": "text"}})
    return [{"verb": "update", "ref": {"object": "node", "id": now.M}, "engine": "prose", "payload": {"ops": ops}}], now


# ---------------------------------------------------------------- the offer, at a set of roads

SET_AGAINST = re.compile(r"\b(hostile|hates?|enemy|enemies|foe|foes|furious|revenge|vengeance|wants the hero dead|"
                         r"would kill|dead|died|killed|slain|gone for good)\b", re.I)


def people(rows, country) -> list:
    """The named people of the book's rows who could give the hero a reason: not a place, never a name naming the one
    character met only in the story (herocard._names_him: by word, whatever the case), not another player's hero
    (task 9c), and not a foe or dead or gone for good, by their tag or by what they think of the hero."""
    out = []
    # a name met as another player's hero in any row is never offered, even by an older row read first (the book's
    # rows come before the names this chat sent, and the retag waits for its save)
    guests = {" ".join(str(r.get("name") or "").split()).lower() for r in rows
              if names.is_visitor(" ".join(str(r.get("tag") or "").split()))}
    for r in rows:
        name = " ".join(str(r.get("name") or "").split())
        if not name or name == "-" or herocard._names_him(name) or country.place(name) is not None:
            continue
        if SET_AGAINST.search(f"{r.get('tag') or ''} | {r.get('thinks') or ''}"):
            continue
        if name.lower() in guests:
            continue                     # another player's hero is a guest, with no wants of this game's making
        if name not in out:
            out.append(name)
    return out


def with_tag(name: str, tag, end: str = "") -> str:
    """A name in the roads offered, with its tag after it (and `end`), or alone when it has none or when the tag names
    the one character met only in the story (herocard._names_him, as `people` tests a name): no road names him."""
    tag = " ".join(str(tag or "").split())
    return f"{name}, {tag}{end}" if tag and tag != "-" and not herocard._names_him(tag) else name


def at_roads(cell, episode: int, level: int, weight: float, redrawn: list, who: list, here, country, rng,
             tags: dict = None) -> dict:
    """The dungeon's part in a set of roads. An offer taken (its road redrawn, so played) is open; one left lapses.
    While one is open every set of roads offers going back down and nothing new. Otherwise a new one only from
    level 2, at most every second set of roads, with a named person's reason, in a ruin that can hold it, nearest
    the hero. The person and the ruin are named with their tags (`tags`: each person's, from the book's rows; the
    ruin's, the world's), as every name in the roads offered is (telling.md). Gives {"cell": the new cell or None
    for no change, "road": the road whose card gains `words`}."""
    st = State.parse(cell) if cell not in (None, "", "-") else None
    before = st.text() if st else None
    if st and st.status == "O":
        st.status = "E" if st.n in redrawn else "L"
    if st and st.status == "E":
        road = st.n if st.n in redrawn else (min(redrawn) if redrawn else 1)
        b = build(st.ref)
        return {"cell": st.text() if st.text() != before else None, "road": road, "open": True,
                "words": f"or go back down into {b['ruin']}: the way down is still open, and what was done there "
                         f"stays done"}
    kind = kind_for(level)
    why = None
    if kind is None:
        why = f"no dungeon below level {data()['lair_from']}"
    elif st and episode - st.o < data()["offer_every"]:
        why = "a dungeon was offered at the last set of roads"
    elif not who:
        why = "no named person in the book to give a reason"
    elif not redrawn:
        why = "no road was drawn afresh"
    ruins = [] if why else eligible(kind, level, weight) or (eligible("lair", level, weight) if kind == "full" else [])
    if not why and not ruins:
        why = "no ruin the world names can hold one at this level"
    if not why and kind == "full" and not eligible(kind, level, weight):
        kind = "lair"
    if why:
        return {"cell": st.text() if st and st.text() != before else None, "road": None, "why": why}
    if here:
        def far(name):
            try:
                return country.days_between(here, name)["days"]
            except ValueError:
                return 999
        near = min(far(x) for x in ruins)
        ruins = [x for x in ruins if far(x) == near]
    ruin = ruins[dice.draw(len(ruins), rng)] if len(ruins) > 1 else ruins[0]
    person = who[dice.draw(len(who), rng)] if len(who) > 1 else who[0]
    want = dice.draw(len(data()["wants"]), rng)
    road = redrawn[dice.draw(len(redrawn), rng)] if len(redrawn) > 1 else redrawn[0]
    ref = draw(kind, level, weight, ruin, rng)
    new = State.fresh(ref, episode, road, want, person, node=st.M if st and st.M not in ("?",) else "-")
    words = (f"or a way down into {with_tag(ruin, (country.place(ruin) or {}).get('tag'))} "
             f"({'a lair, one level' if kind == 'lair' else 'a dungeon of more than one level'}, explored room by "
             f"room over more than one sitting): {with_tag(person, (tags or {}).get(person), ',')} wants "
             f"{data()['wants'][want]}")
    return {"cell": new.text(), "road": road, "words": words, "offered": ref}


# ---------------------------------------------------------------- in play, for hugh.py

# A dungeon rides in `turn`: the spec's "dungeon" says what the hero does there, and the wandering checks are world
# rolls behind the screen, folded into this exchange's row under one neutral label. The book's cell is kept by
# session.py for this chat; these read and change it there.
WANDER = "World roll W"
# Printed beside a group's `xp`: a fight's pay is divided by the party's weight, which only size-fight knows (a
# companion counts by their hit points at the fight), so the award takes the weight it printed.
PAY = "award --kind fight --amount {} --weight <the weight size-fight printed for this fight>"
DUNGEON_KEYS = {"go", "search", "rest", "group", "did", "against", "leave", "map", "sprung"}


def _now():
    import session
    rec = session.dungeon_record()
    if not rec:
        raise ValueError("this chat keeps no record of the notes tab's Steps table: make the opening's three calls "
                         "and run the check (book.md, \"Opening\"). Nothing was rolled")
    if not rec.get("now"):
        raise ValueError("no dungeon is offered or open in this book: one comes only with a set of roads "
                         "(open-and-close.md). Nothing was rolled")
    return State.parse(rec["now"])


def turn_part(action, rng):
    """The spec's "dungeon", refused whole before any die; then the hero's move and its wandering checks, rolled
    here and kept for this exchange's row. Gives (the dungeon, its new state, what happened)."""
    if not isinstance(action, dict):
        raise ValueError('"dungeon" is an object: {} to look about, or {"go": "<a way on, or a room seen, or out>"}, '
                         '{"search": true}, {"rest": "short"}, {"group": "A", "did": "..."} or {"leave": "for good"}. '
                         "Nothing was rolled")
    extra = set(action) - DUNGEON_KEYS
    if extra:
        raise ValueError(f'"dungeon" takes no {", ".join(sorted(extra))}: it takes '
                         f'{", ".join(sorted(DUNGEON_KEYS))}. Nothing was rolled')
    import entry
    st = _now()
    d = build(st.ref)
    given = action.get("map")
    if given is not None:
        if st.m != "?" and st.M != "?":
            raise ValueError('"map": the Map\'s ids are known already; give "map" only after the save that made the '
                             "Map's table. Nothing was rolled")
        if not isinstance(given, dict) or not isinstance(given.get("table"), str) or not given["table"].strip() or (
                st.M == "?" and (not isinstance(given.get("node"), str) or not given["node"].strip())):
            raise ValueError('"map" is {"table": "<the Map table\'s id>"'
                             + (', "node": "<the Map tab\'s node>"' if st.M == "?" else "")
                             + "}, from the reply of the save that made it. Nothing was rolled")
        st.m = given["table"].strip()
        if st.M == "?":
            st.M = given["node"].strip()
    elif st.m == "?" or st.M == "?":
        raise ValueError('the last save made the Map\'s table: give its id from that save\'s reply first, as "map": '
                         '{"table": "<id>"' + (', "node": "<the new tab\'s node>"' if st.M == "?" else "")
                         + '} in the dungeon\'s spec. Nothing was rolled')
    lines = []

    def roll():
        n = dice.roll("d6", rng)["total"]
        lines.append(dice.hidden_line(WANDER, n))
        return n
    new, out = act(d, st, {k: v for k, v in action.items() if k != "map"}, roll)
    if lines:
        entry.kept({"log": lines}, "log", hidden=True)     # this row's: the world's, out of sight
    return d, new, out


def printed(d, st, out, screen: dict) -> dict:
    """What a dungeon turn prints: what the hero meets (`here`, to tell in your own words), what stays behind the
    screen, and the ways on."""
    seen, behind = here(d, st, out)
    for k in ("found_hidden", "rest", "sign", "regrouped", "left"):
        if out.get(k):
            seen[k] = out[k]
    if out.get("met"):
        m = out["met"]
        seen["met"] = {"letter": m["group"], "name": m["name"], "wants": m["wants"], "how_many": len(m["fight"])}
        xp = sum(e["xp"] for e in m["fight"])
        behind["met"] = {"fight": m["fight"], "size": m["size"], "xp": xp, "pay": PAY.format(xp)}
    if out.get("group"):
        seen["group_now"] = out["group"]
    behind.update({"minutes": out["minutes"], "turns": st.t, "status": STATUS[st.status]})
    return {"dungeon": {"here": seen, "behind": {**screen, **behind}}, "ways_on": ways_on(d, st)}


def got_past(d, st, letter) -> tuple:
    """A group got past, paid once: elsewhere from the group's own fight; in the deep place, for its own group, from
    the deep place's fight. It settles nothing there and never finishes the dungeon. Gives (the pay, the state)."""
    if letter not in d["groups"]:
        raise ValueError(f"--group is one of {', '.join(sorted(d['groups']))}, as the dungeon printed it")
    st = st.copy()
    name = d["groups"][letter]["name"]
    if st.a == d["deep"] and letter == d["areas"][d["deep"]]["group"]:
        if "Z" in st.paid:
            raise ValueError(f"getting past {name} in {d['areas'][d['deep']]['name']} has been paid already")
        if st.z == "w":
            raise ValueError(f"{name} in {d['areas'][d['deep']]['name']} is beaten: there is no getting past it")
        st.paid += "Z"
        amount, letter = sum(e["xp"] for e in d["areas"][d["deep"]]["fight"]), f"{letter} in the deep place"
    else:
        if letter in st.paid:
            raise ValueError(f"getting past {name} has been paid already")
        if st.g[letter][1] == "x":
            raise ValueError(f"{name} is gone: there is no getting past it")
        st.paid += letter
        if st.g[letter][2] == "-":
            st.g[letter][2] = "b"
        amount = d["groups"][letter]["xp"]
    return {"amount": amount, "weight": d["weight"], "letter": letter}, st


def group_got_past(letter, outcome):
    """`award --group`: a dungeon's group got past pays as a planned fight got past does, from the open dungeon."""
    if outcome != "bypassed":
        raise ValueError("--group is for a group got past (--outcome bypassed); a group fought is paid as any fight, "
                         "with --amount the xp the dungeon printed for it")
    st = _now()
    if st.m == "?" or st.M == "?":
        raise ValueError('the last save made the Map\'s table: give its id in the next dungeon turn, as "map", before '
                         "paying for a group")
    pay, st = got_past(build(st.ref), st, letter)
    return pay, st.text()


def roads_part(out: dict, tab: str, text: str, episode: int, level: int, weight: float, keep: list, at, rng) -> dict:
    """The dungeon's part in a set of roads (dungeon.at_roads): an offer, going back down, or nothing."""
    import book
    import places
    import session
    import worldturn
    cell = book.dungeon_cell(tab, text)
    rec = session.dungeon_record()
    if rec and rec.get("now"):
        cell = rec["now"]
    rows = session.book_names()
    country = places.from_book(rows)
    where = at or (places.last_where() or {}).get("place")
    redrawn = [n for n in range(1, worldturn.ROADS + 1) if f"Road {n}" not in {" ".join(k.split()) for k in keep}]
    tags = {" ".join(str(r.get("name") or "").split()): r.get("tag") for r in rows if isinstance(r, dict)}
    got = at_roads(cell, episode, level, weight, redrawn, people(rows, country), where, country, rng, tags)
    if got.get("road"):
        card = out["cards"][got["road"] - 1]
        card["offers"] = f"{card['offers']}; {got['words']}"
    if got.get("cell"):
        if rec:
            session.set_dungeon(got["cell"])
            out["dungeon"] = "kept: the close batch's resume-block gives its member, as dungeon_members"
        else:
            out["changes"].append({"field": "Dungeon", "before": cell or "-", "after": got["cell"]})
    return out
