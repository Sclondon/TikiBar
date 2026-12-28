extends SceneTree
## Stills of the room: round the bar, a card, from above (roof cut away), behind the counter, a booth, the flap, with
## the draws and triangles of each view. The drinks are the starters, in a scratch list.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 1600x900 -s res://tests/views.gd -- --out=<dir> --tag=wide --list=<an empty folder>
var out := ""; var tag := "x"
func _initialize(): _run.call_deferred()
func snap(n):
	for i in 3: await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join(tag + "_" + n + ".png"))
func _run():
	var m = load("res://main.tscn").instantiate()
	m.moods.keep_in = ""  # never the user's own choice
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--list="): m.book.dir = a.substr(7)
	if m.book.dir == "user://": quit(1); return
	DirAccess.make_dir_recursive_absolute(out)
	root.add_child(m)
	await create_timer(1.2).timeout
	m.hud.hint.visible = false
	for y in [0, 45, 90, 180]:
		m.cam.yaw = deg_to_rad(y)
		await create_timer(0.2).timeout
		await snap("yaw%d" % y)
		print("COST %s yaw%d draws %d tris %d" % [tag, y, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
	m.cam.yaw = 0.0
	m.select(m.book.drinks[2]["id"])
	await create_timer(2.0).timeout
	await snap("card")
	m.deselect(); m.hud.visible = false
	var c := Camera3D.new(); root.add_child(c); c.far = 80; c.make_current()
	for v in [["above", Vector3(0, 12, 8.5), Vector3(0, 0, 0.3), 46, 10.3], ["plan", Vector3(0, 17, 0.01), Vector3.ZERO, 62, 13.9], ["behind", Vector3(0.3, 1.9, 1.25), Vector3(-0.9, 0.95, -2.6), 75],
			["behind2", Vector3(-1.5, 1.75, 0.3), Vector3(1.2, 0.9, 2.6), 75], ["booth", Vector3(0.6, 2.1, -4.2), Vector3(2.2, 1.0, -9), 75], ["seating", Vector3(-4.6, 4.4, -2.5), Vector3(1.0, 0.6, -8.6), 62], ["flap", Vector3(1.6, 2.3, -5.6), Vector3(0, 0.8, -2.5), 55]]:
		c.position = v[1]; c.fov = v[3]
		c.look_at(v[2], Vector3.UP if v[0] != "plan" else Vector3.FORWARD)
		c.near = v[4] if v.size() > 4 else 0.05  # from above: cut the roof and the canopy away
		for q in m.room._model.find_children("*thatch*", "MeshInstance3D", true, false):
			q.visible = v.size() < 5
		await snap(v[0])
	quit()
