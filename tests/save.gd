extends SceneTree
## The list's saving, on scratch files in tests/save_run_<time>/ (never the real user:// ones), with the test acting as
## the site's page and account. Prints a line per check and "SAVE n ok, m bad".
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


## A device: a folder, a book and its link to the page.
func device(folder := "") -> AccountLink:
	n += 1
	var link := AccountLink.new()
	link.book = DrinkBook.new()
	link.book.dir = folder if folder != "" else root_dir.path_join("device_%d/" % n)
	DirAccess.make_dir_recursive_absolute(link.book.dir)
	link.book.load_or_seed()
	link.book.kept.connect(link.send)
	link.hosted = true
	return link


func reopen(link: AccountLink) -> AccountLink:
	return device(link.book.dir)


## The page's answer, and what the game sent back ({} for nothing), as it reads after a trip through JSON.
func tell(link: AccountLink, who: String, save: Variant, failed := false, owner := true) -> Dictionary:
	link.posted.clear()
	link.receive(JSON.parse_string(JSON.stringify(
		{"type": "TIKIBAR_ACCOUNT", "who": who, "save": save, "failed": failed, "owner": owner})))
	return sent(link)


## The page's answer to anybody but the owner.
func show(link: AccountLink, list: Variant, failed := false) -> Dictionary:
	link.posted.clear()
	link.receive(JSON.parse_string(JSON.stringify({"type": "TIKIBAR_ACCOUNT", "who": "", "save": null, "owner": false, "drinks": list, "failed": failed})))
	return sent(link)


## A device as the browser starts it: nobody is the owner until the page says so.
func browser(folder := "") -> AccountLink:
	n += 1
	var link := AccountLink.new()
	link.book = DrinkBook.new()
	link.book.mine = false
	link.book.dir = folder if folder != "" else root_dir.path_join("device_%d/" % n)
	DirAccess.make_dir_recursive_absolute(link.book.dir)
	link.book.load_or_seed()
	link.book.kept.connect(link.send)
	link.hosted = true
	return link


## Every file in a device's folder, whole.
func files(link: AccountLink) -> Dictionary:
	var out := {}
	for f in DirAccess.get_files_at(link.book.dir):
		out[f] = FileAccess.get_file_as_string(link.book.dir.path_join(f))
	return out


func sent(link: AccountLink) -> Dictionary:
	var saves := link.posted.filter(func(m): return m["type"] == "TIKIBAR_SAVE")
	return {} if saves.is_empty() else JSON.parse_string(JSON.stringify(saves.back()))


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
	print("starters")
	var a := device()
	check("a first visit has six starters, none counted as edited", a.book.drinks.size() == 6 and not a.book.touched())
	check("untouched starters are not sent to an empty account", tell(a, A, null).is_empty())
	a.posted.clear()
	var mine := add(a, "Mine")
	var up := sent(a)
	check("the first change after that sends the whole list, with whose it is and a time",
		up.get("who") == A and up["save"]["drinks"].size() == 7 and up["save"]["time"] is float and up["save"]["time"] > 1e12)
	a.book.remove("seed_zombie")
	edit(a, "seed_mai_tai", "my notes")
	var account: Dictionary = sent(a)["save"]
	var b := device()
	check("another device's untouched starters send nothing", tell(b, A, account).is_empty())
	check("and it shows the account's list, deleted starter gone",
		names(b.book.drinks) == names(a.book.drinks) and b.book.find("seed_zombie").is_empty()
		and b.book.find("seed_mai_tai")["notes"] == "my notes")
	var b2 := reopen(b)
	check("opened again with no answer yet, it still shows that list", names(b2.book.drinks) == names(a.book.drinks))

	print("both sides edited")
	var c := device()
	var c_only := add(c, "Made signed out")
	c.book.remove("seed_mai_tai")  # it had only ever seen the untouched starter
	edit(c, "seed_painkiller", "from c")
	up = tell(c, A, account)
	check("a list made signed out is joined to the account's and sent",
		not up.is_empty() and "Mine" in names(up["save"]["drinks"]) and "Made signed out" in names(up["save"]["drinks"]))
	check("the account's edited Mai Tai survives a starter deleted elsewhere", c.book.find("seed_mai_tai").get("notes") == "my notes")
	check("the deleted Zombie does not come back", c.book.find("seed_zombie").is_empty())
	check("the edited Painkiller goes up", c.book.find("seed_painkiller")["notes"] == "from c")
	account = up["save"]
	tell(a, A, account)
	edit(a, mine, "older")
	var old_account: Dictionary = sent(a)["save"]
	tell(c, A, old_account)
	c.linked = false
	OS.delay_msec(5)
	edit(c, mine, "newer")
	OS.delay_msec(5)
	up = tell(c, A, old_account)
	check("the newest copy of a drink wins (here)", up["save"]["drinks"].filter(func(d): return d["id"] == mine)[0]["notes"] == "newer")
	check("the newest copy of a drink wins (there)", tell(a, A, up["save"]).is_empty() and a.book.find(mine)["notes"] == "newer")
	account = up["save"]

	print("deletions")
	a.posted.clear()
	a.book.remove(c_only)
	account = sent(a)["save"]
	check("a drink deleted on one device goes from another that still has it",
		tell(c, A, account).is_empty() and c.book.find(c_only).is_empty())
	c = reopen(c)
	check("and stays gone after opening again", c.book.find(c_only).is_empty() and tell(c, A, account).is_empty())
	b = reopen(b)
	tell(b, A, account)
	var both := add(b, "Two minds")
	account = sent(b)["save"]
	tell(a, A, account)
	a.linked = false
	a.book.remove(both)
	OS.delay_msec(5)
	edit(b, both, "still wanted")
	account = sent(b)["save"]
	tell(a, A, account)
	check("a drink edited on a device that had not heard of the deletion is kept", a.book.find(both).get("notes") == "still wanted")

	print("failed load")
	var f := device()
	check("a failed load sends nothing", tell(f, A, null, true).is_empty() and not f.linked)
	f.posted.clear()
	var off := add(f, "While offline")
	check("nor does a change made after it", sent(f).is_empty())
	f._process(AccountLink.TRY_AGAIN + 1.0)
	check("it asks again", f.posted.any(func(m): return m["type"] == "TIKIBAR_HELLO"))
	up = tell(f, A, account)
	check("once it loads, that change joins the account's list",
		up["save"]["drinks"].size() == account["drinks"].size() + 1 and not f.book.find(off).is_empty())
	var g := device()
	check("a save that is not a list is left alone", tell(g, A, {"time": 5, "residents": []}).is_empty() and not g.linked)

	print("the live version's list (no edit times)")
	var v := device()
	var seeds := DrinkBook.seeds()
	for s in seeds:
		s.erase("edited")
	_v1(v.book.dir, seeds)
	v = reopen(v)
	check("untouched: counted as untouched, nothing sent", not v.book.touched() and tell(v, A, account).is_empty())
	v = device()
	seeds.remove_at(1)
	seeds[0]["rating"] = 4
	var extra := DrinkBook.blank()
	extra.erase("edited")
	extra["name"] = "Old own"
	seeds.append(extra)
	_v1(v.book.dir, seeds)
	v = reopen(v)
	up = tell(v, A, null)
	check("edited: goes up to an empty account whole", names(up["save"]["drinks"]) == names(seeds) and up["save"]["drinks"][0]["rating"] == 4)
	check("its deleted starter is remembered", up["save"]["deleted"].has("seed_zombie"))

	print("two people, one browser")
	var s := device()
	add(s, "Signed out list")
	tell(s, A, null)
	check("the first account takes the signed-out list", "Signed out list" in names(s.book.drinks))
	check("a second account is not sent it, or shown it", tell(s, B, null).is_empty() and not "Signed out list" in names(s.book.drinks))
	add(s, "B's own")
	tell(s, A, null)
	check("nor does the first get the second's", "Signed out list" in names(s.book.drinks) and not "B's own" in names(s.book.drinks))
	s.posted.clear()
	show(s, [])
	add(s, "After signing out")
	check("signed out, nothing can be added or sent", sent(s).is_empty() and s.book.drinks.is_empty())
	up = tell(s, A, null)
	check("and the list is back whole at the next sign in", "Signed out list" in names(up["save"]["drinks"]) and not "After signing out" in names(up["save"]["drinks"]))

	print("visitors: one bar for everybody")
	var bar: Array = account["drinks"].duplicate(true)
	for d in bar:
		d.erase("edited")  # the server leaves it out
	var x := browser()
	check("a visitor starts with an empty counter and no way to change it", x.book.drinks.is_empty() and not x.book.mine)
	check("then sees the owner's drinks, and sends nothing", show(x, bar).is_empty() and names(x.book.drinks) == names(bar))
	var one: String = bar[0]["id"]
	add(x, "Sneaked in")
	edit(x, one, "scribble")
	x.book.rate(one, 1)
	x.book.remove(one)
	x.book.restore_seeds()
	check("adding, editing, starring, deleting, resetting do nothing", names(x.book.drinks) == names(bar) and x.book.find(one)["notes"] == bar[0]["notes"]
		and x.book.find(one)["rating"] == int(bar[0]["rating"]) and sent(x).is_empty())
	show(x, null, true)
	check("a list that cannot be fetched leaves the drinks up", names(x.book.drinks) == names(bar))
	x.posted.clear()
	x._process(AccountLink.TRY_AGAIN + 1.0)
	check("and is asked for again", x.posted.any(func(m): return m["type"] == "TIKIBAR_HELLO"))
	x = browser(x.book.dir)
	show(x, null, true)
	check("opened again while it cannot be fetched, the last ones shown are up", names(x.book.drinks) == names(bar))
	var y := browser()
	show(y, null, true)
	check("never fetched: an empty counter, not made-up drinks", y.book.drinks.is_empty())
	show(y, null)
	check("an owner who has saved none: the six starters", y.book.drinks.size() == 6)
	show(y, bar)
	check("starters are not added to the owner's list, nor his deleted one brought back", names(y.book.drinks) == names(bar) and y.book.find("seed_zombie").is_empty())
	check("an answer from a page that says nothing of an owner changes nothing for a visitor", tell(y, B, account, false, false).is_empty() and not y.book.mine)
	var old := device()  # a visitor with a list of his own from the version before, signed out and on his account
	add(old, "Visitor's signed in")
	tell(old, B, null)
	add(old, "Visitor's more")
	var was := files(old)
	was.erase("cocktails_bar.json")
	old = browser(old.book.dir)
	show(old, bar)
	add(old, "No")
	var now := files(old)
	now.erase("cocktails_bar.json")
	check("a visitor's own old lists are left as they were, and not on the bar", now == was and names(old.book.drinks) == names(bar))

	print("the owner, from the live version")
	var o := device()
	add(o, "Only on this phone, signed out")
	tell(o, A, account)
	o.linked = false  # the last change never got through
	add(o, "Only on this phone, unsent")
	o.book.remove("seed_daiquiri")
	o = browser(o.book.dir)
	check("before the page answers he sees his last list, as a visitor", not o.book.mine and "Only on this phone, unsent" in names(o.book.drinks))
	show(o, null, true)
	check("a failed first answer sends nothing", sent(o).is_empty() and not o.book.mine)
	up = tell(o, A, account)
	var after := names(up["save"]["drinks"])
	check("signed in, everything joins: the account's and this device's", names(account["drinks"]).all(func(t): return t in after or t == "Daiquiri")
		and "Only on this phone, signed out" in after and "Only on this phone, unsent" in after)
	check("his deleted starters stay deleted, and none is there twice", not "Zombie" in after and not "Daiquiri" in after
		and after.all(func(t): return after.count(t) == 1))
	account = up["save"]
	show(o, null, true)
	check("a failed answer that is not about his account makes him a visitor", not o.book.mine)
	tell(o, A, account)
	tell(o, A, null, true, false)
	check("a hiccup on his own account leaves him the owner, sending nothing", o.book.mine and not o.linked)
	check("and then it goes on", tell(o, A, account).is_empty() and o.linked)
	var late := browser()  # a list made signed out in the live version, on another of his devices
	_v1(late.book.dir, DrinkBook.seeds() + [{"id": "d1_1", "name": "Old and signed out", "ingredients": []}])
	up = tell(late, A, account)
	check("a signed-out list from another device joins too", up["save"]["drinks"].size() == account["drinks"].size() + 1 and "Old and signed out" in names(up["save"]["drinks"]))
	show(late, bar)
	check("signed out again he sees the bar as anybody does", names(late.book.drinks) == names(bar) and not late.book.mine)
	check("and signed in again nothing is lost", tell(late, A, up["save"]).is_empty() and late.book.drinks.size() == up["save"]["drinks"].size())

	print("times and damage")
	var w := device()
	add(w, "x")
	up = tell(w, A, {"version": 2, "time": 9e12, "drinks": [], "deleted": {}})
	check("a save is always later than the account's, even with a slow clock", up["save"]["time"] > 9e12)
	var hurt := device()
	var file := FileAccess.open(hurt.book.dir.path_join("cocktails.json"), FileAccess.WRITE)
	file.store_string("{\"drinks\": [ oops")
	file.close()
	hurt = reopen(hurt)
	check("a damaged file falls back to the starters and is set aside, not sent",
		hurt.book.drinks.size() == 6 and tell(hurt, A, account).is_empty()
		and FileAccess.file_exists(hurt.book.dir.path_join("cocktails.json.damaged")))
	var odd := device()
	tell(odd, A, null)
	add(odd, "Piña \"Colada\" ñ 🍹 </script> \\ 'x'")
	check("odd characters survive the trip", tell(device(), A, sent(odd)["save"]).is_empty()
		and reopen(odd).book.drinks.back()["name"] == "Piña \"Colada\" ñ 🍹 </script> \\ 'x'")
	odd.book.restore_seeds()
	check("putting the classics back keeps the other drinks", odd.book.drinks.size() == 7)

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
	up = tell(reopen(fut), A, {"version": 2, "time": 5, "drinks": [], "deleted": {}})
	var back: Dictionary = up["save"]["drinks"].filter(func(d): return d["id"] == odd_id)[0]
	check("but its name, and fields we do not know, stay saved", back["glass"] == "crystal_skull" and back["sparkle"]["much"] == 3 and "gold_leaf" in back["dress"]["bits"])
	fut = reopen(fut)
	fut.book.rate(odd_id, 4)
	check("and survive an edit here", fut.book.find(odd_id)["glass"] == "crystal_skull" and fut.book.find(odd_id).has("sparkle") and fut.book.find(odd_id)["rating"] == 4)
	var stars := reopen(fut)
	var worn: Dictionary = JSON.parse_string(JSON.stringify({"version": 2, "time": 9, "drinks": stars.book.drinks, "deleted": {}}))
	for d in worn["drinks"]:  # what the first version sends back: unknown glasses turned to rocks, new fields dropped
		d.erase("dress")
		d.erase("sparkle")
		if not d["glass"] in DrinkBook.FIRST_SIX:
			d["glass"] = "rocks"
	up = tell(stars, A, worn)
	check("a copy worn down by the older version is mended from this device", not up.is_empty()
		and stars.book.find(odd_id)["glass"] == "crystal_skull" and stars.book.find(odd_id).has("dress"))
	check("and that settles: the next look at the account changes nothing", tell(stars, A, up["save"]).is_empty())
	OS.delay_msec(5)
	var other := device()
	tell(other, A, up["save"])
	var changed := other.book.find(odd_id).duplicate(true)
	changed["glass"] = "rocks"
	changed.erase("dress")
	other.book.put(changed)
	up = sent(other)
	tell(stars, A, up["save"])
	check("a real change to a rocks glass, or back to automatic, is not undone", stars.book.find(odd_id)["glass"] == "rocks" and not stars.book.find(odd_id).has("dress"))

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
