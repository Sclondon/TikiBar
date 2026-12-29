extends SceneTree
## The list's saving, on scratch files in tests/save_run_<time>/ (never the real user:// ones), with the test acting as
## the site: `tell` answers as it does to an admin, `show` as to anybody else. How the site joins lists is its own test's
## (server/tests/tikiBar.spec.js). Prints a line per check and "SAVE n ok, m bad".
##   godot --headless --path . --audio-driver Dummy -s res://tests/save.gd

const A := "aaaaaaaa-1111"
const B := "bbbbbbbb-2222"

var root_dir := ""
var good := 0
var bad := 0
var n := 0


func _initialize() -> void:
	root_dir = ProjectSettings.globalize_path("res://tests/save_run_%d/" % Time.get_ticks_usec())
	root_dir = root_dir.replace("save_run_", "save_run_%d_" % int(Time.get_unix_time_from_system()))
	_run()
	print("SAVE %d ok, %d bad" % [good, bad])
	quit(1 if bad else 0)


func check(what: String, ok: bool) -> void:
	print("  ok   " if ok else "  BAD  ", what)
	if ok:
		good += 1
	else:
		bad += 1


## A device from before, or the desktop: a list of one's own in a folder.
func device(folder := "") -> AccountLink:
	return _start(folder, true)


## A device as the browser starts it: a visitor's, until the page says otherwise.
func browser(folder := "") -> AccountLink:
	return _start(folder, false)


func _start(folder: String, can_edit: bool) -> AccountLink:
	n += 1
	var link := AccountLink.new()
	link.book = DrinkBook.new()
	link.book.can_edit = can_edit
	link.book.dir = folder if folder != "" else root_dir.path_join("device_%d/" % n)
	DirAccess.make_dir_recursive_absolute(link.book.dir)
	link.book.load_or_seed()
	link.book.kept.connect(link.send)
	link.hosted = true
	return link


func reopen(link: AccountLink) -> AccountLink:
	return _start(link.book.dir, link.book.can_edit and not link.book.shared)


## The site's answer to an admin, and the change the game sent back ({} for none), as it reads after a trip through JSON.
func tell(link: AccountLink, who: String, bar: Variant, more := {}) -> Dictionary:
	link.posted.clear()
	link.receive(JSON.parse_string(JSON.stringify({"type": "TIKIBAR_BAR", "canEdit": true, "who": who, "bar": bar}.merged(more))))
	return sent(link)


func fail(link: AccountLink, who := "") -> Dictionary:
	link.posted.clear()
	link.receive({"type": "TIKIBAR_BAR", "failed": true, "who": who})
	return sent(link)


## The site's answer to anybody else.
func show(link: AccountLink, list: Variant) -> Dictionary:
	link.posted.clear()
	link.receive(JSON.parse_string(JSON.stringify({"type": "TIKIBAR_BAR", "canEdit": false, "drinks": list})))
	return sent(link)


func sent(link: AccountLink, kind := "TIKIBAR_CHANGE") -> Dictionary:
	var said := link.posted.filter(func(m): return m["type"] == kind)
	return {} if said.is_empty() else JSON.parse_string(JSON.stringify(said.back()))


## Every file in a device's folder, whole.
func files(link: AccountLink) -> Dictionary:
	var out := {}
	for f in DirAccess.get_files_at(link.book.dir):
		out[f] = FileAccess.get_file_as_string(link.book.dir.path_join(f))
	return out


func add(link: AccountLink, title: String) -> String:
	var d := DrinkBook.blank()
	d["name"] = title
	link.book.put(d)
	return d["id"]


func names(list: Array) -> Array:
	return list.map(func(d): return d["name"])


func edit(link: AccountLink, id: String, notes: String) -> void:
	var d := link.book.find(id).duplicate(true)
	d["notes"] = notes
	link.book.put(d)


func _run() -> void:
	print("an admin")
	var a := browser()
	check("a visitor until the page answers: an empty counter, nothing to change", a.book.drinks.is_empty() and not a.book.can_edit)
	check("a bar nobody has put a drink on: the six starters, and nothing is sent", tell(a, A, null).is_empty() and a.book.drinks.size() == 6 and a.posted.is_empty())
	var mine := add(a, "Mine")
	var up := sent(a)
	check("the first change sends the whole list, with whose it is", up.get("who") == A and up["list"]["drinks"].size() == 7)
	a.book.remove("seed_zombie")
	edit(a, "seed_mai_tai", "my notes")
	var bar: Dictionary = sent(a)["list"]
	var drawn := [0]
	a.book.changed.connect(func(): drawn[0] += 1)
	check("the site's word that it is saved is not answered, nor drawn again", tell(a, A, bar, {"saved": true}).is_empty() and drawn[0] == 0)
	var b := browser()
	check("another device sees that bar, deleted starter gone, and sends nothing", tell(b, A, bar).is_empty()
		and names(b.book.drinks) == names(a.book.drinks) and b.book.find("seed_zombie").is_empty() and b.book.find("seed_mai_tai")["notes"] == "my notes")
	check("opened again with no answer yet, it shows that list, as a visitor", names(reopen(b).book.drinks) == names(a.book.drinks) and not reopen(b).book.can_edit)

	print("two admins, or two devices")
	OS.delay_msec(5)
	var other := browser()
	tell(other, B, bar)
	var theirs_too := add(other, "Theirs")
	edit(other, mine, "newer")
	bar = sent(other)["list"]
	a.linked = false  # not heard, and not through yet
	var unsent := add(a, "Unsent")
	up = tell(a, A, bar)
	check("both have changed it: each other's drinks are kept, and what the site lacks is sent", names(up["list"]["drinks"]).has("Unsent")
		and not a.book.find(theirs_too).is_empty() and a.book.find(mine)["notes"] == "newer")
	bar = up["list"]
	tell(other, B, bar)
	other.book.remove(unsent)
	bar = sent(other)["list"]
	check("a drink taken off by one goes from the other", tell(a, A, bar).is_empty() and a.book.find(unsent).is_empty())
	a = reopen(a)
	check("and stays gone after opening again", tell(a, A, bar).is_empty() and a.book.find(unsent).is_empty())
	a.linked = false
	a.book.remove(mine)
	OS.delay_msec(5)
	edit(other, mine, "still wanted")
	bar = sent(other)["list"]
	tell(a, A, bar)
	check("one changed by somebody who had not heard of the deletion is kept", a.book.find(mine).get("notes") == "still wanted")

	print("failures")
	check("a failed answer leaves an admin at it, sending nothing", fail(a, A).is_empty() and a.book.can_edit and not a.linked)
	var off := add(a, "While offline")
	check("nor does a change made then", sent(a).is_empty())
	a._process(AccountLink.TRY_AGAIN + 1.0)
	check("it asks again", not sent(a, "TIKIBAR_HELLO").is_empty() and sent(a, "TIKIBAR_HELLO")["version"] == 2)
	a = reopen(a)  # closed meanwhile
	fail(a, A)
	check("a first answer that failed is a visitor's, with the last list up", not a.book.can_edit and "While offline" in names(a.book.drinks))
	up = tell(a, A, bar)
	check("once it can be had, that change is sent", "While offline" in names(up["list"]["drinks"]) and not a.book.find(off).is_empty())
	bar = up["list"]
	check("a bar that is not a list is left alone", tell(a, A, {"residents": []}).is_empty() and not a.linked and not a.book.drinks.is_empty())

	print("an admin's own list, from the live version")
	var o := device()
	add(o, "Made signed out")
	_own(o, A, ["On the account", "Only on this phone"])
	var was := files(o)
	o = browser(o.book.dir)
	up = tell(o, A, bar)
	var join := sent(o, "TIKIBAR_JOIN")
	check("is sent to join, the account's and the one made signed out", join.get("who") == A
		and ["On the account", "Only on this phone", "Made signed out"].all(func(t): return t in names(join["list"]["drinks"])))
	check("and not mixed in here meanwhile, nor sent as a change", up.is_empty() and names(o.book.drinks) == names(bar["drinks"]))
	fail(o, A)
	tell(o, A, bar)
	check("a join that failed is tried again", not sent(o, "TIKIBAR_JOIN").is_empty())
	var joined := bar.duplicate(true)
	joined["drinks"] += join["list"]["drinks"].filter(func(d): return not str(d["id"]).begins_with("seed_"))
	check("joined, they are on the bar", tell(o, A, joined, {"joined": true}).is_empty() and "Only on this phone" in names(o.book.drinks))
	o = browser(o.book.dir)
	tell(o, A, joined)
	check("and are not sent again", sent(o, "TIKIBAR_JOIN").is_empty())
	var now := files(o)
	check("the old files are as they were", was.keys().all(func(k): return now[k] == was[k]))
	tell(o, B, joined)
	check("another admin on this browser does not send the signed-out one as theirs", sent(o, "TIKIBAR_JOIN").is_empty())
	var plain := device()
	plain = browser(plain.book.dir)
	tell(plain, B, joined)
	check("untouched starters from before are not sent", plain.posted.is_empty())
	var v := device()
	var seeds := DrinkBook.seeds()
	for s in seeds:
		s.erase("edited")
	seeds.remove_at(1)
	seeds[0]["rating"] = 4
	_v1(v.book.dir, seeds + [{"id": "d1_1", "name": "Old own", "ingredients": []}])
	v = browser(v.book.dir)
	tell(v, A, bar)
	join = sent(v, "TIKIBAR_JOIN")
	check("a list from the very first version: what was changed counts as changed, what was deleted as deleted", "Old own" in names(join["list"]["drinks"])
		and join["list"]["drinks"][0]["edited"] > 0 and join["list"]["drinks"][1]["edited"] == 0 and join["list"]["deleted"].has("seed_zombie"))

	print("visitors")
	var public: Array = bar["drinks"].duplicate(true)
	for d in public:
		d.erase("edited")  # the site leaves it out
	var x := browser()
	check("see the bar, and send nothing", show(x, public).is_empty() and names(x.book.drinks) == names(public))
	var one: String = public[0]["id"]
	add(x, "Sneaked in")
	edit(x, one, "scribble")
	x.book.rate(one, 1)
	x.book.remove(one)
	x.book.restore_seeds()
	check("adding, editing, starring, deleting, resetting do nothing", names(x.book.drinks) == names(public) and x.book.find(one)["notes"] == public[0]["notes"]
		and x.book.find(one)["rating"] == int(public[0]["rating"]) and x.posted.is_empty())
	fail(x)
	check("a bar that cannot be fetched leaves the drinks up", names(x.book.drinks) == names(public))
	x = browser(x.book.dir)
	fail(x)
	check("opened again then, the last ones shown are up", names(x.book.drinks) == names(public))
	var y := browser()
	fail(y)
	check("never fetched: an empty counter, not made-up drinks", y.book.drinks.is_empty())
	show(y, null)
	check("a bar nobody has put a drink on: the six starters", y.book.drinks.size() == 6)
	show(y, public)
	check("which go when somebody has", names(y.book.drinks) == names(public) and y.book.find("seed_zombie").is_empty())
	var old := device()
	add(old, "Visitor's signed out")
	_own(old, B, ["Visitor's signed in"])
	was = files(old)
	old = browser(old.book.dir)
	show(old, public)
	add(old, "No")
	now = files(old)
	now.erase("cocktails_bar.json")
	check("a visitor's own old lists are left as they were, not sent and not on the bar", now == was and names(old.book.drinks) == names(public) and old.posted.is_empty())
	tell(a, A, bar)
	show(a, public)
	check("an admin who signs out is a visitor", not a.book.can_edit and names(a.book.drinks) == names(public))
	a.posted.clear()
	add(a, "No")
	check("and changes nothing", a.posted.is_empty() and names(a.book.drinks) == names(public))
	check("signed in again, nothing is lost", tell(a, A, bar).is_empty() and names(a.book.drinks) == names(bar["drinks"]))
	x.posted.clear()
	x.receive({"type": "TIKIBAR_ACCOUNT", "who": B, "save": {"drinks": []}})
	check("an answer from before there was one bar is not listened to", x.posted.is_empty() and names(x.book.drinks) == names(public))

	print("the desktop's own list")
	var desk := device()
	check("starts from the starters, untouched", desk.book.drinks.size() == 6 and not desk.book.touched())
	desk.hosted = false
	add(desk, "Piña \"Colada\" ñ 🍹 </script> \\ 'x'")
	check("odd characters are read back", reopen(desk).book.drinks.back()["name"] == "Piña \"Colada\" ñ 🍹 </script> \\ 'x'")
	desk.book.restore_seeds()
	check("putting the classics back keeps the other drinks", desk.book.drinks.size() == 7)
	var file := FileAccess.open(desk.book.dir.path_join("cocktails.json"), FileAccess.WRITE)
	file.store_string("{\"drinks\": [ oops")
	file.close()
	desk = reopen(desk)
	check("a damaged file falls back to the starters and is set aside", desk.book.drinks.size() == 6 and FileAccess.file_exists(desk.book.dir.path_join("cocktails.json.damaged")))

	print("glasses and dressing")
	var lib := device()
	var all_there := true
	for id: String in DrinkBook.GLASSES:
		for tag in ["", "_lo", "_drink", "_drink_lo"]:
			all_there = all_there and DrinkModels.piece(id + tag) != null
		all_there = all_there and GlassKinds.SHAPES.has(id) and DrinkBook.shown_glass(id) == id
		add_in(lib, id)
	check("every one of the %d vessels has its models, its drink and its symbol" % DrinkBook.GLASSES.size(), all_there and DrinkBook.GLASSES.size() == 26)
	lib = reopen(lib)
	check("each is saved and read back under its own name", DrinkBook.GLASSES.all(func(id): return lib.book.drinks.any(func(d): return d["glass"] == id and d["name"] == id)))
	check("the first six keep their names", DrinkBook.FIRST_SIX.all(func(id): return id in DrinkBook.GLASSES))
	check("the starters are in the same glasses as ever", DrinkBook.seeds().map(func(d): return d["glass"]) == ["rocks", "highball", "coconut", "rocks", "tiki_mug", "coupe"])
	var bits_there := true
	for id: String in DrinkDress.GARNISH + DrinkDress.EXTRAS:
		for tag in ["", "_lo"]:
			for piece: String in {"salt_rim": ["crust"], "sugar_rim": ["crust"], "umbrella": ["umbrella_paper", "umbrella_stick"]}.get(id, [id]):
				bits_there = bits_there and DrinkModels.piece(piece + tag) != null
	check("every garnish and accessory has its models", bits_there)

	var fut := device()
	var odd_id := add_in(fut, "crystal_skull")
	var odd_drink := fut.book.find(odd_id).duplicate(true)
	odd_drink["sparkle"] = {"much": 3}
	odd_drink["dress"] = {"ice": "cubes", "bits": ["cherry", "gold_leaf"], "umbrella": "#ff6a4d"}
	fut.book.put(odd_drink)
	check("a glass from a newer version is drawn as a rocks glass", DrinkBook.shown_glass("crystal_skull") == "rocks" and DrinkDress.parts(fut.book.find(odd_id), false).size() >= 4)
	fut = reopen(fut)
	var back := fut.book.find(odd_id)
	check("but its name, and fields we do not know, stay saved", back["glass"] == "crystal_skull" and back["sparkle"]["much"] == 3 and "gold_leaf" in back["dress"]["bits"])
	fut = reopen(fut)
	fut.book.rate(odd_id, 4)
	check("and survive an edit here", fut.book.find(odd_id)["glass"] == "crystal_skull" and fut.book.find(odd_id).has("sparkle") and fut.book.find(odd_id)["rating"] == 4)
	var kept := browser()
	tell(kept, A, {"drinks": fut.book.drinks, "deleted": {}})
	check("on the bar too", kept.book.find(odd_id)["glass"] == "crystal_skull" and kept.book.find(odd_id).has("sparkle"))

	print("reading a drink's words")
	var by := {}
	for d in DrinkBook.seeds():
		by[d["id"]] = DrinkDress.of(d)
	check("starters: ice", [by["seed_mai_tai"]["ice"], by["seed_zombie"]["ice"], by["seed_painkiller"]["ice"], by["seed_jungle_bird"]["ice"], by["seed_navy_grog"]["ice"], by["seed_daiquiri"]["ice"]]
		== ["crushed", "crushed", "cubes", "cubes", "crushed", "none"])
	check("starters: garnish", by["seed_mai_tai"]["bits"] == ["lime_shell", "mint_sprig"] and by["seed_zombie"]["bits"] == ["mint_sprig"]
		and by["seed_painkiller"]["bits"] == ["pineapple_wedge", "grated_nutmeg"] and by["seed_jungle_bird"]["bits"] == ["pineapple_wedge"]
		and by["seed_navy_grog"]["bits"] == ["straw_paper"] and by["seed_daiquiri"]["bits"] == ["lime_wheel"])
	for t: Array in [["Blend with ice until smooth", "", "frozen", []], ["Shake with ice. Strain into a coupe.", "Lemon peel", "none", ["lemon_twist"]],
			["Stir with ice. Strain over one large cube.", "Orange twist, brandied cherry", "block", ["orange_twist", "cherry"]],
			["Build over ice.", "Lime wedge", "cubes", ["lime_wedge"]], ["Shake with crushed ice, strain.", "none", "none", []],
			["Shake with ice, strain into a salt rimmed glass over fresh ice", "Lime wheel", "cubes", ["lime_wheel", "salt_rim"]],
			["Stir with ice cubes, strain.", "2 olives on a pick", "none", ["olive", "pick"]], ["Swizzle with crushed ice.", "Mint, umbrella, bamboo straw", "crushed", ["mint_sprig", "umbrella", "straw_bamboo"]],
			["Shake with ice and pour into a chilled glass. No ice.", "Orchid, flaming lime shell", "none", ["lime_shell", "orchid", "flame"]],
			["Shake without ice, then with ice. Strain.", "3 coffee beans", "none", ["coffee_beans"]]]:
		var got := DrinkDress.of({"id": "x", "method": t[0], "garnish": t[1], "ingredients": []})
		check("\"%s\" / \"%s\"" % [t[0], t[1]] + ("" if got["ice"] == t[2] and got["bits"] == t[3] else "  got %s %s" % [got["ice"], got["bits"]]), got["ice"] == t[2] and got["bits"] == t[3])
	var volcano := DrinkDress.of({"id": "v", "glass": "volcano_bowl", "method": "Pour over ice.", "garnish": "Mint sprig, spent lime shell"})
	check("a volcano bowl with mint and a lime shell wears just those", volcano["bits"] == ["lime_shell", "mint_sprig"] and volcano["ice"] == "cubes")
	check("a choice by hand beats the words, even choosing nothing", DrinkDress.of({"garnish": "Mint", "dress": {"ice": "none", "bits": []}})["bits"].is_empty())
	check("dressing a drink by its words saves nothing", not DrinkBook.seeds()[0].has("dress") and not device().book.touched())


func add_in(link: AccountLink, glass: String) -> String:
	var d := DrinkBook.blank()
	d["name"] = glass
	d["glass"] = glass
	link.book.put(d)
	return d["id"]


func _v1(folder: String, list: Array) -> void:
	var file := FileAccess.open(folder.path_join("cocktails.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify({"version": 1, "drinks": list}, "\t"))
	file.close()


## An account's list as the live version keeps it on a device.
func _own(link: AccountLink, who: String, titles: Array) -> void:
	var list := DrinkBook.seeds()
	for t in titles:
		var d := DrinkBook.blank()
		d["name"] = t
		d["edited"] = 1000 + list.size()
		list.append(d)
	for name_of in ["cocktails_%s.json" % who, "cocktails_last.json"]:
		var file := FileAccess.open(link.book.dir.path_join(name_of), FileAccess.WRITE)
		file.store_string(JSON.stringify({"who": who} if name_of == "cocktails_last.json" else {"version": 2, "drinks": list, "deleted": {}}))
		file.close()
