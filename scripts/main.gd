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
var turn_speed := 22.0  # degrees a second the drink over its card turns by itself
var lean := 22.0  # degrees its rim tips toward you, so that you see into the glass (a tall one more, a shallow one less)
var turn_pause := 2.0  # seconds it waits after the last finger is lifted
var light := DrinkLight.new()
var menu := MenuCard.new()

var room: BarRoom

var _shelf := DrinkShelf.new()  # every drink standing on the counter
var _slots: Array[Vector3] = []
var _drink_nodes := {}  # id -> Node3D: where it is; it holds a model of its own only while it is off the counter
var _selected := ""
var _turn := Vector2.ZERO  # how far the chosen drink has been turned by hand: round, and tipped
var _spin := 0.0  # how much of its own turning it is doing: 0 held still, 1 full speed
var _framed := Vector3.ZERO  # the size of drink the camera was last set for
var _still := 0.0  # seconds since it was last touched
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
	add_child(menu)
	hud = Hud.new()
	hud.main = self
	hud.menu = menu
	add_child(hud)
	book.load_or_seed()
	book.changed.connect(_refresh_drinks)
	_refresh_drinks()
	hud.card.closed.connect(deselect)
	hud.card.saved.connect(_on_saved)
	hud.card.deleted.connect(_on_deleted)
	hud.card.tried.connect(_on_tried)
	hud.card.rated.connect(_on_rated)
	hud.add_pressed.connect(_on_add)
	hud.mood_pressed.connect(moods.next)
	hud.sound_pressed.connect(moods.toggle_sound)
	moods.changed.connect(_on_mood)
	_on_mood()
	cam.dragged.connect(hud.hide_hint)
	cam.turned.connect(_on_turned)
	get_viewport().size_changed.connect(_on_resized, CONNECT_DEFERRED)
	hud.refresh_add(book.drinks.size() < max_drinks())
	link.book = book
	add_child(link)
	_lift_totem()


## The page shows a turning totem while the browser builds the drawing programs (web/shell.html): the first frames are
## drawn, so it can fade off the bar.
func _lift_totem() -> void:
	if OS.has_feature("web"):
		var until := Time.get_ticks_msec() + 6000  # (and the drinks are on it, if they are to be had soon)
		while book.drinks.is_empty() and not link.answered and Time.get_ticks_msec() < until:
			await get_tree().process_frame
		while not moods.settled():  # (a kept mood whose view comes in the second file)
			await get_tree().process_frame
		for i in 3:
			await RenderingServer.frame_post_draw
		JavaScriptBridge.eval("window.barOpen && window.barOpen()", true)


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
	add_child(light)
	add_child(_shelf)


func _refresh_drinks() -> void:
	var turned: bool = hud.card.read_only == book.can_edit  # somebody who may change the drinks, as it turns out, or not any more
	hud.card.read_only = not book.can_edit
	if turned and hud.card.editing:
		deselect()
	for n in _drink_nodes.values():
		n.queue_free()
	_drink_nodes.clear()
	_shelf.forget_away()
	var standing := {}
	for i in book.drinks.size():
		if i >= _slots.size():
			break
		var d: Dictionary = book.drinks[i]
		var node := _stand(d, i)
		standing[d["id"]] = [node.transform, d]
		if d["id"] == _selected:  # rated or edited while it is being shown: stay out where it is
			node.position = _show_spot(_slots[i])
			node.set_meta("lift", 1.0)
			node.quaternion = _turned(node)
			_take_off(d["id"])
	_shelf.set_out(standing)
	if hud:
		hud.refresh_add(book.drinks.size() < max_drinks())
	if hud and hud.card.editing and _selected != "" and menu.open:  # the counter was set out afresh under a drink being edited
		_on_tried(hud.card.trial())
	elif _selected != "":  # the account may have sent a newer copy, or a deletion
		if not _drink_nodes.has(_selected):
			deselect()
		elif turned or not DrinkBook._same(book.find(_selected), hud.card.drink):
			hud.card.show_drink(book.find(_selected))


## Gives a drink its place on the counter.
func _stand(d: Dictionary, i: int) -> Node3D:
	var node := Node3D.new()
	node.set_meta("box", _box_of(d))
	node.set_meta("drink", d)
	node.position = _slots[i]
	node.rotation.y = atan2(_slots[i].x, _slots[i].z) + (float(hash(d["id"]) % 1000) / 1000.0 - 0.5) * 0.6
	node.scale = Vector3.ONE * glass_scale
	node.set_meta("slot", _slots[i])
	node.set_meta("lift", 0.0)
	node.set_meta("yaw", node.rotation.y)
	add_child(node)
	_drink_nodes[d["id"]] = node
	return node


## Shows a drink as it is being edited, over its card: nothing is saved. A new one floats over the place it will have.
func _on_tried(d: Dictionary) -> void:
	var id: String = d["id"]
	if not _drink_nodes.has(id):
		var i := book.drinks.size()
		if i >= _slots.size():
			return
		_stand(d, i).set_meta("lift", 1.0)
	_make_over(id, d)
	if not _bounds(_drink_nodes[id]).is_equal_approx(_framed):  # an umbrella needs more room than none
		_frame(d)


## Changes what a drink off the counter looks like.
func _make_over(id: String, d: Dictionary) -> void:
	var n: Node3D = _drink_nodes[id]
	n.set_meta("drink", d)
	n.set_meta("box", _box_of(d))
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()
	_take_off(id)


## The room a drink's vessel takes up, for taps: not its garnish, or the drinks beside a tall one would be hard to hit.
func _box_of(d: Dictionary) -> AABB:
	return DrinkModels.piece(DrinkBook.shown_glass(d["glass"])).get_aabb()


## Off the counter: from now on it is a model of its own, in full detail.
func _take_off(id: String) -> void:
	var n: Node3D = _drink_nodes[id]
	if n.get_child_count() == 0:
		for m in DrinkModels.melt(DrinkDress.parts(n.get_meta("drink"), false), true):
			n.add_child(m)
	_shelf.show_drink(id, false)


func _put_back(id: String) -> void:
	for c in _drink_nodes[id].get_children():
		c.queue_free()
	_shelf.show_drink(id, true)


func _process(delta: float) -> void:
	_t += delta
	for i in room.lamps.size():  # a slow, gentle flicker, each lamp its own
		var f := 1.0 + 0.05 * sin(_t * 2.3 + i * 1.7) + 0.03 * sin(_t * 7.1 + i * 3.1)
		room.lamps[i].light_energy = lamp_energy * f * float(room.lamps[i].get_meta("share")) * (1.0 - 0.7 * light.on)  # the lamps drop back behind an open drink
	_turn_by_itself(delta)
	var k := 1.0 - exp(-delta * 8.0)
	for id in _drink_nodes:
		var n: Node3D = _drink_nodes[id]
		var slot: Vector3 = n.get_meta("slot")
		var yaw: float = n.get_meta("yaw")
		if id == _selected:
			_lift(n, delta / 0.45)
			n.quaternion = n.quaternion.slerp(_turned(n), 1.0 - exp(-delta * 20.0))
		elif n.get_child_count() > 0:  # on its way back
			if cam.arrived() > 0.0:  # (the card goes first)
				_lift(n, -delta / 0.4)
			n.quaternion = n.quaternion.slerp(Quaternion(Vector3.UP, yaw), k)
			if float(n.get_meta("lift")) == 0.0:
				n.quaternion = Quaternion(Vector3.UP, yaw)
				_put_back(id)
	if _selected != "" and _drink_nodes.has(_selected):
		var chosen: Node3D = _drink_nodes[_selected]
		var box: AABB = chosen.get_meta("box")
		light.follow(delta, true, cam, _show_spot(chosen.get_meta("slot")), maxf(box.size.x, box.size.z) * 0.5 * glass_scale)
	else:
		light.follow(delta, false, cam, Vector3.ZERO, 0.0)
	_light_drinks()
	var place := Rect2()  # what the drinks off the counter take up on screen
	var away := cam.dist
	for id in _drink_nodes:
		var n: Node3D = _drink_nodes[id]
		if n.get_child_count() > 0 and (id == _selected or menu.amount > 0.0):
			var r := on_screen(n)
			place = r if not place.has_area() else place.merge(r)
	menu.exposure = env.tonemap_exposure
	menu.step(delta, cam, away, place, cam.arrived() > 0.7 and _selected != "" and _lifted() > 0.7)


## Moves a drink along its way from the counter (0) to its place over the edge (1): up first, then out.
func _lift(n: Node3D, by: float) -> void:
	var l := clampf(float(n.get_meta("lift")) + clampf(by, -0.25, 0.25), 0.0, 1.0)
	n.set_meta("lift", l)
	var slot: Vector3 = n.get_meta("slot")
	var spot := _show_spot(slot)
	n.position = slot.lerp(spot, smoothstep(0.0, 1.0, l))
	n.position.y = lerpf(slot.y, spot.y, smoothstep(0.0, 0.75, l))


func _lifted() -> float:
	return float(_drink_nodes[_selected].get_meta("lift")) if _drink_nodes.has(_selected) else 0.0


## The place a drink off the counter takes up on screen, garnish and all, whichever way it is turned.
func on_screen(n: Node3D) -> Rect2:
	var b := _bounds(n)
	var r := Rect2()
	for i in 16:
		var a := TAU * (i % 8) / 8
		var p := n.global_transform * Vector3(cos(a) * b.x * 1.06, b.y if i < 8 else b.z, sin(a) * b.x * 1.06)
		if cam.is_position_behind(p):
			return Rect2()
		var s := cam.unproject_position(p)
		r = Rect2(s, Vector2.ZERO) if i == 0 else r.expand(s)
	return r


## A drink's reach round its own upright, its foot and its top (with ice, straw and umbrella), as its model stands.
func _bounds(n: Node3D) -> Vector3:
	var far := 0.0
	var low := 0.0
	var top := 0.0
	for c in n.get_children():
		if c is MeshInstance3D and not c.is_queued_for_deletion():
			for s in (c as MeshInstance3D).mesh.get_surface_count():
				for p: Vector3 in _corners(c as MeshInstance3D, s):
					far = maxf(far, p.x)
					low = minf(low, p.y)
					top = maxf(top, p.y)
	return Vector3(far, low, top)


## Measured once a mesh: x = how far from the upright, y = lowest and highest.
func _corners(mi: MeshInstance3D, s: int) -> Array:
	var key := "reach_%d" % s
	if not mi.has_meta(key):
		var far := 0.0
		var low := 1e9
		var top := -1e9
		for p: Vector3 in mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
			far = maxf(far, Vector2(p.x, p.z).length())
			low = minf(low, p.y)
			top = maxf(top, p.y)
		mi.set_meta(key, [Vector3(far, low, 0), Vector3(far, top, 0)])
	return mi.get_meta(key)


## The drink over its card turns slowly. A finger on it stops it at once; it starts again, gently, a while after the last
## one is lifted, from wherever it was left. (Touches on the card are not touches on the drink.)
func _turn_by_itself(delta: float) -> void:
	if _selected == "":
		_spin = 0.0
		_still = turn_pause  # the next one opened starts at once
		return
	if cam.fingers() > 0:
		_spin = 0.0
		_still = 0.0
		return
	_still += delta
	if _still >= turn_pause:
		_spin = move_toward(_spin, 1.0, delta / 1.5)
	_turn.y = lerpf(_turn.y, 0.0, 1.0 - exp(-delta * 2.5 * _spin))  # and rights itself to the usual lean
	_turn.x = wrapf(_turn.x + deg_to_rad(turn_speed) * smoothstep(0.0, 1.0, _spin) * delta, -PI, PI)


## How far a drink's rim tips toward the camera, in radians.
func _lean(d: Dictionary) -> float:
	var box := _box_of(d)
	return deg_to_rad(lean) * clampf(0.75 + 0.25 * box.size.y / maxf(box.size.x, 0.01), 0.85, 1.4)


## Which way the drink over its card faces: turned about its own upright, and that tipped toward the camera, so it spins like
## a top standing aslant and never wobbles. The lean comes with its rise and goes with its return.
func _turned(n: Node3D) -> Quaternion:
	var tip := _turn.y + _lean(n.get_meta("drink")) * smoothstep(0.2, 1.0, float(n.get_meta("lift")))
	return Quaternion(cam.global_basis.x.normalized(), tip) * Quaternion(Vector3.UP, float(n.get_meta("yaw")) + _turn.x)


## The drink shaders add up no lamps, so they are told what the lamps are doing.
func _light_drinks() -> void:
	var l := room.lamps[1]
	var tint := Color(l.light_color.r, l.light_color.g / 0.75, l.light_color.b / 0.54)  # 1 = the usual warm lamps
	var bright := l.light_energy / (1.15 * float(l.get_meta("share")))
	DrinkModels.light(tint * (0.25 + 0.75 * bright), light.on_drink(tint * maxf(0.9, minf(bright, 1.1))))


## Where the chosen drink floats while its card is open: out over the counter's edge, clear of its neighbours.
func _show_spot(slot: Vector3) -> Vector3:
	return Vector3(slot.x, 0, slot.z).normalized() * SHOW_R + Vector3(0, slot.y + SHOW_UP, 0)


func _on_turned(by: Vector2) -> void:
	_turn.x += by.x * 9.0
	_turn.y = clampf(_turn.y + by.y * 6.0, -0.5, 1.3)


# ---------------------------------------------------------------- input

func _unhandled_input(event: InputEvent) -> void:
	if menu.take(event):
		_finger_ms = Time.get_ticks_msec() if event is InputEventScreenTouch and event.device != InputEvent.DEVICE_ID_EMULATION else _finger_ms
		get_viewport().set_input_as_handled()
		return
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
			_press_juke = _press_drink == "" and _selected == "" and not menu.open and jukebox_at(event.position)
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
	if id == "" or not _drink_nodes.has(id) or (menu.open and hud.card.editing):
		return
	select(id)


func select(id: String) -> void:
	if id != _selected:
		_turn = Vector2.ZERO
	_selected = id
	var d := book.find(id)
	if d.is_empty():
		return
	_take_off(id)
	hud.show_card(d)
	_frame(d)


## Brings the camera to a drink floating clear of its card: as near as it fits the room left over, whichever way it is turned.
func _frame(d: Dictionary) -> void:
	var n: Node3D = _drink_nodes[d["id"]]
	var all := get_viewport().get_visible_rect().size
	var room_left := Rect2(0, 0, all.x, menu.rest.position.y) if hud.is_portrait() else Rect2(0, 0, menu.rest.position.x, all.y)
	_framed = _bounds(n)
	var b := _framed * glass_scale
	var half := tan(deg_to_rad(cam.fov) * 0.5) / all.y  # half a metre's worth a UI unit at one metre
	var tip := _lean(d)
	var down := tip + 0.2  # it is seen from above by its lean and the camera's own
	var tall := (b.z - b.y) * cos(down) + b.x * 2.0 * sin(down)
	var near := maxf(tall / (room_left.size.y * (0.97 if hud.is_portrait() else 0.58)), b.x * 2.1 / (room_left.size.x * 0.86)) / (2.0 * half)
	near = maxf(near, 0.5) + maxf(b.x * cos(tip), b.z * sin(tip))  # (its rim comes that much nearer)
	var mid := room_left.get_center() + Vector2(0, 4.0 if hud.is_portrait() else 0.0)
	var slot: Vector3 = n.get_meta("slot")
	var out := Vector3(slot.x, 0, slot.z).normalized()
	cam.hold = true
	cam.look_at_spot(_show_spot(n.get_meta("slot")) + (Vector3.UP * cos(tip) + out * sin(tip)) * (b.y + b.z) * 0.5, near, Vector2(mid.x / all.x - 0.5, 0.5 - mid.y / all.y))


## A phone turned, or a window pulled: the open drink and its card find their places again.
func _on_resized() -> void:
	reframe()


func reframe() -> void:
	if _selected != "" and _drink_nodes.has(_selected):
		cam.fov = cam.phone_fov if cam.portrait() else cam.wide_fov
		_frame(_drink_nodes[_selected].get_meta("drink"))


func deselect() -> void:
	if _drink_nodes.has(_selected):
		var kept := book.find(_selected)
		if kept.is_empty():  # never saved, or deleted
			_drink_nodes[_selected].queue_free()
			_drink_nodes.erase(_selected)
		elif not DrinkBook._same(kept, _drink_nodes[_selected].get_meta("drink")):  # closed in the middle of an edit
			_make_over(_selected, kept)
	_selected = ""
	cam.hold = false
	hud.hide_card()
	cam.overview()


func _on_add() -> void:
	if not book.can_edit or book.drinks.size() >= max_drinks():
		return
	var d := DrinkBook.blank()
	_selected = d["id"]
	_turn = Vector2.ZERO
	hud.edit_new(d)
	_on_tried(d)


func _on_saved(d: Dictionary) -> void:
	book.put(d)
	select(d["id"])


func _on_deleted(id: String) -> void:
	book.remove(id)
	deselect()


func _on_rated(id: String, stars: int) -> void:
	book.rate(id, stars)

