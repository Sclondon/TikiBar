extends SceneTree
## Pictures of the main screens at the window's size: the bar from four sides (with draw counts), a drink's card, the card editing, a new drink.
## Reads the saved list but changes nothing.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/shots.gd -- --out=tests/shots_1 --tag=phone

var out := "res://tests/shots"
var tag := "shot"


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
		elif a.begins_with("--tag="):
			tag = a.substr(6)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out) if out.begins_with("res://") else out)
	_run.call_deferred()


func _snap(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	var path := out.path_join("%s_%s.png" % [tag, name])
	img.save_png(path)
	print("SHOT ", path)


func _wait(sec: float) -> void:
	await create_timer(sec).timeout


func _run() -> void:
	var main = (load("res://main.tscn") as PackedScene).instantiate()
	main.moods.keep_in = ""  # never the user's own choice
	root.add_child(main)
	await _wait(1.5)
	for i in 4:
		main.cam.yaw = i * TAU / 4 + (0.4 if i else 0.0)
		await _wait(0.3)
		await _snap("bar_%d" % i)
		print("COST bar_%d draws %d triangles %d" % [i, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
	var first: String = main.book.drinks[0]["id"]
	main.select(first)
	await _wait(2.0)
	await _snap("card")
	main._on_turned(Vector2(0.12, 0.1))
	await _wait(0.5)
	await _snap("card_turned")
	main.hud.card.edit_drink(main.book.find(first), false)
	await _wait(0.5)
	await _snap("edit")
	main.deselect()
	await _wait(0.6)
	main._on_add()
	await _wait(0.8)
	await _snap("new")
	quit()
