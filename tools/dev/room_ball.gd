extends Node
## What a polished thing sees that is held up on the open floor of the room: all the way round, as six squares. Nothing in
## the room reflects by itself, so the cup brings this picture along (game/room/silver.gdshader).
##   tools/dev/run.sh -t 60 -r 640x360 tools/dev/room_ball.gd && .cache/venv/Scripts/python.exe tools/board_pictures.py ball
## Another place, in the light the room has when nobody has won anything yet, for what stands there (game/room/trophies.gd):
##   tools/dev/run.sh -t 60 -r 640x360 tools/dev/room_ball.gd --at=0.6,1.05,3.59 && ... tools/board_pictures.py ball=trophy_ball
const SIDE := 512


func _ready() -> void:
	Game.arena.open(0)
	var room := Game.room
	Game.crew.open_shop()
	room.enter()
	if not App.has("at"):
		room.dim(1, 0.55)
		room.dim(2, 0.40)
	var env := room.env.duplicate() as Environment
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1.0
	env.adjustment_enabled = false
	env.glow_enabled = false
	env.volumetric_fog_enabled = false
	env.ssao_enabled = false
	env.ssil_enabled = false
	var v := SubViewport.new()
	v.size = Vector2i(SIDE, SIDE)
	v.use_hdr_2d = true
	v.world_3d = get_viewport().world_3d
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(v)
	var cam := Camera3D.new()
	cam.fov = 90.0
	cam.near = 0.05
	cam.environment = env
	v.add_child(cam)
	cam.current = true
	var at := Finale.SPOT + Vector3(0, 2.0, 0)
	if App.has("at"):
		var a := App.opt("at").split_floats(",")
		at = Vector3(a[0], a[1], a[2])
	var ways: Array[Array] = [[Vector3.RIGHT, Vector3.UP], [Vector3.LEFT, Vector3.UP], [Vector3.UP, Vector3.BACK], [Vector3.DOWN, Vector3.FORWARD], [Vector3.BACK, Vector3.UP], [Vector3.FORWARD, Vector3.UP]]
	for i in 6:
		cam.look_at_from_position(at, at + (ways[i][0] as Vector3), ways[i][1])
		for f in 30:
			await get_tree().process_frame
		var img := v.get_texture().get_image()
		img.convert(Image.FORMAT_RGBH)
		var f := FileAccess.open(ProjectSettings.globalize_path("res://").path_join("../.cache/ball_%d.raw" % i), FileAccess.WRITE)
		f.store_buffer(img.get_data())
		print("side %d: %s, right %s, up %s" % [i, img.get_size(), cam.global_basis.x, cam.global_basis.y])
	get_tree().quit()
