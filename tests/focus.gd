extends SceneTree
## A drink in its light: stills of an open card in every mood (a dark drink, a clear glass, a mug, a bowl), how it turns, stops and
## starts again, that closing puts the light back, and draws and the longest frame at the first opening. On a scratch list.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/focus.gd -- --out=<dir> --tag=phone --list=<an empty folder> [--film]
## --film saves 5 s of small frames (12 a second) of opening a card, turning and closing.

var out := ""
var tag := "x"
var m: Node
var bad := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(what: String, ok: bool) -> void:
	bad += 0 if ok else 1
	print("ok   " if ok else "FAIL ", what)


func _snap(id: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s_%s.png" % [tag, id]))
	print("COST %s %s draws %d" % [tag, id, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])


func _drink(id: String, glass: String, colour: String, method: String, garnish: String) -> Dictionary:
	var d: Dictionary = DrinkBook.blank()
	d.merge({"id": id, "name": id.capitalize(), "glass": glass, "colour": colour, "method": method, "garnish": garnish,
		"ingredients": [{"amount": "2 oz", "item": "Rum"}, {"amount": "1 oz", "item": "Lime juice"}]}, true)
	return d


func _touch(at: Vector2, down: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.position = root.get_final_transform() * at
	e.index = -4471
	e.pressed = down
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _run() -> void:
	m = (load("res://main.tscn") as PackedScene).instantiate()
	m.moods.keep_in = ""  # never the user's own choice
	var film := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--list="): m.book.dir = a.substr(7)
		if a == "--film": film = true
	if m.book.dir == "user://":
		print("needs --list=<an empty folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	root.add_child(m)
	m.hud.hint.visible = false
	var book: Array = m.book.drinks
	book[0] = _drink("dark_and_stormy", "highball", "#3a1c10", "Build over ice.", "Lime wedge")
	book[1] = _drink("clear_martini", "martini", "#e8f0e6", "Stir with ice, strain.", "Lemon twist")
	book[4] = _drink("volcano", "volcano_bowl", "#d8642e", "Blend with crushed ice.", "Umbrella")
	m._refresh_drinks()
	await create_timer(3.0).timeout
	if film:
		for f in 60:
			if f == 6: m.select("dark_and_stormy")
			if f == 46: m.deselect()
			await create_timer(1.0 / 12.0).timeout
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(out.path_join("film_%03d.png" % f))
		quit()
		return
	await _snap("closed")
	var lit: Array = [m.env.ambient_light_energy, m.room.roof.light_energy, m.room.high.light_energy]
	var worst := 0
	m.select("dark_and_stormy")
	var last := Time.get_ticks_usec()
	for i in 90:
		await process_frame
		var now := Time.get_ticks_usec()
		worst = maxi(worst, now - last)
		last = now
	print("LONGEST FRAME at the first opening: %.1f ms" % (worst / 1000.0))
	for mood: String in ["sunset", "storm", "deep"]:
		m.moods.go(mood)  # with a card open
		await create_timer(3.0).timeout
		for id: String in ["dark_and_stormy", "clear_martini", "volcano", book[2]["id"], book[3]["id"]]:
			m.select(id)
			await create_timer(1.3).timeout
			await _snap("%s_%s" % [mood, id])
	# turning, stopping, starting again
	var a0: float = m._turn.x
	await create_timer(1.0).timeout
	_check("it turns by itself (%.0f degrees in a second)" % rad_to_deg(wrapf(m._turn.x - a0, -PI, PI)), absf(wrapf(m._turn.x - a0, -PI, PI)) > 0.2)
	var on: Vector2 = m.cam.unproject_position(m._drink_nodes[m._selected].global_position + Vector3(0, 0.1, 0))
	_touch(on, true)
	await process_frame
	a0 = m._turn.x
	await create_timer(0.6).timeout
	_check("held still under a finger", m._turn.x == a0)
	_touch(on, false)
	await create_timer(1.5).timeout
	_check("still as it was left a second and a half later", m._turn.x == a0)
	await create_timer(1.6).timeout
	_check("turning again after the pause", m._turn.x != a0)
	m.hud.card.edit_drink(m.book.find(m._selected), false)
	await create_timer(0.8).timeout
	await _snap("editing")
	m.deselect()
	m.moods.go("sunset")
	await create_timer(3.5).timeout
	_check("closing puts the light back", lit == [m.env.ambient_light_energy, m.room.roof.light_energy, m.room.high.light_energy] and not m.light._curtain.visible)
	var stand: Node3D = m._drink_nodes["dark_and_stormy"]
	_check("the drink is back on the counter, facing as before", stand.get_child_count() == 0 and is_equal_approx(wrapf(stand.rotation.y - stand.get_meta("yaw"), -PI, PI), 0.0))
	await _snap("closed_again")
	print("DONE, %d failed" % bad)
	quit(1 if bad else 0)
