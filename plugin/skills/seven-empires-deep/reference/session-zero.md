# Session zero

The player's first message, and making a new game. Whatever the first message says, it opens the game:
answer it as the start of play, never with a question about tools or settings.

## The first message

- **One book link** in this chat, said earlier or pasted now: resume that book (`open-and-close.md`,
  "Opening a sitting"). Its id: `book.md`, "Which id is the doc's" and "Finding the book".
- **Two or more links:** ask which one, naming each by its title. The opening's first read of each gives its
  title (`value.name`).
- **A note for the game's maker** in it (`feedback.md`): open the game as below, then save the note once the
  book is open.
- **A book link with a hero card or a word back:** resume that book, then `crossing.md`. A card with no link is
  **Bring your hero**.
- **A hero from elsewhere** in it (a hero card, a sheet, a description): **Bring your hero**, below.
- **No link:** offer exactly three starts, in plain words, after at most one line of welcome:

  > Have a saved game? Paste its link. Otherwise:
  > **Start now**: you are playing in a minute, with a ready hero you can rebuild later.
  > **Build your hero**: about ten minutes of choices, with suggestions as you go.
  > **Bring your hero**: paste a hero card, or a sheet from another game, and play them here.
  > Which would you like?

Ask nothing about the hero.

A new game needs `hugh.py`. If it cannot run, say once, plainly, that code execution must be switched on in
the app's settings, and start nothing until it is.

## Start now

1. `hugh.py new-book --ready`, once. The ready hero plays alone, at stakes `standard`.
2. Make the book: `book.md`, "Making the book", step 2.
3. Make the opening (`book.md`, "Opening"), and its check, so you hold the ids the saves need.
4. Your reply begins with the saved-here lines (`book.md`, "Making the book", step 3). Then introduce the hero
   in two plain lines: who the hero is, and what they are good at. Then open episode 1 (`opening-episode.md`).

## Build your hero

One choice per reply. Each comes with a suggestion and its plain reason; "you pick" takes the suggestion.
Everything comes from `rules/character-creation.md` and the files it points to; never from memory.

1. **Species**, from `rules/species.md`.
2. **Class**, from its `rules/class-*.md` file.
3. **Background**, from `rules/backgrounds-feats.md`.
4. **Ability scores**, by the 27-point buy. Suggest a spread that suits the class, then show the six scores
   with the background's increases added.
5. **Gear**: the class's and the background's starting gear, or the gold instead.
6. **A name.**
7. **Limits**: propose up to three things this hero will not do, fitting the background and alignment,
   each with a tag from `book.md`, "Limits". The player may take, change or refuse each one.

Then work out the sheet from those files: `hp` and `hp max`, `ac`, `prof`, `speed`, each action with its
to-hit and damage, and each feature in one line. Make its `quick` rows (`book.md`, "The character sheet"). Show it once, in a few plain lines, and ask if it is right.

**Companions**, up to two, offered once and never pressed. Each is built from a stat block with a challenge
rating of a half or lower (`rules-sheet.md`, section 11), with a name, a want and a bond. Its `weight` is 1
if its `hp` is at least two-thirds of the hero's, otherwise 0.5.

**The settings**, one reply each, each with a suggestion:

| Setting | Key | Values |
| --- | --- | --- |
| How dangerous (explain the three in plain words first) | `stakes` | `gentle`, `standard` (suggested), `deadly` |
| Tone | `tone` | the player's words, such as hopeful or grim |
| Pace | `pace` | `brisk`, `steady` (suggested) or `slow` |
| What to keep out of the game | `avoid` | the player's words, or nothing |
| What they enjoy most | `enjoys` | the player's words: talk, fights, exploring, puzzles |

Then `hugh.py new-book`, written in full in `book.md`, "Making the book", step 1. The hero object holds `name`, `level` 1, `xp` 0, the sheet's fields, named as the ready hero's
are, and `limits`, the ones the player kept (`book.md`, "Limits"). Each companion object holds `name`, `hp`, `hp max`, `ac` and `weight`, and the numbers a level-up needs
later: `hit_die`, `con_mod`, `attacks` and `prof`. Leave out `--companions` for a hero alone.

Then steps 2 to 4 of Start now, with the hero the player built.

## Bring your hero

`hero-card.md`, "Bringing a hero in", then its "Episode 1".

## Settings later

The player can change any setting in the table above by saying so in the chat; any other row an older book
holds is left alone (`book.md`, "A book made by an older version"). Mention each other setting in the table
once, when it first matters; How dangerous is explained only where it is chosen, never in play. Write the change in How you like to play, in the next save, as a cell change
(`player-words.md`, "settings").
