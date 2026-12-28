class_name TikiIcon
extends Control
## A symbol drawn with lines and shapes (sharp at any size, no pictures): plus, close, check, edit, trash, star,
## jigger, shaker, lime, note, drag; and, through DrinkIcon, every glass, garnish and kind of ice by its own id.

@export var icon := "plus":
	set(v):
		icon = v
		queue_redraw()
@export var colour := TikiStyle.CREAM:
	set(v):
		colour = v
		queue_redraw()
@export var filled := true:
	set(v):
		filled = v
		queue_redraw()
@export var line := 0.09  # stroke width as a share of the icon's size


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _draw() -> void:
	draw_icon(self, icon, Rect2(Vector2.ZERO, size), colour, line, filled)


static func _pts(r: Rect2, pts: Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for p in pts:
		out.append(r.position + Vector2(p.x * r.size.x, p.y * r.size.y))
	return out


static func draw_icon(ci: CanvasItem, name: String, rect: Rect2, c: Color, line := 0.09, filled := true) -> void:
	var s: float = min(rect.size.x, rect.size.y)
	var r := Rect2(rect.position + (rect.size - Vector2(s, s)) * 0.5, Vector2(s, s))
	var w: float = max(1.5, s * line)
	var P := func(pts: Array) -> PackedVector2Array: return _pts(r, pts)
	var at := func(x: float, y: float) -> Vector2: return r.position + Vector2(x, y) * s
	if DrinkIcon.draw(ci, name, r, c, w):  # glasses, ice, garnishes: traced from the models
		return
	match name:
		"plus":
			ci.draw_line(at.call(0.5, 0.18), at.call(0.5, 0.82), c, w * 1.2, true)
			ci.draw_line(at.call(0.18, 0.5), at.call(0.82, 0.5), c, w * 1.2, true)
		"minus":
			ci.draw_line(at.call(0.22, 0.5), at.call(0.78, 0.5), c, w * 1.2, true)
		"close":
			ci.draw_line(at.call(0.24, 0.24), at.call(0.76, 0.76), c, w * 1.2, true)
			ci.draw_line(at.call(0.76, 0.24), at.call(0.24, 0.76), c, w * 1.2, true)
		"check":
			ci.draw_polyline(P.call([Vector2(0.18, 0.52), Vector2(0.42, 0.74), Vector2(0.82, 0.26)]), c, w * 1.2, true)
		"edit":  # a pencil on the slant
			var body: PackedVector2Array = P.call([Vector2(0.66, 0.16), Vector2(0.84, 0.34), Vector2(0.38, 0.8), Vector2(0.2, 0.62)])
			ci.draw_polyline(body + PackedVector2Array([body[0]]), c, w, true)
			ci.draw_colored_polygon(P.call([Vector2(0.2, 0.62), Vector2(0.38, 0.8), Vector2(0.14, 0.86)]), c)
			ci.draw_line(at.call(0.57, 0.25), at.call(0.75, 0.43), c, w, true)
		"trash":
			ci.draw_line(at.call(0.18, 0.27), at.call(0.82, 0.27), c, w, true)
			ci.draw_polyline(P.call([Vector2(0.4, 0.27), Vector2(0.42, 0.15), Vector2(0.58, 0.15), Vector2(0.6, 0.27)]), c, w * 0.8, true)
			ci.draw_polyline(P.call([Vector2(0.26, 0.33), Vector2(0.31, 0.86), Vector2(0.69, 0.86), Vector2(0.74, 0.33)]), c, w, true)
			ci.draw_line(at.call(0.43, 0.42), at.call(0.44, 0.76), c, w * 0.7, true)
			ci.draw_line(at.call(0.57, 0.42), at.call(0.56, 0.76), c, w * 0.7, true)
		"star":
			var pts := PackedVector2Array()
			for i in 10:
				var a := -PI / 2 + i * PI / 5
				var rr := 0.46 if i % 2 == 0 else 0.2
				pts.append(at.call(0.5 + cos(a) * rr, 0.53 + sin(a) * rr))
			if filled:
				ci.draw_colored_polygon(pts, c)
			else:
				ci.draw_polyline(pts + PackedVector2Array([pts[0]]), c, w * 0.75, true)
		"jigger":  # two cones point to point
			ci.draw_colored_polygon(P.call([Vector2(0.28, 0.12), Vector2(0.72, 0.12), Vector2(0.53, 0.48), Vector2(0.47, 0.48)]), c)
			ci.draw_colored_polygon(P.call([Vector2(0.47, 0.52), Vector2(0.53, 0.52), Vector2(0.76, 0.88), Vector2(0.24, 0.88)]), c)
		"shaker":
			ci.draw_colored_polygon(P.call([Vector2(0.3, 0.36), Vector2(0.7, 0.36), Vector2(0.64, 0.9), Vector2(0.36, 0.9)]), c)
			ci.draw_colored_polygon(P.call([Vector2(0.33, 0.31), Vector2(0.67, 0.31), Vector2(0.6, 0.18), Vector2(0.4, 0.18)]), c)
			ci.draw_circle(at.call(0.5, 0.13), s * 0.06, c)
		"lime":  # a lime wheel
			var mid: Vector2 = at.call(0.5, 0.5)
			ci.draw_arc(mid, s * 0.38, 0, TAU, 40, c, w, true)
			for i in 8:
				var a := i * TAU / 8 + 0.2
				ci.draw_line(mid, mid + Vector2(cos(a), sin(a)) * s * 0.3, c, w * 0.6, true)
		"note":  # a little paper with lines
			ci.draw_polyline(P.call([Vector2(0.24, 0.14), Vector2(0.64, 0.14), Vector2(0.78, 0.28), Vector2(0.78, 0.86),
				Vector2(0.24, 0.86), Vector2(0.24, 0.14)]), c, w * 0.8, true)
			for y in [0.4, 0.55, 0.7]:
				ci.draw_line(at.call(0.34, y), at.call(0.68, y), c, w * 0.6, true)
		"drag":  # a finger tip between two curved arrows
			ci.draw_circle(at.call(0.5, 0.56), s * 0.12, c)
			ci.draw_arc(at.call(0.5, 0.62), s * 0.36, PI * 1.12, PI * 1.42, 16, c, w * 0.8, true)
			ci.draw_arc(at.call(0.5, 0.62), s * 0.36, PI * 1.58, PI * 1.88, 16, c, w * 0.8, true)
			var l0: Vector2 = at.call(0.5, 0.62) + Vector2(cos(PI * 1.12), sin(PI * 1.12)) * s * 0.36
			var r0: Vector2 = at.call(0.5, 0.62) + Vector2(cos(PI * 1.88), sin(PI * 1.88)) * s * 0.36
			ci.draw_colored_polygon(PackedVector2Array([l0 + Vector2(-0.09, 0.0) * s, l0 + Vector2(0.07, -0.06) * s, l0 + Vector2(0.05, 0.1) * s]), c)
			ci.draw_colored_polygon(PackedVector2Array([r0 + Vector2(0.09, 0.0) * s, r0 + Vector2(-0.07, -0.06) * s, r0 + Vector2(-0.05, 0.1) * s]), c)
		"rocks":
			_glass(ci, r, c, w, [Vector2(0.24, 0.3), Vector2(0.28, 0.86), Vector2(0.72, 0.86), Vector2(0.76, 0.3)], 0.5)
		"highball":
			_glass(ci, r, c, w, [Vector2(0.32, 0.1), Vector2(0.34, 0.9), Vector2(0.66, 0.9), Vector2(0.68, 0.1)], 0.3)
		"coupe":
			ci.draw_polyline(P.call([Vector2(0.14, 0.2), Vector2(0.24, 0.38), Vector2(0.4, 0.47), Vector2(0.6, 0.47),
				Vector2(0.76, 0.38), Vector2(0.86, 0.2)]), c, w, true)
			ci.draw_colored_polygon(P.call([Vector2(0.2, 0.3), Vector2(0.8, 0.3), Vector2(0.74, 0.38), Vector2(0.6, 0.45),
				Vector2(0.4, 0.45), Vector2(0.26, 0.38)]), Color(c, 0.6))
			ci.draw_line(at.call(0.5, 0.47), at.call(0.5, 0.84), c, w, true)
			ci.draw_line(at.call(0.32, 0.86), at.call(0.68, 0.86), c, w, true)
		"hurricane":
			var outline := [Vector2(0.3, 0.08), Vector2(0.37, 0.25), Vector2(0.32, 0.42), Vector2(0.36, 0.6),
				Vector2(0.46, 0.7), Vector2(0.54, 0.7), Vector2(0.64, 0.6), Vector2(0.68, 0.42), Vector2(0.63, 0.25), Vector2(0.7, 0.08)]
			ci.draw_polyline(P.call(outline), c, w, true)
			ci.draw_colored_polygon(P.call([Vector2(0.33, 0.33), Vector2(0.67, 0.33), Vector2(0.68, 0.42), Vector2(0.64, 0.6),
				Vector2(0.54, 0.68), Vector2(0.46, 0.68), Vector2(0.36, 0.6), Vector2(0.32, 0.42)]), Color(c, 0.6))
			ci.draw_line(at.call(0.5, 0.7), at.call(0.5, 0.86), c, w, true)
			ci.draw_line(at.call(0.34, 0.88), at.call(0.66, 0.88), c, w, true)
		"tiki_mug":
			var body: PackedVector2Array = P.call([Vector2(0.26, 0.12), Vector2(0.22, 0.5), Vector2(0.27, 0.88), Vector2(0.73, 0.88),
				Vector2(0.78, 0.5), Vector2(0.74, 0.12)])
			ci.draw_colored_polygon(body, c)
			var d := Color(c.darkened(0.6), 1.0)
			ci.draw_rect(Rect2(at.call(0.33, 0.33), Vector2(0.12, 0.08) * s), d)
			ci.draw_rect(Rect2(at.call(0.55, 0.33), Vector2(0.12, 0.08) * s), d)
			ci.draw_rect(Rect2(at.call(0.46, 0.44), Vector2(0.08, 0.14) * s), d)
			ci.draw_rect(Rect2(at.call(0.34, 0.64), Vector2(0.32, 0.1) * s), d)
			for i in 3:
				ci.draw_line(at.call(0.42 + i * 0.08, 0.64), at.call(0.42 + i * 0.08, 0.74), c, w * 0.4)
		"coconut":
			ci.draw_colored_polygon(P.call([Vector2(0.12, 0.42), Vector2(0.88, 0.42), Vector2(0.82, 0.62), Vector2(0.66, 0.8),
				Vector2(0.5, 0.85), Vector2(0.34, 0.8), Vector2(0.18, 0.62)]), c)
			ci.draw_line(at.call(0.14, 0.42), at.call(0.86, 0.42), c.lightened(0.5), w * 0.8, true)
			ci.draw_line(at.call(0.6, 0.4), at.call(0.72, 0.1), c, w * 0.6, true)
		_:
			ci.draw_circle(at.call(0.5, 0.5), s * 0.3, c)


static func _glass(ci: CanvasItem, r: Rect2, c: Color, w: float, outline: Array, fill: float) -> void:
	var pts := _pts(r, outline)
	ci.draw_polyline(pts, c, w, true)
	var y0: float = lerp(outline[1].y, outline[0].y, fill)
	var t: float = inverse_lerp(outline[1].y, outline[0].y, y0)
	var lx: float = lerp(outline[1].x, outline[0].x, t)
	var rx: float = lerp(outline[2].x, outline[3].x, t)
	ci.draw_colored_polygon(_pts(r, [Vector2(lx + 0.03, y0), Vector2(outline[1].x + 0.03, outline[1].y - 0.03),
		Vector2(outline[2].x - 0.03, outline[2].y - 0.03), Vector2(rx - 0.03, y0)]), Color(c, 0.6))
