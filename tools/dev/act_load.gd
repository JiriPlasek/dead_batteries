extends Node
## Opens one act after the other and lets everything turn up that lives there, so that the engine's own list says which files
## each act fetches. Used by tools/dev/first_load.sh.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	while not Game.main.menu.visible:
		await get_tree().process_frame
	var arena := Game.arena
	for k: int in range(1, Content.ACTS_BUILT) + [0]:
		await _some(3)
		print("== act %s" % Content.ACTS[k]["id"])
		arena.open(k)
		arena.horde.calm = true
		var at := Vector3(0, arena.map.data.height(0, 0), 0)
		for e in Content.enemy_list:
			if e.act == k and HordeView.has_look(e):
				for i in e.models.size():
					arena.horde.spawn(e.id, at + Vector3(i * 2.0, 0, 0), false)
		await _some(20)
		arena.horde.clear()
		arena.horde.calm = false
	print("== end")
	await _some(3)
	get_tree().quit()


func _some(n: int) -> void:
	for i in n:
		await get_tree().process_frame
