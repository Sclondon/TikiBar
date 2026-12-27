class_name OrbitCam
extends Camera3D
## Looks round the bar: one finger (or the mouse) drags to turn, two fingers pinch (or the wheel) to come closer.
## `look_at_spot` glides in to a drink and shifts the picture so it sits clear of the card; `overview` glides back.

signal dragged

var target := Vector3(0, 1.6, -0.5)
var yaw := 0.0  # radians, 0 = facing the bar
var pitch := -0.12
var dist := 7.0
var frame_width := 3.3  # metres of bar the overview fits across the screen
var frame_height := 3.5
var yaw_limit := deg_to_rad(55.0)
var pitch_min := deg_to_rad(-38.0)
var pitch_max := deg_to_rad(12.0)
var dist_min := 0.6
var dist_max := 11.0
var room_half_width := 3.0  # the camera stays inside the side walls

var _goal_target := Vector3(0, 1.6, -0.5)
var _goal_dist := 7.0
var _goal_offset := Vector2.ZERO
var _touches := {}
var _pinch_from := 0.0
var _vel := Vector2.ZERO  # drag fling, radians a second
var _overview := true


func _ready() -> void:
	fov = 42.0
	near = 0.05
	far = 60.0
	get_viewport().size_changed.connect(_fit)
	_fit()
	dist = _goal_dist
	_apply()


func fit_distance() -> float:
	var vp := get_viewport().get_visible_rect().size
	var aspect: float = vp.x / max(vp.y, 1.0)
	var half_v := deg_to_rad(fov) * 0.5
	var half_h := atan(tan(half_v) * aspect)
	return max(frame_height * 0.5 / tan(half_v), frame_width * 0.5 / tan(half_h))


func _fit() -> void:
	if _overview:
		_goal_dist = fit_distance()


func overview() -> void:
	_overview = true
	_goal_target = Vector3(0, 1.6, -0.5)
	_goal_dist = fit_distance()
	_goal_offset = Vector2.ZERO


## Glide in to `spot`; `screen_shift` moves where it sits on screen (fractions of the view: +x right, +y up).
func look_at_spot(spot: Vector3, close: float, screen_shift: Vector2) -> void:
	_overview = false
	_goal_target = spot
	_goal_dist = close
	var half_v := tan(deg_to_rad(fov) * 0.5) * close
	var vp := get_viewport().get_visible_rect().size
	var half_h: float = half_v * vp.x / max(vp.y, 1.0)
	_goal_offset = Vector2(-screen_shift.x * 2.0 * half_h, -screen_shift.y * 2.0 * half_v)
	yaw = clamp(yaw, -0.5, 0.5)
	pitch = clamp(pitch, -0.35, 0.1)


func _process(delta: float) -> void:
	var k := 1.0 - exp(-delta * 5.0)
	target = target.lerp(_goal_target, k)
	dist = lerp(dist, _goal_dist, k)
	h_offset = lerp(h_offset, _goal_offset.x, k)
	v_offset = lerp(v_offset, _goal_offset.y, k)
	if _touches.is_empty() and _vel.length() > 0.001:
		yaw = clamp(yaw + _vel.x * delta, -yaw_limit, yaw_limit)
		pitch = clamp(pitch + _vel.y * delta, pitch_min, pitch_max)
		_vel *= exp(-delta * 4.0)
	_apply()


func _apply() -> void:
	var b := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch)
	var p := target + b * Vector3(0, 0, dist)
	p.x = clamp(p.x, -room_half_width, room_half_width)
	p.y = max(p.y, 0.25)
	global_transform = Transform3D(Basis.looking_at(target - p, Vector3.UP), p)


func handle(event: InputEvent) -> bool:
	if event is InputEventScreenTouch:
		if event.pressed:
			_touches[event.index] = event.position
			_vel = Vector2.ZERO
			if _touches.size() == 2:
				_pinch_from = _spread()
		else:
			_touches.erase(event.index)
		return false
	if event is InputEventScreenDrag and _touches.has(event.index):
		var last: Vector2 = _touches[event.index]
		_touches[event.index] = event.position
		var vp := get_viewport().get_visible_rect().size
		if _touches.size() == 1:
			var d: Vector2 = (event.position - last) / max(vp.y, 1.0) * 2.6
			yaw = clamp(yaw - d.x, -yaw_limit, yaw_limit)
			pitch = clamp(pitch - d.y, pitch_min, pitch_max)
			_vel = Vector2(-d.x, -d.y) / max(get_process_delta_time(), 0.008) * 0.5
			dragged.emit()
		elif _touches.size() == 2:
			var s := _spread()
			if _pinch_from > 1.0 and s > 1.0:
				_zoom(_pinch_from / s)
			_pinch_from = s
		return true
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom(0.9)
			return true
		if event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom(1.1)
			return true
	if event is InputEventMagnifyGesture:
		_zoom(1.0 / event.factor)
		return true
	return false


func _zoom(f: float) -> void:
	_overview = false
	_goal_dist = clamp(_goal_dist * f, dist_min, dist_max)
	dist = clamp(dist * f, dist_min, dist_max)


func _spread() -> float:
	var p: Array = _touches.values()
	return (p[0] as Vector2).distance_to(p[1]) if p.size() >= 2 else 0.0
