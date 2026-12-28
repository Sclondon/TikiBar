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


func _move(at: Vector2, index: int) -> void:
	var e := InputEventScreenDrag.new()
	e.position = root.get_final_transform() * at
	e.index = index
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
	print("DONE, %d failed" % bad)
	quit(1 if bad else 0)
