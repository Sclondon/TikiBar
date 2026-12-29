class_name DrinkShelf
extends Node3D
## The drinks standing on the counter, in their light versions, melted into a few meshes for each quarter of the ring:
## 56 drinks cost about as many draws as a dozen used to. The one being shown is left out (main.gd draws it whole).

const QUARTERS := 4

var _items := {}  # id -> [quarter, parts]
var _away := {}  # ids not standing in their places just now
var _made := [[], [], [], []]
var _stale := {}


## Sets the counter out afresh: `items` is id -> [Transform3D, drink].
func set_out(items: Dictionary) -> void:
	_items.clear()
	for id in items:
		var at: Transform3D = items[id][0]
		var parts := []
		for p: Array in DrinkDress.parts(items[id][1], true):
			parts.append([p[0], at * (p[1] as Transform3D)])
		_items[id] = [int(floor(fposmod(atan2(at.origin.x, at.origin.z) + TAU / 8, TAU) / (TAU / QUARTERS))), parts]
	for q in QUARTERS:
		_stale[q] = true


## Takes a drink off the counter, or puts it back.
func show_drink(id: String, there: bool) -> void:
	if _away.has(id) == not there:
		return
	if there:
		_away.erase(id)
	else:
		_away[id] = true
	if _items.has(id):
		_stale[_items[id][0]] = true


func forget_away() -> void:
	_away.clear()


func _process(_delta: float) -> void:
	for q: int in _stale:
		for n: Node in _made[q]:
			n.queue_free()
		var parts := []
		for id in _items:
			if _items[id][0] == q and not _away.has(id):
				parts.append_array(_items[id][1])
		_made[q] = DrinkModels.melt(parts)
		for n: Node in _made[q]:
			(n as MeshInstance3D).layers = 1 | BarRoom.BACKLIT_LAYER
			add_child(n)
	_stale.clear()
