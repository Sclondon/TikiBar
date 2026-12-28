class_name DrinkDress
extends RefCounted
## What a drink wears: its ice, garnishes and accessories, and where each one goes in its glass.
## By itself a drink reads the user's own words ("mint sprig", "crushed ice"): nothing is saved, nothing changes. Choices
## made by hand in the editor are saved in the drink's optional `dress` ({ice, bits, umbrella}) and then win, even empty.
## `parts` gives the pieces of a whole dressed drink; the places come from GlassKinds.PLACES, measured off the models.

const ICE := ["none", "cubes", "block", "crushed", "frozen"]
const GARNISH := ["lime_wheel", "lime_wedge", "lime_shell", "lemon_wheel", "lemon_twist", "orange_wheel", "orange_twist",
	"grapefruit_wedge", "pineapple_wedge", "pineapple_leaves", "cherry", "mint_sprig", "orchid", "cinnamon_stick", "grated_nutmeg",
	"olive", "cucumber_slice", "cucumber_ribbon", "coffee_beans", "salt_rim", "sugar_rim"]
const EXTRAS := ["umbrella", "straw_paper", "straw_bamboo", "straw_metal", "swizzle", "pick", "flame"]
const PAPERS := ["#ff6a4d", "#ffb93c", "#ff9dbb", "#3fc4bb", "#94d957", "#b58af0"]

# Where a piece goes, so that no place is ever used twice (see `_arrange`)
const ON_LIP := ["pineapple_wedge", "orange_wheel", "grapefruit_wedge", "lime_wheel", "lime_wedge", "lemon_wheel", "cucumber_slice",
	"orange_twist", "lemon_twist"]
const LEANING := ["umbrella", "straw_bamboo", "straw_metal", "straw_paper", "cinnamon_stick", "swizzle"]
const FLOATING := ["lime_shell", "orchid", "mint_sprig", "cucumber_ribbon", "pineapple_leaves"]

static var _crusts := {}


# ---------------------------------------------------------------- what it wears

## {"ice", "bits", "umbrella"} for a drink: the user's choice if they made one, or what its words say.
static func of(d: Dictionary) -> Dictionary:
	var own: Variant = d.get("dress")
	if own is Dictionary:
		var bits: Array = own["bits"] if own.get("bits") is Array else []
		return {"ice": str(own.get("ice", "none")), "bits": bits.duplicate(), "umbrella": str(own.get("umbrella", PAPERS[0]))}
	return read(d)


## How far its dressing stands up above the lip, near enough (for framing it over its card).
static func height(d: Dictionary) -> float:
	var bits: Array = of(d)["bits"]
	if bits.any(func(id: String) -> bool: return id in LEANING or id in ["pineapple_leaves", "flame"]):
		return 0.052
	return 0.034 if bits.any(func(id: String) -> bool: return id in ON_LIP or id == "mint_sprig") else 0.012


static func by_hand(d: Dictionary) -> bool:
	return d.get("dress") is Dictionary


static func _has(text: String, pattern: String) -> bool:
	return RegEx.create_from_string(pattern).search(text) != null


static func _without(text: String, pattern: String) -> String:
	return RegEx.create_from_string(pattern).sub(text, " ", true)


## Reads a drink's own words.
static func read(d: Dictionary) -> Dictionary:
	var garnish := str(d.get("garnish", "")).to_lower()
	var method := str(d.get("method", "")).to_lower()
	var things := ""
	if d.get("ingredients") is Array:
		for i in d["ingredients"]:
			things += str(i.get("item", "")).to_lower() + "\n" if i is Dictionary else ""
	return {"ice": _read_ice(garnish, method, things), "bits": _read_bits(garnish, method, things),
		"umbrella": PAPERS[absi(hash(str(d.get("id", "")))) % PAPERS.size()] if d.get("id") is String else PAPERS[0]}


static func _read_ice(garnish: String, method: String, things: String) -> String:
	var all := method + "\n" + garnish + "\n" + things
	if _has(all, "\\b(no|without) ice\\b"):
		return "none"
	if _has(all, "\\bfrozen\\b(?! (fruit|berr|mango|strawb|pineapple|banana|peach|juice|limeade|concentrate))|\\bslush") \
			or _has(method, "(?<!flash )(?<!flash-)\\bblend(er|ed)?\\b(?!ed (rum|scotch|whisk))"):
		return "frozen"
	var strained := _has(method, "(?<!un)\\bstrain") and not _has(method, "\\bstrain[^.]*\\b(over|onto|into)\\b[^.]*\\b(ice|rocks)\\b")
	if _has(all, "(crushed|pebble|shaved|cracked|nugget) ice|ice (cone|shell|mound)|flash.?blend|\\bswizzle\\b(?! stick)") and not strained:
		return "crushed"
	if _has(all, "(large|big|single|one|clear|king|giant) (clear |ice |square )*(ice )?(cube|rock|block|sphere)\\b"):
		return "block"
	# ice that only helped to shake or stir it is thrown away
	var left := _without(all, "\\b(shake|shaken|stir|stirred|chill|chilled)\\b[^.,;\\n]*?\\bice\\b( cubes?)?")
	if _has(left, "\\bice\\b(?! ?(cream|bucket))|\\bon the rocks\\b|\\bover rocks\\b"):
		return "cubes"
	return "none"


static func _read_bits(garnish: String, method: String, things: String) -> Array:
	var out := []
	var add := func(id: String) -> void:
		if not out.has(id):
			out.append(id)
	var g := _without(garnish, "\\b(no|without)\\b[^,;.\\n]*")
	var peel := "[^,;.\\n]{0,18}\\b(twist|peel|zest|coil|swath|curl)"
	if _has(g, "\\b(spent|squeezed|half|hull|shell)\\b[^,;\\n]*\\blime\\b|\\blime\\b[^,;\\n]*\\b(shell|hull|half|cup)\\b"):
		add.call("lime_shell")
	elif _has(g, "\\blime wedge"):
		add.call("lime_wedge")
	elif _has(g, "\\blimes?\\b"):
		add.call("lime_wheel")
	if _has(g, "\\blemon" + peel):
		add.call("lemon_twist")
	elif _has(g, "\\blemons?\\b"):
		add.call("lemon_wheel")
	if _has(g, "\\borange" + peel):
		add.call("orange_twist")
	elif _has(g, "\\boranges?\\b(?! blossom)"):
		add.call("orange_wheel")
	if _has(g, "\\bgrapefruit\\b"):
		add.call("grapefruit_wedge")
	if _has(g, "\\b(pineapple|leaf|leaves)\\b[^,;\\n]*\\b(leaf|leaves|frond|fronds|crown)\\b"):
		add.call("pineapple_leaves")
	if _has(_without(g, "\\bpineapple (leaf|leaves|frond|fronds|crown)\\b"), "\\bpineapple\\b"):
		add.call("pineapple_wedge")
	for w: Array in [["\\bcherr(y|ies)\\b|\\bmaraschino\\b|\\bluxardo\\b", "cherry"], ["\\bmint\\b", "mint_sprig"], ["\\borchid|\\bflower\\b|\\bhibiscus\\b|\\bblossom\\b", "orchid"],
			["\\bcinnamon\\b(?! (dust|sugar))", "cinnamon_stick"], ["\\bnutmeg\\b", "grated_nutmeg"], ["\\bolives?\\b", "olive"], ["\\bcoffee beans?\\b|\\bespresso beans?\\b", "coffee_beans"]]:
		if _has(g, w[0]):
			add.call(w[1])
	if _has(g, "\\bcucumber\\b[^,;\\n]*\\b(ribbon|strip|spear|peel)"):
		add.call("cucumber_ribbon")
	elif _has(g, "\\bcucumber\\b"):
		add.call("cucumber_slice")
	var both := g + "\n" + method
	if _has(both, "\\bnutmeg\\b"):
		add.call("grated_nutmeg")
	if _has(both, "\\bsalt(ed)?\\b[^.,;\\n]*\\brim|\\brim\\w*\\b[^.,;\\n]*\\bsalt"):
		add.call("salt_rim")
	elif _has(both, "\\bsugar(ed)?\\b[^.,;\\n]*\\brim|\\brim\\w*\\b[^.,;\\n]*\\bsugar"):
		add.call("sugar_rim")
	if _has(both, "\\b(umbrella|parasol)\\b"):
		add.call("umbrella")
	if _has(both, "\\bbamboo straw"):
		add.call("straw_bamboo")
	elif _has(both, "\\b(metal|steel|silver|brass) straw|\\bbombilla\\b"):
		add.call("straw_metal")
	elif _has(both, "\\bstraws?\\b"):
		add.call("straw_paper")
	if _has(both, "\\b(swizzle|stir) stick"):
		add.call("swizzle")
	if _has(both, "\\b(pick|picks|skewer|skewered|toothpick)\\b") or "olive" in out:
		add.call("pick")
	if _has(both, "\\bflam(e|es|ed|ing)\\b|\\bignite|\\bon fire\\b|\\bset alight\\b|\\blight (it|the rum)\\b"):
		add.call("flame")
	return out


# ---------------------------------------------------------------- putting it together

## A whole dressed drink as [Mesh, Transform3D] pieces round its foot; `light` = the simple version for the bar.
static func parts(d: Dictionary, light: bool) -> Array:
	var kind := DrinkBook.shown_glass(d["glass"])
	var tag := "_lo" if light else ""
	var c := Color(d["colour"])
	var wears := of(d)
	var vessel := DrinkModels.piece(kind + tag)
	if vessel.surface_get_material(0).resource_name == "drink_glass":
		vessel = DrinkModels.tinted(kind + tag, c)
	var out := [[vessel, Transform3D.IDENTITY],
		[DrinkModels.tinted(kind + "_drink" + tag, c, 1 if wears["ice"] == "frozen" else -1), Transform3D.IDENTITY]]
	_arrange(out, kind, wears, c, tag)
	return out


static func _way(degrees: float) -> Vector3:
	return Vector3(sin(deg_to_rad(degrees)), 0, cos(deg_to_rad(degrees)))


## How far the inside reaches from the middle at a height.
static func _room(p: Dictionary, y: float) -> float:
	if p.has("inside"):
		var last := Vector2(p["inside"][0].x, 0.0)
		for q: Vector2 in p["inside"]:
			if q.x >= y:
				return lerpf(last.y, q.y, inverse_lerp(last.x, q.x, y)) if q.x > last.x else q.y
			last = q
		return last.y
	return lerpf(p["r0"], p["r"], clampf(inverse_lerp(float(p["floor"]) + 0.012, p["drink"], y), 0.0, 1.0))


static func _arrange(out: Array, kind: String, wears: Dictionary, c: Color, tag: String) -> void:
	var p: Dictionary = GlassKinds.PLACES[kind]
	var z: float = p["drink"]
	var r: float = p["r"]
	var lip := Vector2(p["rim"][1], p["rim"][0])  # its middle's radius, and its height
	var wall: float = p["wall"]
	var mid := Vector3(p["at"][0], 0, -p["at"][1]) if p.has("at") else Vector3.ZERO
	var oval := Vector3(p["rx"] / r, 1, p["ry"] / r) if p.has("rx") else Vector3.ONE  # (the conch's mouth)
	var lip_oval := Vector3(1, 1, float(p["ry"]) / float(p["rx"])) if p.has("rx") else Vector3.ONE
	var cone: float = p["cone"][1] if p.has("cone") else 0.0  # the volcano takes up the middle
	var crown := p.has("crown")  # leaves stand round the lip: nothing can hang on it
	var bits: Array = wears["bits"]
	var put := func(id: String, b: Basis, at: Vector3, colour := Color.WHITE, what := -1) -> void:
		out.append([DrinkModels.tinted(id + tag, colour, what) if colour != Color.WHITE or what >= 0 else DrinkModels.piece(id + tag),
			Transform3D(b, at)])

	# ---- the ice, and how high it lifts what lies on the drink at a share q of the way out
	var top := func(_q: float) -> float: return 0.0
	var ice := str(wears["ice"])
	var block := minf(1.0, r * 1.30 / 0.060) if cone == 0.0 else 0.0
	while block > 0.45 and (z - 0.0465 * block < float(p["floor"]) or _room(p, z - 0.0465 * block) < 0.0415 * block):
		block -= 0.05  # its lower corners must not come through a narrowing glass
	if ice == "block" and block <= 0.5:
		ice = "cubes"
	match ice:
		"cubes":
			if r > 0.03 and cone == 0.0:
				var n := 3 if r > 0.040 else 2
				var s := clampf(r / (0.0290 * (1.55 if n == 3 else 1.30)), 0.5, 1.12)
				while s > 0.5 and _room(p, z - 0.0150 * s) < r - 0.0050 - 0.0250 * (1.0 - s):
					s -= 0.05
				var q := maxf(0.0, minf(r, _room(p, z - 0.0125 * s) + 0.002) - 0.0290 * s * 0.76)
				for i in n:
					var a := 25.0 + i * 360.0 / n
					var b := Basis(Vector3.UP, deg_to_rad(a + 8.0 + i * 31.0)) * Basis(Vector3(1, 0, 0.3).normalized(), 0.12 + 0.10 * i)
					put.call("ice_cube_a" if i % 2 == 0 else "ice_cube_b", b.scaled(Vector3.ONE * s), mid + _way(a) * q * oval + Vector3(0, z + 0.0030 * s + 0.0025 * i, 0), c, 2)
				top = func(_q: float) -> float: return 0.0290 * s * 0.5
			elif cone > 0.0:
				for i in 6:
					var a := 20.0 + i * 60.0
					put.call("ice_cube_a" if i % 2 == 0 else "ice_cube_b", Basis(Vector3.UP, a) * Basis(Vector3.RIGHT, 0.2), _way(a) * (r + cone) * 0.52 + Vector3(0, z + 0.004, 0), c, 2)
				top = func(_q: float) -> float: return 0.0145
		"block":
			put.call("ice_block", Basis(Vector3.UP, 0.5).scaled(Vector3.ONE * block) * Basis(Vector3(1, 0, 0.4).normalized(), 0.07), mid + Vector3(0, z - 0.030 * block + 0.0135, 0), c, 3)
			top = func(q: float) -> float: return 0.0135 if q < 0.75 else 0.0
		"crushed":
			var up := minf(r, 0.050) * 0.86
			put.call("ice_crushed", Basis.from_scale(Vector3((r - 0.0008) * oval.x, up, (r - 0.0008) * oval.z)), mid + Vector3(0, z, 0), c, 7)
			top = func(q: float) -> float: return up * 0.46 * pow(maxf(0.0, 1.0 - q * q), 0.8)
		"frozen":
			var up := minf(r, 0.046) * (0.62 if cone == 0.0 else 0.35)
			put.call("slush", Basis.from_scale(Vector3((r - 0.0004) * oval.x, up, (r - 0.0004) * oval.z)), mid + Vector3(0, z, 0), c, 1)
			top = func(q: float) -> float: return up * 0.74 * pow(maxf(0.0, 1.0 - q), 0.85)

	# ---- salt or sugar on the lip
	if ("salt_rim" in bits or "sugar_rim" in bits) and not crown:
		out.append([_crust(kind, tag, lip, wall, lip_oval, Color(0.97, 0.96, 0.93) if "salt_rim" in bits else Color(1.0, 0.95, 0.84)), Transform3D(Basis.IDENTITY, mid)])

	# ---- hanging on the lip or, where the wall is thick, standing in the drink against it: right, then left
	var hung := 0
	for id: String in ON_LIP:
		if not id in bits or hung >= (1 if lip.x < 0.034 else 2):
			continue
		var a: float = [78.0, -84.0][hung]
		hung += 1
		var out_to := _way(a)
		if id.ends_with("_twist"):  # a coil hooked over the lip, its tail down outside
			var s := 1.15
			put.call(id, (Basis(Vector3.UP, deg_to_rad(a - 90.0)) * Basis(Vector3.BACK, 0.16)).scaled(Vector3.ONE * s),
				mid + (out_to * (lip.x + wall * 0.5 + 0.0068) if not crown else out_to * r * 0.45) * lip_oval + Vector3(0, (lip.y + 0.004) if not crown else z + 0.030, 0))
			continue
		var half := {"orange_wheel": 0.0359, "grapefruit_wedge": 0.047, "lemon_wheel": 0.0279, "lime_wedge": 0.028, "pineapple_wedge": 0.0258}.get(id, 0.0254) as float
		if wall < 0.0046 and not crown:  # the slot goes over the glass
			var s := clampf(lip.x * 0.95 / half, 0.7, 1.0 if half > 0.03 else 1.22)
			put.call(id, (Basis(Vector3.UP, deg_to_rad(a - 90.0)) * Basis(Vector3.RIGHT, -0.05)).scaled(Vector3.ONE * s), mid + out_to * lip.x * lip_oval + Vector3(0, lip.y + wall * 0.35, 0))
		else:
			var s := clampf(r * 0.74 / half, 0.45, 1.1)
			var back := sqrt(maxf(0.0, r * r - pow(half * s * 0.96, 2.0))) - 0.0045
			back = maxf(back, cone + 0.008)
			var b := Basis(Vector3.UP, deg_to_rad(a - 14.0 * signf(a))) * Basis(Vector3.RIGHT, 0.16)
			put.call(id, b.scaled(Vector3.ONE * s), mid + _way(a - 14.0 * signf(a)) * back * oval + Vector3(0, z + 0.001 + float(top.call(back / r)) * 0.4, 0))

	# ---- leaning on the lip, at the back
	var leaned := 0
	for id: String in LEANING:
		if not id in bits or leaned >= (1 if lip.x < 0.030 else 2 if r < 0.05 else 3):
			continue
		var a: float = [-148.0, 158.0, -176.0][leaned] if id == "umbrella" or leaned > 0 else 158.0
		if id != "umbrella" and leaned == 1 and not "umbrella" in bits:
			a = -160.0
		leaned += 1
		var thick := {"umbrella": 0.0012, "straw_bamboo": 0.0050, "straw_metal": 0.0036, "straw_paper": 0.0042, "cinnamon_stick": 0.0072}.get(id, 0.0019) as float
		var tilt := deg_to_rad(9.0 if crown else 27.0 if id == "umbrella" else 17.0 if lip.y > 0.15 else 23.0)
		var foot := 0.053 if id in ["umbrella", "swizzle"] else 0.047
		while p.has("inside") and tilt < 1.1 and lip.x - wall * 0.5 + thick * 0.4 - foot * sin(tilt) > _room(p, lip.y - foot * cos(tilt) - thick) - 0.002:
			tilt += 0.05  # a wide shallow glass: it must lie flatter, or its foot comes through the bowl
		var lean := Basis(Vector3.UP, deg_to_rad(a)) * Basis(Vector3.RIGHT, tilt)  # tips its top out over the lip
		var at := mid + _way(a) * (lip.x - wall * 0.5 - thick / cos(tilt) - 0.0006) * lip_oval + Vector3(0, lip.y, 0)
		match id:
			"umbrella":
				lean = lean * Basis(Vector3.UP, 0.4)
				put.call("umbrella_paper", lean, at, Color(str(wears["umbrella"])), 5)
				put.call("umbrella_stick", lean, at)
			"straw_metal":  # its bend points out
				put.call(id, lean * Basis(Vector3.UP, -PI / 2), at)
			"swizzle":  # the palm faces the front
				put.call(id, lean * Basis(Vector3.UP, deg_to_rad(-a)), at)
			"cinnamon_stick":
				put.call(id, lean, at)
			_:
				put.call(id, lean, at)

	# ---- lying on the drink, or standing in it: front left, then further back
	var laid := 0
	var flame_done := false
	for id: String in FLOATING:
		if not id in bits or laid >= (1 if r < 0.036 else 2):
			continue
		var a: float = [-38.0, -112.0][laid] if hung < 2 else [-20.0, -140.0][laid]
		laid += 1
		match id:
			"lime_shell":
				var s := clampf(r * 0.56 / 0.025, 0.5, 1.15)
				var q := maxf(0.0, r - 0.0262 * s) if cone == 0.0 else (r + cone) * 0.5
				if "flame" in bits and cone == 0.0:  # turned up as a cup, and lit
					var at := mid + _way(a) * q * 0.4 * oval + Vector3(0, z + 0.0190 * s + float(top.call(q * 0.4 / r)), 0)
					put.call(id, Basis(Vector3.RIGHT, PI + 0.06).scaled(Vector3.ONE * s), at)
					put.call("flame", Basis.from_scale(Vector3.ONE * minf(1.0, s)), at - Vector3(0, 0.009 * s, 0))
					flame_done = true
				else:
					put.call(id, (Basis(Vector3.UP, 0.7) * Basis(Vector3.RIGHT, -0.22)).scaled(Vector3.ONE * s), mid + _way(a) * q * 0.8 * oval + Vector3(0, z - 0.0030 + float(top.call(q * 0.8 / r)) * 0.8, 0))
			"orchid":
				var s := clampf(r * 0.80 / 0.0283, 0.6, 1.15)
				var q := r * 0.50 if cone == 0.0 else (r + cone) * 0.55
				put.call(id, (Basis(Vector3.UP, deg_to_rad(a * 0.4)) * Basis(Vector3.RIGHT, -0.72)).scaled(Vector3.ONE * s), mid + _way(a) * q * oval + Vector3(0, z + 0.0145 * s + float(top.call(0.5)), 0))
			"mint_sprig":
				var s := clampf(r * 1.25 / 0.034, 0.7, 1.3)
				var q := r * 0.62 if cone == 0.0 else (r + cone) * 0.55
				put.call(id, (Basis(Vector3.UP, deg_to_rad(a)) * Basis(Vector3.RIGHT, 0.20)).scaled(Vector3.ONE * s), mid + _way(a) * q * oval + Vector3(0, z + 0.004 + float(top.call(q / r)), 0))
			"cucumber_ribbon":
				put.call(id, Basis(Vector3.UP, deg_to_rad(a)) * Basis(Vector3.RIGHT, 0.12), mid + _way(a) * r * 0.55 * oval + Vector3(0, z + 0.004, 0))
			"pineapple_leaves":  # behind everything
				var s := clampf(r * 1.1 / 0.038, 0.7, 1.15)
				var back := 178.0 if leaned < 2 else 120.0
				put.call(id, Basis(Vector3.UP, deg_to_rad(back - 180.0)).scaled(Vector3.ONE * s), mid + _way(back) * r * 0.58 * oval + Vector3(0, z + 0.004, 0))

	# ---- small things: scattered on the drink, or threaded on a pick laid across the glass
	var flat := Vector3(0, z + 0.0006 + float(top.call(0.2)), 0) + mid + (_way(20.0) * (r + cone) * 0.55 if cone > 0.0 else Vector3.ZERO)
	if "grated_nutmeg" in bits:
		var s := clampf(r * 0.92 / 0.017, 0.8, 2.6) if cone == 0.0 else 1.4
		if ice in ["none", "block"]:
			put.call("grated_nutmeg", Basis.from_scale(Vector3(s, 1.5, s) * oval), mid + Vector3(0, z + 0.0008, 0) if cone == 0.0 else flat)
		else:
			put.call("grated_nutmeg", Basis.from_scale(Vector3(s * 0.55, 1.5, s * 0.55)), flat + Vector3(0, 0.0014, 0))
	if "coffee_beans" in bits:
		put.call("coffee_beans", Basis.from_scale(Vector3.ONE * 1.3), flat + (_way(30.0) * r * 0.2 if laid == 0 else _way(60.0) * r * 0.5))
	var threaded := []
	if "olive" in bits:
		threaded.append_array(["olive", "olive"])
	if "cherry" in bits and ("pick" in bits or "olive" in bits):
		threaded.append("cherry")
	if not threaded.is_empty() and ("pick" in bits or "olive" in bits) and not crown:
		# across the lip near the front, the pick resting on it at both sides
		var s := clampf(lip.x * 2.0 / 0.105, 0.62, 1.6)
		var turn := Basis(Vector3.UP, -0.30)
		var at := mid + Vector3(0, lip.y + wall * 0.5 + 0.0012, lip.x * 0.30 * lip_oval.z)
		if cone > 0.0:  # too wide to lie across: it lies on the drink
			s = 0.8
			at = _way(-25.0) * (r + cone) * 0.56 + Vector3(0, z + 0.0095 + float(top.call(0.6)), 0)
		put.call("pick", turn.scaled(Vector3.ONE * s), at)
		var step := 0.0185
		for i in threaded.size():
			var x := (i - (threaded.size() - 1) * 0.5) * step
			var where := at + turn * Vector3(x, 0, 0)
			if threaded[i] == "olive":
				put.call("olive", (turn * Basis(Vector3.UP, PI / 2)).scaled(Vector3.ONE * 1.0), where)
			else:
				put.call("cherry", turn * Basis(Vector3.UP, 0.8), where - turn.y * 0.0100)
	elif "cherry" in bits:
		var q := 0.45 if cone == 0.0 else 0.62
		put.call("cherry", (Basis(Vector3.UP, 1.1) * Basis(Vector3.RIGHT, 0.25)).scaled(Vector3.ONE * 1.1), mid + _way(28.0) * r * q * oval + Vector3(0, z - 0.0055 + float(top.call(q)), 0))
	elif "pick" in bits and threaded.is_empty() and not crown and cone == 0.0:
		put.call("pick", Basis(Vector3.UP, -0.30).scaled(Vector3.ONE * clampf(lip.x * 2.0 / 0.105, 0.62, 1.6)), mid + Vector3(0, lip.y + wall * 0.5 + 0.0012, lip.x * 0.30 * lip_oval.z))

	# ---- fire: in the volcano's crater, or in a lime shell of its own
	if "flame" in bits and not flame_done:
		if cone > 0.0:
			var at := Vector3(0, float(p["cone"][0]) + 0.0095, 0)
			put.call("lime_shell", Basis(Vector3.RIGHT, PI).scaled(Vector3.ONE * 0.92), at)
			put.call("flame", Basis.from_scale(Vector3.ONE * 1.25), at - Vector3(0, 0.010, 0))
		else:
			var s := clampf(r * 0.62 / 0.025, 0.5, 1.0)
			var at := mid + Vector3(0, z + 0.0190 * s + float(top.call(0.0)), 0)
			put.call("lime_shell", Basis(Vector3.RIGHT, PI + 0.05).scaled(Vector3.ONE * s), at)
			put.call("flame", Basis.from_scale(Vector3.ONE * s), at - Vector3(0, 0.009 * s, 0))


## The coat of salt or sugar, fitted to a glass's own lip.
static func _crust(kind: String, tag: String, lip: Vector2, wall: float, oval: Vector3, colour: Color) -> Mesh:
	var key := kind + tag + colour.to_html(false)
	if not _crusts.has(key):
		var src := DrinkModels.tinted("crust" + tag, colour, 1)
		var a := src.surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var t := wall * 0.5 + 0.0009
		for i in v.size():
			var far := Vector2(v[i].x, v[i].z)
			var to := far.normalized() * (lip.x + (far.length() - 10.0) * t)
			v[i] = Vector3(to.x * oval.x, lip.y + v[i].y * t, to.y * oval.z)
		a[Mesh.ARRAY_VERTEX] = v
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		m.surface_set_material(0, src.surface_get_material(0))
		_crusts[key] = m
	return _crusts[key]
