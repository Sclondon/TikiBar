extends OutsideScene
## Stormy night: a dark heaving sea, rain falling and running down the glass, now and then a soft far lightning glow
## inside the cloud (one slow swell and fade, 9 to 17 s apart; never a flicker).

var _sky: ShaderMaterial
var _fall: StandardMaterial3D
var _glass: StandardMaterial3D
var _wait := 4.0
var _t := 9.0  # seconds since the last one began
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	var lib := (load("res://models/outside_sea.glb") as PackedScene).instantiate()
	_sky = solid("sky_storm", {"drift": Vector2(0.004, 0)})
	part(lib, "sky", _sky)
	part(lib, "sea", solid("sea", {"sea": 1.0, "low": Color("0a1a26"), "high": Color("4d7480"), "haze": Color("5d7d86"),
		"heave": 0.62, "pace": 1.5, "drift": Vector2(0.012, 0.03), "foam": Color("a9c4c8")}))
	part(lib, "islands", solid("outside_bits", {"haze": Color("48636e"), "tint": Color("33444f"), "sway": 0.42, "pace": 2.6}))
	_fall = light("rain_fall", Color(1, 1, 1, 0.34))
	part(lib, "rain_fall", _fall)
	lib.free()
	var windows := (load("res://models/windows.glb") as PackedScene).instantiate()
	_glass = light("rain_glass", Color(1, 1, 1, 0.5))
	part(windows, "glass", _glass)
	windows.free()


func _process(delta: float) -> void:
	_fall.uv1_offset.y = fmod(_fall.uv1_offset.y + delta * 1.7, 1.0)
	_glass.uv1_offset.y = fmod(_glass.uv1_offset.y + delta * 0.045, 1.0)
	_t += delta
	_wait -= delta
	if _wait <= 0.0:
		_wait = _rng.randf_range(9.0, 17.0)
		strike(_rng.randf() * TAU)
	flash = smoothstep(0.0, 0.35, _t) * exp(-maxf(_t - 0.35, 0.0) * 1.8)
	_sky.set_shader_parameter("flash", Color("9db8d8") * (flash * 0.75))


func strike(angle: float) -> void:
	_t = 0.0
	_sky.set_shader_parameter("flash_way", Vector2(sin(angle), cos(angle)))
