class_name Arena
extends Node3D
## The world the cars drive in. Exists all the time; `open` builds an act into it.

var map: GameMap
var sky := WorldSky.new()
var cars := Cars.new()
var horde := Horde.new()
var shots := Shots.new()
var loot := Loot.new()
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
	Game.loot = loot
	for n: Node in [sky, cars, horde, shots, loot, vfx, cam]:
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
	loot.clear()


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
