class_name Lamps
extends Node
## Everything on a map that shines, blinks or turns. The models only say where: an empty called "lamp_3_warm" is a warm lamp
## that shines along its own -Z, "dish" goes round, "yaw" and "pitch" look about.

## energy, range, colour, cone (0: all round), how much of it hangs in the air, seconds of one blink (0: burns)
const KINDS: Dictionary[String, Array] = {
	"flood": [34.0, 50.0, Color(0.84, 0.93, 1.0), 36.0, 1.6, 0.0],
	"spot": [16.0, 26.0, Color(1.0, 0.86, 0.62), 24.0, 1.0, 0.0],
	"warm": [5.5, 23.0, Color(1.0, 0.62, 0.28), 0.0, 0.35, 0.0],
	"cool": [5.0, 19.0, Color(0.70, 0.91, 1.0), 0.0, 0.3, 0.0],
	"green": [5.0, 17.0, Color(0.36, 1.0, 0.28), 0.0, 0.6, 0.0],
	"red": [7.0, 14.0, Color(1.0, 0.09, 0.04), 0.0, 0.4, 1.9],
}

class Lamp:
	var light: Light3D
	var energy := 1.0
	var reach := 1.0
	var fades := false
	var blink := 0.0
	var phase := 0.0
	var on := 1.0                          ## 0 while the power is off.

class Eye:
	var yaw: Node3D
	var pitch: Node3D
	var yaw0 := 0.0
	var phase := 0.0

var all: Array[Lamp] = []
var _dishes: Array[Node3D] = []
var _eyes: Array[Eye] = []
var _k := 1.0                              ## Size of the world the lamps stand in.
var _t := 0.0


## Puts light into the lamps of a model and remembers what moves on it.
func take(model: Node3D) -> void:
	for n in model.find_children("lamp_*", "Node3D", true, false):
		var kind := str(n.name).get_slice("_", 2).to_lower()
		if not KINDS.has(kind) or n is MeshInstance3D:
			continue
		var d: Array = KINDS[kind]
		var l: Light3D
		if float(d[3]) > 0.0:
			var s := SpotLight3D.new()
			s.spot_range = d[1]
			s.spot_angle = d[3]
			s.spot_angle_attenuation = 0.8
			s.spot_attenuation = 1.0
			l = s
		else:
			var o := OmniLight3D.new()
			o.omni_range = d[1]
			o.omni_attenuation = 1.0
			l = o
		l.light_color = d[2]
		l.light_energy = d[0]
		l.light_volumetric_fog_energy = d[4]
		l.light_specular = 0.6
		l.shadow_enabled = false
		l.distance_fade_enabled = true
		l.distance_fade_begin = 130.0 if float(d[3]) > 0.0 else 100.0
		l.distance_fade_length = 50.0
		(n as Node3D).add_child(l)
		add(l, float(d[5]))
	for n in model.find_children("dish*", "Node3D", true, false):
		_dishes.append(n)
	for n in model.find_children("yaw*", "Node3D", true, false):
		var e := Eye.new()
		e.yaw = n
		e.pitch = (n as Node3D).find_child("pitch*", true, false) as Node3D
		e.yaw0 = e.yaw.rotation.y
		e.phase = _eyes.size() * 2.1
		_eyes.append(e)


func add(l: Light3D, blink := 0.0) -> void:
	var q := Lamp.new()
	q.light = l
	q.energy = l.light_energy
	q.reach = (l as SpotLight3D).spot_range if l is SpotLight3D else (l as OmniLight3D).omni_range
	q.fades = l.distance_fade_enabled
	q.blink = blink
	q.phase = all.size() * 0.37
	all.append(q)


## Lamps do not shrink with the scenery by themselves.
func shrink(k: float) -> void:
	_k = k
	for q in all:
		if q.light is SpotLight3D:
			(q.light as SpotLight3D).spot_range = q.reach * k
		else:
			(q.light as OmniLight3D).omni_range = q.reach * k
		q.light.distance_fade_enabled = q.fades and k >= 1.0
		_shine(q, 1.0)


func _shine(q: Lamp, much: float) -> void:
	var falls := (q.light as SpotLight3D).spot_attenuation if q.light is SpotLight3D else (q.light as OmniLight3D).omni_attenuation
	q.light.light_energy = q.energy * q.on * much * (pow(_k, falls) if _k < 1.0 else 1.0)


func _process(dt: float) -> void:
	_t += dt
	for q in all:
		if q.blink > 0.0:
			_shine(q, pow(maxf(0.0, sin(TAU * (_t / q.blink + q.phase))), 2.0))
	for d in _dishes:
		d.rotate_y(0.55 * dt)
	for e in _eyes:
		e.yaw.rotation.y = e.yaw0 + sin(_t * 0.33 + e.phase) * 1.15
		if e.pitch:
			e.pitch.rotation.x = 0.30 + sin(_t * 0.21 + e.phase * 1.7) * 0.28
