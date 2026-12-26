"""What this chat knows of the book between saves, so the game master never writes it out again. Standard library only.

The opening's check reads the resume block, each tab's revision and the guard for the next save; they are kept in a
small file beside the script's state. `turn --set` changes only the lines that change, and `turn --landed` takes in
the last save's reply: together they replace pasting the block, the versions, the batch and its reply at every save.
It is a convenience, never a record: with the file gone, `turn --resume --versions` and `saved` work as they always
have, and the book is the truth. This file never reads or writes the book.
"""
import json
import os
import re

import book
import entry

_HASH = re.compile(r"<codeBlock id=\\?['\"][^'\"]*['\"](?: rev=\\?['\"]\d+\\?['\"])? h=\\?['\"](\w+)")
_DOC = re.compile(r"<doc node=\\?['\"]([^'\"\\]+)\\?['\"] rev=\\?['\"](\d+)[\s\S]*?</doc>")
NONE_KEPT = ("this chat keeps no record of the book yet: make the opening's three calls and run the check (book.md, "
             "\"The check\"), or give --resume and --versions. Nothing was rolled")
# The situation is one or two sentences. Written out at every save, a long one is what makes the player wait.
SITUATION_MAX = 700
TOO_LONG = ("`situation` is {n} characters, and every save writes it out: it makes the player wait. Shorten it to where "
            "the hero stands now, in two or three sentences. First put each lasting fact where it belongs, in this "
            "save or the next: a person or place in What your hero knows, a promise, plan or debt in Unfinished "
            "business, a wish of the player's under Rulings")


# The mark an opening run under this build leaves (task 5 of 0.7.0): in such a chat every `turn` says "limits", and
# "casts" whenever a slot count goes down. A chat begun under an older build has no mark, and its turns are taken as
# before. With the file gone the mark goes too, and turns are taken as before: this file is a convenience.
MARK = "fight_rules"


def marked() -> bool:
    return _raw().get(MARK) is True


def path():
    p = entry.state_path()
    return p.with_name(p.name + ".book")


def _raw() -> dict:
    try:
        s = json.loads(path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return s if isinstance(s, dict) else {}


def load():
    s = _raw()
    return s if isinstance(s.get("resume"), dict) else None


def reads(doc, nodes) -> None:
    """Keep the doc's id and each tab's node, read at the opening's second call: a dungeon's save writes the notes
    tab's Dungeon cell and the Map tab (task 9 of 0.7.0)."""
    _write({**_raw(), "doc": doc, "nodes": nodes})


def link(url) -> None:
    """Keep the character sheet's link, read at the opening's second call, for the check to print."""
    if url:
        _write({**_raw(), "sheet_link": url})


def sheet_link():
    return _raw().get("sheet_link")


def _write(s: dict) -> None:
    p = path()
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def opened(text: str, versions: dict) -> bool:
    """After the opening's check: keep the resume block, the versions, and the guard (the Start here tab's revision
    and the block's `h`) from the paste. Says whether it did; a paste with no block keeps nothing new."""
    resume = book.parse("Start here", text).get("resume")
    if not resume or not versions:
        return False
    guard, start = None, None
    for m in _DOC.finditer(text):
        h = _HASH.search(m[0])
        if h:
            start, guard = m[1], {"ifRev": int(m[2]), "ifHash": h[1]}
    prior = _raw()
    import places
    places.forget_where()                         # the opening scene says where it is
    record = {"resume": resume, "versions": versions, "guard": guard, "start": start, "sheet_link": sheet_link(),
              MARK: True, **{k: prior[k] for k in ("doc", "nodes") if k in prior}, **_seen_safely(text, resume)}
    if prior.get("start") == start and start is not None:
        mending = _mending(resume)
        _carry(prior, record, mending)
        mark = _mark(prior, resume, guard, mending)
        if mark:
            record[MEND] = mark
    _write(record)
    return True


def _mending(resume: dict) -> bool:
    """Whether the save this chat last sent is missing from the book as read: refused, or sent with no reply and
    not landed (book.md, "A refused save"). Only then is the check one run again to mend it. A script cannot tell a
    new chat from the same chat; it can tell whether a save is still to mend, and an opening with none is fresh."""
    st = entry.load_state() or {}
    return bool(st.get("awaiting_rev")) and st.get("last_stamp") not in (None, resume.get("last_stamp") or entry.START)


def _closed(resume: dict) -> bool:
    return str((resume or {}).get("status") or "").strip().lower() == "closed"


def _close_missing(prior: dict, resume: dict) -> bool:
    """Whether the close batch this chat built is missing from the book as read: this chat's block read closed (or
    the last check found as much), and the book's block, for the same episode, does not. A close batch writes no
    entry, so the entries cannot say."""
    was = prior.get("resume") or {}
    built = _closed(was) or prior.get(MEND) == CLOSE
    return built and not _closed(resume) and was.get("episode") == resume.get("episode")


def _mark(prior: dict, resume: dict, guard, mending: bool):
    """The mark this check leaves, if any. A read older than a reply this chat has already taken in (`saved`, or
    `--landed`) cannot show whether a save is missing: it finds nothing, and leaves a standing mark as it was."""
    known = (prior.get("guard") or {}).get("ifRev")
    if guard and isinstance(known, int) and known > guard["ifRev"]:
        return prior.get(MEND)
    if mending:
        return SAVE
    return CLOSE if _close_missing(prior, resume) else None


# The mark a check leaves when it finds a save this chat built missing from the book as read: SAVE when the last
# save's rows are not the book's last (refused, or sent with no reply and not landed), CLOSE when only a close batch
# is missing. It says that a check ran and nothing more: no table, no op, nothing of what was in flight. After a
# check nothing built before it is sent again (book.md, "A refused save"); while the mark stands the script holds
# that rule, because what this chat keeps of the book is the check's read, and a batch built before the check and
# accepted after it would leave that read behind the book. SAVE is cleared by `turn --resend` or `state --drop`;
# CLOSE by the first save built on the check's read, the close built again or a turn's save when the game is played
# on (`turn --resend` builds no close batch, and leaves it); either by a later check that finds nothing missing.
MEND, SAVE, CLOSE = "mend", "save", "close"
# What the check prints as `mend` when it leaves the mark: said at the moment the old batch is still at hand.
FOUND = {
    SAVE: ("the last save this chat built is not the book's last entry: it was refused, it did not land, or the "
           "book has moved on. Send nothing built before this check. Run `turn --resend` on this paste, which "
           "builds the save again or says it landed, or `state --drop` if the moment no longer fits (book.md, \"A "
           "refused save\")"),
    CLOSE: ("the close batch this chat built is not in the book: its block does not read `episode is: closed`. "
            "Send nothing built before this check. Build the close batch again on this read with `resume-block` "
            "(book.md, \"A refused save\"), or play on from it with --prev-from-book <its last stamp>"),
}
SENT_AGAIN = ("the check found a save this chat built missing from the book, and nothing built before a check is "
              "sent again after it. {flag} gives the reply of one that was: what this chat keeps of the book is "
              "older than that save, and the next save would write its names and its save number a second time. "
              "Make calls 2 and 3 again and run the check (book.md, \"A refused save\"); then run this again "
              "{then}. Nothing was rolled")
UNMENDED = ("the check found a save this chat built missing from the book. Before anything else, build it again "
            "with `turn --resend` on that check's paste, or drop it with `state --drop` (book.md, \"A refused "
            "save\"). If you sent it again after the check, make calls 2 and 3 again and run the check instead. "
            "Nothing was rolled")
NEWER = ("the paste is not the read this chat's check ran on (save number {then} there, {now} here): the book has "
         "changed since. Run the check on this paste, then `turn --resend` again. Nothing was built")


def found():
    """For the check, once it has kept its read: what it found missing, and what to do, or None."""
    return FOUND.get(_raw().get(MEND))


def go_on(flag=None, then=None) -> None:
    """Refuses a `turn` or a `resume-block` while a check's mark stands, before anything is rolled or kept. `flag`
    is the option that gives a save's reply (`--landed`, `--doc-rev`), when one was given: since the check, only
    a batch built before it can have been answered. With no reply given, a missing save is mended first; a missing
    close batch stops nothing, since the close built again and the game played on both start from the check's
    read (`_built` clears the mark at the first save either builds)."""
    mark = _raw().get(MEND)
    if not mark:
        return
    if flag:
        raise ValueError(SENT_AGAIN.format(flag=flag, then=then))
    if mark == SAVE:
        raise ValueError(UNMENDED)


def _built(s: dict) -> None:
    """A save was built on the check's read: a close batch missing from the book is no longer what goes next."""
    if s.get(MEND) == CLOSE:
        s.pop(MEND)


def same_read(text: str) -> None:
    """`turn --resend` while a check's mark stands: the paste must be the read that check ran on, since the ops
    are built from what the check kept of it. A paste that shows another save number is a later read."""
    s = _raw()
    if not s.get(MEND):
        return
    block, kept = book.parse("Start here", text).get("resume") or {}, s.get("resume") or {}
    if block and any(block.get(k) != kept.get(k) for k in ("save", "last_stamp", "last_entry", "status")):
        raise ValueError(NEWER.format(then=kept.get("save"), now=block.get("save")))


def _in_book(table, name: dict) -> bool:
    """Whether the book as read holds this name with a tag, and with the view of the hero it was given, if any."""
    import names
    return names.holds(table, name)


def _carry(prior: dict, record: dict, mending: bool) -> None:
    """The same book read again with this chat's record beside it. After a check nothing built before it is sent
    again: a save is built again by `turn --resend`, a close batch by `resume-block`, both from this read (book.md,
    "A refused save"). So no table state crosses a check, only what the book as read does not hold: a name it
    shows as given is not carried, a card row it shows makes the card done, and every op is built from this
    read's own tables, so a column already there is never inserted again. While a save is to mend, the mark
    that the names were refused and a card still waiting on that save go with it; a fresh opening drops both."""
    _carry_dungeon(prior.get(DUNGEON), record.get(DUNGEON))
    if record.get(RULING) == OWED and (prior.get(RULING) in (OWED, SENT) or prior.get(RULING_TOLD)):
        record[RULING_TOLD] = True                # its sentence was told at this book's last check
    if record.get(RULING) == OWED and (prior.get(RULING) == SENT or prior.get(RULING_PLAIN)):
        record[RULING_PLAIN] = True               # a save that carried it is not in the book: its line alone now
    fresh = record.get(NAMES)
    held = []
    for x in list(prior.get(NAMES_DUE) or []) + list(prior.get(SENT_NAMES) or []):
        if not _in_book(fresh, x) and x not in held:
            held.append(x)
    if held:
        record[NAMES_DUE] = held
    if mending:
        if prior.get(NAMES_REFUSED) and not _every_column(fresh):
            record[NAMES_REFUSED] = True
        if prior.get(CARD_TURN):
            record[CARD_TURN] = True
    if record.get(CARD) == DONE:
        return
    was = prior.get(CARD)
    if was == SENT and CARD not in record and not mending:
        record[CARD] = DONE                       # landed, in a book whose choices table was not read
    elif was in (OWED, SENT):
        record[CARD] = OWED                       # shown already; its row is not in the book as read
    elif was == DONE and record.get(CARD) == OWED:
        record[CARD] = DONE
    else:
        return
    record.pop("card_now", None)


def _carry_dungeon(was, fresh) -> None:
    """What this chat did in a dungeon since the book's cell, carried across a check when the book's cell is still one
    this chat knew (the book as read, or the save it sent). The Map's ids stay the book's: a save that made the tab
    and did not land made nothing."""
    if not was or not fresh or not was.get("now") or was["now"] in (fresh.get("book"),):
        return
    if fresh.get("book") not in (was.get("book"), was.get("sent")):
        return
    import dungeon
    now = dungeon.State.parse(was["now"])
    if now.ref == (dungeon.State.parse(fresh["book"]).ref if fresh.get("book") else None):
        book_st = dungeon.State.parse(fresh["book"])
        now.m, now.M = book_st.m, book_st.M
    elif fresh.get("book"):
        return
    else:
        now.m, now.M = "-", now.M if now.M != "?" else "-"
    fresh["now"] = now.text()


def _every_column(table) -> bool:
    """Whether the names table as read has every column (task 7 of 0.7.0 added one after task 6's Tag)."""
    import names
    return bool(table) and len(table.get("head") or []) >= len(names.COLUMNS)


# What task 6 of 0.7.0 keeps from the check's paste: who is in the party and their sheet values (for the hit point
# lines `turn` prints), the names table (for its tags) and the choices table (for the settings card's row).
PARTY, NAMES, TALK, CARD, NAMES_DUE, SENT_OPS = "party", "names", "talk", "card", "names_due", "sent_ops"
# Task 9's: the notes tab's Steps table (its id, how many rows, the Dungeon row's number) and the Dungeon cell as the
# book holds it (`book`), as this chat has it now (`now`), and as the last save sent it (`sent`).
DUNGEON = "dungeon"
# The names the last save's `names_ops` wrote, kept until it lands; and the mark that the document tool refused a
# save's names member in this chat (`state --names-refused`): no more `names_ops`, and no tag is required.
SENT_NAMES, NAMES_REFUSED = "sent_names", "names_refused"
# The card came in a turn due a save, and its reply waits on that save.
CARD_TURN = "card_turn"
# The card's state: WAIT until the first scene of episode 1 is over; OWED once shown, until a save writes its row;
# SENT once a save carries the row, until the next turn shows it landed; DONE after.
WAIT, OWED, SENT, DONE = "wait", "owed", "sent", "done"
# Task 10's Ruling for a book last saved before 0.7.0 (book.retired_owed): OWED from the check, SENT once a save carries
# it, DONE once that save landed. Every check works it out afresh from the book as read, whose version line the same
# save brings up to date, so nothing of it is carried across a check but whether its sentence was told already.
RULING, RULING_TOLD, RULING_PLAIN = "ruling", "ruling_told", "ruling_plain"


def past_first_scene(episode, scene, status=None) -> bool:
    try:
        episode, scene = int(episode or 1), int(scene or 1)
    except (TypeError, ValueError):
        return False
    return episode > 1 or scene > 1 or str(status or "").strip().lower() == "closed"


def _seen_safely(text: str, resume: dict) -> dict:
    """A convenience never stops the check: a paste it cannot read keeps none of it."""
    try:
        return seen(text, resume)
    except (ValueError, KeyError, TypeError, AttributeError):
        return {}


def seen(text: str, resume: dict) -> dict:
    """The party, the names table and the choices table in the check's paste, and where the settings card stands."""
    import status
    out, resume = {}, resume or {}
    party = book.party(text)
    if party:
        out[PARTY] = party
    table = book.names_table(text, (resume or {}).get("names"))
    if table:
        out[NAMES] = table
    steps = book.steps_table(text)
    if steps and steps.get("id"):
        row = next((i for i, r in enumerate(steps["rows"], 1) if r and r[0].strip() == book.DUNGEON_ROW), None)
        cell = steps["rows"][row - 1][1].strip() if row and len(steps["rows"][row - 1]) > 1 else None
        cell = None if cell in (None, "", "-") else cell
        out[DUNGEON] = {"table": steps["id"], "count": len(steps["rows"]), "row": row, "book": cell, "now": cell,
                        "sent": None}
    talk = book.talk_table(text, (resume or {}).get("talk"))
    if talk:
        out[TALK] = {"id": talk["id"], "rows": talk["rows"]}
        if talk["id"] and book.retired_owed(resume.get("game_version"), talk):
            out[RULING] = OWED                    # its ops are built from the cell and the sentence as read
            out[TALK].update({"rulings": book.rulings_read(text), "sentence": book.sentence_shown(text)})
        if any(r and r[0].strip() == status.CARD_ROW[0] for r in talk["rows"]):
            out[CARD] = DONE
        elif past_first_scene(resume.get("episode"), resume.get("scene"), resume.get("status")):
            out[CARD] = OWED
            out["card_now"] = True             # shown at this opening, after the recap, above the choices
        else:
            out[CARD] = WAIT
    return out


def party():
    return _raw().get(PARTY)


def names_record():
    return _raw().get(NAMES)


def book_names() -> list:
    """Every name this chat knows the book holds or will hold: the names table as read, then the names given since,
    each a dict by the table's column keys (places.py reads its made places and known names from them)."""
    import names
    s = _raw()
    keys = [k for _, k in names.COLUMNS]
    out = [dict(zip(keys, r)) for r in (s.get(NAMES) or {}).get("rows", []) if r]
    return out + list(s.get(SENT_NAMES) or []) + list(s.get(NAMES_DUE) or [])


def ruling_told() -> bool:
    """Whether the check just found the Ruling still owed after a check that already gave it (the same book read
    again, as when a save is mended): its sentence is not said twice."""
    return bool(_raw().get(RULING_TOLD))


def card_at_opening() -> bool:
    """Whether the check just found a book past its first scene that has never shown the card."""
    s = _raw()
    if s.pop("card_now", None):
        _write(s)
        return True
    return False


def extras(out: dict, given_names: list, fight_round=None, resend=False) -> dict:
    """After a turn: the hit point lines when a round is fought or hit points change, the settings card when the
    first scene of episode 1 is over, and at a save the ops for the names table (`names_ops`) and the card's row on
    How you like to play (`talk_ops`). `--resend` gives again the ops of the save it sends again. With no record
    (the check not run in this chat), only what needs none."""
    import names
    import status
    s = _raw()
    if not s:
        if given_names:
            out["names_note"] = ("this chat keeps no record of the names table: add each new name as book.md, "
                                 "\"Names and rulings\", shows")
        return out
    if resend:
        if not out.get("save_now"):               # that save landed after all: nothing of it is sent again
            _landed_ops(s)
        elif s.get(SENT_OPS):                     # sent again on the same read: the same ops
            out.update(s[SENT_OPS])
        else:                                     # the check ran again: built afresh on its read
            _save_ops(s, out)
        if s.get(MEND) == SAVE:                   # mended: built again on the check's read, or shown to have landed
            s.pop(MEND)
        _write(s)
        return out
    _landed_ops(s)
    e = out.get("entry") or {}
    party = s.get(PARTY)
    if party:
        moved = False
        for c in e.get("changes", []):
            party["sheet"][c["field"]] = c["after"]
            moved = moved or status.is_hp_field(c["field"])
        if fight_round is not None or moved:
            lines = status.party_lines(party["hero"], party["companions"], party["sheet"])
            if lines:
                out["status_lines"] = lines
    play = e.get("kind", "play") not in ("feedback",)
    if play and s.get(CARD) == WAIT and past_first_scene(e.get("episode"), e.get("scene")):
        out["card"] = status.CARD
        s[CARD] = OWED
        if out.get("save_now"):
            s[CARD_TURN] = True                   # told only once its save is accepted
    s[NAMES_DUE] = (s.get(NAMES_DUE) or []) + list(given_names or [])
    if out.get("save_now"):
        _save_ops(s, out)
        _built(s)
    _write(s)
    return out


def _landed_ops(s: dict) -> None:
    """The last save landed: what it carried is in the book."""
    if s.get(CARD) == SENT:
        s[CARD] = DONE
    if s.get(RULING) == SENT:
        s[RULING] = DONE
    dg = s.get(DUNGEON)
    if dg and dg.get("sent"):
        dg["book"], dg["sent"] = dg["sent"], None
    for k in (SENT_OPS, SENT_NAMES, CARD_TURN):
        s.pop(k, None)


REFUSED_NOTE = ("the document tool refused the names table's ops in this chat: write no new column and no names "
                "rows; offer each name with its tag in words (telling.md, \"Choices\")")


def _save_ops(s: dict, out: dict) -> None:
    """At a save: the names table's ops from the names held since the last save, and the card's row if owed."""
    import names
    import status
    sent = {}
    due = {}
    for x in s.get(NAMES_DUE) or []:              # a name given twice: one, each cell from the last that gave it
        due[x["name"].lower()] = {**due.get(x["name"].lower(), {}), **{k: v for k, v in x.items() if v}}
    due = list(due.values())
    s[NAMES_DUE] = []
    if due and s.get(NAMES_REFUSED):
        out["names_note"] = REFUSED_NOTE
    elif due:
        ops, s[NAMES], note = names.plan(s.get(NAMES), due)
        if ops:
            sent["names_ops"] = ops
            s[SENT_NAMES] = due
        if note:
            out["names_note"] = note
    talk = s.get(TALK) or {}
    if s.get(CARD) == OWED and talk.get("id"):
        sent["talk_ops"] = [names.row_op(talk["id"], status.CARD_ROW)]
        talk["rows"] = talk.get("rows", []) + [list(status.CARD_ROW)]
        s[CARD] = SENT
    if s.get(RULING) == OWED and talk.get("id"):  # in the same member as the card's row: one member a tab
        ops, _ = book.retired_ops({**talk, "plain": s.get(RULING_PLAIN)})   # from the book as read, never a save
        sent["talk_ops"] = sent.get("talk_ops", []) + ops
        s[RULING] = SENT
    members = _dungeon_members(s)
    if members:
        sent["dungeon_members"] = members
    out.update(sent)
    if sent:
        s[SENT_OPS] = sent


def _dungeon_members(s: dict) -> list:
    """At a save: the Dungeon cell written as this chat has it now, and the Map tab's members for the rooms seen
    since the book's cell. The cell's row is added at the end of the Steps table the first time."""
    import dungeon
    import names
    dg = s.get(DUNGEON)
    if not dg or not dg.get("now") or dg["now"] == dg.get("book"):
        return []
    now = dungeon.State.parse(dg["now"])
    before = dungeon.State.parse(dg["book"]) if dg.get("book") else None
    nodes = s.get("nodes") or {}
    if now.M in ("-", "") and nodes.get(dungeon.MAP_TAB):
        now.M = nodes[dungeon.MAP_TAB]           # a Map tab the opening's read showed
    members, now = dungeon.map_members(dungeon.build(now.ref), before, now, s.get("doc") or "<the doc>")
    text = now.text()
    if dg.get("row") is None:
        op = names.row_op(dg["table"], [book.DUNGEON_ROW, text])
        dg["count"] = dg.get("count", 0) + 1
        dg["row"] = dg["count"]
    else:
        op = names._find_in_cell(dg["table"], dg["row"], 1, dg["book"], text)
    notes = nodes.get(book.TAB["Behind the screen"], "<Game master's notes node>")
    members.append({"verb": "update", "ref": {"object": "node", "id": notes}, "engine": "prose",
                    "payload": {"ops": [op]}})
    dg["now"] = dg["sent"] = text
    return members


def dungeon_record():
    """This chat's record of the Dungeon cell, or None when the check has not run or read no ids."""
    return _raw().get(DUNGEON)


def set_dungeon(text: str) -> None:
    s = _raw()
    if not s.get(DUNGEON):
        raise ValueError(NONE_KEPT)
    s[DUNGEON]["now"] = text
    _write(s)


def close_ops(out: dict, given_names: list) -> dict:
    """`resume-block --names`: the close is a save. Each untagged name `close-check` listed gets its tag, with any
    names still held, in `names_ops`, a member of the close batch; and the card's row if it is owed."""
    s = _raw()
    if not s:
        if given_names:
            out["names_note"] = ("this chat keeps no record of the names table: give each name its tag by hand, "
                                 "as book.md, \"Names and rulings\", shows")
        return out
    _landed_ops(s)
    _built(s)                                     # the close batch built again on the check's read
    s[NAMES_DUE] = (s.get(NAMES_DUE) or []) + list(given_names or [])
    _save_ops(s, out)
    _write(s)
    return out


def names_refused() -> dict:
    """`state --names-refused`: the document tool refused a save's names member. The save goes again without it;
    for the rest of this chat `turn` gives no `names_ops`, and a name needs no tag."""
    s = _raw()
    if not s:
        return {"names_refused": False, "note": "this chat keeps no record: nothing to change"}
    s[NAMES_REFUSED] = True
    s.pop(SENT_NAMES, None)
    s[NAMES_DUE] = []
    if s.get(SENT_OPS):
        s[SENT_OPS].pop("names_ops", None)
    _write(s)
    return {"names_refused": True}


def tags_required() -> bool:
    """A chat opened under this build refuses a name with no tag, until the names member was refused in it."""
    s = _raw()
    return s.get(MARK) is True and not s.get(NAMES_REFUSED)


def drop_held() -> None:
    """`state --drop`: the names the dropped moments gave go with them. A card that came with a dropped moment
    never reached the player and waits to be given again; one shown already still owes its row."""
    s = _raw()
    if not s:
        return
    for k in (NAMES_DUE, SENT_NAMES, SENT_OPS):
        s.pop(k, None)
    dg = s.get(DUNGEON)
    if dg:                                        # the dungeon goes back to where its last save left it
        dg["now"], dg["sent"] = dg.get("book"), None
    if s.get(MEND) == SAVE:                       # the save to mend goes with its moments; a close batch does not
        s.pop(MEND)
    if s.pop(CARD_TURN, None) and s.get(CARD) in (OWED, SENT):
        s[CARD] = WAIT
    elif s.get(CARD) == SENT:
        s[CARD] = OWED
    if s.get(RULING) == SENT:                     # its save went with the moments: the next save carries it
        s[RULING] = OWED
    _write(s)


def keep(resume: dict = None, versions: dict = None, guard: dict = None) -> None:
    """Bring the record up to date after `saved`, `resume-block` or a turn given --resume."""
    s = load() or {"versions": {}, "guard": None, "start": None, **_raw(), "resume": None}
    if resume is not None:
        s["resume"] = resume
    if s["resume"] is None:
        return
    s["versions"] = {**(s["versions"] or {}), **(versions or {})}
    if guard:
        s["guard"] = guard
    _write(s)


def _lines(given) -> dict:
    """The resume lines to change, by key (`situation`, `question`) or as the book labels them."""
    if not isinstance(given, dict):
        raise ValueError("--set is a JSON object of the resume block's lines that change, like "
                         '{"situation": "...", "question": "..."}. Nothing was rolled')
    labels = {label: key for key, label, _ in book.RESUME}
    keys = {key for key, _, _ in book.RESUME}
    script = {"last_entry", "last_stamp", "save", "versions", "game_version"}
    out = {}
    for k, v in given.items():
        key = k if k in keys else labels.get(" ".join(str(k).split()))
        if key is None:
            raise ValueError(f"--set: the resume block has no line {k!r}. Nothing was rolled")
        if key in script:
            raise ValueError(f"--set: the script fills in {k!r} itself; leave it out. Nothing was rolled")
        out[key] = v
    return out


def _landed(s: dict, given) -> dict:
    """The record with the last save's reply taken in: {"<node>": <rev>, ..., "hash": "<the block's h>"}."""
    if not isinstance(given, dict) or not given:
        raise ValueError('--landed takes the save\'s reply: {"<each tab written>": <its rev>, "hash": "<the h of '
                         'the resume block in it>"}. Nothing was rolled')
    revs = {k: v for k, v in given.items() if k != "hash"}
    book.merge_versions(None, revs)
    versions = {**s["versions"], **revs}
    start, h = s.get("start"), given.get("hash")
    if not isinstance(h, str) or not h.strip():
        raise ValueError("--landed needs \"hash\": the h of the resume block (<codeBlock ... h='...'>) in the save's "
                         "reply. Nothing was rolled")
    if start is None:
        raise ValueError("this chat's record does not know the Start here tab (it began with --resume): run `saved` on "
                         "that save's batch and reply, and give this turn --doc-rev in place of --landed. Nothing was "
                         "rolled")
    if start not in revs:
        raise ValueError(f"--landed must give the Start here tab's rev ({start}): every save writes its resume "
                         "block. Nothing was rolled")
    st = entry.load_state()
    if st and st.get("awaiting_rev") and s.get("guard") and revs[start] <= s["guard"]["ifRev"]:
        # the reply of an earlier save, given again: taking it would drop the rows of the save still awaited
        raise ValueError(f"--landed gives an earlier save's reply (Start here at {revs[start]}, already known): the "
                         "last save this chat was told to send is not shown to have landed. Give its own reply, or, "
                         "if it was refused or never sent, see book.md, \"A refused save\". Nothing was rolled")
    return {**s, "versions": versions, "guard": {"ifRev": revs[start], "ifHash": h.strip()}}


def inputs(set_arg, landed_arg):
    """`turn`'s (and `resume-block`'s) --set and --landed, checked before any die: (record, resume, versions)."""
    s = load()
    if s is None:
        raise ValueError(NONE_KEPT)
    if landed_arg is not None:
        s = _landed(s, book.json_arg(landed_arg, "--landed"))
    changed = _lines(book.json_arg(set_arg, "--set")) if set_arg is not None else {}
    resume = {**s["resume"], **changed}
    book.turn_inputs(json.dumps(resume), json.dumps(s["versions"]))  # every refusal the long form makes
    return s, resume, s["versions"]


def after_turn(s: dict, resume: dict, out: dict) -> dict:
    """Keep what this turn changed, saved or held, and give a save its guard."""
    saved = (out.get("resume") or {}).get("state")
    _write({**s, "resume": saved or resume})
    if out.get("save_now"):
        out["guard"] = s["guard"]
        n = len(str(resume.get("situation") or ""))
        if n > SITUATION_MAX:
            out["shorten"] = TOO_LONG.format(n=n)
    return out
