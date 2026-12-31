extends Node
## Which different shaders does the game make the graphics card learn? Every one costs time at the start (about 30 ms) and
## when it is first drawn, so materials that only differ in a switch nobody needs should not differ.
##   tools/dev/run.sh -t 120 tools/dev/shaders.gd --full
var _seen := {}
var _found := {}          ## what makes it different: [examples]
var _todo: Array[Array] = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	while not Game.main.menu.visible:
		await get_tree().process_frame
	_push(get_tree().root, "")
	for c: Dictionary in ProjectSettings.get_global_class_list():
		var s := load(str(c.path)) as Script
		for p in s.get_property_list():
			if int(p.usage) & PROPERTY_USAGE_SCRIPT_VARIABLE:
				_look(s.get(str(p.name)), str(c["class"]) + "." + str(p.name))
	while not _todo.is_empty():
		var t: Array = _todo.pop_back()
		_open(t[0] as Object, str(t[1]))
	var keys := _found.keys()
	keys.sort()
	for k: String in keys:
		var e: Array = _found[k]
		print("%s\n      %d: %s" % [k, e.size(), ", ".join(PackedStringArray(e.slice(0, 4)))])
	print("%d different shaders on %d objects" % [_found.size(), _seen.size()])
	get_tree().quit()


func _push(o: Object, from: String) -> void:
	if o != null and is_instance_valid(o) and not _seen.has(o.get_instance_id()):
		_seen[o.get_instance_id()] = true
		_todo.append([o, from])


func _look(v: Variant, from: String) -> void:
	match typeof(v):
		TYPE_OBJECT:
			_push(v as Object, from)
		TYPE_ARRAY:
			for x: Variant in v as Array:
				_look(x, from)
		TYPE_DICTIONARY:
			for k: Variant in v as Dictionary:
				_look((v as Dictionary)[k], from + "." + str(k).left(20))


func _open(o: Object, from: String) -> void:
	var res := o as Resource
	if res != null and res.resource_path != "":
		from = res.resource_path.replace("res://", "").right(60)
	var node := o as Node
	if node != null:
		from = str(node.name) if from == "" or not node.name.begins_with("@") else from
		for c in node.get_children(true):
			_push(c, from + "/" + str(c.name) if not str(c.name).begins_with("@") else from)
	if o is Texture or o is Animation or o is AudioStream or o is Shape3D or o is Font:
		return
	var m := o as Material
	if m != null:
		_material(m, from)
	for p in o.get_property_list():
		var t := int(p.type)
		if t == TYPE_OBJECT or t == TYPE_ARRAY or t == TYPE_DICTIONARY:
			if str(p.name) not in ["owner", "multiplayer", "script", "draw_pass_2", "draw_pass_3", "draw_pass_4"]:
				_look(o.get(str(p.name)), from)
	var mesh := o as Mesh
	if mesh != null:
		for i in mesh.get_surface_count():
			_push(mesh.surface_get_material(i), from)


func _material(m: Material, from: String) -> void:
	var key := ""
	if m is ShaderMaterial:
		var s := (m as ShaderMaterial).shader
		key = "own: " + ((s.resource_path if s.resource_path != "" else "made in code %d" % s.code.hash()) if s != null else "none")
	elif m is BaseMaterial3D:
		var b := m as BaseMaterial3D
		var d: BaseMaterial3D = StandardMaterial3D.new()
		if m is ORMMaterial3D:
			d = ORMMaterial3D.new()
			key = "orm "
		for p: String in ["texture_filter", "detail_uv_layer", "transparency", "alpha_antialiasing_mode", "shading_mode", "blend_mode", "depth_draw_mode", "no_depth_test", "depth_test", "cull_mode", "diffuse_mode",
				"specular_mode", "billboard_mode", "detail_blend_mode", "roughness_texture_channel", "metallic_texture_channel", "ao_texture_channel", "refraction_texture_channel", "emission_operator", "distance_fade_mode", "heightmap_deep_parallax", "grow", "proximity_fade_enabled",
				"emission_enabled", "normal_enabled", "rim_enabled", "clearcoat_enabled", "anisotropy_enabled", "ao_enabled", "heightmap_enabled", "subsurf_scatter_enabled", "backlight_enabled", "refraction_enabled", "detail_enabled", "bent_normal_enabled",
				"vertex_color_use_as_albedo", "vertex_color_is_srgb", "uv1_triplanar", "uv2_triplanar", "uv1_world_triplanar", "ao_on_uv2", "emission_on_uv2", "albedo_texture_force_srgb", "disable_receive_shadows", "disable_ambient_light", "disable_fog", "use_point_size",
				"fixed_size", "billboard_keep_scale", "particles_anim_loop", "texture_repeat", "shadow_to_opacity", "heightmap_flip_tangent", "specular_as_opacity", "albedo_texture_msdf", "disable_specular_occlusion", "use_z_clip_scale", "use_fov_override"]:
			var a: Variant = b.get(p)
			if a != null and a != d.get(p):
				key += "%s=%s " % [p, a]
	else:
		return
	if not _found.has(key):
		_found[key] = []
	if from not in (_found[key] as Array):
		(_found[key] as Array).append(from)
