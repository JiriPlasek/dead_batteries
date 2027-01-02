extends Node
## Does a gun do what its card says? Every gun fires at one patient person for a while, and what arrives is held against the
## "damage a second" on the card.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 900 tools/dev/cards.gd [--only=wasp_nest,finger] [--all]
## Mk 2 is Mk 1 with more in it, so it only has its turn with --all.
## GUARDS weapons/ core/content.gd run/build.gd :: -t 900
const AT := Vector3(-40.0, 0.0, 60.0)
var bad := 0
var _them: Foe
var _hit := 0.0
var _rest := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(3)
	Net.by_steps = true
	var only: PackedStringArray = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	Game.arena.open(0)
	Net.host(false)
	Game.run.start(0)
	Game.main.menu.visible = false
	while Game.run.phase != Run.P.INTRO:
		await get_tree().process_frame
	Game.run.set_physics_process(false)
	Game.run.set_process(false)
	Game.driver.car = null
	Game.horde.struck.connect(func(f: Foe, d: float, flags: int, _slot: int) -> void:
		if f == _them:
			if flags & Foe.DOT:
				_rest += d
			else:
				_hit += d)
	for g: Content.Gun in Content.guns.values():
		if g.special or g.kind == "hole" or (not only.is_empty() and not only.has(g.id)):
			continue
		for mk: int in ([1, 2, 3, 5] if App.has("all") else [1, 3, 5]):
			await _one(g, mk)
	print("CARDS ", "all good" if bad == 0 else "%d bad" % bad)
	get_tree().quit()


func _frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func _one(g: Content.Gun, mk: int) -> void:
	Game.horde.wipe()
	Game.shots.shots.clear()
	Game.shots.zones.clear()
	var c := Game.my_car()
	c.build.items.clear()
	c.build.guns.resize(1)
	c.build.guns[0].id = g.id
	c.build.guns[0].mk = mk
	Game.cars.tell_build(0)
	c = Game.my_car()
	c.build.crit = 0.0
	c.safe = 99.0
	c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(AT.x, AT.z) + Vector3.UP * 0.6))
	await _frames(16)
	# Close enough for every pellet.
	var here := Game.arena.map.data.on_ground(c.global_position.x, c.global_position.z - (4.5 if g.kind == "pellets" else 9.0))
	_them = Game.horde.spawn("shambler", here)
	_them.max_hp = 1.0e9
	_them.hp = 1.0e9
	_them.state = Foe.S.MOVE
	_them.t = 9.0
	await _frames(12)
	c.build.crit = 0.0
	var says := c.build.worth(g.id, mk, true)
	if g.kind == "beam":
		says *= 2                                          # "Does twice as much once it has been on somebody for a second."
	elif g.kind == "glob" and mk == 5:
		says = roundi(says * 1.3)                          # "Stuck things take 30% more damage."
	var secs := 12.0 if g.rate > 1.0 else 40.0
	for i in int(120 * (secs + 2.0)):
		_them.stun = 1.0
		_them.state = Foe.S.MOVE
		_them.vel = Vector3.ZERO
		_them.pos = here
		c.control.aim = _them.centre()
		c.control.fire = true
		c.safe = 99.0
		c.linear_velocity.x = 0.0
		c.linear_velocity.z = 0.0
		if i == 240:
			_hit = 0.0
			_rest = 0.0
		await _frames(1)
	c.control.fire = false
	var real := _hit / secs
	# A wasp stings more than once, says its card, but nobody can say how often. The second finger goes for somebody else, and
	# when there is nobody else it comes down beside this one.
	var good := real >= says * 0.93 if g.kind == "wasps" or g.kind == "finger" and mk >= 3 else absf(real - says) <= maxf(says * 0.10, 2.0)
	if g.kind == "mortar" and mk >= 3:
		good = real >= says * 0.8                          # The second shell lands up to three metres beside the first.
	bad += int(not good)
	print("  %s %-22s Mk %d: the card says %4d, it does %6.1f  (%+3.0f %%), and %5.1f more from what it leaves behind" % ["ok  " if good else "BAD ", g.name, mk, says, real, (real / says - 1.0) * 100.0, _rest / secs])
	await _frames(60)
