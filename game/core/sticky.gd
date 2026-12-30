class_name Sticky
## Windows offers to make Shift and Ctrl stick after Shift was pressed five times, and nitro is on Shift. We only look
## whether that can happen and say so; switching it off is up to the person, on a page of Windows' own settings.

const KEY := "HKCU\\Control Panel\\Accessibility\\StickyKeys"
const ON := 1
const ASKS := 4                        ## Five times Shift brings up the question.

static var flags := 0
static var _task := -1


## Reads it on the side; takes a moment, so ask early.
static func look() -> void:
	if OS.get_name() != "Windows" or (_task >= 0 and not WorkerThreadPool.is_task_completed(_task)):
		return
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
	_task = WorkerThreadPool.add_task(_read)


static func _read() -> void:
	var out: Array = []
	if OS.execute("reg", ["query", KEY, "/v", "Flags"], out) != 0 or out.is_empty():
		return
	for line: String in str(out[0]).split("\n"):
		var i := line.find("REG_SZ")
		if i >= 0:
			flags = int(line.substr(i + 6).strip_edges())


static func finish() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


## A few words and a button, or null when there is nothing to say.
static func notice() -> Control:
	var uses := Inputs.DEFS.keys().any(func(a: StringName) -> bool: return a in [&"boost", &"slide"] and Inputs.label(a) in ["Shift", "Ctrl"])
	if Inputs.using_pad or not uses or flags & (ON | ASKS) == 0:
		return null
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 6)
	var l := Look.label("Sticky Keys are on in Windows: Shift and Ctrl stay pressed, so nitro and drift will not let go." if flags & ON else
		"Shift five times in a row makes Windows ask about Sticky Keys, usually when it hurts most.", 22, Look.AMBER)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 620
	box.add_child(l)
	var b := Look.button("WHERE WINDOWS KEEPS THE SWITCH", func() -> void: OS.shell_open("ms-settings:easeofaccess-keyboard"), 22)
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	box.add_child(b)
	return box
