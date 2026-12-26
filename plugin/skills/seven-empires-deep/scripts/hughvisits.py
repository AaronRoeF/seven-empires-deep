"""Brother Hugh's visits: when he is due, and the campaign's ladder of steps and wants.

Every number is read from data/rules.json under `hugh`; the rows are in data/tables.json (hugh_steps, hugh_wants).
"""
import re
from pathlib import Path

import cipher
import dice
import rules
import worldturn


SEALED = Path(__file__).resolve().parent / "data" / "sealed.json"
# The one rhythm of his visits. rules.json still lists others; none is offered to the player, who never
# chooses how often he comes (the owner, 2026-12-16).
RHYTHM = "normal"


def _setting(setting: str) -> dict:
    return rules.pick(rules.data()["hugh"]["settings"], setting, "setting")


def due(episode: int, last_seen: int, setting: str, rng) -> bool:
    """Is he due at this episode? A gap, then a chance each episode; on the settings that name one, he is
    always due at the episode the first return falls by, if he has not been seen since the first."""
    return due_and_log(episode, last_seen, setting, rng)["due"]


def due_and_log(episode: int, last_seen: int, setting: str, rng) -> dict:
    """{"due", "log"}: the chance is one hidden die, logged under its neutral label (`World roll V: 3`); with no die
    rolled (inside the gap, or due by the first return) the log is empty."""
    cfg = _setting(setting)
    for name, v, least in (("episode", episode, 1), ("last_seen", last_seen, 0)):
        if not isinstance(v, int) or isinstance(v, bool) or v < least:
            raise ValueError(f"{name} must be a whole number, {least} or more")
    if (last_seen <= rules.data()["hugh"]["first_seen_episode"] and "first_return_by" in cfg
            and episode >= cfg["first_return_by"]):
        return {"due": True, "log": []}
    if episode - last_seen < cfg["min_gap"]:
        return {"due": False, "log": []}
    r = dice.roll(f"d{cfg['one_in']}", rng)["total"]  # what dice.one_in rolls: due on a 1
    label = f"{rules.data()['clocks']['label']} {rules.data()['hugh']['letter']}"
    return {"due": r == 1, "log": [dice.hidden_line(label, r)]}


def ladder(rng) -> str:
    """This campaign's ladder: a table reference like "H2.W5" (the steps' row, then what he wants of this hero)."""
    t = worldturn.tables()
    return f"H{dice.draw(len(t['hugh_steps']), rng) + 1}.W{dice.draw(len(t['hugh_wants']), rng) + 1}"


def read_ladder(ref: str) -> dict:
    """The steps and the want's label for a ladder reference. The want's text is in the sealed file, by label."""
    m = re.fullmatch(r"H(\d+)\.W(\d+)", ref) if isinstance(ref, str) else None
    if not m:
        raise ValueError(f"not a ladder reference: {ref!r}")
    t = worldturn.tables()
    h, w = int(m.group(1)), int(m.group(2))
    if not (1 <= h <= len(t["hugh_steps"]) and 1 <= w <= len(t["hugh_wants"])):
        raise ValueError(f"no such row in {ref!r}")
    want = t["hugh_wants"][w - 1]["label"]
    # `note` is the book's name for that sealed row, so no row-to-note counting is left to the game master.
    return {"ref": ref, "steps": t["hugh_steps"][h - 1]["steps"], "want_label": want,
            "note": cipher.note_of(want, SEALED)}


def due_command(episode: int, last_seen: int, setting: str, rng=None) -> dict:
    return due_and_log(episode, last_seen, setting, rng)


def ladder_command(rng=None) -> dict:
    return read_ladder(ladder(rng))
