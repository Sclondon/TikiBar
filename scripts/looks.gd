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

static var _made := {}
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
			"totem", "juke_body":  # their own sheets: painted wood, and its grain and small cuts as a normal picture
				var sheet := "totems" if id == "totem" else "jukebox"
				m.albedo_texture = load("res://textures/%s.png" % sheet)
				m.normal_enabled = true
				m.normal_texture = load("res://textures/%s_normal.png" % sheet)
				m.roughness = 0.6 if id == "totem" else 0.5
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
			var look := named(src.resource_name) if src else null
			if look:
				mi.set_surface_override_material(s, look)
			_glows(look if look else src)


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
				var look: Material = named(src.resource_name) if src else null
				if look == null:
					look = src
				if not tools.has(look):
					var st := SurfaceTool.new()
					st.begin(Mesh.PRIMITIVE_TRIANGLES)
					tools[look] = st
				(tools[look] as SurfaceTool).append_from(mi.mesh, s, where * local)
	var mesh := ArrayMesh.new()
	for look in tools:
		(tools[look] as SurfaceTool).commit(mesh)
		mesh.surface_set_material(mesh.get_surface_count() - 1, look)
	var out := MeshInstance3D.new()
	out.mesh = mesh
	return out
