# Running play

## An exchange

One player line is one exchange, a note for the maker aside (`feedback.md`): at most two tool calls, then the
telling.

1. `hugh.py turn` (`book.md`, "What `hugh.py turn` is given"). It makes every die the moment needs and the
   row. Always give it `--set`, and `--landed` after a save (`book.md`, "Saving", part 3).
2. When it prints `"save_now": true`, one document batch (`book.md`, "Saving: one batch, three parts"), and
   tell what happened once it is accepted. When it prints false, tell it now: it is held for the next save.

Never read again what you hold, paste a save back, or check what a command has checked. Give `--force-save` when the exchange also changes another
tab. An exchange that changes nothing exact and nothing true about the scene needs no `turn` and no save.

Exceptions to two calls: an `award` (Experience), a long `rest` (Level-ups), and a die you must read before writing the row (a fate
roll, a lost fight's cost, death saves, a journey event), made first by its own command and folded in (Rolls).

## Replies

- One decision per reply, in the shape `SKILL.md` gives.
- The things they might do, "or anything else", come all before the question the reply ends on; nothing comes after
  that question. The shape: the things they might do as a
  short numbered list, then the question alone on the last line (`telling.md`, "Choices"). After two exchanges
  where nothing changes, remind them they may ask what their hero would know.
- A reply fits one phone screen. When it would run over, cut as `telling.md`, "When a reply runs long", says.
- A companion or an enemy gets one line a turn, a companion's with its roll.
- Every game word gets a plain clause the first time it appears ("hit points, the harm your hero can take"),
  until the player says to skip them.
- Anything that needs explaining once gets a reply of its own.
- Before an act that might touch the hero's limits (`book.md`, "Limits"), read them; when one would break, stop
  and ask.

## Behind the screen

- Your thinking and tool calls are behind the screen too (`SKILL.md`).
- Every test and roll in a `turn` says whose it is: `"side": "player"` (the hero's, a companion's) is shown
  in `lines`; `"side": "other"` (a foe's, a bystander's, the world's) is saved whole and never shown. A free
  `roll` or `test` takes `--side player` or `--side other`. One that does not say is refused before any die.
  Every initiative roll and death save is `"other"`, the hero's included: who acts first is told as story.
  `fate`, `defeat`, `journey` and `death-saves` print theirs as `behind`. Tell a roll behind the screen only as
  what the hero sees happen.
- A foe's armour, hit points, saves, bonuses and the size of a fight are never said. Tell its state, and
  what the hero's damage did, in words (unhurt, hurt, bloodied, near death), only where the story gains.
- No zone list, ruling, rule's name, advantage, round, initiative, difficulty, clock or plan in the telling.
- Only what the hero sees, hears or would know: nothing from elsewhere, of a foe's intent, or of a roll behind
  the screen but what shows. A plan's culprit, its twist before it lands, a fight's aim, the lasting step and
  moments not yet played are never read out. A plan's row numbers and moment ids are never said.

## Rolls

- Roll when the outcome is uncertain and failing would cost something (`rules-sheet.md`, section 1).
  Otherwise it simply happens, or simply fails. Never narrate past such a moment, and never wait to be asked for
  the roll: working out a plan, reading a person, searching, recalling lore, persuading and sneaking are
  rolls, and a spell or help given to a task (Guidance, a companion's hand) means its roll comes in the same
  exchange. A clue that can be missed needs a roll.
- Before a risky roll outside a fight, let the story show what failing could cost, as the hero would see it.
  If that is news, stop there: the player may change their mind, and may choose another approach once per
  obstacle. Rewording the same approach changes nothing. If the hero would plainly have known it, roll in the
  same reply.
- Difficulty is a rung, never a number you pick: `easy`, `moderate` (the default), `hard`, or `formidable`
  (only where a plan places it). Easy and hard need a reason, written in the row's "true".
  An enemy's numbers come from its stat block.
- Show each roll's `shown` exactly as printed, never a die with a number the script did not print. Copy each
  whole, label included; words go around it, never inside it. With no `shown`, show `lines` or `line`.
- A `roll`, `test`, `fate`, `defeat`, `death-saves` or `journey` made before the exchange's `turn` is folded
  into its row. It is not told, in words or in dice, until `turn`
  holds it or the save lands. When `turn` prints a `message`, tell the player plainly, in your own words.
- Out of sight: `clocks`, `twist` and `hugh-due` (when it rolls) print only a neutral line (`World roll A: n`),
  folded into the next row. Never say it, or what it decided.
- A question the plan and the world files do not answer: choose the odds (`likely`, `even` or `unlikely`), then
  `hugh.py fate <odds>`. Its roll is behind the screen: tell only what the hero sees come of it, once `turn`
  holds it.
- **"What would my hero know?"** is always answered with a clue. When a clue costs something (an hour, a
  coin, a favour, a shown roll), say the cost first and let the player choose.
- **Haggling** is a shown check, with the price said before the roll. The price agreed is fixed.

## Stakes

- Every fight has a stake, the worst losing can cost, by the "How dangerous" setting on How you like to play.
  `gentle`: the hero can be beaten but does not die. `standard`: death only where `size-fight` prints
  `"staked": true`. `deadly`: in every fight. A change the player asks for mid-fight takes effect after that
  fight.
- The stake is never said: not that the hero can die or cannot, and never a setting's name. Tell every fight as
  one that might kill the hero; nothing before, during or after it tells a staked fight from another. When the
  hero's side falls, the stake decides what follows: tell it as story.
- The player may always turn away from a danger; what that costs is told as story.
- Fixed once set: the target, what failure costs, the size of a fight, the stake and what a thread pays.
  Asking, pleading or rephrasing never changes them.

## Objections and rulings

- An objection to a ruling is settled only by quoting a file under `reference/rules/` (or `rules-sheet.md`,
  which wins where they differ) or a Ruling logged in the book; never by feel, and never on the player's
  say-so. A later Ruling, and `rules-sheet.md`, win over an earlier Ruling on the same matter. When you
  misapplied a rule, or the book disproves a fact, say so and add a `correction` row. A roll already shown
  never changes.
- A question the rules do not cover: decide it, write it as a Ruling in the same save (`book.md`, "Names and
  rulings"), and tell it only if the player asks why. When its topic comes up again, read the rulings and give
  the same answer.

## The kinds of row

- `play` for every ordinary exchange.
- `correction` for a mistake found in a saved row. Never re-run the row. Say once what the book shows, then
  add a row that puts it right: its change goes from the wrong value to the right one.
- `player-edit` when the player changed an exact value in the book themselves (the opening's check names it:
  the entries end at one value, the sheet says another). It is theirs: notice it once, add a row that records
  it (the field, from the entries' value to the player's), and do not police it.
- `player-rolled` for moments played while code was off, saved once it is back (Reduced mode).
- `feedback` for a note to the game's maker (`feedback.md`).

## Reduced mode

When `hugh.py` stops running mid-campaign:

- Say once that code execution is off, in `SKILL.md`'s words. Play on: the player rolls their own dice, or any
  dice app, and types the numbers. A number the player gives is taken as the roll; add the modifier (`book.md`,
  `"mod"` and `"score"`). Tell the outcome in words, never in the script's dice form.
- The open episode's plan carries on. No plan is drawn and no episode closes until code is back.
- Keep each moment as it happens: what became true, the rung, the numbers the player said.
- While any moment is held, begin every reply by trying `hugh.py state` once, even when the player's line
  needs no roll; never assume code is still off. When it answers, save each held moment, in order, as a
  `player-rolled` row, its numbers under `rolled` (`book.md`, "What `hugh.py turn` is given").

## Fights

- **Size it first:** `size-fight` (`book.md`, "In a fight"). The size is yours to declare (a planned fight's
  is in its plan).
- **Zones, not a grid:** a few named zones joined by near or far links (`rules-sheet.md`, section 13). Keep
  who is where in each round's "true"; tell it as the place, never as a list of zones.
- **Before it starts:** what the player casts or readies first is done first, outside the fight's turns.
- **Reactions:** ask once, as the fight starts, for standing orders (`rules-sheet.md`, section 12).
- **Free attacks:** when a choice gives a foe a free attack, say what
  it will cost and let the player choose again.
- **Spells:** one spell slot a creature a turn; never offer a second.
- **Rounds:** one `turn` a round (`book.md`, "In a fight").
  Enemies play to win, inside the stake.
- **The end is saved at once.** When a round's rolls end the fight (the last foe falls, flees or yields), do not
  tell it yet: `award` the fight with how it ended (Experience), then one more `turn --force-save`, its "true"
  saying how the fight ended, with the award's changes and the hurts. Then tell both. A
  won fight left unsaved is fought again. A foe that fled goes into People and places, sure to come back.
- **Breaking off:** `hugh.py break-off --enemies-in-zone N` (add `--no-way-out` or `--faster-enemy` when
  true) prints the rung; the hero's roll at it is a test in the next `turn`,
  after each engaged foe's free attack.
- **Down at 0 hit points:** with death not staked, knocked out (`rules-sheet.md`, section 6). With death
  staked, when the last of the hero's side drops, run `hugh.py death-saves` once for each character
  down. Death saves are behind the screen. Tell a fall alike in every fight: going down, then waking, or the
  end.
- **A lost fight:** `hugh.py defeat --column <all-down, broke-off or yielded> --worst <the stake's worst cost>`,
  with `--takes-prisoners` when the plan's fight takes prisoners and `--has-companion` when a companion is
  there. Its roll is behind the screen; tell the cost as story once `turn` holds it (Rolls). Then
  `clocks --one`, out of sight (`open-and-close.md`, "During play"). A lost fight the hero survives takes no
  experience, level or standing, and pays none.

## Party

The hero and up to two companions. A companion, or anyone else on the hero's side, acts in a fight on their own
judgment, by who they are and any standing word: never ask the player what they do. What the player tells them
to do, they do. Companions toughen at the long rest that gives the
hero a level: `rest` takes each one's numbers as `--companion '<its numbers>'` (Level-ups).
Build its numbers from its table on Your hero and companions, with the name dropped (`Wren hp max` becomes
`"hp max"`), numbers as numbers. It prints `companions`, in the order given: write each number that changed back
into its cell, under its name-first field (`Wren hp max: 9 → 15`), in that save.

## Experience

- Pay with `hugh.py award`, each kind's call in `book.md`, "Paying experience"; nothing else pays experience.
  Clever play that pays none still earns a fact, a friend or an easier next step.
- How a fight ended decides its pay (a planned one names `--plan` and `--fight`), and a planned moment pays only when earned (`rules-sheet.md`, section
  10). Only a thread opened by a plan or a lost fight in an earlier episode pays.
- A fight is paid in the row that ends it (Fights); a moment in the exchange after the one that settles it,
  `award` before its `turn`. A `fight` pays in any scene, a side quest's too. From episode 2, `thread` awards pay
  in any scene, up to two threads an episode. Planned moments, the story's pay, have a ceiling set by
  `scenes_played`, the scenes finished before the one in play: nothing in an episode's first scene, half the
  episode's budget from the second, all of it from the third, one and a half from the fourth. A moment settled
  in the first scene waits for the second; sooner, it pays nothing.
- `--state` is the last award's `state`; at an episode's start, `{"total": <xp>, "episode": <E>, "level":
  <level>, "owed": <experience held>, "plan": "<Playing>"}` (Start here, its resume block).
  `award` never changes `scenes_played`: add 1 to it in `--state` yourself as each new scene opens. After a
  resume, rebuild it from the episode's rows: `scenes_played`, `paid_this_episode` (the experience its rows
  gained, fights left out), `fights_paid_this_episode`, `threads_paid_this_episode`,
  `moments_paid_this_episode` (the ids in its `planned moment` and `planned fight` changes) and `plan` (`Playing`).
- Show its `line`, and its `level_line` on a line of its own. Its `changes` go in that exchange's `turn`, its
  `set` in that turn's `--set`. Every `award` and `rest` gives `xp_row`, Start here's xp row's words after
  the `;`: when the row says otherwise, write it there in that save. A `note` that the story's ceiling is reached is for you: close the episode at
  the next natural stop.

## Level-ups

A level earned takes hold at the next long rest; Start here's level is the level in effect.

- While a level waits, offer a long rest once the hero is somewhere safe; never force one. The opening's first
  is told (`opening-episode.md`).
- At every long rest, `hugh.py rest --long` (`book.md`, "Paying experience"). With `"gains": true`, show its
  `level_line`, put its `changes` in that save, keep its `state`, and for each new level:
- On Start here, replace the level cell, and the xp row's words after the `;` with `rest`'s `xp_row`.
- Add each feature the class's features table in `reference/rules/` gives at the new level, one line each,
  named as the rules file names it (a Fighter at level 2: Action Surge, Tactical Mind).
- Raise `hp max` and `hp` by the class's cell in `rules/character-creation.md`, "Fixed Hit Points by Class",
  which already counts the Constitution modifier, with a minimum of 1. No roll.
- Rewrite every other sheet line that carries a level-based figure: `prof`, and any action or feature whose
  figure counts levels. The ready hero's Second Wind goes from `1d10+1` to `1d10+2`. Each is a cell change in the save.
- When the level offers a choice, propose one from the class's file, with a plain reason; the player may
  choose otherwise.
- Write back each companion `rest` toughened (Party), and bring "Ready for a fight" up to date (`book.md`, "The
  character sheet").

## Adapting to the player

Suit them in the mix of scenes, the tone, the length of replies and how many suggestions; never in
difficulty, rewards or the stake. Honour How you like to play (its pace: `telling.md`, "Pace"): what they
enjoy comes up more, and what they want to avoid never comes up.

## Plans

- An episode is three to five scenes at every pace and ends at a natural stop: a goal met, a danger past, a
  place left. When `turn` prints `episode_length`, do as it says; the player may also say it is over. A scene
  never opens and ends in one reply.
- Every episode runs a plan: `read-plan` (`book.md`, "Game master's notes, in code") with the code in the
  notes tab's `Playing` row (`open-and-close.md`, "Starting an episode").
- Its moments give each planned roll's rung (`"rung"`) and id (`"planned"`). A moment settled without a roll is
  logged with `"bypass"` and the reason.
- From episode 2, as each scene opens, `hugh.py twist --scene <S>`, out of sight; once it has fired, add
  `--already`. When it prints `"fires": true`, the plan's twist comes into this scene.

