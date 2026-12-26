# Status, settings, where and help

Read when the player says **status**, **settings**, **where** (or "Where can I go?"), **help** or **hero card**. None of them is
a turn: no `turn`, no row and no save, unless a setting changes. Give the reply as plain text, then ask again the
question you last asked (after `settings`, ask only what they would like to change: its pace numbers are the
reply's one numbered list).
None of them mentions Brother Hugh.

## status

`hugh.py status`, with `--conditions '["poisoned"]'` when the hero has any, and `--sheet '<json>'` for any value
this chat's record may not hold (its keys are the sheet's names, `"hp"`, `"temp hp"`, `"level 1 slots"`,
`"xp"`, with `"name"` for the hero). Show its `lines`, each whole on its own line, and nothing more: no foe, stake, clock or
anything behind the screen.

## settings

Show each setting's present value, from the choices table on How you like to play as read, and how to change
it, in these words:

```
Here is how your game plays now. Say what you would like to change, in your own words.

- Tone: <the Tone row, or "not set yet">. Any words you like: hopeful, grim, light.
- Pace: <the Pace row>. Pick a number:
  1. Brisk: scenes move quickly, with fewer stops.
  2. Steady: the usual mix of action and talk.
  3. Slow: more back-and-forth inside each scene; replies stay short.
- What to keep out: <the Things you don't want in your game row, or "nothing yet">.
- What you enjoy most: <the What you enjoy row, or "not set yet">.
```

- **How dangerous** goes in only when its row reads exactly `How dangerous` and a Tone or Pace row stands above
  the Rulings row: the player chose it at the start. Then add `- How dangerous: <the row>. Gentle, standard or
  deadly.` A ready-hero book's never shows it, nor does a row that reads `How dangerous (set by the game)`. A
  row the template does not name is never shown.
- **Pace** has three values: `brisk`, `steady` and `slow`. A book that holds other words for it is read as the
  nearest of the three (fast or quick as brisk, normal as steady, relaxed or unhurried as slow) and shown that
  way; its cell is left as written until the player changes the pace.
- **A change** is written in the next save, on How you like to play: replace the old value in its row's second
  cell (`book.md`, "Saving: one batch, three parts", step 2's way). A setting with no row gets one, inserted at
  the end of the choices table (`book.md`, "Names and rulings"). When a book with How dangerous and no Tone or Pace
  row gains one, the same member replaces that label with `How dangerous (set by the game)`.

## where

`hugh.py where` (with `--at <place>` when no turn in this chat has said `"at"`). Show its `lines`, each whole on
its own line: where the hero is, the places one road away and a few farther, each with its tag and days on foot.
Nothing hidden is in them. With `--to <place>`, its `lines` are each way there, with its roads and days: when there
is more than one, offer them as a choice before the journey, and give the one picked to `journey` as `--way` (its
`ways` entry's `way`; none for the first).

## hero card

Read `hero-card.md`, "The card on the player's word".

## help

Say, in these words:

```
You can say:
- Anything you want your hero to do, in your own words.
- **settings**: change the tone, the pace, what to keep out and what you enjoy.
- **status**: how your hero stands.
- **feedback:** and a note, for the game's maker. "Send my notes" sends them.
- "What would my hero know?" about anything in front of you.
- Ask for a long rest when your hero is somewhere safe.
- **where**: where your hero is, and where the roads go from here.
- **hero card**: a card of your hero to paste into another player's game.
```
