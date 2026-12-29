class_name MenuCard
extends Node3D
## The recipe as a thing in the bar: a paper card on a board in a lashed bamboo frame that slides up below the open drink, or
## beside it on a wide screen. Its face is the DrinkCard, drawn into a picture at the size it has on screen and only while something
## on it changes; touches on the card are passed on to it (Godot's "GUI in 3D" pattern, see CLAUDE.md).
## Where it goes: `rest` in UI units, set by the Hud. main.gd calls `step` every frame with where the drink is on screen, and
## the card never enters that place: it waits until its own is clear, and is pushed down if the drink comes its way.

const UNIT := 0.001  # a unit of the card's layout is a millimetre of its model
const RISE := 0.36  # seconds up, and down again
const SINK := 0.22
const LEAN := 4.0  # degrees it leans back at rest: enough to be a thing, too little to blur its words
const GAP := 14.0  # UI units kept clear between drink and card

var card := DrinkCard.new()
var rest := Rect2(0, 0, 700, 900)
var zoom := 1.0  # how much bigger than drawn it is held up: on a phone on its side, where everything else is tiny
var open := false
var amount := 0.0  # 0 = down out of sight, 1 = at rest
var exposure := 0.95  # the camera's, set by main.gd
var on_screen := Rect2()  # the place it takes on screen now

var _view := SubViewport.new()
var _frame := MeshInstance3D.new()
var _face := MeshInstance3D.new()
var _heard: JavaScriptObject
var _kit: Node3D
var _made := Vector2.ZERO  # the size the frame was last put together for
var _next: Callable  # what to show once it is down, when another drink is opened straight from this one
var _since := 9.0  # seconds since it came to rest
var _awake := 0.0  # seconds its picture is still redrawn for
var _blink := 0.0
var _scrolled := 0
var _fingers := {}  # index -> where on the card: fingers that came down on it stay its own
var _mouse_on := false
var _mouse_held := false
var _cam: Camera3D
var _sharp := 0.0


func _init() -> void:
	_view.disable_3d = true
	_view.size_2d_override_stretch = true
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_view)
	_view.add_child(card)
	_kit = (load("res://models/menu_card.glb") as PackedScene).instantiate()
	_frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_frame)
	_face.mesh = QuadMesh.new()
	(_face.mesh as QuadMesh).size = Vector2.ONE
	_face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ShaderMaterial.new()  # already in use outside the portholes, so nothing is compiled for it; DrinkCard paints the light on it
	m.shader = OutsideScene.SHADER
	_face.material_override = m
	add_child(_face)
	visible = false


func _ready() -> void:
	(_face.material_override as ShaderMaterial).set_shader_parameter("picture", _view.get_texture())
	_view.gui_focus_changed.connect(_on_field)
	card.changed_look.connect(wake)
	if OS.has_feature("web"):
		_listen_to_page()


func _exit_tree() -> void:
	_kit.free()


## Brings the card up with what `fill` puts on it. If another drink's is up, it goes down first and comes back changed.
func bring(fill: Callable) -> void:
	if open and amount > 0.15:
		_next = fill
	else:
		_next = Callable()
		fill.call()
	open = true
	wake()


func send_away() -> void:
	open = false
	_next = Callable()
	_let_go()


## The size of its face in its own units.
func page() -> Vector2:
	return rest.size / zoom


## Is any of it to be seen, or about to be?
func up() -> bool:
	return open or amount > 0.0


## There or gone at once (the tests, and nothing else).
func jump(there: bool) -> void:
	open = there
	amount = 1.0 if there else 0.0
	visible = there
	_next = Callable()
	_since = 9.0
	_let_go()


func _let_go() -> void:
	_view.gui_release_focus()
	_fingers.clear()


func wake(seconds := 0.6) -> void:
	_awake = maxf(_awake, seconds)


# ---------------------------------------------------------------- moving

## Each frame. `away`: metres from the camera to the drink; `drink`: the place it takes on screen, UI units; `there`: the
## camera has all but arrived.
func step(delta: float, cam: Camera3D, away: float, drink: Rect2, there: bool) -> void:
	_cam = cam
	if _next.is_valid() and amount == 0.0:
		_next.call()
		_next = Callable()
	var clear := not drink.has_area() or not rest.grow(GAP * 0.5).intersects(drink)
	var rising := open and not _next.is_valid() and (amount > 0.0 or (there and clear))
	var before := amount
	amount = move_toward(amount, 1.0 if rising else 0.0, minf(delta, 0.1) / (RISE if rising else SINK))
	_since = 0.0 if amount < 1.0 else _since + delta
	visible = amount > 0.0
	_put_together()
	if not visible:
		on_screen = Rect2()
		if before > 0.0:
			_let_go()
		return
	var vp := get_viewport().get_visible_rect().size
	var eased := 1.0 - pow(1.0 - amount, 3.0)
	var down := (1.0 - eased) * (vp.y - rest.position.y + 60.0)
	var settle := 5.0 * exp(-_since * 5.0) * sin(_since * 13.0) if amount == 1.0 else 0.0
	var lean := LEAN + (1.0 - eased) * 26.0 - settle * 0.55
	_pose(away * 0.72, down, lean, vp)
	if amount < 1.0 or not there:  # (at rest, a drink tipped by hand may lean over it)
		for i in 3:
			var near := on_screen.grow(GAP)
			if not drink.has_area() or not near.intersects(drink):
				break
			down += drink.end.y - near.position.y + 1.0
			_pose(away * 0.72, down, lean, vp)
	(_face.material_override as ShaderMaterial).set_shader_parameter("as_drawn", exposure)
	_draw_face(delta)


func _pose(away: float, down: float, lean: float, vp: Vector2) -> void:
	var eye := _cam.get_camera_transform().orthonormalized()
	var unit := 2.0 * away * tan(deg_to_rad(_cam.fov) * 0.5) / vp.y  # metres a UI unit is, that far off
	var mid := rest.get_center() + Vector2(0, down) - vp * 0.5
	var turned := Basis(Vector3.RIGHT, deg_to_rad(-lean)).scaled(Vector3.ONE * unit * zoom / UNIT)
	global_transform = eye * Transform3D(turned, Vector3(mid.x * unit, -mid.y * unit, -away))
	var half := (page() * 0.5 + Vector2(16, 16)) * UNIT
	var r := Rect2()
	for i in 8:
		var p := _cam.unproject_position(global_transform * Vector3(half.x if i & 1 else -half.x, half.y if i & 2 else -half.y, 0.045 if i & 4 else -0.012))
		r = Rect2(p, Vector2.ZERO) if i == 0 else r.expand(p)
	on_screen = r


## The frame at the card's present size.
func _put_together() -> void:
	if _made == page():
		return
	_made = page()
	var w := _made.x * UNIT
	var h := _made.y * UNIT
	var inset := DrinkCard.POLE * 0.5 * UNIT
	var pole := _kit.find_child("card_pole", true, false) as Node3D
	var lash := _kit.find_child("card_lash", true, false) as Node3D
	var items := [[_kit.find_child("card_board", true, false), Transform3D(Basis.from_scale(Vector3(w - inset, h - inset, 1.0)), Vector3(0, 0, -0.001))]]
	for s: float in [-1.0, 1.0]:
		items.append([pole, Transform3D(Basis.from_scale(Vector3(w + 0.024, 1, 1)), Vector3(0, s * (h * 0.5 - inset), 0.0105))])
		items.append([pole, Transform3D(Basis(Vector3.BACK, PI / 2) * Basis.from_scale(Vector3(h + 0.024, 1, 1)), Vector3(s * (w * 0.5 - inset), 0, 0.0315))])
		for t: float in [-1.0, 1.0]:
			items.append([lash, Transform3D(Basis.IDENTITY, Vector3(s * (w * 0.5 - inset), t * (h * 0.5 - inset), 0.0105))])
	var made := Looks.melt(items)
	_frame.mesh = made.mesh
	made.free()
	_face.scale = Vector3(w, h, 1)
	card.position = Vector2.ZERO
	card.size = _made
	_view.size_2d_override = Vector2i(_made.round())
	_sharp = 0.0


## Redraws the face if anything on it may have changed: for a while after a touch, a key or new contents, while it slides on
## after a flick, and ten times a second for a blinking caret.
func _draw_face(delta: float) -> void:
	var sharp := get_viewport().get_screen_transform().get_scale().x * zoom
	sharp *= 1.0 if sharp > 1.2 else 1.35  # few pixels: a little finer than the screen, for the slight lean
	if not is_equal_approx(sharp, _sharp):
		_sharp = sharp
		_view.size = Vector2i((_made * sharp).round())
		wake()
	if card.scrolled() != _scrolled:
		_scrolled = card.scrolled()
		wake(0.2)
	_awake -= minf(delta, 0.05)  # (counted in frames when they are slow: one long one must not use it all up)
	_blink += delta
	if _awake > 0.0 or (_view.gui_get_focus_owner() != null and _blink > 0.1):
		_blink = 0.0
		_view.render_target_update_mode = SubViewport.UPDATE_ONCE


# ---------------------------------------------------------------- touch and keys

## Where on the card a place on screen is, in the card's own units.
func at(on: Vector2) -> Vector2:
	var flat := Plane(global_basis.z.normalized(), global_position)
	var hit: Variant = flat.intersects_ray(_cam.project_ray_origin(on), _cam.project_ray_normal(on))
	if hit == null:
		return Vector2(-1e4, -1e4)
	var p: Vector3 = global_transform.affine_inverse() * (hit as Vector3) / UNIT
	return Vector2(p.x + _made.x * 0.5, _made.y * 0.5 - p.y)


## Where on screen a place on the card is.
func on_screen_at(p: Vector2) -> Vector2:
	return _cam.unproject_position(global_transform * (Vector3(p.x - _made.x * 0.5, _made.y * 0.5 - p.y, 0) * UNIT))


func _on_card(p: Vector2) -> bool:
	return Rect2(Vector2.ZERO, _made).grow(6).has_point(p)


## Takes an event that is the card's: true if it was. A finger that lands on the card is its own until lifted.
func take(event: InputEvent) -> bool:
	if event is InputEventKey:
		if _view.gui_get_focus_owner() == null:
			return false
		_pass(event)
		return true
	if amount < 0.6 or not open:  # (while it comes and goes, a tap is the bar's)
		if event is InputEventScreenTouch and not event.pressed:
			_fingers.erase(event.index)
		return false
	if event is InputEventScreenTouch:
		var p := at(event.position)
		if event.pressed:
			if not _on_card(p):
				return false
			_fingers[event.index] = p
		elif not _fingers.has(event.index):
			return false
		else:
			_fingers.erase(event.index)
		var mine := event.duplicate() as InputEventScreenTouch
		mine.position = p
		_pass(mine)
	elif event is InputEventScreenDrag:
		if not _fingers.has(event.index):
			return false
		var mine := event.duplicate() as InputEventScreenDrag
		mine.position = at(event.position)
		mine.relative = mine.position - (_fingers[event.index] as Vector2)
		_fingers[event.index] = mine.position
		_pass(mine)
	elif event is InputEventMouse:
		var p := at(event.position)
		var over := _on_card(p)
		if over != _mouse_on:
			_mouse_on = over
			_view.notification(NOTIFICATION_VP_MOUSE_ENTER if over else NOTIFICATION_VP_MOUSE_EXIT)
			wake()
		if not over and not _mouse_held:
			return false
		var mine := event.duplicate() as InputEventMouse
		mine.position = p
		mine.global_position = p
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed and not over:
				return false
			_mouse_held = event.pressed
		_pass(mine)
	else:
		return false
	return true


func _pass(event: InputEvent) -> void:
	_view.push_input(event, true)
	wake()
	if _heard and event is InputEventMouseButton and not event.pressed:
		_match_caret()


## The page's hidden text box is opened before the tap has set the caret: tells it where the caret went.
func _match_caret() -> void:
	var field := _view.gui_get_focus_owner()
	var at_ := -1
	if field is LineEdit:
		at_ = (field as LineEdit).caret_column
	elif field is TextEdit:
		var t := field as TextEdit
		at_ = t.get_caret_column()
		for i in t.get_caret_line():
			at_ += t.get_line(i).length() + 1
	if at_ >= 0:
		JavaScriptBridge.eval("(function (b) { if (b && b.setSelectionRange) b.setSelectionRange(%d, %d); })(document.activeElement)" % [at_, at_], true)


## A phone keyboard's words. A browser gives them to whatever has the window's own focus, which a field inside a picture never has
## (Godot allows one focus a window), so on the web they are read from the page's hidden text boxes as well.
func typed(text: String, caret: int) -> void:
	var field := _view.gui_get_focus_owner()
	if field == null:
		return
	_view.push_text_input(text)
	if field is LineEdit:
		field.caret_column = caret
		field.text_changed.emit(text)  # (set from outside, a field does not say so itself)
	elif field is TextEdit:
		var before := text.left(caret).split("\n")
		field.set_caret_line(before.size() - 1)
		field.set_caret_column(before[-1].length())
		field.text_changed.emit()
	wake()


func _listen_to_page() -> void:
	_heard = JavaScriptBridge.create_callback(func(a: Array) -> void: typed(str(a[0]), int(a[1])))
	JavaScriptBridge.get_interface("window").tikiBarTyped = _heard
	JavaScriptBridge.eval("""document.querySelectorAll('input, textarea').forEach(function (box) {
		box.addEventListener('input', function () { window.tikiBarTyped(box.value, box.selectionEnd); });
	});""", true)


func _on_field(field: Control) -> void:
	wake()
	if field is LineEdit or field is TextEdit:
		card.keep_in_view(field)
