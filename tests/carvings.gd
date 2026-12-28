extends SceneTree
## Stills of the four totems and the carved jukebox together under warm light, from about where a phone sees them.
## The looks below are the ones scripts/looks.gd needs (see `looks()`).
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 1500x880 -s res://tests/carvings.gd -- --out=<folder>

var out := "res://tests/shots_carvings"


static func looks() -> Dictionary:
	var totem := StandardMaterial3D.new()
	totem.albedo_texture = load("res://textures/totems.png")
	totem.normal_enabled = true
	totem.normal_texture = load("res://textures/totems_normal.png")
	totem.roughness = 0.6
	var body := StandardMaterial3D.new()
	body.albedo_texture = load("res://textures/jukebox.png")
	body.normal_enabled = true
	body.normal_texture = load("res://textures/jukebox_normal.png")
	body.roughness = 0.5
	var made := {"totem": totem, "juke_body": body}
	for id: String in {"juke_tubes": 0, "juke_plate": 0, "juke_beam": 0}:  # painted in greys: albedo_color is the mood colour (over 1 = it blooms)
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.albedo_texture = load("res://textures/jukebox.png")
		m.albedo_color = {"juke_tubes": Color(2.1, 0.80, 0.26), "juke_plate": Color(1.7, 1.0, 0.42), "juke_beam": Color(0.75, 0.5, 0.27)}[id]
		if id == "juke_beam":
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			m.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		made[id] = m
	return made


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out) if out.begins_with("res://") else out)
	_run.call_deferred()


func _run() -> void:
	var made := looks()
	var world := Node3D.new()
	root.add_child(world)
	var env := Environment.new()  # as main.gd
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("241610")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("4a4440")
	env.ambient_light_energy = 0.45
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.95
	env.glow_enabled = true
	env.glow_intensity = 0.3
	env.glow_bloom = 0.05
	env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)
	for l: Array in [[Vector3(-1.6, 3.4, 3.0), Color("ffc08a"), 2.2], [Vector3(2.4, 2.4, 2.8), Color("ffb070"), 1.4]]:
		var lamp := OmniLight3D.new()
		lamp.position = l[0]
		lamp.light_color = l[1]
		lamp.light_energy = l[2]
		lamp.omni_range = 8.0
		world.add_child(lamp)
	var i := 0
	for id: String in ["totem_a", "totem_b", "jukebox_carved", "totem_c", "totem_d"]:
		var n := (load("res://models/%s.glb" % id) as PackedScene).instantiate() as Node3D
		n.position = Vector3((i - 2) * 1.25, 1.1 if i == 2 else 0.0, 0.0)
		world.add_child(n)
		for q in n.find_children("*", "MeshInstance3D", true, false):
			var mi := q as MeshInstance3D
			for s in mi.mesh.get_surface_count():
				mi.set_surface_override_material(s, made[mi.mesh.surface_get_material(s).resource_name])
		i += 1
	var cam := Camera3D.new()
	cam.fov = 40
	world.add_child(cam)
	for shot: Array in [["together", Vector3(0, 1.9, 6.4), Vector3(0, 1.75, 0)], ["near", Vector3(-1.9, 1.9, 2.3), Vector3(-1.9, 1.75, 0)],
			["jukebox", Vector3(0.5, 1.75, 2.0), Vector3(0, 1.5, 0)]]:
		cam.look_at_from_position(shot[1], shot[2])
		await create_timer(0.5).timeout
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(out.path_join("%s.png" % shot[0]))
		print("SHOT ", shot[0])
	quit()
