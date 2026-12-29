class_name DrinkModels
extends RefCounted
## The pieces a drink is put together from (the vessel, the drink in it, ice, garnishes, umbrellas) and what they are made
## of. Every piece has a light twin for the bar (<name>_lo) and any number of them can be melted into one mesh a
## material, so a whole quarter of the counter is a handful of draws. Which pieces a drink has, and where: DrinkDress.

const FILES := ["tiki_mugs", "classic_glasses", "garnishes", "dressing"]

static var _pieces := {}  # name -> Mesh, as made in Blender
static var _tinted := {}  # name|colour|what -> the same, holding a colour
static var _looks := {}


static func piece(id: String) -> Mesh:
	if _pieces.is_empty():
		for file in FILES:
			var lib := (load("res://models/%s.glb" % file) as PackedScene).instantiate()
			for n in lib.find_children("*", "MeshInstance3D", true, false):
				_pieces[String(n.name)] = (n as MeshInstance3D).mesh
			lib.free()
	return _pieces.get(id)


## A piece in a drink's own colour. `what` changes what its shader takes it for (see tools/build_classics.py).
static func tinted(id: String, colour: Color, what := -1) -> Mesh:
	var key := "%s|%s|%d" % [id, colour.to_html(false), what]
	if not _tinted.has(key):
		if _tinted.size() > 400:  # colours tried out in the editor
			_tinted.clear()
		var src := piece(id)
		var a := src.surface_get_arrays(0)
		var n := (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		var cols := PackedColorArray()
		cols.resize(n)
		cols.fill(colour.srgb_to_linear())
		if a[Mesh.ARRAY_COLOR] != null:  # its own shades, in that colour
			var own: PackedColorArray = a[Mesh.ARRAY_COLOR]
			for i in n:
				cols[i] *= own[i]
		if what >= 0:
			var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
			for i in n:
				uv[i].x = what
			a[Mesh.ARRAY_TEX_UV] = uv
		a[Mesh.ARRAY_COLOR] = cols
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		m.surface_set_material(0, src.surface_get_material(0))
		_tinted[key] = m
	return _tinted[key]


## What a named material looks like. The drink shaders' ones come twice: the bar's dim when a card is open, the shown
## drink's (`shown`) do not.
static func look(id: String, shown := false) -> Material:
	if id not in ["drink_glass", "drink_sheen", "tiki_mugs", "drink_flame"]:
		return Looks.named(id)
	var key := id + ("_shown" if shown and id != "tiki_mugs" else "")
	if _looks.has(key):
		return _looks[key]
	if id == "tiki_mugs":
		var m := StandardMaterial3D.new()
		m.albedo_texture = load("res://textures/tiki_mugs.png")
		m.roughness_texture = m.albedo_texture  # glaze against bare wood and husk: kept in the picture's alpha
		m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_ALPHA
		m.normal_enabled = true
		m.normal_texture = load("res://textures/tiki_mugs_normal.png")
		m.metallic_specular = 0.6
		m.emission_enabled = true  # pale glaze goes grey in the lamps without a little of its own
		m.emission_texture = m.albedo_texture
		m.emission_energy_multiplier = 0.2
		m.rim_enabled = true  # light cannot come through a mug: the backlight (BarRoom.behind) draws its outline instead
		m.rim = 1.0
		m.rim_tint = 0.2
		m.resource_name = id
		_looks[key] = m
	elif id == "drink_flame":
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.vertex_color_use_as_albedo = true
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		m.resource_name = id
		_looks[key] = m
	else:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/%s.gdshader" % id)
		m.set_shader_parameter("shine", load("res://textures/drink_shine.png"))
		m.resource_name = id
		_looks[key] = m
	if shown and id in ["drink_glass", "drink_flame"]:  # over the dark curtain behind the shown drink (drink_light.gd)
		_looks[key].render_priority = DrinkLight.CURTAIN + 2
	return _looks[key]


## The lamps' light on everything drawn by the drink shaders: `bar` on the counter, `shown` on the drink over its card.
static func light(bar: Color, shown: Color) -> void:
	bar = _calm(bar)
	shown = _calm(shown)
	for id in ["drink_glass", "drink_sheen"]:
		(look(id) as ShaderMaterial).set_shader_parameter("lamp", Vector3(bar.r, bar.g, bar.b))
		(look(id, true) as ShaderMaterial).set_shader_parameter("lamp", Vector3(shown.r, shown.g, shown.b))


## The counter's backlight in everything it can shine through: `shown` is what the drink over its card still gets.
static func backlight(bar: Color, shown: Color) -> void:
	for id in ["drink_glass", "drink_sheen"]:
		(look(id) as ShaderMaterial).set_shader_parameter("back", Vector3(bar.r, bar.g, bar.b))
		(look(id, true) as ShaderMaterial).set_shader_parameter("back", Vector3(shown.r, shown.g, shown.b))


## Most of the way to white light of the same strength: in a blue room a drink must keep the colour it was given.
static func _calm(c: Color) -> Color:
	var l := c.r * 0.35 + c.g * 0.45 + c.b * 0.2
	return c.lerp(Color(l, l, l), 0.75)

## Melts pieces ([Mesh, Transform3D] each) into two meshes, one surface a material: the solid ones, which throw
## shadows, and the clear glass, which does not and is drawn after them.
static func melt(parts: Array, shown := false) -> Array[MeshInstance3D]:
	var solid := {}
	var clear := {}
	for p: Array in parts:
		var mesh: Mesh = p[0]
		for s in mesh.get_surface_count():
			var id := mesh.surface_get_material(s).resource_name
			var into := clear if id in ["drink_glass", "drink_flame"] else solid
			if not into.has(id):
				var st := SurfaceTool.new()
				st.begin(Mesh.PRIMITIVE_TRIANGLES)
				into[id] = st
			(into[id] as SurfaceTool).append_from(mesh, s, p[1])
	var out: Array[MeshInstance3D] = []
	for kinds: Dictionary in [solid, clear]:
		if kinds.is_empty():
			continue
		var mesh := ArrayMesh.new()
		for id: String in kinds:
			(kinds[id] as SurfaceTool).commit(mesh)
			mesh.surface_set_material(mesh.get_surface_count() - 1, look(id, shown))
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		if kinds == clear:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		out.append(mi)
	return out
