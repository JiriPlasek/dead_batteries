extends Node
## Lines the enemies up for a photograph.  --ids=shambler,sprinter  --name=zoo --state=walk|burn|freeze|hurt|gone
const OUT := "C:/github/personal/dead_batteries/shots/dev/"


func _ready() -> void:
	Net.host(false)
	var a := Game.arena
	a.open(int(App.opt("act", "0")))
	var h := Game.horde
	var ids: PackedStringArray = App.opt("ids", "shambler,sprinter,bloater,gunhand,dynamite_dan,sheriff").split(",")
	var at := Vector3(-70, 0, 14)
	at.y = a.map.data.height(at.x, at.z)
	var c := a.cars.spawn(0, Build.start("repo"), Transform3D(Basis(Vector3.UP, PI), at + Vector3(0, 1, 60)))
	c.safe = 1e9
	h.calm = true
	a.cam.locked = true
	a.cam.current = true
	a.cam.fov = 40.0
	var i := 0
	var list: Array[Foe] = []
	for id in ids:
		for k in int(App.opt("each", "2")):
			var p := at + Vector3((i - ids.size()) * 1.6, 0, 0)
			var f := h.spawn(id, p, false)
			if f:
				list.append(f)
				f.yaw = PI
			i += 1
	var mid := at + Vector3(-0.8, 1.0, 0)
	var dist := float(App.opt("dist", "11"))
	for t in 150:
		await get_tree().process_frame
		for f in list:
			if App.opt("state") == "hurt":
				f.hp = f.max_hp * 0.2
	a.cam.look_at_from_position(mid + Vector3(1.0, 1.0, dist), mid)
	for n in 3:
		for t in 18:
			await get_tree().process_frame
		await App.shot(OUT + "%s_%d.jpg" % [App.opt("name", "zoo"), n])
	for f in list:
		print(f.def.id, " state ", f.state, " pos ", f.show, " frame data ", f.top())
	get_tree().quit()
