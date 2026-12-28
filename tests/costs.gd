extends SceneTree
## What each thing in the room costs in the opening view: triangles and draws (shadows counted too), found by hiding one at a time.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/costs.gd -- --list=<an empty folder> [--mood=deep]

func _initialize() -> void:
	_run.call_deferred()


func _now() -> Vector2i:
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	return Vector2i(int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)), int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))


func _run() -> void:
	var m := (load("res://main.tscn") as PackedScene).instantiate()
	m.moods.keep_in = ""
	var mood := "deep"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--list="): m.book.dir = a.substr(7)
		if a.begins_with("--mood="): mood = a.substr(7)
	if m.book.dir == "user://":
		quit(1)
		return
	root.add_child(m)
	m.moods.go(mood)
	await create_timer(4.0).timeout
	m.hud.hint.visible = false
	paused = true  # nothing moves while it is counted
	var whole: Vector2i = await _now()
	print("OPENING %s: %d triangles, %d draws" % [mood, whole.x, whole.y])
	var rows := []
	for n in m.find_children("*", "GeometryInstance3D", true, false):
		var g := n as GeometryInstance3D
		if not g.is_visible_in_tree():
			continue
		g.visible = false
		var less: Vector2i = await _now()
		g.visible = true
		if whole.x - less.x > 400:
			rows.append([whole.x - less.x, whole.y - less.y, str(m.get_path_to(g)).right(70)])
	rows.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for r: Array in rows:
		print("%8d %3d  %s" % r)
	quit()
