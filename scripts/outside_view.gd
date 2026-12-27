class_name OutsideView
extends Node3D
## The one slot for what is outside the portholes. Set `scene` (in the editor or while running) and the old outside is
## swapped for it. An outside scene is a plain scene of its own (see scenes/outside/): the room's middle is its origin,
## the room's wall is 7.6 m out, and it is seen from inside only, through eight round holes 1.55 m across at 2.35 m up.

@export var scene: PackedScene:
	set(v):
		scene = v
		if is_inside_tree():
			_swap()

var current: Node3D


func _ready() -> void:
	_swap()


func _swap() -> void:
	if current:
		current.queue_free()
		current = null
	if scene:
		current = scene.instantiate() as Node3D
		add_child(current)
