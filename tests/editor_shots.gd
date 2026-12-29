extends SceneTree
## Stills of the editor's pages, on a scratch list.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/editor_shots.gd -- --out=<dir> --tag=phone --list=<an empty folder>

var out := ""
var tag := "x"
var m: Node


func _initialize() -> void:
	_run.call_deferred()


func _snap(id: String) -> void:
	m.menu.wake()
	await create_timer(0.5).timeout
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s_%s.png" % [tag, id]))


func _run() -> void:
	m = (load("res://main.tscn") as PackedScene).instantiate()
	m.moods.keep_in = ""  # never the user's own choice
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--list="): m.book.dir = a.substr(7)
	if m.book.dir == "user://":
		print("needs --list=<an empty folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	root.add_child(m)
	await create_timer(1.0).timeout
	m._on_add()
	await create_timer(2.2).timeout
	await _snap("new")
	m.deselect()
	await create_timer(1.0).timeout
	m.select(m.book.drinks[1]["id"])
	await create_timer(2.0).timeout
	m.hud.card.edit_drink(m.book.find(m._selected), false)
	var e: DrinkEditor = m.hud.card.editor
	for p: Array in [[0, "what"], [1, "glass"], [2, "dress"], [3, "how"]]:
		e.show_page(p[0])
		await _snap("page_" + p[1])
	e.show_page(2)
	e.pick_dress("umbrella", "bits")
	await _snap("page_umbrella")
	e.show_page(0)
	e._pick(-1)
	await _snap("picker")
	e._find.text = "pas"
	e._offer("pas")
	await _snap("picker_typed")
	e.show_page(0)
	e._open_amount(1, false)
	await _snap("amount")
	e._undo()
	e.drink["name"] = "Zombie 2"
	e._leave()
	await _snap("leaving")
	quit()
