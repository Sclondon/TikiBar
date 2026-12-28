extends OutsideScene
## Deep sea: a coral garden under blue water, shafts of light that come and go, two shoals of the user's reef fish.

var _shafts: Array[StandardMaterial3D] = []
var _shoals: Array[MeshInstance3D] = []
var _t := 0.0


func _ready() -> void:
	var lib := (load("res://models/outside_reef.glb") as PackedScene).instantiate()
	var haze := Color("1c7cc4")
	part(lib, "sky_reef", solid("sky_reef", {"drift": Vector2(0.0008, 0)}))
	var reef := solid("outside_bits", {"haze": haze, "tint": Color("c4e2f2"), "sway": 0.13, "pace": 1.0})
	for i in 4:
		part(lib, "reef_%d" % i, reef)
	for id: String in ["a", "b"]:
		var m := light("shaft", Color(1, 1, 1, 0.4))
		_shafts.append(m)
		part(lib, "shafts_" + id, m)
		_shoals.append(mesh("res://models/fish_%s.res" % id, solid("fish", {"haze": haze, "tint": Color("e2f2fa"), "sway": 1.0,
			"pace": 1.3, "along": 0.0})))
	lib.free()


func _process(delta: float) -> void:
	_t += delta
	for i in 2:
		_shafts[i].albedo_color.a = 0.5 + 0.28 * sin(_t * 0.5 + i * PI)
		_shoals[i].rotation.y = fmod(_t * (0.034 if i else -0.045), TAU)
		_shoals[i].position.y = 0.12 * sin(_t * 0.6 + i * 2.0)
