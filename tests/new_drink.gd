extends SceneTree
## The editor, by real touches with odd finger numbers on a scratch list: a whole new drink, counting taps; an amount, an order and an
## ingredient changed and undone; every starter and an awkward drink opened, looked through and saved unchanged, the same to the letter;
## every name the picker offers has its picture; and what an open card and editor cost to draw.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/new_drink.gd -- --list=<an empty folder>

var m: Node
var card: DrinkCard
var bad := 0
var finger := -90210
var taps := 0
var record := ""
var done := []  # [x, y] in shares of the screen, or words typed


func _initialize() -> void:
	_run.call_deferred()


func _check(what: String, ok: bool) -> void:
	bad += 0 if ok else 1
	print("ok   " if ok else "FAIL ", what)


func _touch(at: Vector2, down: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.position = root.get_final_transform() * at
	e.index = finger
	e.pressed = down
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _tap(c: Control, within := Vector2(0.5, 0.5)) -> void:
	finger += 377
	taps += 1
	for i in 3:  # (its place on a page just made is settled)
		await process_frame
	var scroll: ScrollContainer = card.editor._scroll if card.editing else card._scroll
	if scroll.is_ancestor_of(c):
		scroll.ensure_control_visible(c)
		await process_frame
		await process_frame
	var r := c.get_global_rect()
	var at: Vector2 = m.menu.on_screen_at(r.position + r.size * within)
	done.append([at.x / root.get_visible_rect().size.x, at.y / root.get_visible_rect().size.y])
	_touch(at, true)
	await process_frame
	_touch(at + Vector2(1, 1), false)
	await process_frame
	await process_frame


func _type(words: String) -> void:
	done.append(words)
	m.menu.typed(words, words.length())


func _cell(item: String) -> Control:
	for c in card.editor._cells.get_children():
		if c.item == item:
			return c
	return null


func _foot(id: String) -> Control:
	return card.editor._foot.get_node(id)


func _up() -> void:
	m.cam.arrive()
	for i in 200:
		await process_frame
		if m.menu.amount == 1.0:
			break


func _items() -> Array:
	return card.editor.drink["ingredients"].map(func(i: Dictionary) -> String: return i["amount"] + "|" + i["item"])


func _draws(what: String) -> void:
	await create_timer(1.2).timeout
	await RenderingServer.frame_post_draw
	print("COST %s, at rest: %d draws" % [what, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])


func _run() -> void:
	m = (load("res://main.tscn") as PackedScene).instantiate()
	m.moods.keep_in = ""  # never the user's own choice
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--list="): m.book.dir = a.substr(7)
		if a.begins_with("--record="): record = a.substr(9)
	if m.book.dir == "user://":
		print("needs --list=<an empty folder>")
		quit(1)
		return
	root.add_child(m)
	card = m.hud.card
	await create_timer(1.0).timeout
	for d in m.book.drinks.duplicate():
		if not String(d["id"]).begins_with("seed_"):
			m.book.remove(d["id"])
	var blind := DrinkEditor.OFFERED.filter(func(i: String) -> bool: return IngredientMatch.find(i) in ["", "plain", "jug_other"])
	_check("every ingredient offered has a picture of its own %s" % [blind], blind.is_empty())
	# a whole new drink
	var many: int = m.book.drinks.size()
	taps = 1  # the +
	m._on_add()
	await _up()
	_check("a new drink opens on its name and one button", card.editor.page == 0 and card.editor._rows.is_empty())
	await _tap(card.editor._name)
	_type("Test Punch")
	for job: Array in [["Lime juice", ["3/4"]], ["Aged Jamaican rum", ["2"]], ["Pineapple juice", ["1/2"]], ["Angostura bitters", ["2", "dash"]]]:
		await _tap(card.editor.find_child("More", true, false) if card.editor._over == "" else _foot("Next"))
		await _tap(_cell(job[0]))
		for id: String in job[1]:
			await _tap(card.editor._measures[id])
	await _tap(_foot("Save"))
	_check("four ingredients with their amounts: %s" % [_items()], _items() == ["3/4 oz|Lime juice", "2 oz|Aged Jamaican rum", "1/2 oz|Pineapple juice", "2 dashes|Angostura bitters"])
	await _tap(card.editor._tabs, Vector2(0.375, 0.6))
	await _tap(card.editor._grids["glass"].buttons["hurricane"])
	await _tap(card.editor._swatches[4])
	await _tap(card.editor._tabs, Vector2(0.625, 0.6))
	await _tap(card.editor._grids["ice"].buttons["crushed"])
	await _tap(card.editor._grids["garnish"].buttons["mint_sprig"])
	await _tap(card.editor._grids["extras"].buttons["umbrella"])
	await _tap(card.editor._tabs, Vector2(0.875, 0.6))
	await _tap(card.editor._stars[3])
	await _tap(card.editor.find_child("method", true, false))
	_type("Shake.")
	await _tap(_foot("Save"))
	if record != "":  # for the same thing done in a browser
		FileAccess.open(record, FileAccess.WRITE).store_string(JSON.stringify(done))
	print("TAPS for a new drink with a name, four ingredients, glass, colour, ice, two garnishes, method and stars: ", taps)
	var made: Dictionary = m.book.drinks[-1]
	_check("saved whole", m.book.drinks.size() == many + 1 and made["name"] == "Test Punch" and made["glass"] == "hurricane" and made["colour"] == DrinkBook.COLOURS[4]
		and made["dress"]["ice"] == "crushed" and "umbrella" in made["dress"]["bits"] and "mint_sprig" in made["dress"]["bits"] and made["method"] == "Shake." and made["rating"] == 4
		and made["ingredients"].size() == 4)
	await _draws("an open card")
	# changing it
	card.edit_drink(made, false)
	var e: DrinkEditor = card.editor
	await _tap(e._rows[0].get_node("Amount"))
	await _tap(e._measures["1"])
	await _tap(_foot("Cancel"))
	_check("the cross over an amount puts it back", _items()[0] == "3/4 oz|Lime juice" and e._over == "")
	await _tap(e._rows[1].get_node("Item"))
	await _tap(e._find)
	m.menu.typed("blue curacao", 12)
	e._offer("blue curacao")
	await _tap(_cell("Blue curaçao"))
	_check("typing finds it, whatever its accents", _items()[1] == "2 oz|Blue curaçao" and e._over == "")
	await _tap(e.find_child("More", true, false))
	await _tap(e._find)
	m.menu.typed("Grandma's secret thing", 22)
	e._offer("Grandma's secret thing")
	await _tap(_cell("Grandma's secret thing"))
	await _tap(e._amount)
	m.menu.typed("a splash", 8)
	await _tap(_foot("Save"))
	_check("anything else can be typed: %s" % _items()[-1], _items()[-1] == "a splash|Grandma's secret thing")
	# the last line pulled up by its handle
	for i in 3:
		await process_frame
	e._scroll.ensure_control_visible(e._rows[4])
	await process_frame
	await process_frame
	finger += 5
	var from: Vector2 = m.menu.on_screen_at(e._rows[4].get_node("Handle").get_global_rect().get_center())
	var unit: float = m.menu.on_screen_at(Vector2(0, 100)).y - m.menu.on_screen_at(Vector2.ZERO).y
	_touch(from, true)
	for i in 20:
		var drag := InputEventScreenDrag.new()
		drag.position = root.get_final_transform() * (from + Vector2(0, -unit * 1.7 * (i + 1) / 20.0))
		drag.index = finger
		drag.relative = Vector2(0, -unit * 1.7 / 20.0)
		Input.parse_input_event(drag)
		Input.flush_buffered_events()
		await process_frame
	_touch(from + Vector2(0, -unit * 1.7), false)
	await process_frame
	var to := _items().find("a splash|Grandma's secret thing")
	_check("a line is pulled up by its handle: now at %d" % to, to in [2, 3])
	await _tap(e._rows[0].get_node("Amount"))
	await _tap(e.find_child("Bin", true, false))
	_check("the bin takes an ingredient away", _items().size() == 4 and not "3/4 oz|Lime juice" in _items())
	await _tap(_foot("Cancel"))
	await _tap(_foot("Throw"))
	_check("and thrown away, all that was never saved", DrinkBook._same(m.book.find(made["id"]), made) and not card.editing)
	# opened, looked through, saved: nothing changes
	var odd: Dictionary = DrinkBook.blank()
	odd.merge({"id": "odd", "name": " Odd  one ", "glass": "glass_of_the_future", "colour": "#123456", "method": "  Stir.\n", "notes": "\n x",
		"dress": {"ice": "steam", "bits": ["laser"], "umbrella": "#000000"}, "newer_field": [1, 2],
		"ingredients": [{"amount": "a splash", "item": "Thing"}, {"amount": "1/2 oz ", "item": " Rum"}, {"amount": "", "item": ""},
			{"amount": "1½ parts", "item": "Juice"}, {"amount": "2 dashes", "item": "Bitters"}]}, true)
	m.book.put(odd)
	for d in m.book.drinks.duplicate():
		var before := JSON.stringify(m.book.find(d["id"]))
		m.select(d["id"])
		m.menu.jump(true)
		card.edit_drink(m.book.find(d["id"]), false)
		for p in [1, 2, 3, 0]:
			card.editor.show_page(p)
			await process_frame
		for i in d["ingredients"].size():
			card.editor._open_amount(i, false)
			await process_frame
			card.editor._foot.get_node("Save" if i % 2 else "Cancel").pressed.emit()
			await process_frame
		_check("%s opened and saved is the same to the letter" % d["id"], not card.editor._changed() and JSON.stringify(card.editor.result()) == before)
		card.editor._save()
		_check("  and on the list", JSON.stringify(m.book.find(d["id"])) == before)
	card.edit_drink(made, false)
	for p in 4:
		card.editor.show_page(p)
		await _draws("editor page %d" % (p + 1))
	print("DONE, %d failed" % bad)
	quit(1 if bad else 0)
