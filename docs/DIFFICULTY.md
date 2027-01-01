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
| What going down takes off the most a car can have | nothing | **10 %** | 15 % |
| Seconds without hurting anybody before the battery goes | 16 | **9** | 7 |

HOUSE RULES (health and damage in percent) stay on top of that, for finding out what plays best. An evening with house rules does
not go into the book.

## What changed in the rules

1. **The clock does not save you.** When the time of a wave is up nobody new comes, and the shop stays shut until the last one is
   dead. What is left comes at you, faster, and hits harder the longer it takes. Nobody has to go looking: whoever is far away
   comes up in front of you, and the last ones are marked. No batteries or medkits come back until it is over.
2. **The battery is charged by fighting, and goes flat by running.** Kills charge it, more than before. By itself it hardly does.
   Whoever has not hurt anybody for a while, with enough of them about, hears about it, then loses the battery, then the car: a
   twentieth of its health a second until they hit something. That goes for roofs too. Near the end of a wave, when there are only a
   few left, it does not count, and with a boss about it takes twice as long.
   **Under the ground there is no signal.** Nobody can get at a car deep in the storm drain or the quarantine tunnel, so after five
   seconds down there shooting out of it does not count either. Driving through is as good as ever.
3. **They catch up.** Everybody is quicker: a Shambler walks at 6.4 m/s instead of 5.4, Sprinters run at 18, Coyotes at 21, Rustlers
   drive at 34, and a car without nitro does 32. Gunmen aim at where you are going to be, and **driving in circles is no cover any
   more**: whoever aims counts on the turn a car is in (`Car.soon`). Before, a circle was enough to be missed by everybody on the
   table by eight metres. Now it is less than two, and what helps is doing something else than a moment ago.
4. **Going down leaves a dent.** The car comes back with less health than it had, and the most it can have is less as well, until
   somebody pays to have it beaten out in the shop. It is drawn on the bar.
5. **Help is scarcer.** Somebody alone has one spare battery for an act; from two people on they have each other and nothing else.
   Jump-starting takes longer and gives back less. Medkits are rarer, and no longer likelier the worse off you are. **While a boss
   is awake none of them comes back**: there are five on every map, the screen counts them down for everybody, and after that only
   pieces shot off the boss have some.
6. **You grow slower.** They take about twice as much as before, so there is less money in a wave, and what it buys gets dearer
   quicker.
7. **Bosses do not stop.** They rest about a third less between two things they do, and a fight is meant to last three to four
   minutes. Measured on 0.4.2 it was one to two, and hardly anybody went down. Big Earl on his hands and knees could be shot to
   pieces from thirty metres away. Now every time he hits the ground, what flies up comes down on whoever keeps their distance.
   The Landlord's guns go on shooting while he does other things, a red line on the ground says where, and the bolts go off where
   they land; before, they hit nobody, and two thirds of what he cost came from people driving into him. Among several people there
   is always one to pick up the others, so his and Earl's blows are harder the more of them there are (`Boss.TOGETHER`).
8. **No single blow kills a car that is whole.** The worst there is takes 70 % of what it can have. So whoever goes down has made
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
(`game/car/bot_driver.gd`), with `--rules=foe_dmg:50,dmg:150` because people aim better and get out of the way more often. Those
stand-ins had to win nearly every time on 0.4.2, which is what people said about it. Then the numbers were turned until they got
through an act about one time in three.

That makes the order of things right (harder than before, by how much, for one person and for eight, where it is too steep), not the
last digit. **The one in twenty is what it is made for, not what has been counted.** The history of real evenings will tell.

```
sh .cache/bal2.sh <snapshot> <tag> <act> "1:1 1:2 2:1 4:1" 6 --acts=2 --rules=foe_dmg:50,dmg:150 [--level=easy|norm|worse]
python .cache/py/balcmp.py <folder> <tag> ...
```

