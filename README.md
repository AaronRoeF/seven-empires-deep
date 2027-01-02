> ⚠️ **Warning: this game is addictive.** "One more scene" is a lie you will tell yourself.
> Plan your evening accordingly.

# Seven Empires Deep

A solo fantasy role-playing game. It installs as a plugin in Claude, and Claude is the game master.

Another player sent me these two texts.

> "Im arranging armys of thousands, funding schools of magic, murdering my political dissidents,
> have a unkown 11k year old being in my head, whilst ur making t shirts with bagel money."

> "Ur playing a different game."

They've built an evil empire, conquering about a dozen towns and fielding an army, while I'm
promoting a movement to free indentured magical creatures with t-shirts and bagels and building a
bakery chain to feed the hungry children.

That's the interesting part. You have a well-developed game world with 12,000 years of history,
prebuilt lore and gods, but how you play is up to you.

<img src="docs/img/seven-empires-map.jpg" alt="One player's map of the Wheel and the coast" width="560">

*That player's map, with green where their hero has been. They took two cities and renamed them:
Old Tavers is now New Liberty, and Maroveth is now Freeventh.*

You type what your hero does, and the game master tells the story.

[Install](#install) takes one to two minutes and no coding: download one zip, upload it to Claude
and open a chat. To [upgrade](#upgrade), upload the newest zip the same way. Your saved game carries
over.

The full write-up is [on my blog](https://aaronfulkerson.com/2027/01/01/seven-empires-deep/), with
a [copy here](docs/seven-teasers.md).

## A fight from my game

My hero is Hardrek, a dwarf cleric. Here's a fight from episode 4 of my game. A green hag has the
clapper from a cloister's waking bell, and nobody inside will wake. Hardrek rings the bell with
Mercy, his warhammer, until she comes. She knocks him out in the second round, and his companion
Ruzgho, an orc, brings him back. By round five Ruzgho is the one in trouble. These are from the
game's record:

> Ruzgho's mace: d20 (1) + 4 = 5 [failed]

> Ruzgho, on one knee, swings wild and nearly drops his mace (natural 1, miss).

The hag claws him across the throat. He drops to 0 and falls on his back, dying. Hardrek's turn.

> Hardrek swings Mercy at the hag: d20 (16) + 4 = 20 [passed]

> The warhammer caves in the side of the Green Hag's skull and she falls dead at the foot of the
> bell tower. Her body sags into a heap of wet weed, grey skin and black water.

> Ruzgho's death save: d20 (14) = 14 [passed]

Ruzgho lived.

## Why

I checked out three different solo-play RPGs on iOS. One was good. Two were not. All were very
expensive. So I built this. And it's pretty amazing.

The three iOS games were restrictive and basically charged per turn. The game world didn't feel
very developed as part of an expansive land, and it felt more reactive. Some of them made things up.

## The world

The country is called the Wheel: eight free cities on the rim, and roads to a dead capital at the
hub. You can walk to the capital any day, and walking back is the hard part.

The last of the seven empires fell three centuries ago, and its roads and debts are still there.
The gods are real and act only where invited, so they recruit. The world is original and runs
about 80,000 words.

You start at a river ford with a sword and a few coins. Your hero picks up companions along the
way. Everyone has a party or dies alone.

<img src="docs/img/seven-empires-tinnick.jpg" alt="Plan of Tinnick" width="270"> <img src="docs/img/seven-empires-bregdur.jpg" alt="Plan of Bregdur" width="270">

*Tinnick, the gnome city of locks, and Bregdur, the dwarf city called the Stair.*

## How it plays

- The game uses the open fifth-edition rules (System Reference Document 5.2.1), trimmed for one
  player.
- A script rolls the dice and saves every roll.
- You see your hero's rolls. The game master's rolls stay hidden, as at a real table.
- Your campaign is saved as you play, to a document in your own Claude account. One page, the game
  master's notes, is written in a cipher so a peek doesn't spoil the story.
- Troubles grow while you're busy somewhere else.

## What it costs

The game is free. It needs a paid Claude plan on a personal account. I play on Opus, one of
Claude's models. Claude Pro is the lowest plan that has it: $20 a month, or $17 a month billed
yearly. There are usage limits, but it seems like you can play all day, I think.

## What you're installing

This is a personal project my son and I have been building, with Claude Code. The plugin is text
and scripts, and you can read all of it in [`plugin/`](plugin/). The plugin sends nothing to anyone
unless you choose to email me your feedback.

## Install

Install takes one to two minutes and no coding. You do it once, in a browser, and after that the
game plays anywhere you have Claude.

1. **Download**
   [seven-empires-deep-0.7.0.zip](https://github.com/AaronRoeF/seven-empires-deep/releases/download/v0.7.0/seven-empires-deep-0.7.0.zip)
   and leave it zipped.
2. **Open your Claude plugins page:**
   [claude.ai/customize/plugins/yours](https://claude.ai/customize/plugins/yours).
3. **Choose Add, then Upload plugin,** and pick the zip.
4. **Open a new chat.** Choose the Opus model and set effort to medium, which works fine. It would
   probably work well on low, but I haven't test played that.
5. **Type:** `Let's play Seven Empires Deep.`

It worked if the game offers you three ways to start.

If it doesn't work:

- **No Upload plugin on the menu.** You are probably on a work or team account. Use a personal one.
- **The game says it cannot roll dice or save.** It names the setting to switch on: running code
  for the dice, or making and editing docs for your saved game.

## Come back another day

The game gives you a link to your saved game when it first saves, and again each time you stop. To
come back, open a new chat, paste that link and say "continue". If you lose the link, your saved
game is under Artifacts in the Claude app.

## Upgrade

To upgrade, upload the newest zip the same way you installed. Your saved game carries over.

1. **Download the newest zip** from
   [Releases](https://github.com/AaronRoeF/seven-empires-deep/releases/latest). Take the file whose
   name starts with `seven-empires-deep` and skip the two called Source code.
2. **Upload it** on your Claude plugins page, as in Install. If two copies show afterward, delete
   the older one.
3. **Open a new chat,** paste your saved game's link and say "continue".

What changed in each version is in [`CHANGELOG.md`](CHANGELOG.md).

## Feedback

1. **In the game.** Type `feedback:` and your note. When an episode ends, the game gives you a link
   that opens an email to me with your notes already written.
2. **Here.** Open an [issue](https://github.com/AaronRoeF/seven-empires-deep/issues).
3. **Pull requests are welcome** if you want to contribute. By opening one you agree that I may use
   and ship your change as part of the game.

## License

Copyright © 2026 Aaron Fulkerson. All rights reserved. You may download the game and play it
for your own enjoyment. Ask before you copy, share, sell or change it.

The rules text comes from the System Reference Document 5.2.1 and stays under its own license,
CC BY 4.0. The credit is in [`plugin/ATTRIBUTION.md`](plugin/ATTRIBUTION.md).
