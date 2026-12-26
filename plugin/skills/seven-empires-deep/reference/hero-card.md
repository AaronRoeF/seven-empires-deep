# The hero card

Read when a player brings in a hero they already have, or says **hero card**. A hero card is one block of plain
text that the script prints and reads. It is for the player's eyes: show it in a code block, so it copies in one
tap on a phone.

## What a card holds

The first line is exactly `Seven Empires Deep hero card, form 1`. Then one line each, `Label: value`:

- `Name`, `People`, `Class` (one the open rules hold), `Subclass`, `Level`, `Experience`.
- `Scores`: all six, in full words: `Strength 16, Dexterity 14, Constitution 15, Intelligence 10, Wisdom 12,
  Charisma 8`.
- `Hit points`: now and the most, `52 of 64`.
- `Worn`, `Weapons`, `Carried`, `Spells`: each a list on its line, commas between. `Coin`: `120 gold, 35 silver`.
- `Where`: where the hero is now.

These labels stand alone, with their items under them, one a line, each starting `- `:

- `Magic`: `- <the thing>: <what it does, in one line>`.
- `Look`: two facts. `Known for`: up to three lines.
- `Holds`: what the rules have no place for (a town held, a ship, a yearly budget, a law): `- <name>: <one line>`.
- `Companions`: `- <name>: <one line>`.
- `Limits`: `- <tag>: <words>`, the tags of `book.md`, "Limits".
- `Rulings`: homemade rules and moves, one a line, as the player wrote them.

Never on a card: the player's real name, an email address, or anything from Game master's notes or behind the
screen. The script refuses a card that holds any of these and names what it found. Say plainly what it named,
and ask for the card without it.

## Bringing a hero in

At the start of a new game the player may say they have a hero already, and give it one of two ways:

- **A hero card** from another game of this version: run the command below on it, as pasted.
- **Anything else that describes the hero**: a sheet pasted in, a doc shared, a few lines typed. Fill a card
  from it yourself, in the lines above. Take every fact as given and invent none. Put a town, a ship or a law
  under `Holds`, and a homemade move or rule under `Rulings`, in the player's words. Leave out the attack,
  damage and armour numbers: the script works them out. Then run the command on the card you filled.

```
hugh.py hero-card --read <<'<fresh end word>'
<the card>
<fresh end word>
```

`<fresh end word>` is never used as written. For each call, make up an end word of ten letters and digits, never
one written in any file; check that no line of the pasted text is that word; keep it in single quotes, so nothing
in the block is read.

It prints `card`, the hero as they would arrive, `changes`, each thing it changed and why, and, when the card
lacks something a hero needs, `missing`.

Then show `card` in a code block, then `changes` as one short list, each line as printed, and ask: "Is this your
hero?" When there is `missing`, ask for it in that same question, in its plain words: "Is this your hero? I also
need all six ability scores." Ask nothing else about the hero: one question, not an interview. When the player
changes or adds something, put it into the card and run `--read` again; say any new change in a line, and go on.

On yes:

1. Run `hugh.py new-book --card` once, with the same card on standard input as above. It prints `changes`
   again: they are said already, so do not repeat them.
2. Make the book from its `call`, and the opening and its check: `book.md`, "Making the book", steps 2 and 4.
3. Your reply begins with the saved-here lines (`book.md`, "Making the book", step 3), then the hero in two
   plain lines: who the hero is, and what they are good at. Then open episode 1 (below).

A book made this way is like any other from its first save. Its rulings are under one topic, "Brought in with
the hero". Companions and what the hero holds are People and places rows; companions do not fight beside the
hero until the player makes them companions in play. The first situation in the resume block names what
the hero holds. A place the world does not hold is a People and places row, and the game opens there.

## Episode 1

A book begun this way has one `Episode` row in its notes' Plans table: episode 1, a plan drawn at the hero's
level. It never plays `opening-episode.md`. Start episode 1 by `open-and-close.md`, "Starting an episode",
with one difference: step 2 runs no `hugh-due`. The first scene is at the resume block's `place`, and it is
the first visit, played by `hugh.md`, "A visit", unannounced, as at any first scene. Its save sets `Count E`
to 1 and `Count V` to 1. After that the game runs as any other, with `hugh.py twist --scene <S>` as each
scene opens, as from episode 2 in any game (`game-master.md`, "Plans"); the roads open at episode 1's close.

## The card on the player's word

When the player says **hero card**, it is not a turn: no row and no save.

1. One `batch` of four reads, each tab whole: Start here, Your hero and companions, People and places and How
   you like to play. Each member is `{"verb": "read", "ref": {"object": "node", "id": "<the tab's node>"},
   "engine": "prose", "payload": {"kind": "view"}}`.
2. `hugh.py hero-card`, with that batch's reply pasted on standard input. When the sheet has no `look` or
   `known for` row, add `--about '{"look": ["<a fact>", "<a fact>"], "known": ["<a line>"]}'`: two facts of how
   the hero looks and up to three lines of what they are known for, from the book, never a secret.

Show its `card` in a code block. Say in one line that another player can paste it into their own game. Then ask
again the question you last asked.
