extends SceneTree
## The backlit counter close up in every mood: a clear, a dark, a pale and a red drink, slush and two mugs, made up here
## (nothing is read or saved). Prints the draws and triangles.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/backlight.gd -- --out=<dir> --list=<an empty folder> [--tag=phone]

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var m := (load("res://main.tscn") as PackedScene).instantiate()
	m.moods.keep_in = ""
	var out := ""
	var tag := "row"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--list="): m.book.dir = a.substr(7)
	if m.book.dir == "user://" or out == "":
		print("needs --out= and --list=<an empty folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	root.add_child(m)
	var list := []
	for k: Array in [["highball", "#e0e6c0", "Pour over ice."], ["rocks", "#5a2d17", "Serve over one large cube."], ["tiki_mug", "#d8892f", ""], ["martini", "#f1f3ea", ""],
			["coconut", "#f1dfa6", ""], ["collins", "#a3253a", "Pour over crushed ice."], ["hurricane", "#3fa7c9", "Blend until smooth."]]:
		var d := DrinkBook.blank()
		d["id"] = "row_%d" % list.size()
		d["glass"] = k[0]
		d["colour"] = k[1]
		d["method"] = k[2]
		list.append(d)
	m.book.drinks = list
	m._refresh_drinks()
	m.hud.visible = false
	var eye := Camera3D.new()
	root.add_child(eye)
	eye.fov = 30
	for id: String in ["sunset", "storm", "deep"]:
		m.moods.go(id)
		await create_timer(3.2).timeout
		eye.make_current()
		eye.look_at_from_position(Vector3(0.1, 1.72, 5.4), Vector3(0.05, 1.26, 2.7))
		for i in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(out.path_join("%s_%s.png" % [tag, id]))
		eye.fov = 9.5
		eye.look_at_from_position(Vector3(0.1, 1.72, 5.4), Vector3(-0.02, 1.25, 2.7))  # nearer still
		for i in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(out.path_join("%s_%s_near.png" % [tag, id]))
		eye.fov = 30
		print("COST %s %s draws %d tris %d" % [tag, id, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
	quit()
