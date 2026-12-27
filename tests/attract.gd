extends SceneTree
## The arcade's preview film: 16 s of the bar with the six starter drinks (a scratch list, never the saved one), a slow
## look round and two cards opened; quits by itself. Recorded with Movie Maker at 30 fps, 960x540 through a temporary
## override.cfg:
##   godot --path . --audio-driver Dummy --position 400,1500 --fixed-fps 30 --write-movie <dir>/f.png -s res://tests/attract.gd -- --list=<an empty folder>

const SECONDS := 16.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var main = (load("res://main.tscn") as PackedScene).instantiate()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--list="):
			main.book.dir = a.substr(7)
	if main.book.dir == "user://":
		print("ATTRACT needs --list=<an empty folder>")
		quit(1)
		return
	root.add_child(main)
	main.hud.hint.visible = false
	for f in int(SECONDS * 30.0):
		var s := f / 30.0
		if s < 4.0:
			main.cam.yaw = lerpf(-0.45, 0.1, smoothstep(0.0, 4.0, s))
		elif f == 120:
			main.select("seed_navy_grog")
		elif f == 255:
			main.deselect()
		elif f == 300:
			main.select("seed_painkiller")
		elif f == 420:
			main.deselect()
		elif s > 14.0:
			main.cam.yaw = lerpf(main.cam.yaw, 0.35, 0.02)
		await process_frame
	quit()
