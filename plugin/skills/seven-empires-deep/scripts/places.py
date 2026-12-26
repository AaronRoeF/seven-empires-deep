"""Places and travel (task 8 of 0.7.0, notes 11 and 17): where the hero is, where they could go and how far, from
data/places.json, which tools/build_places.py builds from the world's own text. The game master asks; it never works
a distance out. Standard library only.

Two parts. THE WALK (`links`, `step`, `way`, `untaken`) knows only nodes and routes: a route is a dict with
`ends`, two node names, and `one_way` when it runs from the first end to the second only. What a route costs, which
routes may be used, which nodes are stops and which may be passed through are given by the caller. Nothing in it
knows days, roads or places, so a dungeon's rooms (task 9) are walked by the same code.

THE COUNTRY (`Country`) lays the world's places and the places the story made on that walk: days on foot, tags,
common knowledge, the where-you-are line, a journey's days, and what "where" lists.
"""
import heapq
import json
import math
import re
from functools import lru_cache
from pathlib import Path

PLACES = Path(__file__).resolve().parent / "data" / "places.json"
NOTHING = "Nothing was rolled"
# A place a hero card brought in that the map lacks: its People and places row has this tag and How far "-". The
# hero may be there; the days from it to anywhere on the map are not known (task 9b, fix round 1).
UNMAPPED_TAG = "a place the hero knows"


def off_map(name: str) -> str:
    return (f"The days from {name} to anywhere on this game's map are not known: tell the way as the story goes, and "
            f"give a journey its days with --days")


# ---- the walk: nodes and routes, nothing more ----

def links(routes, node, usable=None) -> list:
    """Every (other end, route) a route from `node` leads to: both ways, a one-way route from its first end only.
    `usable(route)` leaves a route out when it says no."""
    out = []
    for r in routes:
        if usable is not None and not usable(r):
            continue
        a, b = r["ends"]
        if a == node:
            out.append((b, r))
        elif b == node and not r.get("one_way"):
            out.append((a, r))
    return out


def step(routes, node, is_stop, usable=None) -> list:
    """The stops one step from `node`: a stop reached without passing another stop, walking on through any node that
    is not one (a fork in a road, a bend in a passage). Each (stop, [the routes walked]), nearest first by the
    number of routes; a stop reached two ways is given once, by the first found."""
    out, seen, todo = [], {node}, [(node, [])]
    while todo:
        here, path = todo.pop(0)
        for other, r in links(routes, here, usable):
            if other in seen:
                continue
            seen.add(other)
            if is_stop(other):
                out.append((other, path + [r]))
            else:
                todo.append((other, path + [r]))
    return out


def way(routes, start, end, cost, usable=None, through=None):
    """The cheapest way from `start` to `end`: {"nodes": [...], "routes": [...], "cost": total}, or None when there
    is none. `cost(route)` is a route's cost; `through(node)` says whether a way may pass through a node that is not
    one of its ends (every node may, when it is not given)."""
    best, done = {start: 0}, set()
    back = {}
    heap = [(0, 0, start)]
    n = 0
    while heap:
        c, _, here = heapq.heappop(heap)
        if here in done:
            continue
        done.add(here)
        if here == end:
            nodes, rs = [end], []
            while nodes[-1] != start:
                prev, r = back[nodes[-1]]
                nodes.append(prev)
                rs.append(r)
            return {"nodes": nodes[::-1], "routes": rs[::-1], "cost": c}
        if here != start and through is not None and not through(here):
            continue
        for other, r in links(routes, here, usable):
            nc = c + cost(r)
            if other not in best or nc < best[other] - 1e-12:
                best[other] = nc
                back[other] = (here, r)
                n += 1
                heapq.heappush(heap, (nc, n, other))
    return None


def untaken(routes, node, taken, key) -> list:
    """The (other end, route) from `node` whose `key(route)` is not in `taken`: the ways not yet taken."""
    return [(o, r) for o, r in links(routes, node) if key(r) not in taken]


# ---- the country ----

@lru_cache(maxsize=1)
def data() -> dict:
    return json.loads(PLACES.read_text(encoding="utf-8"))


def _plain(v) -> str:
    return " ".join(str(v).replace("’", "'").split())


def _key(name: str) -> str:
    """A name as it is looked up: case and a first `the` aside."""
    k = _plain(name).lower()
    return k[4:] if k.startswith("the ") else k


HOURS = 8                                       # a day on the road (data/places.json, rule "day")
_SMALL = ("", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
          "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
_TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty"}


def _num(n: int) -> str:
    """A whole number in words, up to sixty (the longest journey the script counts)."""
    if n < 20:
        return _SMALL[n]
    if n // 10 in _TENS:
        return _TENS[n // 10] + ("" if n % 10 == 0 else f"-{_SMALL[n % 10]}")
    return str(n)


def _hours(h: float) -> str:
    whole, half = int(h), (h - int(h)) >= 0.5
    if whole == 0:
        return "half an hour"
    if whole == 1:
        return "an hour and a half" if half else "an hour"
    return f"{_num(whole)} and a half hours" if half else f"{_num(whole)} hours"


def say(days: float) -> str:
    """Days on the road in the player's words, to the half hour: "half an hour", "half a day", "a day and a half",
    "three days", "three days and an hour"."""
    h = math.ceil(days * HOURS * 2 - 1e-9) / 2
    d, rest = int(h // HOURS), h - HOURS * int(h // HOURS)
    if d == 0:
        return "half a day" if rest == HOURS / 2 else _hours(rest)
    if rest == HOURS / 2:
        return "a day and a half" if d == 1 else f"{_num(d)} and a half days"
    lead = "a day" if d == 1 else f"{_num(d)} days"
    return lead if rest == 0 else f"{lead} and {_hours(rest)}"


@lru_cache(maxsize=1)
def _said() -> dict:
    """Every phrase `say` gives, back to its days, to the half hour, up to sixty days."""
    return {say(k / 16): k / 16 for k in range(1, 60 * 16 + 1)}


def far_cell(days: float, place: str) -> str:
    """A made place's How far cell: "half a day from Hopstone"."""
    return f"{say(days)} from {place}"


def read_far(text):
    """A How far cell back to (days, place), or None when it says no such thing."""
    m = re.fullmatch(r"(.+?) from (.+)", _plain(text))
    if not m or m.group(1) not in _said():
        return None
    return _said()[m.group(1)], m.group(2)


def find(name):
    """A world place's record by its name, or None."""
    k = _key(name)
    return next((p for p in data()["places"] if _key(p["name"]) == k), None)


MADE_ROAD = "a way the story made"
# The ways a journey may be told to take besides the plain one: round the inside of the Stillmile, Spoke to Spoke;
# or through the gate at Old Tavers. None is the plain way, which crosses no part of it.
CHOICES = (None, "round", "gate")


def _and(items) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
# The open rules' ways to go faster or slower (rules/core-exploration.md, "Travel Pace"; rules/toolbox.md,
# "Extended Travel"), as a share of the days on foot. The world's ruling (world/roads-and-travel.md): "a faster pace
# gets you in before dark, not a day sooner", so the Fast pace changes no day.
PACES = {
    "normal": (1.0, None),
    "slow": (24 / 18, "the open rules' Slow pace: 18 miles a day against 24; Advantage on Wisdom (Perception or "
                      "Survival) checks on the road"),
    "fast": (1.0, "a faster pace gets you in before dark, not a day sooner (the world's ruling); the open rules' "
                  "Fast pace: Disadvantage on Wisdom (Perception or Survival) and Dexterity (Stealth) checks on "
                  "the road"),
    "mounted": (24 / 27, "riding: twice the distance for one hour a day, after which the mounts need a Short or Long "
                         "Rest (the open rules' Travel Pace): 27 miles a day against 24"),
    "forced": (None, "each day, at the end of each hour past 8, every traveller makes a Constitution saving throw, "
                     "DC 10 plus 1 for each hour past 8, or gains 1 Exhaustion level (the open rules' Extended "
                     "Travel): roll them as tests in the turn"),
}


class Country:
    """The world's places, and the places the story made (`made`: each {"name", "tag", "days", "from"}), on the
    walk. `known`: the names the hero has met (People and places), for what "where" lists first. `unmapped`: places
    a hero card brought in that the map lacks ({"name", "tag"}): the hero may be there, on no road."""

    def __init__(self, made=(), known=(), unmapped=()):
        d = data()
        self.places = {p["name"]: dict(p) for p in d["places"]}
        self.routes = [dict(r) for r in d["routes"]]
        self.waypoints = set(d["waypoints"])
        for m in made:
            home = find(m["from"])
            if home is None or find(m["name"]) is not None or m["name"] in self.places:
                continue
            self.places[m["name"]] = {"name": m["name"], "kind": "made", "tag": m.get("tag") or "", "common": True,
                                      "made": True}
            self.routes.append({"ends": [home["name"], m["name"]], "road": MADE_ROAD, "by": "foot",
                                "days": m["days"], "figure": "told"})
        for u in unmapped:
            if find(u["name"]) is None and self.place(u["name"]) is None:
                self.places[u["name"]] = {"name": u["name"], "kind": "unmapped", "tag": u.get("tag") or "",
                                          "common": True, "unmapped": True}
        self.known = {_key(n) for n in known}
        ring = d.get("ring") or {}
        self.ring_road, self.hub, self.rim_road = ring.get("road"), ring.get("hub"), ring.get("rim")

    def _plain_way(self, r) -> bool:
        """A route a way may take when none is named: on foot, and not round the inside of the Stillmile."""
        return r.get("by", "foot") == "foot" and r["road"] != self.ring_road

    def place(self, name):
        k = _key(name)
        return next((p for n, p in self.places.items() if _key(n) == k), None)

    def need(self, name, what="the place") -> dict:
        p = self.place(name)
        if p is None:
            raise ValueError(f"{name} is not a place the world's places or the book hold. A place the story made "
                             f"is given once in a turn's \"names\", with its tag and \"far\": how far it lies from a "
                             f"place the world holds ({{\"from\": \"Hopstone\", \"days\": 0.5}}). {NOTHING}")
        return p

    def off(self, name) -> bool:
        """Whether this is a place on no road: one a hero card brought in that the map lacks."""
        p = self.place(name)
        return bool(p and p.get("unmapped"))

    def _stop(self, node) -> bool:
        return node in self.places

    def _through(self, node) -> bool:
        p = self.places.get(node)
        return p is None or p.get("through", True) is not False

    def days_between(self, start, end, by="foot", via=(), choice=None, _quiet=False):
        """The days from `start` to `end` and the way: {"days", "way" (the stops, in order), "roads"}. On foot unless
        `by` names another way a route is travelled (an eel-punt), which is then used where it runs and feet
        elsewhere. With no `choice`, the way that crosses no part of the Stillmile: never round its inside, and never
        through a place that is no way through (Old Tavers) unless it is an end or in `via`. `choice` "round" is by
        the Spokes and round the inside, Spoke to Spoke, never by the Rim; "gate" is by the Spokes through Old
        Tavers, in by one Spoke and out by another. A choice there is no such way for is refused."""
        legs = [self.need(start)["name"], *[self.need(v)["name"] for v in via], self.need(end)["name"]]
        lost = next((n for n in legs if self.off(n)), None)
        if lost:
            raise ValueError(f"{off_map(lost)}. {NOTHING}")
        if len(set(legs)) != len(legs):
            raise ValueError(f"a journey goes from one place to another: {', '.join(legs)}. {NOTHING}")
        ways = {r.get("by", "foot") for r in self.routes}
        if by not in ways:
            raise ValueError(f"--by is one of {', '.join(sorted(ways))}: {by!r}. {NOTHING}")
        if choice not in CHOICES:
            raise ValueError(f"--way is {' or '.join(c for c in CHOICES if c)}: {choice!r}. {NOTHING}")
        round_ = choice == "round"
        gate = None
        if choice == "gate" and self.hub not in (legs[0], legs[-1]):
            if self.hub not in legs:
                legs = legs[:-1] + [self.hub, legs[-1]]
            gate = legs.index(self.hub)
        usable = (lambda r: r.get("by", "foot") in ("foot", by) and
                  (r["road"] != self.rim_road if round_ else r["road"] != self.ring_road))
        total, stops, roads, legroads, used = 0.0, [legs[0]], [], [], False
        for a, b in zip(legs, legs[1:]):
            w = way(self.routes, a, b, lambda r: r["days"], usable, self._through)
            if w is None or (by != "foot" and not any(r.get("by") == by for r in w["routes"])):
                if choice:
                    used = None
                    break
                raise ValueError(f"there is no way from {a} to {b}" + (f" by {by}" if by != "foot" else "") +
                                 f": give the journey on foot, or the way it can be travelled. {NOTHING}")
            used = used or (round_ and any(r["road"] == self.ring_road for r in w["routes"]))
            legroads.append([r["road"] for r in w["routes"]])
            total += w["cost"]
            stops += [n for n in w["nodes"][1:] if self._stop(n)]
            for r in w["routes"]:
                if not roads or roads[-1] != r["road"]:
                    roads.append(r["road"])
        if used is not None and gate is not None:
            into, out_of = legroads[gate - 1], legroads[gate]
            used = bool(into and out_of and into[-1] != out_of[0])    # in by one Spoke, out by another
        if choice and not used:
            if _quiet:
                return None
            raise ValueError(f"from {legs[0]} to {legs[-1]} there is no way " + ("by the Spokes round the Stillmile"
                             if round_ else f"by the Spokes through {self.hub}") + f": the ways are "
                             f"{'; '.join(w['way_by'] for w in self.ways(start, end, by, via))}. {NOTHING}")
        return {"days": round(total * 16) / 16, "way": stops, "roads": roads}

    def ways(self, start, end, by="foot", via=()) -> list:
        """Every way from `start` to `end`, for the player to choose: first the one that crosses no part of the
        Stillmile, then round its inside, then through the gate, each that is a way and not the same as one
        before. Each {"way" (None, "round" or "gate"), "way_by" (its roads in words), "days", "say", "roads",
        "stops"}."""
        out = []
        for choice in CHOICES:
            try:
                got = self.days_between(start, end, by, via, choice, _quiet=True)
            except ValueError:
                if choice is None:
                    raise
                continue
            if got is None:
                continue
            if any(o["stops"] == got["way"] and o["days"] == got["days"] for o in out):
                continue
            words = "by " + _and(got["roads"]) + (f", through {self.hub}" if choice == "gate" else "")
            out.append({"way": choice, "way_by": words, "days": _num_out(got["days"]), "say": say(got["days"]),
                        "roads": got["roads"], "stops": got["way"]})
        return out

    def line(self, name, spot=None) -> str:
        """The where-you-are line: `📍 Twogates, a halfling farm on the road south`, and the spot after a `·`."""
        p = self.need(name)
        text = f"📍 {p['name']}" + (f", {p['tag']}" if p.get("tag") else "")
        return text + (f" · {_plain(spot)}" if spot and _plain(spot) else "")

    def _told(self, p) -> bool:
        """Whether the hero may be told of it: he knows it, or someone could plainly tell him of it."""
        return _key(p["name"]) in self.known or p.get("common", False)

    def say_way(self, p, days, extra="") -> str:
        return f"{p['name']}" + (f", {p['tag']}" if p.get("tag") else "") + f": {say(days)} on foot{extra}"

    def near(self, at) -> list:
        """Each place one road from `at` the hero may be told of: (place, days on foot, other ways)."""
        here = self.need(at)["name"]
        if self.off(here):
            return []
        foot = self._plain_way
        out = []
        for stop, path in step(self.routes, here, self._stop, foot):
            p = self.places[stop]
            if not self._told(p):
                continue
            days = sum(r["days"] for r in path)
            other = sorted((r["by"], r["days"]) for o, r in links(self.routes, here)
                           if o == stop and r.get("by", "foot") != "foot")
            out.append((p, days, other))
        return sorted(out, key=lambda x: (_key(x[0]["name"]) not in self.known, x[1]))

    def farther(self, at, leave_out, most=3) -> list:
        """The few most useful places farther off: those the hero knows first, then cities, nearest first."""
        here = self.need(at)["name"]
        foot = self._plain_way
        out = []
        for name, p in self.places.items():
            if name == here or name in leave_out or not self._told(p):
                continue
            w = way(self.routes, here, name, lambda r: r["days"], foot, self._through)
            if w is not None:
                out.append((p, w["cost"]))
        out.sort(key=lambda x: (_key(x[0]["name"]) not in self.known, x[0]["kind"] != "city", x[1]))
        return out[:most]

    def ways_on(self, at) -> list:
        """The lines for the places one road away, as a choice says them."""
        out = []
        for p, days, other in self.near(at):
            extra = "".join(f", {say(d)} by {b}" for b, d in other)
            out.append(self.say_way(p, days, extra))
        return out

    def ways_to(self, at, to) -> dict:
        """`where --to`: each way from where the hero is to a place, in words, for the player to choose before the
        journey; `ways` says which `journey --way` each is. From or to a place on no road, no way: the days are not
        known."""
        lost = next((n for n in (at, to) if self.off(n)), None)
        if lost:
            return {"at": self.need(at)["name"], "to": self.need(to)["name"], "lines": [off_map(lost) + "."],
                    "ways": []}
        ways = self.ways(at, to)
        return {"at": self.need(at)["name"], "to": self.need(to)["name"],
                "lines": [f"{w['way_by'][0].upper()}{w['way_by'][1:]}: {w['say']} on foot" for w in ways],
                "ways": [{k: w[k] for k in ("way", "way_by", "days", "say")} for w in ways]}

    def where(self, at, spot=None) -> dict:
        """What `where` prints: the where-you-are line, the places one road away, and a few farther off. At a place
        on no road, the line and that the days from it are not known."""
        if self.off(at):
            return {"at": self.need(at)["name"], "lines": [self.line(at, spot), off_map(self.need(at)["name"]) + "."]}
        near = self.near(at)
        far = self.farther(at, {p["name"] for p, _, _ in near})
        lines = [self.line(at, spot), "One road away:"] + [f"- {x}" for x in self.ways_on(at)]
        if far:
            lines += ["Farther:"] + [f"- {self.say_way(p, d)}" for p, d in far]
        return {"at": self.need(at)["name"], "lines": lines}


FAR_DAYS = (1 / 16, 60)


def settle_far(name: str, far) -> str:
    """A made place's distance, as a turn's "names" gives it once ({"from": a place the world holds, "days": N}),
    as its How far cell says it. Refused for a world place, whose distance is the data's."""
    if find(name) is not None:
        raise ValueError(f'"names": {find(name)["name"]} is a place the world holds: its distance is the script\'s, so '
                         f'it takes no "far". {NOTHING}')
    if isinstance(far, str) and read_far(far) and find(read_far(far)[1]):
        far = {"from": read_far(far)[1], "days": read_far(far)[0]}
    days = far.get("days") if isinstance(far, dict) else None
    home = find(far.get("from", "")) if isinstance(far, dict) and isinstance(far.get("from"), str) else None
    if home is None or isinstance(days, bool) or not isinstance(days, (int, float)) or \
            not FAR_DAYS[0] <= days <= FAR_DAYS[1]:
        raise ValueError(f'"names": {name}\'s "far" says once how far it lies from a place the world holds, in days '
                         f'on foot: {{"from": "Hopstone", "days": 0.5}} (half an hour is 0.0625; at most 60). '
                         f'{NOTHING}')
    return far_cell(days, home["name"])


def made(rows) -> list:
    """The places the story made, from names-table rows given as dicts (name, tag, far): each whose How far cell
    reads as a distance from a place the world holds."""
    out = []
    for r in rows:
        got = read_far(r.get("far") or "")
        if got and find(got[1]) and find(r.get("name") or "") is None:
            out.append({"name": _plain(r["name"]), "tag": _plain(r.get("tag") or ""), "days": got[0],
                        "from": got[1]})
    return out


# ---- where the hero is, kept between turns ----

def where_path() -> Path:
    import entry
    p = entry.state_path()
    return p.with_name(p.name + ".where")


def last_where():
    try:
        got = json.loads(where_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) else None


def forget_where() -> None:
    """A fresh opening: the next scene says where it is whatever came before."""
    try:
        where_path().unlink()
    except OSError:
        pass


def settle_at(at, country):
    """A turn's "at": a place name, or {"place", "spot"} with a few words for the spot inside it. Refused before
    any die when neither the world's places nor the book (nor this turn's names) hold it. Gives (place, spot)."""
    if at is None:
        return None
    spot = None
    if isinstance(at, dict):
        if set(at) - {"place", "spot"} or not isinstance(at.get("place"), str) or \
                not isinstance(at.get("spot", ""), str):
            raise ValueError(f'"at" is the place\'s name, or {{"place": "<its name>", "spot": "<a few words for '
                             f'where in it>"}}. {NOTHING}')
        at, spot = at["place"], at.get("spot")
    if not isinstance(at, str) or not _plain(at):
        raise ValueError(f'"at" is the place\'s name. {NOTHING}')
    if spot is not None and len(spot.split()) > 8:
        raise ValueError(f'"at": the spot is a few words, at most eight ("the farmhouse kitchen"). {NOTHING}')
    p = country.place(at)
    if p is None:
        raise ValueError(f'"at": {at} is not a place the world\'s places or the book hold. A place the story made '
                         f'goes in this turn\'s "names" with its tag and "far" (how far it lies from a place the '
                         f'world holds: {{"from": "Hopstone", "days": 0.5}}). {NOTHING}')
    return p["name"], (_plain(spot) if spot and _plain(spot) else None)


def arrive(at, episode, scene, country) -> dict:
    """After a turn that says where it is: the where-you-are line and the places one road away, when the scene is
    new or the place changed since the last turn that said; nothing otherwise. Keeps where the hero is."""
    place, spot = at
    now = {"place": place, "spot": spot, "episode": episode, "scene": scene}
    was = last_where()
    tmp = where_path().with_name(where_path().name + ".tmp")
    tmp.write_text(json.dumps(now, ensure_ascii=False), encoding="utf-8")
    tmp.replace(where_path())
    same = was and all(was.get(k) == now[k] for k in ("place", "episode", "scene"))
    if same and (not spot or was.get("spot") == spot):
        return {}
    return {"where_line": country.line(place, spot), "ways": country.ways_on(place)}


ROADS_OFFERED = 3   # the roads a close offers (book.py, the Plans table)


def road_marks(at, to: list, country) -> list:
    """`roads --at P --to "Road N=PLACE"`, settled before any die: for each road that leads to a place, (its index,
    the words that go after what it offers: the place, its tag and days on foot)."""
    if to and at is None:
        raise ValueError(f"--to says where a road leads from where the hero is: give --at, the place. {NOTHING}")
    out = []
    for t in to:
        road, sep, name = t.partition("=")
        m = re.fullmatch(r"Road ([1-9])", _plain(road))
        if not sep or not m or int(m[1]) > ROADS_OFFERED:
            raise ValueError(f'--to is "Road N=PLACE", N one of 1 to {ROADS_OFFERED}: {t!r}. {NOTHING}')
        p = country.need(name)
        out.append((int(m[1]) - 1, country.say_way(p, country.days_between(at, p["name"])["days"])))
    return out


def from_book(rows=()) -> "Country":
    """The country as this chat knows it: the world's places, the places the story made, and the names the hero
    has met, from the names table's rows as dicts (session.book_names) and any given this turn."""
    rows = [r for r in rows if isinstance(r, dict)]
    unmapped = [{"name": _plain(r["name"]), "tag": UNMAPPED_TAG} for r in rows
                if r.get("name") and _plain(r.get("tag") or "") == UNMAPPED_TAG and not read_far(r.get("far") or "")
                and find(r["name"]) is None]
    return Country(made=made(rows), known=[r["name"] for r in rows if r.get("name")], unmapped=unmapped)


def pace_days(days: float, pace: str, hours=None):
    """The days on the road at a pace the open rules allow: (days, note or None)."""
    if pace not in PACES:
        raise ValueError(f"--pace is one of {', '.join(PACES)}: {pace!r}. {NOTHING}")
    share, note = PACES[pace]
    if pace == "forced":
        if not isinstance(hours, int) or isinstance(hours, bool) or not 9 <= hours <= 16:
            raise ValueError(f"--pace forced takes --hours, the hours walked a day: 9 to 16. {NOTHING}")
        share = HOURS / hours
    elif hours is not None:
        raise ValueError(f"--hours goes with --pace forced. {NOTHING}")
    if share == 1.0:
        return days, note
    return math.ceil(days * share * HOURS - 1e-9) / HOURS, note


def road_dice(days: float) -> int:
    """A road die for each day on the road, a part day of half a day or more counting as a day."""
    return int(math.floor(days + 0.5 + 1e-9))


def nights(days: float) -> int:
    """The nights spent on the road before arriving: none for a day or less."""
    return max(0, math.ceil(days - 1e-9) - 1)


def _num_out(d: float):
    return int(d) if float(d).is_integer() else d


def plan_journey(country, start, end, via=(), by="foot", pace="normal", hours=None, days=None, choice=None) -> dict:
    """What `journey` rolls for: with two ends by name, the days from the data at the pace given, by the way
    chosen (`choice`, or the plain one), and a road die for each day (a part day of half a day or more counts);
    `ways` when there is more than one. `days` alone is the journey of an older chat. Refused before any die: days
    given for places the data holds, one end without the other, a pace with another way, a way there is not."""
    if start is None and end is None:
        if via or by != "foot" or pace != "normal" or hours is not None or choice is not None:
            raise ValueError(f"--via, --by, --way, --pace and --hours go with --from and --to, the journey's two "
                             f"ends. {NOTHING}")
        return {"dice": days or 0}
    if start is None or end is None:
        raise ValueError(f"a journey takes both its ends: --from and --to. {NOTHING}")
    if by != "foot" and pace != "normal":
        raise ValueError(f"--pace is for a journey on foot or mounted; by {by} the days are the data's. {NOTHING}")
    unknown = [n for n in (start, end, *via) if country.place(n) is None]
    lost = [country.place(n)["name"] for n in (start, end, *via) if country.off(n)]
    if unknown or lost:
        if days is None:
            if lost:
                raise ValueError(f"{off_map(lost[0])}. {NOTHING}")
            country.need(unknown[0])                   # refused, saying how a made place is given
        notes = ([f"{', '.join(lost)}: off this game's map, so these days are the game master's, as the story "
                  f"tells them"] if lost else []) + \
                ([f"{', '.join(unknown)}: not a place the book holds yet, so these days are the game master's; give "
                  f"it once with \"far\" in a turn's \"names\""] if unknown else [])
        return {"dice": days, "note": "; ".join(notes)}
    got = country.days_between(start, end, by, via, choice)
    d, note = pace_days(got["days"], pace, hours)
    if days is not None:
        raise ValueError(f"the script counts the days between places it knows: {got['way'][0]} to {got['way'][-1]} "
                         f"is {say(d)}" + (f" by {by}" if by != "foot" else "") + f". Give --from and --to without "
                         f"--days. {NOTHING}")
    out = {"from": got["way"][0], "to": got["way"][-1], "way": got["way"], "roads": got["roads"], "by": by,
           "days": _num_out(d), "say": say(d), "nights": nights(d), "dice": road_dice(d)}
    ways = country.ways(start, end, by, via)
    if len(ways) > 1:
        out["ways"] = [{k: w[k] for k in ("way", "way_by", "days", "say")} for w in ways]
    if pace != "normal":
        out["pace"] = pace
    if note:
        out["pace_note"] = note
    return out
