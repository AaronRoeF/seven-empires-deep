# Seven Empires Deep

Another player sent me these two texts.

> "Im arranging armys of thousands, funding schools of magic, murdering my political dissidents, have a unkown 11k year old being in my head, whilst ur making t shirts with bagel money."

> "Ur playing a different game."

They've built an evil empire, conquering about a dozen towns and fielding an army, while I'm promoting a movement to free indentured magical creatures with t-shirts and bagels and building a bakery chain to feed the hungry children.

That's the interesting part. You have a well-developed game world with 12,000 years of history, prebuilt lore and gods, but how you play is up to you.

Seven Empires Deep is a solo fantasy role-playing game. It installs as a plugin in Claude, and Claude is the game master. You type what your hero does, and Claude tells the story.

![Map](img/seven-empires-map.jpg)
*Another player's map: eight cities around a dead capital, green where their hero has been.*

My hero is Hardrek, a dwarf cleric. Here's a fight from episode 4 of my game. A green hag has the clapper from a cloister's waking bell, and nobody inside will wake. Hardrek rings the bell with Mercy, his warhammer, until she comes. She knocks him out in the second round, and his companion Ruzgho, an orc, brings him back. By round five Ruzgho is the one in trouble. A script rolls the dice and saves every roll. These are from the game's record:

> Ruzgho's mace: d20 (1) + 4 = 5 [failed]

> Ruzgho, on one knee, swings wild and nearly drops his mace (natural 1, miss).

The hag claws him across the throat. He drops to 0 and falls on his back, dying. Hardrek's turn.

> Hardrek swings Mercy at the hag: d20 (16) + 4 = 20 [passed]

> The warhammer caves in the side of the Green Hag's skull and she falls dead at the foot of the bell tower. Her body sags into a heap of wet weed, grey skin and black water.

> Ruzgho's death save: d20 (14) = 14 [passed]

Ruzgho lived.

## Why

I checked out three different solo-play RPGs on iOS. One was good. Two were not. All were very expensive. So I built this. And it's pretty amazing.

The three iOS games were restrictive and basically charged per turn. The game world didn't feel very developed as part of an expansive land, and it felt more reactive. Some of them made things up.

Cut out the middleman and run this one in your own Claude Pro account. The game is free, and you pay for Claude. Pro is $20 a month, or $17 a month billed yearly. There are usage limits, but it seems like you can play all day, I think.

## The world

The country is called the Wheel: eight free cities on the rim, and roads to a dead capital at the hub. You can walk to the capital any day, and walking back is the hard part. The last of the seven empires fell three centuries ago, and its roads and debts are still there. Troubles grow while you're busy somewhere else. You start at a river ford with a sword and a few coins. Your hero picks up companions along the way. Everyone has a party or dies alone.

![Tinnick](img/seven-empires-tinnick.jpg)
*Tinnick, the gnome city of locks. Another player asked Claude to draw the cities their hero explored.*

The game's page has a warning:

> **Warning: this game is addictive.** "One more scene" is a lie you will tell yourself. Plan your evening accordingly.

![Bregdur](img/seven-empires-bregdur.jpg)
*Bregdur, the dwarf city called the Stair.*

## How

The plugin is text and scripts, and you can read all of it on GitHub. The game uses the open fifth-edition rules, trimmed for one player.

It saves your campaign to a document in your own Claude account every turn. When a session ends, it gives you a link to your saved game. To come back, open a new chat, paste the link and say "continue."

## Install

Install takes one to two minutes. You do it once, in a browser, and then the game plays anywhere you have Claude.

A work or team account may not show Upload plugin, so use a personal one. Claude needs two settings on: running code, and making and editing docs. If one is off, the game tells you which.

1. **Download the newest zip** from the [releases page](https://github.com/AaronRoeF/seven-empires-deep/releases/latest). Take the file whose name starts with `seven-empires-deep` and skip the two called Source code. Do not unzip it.
2. **Open your Claude plugins page:** [claude.ai/customize/plugins/yours](https://claude.ai/customize/plugins/yours).
3. **Choose Add, then Upload plugin,** and pick the zip.
4. **Open a new chat.** Choose the Opus model and set effort to medium, which works fine. It would probably work well on low, but I haven't test played that.
5. **Type this:** `Let's play Seven Empires Deep.`

You'll know it worked when the game offers you three ways to start.

## Upgrade

To upgrade, just re-upload the newest zip the same way. If two copies show afterward, delete the older one. Your saved game carries over.

## Feedback

You can find the game at [GitHub](https://github.com/AaronRoeF/seven-empires-deep). Send feedback there too, and pull requests if you want to contribute to the game.
