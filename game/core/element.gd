class_name Element
## What a piece of damage is made of. Most of it has no name: a nail is a nail. docs/ELEMENTS.md says what gets which.
## Who did it, how it arrived and what else it does (Foe's flags) are other questions, and none of them follows from this one.

enum { NONE, FIRE, FROST, ACID, ELECTRIC }

const NAMES: Array[String] = ["", "Fire", "Frost", "Acid", "Electric"]
## For symbols, sparks and numbers in the fight. On a card the colour says how rare a thing is, so there the symbol is
## enough. Every one has a shape of its own: nobody has to tell them apart by colour.
const COLOURS: Array[Color] = [Color(1, 1, 1), Color(1.0, 0.48, 0.12), Color(0.55, 0.85, 1.0), Color(0.66, 0.95, 0.12), Color(0.72, 0.5, 1.0)]
const PICTURES: Array[String] = ["", "fire", "frost", "acid", "electric"]

## A hit carries it in its flags, above everything Foe keeps there, so whatever passes the flags on passes it on as well.
const SHIFT := 16
const MASK := 7 << SHIFT
const FIRE_HIT := FIRE << SHIFT
const FROST_HIT := FROST << SHIFT
const ACID_HIT := ACID << SHIFT
const ELECTRIC_HIT := ELECTRIC << SHIFT

## How much less somebody takes from the one thing they shrug off.
const LESS := 0.25


## The flags of a hit that is made of this.
static func hit(e: int) -> int:
	return e << SHIFT


## What a hit with these flags is made of.
static func of(flags: int) -> int:
	return (flags & MASK) >> SHIFT


## The same hit, made of something else.
static func made_of(flags: int, e: int) -> int:
	return flags & ~MASK | e << SHIFT


static func title(e: int) -> String:
	return NAMES[e] if e > NONE and e < NAMES.size() else ""


static func colour(e: int) -> Color:
	return COLOURS[e] if e > NONE and e < COLOURS.size() else Color.WHITE
