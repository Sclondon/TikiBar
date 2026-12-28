extends Node3D
## The tiki bar: the round room (BarRoom), the drinks set out round the ring counter from the DrinkBook,
## tap a drink for its card. The UI lives in Hud (scripts/ui/hud.gd).

const SHOW_R := 3.12  # a chosen drink floats this far from the middle, just over the counter's edge, and this far up
const SHOW_UP := 0.3

var book := DrinkBook.new()
var cam: OrbitCam
var hud: Hud
var link := AccountLink.new()
var glass_scale := 1.3  # on top of the models' own (about 1.5x life size)
var lamp_energy := 1.15
var env: Environment

var room: BarRoom

var _glasses_scene: Node3D
var _slots: Array[Vector3] = []
var _drink_nodes := {}  # id -> Node3D
var _selected := ""
var _glass_mat: StandardMaterial3D
var _liquid_mats := {}
var _spot: OmniLight3D
var _turn := Vector2.ZERO  # how far the chosen drink has been turned by hand: round, and tipped
var _focus := 0.0  # 0 = the bar, 1 = one drink being shown (the lamps drop back)
var _press_at := Vector2.ZERO
var _press_moved := false
var _t := 0.0


func _ready() -> void:
	_build_world()
	cam = OrbitCam.new()
	add_child(cam)
	cam.make_current()
	hud = Hud.new()
	hud.main = self
	add_child(hud)
	book.load_or_seed()
	book.changed.connect(_refresh_drinks)
	_refresh_drinks()
	hud.card.closed.connect(deselect)
	hud.card.saved.connect(_on_saved)
	hud.card.deleted.connect(_on_deleted)
	hud.card.rated.connect(_on_rated)
	hud.add_pressed.connect(_on_add)
	cam.dragged.connect(hud.hide_hint)
	cam.turned.connect(_on_turned)
	hud.refresh_add(book.drinks.size() < max_drinks())
	link.book = book
	add_child(link)


func max_drinks() -> int:
	return _slots.size()


# ---------------------------------------------------------------- world

func _build_world() -> void:
	var we := WorldEnvironment.new()
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("120a06")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("4a4440")
	env.ambient_light_energy = 0.45
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.95
	env.glow_enabled = true
	env.glow_intensity = 0.3
	env.glow_bloom = 0.05
	env.glow_hdr_threshold = 1.1
	we.environment = env
	add_child(we)
	room = BarRoom.new()
	add_child(room)
	_slots = room.drink_places
	_spot = OmniLight3D.new()
	_spot.light_color = Color("ffd29a")
	_spot.light_energy = 0.0
	_spot.omni_range = 1.2
	add_child(_spot)
	_glasses_scene = (load("res://models/glasses.glb") as PackedScene).instantiate()
	_glass_mat = StandardMaterial3D.new()
	_glass_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_glass_mat.albedo_color = Color(0.86, 0.95, 0.93, 0.22)
	_glass_mat.roughness = 0.05
	_glass_mat.metallic_specular = 0.6
	_glass_mat.rim_enabled = true
	_glass_mat.rim = 0.3
	_glass_mat.rim_tint = 0.2


func _liquid(hexs: String) -> StandardMaterial3D:
	if not _liquid_mats.has(hexs):
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(hexs)
		m.roughness = 0.45
		m.metallic_specular = 0.3
		_liquid_mats[hexs] = m
	return _liquid_mats[hexs]


func _refresh_drinks() -> void:
	for n in _drink_nodes.values():
		n.queue_free()
	_drink_nodes.clear()
	for i in book.drinks.size():
		if i >= _slots.size():
			break
		var d: Dictionary = book.drinks[i]
		var node := _make_glass(d)
		node.position = _slots[i]
		node.rotation.y = atan2(_slots[i].x, _slots[i].z) + (float(hash(d["id"]) % 1000) / 1000.0 - 0.5) * 0.6
		node.scale = Vector3.ONE * glass_scale
		node.set_meta("slot", _slots[i])
		node.set_meta("yaw", node.rotation.y)
		if d["id"] == _selected:  # rated or edited while it is being shown: stay out where it is
			node.position = _show_spot(_slots[i])
		add_child(node)
		_drink_nodes[d["id"]] = node
	if hud:
		hud.refresh_add(book.drinks.size() < max_drinks())
	if _selected != "" and not hud.card.editing:  # the account may have sent a newer copy, or a deletion
		if not _drink_nodes.has(_selected):
			deselect()
		elif not DrinkBook._same(book.find(_selected), hud.card.drink):
			hud.card.show_drink(book.find(_selected))


func _make_glass(d: Dictionary) -> Node3D:
	var src := _glasses_scene.find_child("glass_" + d["glass"], true, false) as Node3D
	var node := src.duplicate() as Node3D
	node.transform = Transform3D.IDENTITY
	for m in node.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		if mi.name.ends_with("_glass") and d["glass"] in ["rocks", "highball", "coupe", "hurricane"]:
			mi.set_surface_override_material(0, _glass_mat)
		elif mi.name.ends_with("_liquid"):
			mi.set_surface_override_material(0, _liquid(d["colour"]))
	return node


func _process(delta: float) -> void:
	_t += delta
	_focus = lerpf(_focus, 1.0 if _selected != "" else 0.0, 1.0 - exp(-delta * 5.0))
	for i in room.lamps.size():  # a slow, gentle flicker, each lamp its own
		var f := 1.0 + 0.05 * sin(_t * 2.3 + i * 1.7) + 0.03 * sin(_t * 7.1 + i * 3.1)
		room.lamps[i].light_energy = lamp_energy * f * float(room.lamps[i].get_meta("share")) * (1.0 - 0.7 * _focus)
	var k := 1.0 - exp(-delta * 8.0)
	for id in _drink_nodes:
		var n: Node3D = _drink_nodes[id]
		var slot: Vector3 = n.get_meta("slot")
		var yaw: float = n.get_meta("yaw")
		if id == _selected:
			var tip := Quaternion(cam.global_basis.x.normalized(), _turn.y)
			n.position = n.position.lerp(_show_spot(slot), k)
			n.quaternion = n.quaternion.slerp(tip * Quaternion(Vector3.UP, yaw + _turn.x), 1.0 - exp(-delta * 20.0))
		elif not n.position.is_equal_approx(slot):
			n.position = n.position.lerp(slot, k)
			n.quaternion = n.quaternion.slerp(Quaternion(Vector3.UP, yaw), k)
	if _selected != "" and _drink_nodes.has(_selected):
		var out := Vector3(sin(cam.yaw), 0, cos(cam.yaw))
		_spot.position = _drink_nodes[_selected].position + Vector3(0, 0.5, 0) + out * 0.45 + cam.global_basis.x * 0.25
		_spot.light_energy = lerp(_spot.light_energy, 0.9, 1.0 - exp(-delta * 6.0))
	else:
		_spot.light_energy = lerp(_spot.light_energy, 0.0, 1.0 - exp(-delta * 6.0))


## Where the chosen drink floats while its card is open: out over the counter's edge, clear of its neighbours.
func _show_spot(slot: Vector3) -> Vector3:
	return Vector3(slot.x, 0, slot.z).normalized() * SHOW_R + Vector3(0, slot.y + SHOW_UP, 0)


func _on_turned(by: Vector2) -> void:
	_turn.x += by.x * 9.0
	_turn.y = clampf(_turn.y + by.y * 6.0, -0.5, 1.3)


# ---------------------------------------------------------------- input

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			_press_at = event.position
			_press_moved = false
		elif not _press_moved and event.index == 0:
			_tap(event.position)
	elif event is InputEventScreenDrag:
		if event.position.distance_to(_press_at) > 14.0:
			_press_moved = true
	if cam.handle(event):
		get_viewport().set_input_as_handled()


func _tap(at: Vector2) -> void:
	var best := ""
	var best_d := 1e9
	for id in _drink_nodes:
		var n: Node3D = _drink_nodes[id]
		var mid: Vector3 = n.global_position + Vector3(0, 0.1 * glass_scale, 0)
		if cam.is_position_behind(mid) or Vector2(mid.x, mid.z).dot(Vector2(sin(cam.yaw), cos(cam.yaw))) < 0.0:  # the far side
			continue
		var p := cam.unproject_position(mid)
		# reach grows as drinks get small on screen, so a far-off one is still easy to hit
		var d := p.distance_to(at)
		if d < 70.0 and d < best_d:
			best_d = d
			best = id
	if best != "":
		select(best)


func select(id: String) -> void:
	if id != _selected:
		_turn = Vector2.ZERO
	_selected = id
	var d := book.find(id)
	if d.is_empty():
		return
	hud.show_card(d)
	var n: Node3D = _drink_nodes[id]
	var portrait := hud.is_portrait()
	var shift := Vector2(0, 0.29) if portrait else Vector2(-0.2, 0.0)
	cam.hold = true
	cam.look_at_spot(_show_spot(n.get_meta("slot")) + Vector3(0, 0.12 * glass_scale, 0), 0.98 if portrait else 1.05, shift)


func deselect() -> void:
	_selected = ""
	cam.hold = false
	hud.hide_card()
	cam.overview()


func _on_add() -> void:
	if book.drinks.size() >= max_drinks():
		return
	_selected = ""
	hud.edit_new(DrinkBook.blank())


func _on_saved(d: Dictionary) -> void:
	book.put(d)
	select(d["id"])


func _on_deleted(id: String) -> void:
	book.remove(id)
	deselect()


func _on_rated(id: String, stars: int) -> void:
	book.rate(id, stars)


func _exit_tree() -> void:
	if _glasses_scene:
		_glasses_scene.free()
