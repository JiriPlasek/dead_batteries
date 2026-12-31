# Pre-approved ideas

These concepts are shortlisted for a final review. Implementation and balance decisions are still open.

See the [full roster and proposed element labels](ELEMENTS.md) for how these fit with existing gear.

## Weapons

### Fly Zapper

**Uncommon · Electric · Automatic area weapon.** A little blue insect killer from a takeaway. It zaps every enemy within 4 m for 2 damage on entry and every 0.5 seconds after that, including riders. Each enemy can take at most one hit per interval, even if it leaves and re-enters. There is no stun or knockback.

Proposed values on a secondary mount, before other bonuses.

| Mark | Damage per pulse | Radius | Pulse rate |
|---|---:|---:|---:|
| I | 2 | 4 m | 2 per second |
| II | 2.5 | 4 m | 2 per second |
| III | 2.5 | 5 m | 2 per second |
| IV | 3 | 5 m | 2 per second |
| V | 3 | 5 m | 2.5 per second |

*Last cleaned in 2006. Still technically working.*

## Passive items

### Taxi Meter

**Uncommon · Economy.** Earn a small fare for every metre you drive with enemies clinging to your car. The further you carry them, the more you earn while they bite and slow you down.

*There's an additional charge for bleeding on the upholstery.*

For review, decide the fare per metre, whether extra passengers increase it and whether each ride needs a cap.

### Copper Coil

**Common · Electric support.** +15% range for Electric weapons. Extends Jumper Cables' first reach and jump distance, the Coat Hanger Railgun's firing line and the Fly Zapper's radius. Adds no damage or extra jumps.

### Steering Knob

**Common · Handling.** +12% turning ability at low speeds. Keep steering at high speeds unchanged.

### Spark Plug

**Uncommon · Electric bonus damage.** Every 20th projectile deals a little extra Electric damage on impact. The original weapon keeps its own type. Review the bonus amount and how to count pellets and simultaneous shots.

### Breakdown Cover

**Uncommon · Co-op.** When you finish jump-starting a teammate, both cars recover a little health. Review the amount and how to handle multiple helpers.

### Loyalty Card

**Rare · Economy.** Get a small cashback payment on every fifth shop purchase. Review which transactions earn stamps and how much the card pays.

### Four-Way Adaptor

**Epic · Secondary weapons.** Each copy slightly increases both damage per hit and fire rate on the left, right and rear mounts. Each stat caps independently at 100% of the same weapon on the roof at the same Mk with the same shared bonuses. The roof and car special are unaffected. Roof-only effects such as Player Two stay on the roof.

The name and increment are proposals. Try adding 5 percentage points of roof performance to each stat per copy. At the current mount multipliers in game/run/build.gd, this gives the following progression.

| Copies | Damage per hit vs roof | Fire rate vs roof |
|---:|---:|---:|
| 0 | 37.0% | 50% |
| 1 | 42.0% | 55% |
| 5 | 62.0% | 75% |
| 10 | 87.0% | 100% |
| 13 | 100% | 100% |

For the Fly Zapper, use damage per pulse and pulse rate. Once both stats reach the cap, further copies have no effect.

*One socket for the car. Three for the problem.*
