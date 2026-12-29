class_name BarRoom
extends Node3D
## The round room: the ring counter, the bottle tower, canopy and portholes from tiki_room.glb, with everything that is
## a model of its own (totems, jukebox, palms, bottles) set on that model's marked places, and the lights.
## Swap a stand-in by replacing its .glb; add more things at the places `places("place_hang_")` and so on give.

const BOTTLES_PER_BAY := 7  # between two canopy posts, on each shelf
const BOTTLE_SCALE := 1.15
const CANOPY_LAYER := 4  # the light over the bottles passes it by: lit from so near, the straw outshone the hologram
const TOTEM_LAYER := 2  # only the totems are on it, for the one light meant for them
const BACKLIT_LAYER := 8  # only the drinks on the counter are on it, for the one light that comes from behind them
## Which of the eight totems glow (false = the plain wood). Places go round from the back; k and k + 4 are the same carving:
## 0 the snarler, 1 the shouter, 2 the dreamer, 3 the grinner.
const TOTEM_GLOWS := [true, true, true, true, true, true, true, true]

var outside: OutsideView
var hologram: Node3D  # stand a hologram here: clear for 0.8 m up and 0.9 m across
var drink_places: Array[Vector3] = []
var roof: OmniLight3D  # the light up in the roof, and the one straight down: the moods set them (moods.gd)
var high: DirectionalLight3D
var behind: OmniLight3D  # the backlight on what light cannot pass through: mugs, fruit, straws
var veil: MeshInstance3D  # the portholes' glass clouded over, for a moment, while the view behind it changes
var faces: OmniLight3D  # low and warm on the totems alone: stands in for the lamps at their feet when those are off
var lamps: Array[OmniLight3D] = []  # the lantern lights and the light over the tower; main.gd flickers them

var _model: Node3D
var _barware: Node3D
var _carvings: Array[MeshInstance3D] = []  # the eight totems, by place
var _bays: Array[MeshInstance3D] = []  # the tower's bottles, a bay each


func _init() -> void:
	_model = (load("res://models/tiki_room.glb") as PackedScene).instantiate()
	add_child(_model)
	Looks.dress(_model)
	_cast_only(_model, "carved koa")  # the counter shades the floor (or drinks' shadows would fall through it)
	for p in places("drink_"):
		drink_places.append(p.origin)
	outside = OutsideView.new()
	add_child(outside)
	_windows()
	for n in _fixed("canopy").find_children("*", "MeshInstance3D", true, false):
		(n as MeshInstance3D).layers = CANOPY_LAYER
	_barware = _fixed("barware")
	_fixed("garnish_bar")
	_fixed("bar_glow")  # the counter's backlight and the light that spills from it (tools/build_bar_glow.py)
	_furnish()
	_totems()
	_jukebox()
	_bottles()
	_lights()


## Every marked place whose name starts with `prefix`, in order, turned the way its thing should face (+Z out).
func places(prefix: String) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	var i := 0
	while true:
		var n := _model.find_child(prefix + (("%02d" if prefix == "drink_" else "%d") % i), true, false) as Node3D
		if n == null:
			return out
		out.append(n.transform)
		i += 1
	return out


## Every loose thing and where it goes, melted into one mesh a material for each quarter of the room, so what is
## behind the camera is not drawn. Models: decor.glb (tools/build_decor.py). Places come from tiki_room.glb.
func _furnish() -> void:
	var lib := (load("res://models/decor.glb") as PackedScene).instantiate() as Node3D
	var quarters := [[], [], [], []]
	var put := func(id: String, angle: float, r: float, y: float, turn: float, size: float) -> void:
		# turn 0 faces the middle of the room; the booth is built round the middle, so it is only turned
		var at := Vector3(sin(angle) * r, y, cos(angle) * r)
		var b := Basis(Vector3.UP, angle + turn + (0.0 if r == 0.0 else PI)).scaled(Vector3.ONE * size)
		var q := int(floor(fposmod(angle, TAU) / (TAU / 4)))
		(quarters[q] as Array).append([lib.find_child("decor_" + id, true, false), Transform3D(b, at)])
	const FLOATS := ["float_blue", "float_red", "float_green", "float_amber"]
	for k in 8:
		var slot := PI + k * TAU / 8  # a totem stands here, on the wall
		var hole := slot + TAU / 16  # and a porthole, with its booth, here
		var s := 1.0 if k % 2 else -1.0  # which side of the totem the palm stands (as place_palm_ in the room)
		put.call("booth", hole, 0.0, 0.0, 0.0, 1.0)
		put.call("pool", hole, 8.2, 0.762, 0.0, 0.42)
		# in the planter between two bays, beside the totem: a palm one side, a lantern, a smaller palm or a drum the other
		put.call("palm_a", slot + s * 0.13, 8.95, 0.42, 0.0, 0.76)  # small enough to leave the totem's face clear
		put.call(["floor_lantern", "palm_b", "floor_lantern", "drum"][k % 4], slot - s * (0.112 if k % 4 != 1 else 0.125), 8.8, 0.45, 0.6, 1.0 if k % 4 != 1 else 0.62)
		put.call("panel", slot - s * 0.16, 9.67, 2.6, 0.0, 1.0)
		put.call("net", slot + s * 0.16, 9.6, 4.1, 0.0, 0.72)
		put.call("barrel", slot + s * 0.15, 8.2, 5.4, 0.0, 1.0)
		put.call(FLOATS[k % 4], slot - s * 0.13, 8.1, 5.4, 0.0, 1.15)
		put.call(FLOATS[(k + 1) % 4], slot - s * 0.185, 8.5, 5.3, 0.0, 1.0)
		for c in [[-1.5, 1.95, "shell_cream", 0.25], [1.5, 2.05, "shell_pink", -0.2], [1.38, 3.55, "shell_cream", 0.1]]:
			put.call(c[2], hole + c[0] / 9.65, 9.66, c[1], 0.0, 1.0)
		# the floor between: mats in front of the booths, lamp light between them
		put.call("mat" if k % 2 else "mat_round", hole, 6.2, 0.0, 0.0, 1.0)
		put.call("pool", slot, 5.6, 0.028, 0.0, 2.3)
		put.call("pool", hole, 6.9, 0.03, 0.0, 1.5)
		put.call("puffer" if k % 2 else "globe", slot + TAU / 16, 2.1, 4.0 if k % 2 else 3.92, PI, 0.8)
	for p in places("place_stool_"):
		put.call("stool", atan2(p.origin.x, p.origin.z), 3.4, 0.0, 0.0, 1.0)
	var lights := (load("res://models/totem_uplight.glb") as PackedScene).instantiate() as Node3D
	var feet := places("place_totem_")
	for k in feet.size():  # two lamps in the soil at each totem's foot
		(quarters[int(floor(fposmod(PI + k * TAU / 8, TAU) / (TAU / 4)))] as Array).append([lights, feet[k]])
	for q in 4:
		var m := Looks.melt(quarters[q])
		m.name = "decor_%d" % q
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(m)
	lib.free()
	lights.free()


## A model built round the room's middle, as it is.
func _fixed(model: String) -> Node3D:
	var n := (load("res://models/%s.glb" % model) as PackedScene).instantiate() as Node3D
	n.name = model
	add_child(n)
	Looks.dress(n)
	_cast_only(n, "none")
	return n


## Four carved totems, each twice: across the room from itself. Each place is a mesh of its own, glowing or plain wood.
func _totems() -> void:
	var at := places("place_totem_")
	for k in at.size():
		var n := (load("res://models/totem_%s.glb" % "abcd"[k % 4]) as PackedScene).instantiate() as Node3D
		var m := Looks.melt([[n, at[k]]])
		n.free()
		m.name = "totem_%d" % k
		m.layers = 1 | TOTEM_LAYER
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(m)
		_carvings.append(m)
		glow_totem(k, TOTEM_GLOWS[k])


## Has the totem at place k (0..7) glow, or be the plain wood.
func glow_totem(k: int, on: bool) -> void:
	_carvings[k].set_surface_override_material(0, Looks.carved("totem_lit" if on else "totem"))


func totem_glows(k: int) -> bool:
	return _carvings[k].get_surface_override_material(0) == Looks.carved("totem_lit")


## The daylight in the portholes and under them, and the veil on their glass.
func _windows() -> void:
	var w := (load("res://models/windows.glb") as PackedScene).instantiate()
	for pair: Array in [["daylight", "daylight"], ["glass", "veil"]]:
		var mi := MeshInstance3D.new()
		mi.mesh = (w.find_child(pair[0], true, false) as MeshInstance3D).mesh
		mi.material_override = Looks.named(pair[1])
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.name = pair[1]
		add_child(mi)
		veil = mi
	w.free()


func _jukebox() -> void:
	var j := (load("res://models/jukebox_carved.glb") as PackedScene).instantiate() as Node3D
	j.name = "jukebox"
	j.transform = places_one("place_jukebox")
	add_child(j)
	Looks.dress(j)
	_cast_only(j, "")
	hologram = j.find_child("hologram", true, false) as Node3D


func _cast_only(root: Node, look: String) -> void:
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var mat := mi.mesh.surface_get_material(0)
		if look == "" or mat == null or not (mat.resource_name in look.split(" ")):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func places_one(id: String) -> Transform3D:
	return (_model.find_child(id, true, false) as Node3D).transform


func _bottles() -> void:
	var lib := (load("res://models/bottles.glb") as PackedScene).instantiate() as Node3D
	var kinds := lib.find_children("bottle_*", "MeshInstance3D", true, false)
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	var deck: Array = []
	var bays := [[], [], [], []]
	for shelf in places("bottles_"):
		var r := shelf.origin.x
		for bay in 4:
			for i in BOTTLES_PER_BAY:
				if deck.is_empty():  # every kind once before any comes round again
					deck = range(kinds.size())
					for k in range(deck.size() - 1, 0, -1):
						var o := rng.randi_range(0, k)
						var hold: int = deck[k]
						deck[k] = deck[o]
						deck[o] = hold
				var a := bay * TAU / 4 + deg_to_rad(lerpf(-35.0, 35.0, float(i) / (BOTTLES_PER_BAY - 1)))
				a += rng.randf_range(-0.012, 0.012)
				var b := Basis(Vector3.UP, a + rng.randf_range(-0.25, 0.25)).scaled(Vector3.ONE * BOTTLE_SCALE)
				var kind := kinds[deck.pop_back()] as MeshInstance3D
				(bays[bay] as Array).append([kind, Transform3D(b, Vector3(sin(a) * r, shelf.origin.y, cos(a) * r))])
	var items := []
	for n in 4:  # the bartender's speed rails
		var rail := _barware.find_child("rail_%d" % n, true, false) as Node3D
		for i in 6:
			var kind := kinds[(n * 6 + i * 5) % kinds.size()] as MeshInstance3D
			var b := Basis(Vector3.UP, rng.randf_range(-0.3, 0.3))
			items.append([kind, rail.transform * Transform3D(b, Vector3((i - 2.5) * 0.105, 0, 0))])
	for i in 5:
		var m := Looks.melt(bays[i] if i < 4 else items)
		m.name = "bottles_%d" % i
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(m)
		if i < 4:
			_bays.append(m)
	lib.free()


## The bay of bottles straight behind the lit tower is never seen from outside the ring, so it is not drawn.
func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var from := atan2(cam.global_position.x, cam.global_position.z)
	var outside_ring := Vector2(cam.global_position.x, cam.global_position.z).length() > 2.4
	for i in _bays.size():
		_bays[i].visible = not outside_ring or absf(wrapf(i * TAU / 4 - from, -PI, PI)) < deg_to_rad(158.0)


func _lights() -> void:
	# over the tower: throws every drink's shadow outward, the same from all sides, so only this one needs shadows
	var top := _lamp(Vector3(0, 4.3, 0), Color("ffc890"), 8.0, 1.3)
	top.shadow_enabled = true
	top.shadow_blur = 1.5
	top.light_cull_mask &= ~CANOPY_LAYER
	for p in places("lamp_"):
		_lamp(p.origin, Color("ffc08a"), 7.5, 1.5)
	roof = OmniLight3D.new()  # up in the roof, for the walls and ceiling
	roof.omni_range = 15.0
	roof.omni_attenuation = 0.8
	roof.position = Vector3(0, 5.6, 0)
	add_child(roof)
	# low in the middle and warm, seen by nothing but the totems: as from the floor lanterns, up over every face
	faces = OmniLight3D.new()
	faces.light_color = Color("ffa050")
	set_faces()
	faces.omni_range = 12.0
	faces.omni_attenuation = 0.4
	faces.light_cull_mask = TOTEM_LAYER
	faces.position = Vector3(0, 0.5, 0)
	add_child(faces)
	behind = OmniLight3D.new()  # in the middle, a little above the counter: it reaches every drink from behind
	behind.omni_range = 5.0
	behind.omni_attenuation = 0.5
	behind.light_cull_mask = BACKLIT_LAYER
	behind.position = Vector3(0, 2.1, 0)
	add_child(behind)
	high = DirectionalLight3D.new()  # straight down, as from the roof's lanterns: the thatch's outer side, palms, seating
	high.rotation_degrees = Vector3(-90, 0, 0)
	add_child(high)


## The old warm light on the totems gives way as the lamps at their feet come up.
func set_faces() -> void:
	faces.light_energy = 2.2 * clampf(1.0 - Looks.uplight, 0.0, 1.0)
	faces.visible = faces.light_energy > 0.0


func _lamp(at: Vector3, tint: Color, reach: float, share: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.light_color = tint
	l.omni_range = reach
	l.omni_attenuation = 1.2
	l.position = at
	l.set_meta("share", share)
	add_child(l)
	lamps.append(l)
	return l
