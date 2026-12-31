extends Node
## Dale takes everybody's picture for the wall: straight into the face, with the flash on. tools/board_pictures.py makes
## prints of them, for the card of the best driver and the board.
##   tools/dev/run.sh -r 1200x1200 tools/dev/faces.gd --by-hand [--only=ron,pat]

const LOOK: Dictionary[String, Array] = {        ## Grin, angry, eyes shut (below nothing: wide open), and how bright the flash is.
	"ron": [0.45, 0.0, -0.22, 0.85], "denise": [0.0, 0.30, -0.22, 0.75], "father_mike": [0.8, 0.0, -0.12, 0.7], "kev": [1.0, 0.0, -0.12, 0.75],
	"svetlana": [0.0, 0.35, -0.10, 0.7], "terry": [0.3, 0.0, -0.40, 0.85], "marcus": [0.55, 0.0, -0.12, 1.5], "pat": [0.7, 0.3, -0.10, 0.7], "dale": [0.0, 0.25, -0.22, 0.8]}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var m := Game.main
	var out := ProjectSettings.globalize_path("res://").path_join("../.cache/faces_raw/")
	DirAccess.make_dir_recursive_absolute(out)
	m.arena.open(0)
	Game.room.enter()
	Settings._v["video/dof"] = true
	Game.room.noises.on(false)
	var only := App.opt("only").split(",", false)
	var ids := Content.human_ids()
	ids.append("dale")
	for id in ids:
		if not only.is_empty() and not id in only:
			continue
		var p := Person.make(id)
		Game.room.add_child(p)
		Game.crew._shadows(p)
		# In front of the shelves, where the light from the table does not reach.
		p.position = Vector3(1.2, 0.0, -4.6)
		p.rotation.y = PI
		p.play("idle_stand", 0.0, 1.0, 0.6)
		var l: Array = LOOK[id]
		p.feel("grin", l[0])
		p.feel("angry", l[1])
		p.alive = false
		p.feel("blink", l[2])
		await get_tree().create_timer(1.2).timeout
		var head := p.spot("Head")
		var tall := head.y
		var eye := Vector3(head.x + 0.10, tall + 0.10, head.z + 1.45)
		var to := Vector3(head.x, tall + 0.035, head.z)
		p.look_to = eye
		p.look_w = 0.9
		Game.room.cam.go(RoomCam.View.of(eye, to, 20.0, eye.distance_to(to)), 0.0)
		Game.room.cam.sway = 0.0
		Game.room.spotlight(eye + Vector3(-0.22, 0.20, 0.05), to, l[3], 0.3)
		await get_tree().create_timer(1.6).timeout
		p.rate = 0.0
		await App.shot(out + id + ".png")
		p.queue_free()
		await get_tree().process_frame
	get_tree().quit()
