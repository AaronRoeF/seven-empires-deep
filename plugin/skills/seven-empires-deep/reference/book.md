# The book

The player's saved game is one Claude doc of eight tabs, and a ninth once the hero goes into a dungeon.
You, the game master, read it and write it with the document tools; the player stays in the chat and never
needs to open it. Every call below but the Map tab's and the Dungeon row's (not yet run live) was run, in
exactly the form given, against a real doc (tests/live/book-recipe.md has each one by number), with one
exception: the creation call. The one that ran made the tabs of the first layout; the layout now has two
more tables, the names table in People and places and the rulings row in How you like to play, and both
were accepted live as inserts into that doc (call 30). Copy the calls; do not look the syntax up mid-play.

### Which id is the doc's

Every call uses the doc's id: the creation call's reply gives it as `created.minted` (and `frame.slug`); a
read of the doc gives the same id as `value.artifact.slug`. Use it for `container.id` in every call and for
`ref.id` when the call is about the whole doc (call 1 of the record returned it; calls 2, 26 and 37 used it).
The link's last part is not this id: it is only good for finding the doc, with one read ("Finding the
book").

`hugh.py` below means `python3 scripts/hugh.py`.

## The tabs

| Order | Tab | What it holds |
| --- | --- | --- |
| a0 | Start here | What the player should do; level and experience; three roads and a rumoured item; standing; where the rules come from; last, under "For the game master (ignore this)", the resume block |
| a1 | Your hero and companions | One heading and one table per character: Saved as, Now, What it means |
| a2 | What happened | One heading and one table per episode; one row per saved moment |
| a3 | Unfinished business | Open quests, promises and debts with what each is worth; finished ones |
| a4 | People and places | Everyone so far: each name, its tag and what that person thinks of the hero. What your hero knows: name, who or what, where, notes |
| a5 | The story so far | One paragraph per finished episode |
| a6 | How you like to play | The player's choices, the Rulings row naming the rulings' topics; rulings, one line each under a heading for the topic |
| a7 | Game master's notes, in code | Plans, Counts, Steps, Sealed notes, all under neutral labels |
| a601 | Map | Only once the hero has gone into a dungeon: one heading and table per dungeon, a row per room seen |

Every tab opens with one plain sentence saying what it is for. Nothing the player sees uses the words of
the bookkeeping.

### Field names

Each field is written once in the whole book, under one name. The Changed cell, the sheet tables and the
`changes` you give `hugh.py turn` all use these names.

- The hero: `hp`, `hp max`, `ac`, `gold`, `gear` and the rest, on Your hero and companions. `level` and `xp`
  live on Start here only.
- A companion: the companion's name first, `Wren hp`, `Wren hp max`, `Wren bond`. A companion's `hp` going
  to 0 forces a save, as the hero's does.
- A cost at stake: `cost <what>`, in the Changed cell only, never on a sheet. It goes `-` → `stated`
  when the story shows the player what it could cost, then `stated` → `landed` or `stated` → `not landed` when the
  scene settles it.
- An award you narrate goes to `close-check --narrated` as `[{"xp": 150}]`.

A Changed cell reads `field: before → after; field: before → after`. `-` means nothing there.

### The What happened table

| # | What is now true | Dice | What changed | Kind | Check |
| --- | --- | --- | --- | --- | --- |
| 3 (episode 1, scene 2) | With the bandit fled, Mara tries to haul Wren to the ferry before the tide turns; failing costs her rope | Mara hauls Wren to the ferry: d20 (8) + 2 = 10 [difficulty hard; 65% chance to fail; failed; planned moment M6] | cost rope: stated → landed; xp: 75 → 150 | play | 251e039952 |

Here `turn` rolled the test, so its "true" holds the attempt and the Dice cell says how it went (What
`hugh.py turn` is given).

A roll that decides pass or fail belongs in `turn`'s own `"tests"`, so its row says the difficulty and the
chance. A free `hugh.py test` is only for a die that must be read before the row can be written. It is folded
into that row, where it carries `passed` or `failed` but no difficulty and no chance:
`Mara listens at the door: d20 (15) + 1 = 16 [passed]`. The softness audit does not count it.

The Dice cell lists each roll's line, shown or behind the screen, then in brackets, in this order and only
when they apply: `difficulty <rung>` or what a roll off the ladder was against (`against armour <N>`, `against
a stated <N>` or `against a contest of <N>`), `<N>% chance to fail`, `passed` or `failed`, `planned moment
<id>`, `no roll needed: <reason>`. A pass-or-fail roll has the difficulty or the against-note, never both;
rows from before the against-note have neither, and still read. `hugh.py turn` writes the cells; never type
them.

### What `hugh.py turn` is given

In a new chat, the first `turn` takes `--n <last entry + 1>` (The check).

`--spec` is one JSON object. Its keys:

- `"true"`: what is now true, in a sentence or two. When the turn rolls, write the attempt and what rides on
  it; the Dice cell says passed or failed. Never a placeholder: a saved row never changes.
- `"episode"` and `"scene"`: whole numbers from 1, the episode and scene being played (the resume block's
  `episode`). `turn` refuses a spec without them and rolls nothing.
- `"kind"`: the row's Kind. `play` is the default and every ordinary turn; the others are `correction`,
  `player-edit`, `player-rolled` and `feedback` (`feedback.md`).
- `"tests"`: the d20 tests, each one that passes or fails (below).
- `"rolls"`: the other dice, damage or a world roll, each `{"label", "expr", "side"}`, and `"damage": true` on
  damage, so it is shown as damage (a free `roll` takes `--damage`).
- `"changes"`: what changed, each `{"field", "before", "after"}`.
- `"limits"`: the hero's limit tags, as the opening's check prints them (`limits`); `[]` for a hero with none.
- `"acts"`: with any limit but `other`: the tags of every limit what the hero does here would break, whether
  this hero holds it or not; `[]` for none. A lie is `no-lies`, striking a foe who has not seen the hero is
  `unseen-strike` (The character sheet, "Limits").
- `"agreed"`: the tags in `"acts"` the player chose to break, once asked and told what each breaks. An act that
  breaks one of the hero's limits without it is refused.
- `"kept"`: the hero kept a limit and it cost something real (a lost chance, harm taken, a foe escaped):
  `{"limit": "<tag>", "cost": "<a few words>", "inspiration": "<the sheet's inspiration cell: yes or no, - with no
  such row>"}`. `turn` writes `inspiration: no → yes` and prints `inspiration`, a line to show whole; or
  `no_inspiration`, why none (the hero has it, or gained it so this scene).
- `"leaves"`: who left a foe it fought hand to hand; `"casts"`: each spell slot spent, in a fight or not ("In a
  fight" gives both).
- `"names"`: each name this exchange adds to People and places, and each old name it offers with no tag yet:
  `{"name", "tag"}` ("Names and rulings"). In a chat opened under this build a name without a tag is refused.
  Add `"thinks"`, a few plain words, at most eight, on how that person sees the hero, when it is first clear
  and whenever it changes, with the name and its tag again (`telling.md`, "The world answers"). A place the
  world holds takes its tag from the script: leave the tag out, or give the script's. A place the story makes
  adds `"far"` once, how far it lies from a place the world holds, in days on foot:
  `{"from": "Hopstone", "days": 0.5}`. The script writes it in the How far cell and counts from it after.
- `"at"`: where the hero is, a place the world or the book holds, or `{"place": "...", "spot": "<a few words
  for where in it>"}` when that matters. When a scene opens or the place changes, `turn` prints `where_line`
  (`telling.md`, "How it looks") and `ways`, the places one road away with their tags and days on foot. A turn
  with no `"at"` gets neither.
- `"dungeon"`: what the hero does in a dungeon offered or open, `{}` to look about (`dungeon.md`).

In a chat whose opening check ran under this build, every turn gives `"limits"`, and `"casts"` whenever a slot
count goes down, in a fight or not; every fight round gives all three, each `[]` when empty. Only a chat begun
under an older build may leave them out, outside a fight. Outside a fight an exchange is one turn: a second slot
spell by one caster is its own exchange.

A test takes:

- `"label"`: the words shown before its dice (`Mara climbs the wall`). On a roll behind the screen (`"side":
  "other"`), a neutral label: `Roll`, `Foe roll` or `World roll`, with a capital letter or a number after it if
  wanted (`Foe roll A`). As the player can open the call, `turn` refuses any other, and a free `roll` or `test`
  behind the screen takes its `--label` in the same form.
- `"mod"`: a number already recorded as a modifier, added to the d20 as it is: an action's to-hit as the sheet
  gives it, a companion's as its sheet or stat block records it, or an enemy's from its stat block.
- `"score"`: in place of `"mod"`, for a hero's ability roll with no recorded to-hit: the ability score as this
  book's sheet shows it, as read this sitting. Where the script rolls, it works out the modifier; never work it
  out yourself. Where no script roll is made (reduced mode, when the player rolls and tells you the number; and
  noticing without looking, which is 10 plus the modifier), the modifier is the score minus 10, halved, rounded
  down, so 3 is -4 and 18 is +4, plus `prof` when trained. A `player-rolled` test still gives `"score"`. Never
  from memory of another hero.
- `"prof"`: with `"score"` only, the proficiency bonus (`prof` on the sheet) when trained in it. A test gives
  `"mod"` or `"score"`, never both; `test` takes them as `--mod`, `--score` and `--prof`.
- `"rung"`, or `"target"` with `"attack"` or `"against"`: what it is rolled against (below).
- `"mode"`: advantage or disadvantage (below).
- `"hidden"`: true for a roll the player does not see; it is logged under `"neutral"`.
- `"neutral"`: the label a hidden roll is logged under (`World roll A`), a neutral label like its `"label"`; only
  with `"hidden"`.
- `"side"`: whose the roll is, never left out: `"player"` for the hero's or a companion's, shown in `lines`;
  `"other"` for anyone else's (a foe's, a bystander's, a hidden world roll), written whole in the Dice cell
  and left out of `lines` (`game-master.md`, "Behind the screen"). An initiative roll and a death save are always
  `"other"`, the hero's and a companion's included; `turn` refuses `"player"` on either, known by its label
  (`initiative`, `death save`). A test or roll without a side is refused before any die; a free `roll` or `test`
  takes `--side player` or `--side other`.
- `"planned"`: the id of the planned moment the roll settles (the row reads `planned moment <id>`).
- `"bypass"`: why a planned moment was settled without a roll (the row reads `no roll needed: <reason>`).
- `"free_attack"`: on a free attack (an attack, `"attack": true`), the name of the one that left ("In a fight").
- `"rolled"`: in reduced mode, the dice the player rolled and told you, in order: one whole number, or two for
  advantage or disadvantage (`[4, 17]`). Only with kind `player-rolled`, where every test and roll must carry
  it; any other kind refuses it.

A roll takes `"label"`, `"expr"` (the dice, `2d6+3`), and `"hidden"`, `"neutral"`, `"side"`, `"planned"`,
`"bypass"` and `"rolled"` (the expression's dice, in order) as a test does. A label never holds a planned
moment's id: `turn` refuses it. A key the spec, a test or a roll does not
list here is refused by name, before any die is rolled.

A test that names a difficulty (`rung`: easy, moderate, hard or formidable) is a roll against the ladder:
leave its target out and the script fills it in from the rules; give a target that disagrees and the script
refuses, naming both numbers. A test with no difficulty is a roll against a number the rules give elsewhere
(an attack against a creature's armour, a saving throw against a stated number, a contest): give its
`target`, which is used as it stands, and say which of the three it is. An attack says `"attack": true`;
its row reads `against armour 16`, and a natural 1 or 20 settles it. Any other test says `"against":
"stated"` for a saving throw or check against a number the rules state (`against a stated 13`), or
`"against": "contest"` for a contest (`against a contest of 14`). A test with no difficulty that says none
of these is refused, and nothing is rolled.

A test may also give `"mode"`: `normal` (one d20, the default), `adv` (advantage: two d20, the higher kept)
or `dis` (disadvantage: two d20, the lower kept). A roll with both advantage and disadvantage is given as
`normal`: the rules say the two cancel, whatever the number of each, and one d20 is rolled.

A roll in `"rolls"` (damage, a world roll) passes or fails nothing, so it takes no `rung`, `target`,
`attack` or `against`; a key a test or a roll does not take is refused by name. A `label` or a `neutral`
label holding `[`, `]`, `;`, `|`, a line break or a tab is refused, as the Dice cell cannot hold it as
typed. Each of these refusals comes before any die is rolled.

What `turn` prints, besides `rows` and the resume block's text (below):

- `lines`: the player's side's rolls, each as the Dice cell keeps it; a roll with `"side": "other"` is not in it.
- `shown`: the same rolls in the same order, each as it is to be shown (`telling.md`, "How it looks"). A free
  `roll` or `test` prints its own `shown` beside its `line`. With no `shown` printed (an older script), show
  `lines`.
- `save_now`: true when this exchange is saved now.
- `folded`: how many rolls made since the last row it took into this row: those of `roll`, `test`, `fate`,
  `defeat`, `death-saves` and `journey`, and the world's out-of-sight lines (`World roll A: 4`). They are in
  the row; they are not in `lines` or `shown`, and are not shown again.
- `message`, only when there is one: something to tell the player plainly, in your own words. It says when
  rolls made before the last save were dropped, or when held fight rounds were lost.
- `notes`, only when there are any: for you, never said, such as a slot count to write as a number in this save.
- `status_lines`: in every round of a fight, and whenever a change moves hit points: the hero's hit point line,
  then each companion's, each shown whole, as printed (`telling.md`, "How it looks").
- `card`: the settings card, once in a book's life (`telling.md`, "How it looks").
- `names_ops` and `talk_ops`, at a save only: the ops of one member each, on People and places and on How you
  like to play, put in this save as given ("Names and rulings"). `--resend` gives them again for the save it
  sends again. `names_note`: the script could not build `names_ops`; it says what to do.
- `dungeon_members`, at a save only: whole members, on Game master's notes and the Map tab, put in this save as
  given; `--resend` gives them again. With `"dungeon"`, also `dungeon` and `ways_on` (`dungeon.md`).

## The character sheet

The tab Your hero and companions is the player's character sheet: it is right at every save, with nothing more to
do. Its link is `sheet_link`, which the opening's check prints; when it prints none, it is the book's link, `#`, and
that tab's `files[].id` from the opening's call 1. `telling.md` ("How it looks") says when to give it. Giving a
link opens nothing by itself.

At its top, under "Ready for a fight", is the quick reference: one row for each weapon, spell and usable item, with
what it costs (an action, a bonus action, a level 1 slot, nothing: say plainly which are free) and what it does (to
hit, damage, range, healing, in a plain sentence), from the sheet and `reference/rules/`. Free ones first. Uses left,
slots, hit points and everything carried are in the hero's own table below it, never here. Write its rows anew at a
level-up, and add or take out a row when a usable thing is gained or lost, in that save.

- **A book with no such table** (any made before 0.5.0): add it in the first save after the opening. One member on
  Your hero and companions:
  `{"op": "insert", "target": {"kind": "blocks", "ids": ["<the tab's first paragraph>"]}, "side": "after", "source": {"as": "markdown", "from": {"kind": "inline", "content": "## Ready for a fight\n\n| What | Costs | What it does |\n| --- | --- | --- |\n| ... | ... | ... |"}}}`.
### Limits

The hero's limits are things this hero will not do: up to three lines under the hero's table, `Limit: <tag>: <plain
words>`, such as `Limit: unseen-strike: never strikes a foe who has not seen him`. The tag comes from this table;
`other` may be on more than one line.

| Tag | What it means |
| --- | --- |
| `unseen-strike` | Never strikes a foe who has not seen the hero |
| `mercy` | Spares a foe who yields or runs |
| `no-lies` | Never tells a lie |
| `keeps-word` | Never breaks a promise once given |
| `no-abandon` | Never leaves the helpless in danger |
| `no-theft` | Takes nothing that is not the hero's |
| `no-innocents` | Never harms someone who is no threat |
| `no-flight` | Never runs from a fight while a friend still stands |
| `other` | A limit in the player's own words, which no script can check |

- A limit counts in talk as in a fight. For `other`, and anything a script cannot see, read the limits before
  any act that might touch one, and ask.
- A new hero: when the hero is made, propose up to three that fit the hero's alignment and background, in plain
  words; the player may take, change or refuse each. The hero object holds them as `"limits": [{"tag": "...",
  "words": "..."}]`. The ready hero's are on its sheet.
- Every hero made from 0.7.0 has an `inspiration` row: `yes` while the hero has Heroic Inspiration. A new hero
  starts with what the open rules give its kind ("Human characters start each day with Heroic Inspiration"): a
  Human `yes`, any other `no`; `new-book` writes it. Spending it to roll a die again is `inspiration: yes → no`; a
  feature that gives it (Resourceful, after a long rest) is `no → yes`.
- `mercy`: a free attack on a foe running from the hero is an act against it ("In a fight", `"leaves"`).
- **A sheet with no Limit lines** (any book before 0.7.0) plays as before. At an opening whose check prints a
  `game_version` book older than the one running, if the sheet's own words already say something the hero never
  does, write it as a limit line with the closest tag in the next save, and tell the player so in one sentence.
  One member on Your hero and companions:
  `{"op": "insert", "target": {"kind": "blocks", "ids": ["<the hero's table>"]}, "side": "after", "source": {"as": "markdown", "from": {"kind": "inline", "content": "Limit: <tag>: <the sheet's words>"}}}`.
- **A sheet with no inspiration row:** the save that first changes `inspiration` adds it at the end of the
  hero's table, with that value in place of `yes`:
  `{"op": "insert", "target": {"kind": "blocks", "ids": ["<the hero's table>"]}, "side": "end", "source": {"as": "blocks", "from": {"kind": "inline", "content": [{"type": "row", "content": [{"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "inspiration"}]}]}, {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "yes"}]}]}, {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Heroic Inspiration: yes while the hero has it"}]}]}]}]}}}`.

- **A Ruling that gives another page as the sheet**, made in play by an older version: that page is no longer kept.
  Give `sheet_link` instead, say so once, and put it in the Ruling in place of the old link. A map page the player
  asked for is kept as the Ruling says.

## Making the book: one call

1. Run:

   ```
   hugh.py new-book --hero '{"name": "Mara", "level": 1, "xp": 0, "hp": 12, "hp max": 12, "ac": 16}' \
     --companions '[{"name": "Wren", "hp": 9, "hp max": 9, "ac": 12, "weight": 0.5, "hit_die": 8, "con_mod": 1, "attacks": 1, "prof": 2}]' \
     --settings '{"tone": "hopeful", "pace": "steady", "stakes": "standard", "start_place": "The salt road"}'
   ```

   The hero object may hold `"quick"`, the rows of "Ready for a fight" (The character sheet), each
   `{"what": "...", "costs": "...", "does": "..."}`: a hero the player built always has it; the ready hero has its own.
   It may hold `"limits"` (The character sheet, "Limits") and `"inspiration"` (`yes` or `no`; left out, a Human starts with `yes` and any other hero `no`).

   A party is the hero and up to two companions, each of weight 1 or 0.5; more is refused before any die
   is rolled.

   Run `new-book` once and send the `call` it printed: each run draws a different book.

2. Send its `call` as it is: `batch` with `container` = `call.container` and `batch` = `call.batch`. That one
   call makes all eight tabs, names them and puts them in order.
3. Do not open the doc and do not narrate it: on a phone an opened doc covers the chat and the box the
   player types in. Say, when the book is made, on lines of their own:
   `Your game is saved here: <the creation reply's frame.url>` and then that it is called `<the doc's title>`
   in Artifacts and they never need to open it. Then carry on playing.
4. Make the opening below once, so you hold the ids the saves need.

## Opening: three calls, nine reads

Never open the book on the player's screen: the player stays in the chat.

Every time a chat starts or resumes, make exactly these three calls, in this order, and no others. What
they read is what the opening needs and no more: it grows with what is still open, not with how long the
campaign has run.

1. The doc: `read` with `ref {"object": "project", "id": "<the doc>"}`. Its `files` give each tab's node id
   (`files[].content.id`), matched to the tab by `name`.
2. Start here, whole: `read` with `ref {"object": "node", "id": "<Start here node>"}`, `engine` `prose`,
   `container` `{"kind": "project", "id": "<the doc>"}`, payload `{"kind": "view"}`. The resume block is the
   code block after the heading "For the game master (ignore this)". Keep its id and `h`, the tab's `rev`,
   and the id of the progress table.
3. One `batch` of seven reads, which `hugh.py` builds from the first two results, pasted as they came:

   ```
   hugh.py opening-reads <<'<fresh end word>'
   <the results of calls 1 and 2, pasted>
   <fresh end word>
   ```

   `<fresh end word>` is never used as written. For each call, make up an end word of ten letters and digits,
   never one written in any file; check that no line of the pasted text is that word; keep it in single quotes,
   so nothing in the block is read.

   Send what it prints as it is: `batch` with its `container` and its `batch`. The seven reads, in order:

   | Tab | Read | Why |
   | --- | --- | --- |
   | Your hero and companions | whole | the party |
   | The resume block's `chronicle tab` | from the `episode table` on | the current episode's table; just after a close, the old table, then the new heading and its empty table |
   | Unfinished business | the `open business table` only | what is still open, not what is finished |
   | People and places | the `names table` only | the names, their tags and what each thinks of the hero, not what the hero knows of each |
   | The story so far | from `story from` on | the last two paragraphs |
   | How you like to play | the `choices table` only | the choices; its Rulings row, "Rulings so far, by topic", names the rulings' headings |
   | Game master's notes, in code | whole | the plans, counts, steps and sealed notes |

   A read member is `{"verb": "read", "ref": {"object": "node", "id": "<the tab's node>"}, "engine": "prose",
   "payload": {"kind": "view", "parentId": "<table>"}}` (one table), `{"kind": "view", "from": "<id>"}` (that
   block and everything after it) or `{"kind": "view"}` (the whole tab).

Where the resume block gives an id as `-` (a new book, or a new What happened tab) or short (`.89`), the read
is of that tab whole. At the next save, write in each id the whole read showed. The rulings themselves are not
part of the opening: when a topic on the Rulings row comes up in play, read How you like to play whole. The design asks
an opening for the rulings' headings and the topics in play; this reads the headings from that row,
and the topics only once one is in play, because which topics are in play is not known until the scene
starts.

Ids in a read come short after the first (`.983`); the full id is the read's session prefix and the short
part (`m6y81f3e88b.983`). Write full ids in calls, in the resume block and in anything you give `hugh.py`: a
short id is refused.

### Finding the book

1. The book is found by its link: the one said in this chat when the book was made or at a stop, or one the
   player pastes. There is no call that searches for a book. A player who has lost the link finds the book by its
   title in Artifacts, in the Claude app, and pastes its link.
2. Take the link's last part, after the final `/`; if that part has a hyphen, take what follows the last
   hyphen. The whole-doc read with that as `ref.id` (object `project`) is the opening's call 1, not a call
   before it.
3. That read's `value.artifact.slug` is `<the doc>` for every call after it (`opening-reads` takes it from
   there); `value.name` is its title (used when two links are in the chat). (tests/live/book-recipe.md,
   call 53.)

### The check

Paste the whole results of calls 2 and 3 into one command, every ack in them, as they came, xml and all: the
sheets in call 3's reply are what the entries are checked against. Nothing is retyped (the end word: Opening,
step 3):

```
hugh.py verify --tab "<chronicle tab>" <<'<fresh end word>'
<the results of calls 2 and 3, pasted>
<fresh end word>
```

The anchor is the resume block's `stamp at last close`, taken from the paste (`--anchor` overrides it). The
check refuses a paste with no What happened table in it; an empty table, as on a new tab, counts. It checks
every row after the anchor, then that the last row is the resume block's `last stamp` and `last entry`.
`"ok": true` means the book is whole; give the first turn `--prev-from-book <last stamp>`, not `--doc-rev`
(one or the other, never both), and, in a new chat, `--n <last entry + 1>`. A paste with no resume block in it
is never whole, nor is one with no Your hero and companions read (`chain_ok` still says whether its rows
chain): paste calls 2 and 3 together, whole. A read that folded a table (`<gap/>` inside it) is refused: read
that tab whole. Anything else names the rows at fault. Mend it in three steps:

1. Tell the player in one plain line which entry the check found wrong, and that nothing already written is
   changed or removed.
2. Add one `correction` row with `turn` (`"kind": "correction"`): its "true" says what was wrong, and each
   change goes from the value the book now ends at to the one the last good row gives.
3. That turn takes `--prev-from-book` the check's `last_stamp` (the book's last row, never the last good row's
   stamp) and, in a new chat, `--n <last entry + 1>`. A row the check names again after its correction is not
   mended twice.

When it gives `card` (a book past its first scene that has never shown it), show it at this opening, after the
recap, above the choices; the next save writes its row (`talk_ops`).

Its `versions` are each tab's revision as read: keep them for the next save's `tab versions`. `audit --tab` and
`close-check --tab` take the same paste, and refuse a tab name that is not a What happened tab.

If this chat has told a moment the book's last row does not hold (it was held, and the script's record is gone:
`turn` says no record is kept), write it first: one `correction` turn whose "true" says what happened, how its rolls
came out in words, and its `changes`. Never roll it again, and never let what the player was told go unsaved.

Quote marks need no care: a row is stamped as the book will hold it, and a row from before 0.5.0 whose straight
marks the book turned curly passes. An old book's earlier rows, before the last close, are never checked again.

The check also prints `limits`, the sheet's limit tags (The character sheet, "Limits"): give them to every turn as
`"limits"` and to `award` as `--limits`. And it prints `game_version`, the version that last saved the book and
the one running: it is for the scripts, and is never said. When it prints `note`, say the note once, as it stands, in a line of its own before
the recap; the game plays on as usual.

When it also prints `ruling` (a book last saved before 0.7.0), that `note` is all the player is told of it. The
`ruling` is one Ruling, given once in a book's life: the first save's `talk_ops` write it at the end of How you like
to play, after every ruling already there, with its topic, `Settled by the rules`, on the Rulings row. No ruling
already in the book is changed or removed. Only when that save gives no `talk_ops`, write it yourself in that
save, as a ruling on a new topic ("Names and rulings"), its words exactly as printed. A save carrying it that is
refused is mended as any other ("A refused save"): built again, it holds the Ruling's heading and line alone. A
"None yet." sentence left beside it stays; leave it.

### A book made by an older version

A book made by an older version of the game is played as it stands. Its resume block may have no
`game version` line (any book before 0.4.0): the first save writes it. A row, table line or wording these files
no longer describe is left alone: never offered, never changed and never mentioned, so the player is never given a
choice about Brother Hugh, old book or new. Two such are a choice about how often Brother Hugh comes by, on How
you like to play, and a road's risk given as counts (`2 fights and 1 hard moment, the hardest rated moderate`)
in Start here's "Where you could go next". Where such a road's risk would be told, tell its `card.risks` from
`hugh.py leads <the road's code in the Plans table>` instead. From episode 3's close on, the roads the close draws
still write every card afresh. Find every row by what the read shows, never by a fixed number: a book made by
0.1.0 holds one more choice row.

A book made before 0.7.0 has a names table of one column, and no settings card row: `turn`'s `names_ops` adds
each column the table lacks (Tag, Thinks of the hero, How far) the first time a name is written, and the check
gives `card` and `ruling` at its first opening (The check). An empty or `-` Thinks of the hero or How far cell means no view yet, or no
place the story made. A pace
written in other words than `brisk`, `steady` or `slow` is read as the nearest of the three and left as written
until the player changes it.

## Saving: one batch, three parts

Outside a fight `turn` saves every second exchange, and at once when a scene opens, experience is paid, someone
falls or the row is not ordinary play. When it says `"save_now": true`, send one `batch` with one member for each
tab that changes, usually these three. A refusal of any part refuses the whole batch, so the book is never half written.

1. What happened: insert the turn's `rows` at the end of the episode table: all of them, a held moment's too.
2. Each of the turn's `sheet_changes`, which counts the held moments in: replace the `before` text inside its
   cell with the `after`. A `gear` change is one item: `- → a rope` adds it to the cell, `a rope → -` takes it
   out. Rows count from 0, the heading row; columns from 0, so the Now column is 1.
3. The resume block: replace it as text with the `resume.text` that
   `hugh.py turn --resume '<json>' --versions '<json>'` gives, guarded with `ifHash` (the block's `h`) and
   `ifRev` (the Start here tab's `rev`), both of which `turn` prints as `guard`.

   The check at the opening keeps the block for this chat, so you give `turn` only what changes:
   `--set '{"situation": "...", "question": "..."}'` (`place`, `scene`, `episode table` and the other lines by
   the block's own labels; `{}` when none changes), at every `turn`, held or saved. After a save, the next `turn`
   also takes its reply, in place of `saved` and `--doc-rev`: `--landed '{"<node>": <rev>, "hash": "<h>"}'`, each
   tab the save wrote with its `rev` in the reply's `acks`, and the `h` of the `<codeBlock>` in the reply.

   Keep `situation` to two or three sentences: where the hero stands now and what is about to happen. Every save
   writes it out, so a long one makes the player wait. A fact that lasts goes where it belongs: a person or place in
   What your hero knows, a promise, plan or debt in Unfinished business, a wish of the player's under Rulings. When
   `turn` prints `shorten`, do that in this save or the next.

   When this chat keeps no record (`turn` says so), use the long form, which always works. `--resume` is the
   resume block as the book holds it, with the lines you change: from the
   opening's paste by `parse-book --tab "Start here"`, then the last save's `resume.state`, or after a close
   the `state` that `resume-block` printed (never the block from before the close). `--versions` is the
   `versions` from the opening's check or the last `saved`; `turn` refuses `--resume` without them, before
   any die is rolled, and merges them into the block's own (a tab not read this sitting keeps its version).
   `turn` fills in `last entry`, `last stamp`, `save number` (one more than the block's) and `game version`
   (the version running).

```json
{
  "container": {"kind": "project", "id": "<the doc>"},
  "batch": [
    {"verb": "update", "ref": {"object": "node", "id": "<What happened node>"}, "engine": "prose",
     "payload": {"ops": [
       {"op": "insert", "target": {"kind": "blocks", "ids": ["<episode table>"]}, "side": "end",
        "source": {"as": "blocks", "from": {"kind": "inline", "content": ["<the turn's rows, as given>"]}}}
     ]}},
    {"verb": "update", "ref": {"object": "node", "id": "<Your hero and companions node>"}, "engine": "prose",
     "payload": {"ops": [
       {"op": "replace",
        "target": {"kind": "find", "text": "12", "within": {"kind": "cell", "table": "<Mara's table>", "row": 3, "col": 1}},
        "with": {"from": {"kind": "inline", "content": "7"}, "as": "text"}}
     ]}},
    {"verb": "update", "ref": {"object": "node", "id": "<Start here node>"}, "engine": "prose",
     "payload": {"ops": [
       {"op": "replace",
        "target": {"kind": "find", "text": "75", "within": {"kind": "cell", "table": "<progress table>", "row": 2, "col": 1}},
        "with": {"from": {"kind": "inline", "content": "150"}, "as": "text"}},
       {"op": "replace", "target": {"kind": "blocks", "ids": ["<resume block>"]},
        "ifHash": "<its h>", "ifRev": 4,
        "with": {"from": {"kind": "inline", "content": "<resume-block's text>"}, "as": "text"}}
     ]}}
  ]
}
```

Leave out a member with nothing to change. The resume block keeps its id when replaced as text. The next turn's
`--landed` takes the reply (part 3). Only in the long form, paste the batch you sent and its reply into one command
(the end word: Opening, step 3):

```
hugh.py saved --versions '<the turn's resume.state.versions: what this save wrote into the block>' <<'<fresh end word>'
<the batch sent, then its reply, as they are>
<fresh end word>
```

It gives `versions`, each tab's revision after the save (from each written member's `rev` in the reply's
`acks`, a read member's `data.rev`, a new tab's `id` and `rev`; a tab the save did not touch keeps the
version given), for the next save's `--versions`, and
`guard`, the `ifRev` and `ifHash` for the next replace of the resume block (that member's `rev`, and the `h`
of the `<codeBlock>` in its `xml`). Give the next turn `--doc-rev <guard.ifRev>`. The document tools keep a
revision per tab and none for the whole doc, so the block records one per tab, by node id, as they stood
before the save that writes it. A new book's block says `save number: 0` and `tab versions: -`; the first
save writes the versions its opening read.

At the first save of an episode, write the episode table's full id (the read's prefix and the short part, as
in calls) into the resume block's `episode table` (the close's ack and the opening's read show it). At any
save, write in every id the resume block still gives as `-`, except `story from`, which only a close sets.

A batch may end with read members (the opening's shape). A read after a write in the same batch sees the
write, so a read-back can ride in the save itself.

### Names and rulings

- Someone or somewhere new: the turn that first names them gives `"names"`; so does a turn that offers an
  old name with no tag yet. In the save, `turn` gives `names_ops`: the ops of one member on People and places,
  as given. They add each new row with its Tag, two to six plain words (the world file's own words for a name
  it holds), give an old row its tag, write or change a Thinks of the hero cell, write a made place's How far
  cell, and first add any column the table lacks. Their details go in What your hero knows. Only when `turn` gives `names_note` instead, add the rows by hand, as
  below, with a cell for each column the table has:

  ```json
  {"verb": "update", "ref": {"object": "node", "id": "<People and places node>"}, "engine": "prose",
   "payload": {"ops": [
     {"op": "insert", "target": {"kind": "blocks", "ids": ["<names table>"]}, "side": "end",
      "source": {"as": "blocks", "from": {"kind": "inline", "content": [{"type": "row", "content": [
        {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Twogates"}]}]},
        {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "a halfling farm on the road south"}]}]},
        {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "-"}]}]},
        {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "-"}]}]}]}]}}}
   ]}}
  ```
- A ruling on a topic not yet in the book: one member on How you like to play, in the save that makes it.
  Insert the topic's heading and the ruling at the end of the tab, and replace the Rulings row's second cell
  (`none yet`, or the topics so far) with the topics so far and the new one. The Rulings row ("Rulings so far,
  by topic") is one more than the number of choices above it, counted from the read: row 2 in a ready book,
  which has one choice, row 6 in a book made from all five questions, and row 4 in this example, whose book has
  three; a book made by 0.1.0 holds one choice more. A row added later goes at the end of the table, after the
  Rulings row, and never moves it: the settings card's (`turn`'s `talk_ops`), or a setting the book has no row
  for, inserted as a names row is, with its two cells. The first ruling also replaces the sentence that says
  there are none:

  ```json
  {"verb": "update", "ref": {"object": "node", "id": "<How you like to play node>"}, "engine": "prose",
   "payload": {"ops": [
     {"op": "replace", "target": {"kind": "find", "text": "None yet. Each ruling is one line, under a heading for its topic."},
      "with": {"from": {"kind": "inline", "content": "Each ruling is one line, under a heading for its topic."}, "as": "text"}},
     {"op": "insert", "target": {"kind": "root"}, "side": "end",
      "source": {"as": "markdown", "from": {"kind": "inline", "content": "### Crossing water\n\nA hero in armour cannot swim; deep water needs a boat or a rope."}}},
     {"op": "replace", "target": {"kind": "find", "text": "none yet", "within": {"kind": "cell", "table": "<choices table>", "row": 4, "col": 1}},
      "with": {"from": {"kind": "inline", "content": "Crossing water"}, "as": "text"}}
   ]}}
  ```

- A further ruling on a topic already there: read How you like to play whole (the topic is in play), then
  insert the line after the topic's last ruling:
  `{"op": "insert", "target": {"kind": "blocks", "ids": ["<the topic's last ruling>"]}, "side": "after", "source": {"as": "markdown", "from": {"kind": "inline", "content": "<the ruling>"}}}`.

### In a fight

Before a fight, check it:

```
hugh.py size-fight --level 1 --hero-hp 12 --companions-hp '[9]' --size low \
  --enemies '[{"cr": 0.25, "xp": 50, "takes_turns": false, "named": false}]' --setting standard
```

`--level` is the hero's level; `--hero-hp` the hero's `hp max`; `--companions-hp` each companion's hit point
maximum (`'[]'`, or left out, for a hero alone); `--size` is `low`, `moderate` or `high`; `--enemies` lists
each enemy's challenge rating, and for a planned fight is copied from the plan `read-plan` prints;
`--setting` is the How dangerous row (`gentle`, `standard` or `deadly`). It prints `ok` and its `problems`,
and `staked`: whether death is staked. A fight that is not `ok` is changed until it is.

`turn --fight-round N` holds rounds and says when to save: round 1, every third round, and whenever the
hero's or a companion's hit points reach 0. When it saves, its `rows` hold every held round; insert them all. A
player who stops in between is saved first (`open-and-close.md`, "Stopping").

Every round's spec gives `"limits"` (What `hugh.py turn` is given), `"leaves"` and `"casts"`, each `[]` when empty:

- `"leaves"`: every creature that left a foe it fought hand to hand by its own movement, fleeing and breaking off
  included (`rules-sheet.md`, sections 7 and 13): `{"who": "<the one leaving>", "left": "<the foe left>", "seen":
  true or false (the foe left can see it), "careful": true or false (it withdrew with care: the Disengage action,
  or a feature that moves it without drawing a free attack)}`. Each one seen and not careful gives the one left a
  free attack: put it in `"tests"`, `"attack": true` and `"free_attack": "<who>"`, before the rest. `turn` refuses
  a round that lacks one, or has one no leave gives. Foes take theirs; the player's side takes its own unless a
  standing order holds it. A leave may add:
  - `"reaction": "spent"` when the one left has no reaction this round (it took a free attack already, cast a
    spell on another's turn, or cannot act), or `"held"` when a standing order keeps it for something else. A
    creature takes one free attack a round: when two leave it, it strikes at one and the other leave is `"spent"`.
  - `"declined": "<why, in a few words>"` when the free attack is not taken: the player's choice, a standing
    order, a limit.
  - `"runs_from_hero"`: true or false, on every leave while the hero's limits hold `mercy`: whether it is a foe
    running from the hero. Such a foe is spared unless the player is asked and says yes (`"acts"` and `"agreed"`
    both `["mercy"]`, with the attack); spared at a real cost, the limit is kept (`"kept"`).
- `"casts"`: each spell slot spent, in a fight or not, `{"who": "<the caster>", "spell": "<its name>", "slot":
  "<the sheet field spent from, such as level 1 slots or Wren level 1 slots; none for a cantrip or a spell cast
  without one>"}`, with `"turn": "<whose turn>"` for a spell on another's turn, which spends the caster's
  reaction. A creature spends one slot a turn to cast a spell; `turn` refuses a second, a slot from a count at 0,
  and a slot whose count does not go down by one in `"changes"`. Name slot counts `level 1 slots`, `level 2 slots`
  and so on. A slot a feature spends without casting (a Sorcerer's Font of Magic, a Bard's slot for Bardic
  Inspiration) adds `"casting": false`: its count goes down, and it is not the turn's one slot. A foe's cast adds
  `"side": "other"`, its slot is `"level <n>"`, and nothing changes: a foe's slot counts are never written anywhere
  the player reads; only the hero's and companions' counts, on the sheet, go down. An older sheet's count written
  in words (`2 of 3`) is read; one that cannot be read is taken, and `notes` says to write it as a number.

### Paying experience

`hugh.py award --state '<the record>' --kind <kind> ...` (`game-master.md`, "Experience"), by kind:

- `fight`: `--amount` the enemies' experience, `--weight` as `size-fight` printed, and `--outcome`: `won`
  (killed, captured, yielded or won over), `driven-off` (fled and got away) or `bypassed` (a planned fight the
  hero got past another way: `--plan <the Playing code> --fight <its F id in that code, like F42>` in place of
  `--amount` and `--weight`; a dungeon's group got past takes `--group <its letter>` instead, `dungeon.md`). A planned fight won or driven off also takes `--plan` and `--fight`, so it pays once;
  an unplanned one takes neither. With `driven-off` or `bypassed`, `--foe '<the name People and places gives it>'`; with
  `driven-off`, `--limits '<the hero's limit tags, as a JSON list>'`. A fight won against a foe that got away
  before: add `--foe`, and its held half is paid too.
- `held`: `--foe '<name>' --outcome killed`, `captured` or `peace`, once a foe that got away is dealt with.
  It pays only for a name the record holds.
- `planned`: `--plan <the Playing code> --moment <its id, from read-plan>`, and how it was settled: `--roll
  <the rung of the shown roll>`, or `--cost '<what the choice cost the hero, in a few words>'`. No `--amount`:
  the plan gives the rung.
- `thread`: `--amount low`, `moderate` or `high`, as Unfinished business has it. `opening-scene`:
  `opening-episode.md`.

`--level` (the level on Start here) is needed only by a record with no `level`. `hugh.py rest --long --state
'<the record>' --companion '<numbers>'` is the long rest (`game-master.md`, "Level-ups").

### A refused save

If the batch comes back `"reason": "guard_mismatch"`, another chat wrote the book after your last read and
nothing of your batch was written. Tell nothing yet, and do not send that batch again. Make the opening's
calls 2 and 3 again and run the check on them (The check). Then, by what the book now says:

- The moment you hold still fits it. Build the save again on the book as read, from the same paste (the end
  word: Opening, step 3):

  ```
  hugh.py turn --resend "<chronicle tab>" --set '<json>' <<'<fresh end word>'
  <the results of calls 2 and 3, pasted again>
  <fresh end word>
  ```

  `--set` is this moment's lines, over the block the check has just read (the long form: `--resume`, the block from
  this read by `parse-book --tab "Start here"`, and `--versions`, the check's). It puts the entry this chat holds after the book's last, its roll
  as it was; it makes no new entry and rolls nothing. Send its `rows`, `sheet_changes` and `resume.text` as a save, built
  afresh from this read: the guard, and each cell's old text as the book now shows it. Once it is accepted,
  tell the moment, with the roll lines the first `turn` printed, and its `card` if it gave one. If it prints `note` instead, what you sent
  is in the book already: send none of it again.
- It does not fit: the other chat moved the hero, ended the fight the moment belongs to, or changed a value
  the moment changes (the book no longer shows its `before`). Run `hugh.py state --drop`, which forgets the
  entry this chat holds, and the names and card row it held for that save, say in one plain line that the game moved on in another chat, and play from the book
  as read: the next turn takes `--prev-from-book <last stamp>` and `--n <last entry + 1>`.

A refused close batch holds no `turn` rows: run `--resend` all the same, which prints `note` and sets the
script to where the book ends, then build the close batch again on this read. A `turn` given a `--spec` while
a save it made is not in the book is refused, and rolls nothing.

A save sent with no reply at all: make calls 2 and 3 again and run the check. A close batch landed only if
the block now reads `episode is: closed`. For any other save, look at the entries. If the book's last entry is
the one you sent, the save landed. A save that landed: tell it, and take the next guard and `--versions` from
this read and check, and `--prev-from-book <last stamp>` for the next turn. One that did not (the check prints
`mend`): build it again on this read, as for a refused one. Only send the same batch again when no check has run
since it was built, as in the refusals below. Sent again after a check all the same, the next `turn` or
`resume-block` is refused: make calls 2 and 3 again and run the check.

A refusal that names the People and places member (an older book's new column, most often): send the
same save again without that member, built from the same `turn` output, and run `hugh.py state
--names-refused`. A save is never held back for its names. From then on `turn` gives `names_note` in
place of `names_ops` and asks no tag of a name; still offer each name with its tag, in words (`telling.md`,
"Choices"). The mark lasts until a check finds no save to mend, or finds every column; then the names are
tried again.

Any other refusal: nothing was written. The refusal names the fault (a short id is the usual one). Mend the
call and send it again, built from the same `turn` output. Never run `turn` again for that moment: a second
`turn` makes a second entry.

## Closing an episode: one batch

After `close-check` passes:

1. The story so far: replace the placeholder sentence with the episode's paragraph (first close), or insert
   the paragraph at the end of the tab (later closes).
2. What happened: insert the next episode's heading and empty table at the end of the tab.
3. The resume block, by the `text` of
   `hugh.py resume-block --set '<json>' --landed '<json>'` (as at a turn; the long form is `--state` and
   `--versions`, the whole block as at a save's `--resume`), with these lines changed: `episode is: closed`, `stamp at last close` = the
   last stamp, `experience carried` = `close-check`'s `card.carry`, what `hugh.py carry` reports. Leave `save number` as the block has it:
   `resume-block` fills it in, one more than the block's, as `turn` does at a save. It fills in `game version`
   too. `--versions` is the `versions` from the opening's check or the last `saved`, as at a save.
   Keep `episode table` on the old id until the next episode's first save. At a later close, set `story
   from` to the id of the paragraph the opening showed last in The story so far, so the next opening reads
   it and the new one; at the first close leave it as it is.
4. Names: when `close-check` gave `untagged`, add `--names '[{"name": "<name>", "tag": "<its tag>"}]'` to
   `resume-block`, one entry for each, its tag taken from the world file or the row's What your hero knows
   words. Its `names_ops` is one more member, on People and places, and its `talk_ops`, when given, one on
   How you like to play, as at a save.
5. A dungeon: `resume-block`'s `dungeon_members`, when given, are more members, as at a save. When `roads`
   printed a change with field `Dungeon` (a chat that keeps no record), write it in the Steps table: the
   Dungeon row's Code cell, or, with no such row, a row `| Dungeon | <its after> |` added at the table's end.

```json
{
  "container": {"kind": "project", "id": "<the doc>"},
  "batch": [
    {"verb": "update", "ref": {"object": "node", "id": "<The story so far node>"}, "engine": "prose",
     "payload": {"ops": [
       {"op": "replace", "target": {"kind": "find", "text": "Nothing yet: the story begins with your first episode."},
        "with": {"from": {"kind": "inline", "content": "<the episode's paragraph>"}, "as": "text"}}
     ]}},
    {"verb": "update", "ref": {"object": "node", "id": "<What happened node>"}, "engine": "prose",
     "payload": {"ops": [
       {"op": "insert", "target": {"kind": "root"}, "side": "end",
        "source": {"as": "markdown", "from": {"kind": "inline",
          "content": "## Episode 2\n\n| # | What is now true | Dice | What changed | Kind | Check |\n| --- | --- | --- | --- | --- | --- |"}}}
     ]}},
    {"verb": "update", "ref": {"object": "node", "id": "<Start here node>"}, "engine": "prose",
     "payload": {"ops": [
       {"op": "replace", "target": {"kind": "blocks", "ids": ["<resume block>"]},
        "ifHash": "<its h>", "ifRev": 4,
        "with": {"from": {"kind": "inline", "content": "<resume-block's text>"}, "as": "text"}}
     ]}}
  ]
}
```

For a later close, the story member is an insert instead:
`{"op": "insert", "target": {"kind": "root"}, "side": "end", "source": {"as": "markdown", "from": {"kind": "inline", "content": "<the paragraph>"}}}`.
End the batch with a read of The story so far `from` the new `story from` to see the two paragraphs the
next opening will read.

`resume-block` refuses to run without `--versions`, and prints `state` beside `text`: the values the block
now holds. After the reply, paste the batch and its reply into
`hugh.py saved --versions '<resume-block's state.versions>'`, as after a save: its `versions` and `guard` are
for the next save, and `resume-block`'s `state`, with the lines the next save changes, is that save's
`--resume`.

## A new What happened tab every ten episodes

Episodes 1 to 10 are written in What happened; 11 to 20 in "What happened, episodes 11 to 20", and so on
(`episodes_per_chronicle_tab` in rules.json). Ask the script, never work it out:

```
hugh.py chronicle-tab --episode <the next episode> --doc <the doc>
```

It gives the tab's `name` and `order` (`a201` for 11 to 20, `a202` for 21 to 30: after What happened and
before Unfinished business), and `new_tab`. When `new_tab` is true, the close of the episode before is one
batch: its `members` (four: the file, its node with the first line, the heading and an empty table, the
file pointed at the node, the tab named and placed), then the story member, then the resume block, then a
read of The story so far `from` the new `story from`. There is no Episode heading inserted into the old
tab. In the resume block set `chronicle tab` to the new name and `episode table` to `-`; the next opening
reads that tab whole and the first save writes the new table's id. The reply gives the new tab's file id as
`minted` and its node id under `lids`. This batch ran as call 50:

```json
{
  "container": {"kind": "project", "id": "<the doc>"},
  "batch": [
    {"$lid": "f", "verb": "create", "object": "file", "payload": {"value": {"birthName": "taba202.ldoc"}}},
    {"$lid": "n", "verb": "create", "object": "node", "engine": "prose",
     "payload": {"parent": {"object": "file", "id": "$lid:f"},
                 "source": {"as": "markdown", "from": {"kind": "inline",
                   "content": "What happened in your game, one numbered line for each moment the game saved.\n\n## Episode 21\n\n| # | What is now true | Dice | What changed | Kind | Check |\n| --- | --- | --- | --- | --- | --- |"}}}},
    {"verb": "update", "ref": {"object": "file", "id": "$lid:f"},
     "payload": {"kind": "value", "value": {"birthName": "taba202.ldoc", "content": {"kind": "node", "id": "$lid:n"}}}},
    {"verb": "update", "ref": {"object": "project", "id": "<the doc>"},
     "payload": {"kind": "patch", "patch": [
       {"op": "set", "path": ["tabs", "$lid:f"], "value": {"name": "What happened, episodes 21 to 30", "order": "a202"}}
     ]}},
    {"verb": "update", "ref": {"object": "node", "id": "<The story so far node>"}, "engine": "prose",
     "payload": {"ops": [
       {"op": "insert", "target": {"kind": "root"}, "side": "end",
        "source": {"as": "markdown", "from": {"kind": "inline", "content": "<the paragraph>"}}}
     ]}},
    {"verb": "update", "ref": {"object": "node", "id": "<Start here node>"}, "engine": "prose",
     "payload": {"ops": [
       {"op": "replace", "target": {"kind": "blocks", "ids": ["<resume block>"]},
        "ifHash": "<its h>", "ifRev": 11,
        "with": {"from": {"kind": "inline", "content": "<resume-block's text>"}, "as": "text"}}
     ]}},
    {"verb": "read", "ref": {"object": "node", "id": "<The story so far node>"}, "engine": "prose",
     "payload": {"kind": "view", "from": "<story from>"}}
  ]
}
```

## Game master's notes, in code

- Plans: `Episode 1` to `Episode 3` first, the opening's fixed plans, each with its code and Clock `-` (a hero
  brought in has one drawn `Episode 1` row instead, `hero-card.md`);
  then one row per road, its plan code and its clock (a game with two clocks gives Road 3 `Clock A`).
  `hugh.py read-plan <code>` rebuilds the plan.
- Counts: two or three clocks, `Clock A`, `Clock B` and perhaps `Clock C`, each `N of 6`,
  `N of 6, held in episode E` or `N of 6, ended` (`6 of 6` is full, and stays full); `Count D`, the hero's day,
  1 in a new book; `Count E`, the episode number of the last visit, for `hugh.py hugh-due --last-seen`;
  `Count V`, how many visits Brother Hugh has made, 0 in a new book.
- Steps: `Ladder`, the code `hugh.py hugh-ladder` drew; `Clocks`, each open clock's letter and the number of
  its threat, like `A3.B1.C5`; then three rows you keep. `Playing`: the code of the plan in play (a new book
  writes episode 1's). `Played`: the codes of the two episodes before it, older first, with a space between,
  or `-`. `Signs`: the signs a close printed that are not yet played, like `T3.2 T1.4`, or `-`. Each is saved
  as the clock cells are, a cell replace in this tab, never through `turn` or `mint`, which refuse them by
  name (`open-and-close.md` says when each changes). Last, once a dungeon is offered, `Dungeon`: its code and
  where the hero stands in it. The script writes that row, in `dungeon_members`; never write it yourself.
- `hugh.py clocks`, `clock-hold`, `clock-back`, `clock-end`, `clock-tick` and `days` read this tab, pasted on
  standard input with `--tab "Game master's notes, in code"`, and print the changed cells as `changes`; write
  each as a cell replace in the Counts table of this tab, in the same save batch as the exchange, never through
  `mint` or `turn`; they never write the tab themselves.
- Sealed notes: `Note 1` to `Note 12`, each with Opened `no` or `yes`. Open one with `hugh.py open "Note 3"` and
  set its Opened cell to `yes` in the next save, by a cell replace in this tab, never through `turn` (`open`
  prints the change as `save`; if the cell already says yes, nothing is saved for it). Note 3 is row 3 of the
  Sealed notes table, column 1:

  ```json
  {"verb": "update", "ref": {"object": "node", "id": "<Game master's notes node>"}, "engine": "prose",
   "payload": {"ops": [
     {"op": "replace", "target": {"kind": "find", "text": "no", "within": {"kind": "cell", "table": "<Sealed notes table>", "row": 3, "col": 1}},
      "with": {"from": {"kind": "inline", "content": "yes"}, "as": "text"}}
   ]}}
  ```
