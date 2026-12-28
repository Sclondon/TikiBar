extends Node3D
## The tiki bar: the round room (BarRoom), the drinks set out round the ring counter from the DrinkBook,
## tap a drink for its card. The UI lives in Hud (scripts/ui/hud.gd).

const SHOW_R := 3.12  # a chosen drink floats this far from the middle, just over the counter's edge, and this far up
const SHOW_UP := 0.3
# in the page's own pixels, about 0.16 mm each on a phone
const FINGER_REACH := 26.0  # a tap this far outside a drink's picture still counts
const FINGER_WOBBLE := 12.0  # a press that moves further than this is a drag
const MOUSE_WOBBLE := 6.0

var book := DrinkBook.new()
var cam: OrbitCam
var hud: Hud
var link := AccountLink.new()
var moods := Moods.new()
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
var _press_ok := false  # this press can still be a tap
var _press_index := 0
var _press_at := Vector2.ZERO
var _press_drink := ""
var _press_juke := false  # it landed on the jukebox or its hologram
var _finger_ms := -10000  # when a real finger was last felt
var _t := 0.0


func _ready() -> void:
	Input.emulate_touch_from_mouse = true  # Godot leaves this off on a device with a touch screen, whose mouse then did nothing
	_build_world()
	cam = OrbitCam.new()
	add_child(cam)
	cam.make_current()
	moods.main = self
	add_child(moods)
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
	hud.mood_pressed.connect(moods.next)
	hud.sound_pressed.connect(moods.toggle_sound)
	moods.changed.connect(_on_mood)
	_on_mood()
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
	var box := AABB()
	for m in node.find_children("*", "MeshInstance3D", true, false):
		var at := Transform3D.IDENTITY
		var up: Node = m
		while up != node:
			at = (up as Node3D).transform * at
			up = up.get_parent()
		var b: AABB = at * (m as MeshInstance3D).get_aabb()
		box = b if box.size == Vector3.ZERO else box.merge(b)
	node.set_meta("box", box)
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
	var by_mouse := event.device == InputEvent.DEVICE_ID_EMULATION  # a touch Godot made from the mouse
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		if by_mouse:
			if Time.get_ticks_msec() - _finger_ms < 800:  # the mouse click a browser adds after a finger's tap
				return
		else:
			_finger_ms = Time.get_ticks_msec()
	var wobble := MOUSE_WOBBLE if by_mouse else FINGER_WOBBLE
	if event is InputEventScreenTouch:
		if event.pressed:
			_press_ok = cam.fingers() == 0  # a second finger makes it a pinch
			# never ask for finger number 0: iPhones and iPads number every touch differently
			_press_index = event.index
			_press_at = event.position
			_press_drink = drink_at(event.position)  # what was under the finger as it landed
			_press_juke = _press_drink == "" and _selected == "" and not hud.card.visible and jukebox_at(event.position)
		elif event.index == _press_index:
			# (measured again: moves over a button are kept by the button)
			if _press_ok and not event.canceled and event.position.distance_to(_press_at) * _screen_px() <= wobble:
				if _press_juke:
					moods.next()
				else:
					_tap(_press_drink)
			_press_ok = false
	elif event is InputEventScreenDrag and _press_ok and event.index == _press_index:
		if event.position.distance_to(_press_at) * _screen_px() <= wobble:
			cam.keep(event)  # still a tap: the bar stays put
			get_viewport().set_input_as_handled()
			return
		_press_ok = false
	if cam.handle(event):
		get_viewport().set_input_as_handled()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_WINDOW_FOCUS_OUT and cam:  # a finger lifted while away is never heard of
		_press_ok = false
		cam.let_go()


## How many of the page's own pixels (the same size under a finger on every phone) one unit of the UI covers.
func _screen_px() -> float:
	return get_viewport().get_screen_transform().get_scale().x / maxf(DisplayServer.screen_get_scale(), 0.1)


## The drink at a place on screen, or "": the nearest whose picture is within a fingertip of it.
func drink_at(at: Vector2) -> String:
	var best := ""
	var best_d := 1e9
	var reach := FINGER_REACH / _screen_px()
	for id in _drink_nodes:
		var n: Node3D = _drink_nodes[id]
		var foot := n.global_position
		if Vector2(foot.x, foot.z).dot(Vector2(sin(cam.yaw), cos(cam.yaw))) < 0.0:  # the far side
			continue
		var box: AABB = n.get_meta("box")
		var r := Rect2()
		var seen := true
		for i in 8:
			var corner := n.global_transform * box.get_endpoint(i)
			if cam.is_position_behind(corner):
				seen = false
				break
			var p := cam.unproject_position(corner)
			r = Rect2(p, Vector2.ZERO) if i == 0 else r.expand(p)
		if not seen:
			continue
		var off := at.distance_to(at.clamp(r.position, r.end))
		if off > reach:
			continue
		if id == _selected and off == 0.0:  # it floats in front of all the others
			return id
		var d := off + at.distance_to(r.get_center()) * 0.25  # on two at once: the one whose middle is nearer
		if d < best_d:
			best_d = d
			best = id
	return best


## Is this place on screen on the jukebox or the hologram over it?
func jukebox_at(at: Vector2) -> bool:
	var foot := room.places_one("place_jukebox").origin
	var side := cam.global_basis.x * 0.5
	var r := Rect2(cam.unproject_position(foot + side), Vector2.ZERO)
	for p: Vector3 in [foot - side, foot + Vector3(0, 1.2, 0)]:
		if cam.is_position_behind(p):
			return false
		r = r.expand(cam.unproject_position(p))
	return r.has_point(at)


func _on_mood() -> void:
	hud.show_mood(moods.mood.icon, moods.sound.on)


func _tap(id: String) -> void:
	# (never while a recipe is being typed: that would throw it away)
	if id == "" or not _drink_nodes.has(id) or (hud.card.visible and hud.card.editing):
		return
	select(id)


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
