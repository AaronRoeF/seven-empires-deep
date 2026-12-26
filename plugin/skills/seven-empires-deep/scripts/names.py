"""The names table on People and places: who and where the hero has met, each with a short plain tag (task 6 of
0.7.0, note 12), and what that person thinks of the hero (task 7, note 16). Standard library only.

A name in a choice list or in the roads offered carries its tag every time ("Go to Twogates, a halfling farm on
the road south": the world file's own words). A turn says the names it adds, and any old name it offers with no
tag yet, in `"names"`; at the save `turn` gives the ops for the names table. A person's view of the hero goes in
the same way, as `"thinks"`, when it is first clear and again when it changes. A book made before this build has
a names table of fewer columns: those it lacks are added the first time a row is written or changed, and an old
row gets its tag the first time its name is offered. One more column later is one more entry in COLUMNS: rows,
the column insert and the filling of an empty cell all follow the list.
"""
NOTHING = "Nothing was rolled"
# The names table's columns after the name, in order: (heading, the key a turn's "names" gives it by).
COLUMNS = (("Name", "name"), ("Tag", "tag"), ("Thinks of the hero", "thinks"), ("How far", "far"))
# The columns whose cell a later word replaces: a view changes; a tag, once written, stays; so does a made place's
# distance (task 8, places.py: said once, then the script's).
CHANGES = ("thinks",)
# Another player's hero met here (task 9c, crossing.py): this tag replaces any older one, so the player always sees
# whose hero it is.
VISITOR_TAG = "another player's hero"
TAG_WORDS = (2, 6)
THINKS_WORDS = 8
EMPTY = "-"


def _plain(v) -> str:
    return " ".join(str(v).split())


def words(tag: str) -> int:
    """A tag's length in words, a first `the`, `a` or `an` not counted: "a halfling farm on the road south" is six."""
    w = tag.split()
    return len(w) - (1 if w and w[0].lower() in ("the", "a", "an") else 0)


def check(given, marked=False) -> list:
    """A turn's `"names"`, refused before any die: a list of {"name", "tag"}. In a chat opened under this build
    every name needs its tag; in an older chat a name may come without one, and its row says `-`."""
    if given is None:
        return []
    if not isinstance(given, list):
        raise ValueError('"names" is a list of the names this exchange adds or offers untagged, each '
                         f'{{"name": "...", "tag": "two to six plain words"}}. {NOTHING}')
    keys = {k for _, k in COLUMNS}
    out, seen = [], set()
    for x in given:
        if not isinstance(x, dict) or not isinstance(x.get("name"), str) or not _plain(x["name"]):
            raise ValueError(f'each of "names" needs "name": {x!r}. {NOTHING}')
        extra = set(x) - keys
        if extra:
            raise ValueError(f'"names": {sorted(extra)} is not a column of the names table (it holds '
                             f'{", ".join(k for _, k in COLUMNS)}). {NOTHING}')
        x = _world_place(x, marked)
        name = _plain(x["name"])                   # a world place as spelt; any other name plain
        if name.lower() in seen:
            raise ValueError(f'"names" gives {name} twice. {NOTHING}')
        seen.add(name.lower())
        tag = x.get("tag")
        if tag is None or (isinstance(tag, str) and not _plain(tag)):
            if marked:
                raise ValueError(f'"names": {name} has no tag. Give two to six plain words that say who or what it '
                                 f'is ("a halfling farm on the road south"), from the world files\' own words for a name '
                                 f'they hold. {NOTHING}')
            tag = ""
        if not isinstance(tag, str):
            raise ValueError(f'"names": {name}\'s tag is plain words, not {tag!r}. {NOTHING}')
        tag = _plain(tag)
        if tag and not TAG_WORDS[0] <= words(tag) <= TAG_WORDS[1]:
            raise ValueError(f'"names": {name}\'s tag "{tag}" is {words(tag)} words: a tag is two to six '
                             f'plain words, a first "the" or "a" not counted. {NOTHING}')
        got = {"name": name, "tag": tag}
        for _, k in COLUMNS:
            if k == "far" and x.get(k) is not None:  # a made place's distance, given once (places.py)
                import places
                got[k] = places.settle_far(name, x[k])
            elif k not in got:                     # a later column: plain words, or left out
                v = x.get(k)
                if v is not None and not isinstance(v, str):
                    raise ValueError(f'"names": {name}\'s "{k}" is plain words, not {v!r}. {NOTHING}')
                if _plain(v or ""):
                    got[k] = _plain(v)
        if "thinks" in got:
            if len(got["thinks"].split()) > THINKS_WORDS:
                raise ValueError(f'"names": {name}\'s "thinks" is a few plain words, at most eight, on how that '
                                 f'person sees the hero ("wary since the fight"). {NOTHING}')
            import entry
            got["thinks"] = entry.curl(got["thinks"])   # as the book keeps it, so the cell is found again to change
        for bad in ("|", "[", "]"):
            if any(bad in v for v in got.values()):
                raise ValueError(f'"names": {name} holds {bad!r}, which the table cannot. {NOTHING}')
        out.append(got)
    return out


def _world_place(x: dict, marked: bool) -> dict:
    """A place the world holds is named as its world file spells it, and its tag is the one places.json holds
    (task 8): one source for both. A different tag is refused in a chat opened under this build; an older chat's
    gives way to the data's."""
    import places
    p = places.find(x["name"])
    if p is None:
        return x
    tag = x.get("tag")
    if isinstance(tag, str) and _plain(tag) and not _same(tag, p["tag"]) and marked:
        raise ValueError(f'"names": {p["name"]} is a place the world holds, and its tag is "{p["tag"]}": give that, '
                         f'or leave the tag out and the script gives it. {NOTHING}')
    return {**x, "name": p["name"], "tag": p["tag"]}


def _cell(text: str) -> dict:
    return {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": text}]}]}


def _row(cells) -> dict:
    return {"type": "row", "content": [_cell(c) for c in cells]}


def _find_in_cell(table, row, col, old, new) -> dict:
    return {"op": "replace", "target": {"kind": "find", "text": old,
                                         "within": {"kind": "cell", "table": table, "row": row, "col": col}},
            "with": {"from": {"kind": "inline", "content": new}, "as": "text"}}


def column_ops(table: str, row_ids: list, head: list) -> list:
    """Add each missing column at the right of the table: one insert puts `-` in every row (the heading row
    becomes a heading cell), then the heading cell's `-` is replaced with the column's name."""
    ops = []
    for i, (heading, _) in enumerate(COLUMNS):
        if i < len(head):
            continue
        ops.append({"op": "insert", "target": {"kind": "blocks", "ids": list(row_ids)}, "side": "end", "each": True,
                    "source": {"as": "text", "from": {"kind": "inline", "content": EMPTY}}})
        ops.append(_find_in_cell(table, 0, i, EMPTY, heading))
    return ops


def _same(a, b) -> bool:
    import entry
    return entry.straight(_plain(a)) == entry.straight(_plain(b))


def is_visitor(tag) -> bool:
    """Whether a tag says another player's hero, however its quote mark is written (the book curls it)."""
    return _same(tag or "", VISITOR_TAG)


def holds(record, x) -> bool:
    """Whether the names table as read holds this name as given: its row with a tag, and each changing column given
    (a view) as given. A check carries a name only while the book does not hold it so."""
    if not record:
        return False
    row = next((r for r in record.get("rows", []) if r and _plain(r[0]).lower() == x["name"].lower()), None)
    if row is None or _plain(row[1] if len(row) > 1 else "") in ("", EMPTY):
        return False
    if is_visitor(x.get("tag")) and not is_visitor(row[1]):
        return False
    for col, (_, k) in enumerate(COLUMNS):
        if k in CHANGES and x.get(k) and not _same(row[col] if len(row) > col else "", x[k]):
            return False
    return True


def plan(record, due: list):
    """The ops for the names table at a save, from this chat's record of it (`record`: {"id", "head", "rows",
    "row_ids"}, as the opening read it) and the names the turns since the last save gave (`due`). Returns (ops,
    the record after them, a note or None). New names become rows with every column; an old row with no tag gets
    the one given; a name already tagged is left as it is."""
    if not due:
        return [], record, None
    if not record or not record.get("id"):
        return [], record, ("this chat's record does not hold the names table's ids, so the script cannot write "
                            "its rows: add each new name as book.md, \"Names and rulings\", shows, with a cell for "
                            "each column the table has")
    head, rows = list(record["head"]), [list(r) for r in record["rows"]]
    table, ops = record["id"], []
    width = len(COLUMNS)
    if len(head) < width:
        if len(record.get("row_ids") or []) != len(rows) + 1:
            return [], record, ("the names table has changed since the opening read it, so the script cannot add "
                                "the columns it lacks: read People and places whole and add them as book.md, "
                                "\"Names and rulings\", shows")
        ops += column_ops(table, record["row_ids"], head)
        head = [h for h, _ in COLUMNS]
        rows = [r + [EMPTY] * (width - len(r)) for r in rows]
    index = {_plain(r[0]).lower(): i for i, r in enumerate(rows) if r}
    new = []
    for x in due:
        i = index.get(x["name"].lower())
        if i is None:
            cells = [x.get(k) or EMPTY for _, k in COLUMNS]
            rows.append(cells)
            index[x["name"].lower()] = len(rows) - 1
            new.append(cells)
            continue
        row = rows[i] + [EMPTY] * (width - len(rows[i]))
        for col, (_, k) in enumerate(COLUMNS):
            if col == 0 or not x.get(k) or _same(row[col], x[k]):
                continue
            was = _plain(row[col])
            if was not in ("", EMPTY) and k not in CHANGES and not (k == "tag" and is_visitor(x[k])):
                continue                           # a tag already written is left as it is; a view is replaced
            if not any(r is rows[i] for r in new):  # a row this save adds goes in whole
                ops.append(_find_in_cell(table, i + 1, col, EMPTY if was in ("", EMPTY) else was, x[k]))
            row[col] = x[k]
        rows[i][:] = row
    if new:
        ops.append({"op": "insert", "target": {"kind": "blocks", "ids": [table]}, "side": "end",
                    "source": {"as": "blocks", "from": {"kind": "inline", "content": [_row(c) for c in new]}}})
    return ops, {**record, "head": head, "rows": rows}, None


def tagged(record) -> list:
    """The names in the table that have a tag."""
    if not record:
        return []
    col = [k for _, k in COLUMNS].index("tag")
    return [_plain(r[0]) for r in record.get("rows", [])
            if r and _plain(r[0]) and _plain(r[col] if len(r) > col else "") not in ("", EMPTY)]


def untagged(record) -> list:
    """The names in the table with no tag: every row of a table with no Tag column, or a `-` or empty tag."""
    if not record:
        return []
    col = [k for _, k in COLUMNS].index("tag")
    return [_plain(r[0]) for r in record.get("rows", [])
            if r and _plain(r[0]) and _plain(r[col] if len(r) > col else "") in ("", EMPTY)]


def row_op(table: str, cells) -> dict:
    """An insert of one row at the end of a table, as the document tool takes it."""
    return {"op": "insert", "target": {"kind": "blocks", "ids": [table]}, "side": "end",
            "source": {"as": "blocks", "from": {"kind": "inline", "content": [_row(cells)]}}}
