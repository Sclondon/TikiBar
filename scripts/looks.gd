class_name Looks
extends RefCounted
## What each named material of the bar's models looks like. The models carry only material names, so every model that
## says "koa" shares one material and one picture (textures/koa.png), and a picture is loaded once.
## A model whose materials are not named here keeps the ones it was exported with.

const PICTURED := {  # name: roughness
	"bamboo": 0.55, "thatch": 0.95, "planks": 0.8, "weave": 0.9, "carved": 0.75, "koa": 0.35, "glaze": 0.25,
	"coconut": 0.9, "rope": 0.95, "tapa": 0.9, "wicker": 0.85, "fabric": 0.95, "bits": 0.38, "leaves": 0.85, "brass": 0.32}

## Whatever glows on the jukebox, by material name: `set_glow` gives them all the mood's colour. A new part that should
## follow the mood only needs its name here.
const GLOWS := {"neon": 1.0, "juke_tubes": 2.0, "juke_plate": 1.7, "juke_beam": 0.75}  # and how strongly (over 1 blooms)

const CARVED := ["totem", "totem_lit", "juke_body"]

static var uplight := 1.0  # the lamps at the totems' feet, and what glows on the totems: strengths, 0 = off
static var totem_glow := 1.0
static var totem_breath := 0.14  # how far that glow slowly sinks and swells, 0..1

static var _made := {}
static var _carved := {}
static var _totem_up := Color(1.0, 0.6, 0.3)
static var _totem_glow := Color(1.0, 0.42, 0.24)
static var _glow := Color("ff7a45")
static var _glowing: Array[BaseMaterial3D] = []


static func named(id: String) -> StandardMaterial3D:
	if _made.has(id):
		return _made[id]
	var m := StandardMaterial3D.new()
	m.resource_name = id
	if PICTURED.has(id):
		m.albedo_texture = load("res://textures/%s.png" % id)
		m.roughness = PICTURED[id]
		if id == "leaves":  # single skins: both sides are drawn
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		if id == "brass":  # a shine on painted metal: true metal goes black here with nothing to reflect
			m.metallic_specular = 0.9
			m.rim_enabled = true
			m.rim = 0.35
	else:
		match id:
			"bottles":
				m.albedo_texture = load("res://textures/bottles.png")
				m.roughness = 0.12
				m.metallic_specular = 0.7
				m.emission_enabled = true  # what the lit panel behind the shelf sends through glass and drink, in the panel's colour
				m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
				m.emission = Color(1.0, 0.82, 0.54)
				m.emission_texture = load("res://textures/bottles_glow.png")
				m.emission_energy_multiplier = 0.85
				m.cull_mode = BaseMaterial3D.CULL_DISABLED  # not needed, but so bottles, fruit and leaves are one program to compile
			"food", "food_leaf":  # fruit, leaves and spices; leaves and petals are single skins, drawn from both sides
				m.albedo_texture = load("res://textures/food.png")
				m.roughness = 0.34 if id == "food" else 0.5
				m.metallic_specular = 0.45
				m.emission_enabled = true  # light coming through the flesh and leaves
				m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
				m.emission = Color.WHITE
				m.emission_texture = m.albedo_texture
				m.cull_mode = BaseMaterial3D.CULL_DISABLED
				m.emission_energy_multiplier = 0.16
			"bone":
				m.albedo_color = Color(0.93, 0.87, 0.74)
				m.roughness = 0.6
			"shadow":
				m.albedo_color = Color(0.08, 0.05, 0.03)
			"lamp_glow":  # glows by itself, never washed white by its own lamp
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				m.albedo_color = Color("ffb04a")
			"steel":
				m.albedo_color = Color(0.5, 0.52, 0.52)
				m.metallic_specular = 0.8
				m.roughness = 0.35
			"glassware":
				m.albedo_color = Color(0.8, 0.92, 0.92, 0.3)
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				m.roughness = 0.1
			"glow_panel", "bar_stone":  # the lit panels behind the bottles, and the lit stone under the drinks: pale, the mood colours them
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				m.albedo_texture = load("res://textures/onyx.png")
				m.albedo_color = Color(0.86, 0.7, 0.5)
			"bits_glow":  # lanterns, puffer lamps, the fridges' insides
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				m.albedo_texture = load("res://textures/bits.png")
				m.albedo_color = Color(0.92, 0.76, 0.56)
			"pool":  # lamp light lying on a floor or table: added to what is under it
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
				m.albedo_texture = load("res://textures/pool.png")
				m.albedo_color = Color(1, 1, 1, 0.38)
			"neon":
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				m.albedo_color = Color("ff7a45")
			"holo":
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
				m.albedo_color = Color(0.3, 0.9, 0.95, 0.13)
			"juke_tubes", "juke_plate", "juke_beam":  # painted in greys: the mood gives the colour
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				m.albedo_texture = load("res://textures/jukebox.png")
				if id == "juke_beam":  # one upright card on the tower's axis that turns to face the camera
					m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
					m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
					m.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
					m.cull_mode = BaseMaterial3D.CULL_DISABLED
			"bar_wash":  # light spilling from hidden strips, added to what it falls on
				return _keep(id, OutsideScene.light("halo", Color(0, 0, 0, 0)))
			"totem_halo":  # the lamps at the totems' feet: their lenses and the haze over them
				return _keep(id, OutsideScene.light("halo", Color(0, 0, 0, 0)))
			"daylight":  # what comes in at the portholes
				return _keep(id, OutsideScene.light("halo", Color(0, 0, 0, 0)))
			"veil":  # the glass clouded over, while the view behind it changes
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				m.cull_mode = BaseMaterial3D.CULL_DISABLED
				m.render_priority = 5  # over the rain on the same glass
			_:
				return null
	return _keep(id, m)


## The carved wood with a light picture of its own (shaders/totem.gdshader): "totem" is the plain wood, "totem_lit" the same
## with its eyes, mouth or edges glowing. Both have the lamps at their feet.
static func carved(id: String) -> ShaderMaterial:
	if _carved.has(id):
		return _carved[id]
	var m := ShaderMaterial.new()
	m.resource_name = id
	m.shader = load("res://shaders/totem.gdshader")
	var sheet := "jukebox" if id == "juke_body" else "totems"
	m.set_shader_parameter("wood", load("res://textures/%s.png" % sheet))
	m.set_shader_parameter("cuts", load("res://textures/%s_normal.png" % sheet))
	m.set_shader_parameter("rough", 0.5 if id == "juke_body" else 0.6)
	if id != "juke_body":
		m.set_shader_parameter("light", load("res://textures/totems_light.png"))
	_carved[id] = m
	return m


## The mood's two totem colours, at the strengths above. (The haze is faint, and belongs to the lamps.)
static func light_totems(up: Color, glow: Color) -> void:
	_totem_up = up
	_totem_glow = glow
	for id: String in ["totem", "totem_lit"]:
		var m := carved(id)
		m.set_shader_parameter("up_colour", Vector3(up.r, up.g, up.b))
		m.set_shader_parameter("up", uplight * 2.6)
		m.set_shader_parameter("glow_colour", Vector3(glow.r, glow.g, glow.b))
		m.set_shader_parameter("glow", totem_glow if id == "totem_lit" else 0.0)
		m.set_shader_parameter("breath", totem_breath)
		m.set_shader_parameter("hot", 0.28 * clampf(1.0 - (glow.r - glow.b), 0.0, 1.0))  # fire keeps its orange; cool lights go paler
	named("totem_halo").albedo_color = Color(up.r, up.g, up.b, clampf(uplight * 0.55, 0.0, 1.0))


## After a strength has been changed (the dev panel).
static func relight_totems() -> void:
	light_totems(_totem_up, _totem_glow)


## The look a model's material name stands for, or null.
static func look(id: String) -> Material:
	return carved(id) if id in CARVED else named(id) as Material


static func _keep(id: String, m: StandardMaterial3D) -> StandardMaterial3D:
	m.resource_name = id
	_made[id] = m
	return m


## The mood's colour on everything that glows on the jukebox (see GLOWS), each keeping its own strength.
static func set_glow(c: Color) -> void:
	_glow = c
	for m in _glowing:
		_tint(m)


static func _tint(m: BaseMaterial3D) -> void:
	var k: float = GLOWS[m.resource_name]
	m.albedo_color = Color(_glow.r * k, _glow.g * k, _glow.b * k)


static func _glows(m: Material) -> void:
	if m is BaseMaterial3D and m.resource_name in GLOWS and not m in _glowing:
		_glowing.append(m)
		_tint(m)


## Gives every mesh under `root` its named looks.
static func dress(root: Node) -> void:
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		for s in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(s)
			var its := look(src.resource_name) if src else null
			if its:
				mi.set_surface_override_material(s, its)
			_glows(its if its else src)


## Melts many copies of models into one mesh a material: a whole shelf of bottles is one draw.
## `items` is a list of [model: Node3D, where: Transform3D].
static func melt(items: Array) -> MeshInstance3D:
	var tools := {}  # material -> SurfaceTool
	for it in items:
		var model: Node3D = it[0]
		var where: Transform3D = it[1]
		var meshes := model.find_children("*", "MeshInstance3D", true, false)
		if model is MeshInstance3D:
			meshes.append(model)
		for n in meshes:
			var mi := n as MeshInstance3D
			var local := Transform3D.IDENTITY
			var up: Node = mi
			while up != model:
				local = (up as Node3D).transform * local
				up = up.get_parent()
			for s in mi.mesh.get_surface_count():
				var src := mi.mesh.surface_get_material(s)
				var its: Material = look(src.resource_name) if src else null
				if its == null:
					its = src
				if not tools.has(its):
					var st := SurfaceTool.new()
					st.begin(Mesh.PRIMITIVE_TRIANGLES)
					tools[its] = st
				(tools[its] as SurfaceTool).append_from(mi.mesh, s, where * local)
	var mesh := ArrayMesh.new()
	for its in tools:
		(tools[its] as SurfaceTool).commit(mesh)
		mesh.surface_set_material(mesh.get_surface_count() - 1, its)
	var out := MeshInstance3D.new()
	out.mesh = mesh
	return out
