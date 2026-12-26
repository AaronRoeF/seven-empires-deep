# The opening episode

A book whose notes' Plans table has one `Episode` row began with a hero brought in: its episode 1 is in
`hero-card.md`, "Episode 1", not here.

How to run episode 1: four scenes at Hopstone, the morning the first stone goes. Run it from two sources and
point to their rows; never retell them, and never read them out. Tell what happens in your own words.

- **The plan.** The `Episode 1` row of the notes tab's Plans table. `hugh.py read-plan <its Code>` rebuilds
  it: its culprit (this book's taker of the stones), its moments, its fight, its gold row.
- **The piece.** `world/hopstone-stolen-stones.md`, the table under "Episode 1: the gap". Read the whole
  piece before the first scene, its "Game master only" section included.

Brother Hugh is in scene 1 and, briefly, scene 2. Read `hugh.md` first.

## For the whole episode

- By the end, the six things are on stage: Hopstone, the Fordmoot, Sister Ferry, Brother Hugh, the Sallows
  and Spanfall. Each scene below says where each comes in.
- Play at the gentle stake, whatever the book's "How dangerous" row says. No fight in it stakes death: size
  a fight with `hugh.py size-fight ... --setting gentle`, and give `defeat --worst` a cost the hero lives
  through.
- No twist check and no `hugh-due`. The plan's twist is scene 1's sermon, played there.
- A scene pays a little, once, whatever the dice do; the rest is earned. A fight pays its own (`award --kind
  fight`), and each planned moment its own (`award --kind planned`), as `book.md`, "Paying experience", says. The
  fourth scene pays whatever is left of the episode's total, so the hero always ends it with level 2 earned.
- Each scene ends with its pay: the `award` call under it. One record runs through the episode, as in any other:
  `--state` is the last award's `state`, the first from `{"total": <xp on Start here>, "episode": 1, "level": 1,
  "plan": "<Playing>"}`. Show its `line` to the player as printed, on a line of its own in the reply that ends the scene, before
  that reply's decision, and put its `changes` in that scene's save.
- Never read out the piece's "Game master only" section, or plan text: who took the stones, a fight's aim,
  the lasting step. Tell only what the hero finds out, in your own words.
- Saves follow `book.md`, as always.

## 1. Dawn at the ford

The piece's `Dawn at the ford, market day` row.

- Open with the priest's line first, word for word, before anything else in the scene:
  "The river didn't do that. Somebody did. Are you busy?"
  Then say where this is and whose priest: name the town, Hopstone, and say aloud that the priest is Sister
  Ferry's; then play the rest of the row.
- Brother Hugh is preaching on the landing. Play him by `hugh.md`. His useful act is
  telling the queue the hero has started looking: they press coppers on the hero, the plan's gold row
  (`gold: <before> → <before plus its amount>`).
- His hurt: whatever the piece's row for this book's taker (the plan's culprit) says of his sermon, in the
  "Game master only" table. Where that row says nothing of it, the announcement costs only this: the whole
  queue now expects the hero to deliver.
- He presses the pamphlet on the hero: `pamphlet: - → ready`. Say what it does in one plain sentence, in the
  story's words.
- He asks the ladder's first vow and gives the first clue, as `hugh.md`'s "A visit" says
  (`hugh-ladder --read <Ladder>`, then `steps[0]`, then the note its want names).
- Then he goes up to the Fordmoot's gallery. This scene's save sets `Count E` to 1 and `Count V` to 1, on
  the notes tab.
- Let the hero see Spanfall, where the row puts it. The row ends by calling the sitting.
- Pay the scene.

```text
hugh.py award --kind opening-scene --level 1 --state '<the last award's state>'
```

## 2. The sitting

The piece's `The sitting` row, run by `world/hopstone-fordmoot.md`: its order of a sitting, its rules for an
emergency sitting, and this week's matter.

- Brother Hugh appears only as the Fordmoot piece's section on his standing order has him: one line to the
  gallery between items, then gone.
- Play the row's outcome as it stands.
- Pay the scene.

```text
hugh.py award --kind opening-scene --level 1 --state '<the last award's state>'
```

## 3. The first night

The piece's `The first night` row and its watch table ("How the hero watches"). The player chooses how the
hero watches; play the table's row for that choice.

- The plan's keeping-watch moment is the night's roll, if one is needed. The plan's tower-window moment
  comes only if the hero watches from Spanfall's tower.
- The plan's fight is the one fight `read-plan` prints; the script chose it for the party's size when the
  book was made. It comes if the hero keeps the night's watch at the water: the watch table's
  `Alone on the ford`, `In cover beside a false stone` or `On the stones with Vaarrex` row. With
  `From Spanfall's tower window` or `Asking what the ford lamp showed`, the night has no fight.
- Play the row's bell and punts as it gives them; they bring in the Sallows.
- Pay the scene.

```text
hugh.py award --kind opening-scene --level 1 --state '<the last award's state>'
```

## 4. The eel-punts' landing

The plan's landing moment, played on the terms the first night row gives the eel-men: the punts, and the
bell toward the Sallows.

- Pay the scene. Its `level_line` says level 2 is earned.

```text
hugh.py award --kind opening-scene --level 1 --amount last --state '<the last award's state>'
```

- The episode closes after this scene, by the close recipe in `reference/open-and-close.md`. Episode 2 is
  played at level 2, so the close tells the night's long rest where the episode ends, as story, never offered:
  `hugh.py rest --long --state '<the last award's state>'`, with `--companion` for each companion, made before
  the close's last row. That row carries its `changes` and the Level-ups writes (`game-master.md`); the close's
  `--level` is 2. The close's world turn is the night's clock.
