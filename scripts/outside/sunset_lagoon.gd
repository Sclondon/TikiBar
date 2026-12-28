extends OutsideScene
## Sunset lagoon: the sun a hand above a quiet sea, palms on small islands, slow lit clouds.


func _ready() -> void:
	var lib := (load("res://models/outside_sea.glb") as PackedScene).instantiate()
	part(lib, "sky", solid("sky_sunset", {"drift": Vector2(0.0011, 0)}))
	part(lib, "sea", solid("sea", {"sea": 1.0, "low": Color("5b4a8c"), "high": Color("ffa56e"), "haze": Color("ffb866"),
		"heave": 0.07, "pace": 0.8, "drift": Vector2(0.006, 0.02), "foam": Color("604030")}))
	part(lib, "islands", solid("outside_bits", {"haze": Color("ff9f5e"), "tint": Color("ffd9c4"), "sway": 0.13, "pace": 0.8}))
	part(lib, "sun_glow", light("halo", Color(1.0, 0.62, 0.28, 0.42)))
	lib.free()
