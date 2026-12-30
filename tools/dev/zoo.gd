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
	var spots := {}
	var hold := func() -> void:
		for f: Foe in spots:
			if f.alive:
				f.pos = spots[f]
				f.vel = Vector3.ZERO
				if f.state != Foe.S.MOVE and not App.has("free"):
					f.state = Foe.S.MOVE
				f.t = 9.0
				f.yaw = PI + float(App.opt("turn", "0"))
	for id in ids:
		for k in int(App.opt("each", "2")):
			var p := at + Vector3((i - ids.size()) * 1.6, 0, 0)
			p.y = a.map.data.height(p.x, p.z)
			var f := h.spawn(id, p, App.has("elite"))
			if f:
				list.append(f)
				f.yaw = PI
				f.state = Foe.S.MOVE
				f.t = 9.0
				spots[f] = p
			i += 1
	var mid := at + Vector3(-0.8, 1.0, 0)
	var dist := float(App.opt("dist", "11"))
	for t in 150:
		await get_tree().process_frame
		hold.call()
		for f in list:
			if App.opt("state") == "hurt":
				f.hp = f.max_hp * 0.2
	a.cam.look_at_from_position(mid + Vector3(1.0, 1.0, dist), mid)
	for n in 3:
		for t in 18:
			await get_tree().process_frame
			hold.call()
		await App.shot(OUT + "%s_%d.jpg" % [App.opt("name", "zoo"), n])
	for f in list:
		print(f.def.id, " state ", f.state, " pos ", f.show, " frame data ", f.top())
	get_tree().quit()
