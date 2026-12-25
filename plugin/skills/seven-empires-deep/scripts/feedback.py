"""Notes for the game's maker: the rows of kind `feedback`, and the email link that carries them. Standard library only.

Nothing here sends anything, and nothing leaves the player's account by itself. It builds a `mailto:` link: tapped,
it opens the player's own email with the notes filled in, and nothing is sent unless they press send. Also `show`,
the line the game master shows as it stands. The address and the subject are read from data/maker.json, the one
place the address is written; the version from the plugin's manifest.
"""
import json
import urllib.parse
from pathlib import Path

import book
import entry

HERE = Path(__file__).resolve().parent
MAKER = HERE / "data" / "maker.json"
LINK_MAX = 1800  # a longer link may be cut short by a phone's mail app
NONE_SHOW = 'Anything to tell the maker of this game? Say "feedback:" and your words, any time.'
# Each line in the singular (one note) and the plural (more than one).
SHOW = ("You left 1 note for the maker. [Send it]({link}): it opens your own email, and nothing is sent unless you "
        "press send. Or email it to {to}.",
        "You left {count} notes for the maker. [Send them]({link}): it opens your own email, and nothing is sent "
        "unless you press send. Or email them to {to}.")
LEFT_OUT = (" The link leaves out the oldest note: it is in your saved game, under What happened.",
            " The link leaves out the {n} oldest: they are in your saved game, under What happened.")
CUT = (" The link holds only the start of it: all of it is in your saved game, under What happened.",
       " The link holds only the start of the newest: all of it is in your saved game, under What happened.")
NEWLINE = "\r\n"  # a line break in a mailto body (RFC 6068)


def maker() -> dict:
    data = json.loads(MAKER.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(isinstance(data.get(k), str) and data[k].strip()
                                             for k in ("feedback_to", "subject")):
        raise ValueError(f"{MAKER.name} needs feedback_to and subject, each text")
    return data


version = book.version  # the plugin's version, read one way for every script


def notes(rows: list) -> list:
    """Each note in `rows`, in book order: its episode, its scene, the player's words, and the version it was left
    under (None for a note saved before 0.4.0, whose row does not say)."""
    return [{"episode": e.get("episode", 0), "scene": e.get("scene", 0), "words": entry.feedback_words(e["true"]),
             "version": entry.feedback_version(e["true"])} for e in rows if entry.is_feedback(e)]


def _quote(text: str) -> str:
    return urllib.parse.quote(text, safe="")


def link(to: str, subject: str, kept: list, ver: str) -> str:
    """The `mailto:` link: the subject with the version in brackets; the body each note with its episode and
    scene, and its own version after the words when it names one other than `ver`; then the version."""
    def line(n):
        own = n.get("version")
        return f"Episode {n['episode']}, scene {n['scene']}: {n['words']}" + (f" ({own})" if own and own != ver else "")
    body = (NEWLINE * 2).join([line(n) for n in kept] + [f"Version {ver}"])
    return f"mailto:{to}?subject={_quote(f'{subject} ({ver})')}&body={_quote(body)}"


def _fit(to, subject, kept, ver):
    """(link, cut): the newest note alone, its words cut with a trailing `…` until the link fits."""
    words = kept[-1]["words"]
    for k in range(len(words) - 1, -1, -1):
        one = [{**kept[-1], "words": words[:k].rstrip() + "…"}]
        got = link(to, subject, one, ver)
        if len(got) <= LINK_MAX:
            return got
    raise ValueError("the maker's address and subject alone are too long for a link")


def send(all_notes: list) -> dict:
    """`count`, `notes`, `link`, `left_out` (the oldest notes the link has no room for) and `show`. A link longer
    than LINK_MAX leaves out the oldest notes until it fits; one note too long even alone is cut to fit."""
    m, ver = maker(), version()
    to, subject = m["feedback_to"], m["subject"]
    out = {"count": len(all_notes), "notes": list(all_notes), "link": None, "left_out": 0, "show": NONE_SHOW}
    if not all_notes:
        return out
    kept = list(all_notes)
    url = link(to, subject, kept, ver)
    while len(url) > LINK_MAX and len(kept) > 1:
        kept.pop(0)
        url = link(to, subject, kept, ver)
    cut = len(url) > LINK_MAX
    if cut:
        url = _fit(to, subject, kept, ver)
    left = len(all_notes) - len(kept)
    many = len(all_notes) > 1
    show = SHOW[many].format(count=len(all_notes), link=url, to=to) \
        + (LEFT_OUT[left > 1].format(n=left) if left else "") + (CUT[many] if cut else "")
    return {**out, "link": url, "left_out": left, "show": show}


def feedback_command(tab: str, text: str) -> dict:
    """`hugh.py feedback --tab`: every note in a pasted What happened tab. A row that cannot be read is passed over
    here, so a damaged row never keeps the player's notes from them; the check names it."""
    return send(notes(book.read_chronicle(tab, text)["rows"]))
