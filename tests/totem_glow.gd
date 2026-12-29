extends SceneTree
## Pictures of the totems' uplights and glow: each design in its place in the room, glowing beside plain; the opening view
## and a view facing a totem in all three moods; and how long the longest frame of a mood change is.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/totem_glow.gd -- --out=<folder, full path> [--only=pairs|moods]

var out := ""
var only := ""


func _initialize() -> void:
	_run.call_deferred()


func _snap(name: String) -> Image:
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var im := root.get_texture().get_image()
	if name != "":
		im.save_png(out.path_join(name + ".png"))
	return im


func _run() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
	if out == "":
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out.path_join("list"))
	var m = (load("res://main.tscn") as PackedScene).instantiate()
	m.book.dir = out.path_join("list/")  # never the real one
	m.moods.keep_in = ""
	root.add_child(m)
	await create_timer(3.0).timeout
	m.hud.hint.visible = false
	var at: Array = m.room.places("place_totem_")
	if only != "moods":
		m.hud.visible = false
		var c := Camera3D.new()
		root.add_child(c)
		c.make_current()
		for i in 4:
			var p: Vector3 = at[i].origin
			var way := -Vector3(p.x, 0, p.z).normalized()
			for lit in [true, false]:
				m.room.glow_totem(i, lit)
				c.fov = 52
				c.position = p + way * 3.9 + Vector3(0, 1.15, 0)
				c.look_at(p + Vector3(0, 1.62, 0))
				await _snap("%s_%s" % ["abcd"[i], "glow" if lit else "plain"])
				c.fov = 30
				c.position = p + way * 2.6 + Vector3(0, 1.5, 0)
				c.look_at(p + Vector3(0, [2.1, 1.35, 2.2, 1.9][i], 0))
				await _snap("%s_%s_near" % ["abcd"[i], "glow" if lit else "plain"])
			m.room.glow_totem(i, true)
		c.queue_free()
		m.cam.make_current()
	if only != "pairs":
		m.hud.visible = true
		for id in ["sunset", "storm", "deep"]:
			var worst := 0
			m.moods.go(id)
			var t := Time.get_ticks_msec()
			var last := Time.get_ticks_usec()
			while Time.get_ticks_msec() - t < 4500:
				await process_frame
				var now := Time.get_ticks_usec()
				worst = maxi(worst, now - last)
				last = now
			m.cam.yaw = 0.0
			await create_timer(0.3).timeout
			await _snap(id + "_open")
			print("COST %s: %d draws, %d triangles, longest frame of the change %d ms" % [id, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), worst / 1000])
			if only == "":  # each design close up in this mood
				var c := Camera3D.new()
				root.add_child(c)
				c.make_current()
				m.hud.visible = false
				for i in 4:
					var p: Vector3 = at[i].origin
					c.fov = 52
					c.position = p - Vector3(p.x, 0, p.z).normalized() * 3.9 + Vector3(0, 1.15, 0)
					c.look_at(p + Vector3(0, 1.62, 0))
					await _snap("%s_%s" % [id, "abcd"[i]])
				c.queue_free()
				m.cam.make_current()
				m.hud.visible = true
			for q in [[1, "b"], [0, "a"]]:
				var p: Vector3 = at[q[0]].origin
				m.cam.yaw = atan2(-p.x, -p.z) + 0.27  # a little to the side, or the bottle tower stands before it
				await create_timer(0.3).timeout
				await _snap("%s_facing_%s" % [id, q[1]])
	quit()
