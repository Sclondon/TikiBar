extends SceneTree
## Opens and closes drinks from all round the ring and checks at every frame that card and drink never overlap on screen (measured on
## their real models, not on the numbers the game goes by), and how long an opening takes. On a scratch list of every glass.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 --fixed-fps 60 -s res://tests/opening.gd -- --list=<an empty folder> [--out=<dir> --tag=phone]
## With --out: six stills of one opening, the card at rest, the editor. --slow runs it at 12 frames a second, as a struggling phone would.

var out := ""
var tag := "x"
var m: Node
var bad := 0
var worst := 1e9  # the least room seen between them


func _initialize() -> void:
	_run.call_deferred()


func _check(what: String, ok: bool) -> void:
	bad += 0 if ok else 1
	print("ok   " if ok else "FAIL ", what)


func _snap(id: String) -> void:
	if out == "":
		return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s_%s.png" % [tag, id]))


## Everything of a node's meshes, projected point by point (every fourth is plenty).
func _seen(n: Node) -> Rect2:
	var r := Rect2()
	var first := true
	for q in n.find_children("*", "MeshInstance3D", true, false):
		var mi := q as MeshInstance3D
		if mi.is_queued_for_deletion() or not mi.is_visible_in_tree():
			continue
		for s in mi.mesh.get_surface_count():
			var key := "pts_%d" % s
			if not mi.has_meta(key):
				var some := PackedVector3Array()
				var all: PackedVector3Array = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
				for i in range(0, all.size(), maxi(1, all.size() / 900)):
					some.append(all[i])
				mi.set_meta(key, some)
			for p: Vector3 in mi.get_meta(key):
				var at: Vector2 = m.cam.unproject_position(mi.global_transform * p)
				r = Rect2(at, Vector2.ZERO) if first else r.expand(at)
				first = false
	return r


func _look() -> void:
	if not m.menu.visible:
		return
	var card := _seen(m.menu)
	for id: String in m._drink_nodes:
		var n: Node3D = m._drink_nodes[id]
		if n.get_child_count() == 0:
			continue
		var d := _seen(n)
		var gap := maxf(maxf(card.position.x - d.end.x, d.position.x - card.end.x), maxf(card.position.y - d.end.y, d.position.y - card.end.y))
		worst = minf(worst, gap)


func _run() -> void:
	m = (load("res://main.tscn") as PackedScene).instantiate()
	m.moods.keep_in = ""  # never the user's own choice
	var slow := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--list="): m.book.dir = a.substr(7)
		if a == "--slow": slow = true
	if m.book.dir == "user://":
		print("needs --list=<an empty folder>")
		quit(1)
		return
	if out != "":
		DirAccess.make_dir_recursive_absolute(out)
	root.add_child(m)
	m.hud.hint.visible = false
	m.book.changed.disconnect(m._refresh_drinks)
	var plain: Dictionary = m.book.drinks[0]
	var list: Array[Dictionary] = []
	var glasses: Array = GlassKinds.TIKI + GlassKinds.CLASSIC
	for i in m.max_drinks():
		var d := plain.duplicate(true)
		d["id"] = "test_%d" % i
		d["glass"] = glasses[i % glasses.size()]
		d["dress"] = {"ice": "cubes", "bits": ["umbrella", "straw_paper", "pineapple"], "umbrella": DrinkDress.PAPERS[0]}
		list.append(d)
	m.book.drinks.assign(list)
	m._refresh_drinks()
	for i in 60:
		await process_frame
	var step := 1.0 / 60.0
	if slow:
		Engine.max_fps = 12
	# from the front to drinks all round the ring, straight from one to the next every other time
	var longest := 0.0
	var id_was := "0"
	var hops := 0
	for k in 14:
		var id := "test_%d" % ((k * 19 + 3) % 56)
		if k % 2 == 1:  # straight from the open one to another that can be seen beside it
			for j in range(1, 6):
				var beside := "test_%d" % posmod(int(id_was) + j * (1 if k % 4 == 1 else -1), 56)
				var at: Vector2 = m.cam.unproject_position(m._drink_nodes[beside].position)
				if root.get_visible_rect().has_point(at) and not m.menu.on_screen.grow(90).has_point(at):
					id = beside
					hops += 1
					break
				id = ""
			if id == "":
				m.deselect()
				for f in 45:
					await process_frame
				continue
		id_was = id.trim_prefix("test_")
		m.select(id)
		var t := 0.0
		for f in 150:
			await process_frame
			t += step if not slow else 1.0 / 12.0
			_look()
			if m.menu.amount == 1.0 and m.cam.arrived() == 1.0:
				break
		longest = maxf(longest, t)
		if k % 2:
			m.deselect()
			for f in 45:
				await process_frame
				_look()
	_check("card and drink never touch, from all round the bar %d times straight from one to the next (least room %.0f units)" % [hops, worst], worst > 0.0)
	_check("up within 1.6 s even straight from another card (longest %.2f s)" % longest, longest < 1.6 or slow)
	# closed, and opened again, half way
	worst = 1e9
	m.deselect()
	for i in 60:
		await process_frame
	for stop: int in [8, 16, 24, 32, 40]:
		m.select("test_1")
		for f in stop:
			await process_frame
			_look()
		m.deselect()
		for f in stop / 2:
			await process_frame
			_look()
	for f in 70:
		await process_frame
		_look()
	_check("nor when closed and opened half way (least room %.0f)" % worst, worst > 0.0)
	_check("all put away after it", not m.menu.visible and m.hud.add_button.visible and m._drink_nodes["test_1"].get_child_count() == 0)
	# every glass at rest, turned all round
	worst = 1e9
	var edge := 1e9
	for i in glasses.size():
		m.select("test_%d" % i)
		m.menu.jump(true)
		m.hud.card.show_drink(list[i])
		m._drink_nodes["test_%d" % i].set_meta("lift", 1.0)
		m.cam.arrive()
		for f in 30:  # (the one before it is on its way back)
			await process_frame
		for q in 4:
			m._turn.x += PI / 2
			for f in 12:
				await process_frame
			_look()
			var d := _seen(m._drink_nodes["test_%d" % i])
			edge = minf(edge, minf(minf(d.position.x, d.position.y), root.get_visible_rect().size.x - d.end.x))
		if i in [4, 9, 14, 17]:
			await _snap("glass_%s" % glasses[i])
	_check("every glass clears its card at rest (least room %.0f), and the screen's edge (%.0f)" % [worst, edge], worst > 0.0 and edge > -2.0)
	m.deselect()
	for i in 90:
		await process_frame
	if out != "":
		m.cam.yaw = 0.0
		await _snap("step_0")
		m.select("test_2")
		for f in range(1, 80):
			await process_frame
			if f in [10, 20, 32, 40, 48, 56, 79]:
				await _snap("step_%02d" % f)
	print("DONE, %d failed" % bad)
	quit(1 if bad else 0)
