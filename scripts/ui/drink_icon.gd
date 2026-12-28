class_name DrinkIcon
extends RefCounted
## The symbols of glasses, garnishes and the rest, drawn from shapes traced off the models themselves (GlassKinds.SHAPES,
## DressShapes.SHAPES), so a symbol always matches what lands on the bar. Ice, rims and "by itself" are drawn here.

## Garnishes wear their own colours: a lime wheel and a lemon wheel are one shape.
const TINTS := {"lime_wheel": "9ccf4a", "lime_wedge": "9ccf4a", "lime_shell": "6fb04a", "lemon_wheel": "f7d649", "lemon_twist": "f7d649",
	"orange_wheel": "f59a35", "orange_twist": "f59a35", "grapefruit_wedge": "f28b78", "pineapple_wedge": "f5cf52", "pineapple_leaves": "6fb04a",
	"cherry": "d8353a", "mint_sprig": "62b35a", "orchid": "dc8fd0", "cinnamon_stick": "c07a45", "grated_nutmeg": "c99a66", "olive": "a9b04a",
	"cucumber_slice": "a8d47a", "cucumber_ribbon": "a8d47a", "coffee_beans": "a06a44", "flame": "ff9a3c", "straw_paper": "f28b78", "straw_bamboo": "dcbc74",
	"straw_metal": "d3d8dc", "swizzle": "f0a030"}

static var _whole := {}  # name -> the silhouette in pieces that need no holes


## Draws `name` in a square, or says it does not know it.
static func draw(ci: CanvasItem, name: String, r: Rect2, c: Color, w: float) -> bool:
	if GlassKinds.SHAPES.has(name):
		_shape(ci, name, GlassKinds.SHAPES[name], r, c, w)
	elif DressShapes.SHAPES.has(name):
		_shape(ci, name, DressShapes.SHAPES[name], r, c, w)
		if name.ends_with("_wheel"):
			_slices(ci, r, c, w)
	else:
		return _drawn(ci, name, r, c, w)
	return true


## A citrus wheel's pith, over its disc.
static func _slices(ci: CanvasItem, r: Rect2, c: Color, w: float) -> void:
	var mid := r.get_center()
	var cut := Color(c.darkened(0.62), c.a)
	ci.draw_arc(mid, r.size.x * 0.40, 0, TAU, 32, cut, w * 0.45, true)
	for i in 8:
		var to := Vector2(cos(i * TAU / 8 + 0.39), sin(i * TAU / 8 + 0.39)) * r.size.x
		ci.draw_line(mid + to * 0.06, mid + to * 0.40, cut, w * 0.45, true)


static func _fit(r: Rect2, pts: PackedVector2Array) -> PackedVector2Array:
	return Transform2D(Vector2(r.size.x, 0), Vector2(0, r.size.y), r.position) * pts


static func _shape(ci: CanvasItem, name: String, s: Dictionary, r: Rect2, c: Color, w: float) -> void:
	if s["clear"]:
		if s["fill"].size() > 2:
			ci.draw_colored_polygon(_fit(r, PackedVector2Array(s["fill"])), Color(c, c.a * 0.6))
		var line := _fit(r, PackedVector2Array(s["body"]))
		ci.draw_polyline(line + PackedVector2Array([line[0]]), c, w * 0.72, true)
		return
	if not _whole.has(name):
		_whole[name] = _pieces(s)
	for p: PackedVector2Array in _whole[name]:
		var q := _fit(r, p)
		ci.draw_colored_polygon(q, c)
		if not s.has("holes") or s["holes"].is_empty():
			ci.draw_polyline(q + PackedVector2Array([q[0]]), c, 1.0, true)  # smooth edges
	for p: Array in s.get("lines", []):
		ci.draw_polyline(_fit(r, PackedVector2Array(p)), c, w * 0.8, true)
	var cut := Color(c.darkened(0.62), c.a)
	for p: Array in s.get("cuts", []):
		var q := PackedVector2Array(p)
		if not Geometry2D.triangulate_polygon(q).is_empty():
			ci.draw_colored_polygon(_fit(r, q), cut)


## A silhouette with a hole in it (a handle) is split down the hole's middle, so each part is a plain shape.
static func _pieces(s: Dictionary) -> Array:
	var parts := [PackedVector2Array(s["body"])]
	for h: Array in s.get("holes", []):
		var hole := PackedVector2Array(h)
		var x := 0.0
		for p in hole:
			x += p.x / hole.size()
		var next := []
		for part: PackedVector2Array in parts:
			for side: Array in [[-1.0, x], [x, 2.0]]:
				var half := PackedVector2Array([Vector2(side[0], -1), Vector2(side[1], -1), Vector2(side[1], 2), Vector2(side[0], 2)])
				for a in Geometry2D.intersect_polygons(part, half):
					next.append_array(Geometry2D.clip_polygons(a, hole))
		parts = next
	for more: Array in s.get("also", []):
		parts.append(PackedVector2Array(more))
	return parts.filter(func(p: PackedVector2Array) -> bool: return not Geometry2D.triangulate_polygon(p).is_empty())


static func _drawn(ci: CanvasItem, name: String, r: Rect2, c: Color, w: float) -> bool:
	var s := r.size.x
	var at := func(x: float, y: float) -> Vector2: return r.position + Vector2(x, y) * s
	var cut := Color(c.darkened(0.62), c.a)
	match name:
		"auto":  # two sparkles: the drink dresses itself
			for q: Array in [[0.42, 0.56, 0.40], [0.80, 0.20, 0.19]]:
				var star := PackedVector2Array()
				for i in 8:
					var a := i * TAU / 8 - PI / 2
					star.append(at.call(q[0], q[1]) + Vector2(cos(a), sin(a)) * s * q[2] * (1.0 if i % 2 == 0 else 0.27))
				ci.draw_colored_polygon(star, c)
		"none":  # a cube struck out
			_cube(ci, r, 0.5, 0.52, 0.34, c, w, false)
			ci.draw_line(at.call(0.14, 0.88), at.call(0.88, 0.14), cut, w * 2.4, true)
			ci.draw_line(at.call(0.12, 0.90), at.call(0.90, 0.12), c, w * 1.1, true)
		"cubes":
			_cube(ci, r, 0.32, 0.66, 0.25, c, w, true)
			_cube(ci, r, 0.70, 0.62, 0.25, c, w, true)
			_cube(ci, r, 0.52, 0.28, 0.23, c, w, true)
		"block":
			_cube(ci, r, 0.5, 0.52, 0.40, c, w, true)
		"crushed":  # a heap of splinters
			for q: Array in [[0.18, 0.80, 0.11, 0.3], [0.38, 0.82, 0.12, 1.1], [0.60, 0.81, 0.12, 0.1], [0.81, 0.80, 0.11, 0.8], [0.29, 0.61, 0.12, 0.7],
					[0.51, 0.62, 0.12, 0.2], [0.72, 0.60, 0.11, 1.2], [0.40, 0.42, 0.11, 0.0], [0.61, 0.41, 0.11, 0.6], [0.50, 0.23, 0.10, 0.9]]:
				var bit := PackedVector2Array()
				for i in 4:
					var a: float = q[3] + i * PI / 2
					bit.append(at.call(q[0], q[1]) + Vector2(cos(a), sin(a)) * s * q[2] * (1.0 if i % 2 else 0.78))
				ci.draw_colored_polygon(bit, c)
		"frozen":  # a snowflake
			for i in 6:
				var to := Vector2(cos(i * TAU / 6 + PI / 6), sin(i * TAU / 6 + PI / 6)) * s
				var mid: Vector2 = at.call(0.5, 0.5)
				ci.draw_line(mid, mid + to * 0.44, c, w * 0.95, true)
				for side: float in [-1.0, 1.0]:
					ci.draw_line(mid + to * 0.25, mid + to * 0.25 + to.rotated(side * 0.95) * 0.15, c, w * 0.8, true)
		"salt_rim", "sugar_rim":  # a glass's lip with a crust
			var glass := PackedVector2Array([at.call(0.12, 0.38), at.call(0.22, 0.92), at.call(0.78, 0.92), at.call(0.88, 0.38)])
			ci.draw_polyline(glass, c, w * 0.75, true)
			for i in 9:
				ci.draw_circle(at.call(0.10 + i * 0.10, 0.33 + 0.035 * (i % 2)), s * 0.062, c)
			if name == "salt_rim":
				for q: Array in [[0.3, 0.14], [0.5, 0.08], [0.7, 0.14]]:
					ci.draw_circle(at.call(q[0], q[1]), s * 0.034, c)
			else:
				for x: float in [0.36, 0.64]:
					ci.draw_rect(Rect2(at.call(x - 0.075, 0.04), Vector2(0.15, 0.15) * s), c)
		_:
			return false
	return true


static func _cube(ci: CanvasItem, r: Rect2, x: float, y: float, k: float, c: Color, w: float, full: bool) -> void:
	var mid := r.position + Vector2(x, y) * r.size.x
	var six := PackedVector2Array()
	for i in 6:
		var a := i * TAU / 6 - PI / 2
		six.append(mid + Vector2(cos(a), sin(a)) * k * r.size.x)
	if full:
		ci.draw_colored_polygon(six, c)
	ci.draw_polyline(six + PackedVector2Array([six[0]]), c, w * 0.7, true)
	var inner := Color(c.darkened(0.62), c.a) if full else c
	for i in [1, 3, 5]:
		ci.draw_line(mid, six[i], inner, w * 0.62, true)
