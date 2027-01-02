class_name Vfx
extends Node3D
## Everything that flashes, burns, sprays and bounces. One particle system per kind of thing, fed from code, so a hundred
## explosions cost the same number of draw calls as one.

const ALL := 31                      ## Position, rotation, velocity, colour and custom all come from here.
const LIGHTS := 10
const RINGS := 32
const SEGS := 120
## What comes out of whom.
const INSIDES: Dictionary[String, Color] = {"flesh": Color(0.26, 0.004, 0.003), "slime": Color(0.10, 0.30, 0.02), "bug": Color(0.07, 0.10, 0.08), "plastic": Color(0.1, 0.2, 0.06),
	"metal": Color(0.03, 0.03, 0.03), "glue": Color(0.62, 0.56, 0.38)}

class Lamp:
	var node: OmniLight3D
	var power := 0.0
	var left := 0.0
	var secs := 0.1

class Seg:
	var a: Vector3
	var b: Vector3
	var width := 0.1
	var jag := 0.0
	var col := Color.WHITE
	var left := 0.1
	var secs := 0.1
	var seed_ := 0.0

## "Do not be here." The rim says how far, the inside fills up and says how long.
const EYES := 0.25                     ## Seconds until somebody has noticed something.

class Warn:
	var rim: Decal
	var fill: Decal
	var until := 0.0                   ## By the clock that also decides when it hurts.
	var left := 0.0
	var secs := 1.0
	var radius := 1.0

var _splashy := false                ## The picture for thick splashes exists.
var pools: Dictionary[StringName, GPUParticles3D] = {}
var _motion: Array[ShaderMaterial] = []
var _lamps: Array[Lamp] = []
var _segs: Array[Seg] = []
var _beam_mm := MultiMesh.new()
var _warns: Array[Warn] = []
var _dust_col := Color(0.6, 0.47, 0.33)
var heights: Texture2D               ## The ground of this map, for shaders that have to lie on it.
var _book: Dictionary = {}


func _ready() -> void:
	_book = JSON.parse_string(FileAccess.get_file_as_string("res://assets/fx/fx.json")) if FileAccess.file_exists("res://assets/fx/fx.json") else {}
	var quad := QuadMesh.new()
	quad.size = Vector2(1, 1)
	var plane := PlaneMesh.new()
	plane.size = Vector2(1, 1)
	_pool(&"spark", 700, 1.1, {"gravity": 17.0, "drag": 1.3, "bounce": 0.45, "stretch": 0.028}, quad, _streak(5.0), true)
	_pool(&"tracer", 256, 1.0, {"gravity": 0.0, "drag": 0.0, "ground": false, "stretch": 0.012}, quad, _streak(8.0, 0.0), true)
	_pool(&"ember", 400, 2.4, {"gravity": -1.6, "drag": 1.4, "ground": false}, quad, _streak(3.0))
	_pool(&"flash", 96, 0.2, {"gravity": 0.0, "drag": 0.0, "ground": false, "grow": 0.35}, quad, _picture("flash", "muzzle", Vector2(4, 4)))
	_pool(&"boom", 72, 1.7, {"gravity": 0.0, "drag": 1.5, "rise": 2.6, "ground": false, "grow": 0.45}, quad, _picture("puff", "explosion_a", Vector2(8, 8), {"fade_out": 0.25, "heat_power": 7.0}))
	_pool(&"boom2", 72, 1.7, {"gravity": 0.0, "drag": 1.5, "rise": 2.2, "ground": false, "grow": 0.45}, quad, _picture("puff", "explosion_b" if ResourceLoader.exists("res://assets/fx/explosion_b.png") else "explosion_a", Vector2(8, 8), {"fade_out": 0.25, "heat_power": 7.0}))
	_pool(&"smoke", 320, 3.6, {"gravity": 0.0, "drag": 1.1, "rise": 1.7, "ground": false, "grow": 1.5}, quad, _picture("puff", "smoke_a", Vector2(8, 8), {"fade_out": 0.5, "fade_in": 0.1}))
	_pool(&"dust", 700, 2.6, {"gravity": 0.0, "drag": 2.2, "rise": 0.5, "ground": false, "grow": 2.0}, quad, _picture("puff", "dust_a" if ResourceLoader.exists("res://assets/fx/dust_a.png") else "smoke_a", Vector2(8, 8), {"fade_out": 0.6, "fade_in": 0.08, "near_fade": 4.0}))
	_pool(&"fire", 420, 0.75, {"gravity": 0.0, "drag": 1.6, "rise": 7.0, "ground": false, "grow": 0.9}, quad, _picture("puff", "fire_loop", Vector2(8, 8), {"fade_out": 0.7, "fade_in": 0.12, "loops": true, "heat_power": 5.0}))
	_pool(&"drop", 800, 1.3, {"gravity": 21.0, "drag": 0.5, "stop_on_ground": true, "stretch": 0.011}, quad, _plain("drop"), true)
	_splashy = ResourceLoader.exists("res://assets/fx/blood_splash.png")
	_pool(&"splash", 64, 0.55, {"gravity": 7.0, "drag": 2.5, "ground": false, "grow": 0.9}, quad, _picture("splash", "blood_splash", Vector2(8, 4)))
	_pool(&"ring", 24, 0.6, {"gravity": 0.0, "drag": 0.0, "ground": false, "grow": 9.0}, plane, _picture("ring", "ring", Vector2(1, 1)))
	for kind: String in ["rock", "wood", "metal", "meat", "bone", "glass", "slime", "plastic", "shell"]:
		for k in 2:
			_pool(StringName("%s_%d" % [kind, k]), 90, 3.2, {"gravity": 22.0, "drag": 0.25, "bounce": 0.34 if kind != "meat" else 0.16, "slide": 0.62, "tumble": true}, _debris(kind, k), _debris_mat(kind))
	_pool(&"casing", 40, 4.0, {"gravity": 22.0, "drag": 0.2, "bounce": 0.42, "slide": 0.6, "tumble": true}, _casing(), null)
	for i in LIGHTS:
		var l := Lamp.new()
		l.node = OmniLight3D.new()
		l.node.visible = false
		l.node.shadow_enabled = false
		l.node.omni_attenuation = 1.3
		l.node.light_volumetric_fog_energy = 0.5
		l.node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		add_child(l.node)
		_lamps.append(l)
	for i in RINGS:
		var w := Warn.new()
		for rim: bool in [true, false]:
			var d := Decal.new()
			var pics := _warn_pictures(rim)
			d.texture_albedo = pics[0]
			d.texture_emission = pics[1]
			d.visible = false
			d.cull_mask = 1
			d.normal_fade = 0.35
			d.upper_fade = 0.05
			d.lower_fade = 0.05
			d.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			add_child(d)
			if rim:
				w.rim = d
			else:
				w.fill = d
		_warns.append(w)
	_make_beams()
	# A mark paints whatever is in its box, and from a picture that only glows one sees the whole square then.
	keep_marks_off(self)


func _pool(id: StringName, amount: int, life: float, motion: Dictionary, mesh: Mesh, look: Material, along := false) -> void:
	var p := GPUParticles3D.new()
	p.name = str(id)
	p.amount = amount
	p.lifetime = life
	p.emitting = false
	p.fixed_fps = 0
	p.interpolate = false
	p.local_coords = false
	p.visibility_aabb = AABB(Vector3(-300, -80, -300), Vector3(600, 300, 600))
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.draw_order = GPUParticles3D.DRAW_ORDER_VIEW_DEPTH if look is ShaderMaterial and (look as ShaderMaterial).shader == preload("res://vfx/puff.gdshader") else GPUParticles3D.DRAW_ORDER_INDEX
	if along:
		p.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
	var m := ShaderMaterial.new()
	m.shader = preload("res://vfx/bits.gdshader")
	for k: String in motion:
		m.set_shader_parameter(k, motion[k])
	_motion.append(m)
	p.process_material = m
	p.draw_pass_1 = mesh
	p.material_override = look
	p.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(p)
	pools[id] = p


func _plain(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://vfx/%s.gdshader" % shader)
	return m


func _streak(power: float, fade := 1.0) -> ShaderMaterial:
	var m := _plain("streak")
	m.set_shader_parameter("power", power)
	m.set_shader_parameter("fade", fade)
	return m


func _picture(shader: String, file: String, grid: Vector2, more := {}) -> ShaderMaterial:
	var m := _plain(shader)
	var p := "res://assets/fx/%s.png" % file
	if ResourceLoader.exists(p):
		m.set_shader_parameter("book", load(p))
	else:
		m.set_shader_parameter("plain", true)
	m.set_shader_parameter("grid", grid)
	m.set_shader_parameter("frames", grid.x * grid.y)
	for k: String in more:
		m.set_shader_parameter(k, more[k])
	return m


func _debris(kind: String, k: int) -> Mesh:
	var names: Dictionary[String, Array] = {"rock": ["rock_1", "rock_2"], "wood": ["splinter_1", "splinter_2"], "metal": ["scrap_1", "scrap_2"], "meat": ["meat_1", "meat_2"],
		"bone": ["bone_1", "bone_2"], "glass": ["glass_1", "glass_1"], "slime": ["meat_3", "meat_1"], "plastic": ["scrap_3", "bolt_1"], "shell": ["glass_1", "splinter_1"]}
	if ResourceLoader.exists("res://assets/fx/debris.glb"):
		var root := (load("res://assets/fx/debris.glb") as PackedScene).instantiate()
		var n := root.find_child(str(names[kind][k]), true, false) as MeshInstance3D
		var mesh: Mesh = n.mesh if n else null
		root.free()
		if mesh:
			return mesh
	var s := SphereMesh.new()
	s.radius = 0.11
	s.height = 0.17
	s.radial_segments = 6
	s.rings = 3
	return s


## An empty shell: red paper on brass.
static func _casing() -> Mesh:
	var out := ArrayMesh.new()
	for e: Array in [[0.055, 0.055, 0.2, 0.05, Shots._plain(Color("a3140c"), 0.0, 0.55)], [0.062, 0.062, 0.06, -0.08, Shots._plain(Color("c79a3a"), 1.0, 0.3)]]:
		var c := CylinderMesh.new()
		c.top_radius = e[0]
		c.bottom_radius = e[1]
		c.height = e[2]
		c.radial_segments = 10
		c.rings = 1
		var st := SurfaceTool.new()
		st.append_from(c, 0, Transform3D(Basis.IDENTITY, Vector3(0, e[3], 0)))
		st.commit(out)
		out.surface_set_material(out.get_surface_count() - 1, e[4])
	return out


func casing(p: Vector3, v: Vector3) -> void:
	_emit(&"casing", p, v + _any(0.8), Color.WHITE, 1.25, 0.9, randf_range(8.0, 16.0) * (1.0 if randf() < 0.5 else -1.0))


func _debris_mat(kind: String) -> Material:
	var c: Array = {"rock": ["7a6248", 0.0, 0.9], "wood": ["6b4a2c", 0.0, 0.8], "metal": ["57524b", 0.9, 0.45], "meat": ["4a0604", 0.0, 0.22], "bone": ["b9ab8a", 0.0, 0.55],
		"glass": ["a8c4c0", 0.2, 0.08], "slime": ["2f5a10", 0.0, 0.15], "plastic": ["3d5a24", 0.0, 0.5], "shell": ["cbb58c", 0.0, 0.4]}[kind]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(str(c[0]))
	m.metallic = c[1]
	m.roughness = c[2]
	m.vertex_color_use_as_albedo = false
	return m


## The map tells the small stuff where the ground is, and what colour its dust has.
func set_world(data: MapData, dust: Color) -> void:
	var img := Image.create_from_data(MapData.N, MapData.N, false, Image.FORMAT_RF, data.h.to_byte_array())
	heights = ImageTexture.create_from_image(img)
	for m in _motion:
		m.set_shader_parameter("heights", heights)
	_dust_col = dust.lightened(0.15)


func dust_colour() -> Color:
	return _dust_col


func _emit(id: StringName, p: Vector3, v: Vector3, col: Color, size: float, life := 1.0, spin := 0.0) -> void:
	pools[id].emit_particle(Transform3D(Basis.IDENTITY, p), v, col, Color(size, life, spin, randf()), ALL)


static func _any(k := 1.0) -> Vector3:
	return Vector3(randf_range(-k, k), randf_range(-k, k), randf_range(-k, k))


# --- Building blocks ----------------------------------------------------------------------------------------------------------

func light(p: Vector3, col: Color, power: float, reach: float, secs: float) -> void:
	var best: Lamp = _lamps[0]
	for l in _lamps:
		if l.left <= 0.0:
			best = l
			break
		if l.left < best.left:
			best = l
	best.node.global_position = p
	best.node.light_color = col
	best.node.omni_range = reach
	best.power = power * (1.0 if Settings.on("access/flashes") else 0.35)
	best.secs = secs
	best.left = secs
	best.node.light_energy = best.power
	best.node.visible = true


func flash(p: Vector3, dir: Vector3, size: float, col: Color) -> void:
	_emit(&"flash", p + dir * size * 0.3, Vector3.ZERO, col, size * randf_range(1.0, 1.5), 0.3)
	_emit(&"flash", p + dir * size * 0.75, Vector3.ZERO, col, size * randf_range(0.5, 0.9), 0.25)
	Game.trails.tongue(p, dir, size * 2.3, col, 0.05 + size * 0.02)
	light(p + dir * 0.6, col, 2.6 * size, 7.0 * size + 2.0, 0.06)


func tracer(a: Vector3, b: Vector3, col: Color, width := 0.09, speed := 330.0) -> void:
	var d := a.distance_to(b)
	if d < 2.0:
		return
	var dir := (b - a) / d
	_emit(&"tracer", a + dir * minf(d * 0.2, 2.0), dir * speed, col, width, clampf(d / speed, 0.012, 1.0))


func beam(a: Vector3, b: Vector3, width: float, col: Color, secs: float, jag := 0.0) -> void:
	if _segs.size() >= SEGS:
		return
	var s := Seg.new()
	s.a = a
	s.b = b
	s.width = width
	s.col = col
	s.secs = secs
	s.left = secs
	s.jag = jag
	s.seed_ = randf()
	_segs.append(s)


func sparks(p: Vector3, dir: Vector3, n: int, col := Color(1.0, 0.62, 0.25)) -> void:
	for i in n:
		_emit(&"spark", p, (dir * 0.8 + _any(0.9)).normalized() * randf_range(3.0, 15.0), col, randf_range(0.03, 0.06), randf_range(0.25, 0.8))


func smoke(p: Vector3, size: float, alpha: float, col := Color(0.16, 0.15, 0.14), v := Vector3.ZERO) -> void:
	_emit(&"smoke", p + _any(size * 0.2), v + Vector3.UP * randf_range(0.6, 1.8) + _any(0.6), Color(col, alpha), size, randf_range(0.6, 1.0), randf_range(-0.5, 0.5))


func dust(p: Vector3, v: Vector3, size: float, alpha: float, life := 0.6) -> void:
	_emit(&"dust", p, v, Color(_dust_col, alpha), size, life * randf_range(0.8, 1.2), randf_range(-0.6, 0.6))


func dirt(p: Vector3, v: Vector3, n: int) -> void:
	for i in n:
		dust(p + _any(0.3), v * randf_range(0.3, 1.0) + _any(1.2), randf_range(0.5, 1.0), 0.55, 0.45)
		if i % 2 == 0:
			_emit(&"rock_0", p, v * randf_range(0.6, 1.5) + _any(2.0), Color.WHITE, randf_range(0.2, 0.6), 0.4, randf_range(-9, 9))


func blood(p: Vector3, v: Vector3, n: int, stuff: String) -> void:
	if Settings.num("access/gore") == 0 and stuff != "glue":
		return
	var col: Color = INSIDES.get(stuff, INSIDES["flesh"])
	for i in n:
		var s := randf()
		_emit(&"drop", p + _any(0.25), v * randf_range(0.3, 1.4) + _any(1.0).normalized() * randf_range(1.0, 7.0) * (1.2 - 0.6 * s), col, 0.05 + 0.16 * s * s, randf_range(0.4, 1.0))
	for i in 1 + n / 9:
		if _splashy:
			_emit(&"splash", p + _any(0.2), v * 0.4 + _any(1.0), col, randf_range(0.9, 1.7) * (1.0 + n * 0.02), randf_range(0.7, 1.0))
	# The fine spray that hangs in the air for a moment.
	_emit(&"smoke", p + v * 0.03, v * 0.35 + Vector3.UP * 0.6, Color(col * 0.6, minf(0.16 + n * 0.02, 0.45)), 0.45 + n * 0.03, 0.16, 0.4)


func goo(p: Vector3, v: Vector3) -> void:
	_emit(&"drop", p, v + _any(0.8), Color(0.62, 0.56, 0.38), randf_range(0.08, 0.16), 0.8)


func drip(p: Vector3, v: Vector3, stuff := "flesh") -> void:
	if Settings.num("access/gore") > 0:
		_emit(&"drop", p, v + _any(0.7), INSIDES.get(stuff, INSIDES["flesh"]), randf_range(0.05, 0.10), 0.8)


func ice(p: Vector3, n: int) -> void:
	for i in n:
		_emit(StringName("glass_%d" % (i % 2)), p + _any(0.4), _any(6.0) + Vector3.UP * 4.0, Color(0.7, 0.85, 1.0), randf_range(0.4, 1.1), randf_range(0.3, 0.6), randf_range(-12, 12))
	_emit(&"smoke", p, Vector3.UP, Color(0.75, 0.85, 0.95, 0.55), 1.4, 0.35, 0.3)


func chunks(kind: String, p: Vector3, v: Vector3, n: int) -> void:
	for i in n:
		_emit(StringName("%s_%d" % [kind, i % 2]), p + _any(0.3), v * randf_range(0.4, 1.1) + _any(5.0) + Vector3.UP * randf_range(0.0, 5.0), Color.WHITE, randf_range(0.5, 1.3), randf_range(0.6, 1.0), randf_range(-14, 14))


func flame(p: Vector3, size: float, v := Vector3.ZERO, life := 0.7) -> void:
	_emit(&"fire", p + _any(size * 0.4), v + _any(0.4), Color(0.12, 0.1, 0.09, 0.9), size * randf_range(0.8, 1.4), life)


func ember(p: Vector3, col := Color(1.0, 0.45, 0.12), v := Vector3.ZERO) -> void:
	_emit(&"ember", p + _any(0.6), v + _any(1.2) + Vector3.UP, col, randf_range(0.035, 0.07), randf_range(0.3, 0.9))


func glint(p: Vector3) -> void:
	_emit(&"flash", p, Vector3.ZERO, Color(1.0, 0.45, 0.3), 0.8, 0.9)


func shock(p: Vector3, radius: float, col: Color, secs := 0.45) -> void:
	_emit(&"ring", p + Vector3.UP * 0.25, Vector3.ZERO, col, radius * 0.2, clampf(secs / 0.6, 0.1, 1.0))


## A circle on the ground that says: be somewhere else.
func warn(p: Vector3, radius: float, secs: float, col := Color(1.0, 0.22, 0.10)) -> void:
	var best: Warn = _warns[0]
	for w in _warns:
		if w.left < best.left:
			best = w
	best.left = maxf(secs, 0.05)
	best.secs = best.left
	best.until = Net.now() + best.left
	best.radius = radius
	var high := maxf(7.0, radius * 1.4)
	for d: Decal in [best.rim, best.fill]:
		d.modulate = col
		d.global_position = p
		d.size = Vector3(radius * 2.0, high, radius * 2.0)
		d.visible = true
	best.fill.size = Vector3(0.1, high, 0.1)


## Nothing is coming down there after all.
func unwarn(p: Vector3) -> void:
	for w in _warns:
		if w.left > 0.0 and w.rim.global_position.distance_squared_to(p) < 0.1:
			w.until = minf(w.until, Net.now() + 0.05)


## Which way out of the marks somebody will be in when they go off, driving on like this. Zero if there is none. Nobody sees
## a mark in the moment it appears.
func danger(p: Vector3, v := Vector3.ZERO) -> Vector2:
	for w in _warns:
		if w.left <= 0.0 or w.left > 1.6 or w.secs - w.left < EYES:
			continue
		var d := p + v * minf(w.left, 1.0) - w.rim.global_position
		if absf(p.y - w.rim.global_position.y) < 5.0 and Vector2(d.x, d.z).length() < w.radius + 1.5:
			var out := Vector2(d.x, d.z)
			return out.normalized() if out.length() > 0.5 else Vector2(v.x, v.z).normalized() if v.length() > 3.0 else Vector2.RIGHT
	return Vector2.ZERO


static var _warn_tex: Dictionary[bool, Array] = {}

## [what is painted, what glows]. A decal glows wherever its second picture is not black, whatever the first one says.
static func _warn_pictures(rim: bool) -> Array:
	if _warn_tex.has(rim):
		return _warn_tex[rim]
	var n := 256
	var paint := Image.create(n, n, true, Image.FORMAT_RGBA8)
	var glow := Image.create(n, n, true, Image.FORMAT_RGB8)
	for y in n:
		for x in n:
			var v := Vector2(x + 0.5, y + 0.5) / n * 2.0 - Vector2.ONE
			var r := v.length()
			var a := 0.0
			var g := 0.0
			if rim:
				var dash := 0.25 if fmod(absf(v.angle()) * 12.0 / PI, 1.0) > 0.78 else 1.0
				g = smoothstep(0.875, 0.905, r) * (1.0 - smoothstep(0.955, 0.985, r)) * dash
				a = maxf(g, 0.16 * (1.0 - smoothstep(0.93, 0.98, r)))
			else:
				g = (1.0 - smoothstep(0.90, 0.96, r)) * (0.10 + 0.55 * pow(r, 5.0))
				a = (1.0 - smoothstep(0.90, 0.96, r)) * (0.30 + 0.45 * pow(r, 4.0))
			paint.set_pixel(x, y, Color(1, 1, 1, clampf(a, 0.0, 1.0)))
			glow.set_pixel(x, y, Color(g, g, g))
	paint.generate_mipmaps()
	glow.generate_mipmaps()
	_warn_tex[rim] = [ImageTexture.create_from_image(paint), ImageTexture.create_from_image(glow)]
	return _warn_tex[rim]


## Marks on the ground are for the ground. Whoever moves about on it is not painted.
static func keep_marks_off(n: Node) -> void:
	for v in n.find_children("*", "VisualInstance3D", true, false):
		if not v is Light3D and not v is Decal:
			(v as VisualInstance3D).layers = 2


# --- Set pieces ---------------------------------------------------------------------------------------------------------------------

func impact(p: Vector3, n: Vector3, hard := false) -> void:
	if hard:
		sparks(p, n, 4)
		dust(p, n * 1.5, 0.35, 0.4, 0.3)
	else:
		dust(p, n * 2.6, 0.5, 0.6, 0.35)
		_emit(&"rock_1", p, n * 5.0 + _any(2.0), Color.WHITE, randf_range(0.15, 0.4), 0.3, 9.0)


## A firework, a little too low.
func star(p: Vector3, col: Color, size: float) -> void:
	var other := Color.from_hsv(fposmod(col.h + randf_range(0.28, 0.6), 1.0), 0.75, 1.0)
	Game.trails.leave(p, p + Vector3.UP * 0.01, size * 0.5, size * 0.5, Color(col, 0.0), 0.12)
	light(p + Vector3.UP * 2.0, col, 9.0, size * 5.0, 0.5)
	for i in 64:
		var d := _any(1.0).normalized()
		d.y = absf(d.y) * 1.1 if randf() < 0.8 else d.y
		_emit(&"spark", p + Vector3.UP * 0.6, d * randf_range(0.92, 1.0) * size * 2.7, col if i % 3 else other, randf_range(0.09, 0.14), randf_range(0.75, 1.0))
	for i in 5:
		get_tree().create_timer(randf_range(0.3, 0.75), false).timeout.connect(_crackle.bind(p + _any(size * 0.8) + Vector3.UP * size * 0.7, other))


func _crackle(p: Vector3, col: Color) -> void:
	_emit(&"flash", p, Vector3.ZERO, col, randf_range(0.8, 1.6), 0.5)
	for i in 9:
		_emit(&"spark", p, _any(1.0).normalized() * randf_range(5.0, 9.0), col, 0.06, randf_range(0.2, 0.45))


func explosion(p: Vector3, radius: float, fiery := true, quiet := false) -> void:
	var g := Game.ground(p)
	var low := p.y - g < radius * 0.8
	if Game.arena.map and Game.arena.map.litter:
		Game.arena.map.litter.blow(p, radius * 1.7)
	var eye := get_viewport().get_camera_3d()
	var far := eye.global_position.distance_to(p) if eye else 0.0
	var k := 1.0 if far < 70.0 else 0.45
	if fiery:
		light(p + Vector3.UP * radius * 0.25, Color(1.0, 0.55, 0.22), 7.0 + radius, radius * 4.5, 0.4)
		_emit(&"boom", p + Vector3.UP * radius * 0.35, Vector3.UP * 1.2, Color(0.22, 0.19, 0.17, 1.0), radius * 2.1, 0.72, randf_range(-0.3, 0.3))
		for i in roundi(2 * k):
			_emit(&"boom2", p + _any(radius * 0.42) + Vector3.UP * radius * 0.3, _any(radius * 0.8), Color(0.2, 0.17, 0.15, 1.0), radius * randf_range(1.0, 1.6), randf_range(0.5, 0.75), randf_range(-0.5, 0.5))
		_emit(&"flash", p + Vector3.UP * 0.4, Vector3.ZERO, Color(1.0, 0.75, 0.45), radius * 1.7, 0.45)
	for i in roundi((9 + radius * 2.0) * k):
		_emit(&"spark", p, (_any(1.0) + Vector3.UP * 0.7).normalized() * randf_range(6.0, 13.0 + radius * 2.4), Color(1.0, 0.55, 0.2), randf_range(0.04, 0.09), randf_range(0.3, 1.0))
	for i in roundi(4 * k):
		smoke(p + _any(radius * 0.35) + Vector3.UP * radius * 0.3, radius * randf_range(0.55, 0.85), 0.55, Color(0.13, 0.12, 0.11), _any(1.5))
	if low:
		var n := roundi((7 + radius) * k)
		for i in n:
			var a := TAU * i / n + randf()
			var d := Vector3(cos(a), 0.12, sin(a))
			dust(Vector3(p.x, g + 0.4, p.z) + d * radius * 0.25, d * randf_range(5.0, 9.0) * sqrt(radius * 0.4), radius * randf_range(0.35, 0.6), 0.6, 0.65)
		for i in roundi((5 + radius) * k):
			_emit(StringName("rock_%d" % (i % 2)), Vector3(p.x, g + 0.3, p.z) + _any(0.4), (_any(1.0) + Vector3.UP * 1.3).normalized() * randf_range(6.0, 11.0 + radius), Color.WHITE, randf_range(0.4, 1.5), randf_range(0.5, 0.9), randf_range(-12, 12))
		shock(Vector3(p.x, g + 0.1, p.z), radius * 1.25, Color(1.0, 0.8, 0.6, 0.5), 0.35)
		if fiery:
			Game.arena.scorch(p, radius * 0.8)
	if not quiet:
		Sfx.at("explosion_big" if radius > 7.5 else ("explosion_medium" if radius > 3.8 else "explosion_small"), p)
	Game.cam.shake(clampf(radius * 0.07, 0.1, 0.8), p)


# --- Lines of light -----------------------------------------------------------------------------------------------------------------------

func _make_beams() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 28
	for i in n:
		var u0 := float(i) / n
		var u1 := float(i + 1) / n
		for v: Vector2 in [Vector2(u0, 0), Vector2(u1, 0), Vector2(u1, 1), Vector2(u0, 0), Vector2(u1, 1), Vector2(u0, 1)]:
			st.set_uv(v)
			st.add_vertex(Vector3(v.x, v.y, 0))
	_beam_mm.transform_format = MultiMesh.TRANSFORM_3D
	_beam_mm.use_colors = true
	_beam_mm.mesh = st.commit()
	_beam_mm.instance_count = SEGS
	_beam_mm.visible_instance_count = 0
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = _beam_mm
	var m := _plain("beam")
	m.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	mi.material_override = m
	mi.custom_aabb = AABB(Vector3(-400, -100, -400), Vector3(800, 400, 800))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(mi)


func _process(dt: float) -> void:
	for l in _lamps:
		if l.left > 0.0:
			l.left -= dt
			var k := clampf(l.left / l.secs, 0.0, 1.0)
			l.node.light_energy = l.power * k * k
			if l.left <= 0.0:
				l.node.visible = false
	for w in _warns:
		if w.left > 0.0:
			w.left = w.until - Net.now()
			var k := clampf(1.0 - w.left / w.secs, 0.0, 1.0)
			var on := 1.0 if Settings.on("access/flashes") and k > 0.75 and fmod(w.left * 14.0, 1.0) > 0.5 else 0.0
			w.rim.emission_energy = 1.3 + 1.2 * k + on * 1.5
			w.rim.rotation.y += dt * (0.3 + k * 1.5)
			w.fill.size = Vector3(w.radius * 2.0 * maxf(k, 0.02), w.fill.size.y, w.radius * 2.0 * maxf(k, 0.02))
			w.fill.emission_energy = 0.7 + 0.5 * k + on
			if w.left <= 0.0:
				w.rim.visible = false
				w.fill.visible = false
	var n := 0
	for i in range(_segs.size() - 1, -1, -1):
		var s := _segs[i]
		var k := clampf(s.left / s.secs, 0.0, 1.0)
		s.left -= dt
		_beam_mm.set_instance_transform(n, Transform3D(Basis(s.b - s.a, Vector3(s.width * (0.4 + 0.6 * k), s.jag, s.seed_), Vector3.BACK), s.a))
		_beam_mm.set_instance_color(n, Color(s.col.r, s.col.g, s.col.b, k))
		n += 1
		if s.left <= 0.0:
			_segs.remove_at(i)
	_beam_mm.visible_instance_count = n
