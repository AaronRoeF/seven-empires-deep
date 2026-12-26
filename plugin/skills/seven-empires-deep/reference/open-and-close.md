# Opening and closing

Opening, stopping, the slow threats and days during play, and the close. Every document call is in
`book.md`; this file only names its sections.

## Opening a sitting

1. Before any read, one line in the story's voice, so the screen is never blank. A book titled "Brother Hugh
saved game: ..." is this game's book under its old name: continue it like any other, say nothing of the
name to the player, and never retitle it.
2. The opening: `book.md`, "Opening: three calls, nine reads", then "The check". When the check names a
   row at fault, tell the player plainly and mend the book as `book.md` says. When it names a sheet value
   the player changed themselves, that is a `player-edit` row (`game-master.md`).
3. Where the episode stands, before any plan is read:
   - The resume block says `episode is: closed`. Give the recap (step 4) first, drawing also on the
     story's last paragraph and the sheet as it stands, so what changed last episode is in it even if its
     closing card was never told. From the opening's end on, when this chat holds no choice of road, offer
     the three roads from Start here's "Where you could go next" table: what each offers, risks, and what
     may happen if it is left alone. End on that choice. Then the next episode starts (Starting an episode);
     the closed episode's plan is not read again.
   - It says `open`, but the last row's "true" says the episode ends: a close was cut off after its last
     row. Resume the close recipe at step 3 (the check), with step 2's reads made now as one batch of reads.
     Do not run `clocks` again: its cells and `Signs` were saved in that last row.
   - Otherwise, read the plan in play again, the notes tab's `Playing` row (`game-master.md`, "Plans").
4. A three-line recap in the story's voice: who the hero is, what just happened, and the question left
   hanging (the resume block's `situation` and `question left open`, and the last rows). If the player says
   the recap is wrong and the book agrees with them, put it right with a `correction` row.
5. A player back after a day or more also gets one line on what their hero is good at, and two or three
   things they might do.
6. The sitting's first `turn` is given what `book.md`, "The check", says.

## Stopping

The player may stop at any moment.

- Keep the resume block's `situation` and `question left open` current at every save, so a stop needs no
  save of its own. With moments or rounds held (the last `turn` printed `"save_now": false`), save them now: a `turn` with
  `--force-save` whose "true" says where the hero stops.
- A fight or moment settled and not yet paid is paid now, in that save (`game-master.md`, "Experience").
- Begin the stop reply with one line on coming back:
  `To come back, here or in a new chat, paste this and say "continue": <the book's link>`. If you no longer
  hold the link, say the book's title and that it is under Artifacts.
- Then the stop card, three lines, from the book: how far to the next level, or that it waits for a long rest, what this sitting gained, and
  last the question left open. The reply ends on that question; nothing follows it.
- An open episode stays open for next time. After a close, the next opening recaps and offers the roads
  (Opening a sitting, step 3).

## During play

Each command here reads the notes tab, pasted on standard input with `--tab "Game master's notes, in code"`,
as the book holds it now: the opening's read, or, once a save has changed the tab, a read of it riding at
the end of that save (`book.md`: a batch may end with read members). Paste that read's ack alone: a save's
whole reply shows the written tabs folded (`<gap/>`), and is refused. Each prints `changes`: find each cell's
row in the table as read, since a book may hold two clocks or three.

Every clock and day cell goes to the notes tab in that exchange's save, never into What happened. The
neutral lines `clocks` prints are folded into that exchange's row (`game-master.md`, "Rolls").

**The road.** On any journey, `journey --from <place> --to <place>` (with `--pace`, `--by` or the player's `--way`
as needed), once, as the party sets out, out of sight: its days, its `event`, and in `meetings` whom or what the
party meets and on which day. Play each: a fight is sized and pays as any other, and the player may talk, hide or
go round. Fit it to the country.

**Days.** `days --add K` for each night, journey (its `nights`) or wait, K days on. A season is 90 days, counted from day 1
(late spring), and is used only for the Stillmile score: `days --add K --since <the day it was last paid>`
prints `seasons_since`. Keep that day in the score's row in Unfinished business. A collector comes after
three unpaid seasons (`world/region-stillmile.md`).

**Deeds.** When the hero does what a threat's piece names (its "Who can stop it" table, or its cause to hold
a box back):

- `clock-hold <letter> --episode E`: one hold per clock per episode. It lasts the episode, through a
  set-back or a tick.
- `clock-back <letter>`: one box back.
- `clock-tick <letter> --level N`: one box on at once.
- `clock-end <letter> --level N` (with `--step` when the piece names a faction's step). Before it, read the
  piece's whole `What ends it:` line, and call it only when every part of it is true. The Warm Link's also
  needs the Landings keeping the vault shut.

A clock's letter names its threat in the notes tab's Steps table: `Clocks` reads like `A3.B1.C5`, clock A
being threat 3. `consequence T3.1` names threat 3's piece.

**A long rest in danger, or a lost fight:** `clocks --one --episode E --level N`, out of sight. A sign it
prints that is owed to the next episode goes into `Signs` in that exchange's save, as at a close.

## Signs, out of the player's sight

`clocks` prints `signs`: each clock that moved, its new box, what the hero sees (`sees`) and where
(`where`). Play each in the first scene, from the next episode on, where the hero could see or hear it:
never as a roll, clock or box.

- Boxes 1 and 2 show only to a hero who looks: offer each once, as a sight or a rumour.
- Box 6 comes as the piece's "What it costs to ignore" says.
- An ended threat's box 1 and 2 signs are colour only.
- The signs owed are the notes tab's `Signs` row, like `T3.2 T1.4`: a close adds the refs its `clocks`
  printed. At an opening, read each with `consequence T3.2`, and play it by the rules above. The first save
  after a sign is played takes its ref out of `Signs`, and only that ref; `-` when none is left.

## Closing an episode: the close recipe

After the last scene's last exchange, in this order:

1. **The world's turn:** `clocks --tab "Game master's notes, in code" --episode E --level N`. When `Playing`
   is a road's code, add `--passed-lead <letter>` for each road not taken: the letter in the Plans table's Clock
   column of each `Road` row whose Code is not `Playing`, each letter once, leaving out the taken road's
   letter.
2. **The last row:** `turn --force-save`, whose `"true"` says the episode ends. Its save carries the clock
   cells and `Signs` with step 1's refs added, and ends with reads, each whole unless named: the resume
   block's `chronicle tab`, Your hero and companions, the notes tab and, from the opening's end, Unfinished
   business's `Open` table (the resume block's `open business table` id) and People and places. Its reply goes to step 7's `--landed`.
3. **The check:** `close-check --tab "<chronicle tab>" --plan <Playing> --anchor <stamp at last close> --level N`,
   with the first two reads' acks pasted; add `--narrated` for any award told that `award` did not print.
   Mend anything its `verify` names, and any `save_in_players_favour`, with a `correction` row before going on.
   Each `untagged` name gets its tag at step 7.
4. **The audit:** `audit --plans '["<older>", "<newer>", "<Playing>"]' --tab "<chronicle tab>"`, the same
   paste, with no anchor: it reads every row the tab holds. The codes are `Played`'s two, older first (fewer
   early on; `-` gives none), then `Playing`'s. It alone flags too many moments settled without a
   roll. A flag is yours alone; at the next open, check your own rungs, rolls not called and costs that
   never landed. It moves no rung or target.
5. **The roads**, at the opening's end and every close after it (After the opening).
6. **The next tab:** `chronicle-tab`, for episode E + 1, as `book.md`, "A new What happened tab every ten
   episodes", gives it. When it prints `"new_tab": true`, the close batch is the shape given there.
7. **The resume block:** `resume-block`, with `experience carried` from `close-check`'s `card.carry`, and
   `--names` for any `untagged` (`book.md`, "Closing an episode: one batch", part 3).
8. **Build the closing card**, from `close-check`'s `card`: what changed (experience and `next_level`, items, allies,
   discoveries, what was lost, the lasting step earned, told in your own words) and one question left
   hanging. From the opening's end on, it also gives the roads open from here (what each offers, risks, and
   what may happen if it is left alone) and ends on the player's choice of road. With no experience this
   episode, `experience_total` and `next_level` are empty: use the xp row of Start here's progress table,
   its Now and its meaning.
9. **The close batch** (`book.md`, "Closing an episode: one batch"), with the story's paragraph and the
   roads' cells, ending with a read of the notes tab whole. Its reply goes to the next `turn`'s `--landed`.
10. **Tell the card** once the close batch is accepted. If it is refused or unanswered,
    tell nothing: `book.md`, "A refused save", says what to do.

## After the opening

- At the opening's end, the last `Episode` row's close, `roads` with no `--keep`, so all three are drawn at
  the hero's level.
- At each later close, `roads` keeps every road whose Code is not `Playing`: `--keep "Road N"` once for each.
  The player then picks the next road on the closing card, once it is told, or at the next opening.
- A way down offered: `dungeon.md`.

`roads --tab "Game master's notes, in code" --level N --weight W --episode <E + 1> --book-rows '<json>'`,
the notes tab pasted, with `--at <place> --to "Road N=<place>"` for a road leading to a place.

- `--weight` is 1, plus each companion's `weight`. `--carry` is `card.carry`.
- `--vow`: leave `--vow` out until the hero takes Brother Hugh's vow; `--vow taken` from then until a
  plan's vow moment has been played (a row reads `planned moment V`, then its number); `--vow tested` after.
- `--book-rows`, at every call: `{"threads": [...], "world": [...], "companions": [...], "background": [1]}`.
  `threads` are the row numbers of Unfinished business's `Open` table; `world`, of the table under
  "What your hero knows" on People and places; `companions`, `1`, and `2` with a second companion;
  `background` is always `[1]`. Rows count from 1, the first under the heading row, as the book stands now
  (step 2's reads). Leave out a list that would be empty.

It prints:

- `changes`: each redrawn road's new code, field `Road N`. Each is the Code cell of the `Road N`
  row of the notes tab's Plans table.
- `cards`: each road's card, a row of Start here's "Where you could go next" table: Road N is row N,
  columns 1 to 3.
- `rumour`: the new line under "A rumoured item" on Start here, replacing the old one.

Write them all in the close batch, as cell changes are written at a save (`book.md`, "Saving", part 2).

## Starting an episode

1. The plan: the next `Episode` row while one is left, else the code of the road the
   player chose (Opening a sitting, step 3). Run `read-plan`. It prints `book_slots`: none, or one with its
   `category` and `row`. Read that row (Unfinished business's `Open` table, What your hero knows, the first
   or second companion, or the hero's background) and build that thread, person, companion's want or piece
   of the hero's past into the episode. If the row has gone or closed since, the plan runs without it.
2. Brother Hugh: `hugh-due` (`hugh.md`, "When he comes").
3. The first scene: `twist --scene 1` (`game-master.md`, "Plans"), then the signs owed (Signs).
4. Every episode's first save, the first episode's included, gives the resume block the new `episode`,
   `episode is: open`, `scene` 1, the `place` and the `situation`, and writes in the `episode table` id, read
   from the close's reply or the opening's read of the chronicle tab (`book.md`, "Saving"). From episode 2 it
   also sets, on the notes tab, `Playing` to the plan's code and `Played` to the old `Played` and the old
   `Playing`, the last two only. A close never changes either.
