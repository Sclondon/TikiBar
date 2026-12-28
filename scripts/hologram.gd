class_name Hologram
extends Node3D
## What stands over the jukebox: a mood's model in the one shared hologram look, playing its own clips and turning slowly.

const TURN := 0.22  # radians a second

var show_amount := 0.0:
	set(v):
		show_amount = v
		_mat.set_shader_parameter("show", v)
		visible = v > 0.001
var _mat := ShaderMaterial.new()
var _model: Node3D
var _player: AnimationPlayer
var _clips: PackedStringArray
var _next := 0


func _init() -> void:
	_mat.shader = load("res://shaders/hologram.gdshader")


## Swaps the model for this mood's.
func wear(mood: RoomMood) -> void:
	if _model:
		_model.queue_free()
	_model = (load(mood.hologram) as PackedScene).instantiate()
	add_child(_model)
	_model.scale = Vector3.ONE * mood.hologram_size
	_model.position.y = mood.hologram_up
	_mat.set_shader_parameter("body", mood.glow)
	_mat.set_shader_parameter("edge", mood.glow_edge)
	_mat.set_shader_parameter("foot", global_position.y)
	_mat.set_shader_parameter("marks", 0.75 if mood.hologram_picture != "" else 0.0)
	_mat.set_shader_parameter("picture", load(mood.hologram_picture) if mood.hologram_picture != "" else null)
	for n in _model.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		mi.material_override = _mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_player = _model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	_clips = mood.clips
	_next = 0
	if _clips.size() == 1:
		_player.get_animation(_clips[0]).loop_mode = Animation.LOOP_LINEAR
	else:
		_player.animation_finished.connect(func(_n: StringName) -> void: _play_next())
	_play_next()


func _play_next() -> void:
	_player.play(_clips[_next % _clips.size()], 0.25)
	_next += 1


func _process(delta: float) -> void:
	rotation.y = fmod(rotation.y + TURN * delta, TAU)
