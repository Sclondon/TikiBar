extends SceneTree
## The deep sea's fish: the user's own reef fish (GameCommon, their far models and baked markings) gathered into two
## shoals that go opposite ways round the room, one picture for all of them. Writes models/fish_a.res, fish_b.res and
## textures/fish.png. (In tools/, which Godot does not import, so give the path of this file.)
##   godot --headless --path . --audio-driver Dummy -s C:/.../tools/make_fish.gd

const FROM := "C:/Projects/GameCommon/godot/"
const KINDS := [  # folder, mesh, picture, length in metres (bigger than life: they are seen from 15 m)
	["angelfish", "angelfish_1_", "angelfish_type0_paint", 0.75], ["butterflyfish", "butterflyfish_1_0c", "butterflyfish_type0_paint", 0.62],
	["blue-tang", "blue_tang_1_", "blue_tang_paint", 0.7], ["clownfish", "clownfish_1_", "clownfish_paint", 0.5],
	["parrotfish", "parrotfish_1_", "parrotfish_paint", 1.0], ["garibaldi", "garibaldi_1_", "garibaldi_paint", 0.7],
	["butterflyfish", "butterflyfish_1_6f", "butterflyfish_type3_paint", 0.6], ["surgeonfish", "surgeonfish_1_19", "surgeonfish_kind0_paint", 0.72]]
const CELL := 128


func _initialize() -> void:
	var sheet := Image.create(CELL * 4, CELL * 2, false, Image.FORMAT_RGB8)
	var fish := []
	for i in KINDS.size():
		var k: Array = KINDS[i]
		var dir: String = FROM + k[0] + "/files/creatures/" + (k[0] as String).replace("-", "_") + "/baked/"
		var img := Image.load_from_file(dir + k[2] + ".png")
		img.convert(Image.FORMAT_RGB8)
		var s := img.get_width() / 5  # the far model's markings sit in the picture's lower left fifth
		var far := img.get_region(Rect2i(0, img.get_height() - s, s, s))
		far.resize(CELL, CELL, Image.INTERPOLATE_CUBIC)
		sheet.blit_rect(far, Rect2i(0, 0, CELL, CELL), Vector2i(i % 4, i / 4) * CELL)
		for f in DirAccess.get_files_at(dir):
			if f.begins_with(k[1]):
				fish.append([load_mesh(dir + f), k[3], Vector2(i % 4, i / 4)])
				break
	sheet.save_png("res://textures/fish.png")
	print("KINDS ", fish.size())
	var rng := RandomNumberGenerator.new()
	rng.seed = 8
	for way: int in [1, -1]:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var tris := 0
		for shoal in 6:
			var kind: Array = fish[(shoal * 2 + (0 if way > 0 else 1)) % fish.size()] if shoal < 4 else fish[(shoal * 3) % fish.size()]
			var a := TAU * (shoal + rng.randf() * 0.4) / 6
			var r := rng.randf_range(13.0, 15.0) if way > 0 else rng.randf_range(16.0, 19.0)
			var y := rng.randf_range(2.5, 3.4)
			for n in [3, 2, 4, 2, 3, 2][shoal]:
				var b: float = a + rng.randf_range(-1.1, 1.1) / r
				var p := Vector3(sin(b) * (r + rng.randf_range(-0.6, 0.6)), y + rng.randf_range(-0.6, 0.6), cos(b) * r)
				tris += add(st, kind, p, b + (PI if way > 0 else 0.0), rng.randf_range(0.8, 1.15), rng.randf())
		var m := st.commit()
		ResourceSaver.save(m, "res://models/fish_%s.res" % ("a" if way > 0 else "b"), ResourceSaver.FLAG_COMPRESS)
		print("FISH triangles ", tris)
	quit()


## Points, places on the picture and faces of a far model, thinned to about 260 triangles.
func load_mesh(path: String) -> Array:
	var m := load(path) as ArrayMesh
	var a := m.surface_get_arrays(0)
	var im := ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a)
	im.generate_lods(180, 180, [])
	var ids: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	for l in im.get_surface_lod_count(0):
		var fewer := im.get_surface_lod_indices(0, l)
		if fewer.size() / 3 >= 240:
			ids = fewer
	return [a[Mesh.ARRAY_VERTEX], a[Mesh.ARRAY_CUSTOM0], ids, m.get_aabb()]


func add(st: SurfaceTool, kind: Array, at: Vector3, turn: float, size: float, phase: float) -> int:
	var pts: PackedVector3Array = kind[0][0]
	var uv: PackedFloat32Array = kind[0][1]
	var box: AABB = kind[0][3]
	var k: float = kind[1] / box.size.z * size
	var way := Basis(Vector3.UP, turn + PI / 2)  # noses are at -Z: turned to swim round the room
	var haze := clampf(1.0 - (Vector2(at.x, at.z).length() - 12.5) / 14.0, 0.2, 1.0)
	for i in kind[0][2]:
		var p := pts[i]
		var tail := (p.z - box.position.z) / box.size.z
		st.set_uv(Vector2((kind[2].x + clampf(uv[i * 4] * 5.0, 0.02, 0.98)) / 4.0, (kind[2].y + clampf((uv[i * 4 + 1] - 0.8) * 5.0, 0.02, 0.98)) / 2.0))
		st.set_color(Color(0, pow(tail, 1.6) * k * 0.05, fmod(phase - tail * 0.25 + 1.0, 1.0), haze))
		st.add_vertex(at + way * (p * k))
	return kind[0][2].size() / 3
