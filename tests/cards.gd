extends SceneTree
## Stills of the drinks' cards with their ingredient pictures: the six starters, and one made-up drink with awkward names,
## shown and being edited. Its list is a scratch one.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/cards.gd -- --out=<dir> --tag=phone --list=<an empty folder>
var out := ""
var tag := "x"


func _initialize() -> void:
	_run.call_deferred()


func _snap(id: String) -> void:
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s_%s.png" % [tag, id]))


func _run() -> void:
	var m = load("res://main.tscn").instantiate()
	m.moods.keep_in = ""  # never the user's own mood choice
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
		elif a.begins_with("--tag="):
			tag = a.substr(6)
		elif a.begins_with("--list="):
			m.book.dir = a.substr(7)
	if m.book.dir == "user://" or out == "":
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	root.add_child(m)
	await create_timer(1.0).timeout
	var odd := DrinkBook.blank()
	odd["id"] = "odd"
	odd["name"] = "The Awkward One"
	odd["ingredients"] = DrinkBook._ing(["1 1/2 oz", "Smith & Cross, or whatever funky Jamaican rum is open (NOT the good one)", "3/4 OZ", "FRESHLY SQUEEZED LIME JUICE",
		"a splash", "Grandma's secret thing", "2 dashes", "Peychaud’s", "1/2 oz", "Crème de cacao, white", "1 barspoon", "Passion-fruit syrup (2:1)",
		"6", "Mint leaves", "", "Ginger beer to top", "1/4 oz", "Hibiscus-habanero liqueur", "1", "egg white"])
	m.book.put(odd)
	for d in m.book.drinks.duplicate():
		var before := JSON.stringify(m.book.find(d["id"]))
		m.select(d["id"])
		await create_timer(1.3).timeout
		await _snap(d["id"])
		if d["id"] in ["odd", "seed_zombie"]:
			m.hud.card._scroll.scroll_vertical = 9999
			await _snap(d["id"] + "_low")
			m.hud.card.edit_drink(m.book.find(d["id"]), false)
			await create_timer(0.2).timeout
			m.hud.card._scroll.scroll_vertical = 330
			await _snap(d["id"] + "_edit")
			var kept := JSON.stringify(m.hud.card._collect()["ingredients"]) == JSON.stringify(m.book.find(d["id"])["ingredients"])
			print("EDITOR gives back the same words, in the same order: ", kept)
		print("CARD %s %s" % [d["id"], "untouched" if before == JSON.stringify(m.book.find(d["id"])) else "CHANGED THE LIST"])
		m.deselect()
		await create_timer(0.3).timeout
	quit()
