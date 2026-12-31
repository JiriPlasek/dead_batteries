class_name Groove
extends RefCounted
## What Dustin's music is doing, in bars and beats on the clock everybody shares. It only reads the score
## (audio/dustin_score.gd) and never touches it. Bars and beats are counted from 0 since the track began and go on counting:
## where the track loops is folded in here, so nobody else has to think about it.

const BEATS := 4                       ## In a bar.

var phase := 0                         ## Which of the three tracks. 0: none yet.
var started := 0.0
var bpm := 172.0
var beat := 60.0 / 172.0               ## Seconds.
var _from := 0                         ## The loop, in bars: from this one...
var _to := 1 << 30                     ## ...up to this one, which is the first one again.
var _parts: Array[Array] = []          ## [first bar, "drop"], in order.
var _kicks := ""


static func of(phase_: int, started_: float) -> Groove:
	var g := Groove.new()
	g.phase = phase_
	g.started = started_
	var j := Sfx.music_info("dustin_%d" % phase_)
	if j.is_empty():
		g.bpm = [172.0, 184.0, 198.0][clampi(phase_ - 1, 0, 2)]
		g.beat = 60.0 / g.bpm
		return g
	g.bpm = float(j["bpm"])
	g.beat = 60.0 / g.bpm
	var bar := g.beat * BEATS
	g._from = roundi(float(j["loop_start"]) / bar)
	g._to = maxi(roundi(float(j["loop_end"]) / bar), g._from + 1)
	for s: Array in j["sections"]:
		g._parts.append([int(s[0]) - 1, str(s[1])])
	g._kicks = str(j["kicks"])
	return g


## Beats since the track began.
func at(now: float) -> float:
	return (now - started) / beat


func when(beats: float) -> float:
	return started + beats * beat


## The bar in the file that is heard as the n-th one.
func fold(n: int) -> int:
	return n if n < _to else _from + (n - _from) % (_to - _from)


## "intro", "build", "drop" or "break".
func part(n: int) -> String:
	var f := fold(n)
	var out := "drop"
	for p in _parts:
		if f >= int(p[0]):
			out = p[1]
	return out


## How many bars are left of that part, this one included.
func left(n: int) -> int:
	var f := fold(n)
	for p in _parts:
		if int(p[0]) > f:
			return int(p[0]) - f
	return mini(_to - f, 64)


## Is there a kick on this beat?
func kick(b: int) -> bool:
	if b < 0:
		return false
	if _kicks == "":
		return true
	@warning_ignore("integer_division")
	var i := fold(b / BEATS) * BEATS + b % BEATS
	return i < _kicks.length() and _kicks[i] == "x"
