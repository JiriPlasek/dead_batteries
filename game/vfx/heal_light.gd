class_name HealLight
extends Node3D
## The awning of an ice cream van, as light on the ground round Mr Drippy: whoever stands in it gets better. What is drawn is
## what counts. It is faint while nobody needs it, and bright for a moment with every whole point of health it has given.

const PICTURE := preload("res://assets/fx/heal_area.png")
const GLOW := preload("res://assets/fx/heal_glow.png")
const EDGE := 0.97                     ## Where in the picture the edge is.

var car: Car
var always := false                    ## Behind the loading screen it is on, whatever happens.
var _area := Decal.new()
var _lamp := OmniLight3D.new()
var _on := 0.0
var _busy := 0.0
var _pulse := 0.0
var _served := 0.0


static func make(c: Car) -> HealLight:
	var l := HealLight.new()
	l.name = "HealLight"
	l.car = c
	return l


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var wide := Habits.REACH * 2.0 / EDGE
	_area.size = Vector3(wide, Habits.HIGH * 2.0, wide)
	_area.texture_albedo = PICTURE
	_area.texture_emission = GLOW
	_area.cull_mask = 1
	_area.normal_fade = 0.3
	_area.upper_fade = 0.02
	_area.lower_fade = 0.02
	_area.top_level = true
	_area.visible = false
	add_child(_area)
	_lamp.light_color = Habits.COL
	_lamp.omni_range = 9.0
	_lamp.light_energy = 0.0
	_lamp.light_specular = 0.2
	_lamp.top_level = true
	_lamp.visible = false
	add_child(_lamp)


## How much of it can be seen, 0 to 1.
func shown() -> float:
	return _on


func reaches() -> float:
	return _area.size.x * 0.5 * EDGE


func _process(dt: float) -> void:
	var works := always or Habits.is_van(car)
	_on = move_toward(_on, 1.0 if works else 0.0, dt * 2.5)
	_area.visible = _on > 0.0
	_lamp.visible = _on > 0.0
	if _on <= 0.0:
		return
	var now := Net.now()
	var habits := Game.run.habits
	var last := float(habits.served.get(car.slot, -99.0))
	if last > _served:
		_served = last
		_pulse = 1.0
	_pulse = maxf(0.0, _pulse - dt * 1.4)
	_busy = move_toward(_busy, 1.0 if now - float(habits.busy.get(car.slot, -99.0)) < 1.0 or always else 0.0, dt * 1.5)
	var at := car.get_global_transform_interpolated().origin
	_area.global_transform = Transform3D(Basis(Vector3.UP, fmod(now * 0.1, TAU)), at)
	_area.albedo_mix = _on * lerpf(0.20, 0.62, _busy) + 0.25 * _pulse * _on
	_area.emission_energy = _on * (lerpf(0.04, 0.16, _busy) + 0.30 * _pulse)
	_lamp.global_position = at + Vector3.UP * 2.6
	_lamp.light_energy = _on * (0.25 + 0.5 * _busy + 1.6 * _pulse)
