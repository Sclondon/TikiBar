class_name BarRoom
extends Node3D
## The round room: the ring counter, the bottle tower, canopy and portholes from tiki_room.glb, with everything that is
## a model of its own (totems, jukebox, palms, bottles) set on that model's marked places, and the lights.
## Swap a stand-in by replacing its .glb; add more things at the places `places("place_hang_")` and so on give.

const BOTTLES_PER_BAY := 7  # between two canopy posts, on each shelf
const BOTTLE_SCALE := 1.15

var outside: OutsideView
var hologram: Node3D  # stand a hologram here: clear for 0.8 m up and 0.9 m across
var drink_places: Array[Vector3] = []
var lamps: Array[OmniLight3D] = []  # the lantern lights and the light over the tower; main.gd flickers them

var _model: Node3D


func _init() -> void:
	_model = (load("res://models/tiki_room.glb") as PackedScene).instantiate()
	add_child(_model)
	Looks.dress(_model)
	_cast_only(_model, "carved")  # the counter's body shades the floor; the shelves and thatch would shade the drinks
	for p in places("drink_"):
		drink_places.append(p.origin)
	outside = OutsideView.new()
	outside.scene = load("res://scenes/outside/dusk_sea.tscn")
	add_child(outside)
	_blockout()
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


## SIMPLE SHAPES while the layout is being settled: everything in blockout.glb, each at its places.
func _blockout() -> void:
	var lib := (load("res://models/blockout.glb") as PackedScene).instantiate() as Node3D
	for pair in [["booth", "place_booth_"], ["totem", "place_totem_"], ["palm", "place_palm_"], ["side", "place_side_"],
			["stool", "place_stool_"]]:
		_stand(lib.find_child("block_" + pair[0], true, false) as Node3D, places(pair[1]), pair[0])
	_stand(lib.find_child("block_fittings", true, false) as Node3D, [Transform3D.IDENTITY], "fittings")
	lib.free()


## Copies of one model at many places, melted into one mesh for each quarter of the room, so what is behind the
## camera is not drawn.
func _stand(src: Node3D, at: Array, id: String) -> void:
	var quarters := {}
	for p: Transform3D in at:
		var way := p.origin if p.origin.length() > 0.1 else p.basis.z  # (booths are marked at the middle, turned)
		var q := 0 if at.size() == 1 else int(floor(fposmod(atan2(way.x, way.z), TAU) / (TAU / 4)))
		if not quarters.has(q):
			quarters[q] = []
		quarters[q].append([src, p])
	for q in quarters:
		var m := Looks.melt(quarters[q])
		m.name = "%s_%d" % [id, q]
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(m)


func _jukebox() -> void:
	var j := (load("res://models/jukebox.glb") as PackedScene).instantiate() as Node3D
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
		if look == "" or mat == null or mat.resource_name != look:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func places_one(id: String) -> Transform3D:
	return (_model.find_child(id, true, false) as Node3D).transform


func _bottles() -> void:
	var lib := (load("res://models/bottles.glb") as PackedScene).instantiate() as Node3D
	var kinds := lib.find_children("bottle_*", "MeshInstance3D", true, false)
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	var deck: Array = []
	var items := []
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
				items.append([kind, Transform3D(b, Vector3(sin(a) * r, shelf.origin.y, cos(a) * r))])
	var m := Looks.melt(items)
	m.name = "bottles"
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	lib.free()


func _lights() -> void:
	# over the tower: throws every drink's shadow outward, the same from all sides, so only this one needs shadows
	var top := _lamp(Vector3(0, 4.3, 0), Color("ffc890"), 8.0, 1.3)
	top.shadow_enabled = true
	top.shadow_blur = 1.5
	for p in places("lamp_"):
		_lamp(p.origin, Color("ffc08a"), 7.5, 1.5)
	var room := OmniLight3D.new()  # up in the roof, for the walls and ceiling
	room.light_color = Color("ff9a5c")
	room.light_energy = 1.4
	room.omni_range = 15.0
	room.omni_attenuation = 0.8
	room.position = Vector3(0, 5.6, 0)
	add_child(room)
	var cool := DirectionalLight3D.new()  # a faint evening teal against all the lamp amber
	cool.light_color = Color("5fb3c8")
	cool.light_energy = 0.07
	cool.rotation_degrees = Vector3(-35, 40, 0)
	add_child(cool)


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
