class_name OutsideScene
extends Node3D
## What every view outside the portholes shares: parts of the models in models/outside_*.glb, dressed in the one outside
## shader or as added light. Each view (scenes/outside/) is a small script on top of this.

const SHADER := preload("res://shaders/outside.gdshader")

var flash := 0.0  # lightning just now, 0..1: the room's daylight takes it up (moods.gd)


## Takes the named mesh out of a model and shows it in `mat`.
func part(model: Node, id: String, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = (model.find_child(id, true, false) as MeshInstance3D).mesh
	mi.name = id
	return _show(mi, mat)


func mesh(path: String, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = load(path)
	return _show(mi, mat)


func _show(mi: MeshInstance3D, mat: Material) -> MeshInstance3D:
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


func solid(picture: String, settings: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("picture", load("res://textures/%s.png" % picture))
	for k: String in settings:
		m.set_shader_parameter(k, settings[k])
	return m


## Light added to what is behind it (the same kind of material as the room's lamp pools).
static func light(picture: String, tint: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_texture = load("res://textures/%s.png" % picture)
	m.albedo_color = tint
	return m
