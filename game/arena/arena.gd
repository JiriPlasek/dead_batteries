class_name Arena
extends Node3D
## The world the cars drive in. Exists all the time; `open` builds an act into it.

var map: GameMap
var next: GameMap                          ## The act after this one, being built out of sight. See `prepare`.
var _looks: Array[String] = []             ## Who lives there and has not been fetched yet.
var _shown := true                         ## The graphics card has seen all of it...
var _showing := false                      ## ...or is just being told what there is.
var _eyes: Rehearsal
var sky := WorldSky.new()
var cars := Cars.new()
var horde := Horde.new()
var shots := Shots.new()
var rounds := Rounds.new()
var trails := Trails.new()
var loot := Loot.new()
var stunts := Stunts.new()
var remarks := Remarks.new()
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
	for n: Node in [sky, cars, horde, shots, rounds, loot, stunts, remarks, vfx, trails, BottleCap.new(), cam]:
		add_child(n)


## Builds the act, or tidies it up when it is already standing.
func open(act_: int) -> void:
	act = act_
	var id := str(Content.ACTS[act]["id"])
	if map == null or map.id != id:
		if map:
			map.queue_free()
			remove_child(map)
		if next and next.id == id:
			map = next
			next = null
			map.appear()
		else:
			map = GameMap.build(id)
			add_child(map)
		var s: Array = map.data.layout["sun"]
		sky.apply(id, Vector3(s[0], s[1], s[2]))
	_drop_next()
	if paint:
		paint.queue_free()
	paint = GroundPaint.new()
	add_child(paint)
	map.ground_mat.set_shader_parameter("paint_map", paint.get_texture())
	map.ground_mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	map.ground_mat.set_shader_parameter("paint_on", 1.0)
	vfx.set_world(map.data, sky.look["dust"])
	horde.open(map)
	shots.clear()
	rounds.clear()
	trails.clear()
	loot.clear()
	stunts.open(map.data)
	_set_boss()
	Early.forget()
	if Game.room and Game.room.shown:
		show_as_table(true)


## Starts building an act out of sight, a little in every picture, so that it is there when the table wants it.
func prepare(act_: int, ms := 3.0) -> void:
	var id := str(Content.ACTS[act_]["id"])
	if next and next.id == id and next.slice > 0.0:
		next.slice = maxf(next.slice, ms)
	if (map and map.id == id) or (next and next.id == id) or DisplayServer.get_name() == "headless":
		return
	_drop_next()
	_shown = false
	next = GameMap.sprout(id, self, ms)
	for e in Content.enemy_list:
		if e.act == act_:
			_looks.append_array(e.models)


## Once everything is there, the graphics card gets to see one of each, too small for anybody else.
func _rehearse_next() -> void:
	_showing = true
	var of := next
	var there: Array[Node] = [next.visual]
	var mine: Array[Node] = []
	for i in Content.ACTS.size():
		if Content.ACTS[i]["id"] != of.id:
			continue
		mine.append_array(Boss.looks(i))
		for e in Content.enemy_list:
			if e.act != i:
				continue
			for m in e.models:
				if CrowdModel.exists(m):
					var c := CrowdModel.fetch(m)
					there.append_array([c.near, c.far, c.shade] as Array[Node])
				elif MachineModel.exists(m):
					await get_tree().process_frame
					mine.append(MachineModel.make(m))
			if e.brain == "rat":
				mine.append(RatHole.make(Vector3.ZERO, Vector3.UP, 0.0, 1.0))
			elif e.brain == "spider":
				mine.append(Web.sample("repo"))
	_showing = false
	if next != of:
		for n in mine:
			n.free()
		return
	_shown = true
	_eyes = Rehearsal.of(there, mine)
	Game.main.add_child(_eyes)


## The act can be opened without a pause.
func prepared(act_: int) -> bool:
	var id := str(Content.ACTS[act_]["id"])
	return (map and map.id == id) or (next and next.id == id and next.grown and _looks.is_empty() and _shown and not is_instance_valid(_eyes))


func _drop_next() -> void:
	if next:
		next.queue_free()
		remove_child(next)
		next = null
	if is_instance_valid(_eyes):
		_eyes.queue_free()
	_looks.clear()


## Everything but the map disappears, and the map stands on the table in the room, 64 times smaller. Or back again.
func show_as_table(on: bool) -> void:
	for n in get_children():
		if n is Node3D and n != map and n != next and n != cam and n != horde:
			(n as Node3D).visible = not on
	horde.lay_on_table(on)
	if map:
		map.put_figure(Game.boss.figure() if on and Game.boss else null)
		map.set_table_mode(on)
		map.transform = Transform3D(Basis.from_scale(Vector3.ONE * Room.SCALE), Vector3(0, Room.TABLE_Y, 0)) if on else Transform3D.IDENTITY


## After a run that got as far as the boss: a statue again, with all its pieces.
func put_boss_back() -> void:
	if Game.boss and (Game.boss.awake or Game.boss.dead or Game.boss.rising()):
		_set_boss()
		if Game.room and Game.room.shown:
			map.put_figure(Game.boss.figure() if Game.boss else null)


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
	if next and next.grown:
		if not _looks.is_empty():
			HordeView.learn(_looks.pop_back())
		elif not _shown and not _showing:
			_rehearse_next()
	# Going underground: the sky stops helping.
	var inside := map.data.tunnel_at(cam.global_position) >= 0.0
	sky.set_inside(1.0 if inside else 0.0, dt)
	for s: int in cars.visuals:
		var c := cars.all[s]
		c.in_pipe = map.data.tunnel_at(c.global_position + Vector3.UP) >= 0.0
		c.watch_way(dt)
		cars.visuals[s].set_headlights(5.0 if (c.in_pipe or sky.night) and c.alive else 0.0)
