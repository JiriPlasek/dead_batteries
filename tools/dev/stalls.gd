class_name DevStalls
extends Node
## Hang this into any test: says when the picture stood still, how much of that went by before anything was drawn, and what
## the graphics card had to learn meanwhile (canvas, mesh, surface, draw, special).
const MON: Array[int] = [Performance.PIPELINE_COMPILATIONS_CANVAS, Performance.PIPELINE_COMPILATIONS_MESH, Performance.PIPELINE_COMPILATIONS_SURFACE,
	Performance.PIPELINE_COMPILATIONS_DRAW, Performance.PIPELINE_COMPILATIONS_SPECIALIZATION]
var over := 60.0
var note := Callable()                 ## What was going on, for the line it prints.
var _t := 0
var _drawn := 0
var _was: Array[int] = [0, 0, 0, 0, 0]
var _said := ""


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = -1000


func _ready() -> void:
	RenderingServer.frame_pre_draw.connect(func() -> void: _drawn = Time.get_ticks_usec())


func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	var ms := (now - _t) / 1000.0
	var c: Array[int] = []
	for m in MON:
		c.append(int(Performance.get_monitor(m as Performance.Monitor)))
	var learnt: Array[int] = []
	for i in 5:
		learnt.append(c[i] - _was[i])
	var what := str(note.call()) if note.is_valid() else ""
	if _t > 0 and (ms > over or learnt[0] + learnt[2] + learnt[3] > 0):
		print("   %5.0f ms, %4.0f before drawing, learnt %s  %s" % [ms, (_drawn - _t) / 1000.0, learnt, _said])
	_said = what
	_was = c
	_t = now
