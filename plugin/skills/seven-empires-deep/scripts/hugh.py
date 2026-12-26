#!/usr/bin/env python3
"""Seven Empires Deep's script. Run as: python3 hugh.py <command> ...

Parses arguments, calls the modules, prints one line of JSON. Standard library only.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit  # noqa: E402
import book  # noqa: E402
import cipher  # noqa: E402
import crossing  # noqa: E402
import dice  # noqa: E402
import dungeon  # noqa: E402
import entry  # noqa: E402
import feedback  # noqa: E402
import fights  # noqa: E402
import herocard  # noqa: E402
import hughvisits  # noqa: E402
import rules  # noqa: E402
import names  # noqa: E402
import places  # noqa: E402
import session  # noqa: E402
import status  # noqa: E402
import threats  # noqa: E402
import worldturn  # noqa: E402
import xp  # noqa: E402


def _parser():
    p = argparse.ArgumentParser(prog="hugh.py")
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("roll", help="roll dice, e.g. 2d6+3")
    r.add_argument("expr")
    r.add_argument("--label", default="Roll")
    r.add_argument("--hidden", action="store_true")
    r.add_argument("--neutral", default=None)
    r.add_argument("--damage", action="store_true", help="the roll is damage: shown as damage")
    r.add_argument("--side", choices=("player", "other"), default=None,
                   help="whose roll: player (the hero's, a companion's: shown) or other (behind the screen); required")

    t = sub.add_parser("test", help="roll a d20 test against a target")
    t.add_argument("--mod", type=int, default=None, help="a number already recorded as a modifier")
    t.add_argument("--score", type=int, default=None, help="an ability score as the sheet shows it, in place of --mod")
    t.add_argument("--prof", type=int, default=None, help="the proficiency bonus, added; only with --score")
    t.add_argument("--target", type=int, required=True)
    t.add_argument("--label", required=True)
    t.add_argument("--adv", action="store_true")
    t.add_argument("--dis", action="store_true", help="with --adv too, the two cancel: one d20")
    t.add_argument("--attack", action="store_true")
    t.add_argument("--hidden", action="store_true")
    t.add_argument("--neutral", default=None)
    t.add_argument("--side", choices=("player", "other"), default=None,
                   help="whose test: player (the hero's, a companion's: shown) or other (behind the screen); required")

    def chain(sp):
        sp.add_argument("--n", type=int, default=None, help="number of the entry to write, when the script cannot work it out")
        g2 = sp.add_mutually_exclusive_group()
        g2.add_argument("--doc-rev", default=None, help="the revision the last write returned")
        g2.add_argument("--prev-from-book", default=None, metavar="STAMP",
                        help="the last stamp, just read back from the book (START for a new book)")

    m = sub.add_parser("mint", help="make one chronicle entry from rolls already made")
    m.add_argument("--true", required=True)
    m.add_argument("--rolls", default="[]", help="JSON list of roll records")
    m.add_argument("--changes", default="[]", help="JSON list of {field, before, after}")
    m.add_argument("--kind", default="play")
    m.add_argument("--episode", type=int, default=None)
    m.add_argument("--scene", type=int, default=None)
    chain(m)

    tn = sub.add_parser("turn", help="roll, record and say whether to save now")
    tn.add_argument("--spec", default=None, help='JSON: {"true": "", "episode": 1, "scene": 1, "tests": [], "rolls": [], '
                    '"changes": []}. A test is {"label", "mod"} (or "score" and "prof" in place of "mod") with "rung" '
                    '(easy, moderate, hard, formidable), '
                    'or with "target" and "attack": true (against armour) or "against": "stated" or "contest". '
                    'With "kind": "player-rolled", every test and roll gives the dice the player rolled as "rolled": '
                    'a whole number, two for advantage or disadvantage ([4, 17]), or an expression\'s dice in order; '
                    'no other kind takes "rolled"')
    tn.add_argument("--fight-round", type=int, default=None)
    tn.add_argument("--force-save", action="store_true")
    tn.add_argument("--hold", action="store_true", help='a note for the maker ("kind": "feedback") whose message '
                    "also holds an action: kept for that action's save, which writes it first")
    tn.add_argument("--resend", default=None, metavar="TAB", help="after a save refused because another chat wrote "
                    "first: the opening's calls 2 and 3, read again, on standard input as for the check, with the "
                    "chronicle tab's name; the entries this chat holds, re-stamped onto the book's last, their rolls "
                    "as they were. No --spec; nothing rolled")
    tn.add_argument("--resume", default=None, help="JSON: the resume block as the book holds it (parse-book gives it, then a save's or a "
                    "close's state), with any lines to change; needs --versions; gives the save number and the "
                    "block's next text")
    tn.add_argument("--versions", default=None, help="JSON: each tab's revision, from the opening's check or the last "
                    "saved; merged into the block's own (needed with --resume)")
    tn.add_argument("--set", dest="set_lines", default=None, metavar="JSON", help="in place of --resume and "
                    "--versions, once the opening's check has run in this chat: only the resume lines that change, "
                    'like {"situation": "...", "question": "..."}; {} for none')
    tn.add_argument("--word-back", action="store_true", help="another player's word back pasted into this game, on "
                    "standard input as pasted: it is this turn's row, its words the script's (the --spec gives no "
                    "\"true\", changes, tests or rolls), and nothing in it changes the sheet")
    tn.add_argument("--landed", default=None, metavar="JSON", help="with --set, the turn after a save, in place of "
                    '`saved` and --doc-rev: {"<each tab written>": <its rev in the reply>, "hash": "<the resume '
                    'block\'s h in the reply>"}')
    chain(tn)

    def from_tab(sp):
        sp.add_argument("--tab", default=None, metavar="NAME",
                        help='read the entries from this tab\'s Markdown on standard input, as pasted from a '
                             'document read (e.g. "What happened"); sheet tables pasted after it are read too')

    v = sub.add_parser("verify", help="check a chain of entries against the sheet")
    v.add_argument("--rows", default=None, help="JSON list of entries")
    v.add_argument("--sheet", default="{}", help="JSON object of field values")
    from_tab(v)
    v.add_argument("--anchor", default=None, help="the stamp at the last close, in place of START")

    au = sub.add_parser("audit", help="the softness audit over the entries")
    au.add_argument("--rows", default=None, help="JSON list of entries")
    from_tab(au)
    au.add_argument("--anchor", default=None, help="with --tab: audit only the entries after this stamp")
    au.add_argument("--plans", default="[]", help="JSON list of plan references, the last few episodes, newest last")

    cc = sub.add_parser("close-check", help="check the book at an episode's close and build the closing card's facts")
    cc.add_argument("--rows", default=None, help="JSON list of entries")
    cc.add_argument("--sheet", default="{}", help="JSON object of field values")
    from_tab(cc)
    cc.add_argument("--plan", required=True, help="the closing episode's plan reference")
    cc.add_argument("--plans", default="[]", help="JSON list of plan references, the last few episodes, newest last")
    cc.add_argument("--narrated", default="[]", help='JSON list of awards told to the player, e.g. [{"xp": 150}]')
    cc.add_argument("--anchor", default=None, help="the stamp at the last close, in place of START")
    cc.add_argument("--level", type=int, default=None, help="the level on Start here: the level in effect")

    fb = sub.add_parser("feedback", help="the player's notes for the game's maker in a What happened tab, the email "
                        "link that carries them, and the line to show")
    fb.add_argument("--tab", required=True, metavar="NAME",
                    help='the What happened tab, read whole; its Markdown on standard input, as pasted from a read')

    sub.add_parser("version", help="which version of the game is running, and the one line to say")

    sv = sub.add_parser("status", help="how the hero stands, for the player's word status: the lines to show")
    sv.add_argument("--sheet", default=None, help='JSON object of sheet values, laid over this chat\'s record: "name" '
                    '(the hero), "hp", "hp max", "temp hp", "level", "xp", "inspiration", "level N slots", '
                    '"companions" (their names) and each companion\'s "<name> hp" and "<name> hp max"')
    sv.add_argument("--conditions", default=None, help='JSON list of the hero\'s conditions, e.g. ["poisoned"]')

    wh = sub.add_parser("where", help="for the player's word where, or \"Where can I go?\": the where-you-are line, "
                        "the places one road away and a few farther, each with its tag and days on foot")
    wh.add_argument("--at", default=None, metavar="PLACE", help="where the hero is; by default where the last turn "
                    "said (its \"at\")")
    wh.add_argument("--spot", default=None, help="a few words for the spot inside the place")
    wh.add_argument("--to", default=None, metavar="PLACE", help="a place to go: each way there, with its roads and "
                    "days, for the player to choose before the journey")

    st = sub.add_parser("state", help="show where the script's own record stands")
    st.add_argument("--drop", action="store_true", help="forget the entries held unwritten and the rolls made since "
                    "the last row: the book has moved past them in another chat")
    st.add_argument("--names-refused", action="store_true", help="the document tool refused a save's People and "
                    "places member: no more names_ops in this chat, and no tag is required")

    nb = sub.add_parser("new-book", help="the Markdown of a new campaign book, and the one call that creates it")
    who = nb.add_mutually_exclusive_group(required=True)
    who.add_argument("--hero", help='JSON object, e.g. {"name": "Mara", "level": 1, "xp": 0, "hp": 12}')
    who.add_argument("--ready", action="store_true", help="the ready hero, who plays alone (no --companions); "
                     "stakes standard unless --settings says otherwise")
    who.add_argument("--card", action="store_true", help="a hero brought in: the hero card on standard input, as "
                     "hero-card --read showed it to the player; plays alone (no --companions)")
    nb.add_argument("--companions", default=None, help="JSON list of companion objects, each with a name")
    nb.add_argument("--settings", default="{}", help='JSON object: tone, pace, stakes, avoid, enjoys, start_place')

    rb = sub.add_parser("resume-block", help="the text of the resume block for a state")
    rb.add_argument("--set", dest="set_lines", default=None, metavar="JSON", help="in place of --state and "
                    "--versions: only the lines the close changes")
    rb.add_argument("--landed", default=None, metavar="JSON", help="with --set: the last save's reply, as at a turn")
    rb.add_argument("--names", default=None, metavar="JSON", help='a tag for each name close-check gave as untagged: '
                    '[{"name": "...", "tag": "..."}]; gives names_ops for the close batch')
    rb.add_argument("--state", default=None, help="JSON object: the resume block as the book holds it, with the "
                    "close's lines changed; save number is filled in, one more than the block's")
    rb.add_argument("--versions", default=None, help="JSON: each tab's revision, from the opening's check or the "
                    "last saved; merged into the state's own (needed); the output's state.versions go to saved")

    hc = sub.add_parser("hero-card", help="the hero card for the hero of the book in play, from a read of Start "
                        "here, Your hero and companions, People and places and How you like to play on standard "
                        "input; or, with --read, a card given to bring a hero in, held to this game")
    hc.add_argument("--read", action="store_true", help="the card on standard input: the card as it would arrive, "
                    "what changed and why, and anything missing")
    hc.add_argument("--about", default=None, metavar="JSON", help='for the book\'s card: {"look": [two facts], '
                    '"known": [up to three lines], "where": "...", "companions": {"<name>": "one line"}}')

    vi = sub.add_parser("visitor", help="another player's hero card pasted on standard input, read as a visitor to "
                        "this game: the facts to play them from, their People and places row, where they are, and "
                        "their numbers as a companion for a scene, by this game's rules")
    wbk = sub.add_parser("word-back", help="the word back for the other player, on the player's word: who met whom and "
                         "where, what passed, anything given or promised")
    wbk.add_argument("--about", required=True, metavar="JSON", help='{"to": "<the visitor>", "passed": ["<up to three '
                     'plain lines>"], "given": ["<what your hero gave>"], "promised": ["<what your hero promised>"]}; '
                     '"from" and "where" only when this chat does not know the hero or the place')

    sv = sub.add_parser("saved", help="each tab's new revision and the next guard, from a save's batch and its "
                        "reply pasted on standard input")
    sv.add_argument("--versions", default="{}", help="JSON: the tab versions the block this save wrote holds "
                    "(turn's resume.state.versions); the reply's are merged in")

    ct = sub.add_parser("chronicle-tab", help="the What happened tab an episode is written in, and the members "
                        "that add it when the episode opens a new one")
    ct.add_argument("--episode", type=int, required=True)
    ct.add_argument("--doc", default="<the doc>", help="the doc's id, for the members")

    sub.add_parser("opening-reads", help="the third call of an opening: one batch of reads, built from the read "
                   "of the doc and the Start here read pasted on standard input")

    pb = sub.add_parser("parse-book", help="read one tab's Markdown from standard input, as pasted from a document read")
    pb.add_argument("--tab", required=True, metavar="NAME")

    o = sub.add_parser("open", help="open one fixed secret, by its label")
    o.add_argument("label")

    sub.add_parser("target", help="the number to beat for a rung of the ladder").add_argument("rung")

    f = sub.add_parser("fate", help="answer a yes-or-no question")
    f.add_argument("odds")

    sf = sub.add_parser("size-fight", help="check a fight against the sheet's limits")
    sf.add_argument("--level", type=int, required=True)
    sf.add_argument("--hero-hp", type=int, required=True)
    sf.add_argument("--companions-hp", default="[]", help="JSON list of hit point maximums")
    sf.add_argument("--size", required=True)
    sf.add_argument("--enemies", required=True, help='JSON list of {"cr", "xp", "takes_turns", "named"}')
    sf.add_argument("--setting", default="standard")

    d = sub.add_parser("defeat", help="roll what a lost fight costs")
    d.add_argument("--column", required=True)
    d.add_argument("--takes-prisoners", action="store_true")
    d.add_argument("--has-companion", action="store_true")
    d.add_argument("--worst", required=True, help="the stake's worst cost")

    bo = sub.add_parser("break-off", help="the rung for breaking off a fight")
    bo.add_argument("--enemies-in-zone", type=int, required=True)
    bo.add_argument("--no-way-out", action="store_true")
    bo.add_argument("--faster-enemy", action="store_true")

    ds = sub.add_parser("death-saves", help="roll death saves to a conclusion, behind the screen")
    ds.add_argument("--successes", type=int, default=0)
    ds.add_argument("--failures", type=int, default=0)

    tg = sub.add_parser("toughen", help="raise a companion for the hero's new level")
    tg.add_argument("--companion", required=True, help="JSON object")
    tg.add_argument("--level", type=int, required=True, help="the hero's new level")

    aw = sub.add_parser("award", help="pay experience")
    aw.add_argument("--state", required=True, help="JSON object of the experience record")
    aw.add_argument("--kind", required=True, help="fight, held, planned, thread or opening-scene")
    aw.add_argument("--amount", default=None, help="experience for a fight; low, moderate or high for a thread; for "
                    "an opening scene, left out, or `last` for the fourth, which pays the rest of episode 1")
    aw.add_argument("--level", type=int, default=None, help="the level on Start here; needed only when the record "
                    "has no level")
    aw.add_argument("--weight", type=float, default=None, help="a fight: the party's weight, as size-fight printed "
                    "(1 when left out); a fight got past takes its plan's")
    aw.add_argument("--outcome", default=None, help="a fight: won, driven-off or bypassed; held: killed, captured or "
                    "peace")
    aw.add_argument("--foe", default=None, help="the foe's name: whose half is held, or paid")
    aw.add_argument("--limits", default=None, metavar="JSON", help='the sheet\'s limit tags, like ["mercy"]')
    aw.add_argument("--plan", default=None, help="a planned moment: the plan's reference")
    aw.add_argument("--moment", default=None, help="a planned moment: its id, as read-plan gives it")
    aw.add_argument("--roll", default=None, help="a planned moment settled by a shown roll: its difficulty")
    aw.add_argument("--fight", default=None, help="a planned fight bypassed: its id in the plan's code, like F42")
    aw.add_argument("--group", default=None, metavar="LETTER", help="a dungeon's group got past (--outcome "
                    "bypassed): its letter, as the dungeon printed it; the open dungeon gives its experience and "
                    "weight")
    aw.add_argument("--cost", default=None, help="a planned moment settled by a choice that cost the hero: what, in "
                    "a few words")

    rs = sub.add_parser("rest", help="a long rest: a level waiting takes hold")
    rs.add_argument("--long", action="store_true", help="a long rest (a short rest raises no level)")
    rs.add_argument("--state", required=True, help="JSON object of the experience record")
    rs.add_argument("--level", type=int, default=None, help="the level on Start here; needed only when the record "
                    "has no level")
    rs.add_argument("--companion", action="append", default=None, metavar="JSON",
                    help="a companion's numbers, as for toughen; give it once for each")

    cy = sub.add_parser("carry", help="the experience an episode fell short of its budget")
    cy.add_argument("--level", type=int, required=True)
    cy.add_argument("--episode", type=int, required=True)
    cy.add_argument("--paid", type=int, required=True, help="experience paid this episode")
    cy.add_argument("--plan", default=None, help="this episode's plan (the notes tab's Playing code): a drawn episode 1, "
                    "a hero brought in, carries as any later episode")

    dp = sub.add_parser("draw-plan", help="draw an episode's plan from the tables")
    dp.add_argument("--level", type=int, required=True)
    dp.add_argument("--weight", type=float, required=True)
    dp.add_argument("--episode", type=int, required=True)
    dp.add_argument("--book-rows", default="{}", help='JSON: {"threads": [], "world": [], "companions": [], "background": []}')
    dp.add_argument("--carry", type=int, default=0, help="the shortfall the carry command reports")
    dp.add_argument("--vow", default="none", help="none, taken or tested")

    sub.add_parser("read-plan", help="rebuild a plan from its reference").add_argument("ref")
    sub.add_parser("read-dungeon", help="rebuild a dungeon from its reference, behind the screen, with any check it "
                   "fails").add_argument("ref")

    rd = sub.add_parser("roads", help="redraw the roads not kept, from the notes tab's Plans table; one of the "
                        "three always offers an item")
    rd.add_argument("--tab", required=True, metavar="NAME",
                    help=f"the {book.TAB['Behind the screen']!r} tab; its Markdown on standard input, as pasted "
                         "from a read")
    rd.add_argument("--level", type=int, required=True)
    rd.add_argument("--weight", type=float, required=True)
    rd.add_argument("--episode", type=int, required=True)
    rd.add_argument("--book-rows", default="{}",
                    help='JSON: {"threads": [], "world": [], "companions": [], "background": []}')
    rd.add_argument("--carry", type=int, default=0, help="the shortfall the carry command reports; spent by the first "
                    "road redrawn")
    rd.add_argument("--vow", default="none", help="none, taken or tested")
    rd.add_argument("--keep", action="append", default=[], metavar="ROAD",
                    help='a road to keep as it is, like "Road 2"; give it once for each')
    rd.add_argument("--at", default=None, metavar="PLACE", help="where the hero is, for --to")
    rd.add_argument("--to", action="append", default=[], metavar="ROAD=PLACE",
                    help='a road that leads to a place, like "Road 2=Twogates": its card says the place, its tag '
                         'and days on foot; give it once for each')

    def notes_tab(sp):
        sp.add_argument("--tab", required=True, metavar="NAME",
                        help=f"the {threats.NOTES!r} tab; its Markdown on standard input, as pasted from a read")

    ck = sub.add_parser("clocks", help="the world's hidden rolls for the slow threats at an episode's close")
    ck.add_argument("--episode", type=int, required=True)
    ck.add_argument("--level", type=int, required=True, help="the hero's level")
    ck.add_argument("--passed-lead", action="append", default=None, metavar="LETTER",
                    help="a clock whose lead the hero passed by; give it once for each")
    ck.add_argument("--one", action="store_true", help="roll one clock, drawn: a long rest or a lost fight")
    notes_tab(ck)

    ch = sub.add_parser("clock-hold", help="a deed holds a clock's box back for this episode")
    ch.add_argument("letter")
    ch.add_argument("--episode", type=int, required=True)
    notes_tab(ch)

    cb = sub.add_parser("clock-back", help="a deed sets a clock back one box")
    cb.add_argument("letter")
    notes_tab(cb)

    ce = sub.add_parser("clock-end", help="the deed that ends a slow threat")
    ce.add_argument("letter")
    ce.add_argument("--level", type=int, required=True, help="the hero's level")
    ce.add_argument("--step", type=int, default=None, help="the hero's step with the faction that ends it")
    notes_tab(ce)

    tk = sub.add_parser("clock-tick", help="a deed ticks one box of a clock at once")
    tk.add_argument("letter")
    tk.add_argument("--level", type=int, required=True, help="the hero's level")
    notes_tab(tk)

    dy = sub.add_parser("days", help="the hero's day, some days on")
    dy.add_argument("--add", type=int, required=True, help="days to add, 0 or more")
    dy.add_argument("--since", type=int, default=None, help="a day; the whole seasons since it are counted")
    notes_tab(dy)

    tw = sub.add_parser("twist", help="the twist check as a scene opens")
    tw.add_argument("--scene", type=int, required=True)
    tw.add_argument("--already", action="store_true", help="the twist has already fired")

    sub.add_parser("consequence", help="what a slow threat's box shows, by its sign (T3.6)").add_argument("ref")
    jn = sub.add_parser("journey", help="a journey: its one event, and whom the party meets on each day of the road, "
                        "behind the screen")
    jn.add_argument("--from", dest="start", default=None, metavar="PLACE", help="where the journey sets out")
    jn.add_argument("--to", dest="end", default=None, metavar="PLACE", help="where it goes; the script counts the "
                    "days between two places the world or the book holds")
    jn.add_argument("--via", action="append", default=[], metavar="PLACE", help="a place on the way; give it once "
                    "for each")
    jn.add_argument("--way", dest="choice", default=None,
                    help="round: round the inside of the Stillmile, Spoke to Spoke; gate: through Old Tavers. "
                         "Without it, the way that crosses no part of the Stillmile")
    jn.add_argument("--by", default="foot", help="foot, or another way a route is travelled (eel-punt)")
    jn.add_argument("--pace", default="normal", help="normal, slow, fast, mounted or forced (the open rules' "
                    "Travel Pace and Extended Travel)")
    jn.add_argument("--hours", type=int, default=None, help="with --pace forced: hours walked a day, 9 to 16")
    jn.add_argument("--days", type=int, default=None, help="days on the road, only when an end is no place the "
                    "book holds yet, or with no ends at all (an older chat's journey)")
    sub.add_parser("leads", help="what the player may see of a lead").add_argument("ref")

    hd = sub.add_parser("hugh-due", help="is Brother Hugh due this episode")
    hd.add_argument("--episode", type=int, required=True)
    hd.add_argument("--last-seen", type=int, required=True)
    hd.add_argument("--setting", default=None, help=argparse.SUPPRESS)  # older chats pass it; it is ignored

    hl = sub.add_parser("hugh-ladder", help="draw this campaign's ladder for his visits, or read one")
    hl.add_argument("--read", default=None, metavar="REF", help="the notes tab's Ladder code: its steps and the "
                    "want's label, with no draw")

    # Build tool and tests only; no reference file names this command.
    sl = sub.add_parser("seal", help=argparse.SUPPRESS)
    sl.add_argument("text")
    return p


SEALED = Path(__file__).resolve().parent / "data" / "sealed.json"



def _need(value, what):
    if value is None:
        raise ValueError(f"give {what}")
    return value


def _stdin(tab: str) -> str:
    text = sys.stdin.read()
    if not text.strip():
        raise ValueError(f"paste the {tab!r} tab's Markdown on standard input (nothing came)")
    return text


def _rows(args):
    """Entries and sheet from --tab (a read on standard input) or --rows (JSON)."""
    if args.tab is None:
        return json.loads(_need(args.rows, "--rows or --tab")), {}
    return book.entries(args.tab, _stdin(args.tab), args.anchor)


# The player can open the game master's thinking and each tool call (0.7.0; the owner: "hide secrets in the chain of
# thought you show players too"). A command whose output is all behind the screen prints this first, so the game
# master reads, before anything else, not to carry it into either. One line, the same everywhere.
SCREEN, SCREEN_LINE = "screen", "Behind the screen: use it, but never repeat it in your thinking or your reply."
# The commands whose whole output is behind the screen: a roll the player never sees, a foe's numbers or a fight's
# stake, a difficulty, a plan, a clock, a sealed note, Brother Hugh's visits. `roll` and `test` are too when hidden
# or another side's (run). Every other command prints something for the player, or nothing secret; the tests
# place each command on one side or the other.
BEHIND_COMMANDS = frozenset({"fate", "defeat", "journey", "death-saves", "draw-plan", "read-plan", "read-dungeon",
                             "consequence",
                             "clocks", "clock-hold", "clock-back", "clock-end", "clock-tick", "twist", "seal",
                             "hugh-due", "hugh-ladder", "open", "size-fight", "break-off", "target"})


def run(*argv, rng=None) -> dict:
    parser = _parser()
    args = parser.parse_args(list(argv))
    out = _run(parser, args, rng)
    behind = args.command in BEHIND_COMMANDS or (args.command in ("roll", "test")
                                                 and (args.hidden or args.side == entry.OTHER))
    return {SCREEN: SCREEN_LINE, **out} if behind else out


def _run(parser, args, rng) -> dict:
    # A command that rolls outside `turn` keeps every line it prints for the next row (entry.kept): shown rolls
    # as shown, the world's out-of-sight rolls as their logged lines.
    if args.command == "new-book" and args.ready and args.companions is not None:
        parser.error("new-book: --companions cannot go with --ready: the ready hero plays alone")
    if args.command == "new-book" and args.card and args.companions is not None:
        parser.error("new-book: --companions cannot go with --card: a hero brought in plays alone, and any "
                     "companions on the card arrive as people the hero knows")
    if args.command in ("roll", "test"):
        entry.check_side(args.side, args.hidden, args.label)  # whose it is, before any die
        if args.side == entry.OTHER or args.hidden:  # behind the screen: named in the call by a neutral label only
            dice.check_neutral(args.label, f"the {args.command}", "--label")
            if args.neutral is not None:
                dice.check_neutral(args.neutral, f"the {args.command}", "--neutral")
    if args.command == "roll":
        out = dice.roll_command(args.expr, args.label, args.hidden, args.neutral, rng, damage=args.damage)
        if args.hidden:  # the world's, logged under its neutral label: never a line to show
            return entry.kept(entry.behind(out), "behind", hidden=True)
        return entry.kept(entry.behind(out), "behind") if args.side == entry.OTHER else entry.kept(out, "line")
    if args.command == "test":
        mod = dice.modifier(args.mod, args.score, args.prof, label=args.label)
        out = dice.test_command(mod, args.target, args.label, args.adv, args.dis, args.attack, args.hidden,
                                args.neutral, rng)
        if args.hidden:  # the world's, logged under its neutral label, with no outcome said
            return entry.kept(entry.behind(out), "behind", hidden=True)
        if args.side == entry.OTHER:
            return entry.kept(entry.behind(out), "behind", success=out["success"])
        return entry.kept(out, "line", success=out["success"])  # it had a target: passed or failed
    if args.command == "mint":
        return entry.mint_command(args.true, json.loads(args.rolls), json.loads(args.changes), args.kind,
                                  args.episode, args.scene, args.n, args.doc_rev, args.prev_from_book)
    if args.command == "turn":
        kept = None
        if args.resend is None:                   # a check found a save missing: mended before anything goes on
            flag = "--landed" if args.landed is not None else "--doc-rev" if args.doc_rev is not None else None
            session.go_on(flag, f"from that read, with --prev-from-book <its last stamp> in place of {flag}")
        if args.set_lines is not None or args.landed is not None:
            if args.resume is not None or args.versions is not None:
                raise ValueError("--set and --landed stand in place of --resume and --versions: give one pair or the "
                                 "other. Nothing was rolled")
            if args.landed is not None and args.doc_rev is not None:
                raise ValueError("--landed says the last save landed, as --doc-rev does: give one. Nothing was rolled")
            kept, resume, versions = session.inputs(args.set_lines, args.landed)
            if args.landed is not None:
                args.doc_rev = str(kept["guard"]["ifRev"])
        else:
            resume, versions = book.turn_inputs(args.resume, args.versions)  # refused here, before any die
        if args.resend is not None and args.word_back:
            raise ValueError("--resend and --word-back each read standard input: give one. Nothing was rolled")
        if args.resend is not None:
            given = [k for k, v in (("--spec", args.spec), ("--fight-round", args.fight_round), ("--n", args.n),
                                    ("--doc-rev", args.doc_rev), ("--prev-from-book", args.prev_from_book))
                     if v is not None] + (["--force-save"] if args.force_save else []) + (
                         ["--hold"] if args.hold else [])
            if given:
                raise ValueError(f"--resend sends again what this chat holds, on the book as the paste shows it: it "
                                 f"takes no {', '.join(given)}, and rolls nothing")
            if resume is None:
                raise ValueError("--resend builds the save again: give --resume (the resume block as the book holds "
                                 "it now, with this moment's lines) and --versions")
            text = _stdin(args.resend)
            session.same_read(text)
            out = book.turn_rows(entry.resend_command(args.resend, text, resume), resume, versions)
            if kept:
                return session.extras(session.after_turn(kept, resume, out), [], resend=True)
            session.keep((out.get("resume") or {}).get("state") or resume, versions)
            return session.extras(out, [], resend=True)
        spec, marked, tags = book.json_arg(_need(args.spec, "--spec"), "--spec"), session.marked(), \
            session.tags_required()
        spec, crossed = crossing.turn_part(spec, _stdin("word back") if args.word_back else None)   # before any die
        at = country = dug = None
        if isinstance(spec, dict) and spec.get("at") is not None:   # where the hero is: refused before any die
            country = places.from_book(session.book_names() + names.check(spec.get("names"), marked=tags))
            at = places.settle_at(spec["at"], country)
        if isinstance(spec, dict) and spec.get("dungeon") is not None:
            entry.check_turn(spec, args.n, args.doc_rev, args.prev_from_book, args.fight_round, args.force_save,
                             hold=args.hold, marked=marked, tags=tags)   # whatever `turn` refuses, before its dice
            dug = dungeon.turn_part(spec["dungeon"], rng)
        out = entry.turn_command(spec, args.n, args.doc_rev, args.prev_from_book, args.fight_round, args.force_save,
                                 rng, hold=args.hold, marked=marked, tags=tags)
        out = book.turn_rows(out, resume, versions)
        if kept:
            out = session.after_turn(kept, resume, out)
        elif resume is not None:
            session.keep((out.get("resume") or {}).get("state") or resume, versions)
        if dug is not None:
            session.set_dungeon(dug[1].text())
        out = session.extras(out, names.check(spec.get("names"), marked=tags), args.fight_round)
        if dug is not None:
            out.update(dungeon.printed(*dug, {SCREEN: SCREEN_LINE}))
        if at is not None:
            e = out.get("entry") or {}
            out.update(places.arrive(at, e.get("episode", spec.get("episode")), e.get("scene", spec.get("scene")),
                                     country))
        out.update(crossed)
        return out
    if args.command == "verify":
        if args.tab is not None:
            text = _stdin(args.tab)
            out = book.verify_tab(text, args.anchor, json.loads(args.sheet), args.tab)
            out["remembered"] = out["checked_against_resume"] and session.opened(text, out["versions"])
            if out["remembered"] and session.card_at_opening():
                out["card"] = status.CARD   # a book past its first scene that never showed it: after the recap
            if out.get("ruling") and out["remembered"] and session.ruling_told():
                out.pop("note")             # task 10: the sentence was said at this book's last check
            if out["remembered"] and session.found():
                out["mend"] = session.found()   # a save this chat built is missing from the book as read
            if session.sheet_link():
                out["sheet_link"] = session.sheet_link()
            return out
        return entry.verify(json.loads(_need(args.rows, "--rows or --tab")), json.loads(args.sheet), args.anchor)
    if args.command == "audit":
        rows, _ = _rows(args)
        return audit.audit_command(rows, json.loads(args.plans))
    if args.command == "close-check":
        given = None if args.tab is not None else json.loads(_need(args.rows, "--rows or --tab"))
        text = None if given is not None else _stdin(args.tab)
        rows, sheet = book.close_inputs(args.tab, text, args.anchor, json.loads(args.sheet), given)
        out = audit.close_command(rows, sheet, args.plan, json.loads(args.narrated), json.loads(args.plans),
                                  args.anchor, args.level)
        table = book.names_table(text) if text is not None else None
        missing = names.untagged(table if table is not None else session.names_record())
        if missing:
            out["untagged"] = missing   # each gets its tag in the close's save
        return out
    if args.command == "new-book":
        if args.ready:
            b = book.ready_book(json.loads(args.settings), rng)
        elif args.card:
            came = herocard.arrive(herocard.parse(_stdin("hero card")))
            if came["missing"]:
                raise ValueError("the card is missing what a hero needs, so no book is made: "
                                 + "; ".join(came["missing"]) + ". Ask the player for it, then run hero-card --read")
            settings = json.loads(args.settings)   # as the ready hero's: How dangerous standard, set by the game
            b = book.new_book(came["hero"], [], {**book.READY_SETTINGS, **settings}, rng, arrival=came["book"],
                              set_by_game=tuple(k for k in book.READY_SETTINGS if k not in settings))
            return {**b, "call": book.birth_call(b), "changes": herocard.printed(came["changes"])}
        else:
            b = book.new_book(json.loads(args.hero), json.loads(args.companions or "[]"), json.loads(args.settings), rng)
        return {**b, "call": book.birth_call(b)}
    if args.command == "resume-block":
        if (args.set_lines is None) == (args.state is None):
            raise ValueError("resume-block takes --set (the lines the close changes) or --state (the whole block)")
        session.go_on("--landed" if args.landed is not None else None, "from that read, without --landed")
        if args.set_lines is not None:
            given = names.check(book.json_arg(args.names, "--names"), marked=session.tags_required()) \
                if args.names is not None else []
            kept, state, versions = session.inputs(args.set_lines, args.landed)
            out = book.close_resume(state, versions)
            out = session.after_turn(kept, state, {**out, "save_now": True, "resume": out})
            return session.close_ops(out, given)
        given = names.check(book.json_arg(args.names, "--names"), marked=session.tags_required()) \
            if args.names is not None else []
        out = book.close_resume(book.json_arg(args.state, "--state"),
                                None if args.versions is None else book.json_arg(args.versions, "--versions"))
        session.keep(out["state"], out["state"]["versions"])
        return session.close_ops(out, given)
    if args.command == "saved":
        out = book.saved(json.loads(args.versions), _stdin("batch and reply"))
        session.keep(None, out["versions"], out["guard"])
        return out
    if args.command == "chronicle-tab":
        return book.chronicle_tab(args.episode, args.doc)
    if args.command == "opening-reads":
        text = _stdin("doc and Start here")
        out = book.opening_batch(text)  # sent to the document tool as it is, so the sheet's link waits for the check
        session.link(book.sheet_link(text))
        session.reads(*book._project(text))
        return out
    if args.command == "hero-card":
        if args.read:
            if args.about is not None:
                raise ValueError("--about is for the book's own card, not with --read")
            return herocard.read_command(_stdin("hero card"))
        return herocard.from_book(_stdin("Start here, Your hero and companions, People and places and How you "
                                         "like to play"),
                                  None if args.about is None else book.json_arg(args.about, "--about"))
    if args.command == "visitor":
        return crossing.visitor_command(_stdin("hero card"))
    if args.command == "word-back":
        return crossing.word_back_command(book.json_arg(args.about, "--about"))
    if args.command == "parse-book":
        return book.parse(args.tab, _stdin(args.tab))
    if args.command == "feedback":
        return feedback.feedback_command(args.tab, _stdin(args.tab))
    if args.command == "status":
        return status.command(args.sheet, args.conditions)
    if args.command == "where":
        at, spot, last = args.at, args.spot, places.last_where()
        if at is None:
            if not last:
                raise ValueError("give --at, the place the hero is: no turn in this chat has said where (\"at\")")
            at, spot = last["place"], spot if spot is not None else last.get("spot")
        country = places.from_book(session.book_names())
        return country.ways_to(at, args.to) if args.to is not None else country.where(at, spot)
    if args.command == "version":
        return {"version": book.version(), "say": f"Seven Empires Deep {book.version()}."}
    if args.command == "state":
        if args.names_refused:
            return session.names_refused()
        if args.drop:
            session.drop_held()
            return entry.drop_command()
        return entry.state_summary()
    if args.command == "open":
        label = cipher.note_label(args.label, SEALED)
        note = cipher.note_of(label, SEALED)
        # What to save, in book.md's words for that cell: the notes tab is written by a cell replace in the
        # next save, never through `turn`, so the script reminds and does not record it.
        return {**cipher.open_label(label, SEALED), "note": note, "save": f"Sealed notes, {note}, Opened: no → yes"}
    if args.command == "target":
        return rules.target_command(args.rung)
    if args.command == "fate":
        return entry.kept(entry.behind(rules.fate(args.odds, rng)), "behind")  # always behind the screen
    if args.command == "size-fight":
        return fights.size_command(args.level, args.hero_hp, json.loads(args.companions_hp), args.size,
                                   json.loads(args.enemies), args.setting)
    if args.command == "defeat":
        return entry.kept(entry.behind(fights.defeat(args.column, args.takes_prisoners, args.has_companion, args.worst,
                                                     rng)), "behind")  # a world roll
    if args.command == "break-off":
        return fights.break_off_command(args.enemies_in_zone, args.no_way_out, args.faster_enemy)
    if args.command == "death-saves":
        return entry.kept(entry.behind(fights.death_saves(args.successes, args.failures, rng)), "behind")
    if args.command == "toughen":
        return fights.toughen_command(json.loads(args.companion), args.level)
    if args.command == "award":
        limits = None if args.limits is None else book.json_arg(args.limits, "--limits")
        group = dungeon.group_got_past(args.group, args.outcome) if args.group is not None else None
        out = xp.award_command(book.json_arg(args.state, "--state"), args.kind, args.amount, args.level, args.weight,
                               outcome=args.outcome, foe=args.foe, limits=limits, plan=args.plan,
                               moment=args.moment, roll=args.roll, cost=args.cost,
                               fight=args.fight, group=group and group[0])
        if group:
            session.set_dungeon(group[1])
        return out
    if args.command == "rest":
        if not args.long:
            raise ValueError("rest takes --long: only a long rest makes a waiting level take hold")
        return xp.rest(book.json_arg(args.state, "--state"), args.level,
                       None if args.companion is None else [book.json_arg(c, "--companion") for c in args.companion])
    if args.command == "carry":
        return xp.carry_command(args.level, args.episode, args.paid, args.plan)
    if args.command == "draw-plan":
        return worldturn.draw_plan(args.level, args.weight, args.episode, json.loads(args.book_rows),
                                   args.carry, args.vow, rng)
    if args.command == "read-plan":
        return worldturn.read_plan_command(args.ref)
    if args.command == "read-dungeon":
        d = dungeon.build(args.ref)
        return {"dungeon": d, "problems": dungeon.problems(d)}
    if args.command == "roads":
        marks = places.road_marks(args.at, args.to, places.from_book(session.book_names()))   # before any die
        text = _stdin(args.tab)
        out = book.redraw_roads(args.tab, text, args.level, args.weight, args.episode,
                                json.loads(args.book_rows), args.carry, args.vow, args.keep, rng)
        for i, words in marks:
            out["cards"][i]["offers"] = f"{out['cards'][i]['offers']}; {words}"
        return dungeon.roads_part(out, args.tab, text, args.episode, args.level, args.weight, args.keep, args.at, rng)
    if args.command in ("clocks", "clock-hold", "clock-back", "clock-end", "clock-tick", "days"):
        notes = threats.read_tab(args.tab, _stdin(args.tab))
        if args.command == "clocks":
            return entry.kept(threats.clocks_command(notes, args.episode, args.level, args.passed_lead, args.one, rng),
                              "log", hidden=True)
        if args.command == "clock-hold":
            return threats.hold(notes, args.letter, args.episode)
        if args.command == "clock-back":
            return threats.back(notes, args.letter)
        if args.command == "clock-end":
            return threats.end(notes, args.letter, args.level, args.step)
        if args.command == "clock-tick":
            return threats.tick(notes, args.letter, args.level)
        return threats.days(notes, args.add, args.since)
    if args.command == "twist":
        return entry.kept(worldturn.twist(args.scene, args.already, rng), "log", hidden=True)
    if args.command == "consequence":
        return threats.sign(args.ref)
    if args.command == "journey":
        plan = places.plan_journey(places.from_book(session.book_names()), args.start, args.end, args.via,
                                   args.by, args.pace, args.hours, args.days, args.choice)   # before any die
        out = worldturn.journey(rng, plan.pop("dice"))
        return entry.kept(entry.behind({**plan, **out}), "behind")  # a world roll
    if args.command == "leads":
        return worldturn.leads_command(args.ref)
    if args.command == "hugh-due":
        return entry.kept(hughvisits.due_command(args.episode, args.last_seen, hughvisits.RHYTHM, rng), "log", hidden=True)
    if args.command == "hugh-ladder":
        if args.read is not None:
            return hughvisits.read_ladder(args.read)
        return hughvisits.ladder_command(rng)
    if args.command == "seal":
        return {"sealed": cipher.seal(args.text)}
    raise ValueError(f"unknown command: {args.command}")


def render(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False)


def main(argv=None) -> int:
    try:
        print(render(run(*(sys.argv[1:] if argv is None else argv))))
    except ValueError as e:
        print(json.dumps({"error": str(e)}))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
