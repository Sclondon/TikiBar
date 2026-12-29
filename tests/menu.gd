extends SceneTree
## Everything on the menu card by real touches in the window (odd finger numbers), on a scratch list: scrolling, stars, edit, typing as
## a browser's phone keyboard and as a real one hand it over, cancel, save, delete with its question, a tap beside the card, closing.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/menu.gd -- --list=<an empty folder>

var m: Node
var card: DrinkCard
var bad := 0
var finger := -90210


func _initialize() -> void:
	_run.call_deferred()


func _check(what: String, ok: bool) -> void:
	bad += 0 if ok else 1
	print("ok   " if ok else "FAIL ", what)


func _send(e: InputEvent) -> void:
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _touch(at: Vector2, down: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.position = root.get_final_transform() * at
	e.index = finger
	e.pressed = down
	_send(e)


## A tap on the middle of something on the card.
func _tap(c: Control) -> void:
	finger += 377
	var at: Vector2 = m.menu.on_screen_at(c.get_global_rect().get_center())
	_touch(at, true)
	await process_frame
	_touch(at + Vector2(1, 1), false)
	await process_frame
	await process_frame


func _key(code: Key, letter := 0) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.unicode = letter if down else 0
		e.pressed = down
		_send(e)


func _up() -> void:
	m.cam.arrive()
	for i in 200:
		await process_frame
		if m.menu.amount == 1.0:
			break


func _run() -> void:
	m = (load("res://main.tscn") as PackedScene).instantiate()
	m.moods.keep_in = ""  # never the user's own choice
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--list="): m.book.dir = a.substr(7)
	if m.book.dir == "user://":
		print("needs --list=<an empty folder>")
		quit(1)
		return
	root.add_child(m)
	card = m.hud.card
	await create_timer(1.0).timeout
	m.book.restore_seeds()
	var id: String = m.book.drinks[0]["id"]
	var long: Dictionary = m.book.find(id).duplicate(true)
	long["notes"] = "A long note. ".repeat(60)
	m.book.put(long)
	m.select(id)
	await _up()
	_check("the card is up", m.menu.amount == 1.0)
	# scrolling by a finger
	var from: Vector2 = m.menu.on_screen_at(card._scroll.get_global_rect().get_center())
	_touch(from, true)
	for i in 12:
		var e := InputEventScreenDrag.new()
		e.position = root.get_final_transform() * (from + Vector2(0, -9.0 * (i + 1)))
		e.relative = Vector2(0, -9)
		e.index = finger
		_send(e)
		await process_frame
	_touch(from + Vector2(0, -108), false)
	await create_timer(0.5).timeout
	_check("a finger scrolls a long recipe (%d), the drink is not turned by it" % card.scrolled(), card.scrolled() > 60 and m._still > 0.4 and m._selected == id)
	card._scroll.scroll_vertical = 0
	await create_timer(0.3).timeout
	await _tap(card._stars[3])
	_check("a star tapped is a star kept", m.book.find(id)["rating"] == 4 and m.menu.amount == 1.0)
	await create_timer(0.8).timeout
	var still: int = m.menu._view.render_target_update_mode
	_check("its picture is not redrawn while nothing happens", still == SubViewport.UPDATE_DISABLED or still == SubViewport.UPDATE_ONCE and m.menu._awake < 0.0)
	await _tap(card._footer.get_child(0))
	_check("the pencil opens the editor", card.editing)
	var field: LineEdit = card.editor._name
	await _tap(field)
	_check("a tapped field has the caret, at once", field.has_focus() and field.is_editing())
	m.menu.typed("Typed by a phone", 16)
	await process_frame
	_check("a phone keyboard's words arrive", field.text == "Typed by a phone")
	_key(KEY_X, 120)
	_key(KEY_BACKSPACE)
	_key(KEY_Y, 121)
	await process_frame
	_check("and a real keyboard's (%s)" % field.text, field.text == "Typed by a phoney")
	await _tap(card.editor._foot.get_node("Cancel"))
	_check("the cross asks before changes are lost", card.editing and card.editor._asking)
	await _tap(card.editor._foot.get_node("Back"))
	_check("the pencil goes on with them", card.editing and not card.editor._asking and card.editor.drink["name"] == "Typed by a phoney")
	await _tap(card.editor._foot.get_node("Cancel"))
	await _tap(card.editor._foot.get_node("Throw"))
	_check("the bin keeps the old name", not card.editing and m.book.find(id)["name"] == long["name"])
	await _tap(card._footer.get_child(0))
	await _tap(card.editor._name)
	m.menu.typed("Saved", 5)
	await _tap(card.editor._foot.get_node("Save"))
	_check("the tick saves it", not card.editing and m.book.find(id)["name"] == "Saved" and m.menu.open)
	# the question before a drink is thrown away
	await _tap(card._footer.get_child(1))
	await process_frame
	await _tap(card._footer.get_child(1))
	_check("the bin asks, and the cross keeps the drink", not m.book.find(id).is_empty())
	await _tap(card._footer.get_child(1))
	await process_frame
	await _tap(card._footer.get_child(2))
	_check("the bin and the tick throw it away, and the card goes", m.book.find(id).is_empty() and not m.menu.open)
	await create_timer(1.2).timeout
	_check("back at the bar", not m.menu.up() and m.hud.add_button.visible and m.hud.mood_button.visible)
	m.select(m.book.drinks[0]["id"])
	await _up()
	await _tap(card._close)
	_check("the corner's cross closes it", not m.menu.open)
	print("DONE, %d failed" % bad)
	quit(1 if bad else 0)
