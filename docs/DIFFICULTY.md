# How hard it is

Asked for on 1 January 2027, after 0.4.2: *"the game is still too easy ... we aim to 5% player winrate ... And this should be the
norm ... player scales too fast, enemies die too fast, player has too many options to evade combat if he is too weak ... what is fun
for the player is overcoming the obstacle, this game should not be a ride in a fun park ... If you manage to win all 3 acts it
should be treated as an accomplishment."*

It was the third time. The two rounds before (0.4.0, 0.4.1) turned numbers a little. This one changes what the game lets you
get away with, and the numbers on top.

## What we want

- **The normal setting is the hard one.** Out of twenty runs of people who know what they are doing, **one gets all the way**: through
  every act there is. As long as there are two of them, an act is survived about one time in four or five. When the third one comes,
  the first two give a little, so that it stays one in twenty.
- There is a softer setting for people who want to see the sights, and a worse one for people who have won.
- Hard, never unfair: everything that kills says so beforehand, and the screen says what it was. What gets dearer is ignoring it.
- Losing costs something, winning is worth something, and both are written down.

## What others do, and what we take from it

- **Dark Souls, Elden Ring** (Miyazaki): difficulty is there for the sense of accomplishment; not "simply cranking up the
  difficulty", but fair: whoever dies has to understand why, and take something into the next try.
  [Game Informer 2024](https://gameinformer.com/interview/2024/06/24/from-softwares-hidetaka-miyazaki-discusses-his-approach-to-difficulty),
  [GamesRadar](https://www.gamesradar.com/games/action-rpg/fromsoftware-head-hidetaka-miyazaki-says-games-like-elden-ring-and-dark-souls-arent-about-simply-cranking-up-the-difficulty-its-doing-so-fairly),
  [Game Informer 2009](https://gameinformer.com/games/demons_souls/b/ps3/archive/2009/11/05/feature-demon-s-souls-director-discusses-difficulty-sequels-and-more.aspx)
- **DOOM** makes going in the better choice than running: what heals you and loads your guns comes out of enemies.
  [Game Developer](https://gamedeveloper.com/design/how-doom-encourages-aggression). **Bloodborne** gives lost health back only to
  whoever hits back at once: [Rally](https://bloodborne.wiki.fextralife.com/Rally). So: *the battery is charged by fighting.*
- **Risk of Rain 2** makes time the enemy: [wiki](https://riskofrain2.wiki.gg/wiki/Difficulty). Ours was the other way round:
  the clock *saved* you. Now it does not.
- How often others are won: FTL was made for about one in ten ([secondhand](https://www.wikiwand.com/en/articles/Subset_Games)),
  Slay the Spire about 9 % on the first level and 3 % on the last ([report](https://gamegeeker.com/fr/news/slay-the-spire-2-may-neows-news-update?market=FR)).
  5 % is at home there.

## The three settings

The host picks one in the lobby, everybody sees it, and it stays for the evening. In `game/run/difficulty.gd`, every number that
differs is in that one file.

| | STABILISERS | **DEAD BATTERIES** | NO REFUNDS |
|---|---|---|---|
| In a word | Easy | **Hard. This is the normal one** | Worse |
| Meant to be won | mostly | **one run in twenty** | hardly ever |
| Winning | counts as practice | **a trophy in brass, a golden battery beside the name** | a trophy in blackened steel, a black and red battery |
| Spare batteries for an act: alone / with somebody | 2 / 1 | **1 / none** | none / none |
| Health and damage of enemies | 52 %, 55 % | **100 %** | 125 %, 125 % |
| How many, how quick | 85 %, 88 % | **100 %** | 112 %, 108 % |
| Bosses: health, pause between two things they do | 70 %, 140 % | **100 %** | 115 %, 80 % |
| Money, medkits, price of a repair | 125 %, 200 %, 60 % | **100 %** | 90 %, 60 %, 125 % |
| Medkits during a boss fight | come back | **what is on the table is all there is** | the same |
| How much of a turn they count on when they aim | nothing | **85 %** | all of it |
| Jump-starting: seconds, health afterwards | 3 s, 50 % | **4 s, 35 %** | 5 s, 25 % |
| How much longer it takes with every further dent | not at all | **a quarter** | a third |
| What going down takes off the most a car can have | nothing | **10 %** | 15 % |
| Seconds without hurting anybody before the battery goes | 16 | **9** | 7 |

HOUSE RULES (health and damage in percent) stay on top of that, for finding out what plays best. An evening with house rules does
not go into the book.

## What changed in the rules

1. **The clock does not save you.** When the time of a wave is up nobody new comes, and the shop stays shut until the last one is
   dead. What is left comes at you, faster, and hits harder the longer it takes. Nobody has to go looking: whoever is far away
   runs to you (nobody is ever moved to another place, see [below](#nobody-jumps-any-more)), and the last ones are marked. No batteries or medkits come back until it is over.
2. **The battery is charged by fighting, and goes flat by running.** Kills charge it, more than before. By itself it hardly does.
   Whoever has not hurt anybody for a while, with enough of them about, hears about it, then loses the battery, until they hit
   something: no nitro in the middle of a crowd. **It costs the battery and nothing else**; up to
   0.4.3 it went on to eat the car, which punished people for the very moments they were in trouble. That goes for roofs too. Near the end of a wave, when there are only a
   few left, it does not count, and with a boss about it takes twice as long.
   **Under the ground there is no signal.** Nobody can get at a car deep in the storm drain or the quarantine tunnel, so after five
   seconds down there shooting out of it does not count either. Driving through is as good as ever.
3. **They catch up.** Everybody is quicker: a Shambler walks at 6.4 m/s instead of 5.4, Sprinters run at 18, Coyotes at 21, Rustlers
   drive at 34, and a car without nitro does 32. Gunmen aim at where you are going to be, and **driving in circles is no cover any
   more**: whoever aims counts on the turn a car is in (`Car.soon`). Before, a circle was enough to be missed by everybody on the
   table by eight metres. Now it is less than two, and what helps is doing something else than a moment ago.
4. **Going down leaves a dent.** The car comes back with less health than it had, and the most it can have is less as well, until
   somebody pays to have it beaten out in the shop. It is drawn on the bar. And a dented car is harder to get going: the first
   jump-start takes four seconds, the second five, the third six (`Car.jump_secs`). Measured, a table of four or more picked itself
   up for ever. Now it can be worn down.
5. **Help is scarcer.** Somebody alone has one spare battery for an act; from two people on they have each other and nothing else.
   Jump-starting takes longer and gives back less. Medkits are rarer, and no longer likelier the worse off you are. **While a boss
   is awake none of them comes back**: there are five on every map, the screen counts them down for everybody, and after that only
   pieces shot off the boss have some.
6. **You grow slower.** They take nearly twice as much as before, so there is less money in a wave, and what it buys gets dearer
   quicker. And there is less for nothing: every big one used to leave a crate for everybody seven times out of ten, which came to
   six to eight things an act on top of the nine or ten anybody bought. Now it is half of that. What the things do is the same.
7. **Bosses do not stop.** They rest about a third less between two things they do, and a fight is meant to last three to four
   minutes. Measured on 0.4.2 it was one to two, and hardly anybody went down. Big Earl on his hands and knees could be shot to
   pieces from thirty metres away. Now every time he hits the ground, what flies up comes down on whoever keeps their distance.
   The Landlord's guns go on shooting while he does other things, a red line on the ground says where, and the bolts go off where
   they land; before, they hit nobody, and two thirds of what he cost came from people driving into him. Everything else he does is
   about a third harder than it was, he waits less, and more of the small ones come along. Among several people there is always one
   to pick up the others, so his and Earl's blows are harder the more of them there are (`Boss.together`).
8. **A boss loses his patience.** A table that does little damage and is good at picking itself up had him for twelve minutes, and
   nobody has fun with that. After four minutes he has had enough: from then on he hits harder and takes more, by three fifths for
   every further minute (`Boss.fed_up`). It is announced, and his name goes red. So it comes to an end, one way or the other.
9. **No single blow kills a car that is whole.** The worst there is takes 70 % of what it can have. So whoever goes down has made
   more than one mistake, and the screen names the last one.

## What winning is worth

- The book counts runs and wins per setting, and how far the best one got. The lobby shows it next to the setting, and the page at the
  end shows how far this one got, and where the best one is.
- Whoever gets through on DEAD BATTERIES gets a trophy on the rim of Dale's table, with their name, their car and the date. It is in
  the picture every time the game starts. And they wear a mark beside their name at every table from then on.
- Every evening leaves one line in `history.jsonl` next to the log: version, setting, how many people, how far, how long, what
  killed them. It stays on the computer. It is there so that the next numbers come from real evenings and not from ours.

## How it is measured, and what that is worth

Nobody has played this enough to know how often people win. So we let the computer play: bots that drive like people
(`game/car/bot_driver.gd`), with `--rules=foe_dmg:50,dmg:150,wall:50` because people aim better, get out of the way more often and
run into fewer walls. Those stand-ins lost one car in about forty waves on 0.4.2 and never a run, which is what people said about it.

- **Every wave is played in every run** (`--endless`): there is always another spare, and how often everybody was down at once is
  counted for every wave and every boss. That says where a run ends and not only that it does, and eight runs say more than thirty did
  before. From these chances follows how many runs would have got through, with the spares there really are.
- It plays one act at a time. Act two starts with what the money of act one buys, and with the crates one finds on the way: without
  them the cars were a third weaker than they really are by then, and the bosses were made for cars like that.
- **What is measured is what a wave costs, not how often it was lost.** Two or three runs say little about how often everybody goes
  down. But over the 600 waves and 120 boss fights played so far one thing holds for every table, whatever its size: what counts is
  how much of a car everybody loses. A wave that costs less than 0.7 of what a car can take has never finished anybody. One that
  costs 1.0 to 1.3 finishes one table in four, 1.6 to 2.0 more than every second one. For a boss, where there is more time to pick
  each other up, it is 2.0 to 2.5 for one in three and more than that for nearly all. So the curves are set by that: about 0.4,
  0.8, 1.1 and 1.35 for the four waves of an act, 2.3 for its boss. Somebody alone with a spare battery gets more of it.
- `read.py causes` says what took the health in each wave, and what the last blows were before everybody was down. When one thing takes a
  third of it, that thing is looked at first, not the curve.
- Before the long one there are fights with only the boss, with the money and the crates people have by then. They take a tenth of
  the time.

That makes the order of things right (harder than before, by how much, for one person and for eight, where it is too steep), not the
last digit. **The one in twenty is what it is made for, not what has been counted with people.** The history of real evenings will tell.

### What came out

The last series of whole acts before 0.4.3, two runs for most tables. How much of a car everybody lost, and the time until the last
one was dead. A dash is a run that was cut off before it got there.

| People | wave 1 | 2 | 3 | 4 | Big Earl |
|---|---|---|---|---|---|
| 1 | 0.3 (1:24) | 1.1 (1:34) | 0.7 (1:56) | 1.5 (2:12) | 3.9 (5:02) |
| 2 | 0.2 (1:18) | 0.7 (1:39) | 1.0 (1:51) | 1.5 (2:18) | 3.1 (3:58) |
| 3 | 0.5 (1:28) | 0.7 (1:48) | 1.0 (2:04) | 1.0 (2:34) | 1.8 (3:31) |
| 4 | – | 0.7 (1:51) | 0.8 (2:01) | 1.2 (2:22) | 2.6 (2:43) |
| 6 | 0.5 (1:38) | 0.8 (1:43) | 1.1 (2:18) | 1.1 (2:25) | – |
| 8 | 0.4 (1:27) | 0.7 (1:49) | 1.1 (2:11) | 1.4 (2:23) | – |

| People | wave 5 | 6 | 7 | 8 | The Landlord |
|---|---|---|---|---|---|
| 1 | 0.7 (1:33) | 1.1 (2:01) | 1.2 (2:11) | 1.2 (2:35) | 2.9 (4:37) |
| 2 | 0.4 (1:36) | 1.2 (1:49) | 1.8 (2:21) | 1.5 (2:37) | 1.6 (3:21) |
| 3 | 0.8 (1:41) | 1.6 (1:58) | 1.8 (2:12) | 2.1 (2:51) | 3.4 (4:54) |
| 4 | 0.5 (1:34) | 1.1 (1:52) | 0.9 (2:01) | 1.1 (2:41) | – |
| 6 | 0.6 (1:39) | 0.9 (1:51) | 1.0 (2:12) | – | – |
| 8 | 0.6 (1:36) | 1.1 (1:53) | 1.8 (2:32) | – | – |

So the waves are where they should be, and a table that gets through act one without losing everybody once is the exception. Big Earl
was too much for one and two people: it was five times everybody down for somebody alone. **After this he was turned down for them**
(an eighth less health, blows 7 and 15 % weaker), which by the rule above brings him to 2.8 and 2.4, and the first wave of act two was
turned up by a tenth. Those last corrections were worked out from this table and not played again as a whole.

### Act two in 0.4.4

People who played 0.4.3 found act two easier than act one, and the table above does not show it. The reason is how the computer
drives: it stops, turns and stands about, and act two's enemies were good at hitting exactly that. So they were measured against a car
that never stops (`tools/dev/threat.gd`, four seeds): three of seven kinds did next to nothing to it. With the new behaviour (acid
across the way, a saucer light that keeps up, greys in front of whoever drives off, skitterers that jump ahead, a faster ray, half of
all packs in front of the car) **they cost it 5.7 cars a minute instead of 3.0**.

On top of that came a fifth more health and up to a tenth more of them, and blows up to a fifth harder. What a wave costs the computer now
(one to three runs each, so the last digit means nothing):

| People | wave 5 | 6 | 7 | 8 | The Landlord | |
|---|---|---|---|---|---|---|
| 2 | 1.0 | 1.2 | 1.4 | 1.6 | 0.9 | as released |
| 2 | 1.3 | 0.8 | 1.4 | 1.2 | 0.8 | as released |
| 3 | 0.9 | 1.1 | 2.3 | 2.3 | 1.4 | `BITE_ON` 0.86 |
| 4 | 1.6 | 2.1 | 2.2 | 2.1 | 4.0 | `BITE_ON` 0.92 |
| 4 | 1.1 | 1.6 | 2.0 | 2.4 | 1.9 | `BITE_ON` 0.70 |

Released with 0.82 for three and 0.76 for four, **between two measurements and not played again**. That is more than the curve asks for,
on purpose: the computer bunches up when there are four of it, and people who drive well paid less than half of what it did in this act.
With three people single blows are about as hard as in 0.4.3, with four and more up to a tenth weaker, and more of them find somebody. The Landlord of 0.4.3 is still too weak for
two people. He gets a new fight in 0.4.5 ([LANDLORD.md](LANDLORD.md)) and is not worth more numbers until then.

STABILISERS and NO REFUNDS have only been played for the first waves of both acts, with the corrected numbers, for one, two and four
people: a wave costs a little more than half as much on the one (0.1 to 0.5 instead of 0.2 to 1.1) and one and a half times to twice as
much on the other (0.5 to 0.7 for the first one, 1.7 for the fifth). By the rule above nobody who can drive is finished on STABILISERS,
and hardly anybody gets through on NO REFUNDS. Whole acts on them are still to be played.

```
S=$(tools/dev/snap.sh a)                                        # a copy nobody edits while it runs
tools/balance/series.sh a monday 9 "0:1:1 0:4:1 1:1:1 ..."      # act:people:seed; [--level=easy|worse]
python tools/balance/read.py costs monday                       # what every wave cost, and how many get through an act
python tools/balance/read.py causes monday 4 [wave]             # what did it
tools/balance/bosses.sh a 9 "0:4:1 1:4:1 ..."; python tools/balance/read.py bosses a
```

### The Landlord of 0.4.5

His health by the number of people (`by_heads()`) went down, because the first fights took four to six minutes, and what he does to two and more went up (`together()`, 2.7 to 4.2 for two). In single fights of the computer he now costs 3.9 whole cars alone, 4.5 for two and 1.6 to 2.6 for four, in just under three to just over five minutes. For eight he had become too weak with that (88 s, 0.9 cars), so tables of five and more got more again: 197 s and 2.9 cars for eight. All numbers, and what was not measured: [LANDLORD.md](LANDLORD.md).

### Nobody jumps any more

Until 0.4.4 whoever had nobody near them was picked up and put down in front of a car. Counted on 1 January 2027, that was about every second enemy: 54 times for 101 kills in the first wave alone, up to 300 times in a wave of act two. It looked wrong, so nobody is moved any more (0.4.5). What came in its place:

- everybody is 12 % quicker (`BRISK`), and whoever is further than 40 m from every car runs, up to 15 m/s at 80 m (`HURRY`, `FROM`, `ALL_OUT`);
- a wave has 30 instead of 20 seconds to run out before those who are left get mad (`CALM_DOWN`);
- new ones still come up in front of whoever drives away. That is an arrival, not a move.

What it costs, in whole cars a wave, bots, two runs each for the new one and one for the old:

| act two, wave | 5 | 6 | 7 | 8 |
|---|---|---|---|---|
| alone, before | 0.49 | 3.30 | 4.12 | 2.93 |
| alone, now | 1.49 | 3.89 | 3.15 | 3.72 |
| two people, before | 1.39 | 2.17 | 2.36 | |
| two people, now | 0.78 | 1.10 | 2.13 | |

Single runs differ by a factor of three, so this only says that it is not much harder or easier. A car that never stops loses as much as before (`threat.gd`: 5.9 cars a minute against 5.86). Somebody who stops is caught by more of them at once.
