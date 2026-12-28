extends SceneTree
## Stills of every mood: the opening view, a porthole close, and a card open, with the draws and triangles of each.
## The drinks are the starters, in a scratch list; the user's own mood and sound choice are never read or written.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/moods.gd -- --out=<dir> --tag=phone --list=<an empty folder> [--only=deep] [--more]
## --more adds the room from its other sides, the jukebox near and lightning.

var out := ""
var tag := "x"
var only := ""
var more := false
var m: Node


func _initialize() -> void:
	_run.call_deferred()


func _snap(id: String) -> void:
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s_%s_%s.png" % [tag, m.moods.mood.id, id]))
	print("COST %s %s %s draws %d tris %d" % [tag, m.moods.mood.id, id, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])


func _run() -> void:
	m = (load("res://main.tscn") as PackedScene).instantiate()
	m.moods.keep_in = ""  # never the user's own choice
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
		if a.begins_with("--list="): m.book.dir = a.substr(7)
		if a == "--more": more = true
	if m.book.dir == "user://":
		print("needs --list=<an empty folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	root.add_child(m)
	m.hud.hint.visible = false
	var eye := Camera3D.new()
	root.add_child(eye)
	for id: String in ["sunset", "storm", "deep"]:
		if only != "" and id != only:
			continue
		m.moods.go(id)
		m.cam.yaw = 0.0
		await create_timer(3.5).timeout
		await _snap("opening")
		m.select(m.book.drinks[2]["id"])
		await create_timer(2.0).timeout
		await _snap("card")
		m.deselect()
		await create_timer(1.5).timeout
		m.cam.yaw = deg_to_rad(38)
		await _snap("side")
		eye.fov = 40
		eye.look_at_from_position(Vector3(2.0, 2.4, -2.9), Vector3(4.0, 2.6, -9.0))  # nearer than the bar's own camera goes
		eye.make_current()
		await _snap("porthole")
		if more:
			eye.look_at_from_position(Vector3(0, 2.9, 3.4), Vector3(0, 3.1, 0))
			await _snap("jukebox")
			eye.look_at_from_position(Vector3(-2.0, 2.2, -3.6), Vector3(-1.2, 2.2, -9.0))
			await _snap("totem")
			m.cam.make_current()
			for y: int in [90, 135, 180, 270]:
				m.cam.yaw = deg_to_rad(y)
				await _snap("yaw%d" % y)
			if id == "storm":
				m.cam.yaw = 0.0
				m.room.outside.current.strike(PI)
				await create_timer(0.35).timeout
				await _snap("lightning")
		m.cam.make_current()
	quit()
