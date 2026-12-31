class_name Arena
extends Node3D
## The world the cars drive in. Exists all the time; `open` builds an act into it.

var map: GameMap
var sky := WorldSky.new()
var cars := Cars.new()
var horde := Horde.new()
var shots := Shots.new()
var rounds := Rounds.new()
var trails := Trails.new()
var loot := Loot.new()
var stunts := Stunts.new()
var vfx := Vfx.new()
var cam := ChaseCam.new()
var paint: GroundPaint
var act := 0


func _init() -> void:
	name = "Arena"
	cars.name = "Cars"
	vfx.name = "Vfx"
	cam.name = "Cam"
	Game.arena = self
	Game.cars = cars
	Game.vfx = vfx
	Game.cam = cam
	Game.horde = horde
	Game.shots = shots
	Game.rounds = rounds
	Game.trails = trails
	Game.loot = loot
	for n: Node in [sky, cars, horde, shots, rounds, loot, stunts, vfx, trails, cam]:
		add_child(n)


## Builds the act, or tidies it up when it is already standing.
func open(act_: int) -> void:
	act = act_
	var id := str(Content.ACTS[act]["id"])
	if map == null or map.data.id != id:
		if map:
			map.queue_free()
			remove_child(map)
		map = GameMap.build(id)
		add_child(map)
		var s: Array = map.data.layout["sun"]
		sky.apply(id, Vector3(s[0], s[1], s[2]))
	if paint:
		paint.queue_free()
	paint = GroundPaint.new()
	add_child(paint)
	map.ground_mat.set_shader_parameter("paint_map", paint.get_texture())
	map.ground_mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	map.ground_mat.set_shader_parameter("paint_on", 1.0)
	vfx.set_world(map.data, sky.look["dust"])
	horde.open(map.data)
	shots.clear()
	rounds.clear()
	trails.clear()
	loot.clear()
	stunts.open(map.data)
	_set_boss()
	if Game.room and Game.room.shown:
		show_as_table(true)


## Everything but the map disappears, and the map stands on the table in the room, 64 times smaller. Or back again.
func show_as_table(on: bool) -> void:
	for n in get_children():
		if n is Node3D and n != map and n != cam:
			(n as Node3D).visible = not on
	if map:
		map.set_table_mode(on)
		map.transform = Transform3D(Basis.from_scale(Vector3.ONE * Room.SCALE), Vector3(0, Room.TABLE_Y, 0)) if on else Transform3D.IDENTITY


## After a run that got as far as the boss: a statue again, with all its pieces.
func put_boss_back() -> void:
	if Game.boss and (Game.boss.awake or Game.boss.dead or Game.boss.rising()):
		_set_boss()


## The big one is there from the start. It just does not do anything yet.
func _set_boss() -> void:
	var old := Game.boss
	Game.boss = null
	if old:
		remove_child(old)
		old.queue_free()
	var b := Boss.make(act)
	if b:
		Game.boss = b
		add_child(b)


## Blood and worse. `dir` makes it a streak.
func stain(p: Vector3, radius: float, dir: Vector3, stuff: String) -> void:
	if paint and Settings.num("access/gore") == 2 and stuff != "metal":
		paint.stamp(p, radius, dir, stuff)


func scorch(p: Vector3, radius: float) -> void:
	if paint:
		paint.stamp(p, radius * 1.3, Vector3.ZERO, "burn", 0.8)


func _process(dt: float) -> void:
	if map == null:
		return
	# Going underground: the sky stops helping.
	var inside := map.data.tunnel_at(cam.global_position) >= 0.0
	sky.set_inside(1.0 if inside else 0.0, dt)
	for s: int in cars.visuals:
		var c := cars.all[s]
		c.in_pipe = map.data.tunnel_at(c.global_position + Vector3.UP) >= 0.0
		cars.visuals[s].set_headlights(5.0 if c.in_pipe and c.alive else 0.0)
