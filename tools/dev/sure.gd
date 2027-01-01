extends Node
## Pressing a button that asks "sure?", then leaving the menu before it has changed its mind back. Must not say anything about a
## freed lambda capture. sh tools/dev/run.sh -t 60 tools/dev/sure.gd --full

func _ready() -> void:
	await get_tree().create_timer(2.0).timeout
	var m: Menu = Game.main.menu
	for how: String in ["gone", "stays"]:
		m.open(Menu.V.MAIN)
		m._choice_sure("LEAVE", "SURE?", func() -> void: pass)
		var b: Button = null
		for c: Node in m.find_children("*", "Button", true, false):
			if (c as Button).text == "LEAVE":
				b = c as Button
		b.pressed.emit()
		print("SURE ", how, ": asks ", b.text == "SURE?")
		if how == "gone":
			b.free()
		await get_tree().create_timer(4.6).timeout
		if how == "stays":
			print("SURE stays: back to the first words ", b.text == "LEAVE")
	get_tree().quit()
