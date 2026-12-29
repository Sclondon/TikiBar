class_name OrbitCam
extends Camera3D
## Goes round the round bar: one finger (or the mouse) drags all the way round, with no stops; two fingers pinch (or the
## wheel) to come closer. It always looks from outside toward the middle, at a point that rides the ring the drinks
## stand on, so nothing in the room can get in the way and zooming in lands on the drinks.
## `look_at_spot` glides round to a drink and shifts the picture so it sits clear of the card; `overview` glides back
## out where it is.

signal dragged
signal turned(by: Vector2)  # a one-finger drag while `hold` is on (a drink is being shown): turns the drink instead

const RING := 2.73  # the ring the camera looks at: the drinks stand there (tools/room_shapes.py, DRINK_R)
const EDGE := 2.97  # the counter's outer edge

var hold := false
var yaw := 0.0  # radians round the bar, 0 = the front; grows without end
var pitch := -0.1
var dist := 4.0  # from the ring point to the camera
var ring := RING
var height := 1.85
var phone_width := 2.15  # metres of the counter's front across a portrait screen: close, the bar's sides cropped
var frame_height := 3.5  # metres top to bottom at the counter on a wide screen
var phone_fov := 58.0
var wide_fov := 42.0
var phone_height := 2.05
var wide_height := 2.1
var pitch_min := deg_to_rad(-30.0)
var pitch_max := deg_to_rad(14.0)
var dist_min := 0.6
var dist_max := 4.6  # keeps the camera clear of the booths' tables (they start at 7.5 from the middle)

var _goal_yaw := 0.0  # only followed while gliding to a drink
var _gliding := false
var _goal_ring := RING
var _goal_height := 1.85
var _goal_pitch := -0.1
var _goal_dist := 4.0
var _goal_offset := Vector2.ZERO
var _touches := {}
var _pinch_from := 0.0
var _vel := Vector2.ZERO  # drag fling, radians a second
var _overview := true
var _settling := false  # pitch still easing to its goal
var _move := 1.0  # how far a timed move (to a drink, or back) has come, 0..1
var _takes := 0.5  # seconds that move takes
var _wait := 0.0
var _from := {}


func _ready() -> void:
	near = 0.05
	far = 60.0
	get_viewport().size_changed.connect(_fit)
	_fit()
	dist = _goal_dist
	height = _goal_height
	pitch = _goal_pitch
	_apply()


func portrait() -> bool:
	var vp := get_viewport().get_visible_rect().size
	return vp.y >= vp.x * 0.9


func _half_tan() -> Vector2:
	var vp := get_viewport().get_visible_rect().size
	var v := tan(deg_to_rad(fov) * 0.5)
	return Vector2(v * vp.x / maxf(vp.y, 1.0), v)


func fit_distance() -> float:
	var t := _half_tan()
	var d := phone_width * 0.5 / t.x if portrait() else frame_height * 0.5 / t.y
	return clampf(d, dist_min, dist_max)


func _fit() -> void:
	fov = phone_fov if portrait() else wide_fov
	if _overview:
		overview()


func overview() -> void:
	_overview = true
	_gliding = false
	_settling = true
	_goal_ring = RING
	_goal_height = phone_height if portrait() else wide_height
	_goal_pitch = -0.08
	_goal_dist = fit_distance()
	_goal_offset = Vector2.ZERO
	if _from_drink:
		_set_off(0.55, 0.1)
	_from_drink = false


var _from_drink := false


## Glide round to `spot`; `screen_shift` moves where it sits on screen (fractions of the view: +x right, +y up).
func look_at_spot(spot: Vector3, close: float, screen_shift: Vector2) -> void:
	_overview = false
	_gliding = true
	_settling = true
	_vel = Vector2.ZERO
	_goal_yaw = yaw + wrapf(atan2(spot.x, spot.z) - yaw, -PI, PI)  # the short way round
	_goal_ring = Vector2(spot.x, spot.z).length()
	_goal_height = spot.y
	_goal_pitch = -0.2
	_goal_dist = close
	var t := _half_tan() * close
	_goal_offset = Vector2(-screen_shift.x * 2.0 * t.x, -screen_shift.y * 2.0 * t.y)
	_from_drink = true
	_set_off(0.45 + 0.2 * absf(_goal_yaw - yaw) / PI, 0.0)  # a little longer from the far side of the bar


## Starts a move from wherever the camera is now, even in the middle of another.
func _set_off(seconds: float, wait: float) -> void:
	_from = {"yaw": yaw, "pitch": pitch, "ring": ring, "height": height, "dist": dist, "offset": Vector2(h_offset, v_offset)}
	_move = 0.0
	_takes = seconds
	_wait = wait


## How far the move to a drink has come, 0..1 (1 = there).
func arrived() -> float:
	return _move


## There at once.
func arrive() -> void:
	_move = 1.0
	_vel = Vector2.ZERO
	if _gliding:
		yaw = _goal_yaw
	pitch = _goal_pitch
	ring = _goal_ring
	height = _goal_height
	dist = _goal_dist
	h_offset = _goal_offset.x
	v_offset = _goal_offset.y
	_apply()


func _process(delta: float) -> void:
	if _move < 1.0:
		_wait -= delta
		if _wait <= 0.0:
			_move = minf(_move + minf(delta, 0.05) / _takes, 1.0)
		var s := _move * _move * (3.0 - 2.0 * _move)
		ring = lerpf(_from["ring"], _goal_ring, s)
		height = lerpf(_from["height"], _goal_height, s)
		dist = lerpf(_from["dist"], _goal_dist, s)
		h_offset = lerpf(_from["offset"].x, _goal_offset.x, s)
		v_offset = lerpf(_from["offset"].y, _goal_offset.y, s)
		if _gliding:
			yaw = lerpf(_from["yaw"], _goal_yaw, s)
		if _settling:
			pitch = lerpf(_from["pitch"], _goal_pitch, s)
	else:
		var k := 1.0 - exp(-delta * 5.0)
		ring = lerpf(ring, _goal_ring, k)
		height = lerpf(height, _goal_height, k)
		dist = lerpf(dist, _goal_dist, k)
		h_offset = lerpf(h_offset, _goal_offset.x, k)
		v_offset = lerpf(v_offset, _goal_offset.y, k)
		if _gliding:
			yaw = lerpf(yaw, _goal_yaw, k)
		if _settling:
			pitch = lerpf(pitch, _goal_pitch, k)
	if _touches.is_empty() and _vel.length() > 0.001:
		yaw += _vel.x * delta
		pitch = clampf(pitch + _vel.y * delta, pitch_min, pitch_max)
		_vel *= exp(-delta * 3.0)
	_apply()


func _apply() -> void:
	var out := Vector3(sin(yaw), 0, cos(yaw))
	var target := out * ring + Vector3(0, height, 0)
	var p := target + Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch) * Vector3(0, 0, dist)
	p.y = maxf(p.y, 0.4)
	global_transform = Transform3D(Basis.looking_at(target - p, Vector3.UP), p)


func fingers() -> int:
	return _touches.size()


## A finger that has moved too little to be a drag: only remember where it is.
func keep(event: InputEventScreenDrag) -> void:
	if _touches.has(event.index):
		_touches[event.index] = event.position


func let_go() -> void:
	_touches.clear()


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
			var by: Vector2 = (event.position - last) / maxf(vp.y, 1.0)
			if hold:
				turned.emit(by)
				return true
			_gliding = false
			_settling = false
			# the counter's front follows the finger, a little faster so a full round is a few swipes
			var metres: float = by.x * 2.0 * dist * _half_tan().y
			var d := Vector2(-metres / EDGE * 1.35, -by.y * 1.6)
			yaw += d.x
			pitch = clampf(pitch + d.y, pitch_min, pitch_max)
			_vel = _vel.lerp(d / maxf(get_process_delta_time(), 0.008) * 0.7, 0.5)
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


## Coming closer also brings the look point down from the whole bar to the drinks on the counter.
func _zoom(f: float) -> void:
	_goal_dist = clampf(_goal_dist * f, dist_min, dist_max)
	if hold:
		return
	_overview = false
	var near_t := clampf(inverse_lerp(1.0, fit_distance(), _goal_dist), 0.0, 1.0)
	_goal_height = lerpf(1.3, phone_height if portrait() else wide_height, near_t)


func _spread() -> float:
	var p: Array = _touches.values()
	return (p[0] as Vector2).distance_to(p[1]) if p.size() >= 2 else 0.0
