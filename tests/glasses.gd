extends SceneTree
## The drinks' glasses, in a real window, on a scratch list: what a full counter of 56 mixed drinks costs, the line-ups,
## cards and the picker. Never touches the real list.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/glasses.gd -- --out=<dir> --list=<an empty folder> --do=open,cost,full,moods,line,cards,starters,fit,dressed,picker [--cards=rocks,coupe]

var out := ""
var main: Node
var want := ["cost"]
var kinds := []
var plain := false  # glasses alone


func _initialize() -> void:
	_run.call_deferred()


func _snap(name: String) -> void:
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join(name + ".png"))


func _cost(name: String) -> void:
	await create_timer(0.35).timeout
	print("COST %s draws %d triangles %d" % [name, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])


func _drink(i: int, kind: String) -> Dictionary:
	var d := DrinkBook.blank()
	d["id"] = "test_%d" % i
	d["name"] = kind.capitalize()
	d["glass"] = kind
	d["colour"] = DrinkBook.COLOURS[i % 9]
	d["ingredients"] = [{"amount": "2 oz", "item": "Aged rum"}, {"amount": "3/4 oz", "item": "Lime juice"}]
	d["method"] = "Shake with ice."
	if plain:
		return d
	d["garnish"] = ["Lime wheel, mint sprig, straw", "Pineapple wedge, umbrella, cherry", "Orange wheel, bamboo straw", "Mint sprig, spent lime shell",
		"Lemon twist", "Orchid, umbrella", "Grated nutmeg, cinnamon stick", "Lime wedge, salt rim"][i % 8]
	d["method"] = ["Pour over crushed ice.", "Pour over ice.", "Blend until smooth.", "Serve over one large cube."][i / 2 % 4]
	return d


func _fill(list: Array) -> void:
	main.book.drinks = list
	main._refresh_drinks()


func _run() -> void:
	main = (load("res://main.tscn") as PackedScene).instantiate()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
		elif a.begins_with("--list="):
			main.book.dir = a.substr(7)
		elif a.begins_with("--do="):
			want = Array(a.substr(5).split(","))
		elif a == "--plain":
			plain = true
		elif a.begins_with("--cards="):
			kinds = Array(a.substr(8).split(","))
	if main.book.dir == "user://":
		push_error("--list=<an empty folder> is needed")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	main.moods.keep_in = ""  # never the user's own choice
	root.add_child(main)
	await create_timer(1.2).timeout
	main.hud.hint.visible = false
	var every := []
	for i in main.max_drinks():
		every.append(_drink(i, DrinkBook.GLASSES[i % DrinkBook.GLASSES.size()]))
	if "open" in want:
		await _snap("open")
		await _cost("six starters")
	if "cost" in want or "full" in want:
		_fill([])
		await _cost("empty counter")
		_fill(every)
		for y in [0, 90, 180, 270]:
			main.cam.yaw = deg_to_rad(y)
			await _cost("full yaw %d" % y)
			if "full" in want:
				await _snap("full_%d" % y)
		main.cam.yaw = 0.0
		if "full" in want:  # close, along the row: glass seen through glass
			main.cam._goal_dist = 0.85
			main.cam._goal_height = 1.32
			await create_timer(1.0).timeout
			await _snap("full_close")
			main.cam.overview()
	if "moods" in want:  # what the joined room costs: six drinks, and a full dressed counter
		for id: String in ["sunset", "storm", "deep"]:
			main.moods.go(id)
			await create_timer(3.0).timeout
			_fill(DrinkBook.seeds())
			await _cost(id + " six")
			_fill(every)
			var most := [0, 0]
			for y in [0, 90, 180, 270]:
				main.cam.yaw = deg_to_rad(y)
				await create_timer(0.35).timeout
				most[0] = maxi(most[0], int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
				most[1] = maxi(most[1], int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
			print("COST %s full, the dearest of four sides: draws %d triangles %d" % [id, most[0], most[1]])
			main.cam.yaw = 0.0
	if "line" in want:
		await _line("tiki", GlassKinds.TIKI)
		await _line("classic", GlassKinds.CLASSIC)
	if "starters" in want:
		main.book.drinks = DrinkBook.seeds()
		main._refresh_drinks()
		for d in DrinkBook.seeds():
			main.select(d["id"])
			await create_timer(1.5).timeout
			await _snap("starter_" + d["id"])
			main._on_turned(Vector2(0.06, 0.10))
			await create_timer(0.5).timeout
			await _snap("starter_%s_tipped" % d["id"])
			main.deselect()
			await create_timer(0.9).timeout
	if "cards" in want:
		for i in DrinkBook.GLASSES.size():
			if not kinds.is_empty() and not every[i]["glass"] in kinds:
				continue
			_fill(every)
			main.select(every[i]["id"])
			await create_timer(1.6).timeout
			await _snap("card_" + every[i]["glass"])
			await _cost("card " + every[i]["glass"])
			main._on_turned(Vector2(0.09, 0.09))
			await create_timer(0.6).timeout
			await _snap("card_%s_turned" % every[i]["glass"])
			main.deselect()
			await create_timer(0.9).timeout
	if "fit" in want:
		_fit_check()
	if "dressed" in want:  # one drink at a time, each piece on its own and in company, from the front, the side and above
		for job: Array in [["volcano_bowl", "crushed", ["flame", "umbrella", "straw_paper", "orchid"]], ["rocks", "none", ["flame", "lime_shell"]],
				["coupe", "frozen", ["orchid", "umbrella", "swizzle"]], ["martini", "none", ["olive", "lemon_twist"]], ["hurricane", "crushed", ["orange_wheel", "cherry", "straw_metal", "umbrella"]],
				["tiki_mug", "crushed", ["mint_sprig", "pineapple_wedge", "pineapple_leaves", "straw_bamboo", "umbrella"]], ["collins", "cubes", ["cucumber_ribbon", "swizzle", "lemon_wheel"]],
				["nick_nora", "none", ["cherry", "pick", "orange_twist"]], ["margarita", "none", ["salt_rim", "lime_wheel"]], ["mule_mug", "cubes", ["lime_wedge", "mint_sprig"]],
				["shot", "none", ["coffee_beans", "sugar_rim"]], ["conch_shell", "crushed", ["orchid", "straw_paper", "cherry"]], ["pineapple_mug", "crushed", ["umbrella", "straw_bamboo", "cherry", "lime_wheel"]],
				["wine", "block", ["cinnamon_stick", "grated_nutmeg"]], ["coconut", "cubes", ["grapefruit_wedge", "umbrella", "straw_bamboo", "orchid"]], ["snifter", "block", ["orange_twist"]]]:
			if not kinds.is_empty() and not job[0] in kinds:
				continue
			var d := _drink(3, job[0])
			d["garnish"] = ""  # these are dressed by hand, not by words
			d["method"] = "Dressed by hand."
			d["dress"] = {"ice": job[1], "bits": job[2], "umbrella": DrinkDress.PAPERS[job[2].size() % 6]}
			_fill([d])
			main.select(d["id"])
			await create_timer(1.3).timeout
			for look: Array in [["a", Vector2.ZERO], ["b", Vector2(0.10, 0.09)], ["c", Vector2(0.17, 0.0)]]:
				main._turn = Vector2.ZERO
				main._on_turned(look[1])
				await create_timer(0.45).timeout
				await _snap("dressed_%s_%s" % [job[0], look[0]])
			main.deselect()
			await create_timer(0.7).timeout
	if "picker" in want:
		_fill(every)
		main.select(every[0]["id"])
		await create_timer(1.0).timeout
		for at: int in [0, DrinkBook.GLASSES.size() - 2]:
			main.hud.card.edit_drink(every[at], false)
			main.hud.card.editor.show_page(1)
			await create_timer(0.8).timeout
			await _snap("picker_%d" % at)
			await _cost("editing")
	print("GLASSES done")
	quit()


## A set stood in a row or two on the front of the counter, whole models under the bar's own light, and one close look.
func _line(name: String, set_: Array) -> void:
	_fill([])
	main.hud.visible = false
	var held := []
	var rows := 1 if set_.size() <= 10 else 2
	var each := ceili(float(set_.size()) / rows)
	for i in set_.size():
		var row := i / each
		var d := _drink(i, set_[i])
		var n := Node3D.new()
		for m in DrinkModels.melt(DrinkDress.parts(d, "--light" in OS.get_cmdline_user_args()), true):
			n.add_child(m)
		n.scale = Vector3.ONE * main.glass_scale
		n.position = Vector3((i % each - (each - 1) / 2.0) * 0.3, main._slots[0].y, 2.78 - row * 0.3)
		root.add_child(n)
		held.append(n)
	var c := Camera3D.new()
	root.add_child(c)
	c.make_current()
	for v: Array in [["", 0.0, 32.0, 1.85, 5.6], ["_left", -0.75, 15.0, 1.75, 5.2], ["_right", 0.75, 15.0, 1.75, 5.2], ["_above", 0.0, 32.0, 3.3, 4.6]]:
		c.position = Vector3(v[1], v[3], v[4])
		c.fov = v[2]
		c.look_at(Vector3(v[1], main._slots[0].y + 0.12, 2.7))
		await create_timer(0.2).timeout
		await _snap("line_" + name + v[0])
	for n: Node in held:
		n.queue_free()
	c.queue_free()
	main.cam.make_current()
	main.hud.visible = true


## Whether anything pokes through the glass it is in: corners of ice and drink against the hollow of every clear glass,
## for every kind of ice, and the foot of whatever leans.
func _fit_check() -> void:
	var bad := 0
	for kind: String in GlassKinds.CLASSIC:
		var p: Dictionary = GlassKinds.PLACES[kind]
		if not p.has("inside"):
			continue
		for ice: String in DrinkDress.ICE:
			var d := _drink(2, kind)
			d["dress"] = {"ice": ice, "bits": ["straw_paper", "umbrella", "swizzle", "lime_shell", "cherry"]}
			var worst := 0.0
			var parts: Array = DrinkDress.parts(d, false)
			for i in range(2, parts.size()):
				for v: Vector3 in (parts[i][1] as Transform3D) * ((parts[i][0] as Mesh).surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array):
					if v.y < p["rim"][0] - 0.004:
						worst = maxf(worst, Vector2(v.x, v.z).length() - DrinkDress._room(p, v.y))
			if worst > p["wall"] * 0.6:
				bad += 1
				print("  THROUGH ", kind, " ", ice, " by ", snappedf(worst * 1000.0, 0.1), " mm of a ", snappedf(p["wall"] * 1000.0, 0.1), " mm wall")
	print("FIT %d of %d through the glass" % [bad, 14 * 5])
