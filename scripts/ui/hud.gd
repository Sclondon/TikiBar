class_name Hud
extends CanvasLayer
## Everything on screen over the bar: the add button, the drink card, a drag hint at the start, and the dev panel
## (in the editor, with ?dev on the web, --dev on the command line, or five taps in the top-left corner).

signal add_pressed
signal mood_pressed
signal sound_pressed

var main: Node
var root: Control
var menu: MenuCard  # the card in the bar; `card` is what is on it
var card: DrinkCard
var add_button: TikiButton
var mood_button: TikiButton  # shows the mood that is on
var sound_button: TikiButton
var hint: TikiIcon
var dev: DevPanel

var _corner_taps: Array = []
var _up := false
var _can_edit := false
var _hint_t := 0.0


func _ready() -> void:
	layer = 5
	root = Control.new()
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_button = TikiButton.make("plus", 128, "coral")
	add_button.pressed.connect(func(): add_pressed.emit())
	root.add_child(add_button)
	mood_button = TikiButton.make("sunset", 104)
	mood_button.pressed.connect(func(): mood_pressed.emit())
	root.add_child(mood_button)
	sound_button = TikiButton.make("sound", 104)
	sound_button.pressed.connect(func(): sound_pressed.emit())
	root.add_child(sound_button)
	hint = TikiIcon.new()
	hint.icon = "drag"
	hint.colour = Color(TikiStyle.CREAM, 0.8)
	hint.size = Vector2(120, 120)
	root.add_child(hint)
	card = menu.card
	card.others = func() -> Array: return main.book.drinks
	root.resized.connect(_layout)
	_layout()
	if _dev_wanted():
		toggle_dev()


func _dev_wanted() -> bool:
	if OS.has_feature("editor") and EngineDebugger.is_active():
		return true
	if "--dev" in OS.get_cmdline_user_args() or "--dev" in OS.get_cmdline_args():
		return true
	if OS.has_feature("web"):
		var q = JavaScriptBridge.eval("window.location.search", true)
		return q is String and q.contains("dev")
	return false


func toggle_dev() -> void:
	if dev == null:
		dev = DevPanel.new()
		dev.main = main
		root.add_child(dev)
		dev.position = Vector2(12, 12)
	else:
		dev.visible = not dev.visible


func is_portrait() -> bool:
	var s := root.size
	return s.y >= s.x * 0.9


## On a phone on its side a UI unit is a third of a page pixel: the card is held up bigger, or nobody could hit its symbols.
func _zoom() -> float:
	return 1.0 if is_portrait() else clampf(0.5 / maxf(main._screen_px(), 0.01), 1.0, 1.6)


func _card_rect() -> Rect2:
	var s := root.size
	if is_portrait():
		var w: float = min(s.x - 24, 700)
		var h: float = min(s.y * 0.6, 900)
		return Rect2(Vector2((s.x - w) * 0.5, s.y - h - 12), Vector2(w, h))
	var w2: float = clamp(s.x * 0.4, 520, 680) * _zoom()
	var h2: float = s.y - 48
	return Rect2(Vector2(s.x - w2 - 24, 24), Vector2(w2, h2))


func _layout() -> void:
	var s := root.size
	menu.zoom = _zoom()
	menu.rest = _card_rect()
	if is_portrait():
		add_button.position = Vector2((s.x - 128) * 0.5, s.y - 128 - 36)
		mood_button.size = Vector2(104, 104)
		mood_button.position = Vector2(44, s.y - 104 - 48)
		sound_button.position = Vector2(s.x - 104 - 44, s.y - 104 - 48)
		hint.position = Vector2((s.x - 120) * 0.5, s.y - 128 - 36 - 150)
	else:
		add_button.position = Vector2(s.x - 128 - 36, s.y - 128 - 36)
		mood_button.size = Vector2(128, 128)
		mood_button.position = Vector2(36, s.y - 128 - 36)
		sound_button.position = Vector2(36 + 128 + 24, s.y - 128 - 36)
		hint.position = Vector2((s.x - 120) * 0.5, s.y - 160)
	add_button.size = Vector2(128, 128)
	sound_button.size = mood_button.size
	_show_buttons()


## The mood and sound buttons stay beside an open card on a wide screen; on a phone held upright the card is over them.
func _show_buttons() -> void:
	var clear := not menu.up() or not is_portrait()
	mood_button.visible = clear
	sound_button.visible = clear
	_up = menu.up()
	_can_edit = main.book.can_edit
	add_button.visible = _can_edit and not _up


func show_mood(icon: String, sound_on: bool) -> void:
	mood_button.icon = icon
	mood_button.queue_redraw()
	sound_button.icon = "sound" if sound_on else "sound_off"
	sound_button.queue_redraw()


func refresh_add(can_add: bool) -> void:
	add_button.disabled = not can_add


func show_card(d: Dictionary) -> void:
	hide_hint()
	if menu.open and card.drink.get("id") == d["id"]:  # rated, or saved: it only changes
		card.show_drink(d)
	else:
		menu.bring(card.show_drink.bind(d))
	_show_buttons()


func edit_new(d: Dictionary) -> void:
	hide_hint()
	menu.bring(card.edit_drink.bind(d, true))
	_show_buttons()


func hide_card() -> void:
	menu.send_away()


func hide_hint() -> void:
	if hint.visible:
		var tw := create_tween()
		tw.tween_property(hint, "modulate:a", 0.0, 0.4)
		tw.tween_callback(func(): hint.visible = false)


func _process(delta: float) -> void:
	if _up != menu.up() or _can_edit != main.book.can_edit:  # the card has just gone, or come; or we know now who this is
		_show_buttons()
	_hint_t += delta
	if hint.visible:
		hint.position.x = (root.size.x - 120) * 0.5 + sin(_hint_t * 2.4) * 26.0
		if _hint_t > 10.0:
			hide_hint()


func _input(event: InputEvent) -> void:
	# five quick taps in the top-left corner open the dev panel
	if event is InputEventScreenTouch and event.pressed and event.position.x < 90 and event.position.y < 90:
		var now := Time.get_ticks_msec()
		_corner_taps.append(now)
		_corner_taps = _corner_taps.filter(func(t): return now - t < 2000)
		if _corner_taps.size() >= 5:
			_corner_taps.clear()
			toggle_dev()
