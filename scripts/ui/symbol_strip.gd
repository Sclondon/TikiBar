class_name SymbolStrip
extends Control
## One row of symbols to pick from, slid sideways by a finger or the mouse; a drag that goes up or down is left to the
## card it stands in, which scrolls. What does not fit runs off the edge, so it is plain there is more.

signal picked(id: String)

const GAP := 8.0
const DEAD := 10.0  # a press may wander this far (UI units, about 5 page pixels) and still be a tap

var buttons := {}  # id -> TikiButton
var _px := 84.0
var _row := Control.new()
var _at := 0.0  # how far it is slid
var _flow := 0.0  # its speed after a flick
var _finger := 0
var _from := Vector2.INF
var _sideways := false


static func make(ids: Array, px: float) -> SymbolStrip:
	var s := SymbolStrip.new()
	s._px = px
	s.clip_contents = true
	s.mouse_filter = Control.MOUSE_FILTER_PASS  # so that touches go on up: button, row, card
	s.custom_minimum_size = Vector2(0, px + 6)
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s._row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	s.add_child(s._row)
	for i in ids.size():
		var b := TikiButton.make(ids[i], px)
		b.position = Vector2(i * (px + GAP), 1)
		b.size = Vector2(px, px)
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.pressed.connect(s.picked.emit.bind(ids[i]))
		s._row.add_child(b)
		s.buttons[ids[i]] = b
	s.resized.connect(s._slide.bind(0.0))
	return s


func choose(ids: Array) -> void:
	for id: String in buttons:
		buttons[id].selected = id in ids


## Slides so that a symbol is in the middle.
func bring(id: String) -> void:
	if buttons.has(id):
		_at = buttons[id].position.x + _px * 0.5 - size.x * 0.5
	_slide(0.0)


func _length() -> float:
	return buttons.size() * (_px + GAP) - GAP


func _slide(by: float) -> void:
	var over := _length() - size.x
	_at = clampf(_at + by, 0.0, over) if over > 0.0 else over * 0.5  # a short row stands in the middle
	_row.position.x = -_at


func _gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed and _from == Vector2.INF:
			_finger = event.index  # (never assume it is 0: iPhones number touches as they like)
			_from = event.position
			_sideways = false
			_flow = 0.0
		elif not event.pressed and event.index == _finger:
			_from = Vector2.INF
	elif event is InputEventScreenDrag and _from != Vector2.INF and event.index == _finger:
		var gone: Vector2 = event.position - _from
		if not _sideways:
			if absf(gone.y) > DEAD and absf(gone.y) >= absf(gone.x):
				_from = Vector2.INF  # up or down: the card's
				return
			if absf(gone.x) <= DEAD:
				accept_event()  # not sure yet: nothing moves
				return
			_sideways = true
			propagate_notification(NOTIFICATION_SCROLL_BEGIN)  # the button under the finger is not pressed after all
		_slide(-event.relative.x)
		_flow = lerpf(_flow, -event.velocity.x, 0.5)
		accept_event()


func _process(delta: float) -> void:
	if _from == Vector2.INF and absf(_flow) > 8.0:
		_slide(_flow * delta)
		_flow *= exp(-delta * 5.0)
