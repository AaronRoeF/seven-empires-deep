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
    _write({"resume": resume, "versions": versions, "guard": guard, "start": start, "sheet_link": sheet_link()})
    return True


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
