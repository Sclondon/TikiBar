extends SceneTree
## Taps through the real input path, in a window: every drink of a full counter, from all round the bar, by fingers with
## the odd numbers iPhones give them, by the mouse, wobbling, dragging, pinching and cancelled. Never saves anything.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/taps.gd

var main: Node
var bad := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(what: String, ok: bool) -> void:
	if not ok:
		bad += 1
	print("ok   " if ok else "FAIL ", what)


func _touch(at: Vector2, index: int, down: bool, cancel := false) -> void:
	var e := InputEventScreenTouch.new()
	e.position = root.get_final_transform() * at
	e.index = index
	e.pressed = down
	e.canceled = cancel
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _move(at: Vector2, index: int, by := Vector2.ZERO) -> void:
	var e := InputEventScreenDrag.new()
	e.position = root.get_final_transform() * at
	e.index = index
	e.relative = root.get_final_transform().basis_xform(by)
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _mouse(at: Vector2, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.position = root.get_final_transform() * at
	e.global_position = e.position
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = down
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _middle(id: String) -> Vector2:
	var n: Node3D = main._drink_nodes[id]
	return main.cam.unproject_position(n.global_transform * (n.get_meta("box") as AABB).get_center())


func _reset() -> void:
	main.deselect()
	main.hud.card.visible = false
	main.hud._card_open = false
	await create_timer(0.05).timeout
	main.cam.yaw = 0.0
	main.cam.pitch = main.cam._goal_pitch
	main.cam.ring = main.cam._goal_ring
	main.cam.height = main.cam._goal_height
	main.cam.dist = main.cam._goal_dist
	main.cam.h_offset = 0.0
	main.cam.v_offset = 0.0
	main.cam._vel = Vector2.ZERO
	main.cam._apply()
	for n in main._drink_nodes.values():
		n.position = n.get_meta("slot")


func _run() -> void:
	main = (load("res://main.tscn") as PackedScene).instantiate()
	main.moods.keep_in = ""  # never the user's own choice
	root.add_child(main)
	await create_timer(1.0).timeout
	main.book.changed.disconnect(main._refresh_drinks)
	var classics: Array = main.book.drinks.duplicate(true)
	var full: Array[Dictionary] = []  # a full counter, in memory only: the save file is never written here
	for i in main.max_drinks():
		var d: Dictionary = (classics[i % classics.size()] as Dictionary).duplicate(true)
		d["id"] = "test_%d" % i
		d["glass"] = DrinkBook.GLASSES[i % DrinkBook.GLASSES.size()]  # every kind of vessel, with things standing out of it
		d["garnish"] = ["umbrella, orange wheel", "mint sprig, straw", ""][i % 3]
		full.append(d)
	main.book.drinks.assign(full)
	main._refresh_drinks()
	var px: float = main._screen_px()
	print("SIZE %s, one unit is %.3f page px" % [root.size, px])
	var hit := 0
	var tried := 0
	var index := -734512
	for i in full.size():
		var id: String = full[i]["id"]
		await _reset()
		var slot: Vector3 = main._slots[i]
		main.cam.yaw = atan2(slot.x, slot.z)
		main.cam._apply()
		tried += 1
		index += 91237
		var at := _middle(id)
		_touch(at, index, true)
		_move(at + Vector2(5, 5) / px, index)
		_touch(at + Vector2(5, 5) / px, index, false)
		if main._selected == id:
			hit += 1
		else:
			print("  missed %s, got '%s'" % [id, main._selected])
	_check("every drink, all round, odd finger numbers: %d of %d" % [hit, tried], hit == tried)
	main.book.drinks.assign(classics)
	main._refresh_drinks()
	for spot: Array in [["bar tools", 48.0, 2.46, 1.2], ["beer taps", 132.0, 2.46, 1.4], ["a stool", 75.0, 3.4, 0.75], ["seating", 202.5, 8.8, 0.45]]:
		await _reset()
		var a := deg_to_rad(spot[1])
		var p := Vector3(sin(a) * spot[2], spot[3], cos(a) * spot[2])
		main.cam.yaw = a + (PI + 0.3 if spot[2] > 5.0 else 0.0)  # the seating is seen across the room
		main.cam._apply()
		var on: Vector2 = main.cam.unproject_position(p)
		_touch(on, 77, true)
		_touch(on, 77, false)
		_check("a tap on %s opens nothing" % spot[0], main._selected == "")
	var id: String = classics[2]["id"]
	await _reset()
	_mouse(_middle(id), true)
	_mouse(_middle(id), false)
	_check("mouse is let off right after a finger (one tap, not two)", main._selected == "")
	await create_timer(1.0).timeout
	await _reset()
	_mouse(_middle(id), true)
	_mouse(_middle(id), false)
	_check("mouse", main._selected == id)
	await _reset()
	var box: Rect2 = Rect2(_middle(id), Vector2.ZERO)
	_touch(box.position + Vector2(0, 28) / px, 5, true)
	_touch(box.position + Vector2(0, 28) / px, 5, false)
	_check("28 px below the middle still counts", main._selected == id)
	await _reset()
	var yaw: float = main.cam.yaw
	_touch(_middle(id), 9, true)
	for i in 8:
		_move(_middle(id) + Vector2(-8.0 * i, 0) / px, 9)
	_touch(_middle(id), 9, false)
	_check("a drag turns the bar and opens nothing", main._selected == "" and absf(main.cam.yaw - yaw) > 0.02)
	main.cam._vel = Vector2(1.5, 0)
	await create_timer(0.15).timeout
	var spun: float = main.cam.yaw
	_touch(_middle(id), 12, true)
	_touch(_middle(id), 12, false)
	_check("a drink caught while the bar is still turning", main._selected == id and absf(spun) > 0.05)
	await _reset()
	await create_timer(0.4).timeout  # until the + is back
	var plus: Vector2 = main.hud.add_button.position + Vector2(64, 64)
	_touch(_middle(id), 11, true)
	_move(plus, 11)
	_touch(plus, 11, false)
	_check("a drag let go over the + leaves no finger behind", main.cam.fingers() == 0 and not main.hud._card_open)
	await _reset()
	_touch(_middle(id), 21, true)
	_touch(_middle(id) + Vector2(80, 0), 22, true)
	_touch(_middle(id), 21, false)
	_touch(_middle(id) + Vector2(80, 0), 22, false)
	_check("two fingers open nothing", main._selected == "")
	_touch(_middle(id), 23, true)
	_touch(_middle(id), 23, false, true)
	_check("a cancelled touch opens nothing", main._selected == "")
	_touch(_middle(id), 24, true)
	main.link.receive({"type": "TIKIBAR_ACCOUNT", "who": ""})
	main._refresh_drinks()
	_touch(_middle(id), 24, false)
	_check("drinks rebuilt while the finger is down", main._selected == id)
	await _reset()
	await create_timer(0.4).timeout
	var moods: Node = main.moods
	var was: String = moods.mood.id
	var juke: Vector2 = main.cam.unproject_position(main.room.places_one("place_jukebox").origin + Vector3(0, 0.45, 0))
	_touch(juke, 31, true)
	_touch(juke, 31, false)
	_check("a tap on the jukebox changes the mood", moods.mood.id != was and main._selected == "")
	was = moods.mood.id
	_touch(juke, 32, true)
	for i in 6:
		_move(juke + Vector2(9.0 * i, 0) / px, 32)
	_touch(juke, 32, false)
	_check("a drag that starts on it does not", moods.mood.id == was)
	for b: Array in [[main.hud.mood_button, "the mood button"], [main.hud.sound_button, "the sound button"]]:
		was = moods.mood.id
		var heard: bool = moods.sound.on
		var mid: Vector2 = b[0].position + b[0].size / 2
		_mouse(mid, true)
		_mouse(mid, false)
		_check(b[1], (moods.mood.id != was) == (b[0] == main.hud.mood_button) and (moods.sound.on != heard) == (b[0] == main.hud.sound_button)
			and main._selected == "")
	main.select(id)
	main.hud.card.edit_drink(main.book.find(id), false)
	_touch(Vector2(60, 60), 25, true)
	_touch(Vector2(60, 60), 25, false)
	main._tap(classics[0]["id"])
	_check("a tap never throws away a recipe being typed", main._selected == id and main.hud.card.editing)
	await _strips(id)
	print("DONE, %d failed" % bad)
	quit(1 if bad else 0)


## The editor's rows of symbols: slid sideways, tapped, and dragged up through, by fingers with odd numbers.
func _strips(id: String) -> void:
	var card: DrinkCard = main.hud.card
	card.edit_drink(main.book.find(id), false)
	await create_timer(0.6).timeout
	var strip: SymbolStrip = card._glass_strips[1]
	var row: Rect2 = strip.get_global_rect()
	var px: float = main._screen_px()
	_check("a symbol is finger-sized: %.0f page px" % (strip._px * px), strip._px * px >= 40.0 or not main.hud.is_portrait())
	var was: String = card.drink["glass"]
	var on := row.get_center()
	var at: float = strip._at
	var scrolled: int = card._scroll.scroll_vertical
	_touch(on, -88123, true)
	for i in 12:
		_move(on + Vector2(-9.0 * (i + 1), 1.0), -88123, Vector2(-9, 0))
		await process_frame
	_touch(on + Vector2(-108, 1), -88123, false)
	await process_frame
	print("  slid %.0f, scrolled %d, glass %s" % [strip._at - at, card._scroll.scroll_vertical - scrolled, card.drink["glass"]])
	_check("a sideways drag slides the row, picks nothing and leaves the card still", absf(strip._at - at) > 60.0 and card.drink["glass"] == was and card._scroll.scroll_vertical == scrolled)
	await create_timer(0.8).timeout
	at = strip._at
	_touch(on, 4410, true)
	for i in 14:
		_move(on + Vector2(0.5, -9.0 * (i + 1)), 4410, Vector2(0, -9))
		await process_frame
	_touch(on + Vector2(7, -126), 4410, false)
	await create_timer(0.3).timeout
	print("  slid %.0f, scrolled %d, glass %s" % [strip._at - at, card._scroll.scroll_vertical - scrolled, card.drink["glass"]])
	_check("an upward drag on a row scrolls the card and picks nothing", card._scroll.scroll_vertical > scrolled + 40 and absf(strip._at - at) < 1.0 and card.drink["glass"] == was)
	card._scroll.scroll_vertical = 0
	await create_timer(0.4).timeout
	strip.bring("snifter")
	await process_frame
	var b: TikiButton = strip.buttons["snifter"]
	var spot := b.get_global_rect().get_center()
	_touch(spot, 991, true)
	_move(spot + Vector2(4, 3), 991)
	await process_frame
	_touch(spot + Vector2(4, 3), 991, false)
	await process_frame
	_check("a slightly shaky tap picks a glass", card.drink["glass"] == "snifter" and b.selected)
	card._pick_dress("cherry", "garnish")
	_check("a choice of garnish is kept as made by hand", DrinkDress.by_hand(card.drink) and "cherry" in card.drink["dress"]["bits"])
	card._pick_dress("auto", "ice")
	_check("the sparkles give it back to its words", not DrinkDress.by_hand(card.drink))
	await _trying(id)


## The drink over the card follows every choice while it is edited, and nothing is saved until the tick.
func _trying(id: String) -> void:
	var card: DrinkCard = main.hud.card
	var saved: Dictionary = main.book.find(id).duplicate(true)
	card.show_drink(saved)
	main._on_tried(saved)
	card.edit_drink(saved, false)
	var look := func() -> Array: return main._drink_nodes[id].get_children().map(func(c): return (c as MeshInstance3D).mesh.get_faces().size())
	var before: Array = look.call()
	var steps := []
	card._glass_strips[0].picked.emit("parrot_mug")
	steps.append([look.call(), main._drink_nodes[id].get_meta("drink")["glass"] == "parrot_mug"])
	card._pick_colour(DrinkBook.COLOURS[7])
	steps.append([look.call(), main._drink_nodes[id].get_meta("drink")["colour"] == DrinkBook.COLOURS[7]])
	for pick: Array in [["cubes", "ice"], ["cherry", "garnish"], ["umbrella", "extras"]]:
		card._dress_strips[pick[1]].picked.emit(pick[0])
		var d: Dictionary = main._drink_nodes[id].get_meta("drink")
		steps.append([look.call(), d["dress"]["ice"] == pick[0] or pick[0] in d["dress"]["bits"]])
	_check("the drink above the card follows glass, colour, ice, garnish and umbrella at once",
		steps.all(func(s): return s[1]) and steps[0][0] != before and steps[3][0] != steps[2][0] and steps[4][0] != steps[3][0])
	_check("and nothing is saved by it", DrinkBook._same(main.book.find(id), saved))
	card._cancel_edit()
	_check("cancel puts it back", look.call() == before and DrinkBook._same(card.drink, saved))
	card.edit_drink(saved, false)
	card._pick_dress("auto", "ice")
	card._garnish.grab_focus()
	card._garnish.text = "Orchid"
	card._garnish.release_focus()
	_check("garnish typed on automatic shows when the field is left", main._drink_nodes[id].get_meta("drink")["garnish"] == "Orchid")
	card._on_close()
	await create_timer(1.5).timeout
	_check("closed in the middle of an edit, the saved drink stands on the counter", DrinkBook._same(main._drink_nodes[id].get_meta("drink"), saved) and main._drink_nodes[id].get_child_count() == 0)
	var many: int = main._drink_nodes.size()
	main._on_add()
	await create_timer(0.3).timeout
	card._glass_strips[1].picked.emit("martini")
	var fresh: String = card.drink["id"]
	_check("a new drink floats there from the start", main._drink_nodes.size() == many + 1 and main._drink_nodes[fresh].get_child_count() > 0)
	card._cancel_edit()
	await create_timer(0.3).timeout
	_check("and is gone when it is cancelled", main._drink_nodes.size() == many and main.book.find(fresh).is_empty())
