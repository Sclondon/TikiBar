class_name DrinkBook
extends RefCounted
## The list of cocktails. There is one bar, and everybody sees the drinks on it. The site's admins may change them, on as
## many devices as they like and two at once (AccountLink carries the list); everybody else is a visitor: with `can_edit`
## false the list is only looked at, and nothing is changed, written down as theirs, or sent. In the browser everybody is a
## visitor until the site's page says otherwise. A bar nobody has put a drink on is a few classic tiki drinks (Claude's
## pick), to edit or delete like any other. The desktop build has a list of its own.
##
## Files, all in `dir`: cocktails_edit_<account>.json is an admin's working copy of the bar, with whatever has not got
## through yet; cocktails_bar.json is the bar as last shown here, for until it is fetched, or when it cannot be.
## From before, when everybody had a list of their own: cocktails_<account>.json and, made signed out, cocktails.json (which
## the desktop build still uses). They are never written to again. An admin's are sent once, to join the bar (`old_list`,
## cocktails_joined_<account>.json says which); a visitor's are left where they are.
##
## So that two devices never lose each other's work, every drink has the time it was last edited (`edited`, ms; 0 is a
## starter nobody has touched) and every deleted one leaves behind which edit of it was thrown away (`deleted`), so a
## copy edited since, on a device that had not heard, is kept. See `merge`.

signal changed  # the drinks are different: draw them again
signal kept  # the list was changed here and written down: the bar wants it

## The vessels a drink can be in, by the names they are saved under (never rename one). The first version knew six.
const GLASSES := GlassKinds.TIKI + GlassKinds.CLASSIC
const FIRST_SIX := ["tiki_mug", "highball", "rocks", "coupe", "hurricane", "coconut"]
## Liquid colours to pick from (sRGB hex).
const COLOURS := ["#d8892f", "#f0b84a", "#f1dfa6", "#e0e6c0", "#d24a2e", "#a3253a", "#e77fa2", "#3fa7c9", "#6cb84a",
	"#5a2d17"]

var drinks: Array = []  # of Dictionary: id, name, glass, colour, ingredients [{amount, item}], method, garnish, notes, rating, edited
var _shown := ""  # an admin's: the list as it was last drawn
var deleted := {}  # id -> the `edited` of the copy that was deleted
var dir := "user://"  # the tests use a folder of their own
var who := ""  # whose copy this is: an account's id, or "" for one made signed out
var can_edit := not OS.has_feature("web")
var shared := false  # this is the bar everybody sees, not the desktop build's own list


# ---------------------------------------------------------------- this device's copy

func load_or_seed() -> void:
	if not can_edit:
		drinks = _last_shown()
		deleted = {}
		return
	var last := _read(dir.path_join("cocktails_last.json"))
	who = str(last.get("who", ""))
	_open(_path(who))


func save() -> bool:
	if not can_edit:
		return false
	if shared:  # (as anybody sees it: what shows here until the page has said who this is)
		_write(dir.path_join("cocktails_bar.json"), {"drinks": drinks})
	return _write(_path(who), {"version": 3 if shared else 2, "drinks": drinks, "deleted": deleted})


func find(id: String) -> Dictionary:
	for d in drinks:
		if d["id"] == id:
			return d
	return {}


func put(d: Dictionary) -> void:
	if not can_edit:
		return
	d = _clean(d)
	var old := find(d["id"])
	if not old.is_empty() and _same(old, d):
		return
	d["edited"] = _now(maxi(int(old.get("edited", 0)), int(deleted.get(d["id"], 0))))
	deleted.erase(d["id"])
	if old.is_empty():
		drinks.append(d)
	else:
		drinks[drinks.find(old)] = d
	_done()


func rate(id: String, stars: int) -> void:
	var d := find(id).duplicate(true)
	if d.is_empty():
		return
	d["rating"] = stars
	put(d)


func remove(id: String) -> void:
	var d := find(id)
	if d.is_empty() or not can_edit:
		return
	drinks.erase(d)
	deleted[id] = int(d["edited"])
	_done()


## Puts the six classics back as they first were; every other drink stays.
func restore_seeds() -> void:
	for s in seeds():
		put(s)


## Whether anything here is somebody's own work, not just the untouched starters.
func touched() -> bool:
	return not deleted.is_empty() or drinks.any(func(d): return int(d["edited"]) > 0)


# ---------------------------------------------------------------- a visitor

## The bar as anybody sees it: `list` is its drinks, or null when they could not be fetched (then those last shown here
## stay, or an empty counter).
func visit(list: Variant) -> void:
	var before := "" if can_edit else _text(drinks, {})
	can_edit = false
	deleted = {}
	if list is Array:
		drinks = []
		for d in list:
			if d is Dictionary:
				drinks.append(_clean(d))
		if _text(drinks, {}) != before:
			_write(dir.path_join("cocktails_bar.json"), {"drinks": drinks})
	elif before == "":
		drinks = _last_shown()
	if _text(drinks, {}) != before:
		changed.emit()


func _last_shown() -> Array:
	var data := _read(dir.path_join("cocktails_bar.json"))
	var out: Array = []
	if data.get("drinks") is Array:
		for d in data["drinks"]:
			if d is Dictionary:
				out.append(_clean(d))
	return out


# ---------------------------------------------------------------- an admin

## The whole list, to send.
func to_send() -> Dictionary:
	return {"drinks": drinks, "deleted": deleted}


## This is somebody who may change the bar, on account `id`: goes over to their working copy of it on this device.
func edit_as(id: String) -> void:
	if id == "" or (can_edit and shared and id == who):
		return
	can_edit = true
	shared = true
	who = id
	drinks = []
	deleted = {}
	_shown = ""
	var data := _read(_path(id))
	if data.get("drinks") is Array:
		_take(data, 1)


## Takes in the bar as the site has it (null: nobody has put a drink on it). Returns "send" when this device has something
## it lacks, "same" when it does not, "bad" when it is not a list we know (nothing is touched, and nothing may be sent).
func take_bar(theirs: Variant) -> String:
	if theirs != null and not (theirs is Dictionary and theirs.get("drinks") is Array):
		return "bad"
	var answer := "same"
	if theirs == null:
		if touched():
			answer = "send"
		else:
			drinks = seeds()
			deleted = {}
	else:
		var held := DrinkBook.new()
		held._take(theirs.merged({"version": 3}), 1)
		_adopt(merge({"drinks": held.drinks, "deleted": held.deleted}, to_send()))
		if _text(drinks, deleted) != _text(held.drinks, held.deleted):
			answer = "send"
	if _shown != _text(drinks, deleted):
		_shown = _text(drinks, deleted)
		save()
		changed.emit()
	return answer


## The drinks this admin had here before there was one bar, the account's copy and one made signed out in one; empty when
## there are none of their own, or they have joined the bar already.
func old_list() -> Dictionary:
	var own := DrinkBook.new()
	var data := _read(dir.path_join("cocktails_%s.json" % who.validate_filename()))
	if data.get("drinks") is Array:
		own._take(data, 1)
	var guest_path := dir.path_join("cocktails.json")
	var guest := _read(guest_path)
	if guest.get("drinks") is Array and str(guest.get("claimed_by", "")) == "" and _joined_by() in ["", who]:
		var made := DrinkBook.new()
		made._take(guest, _stamp_of(guest_path))
		if own.drinks.is_empty() and own.deleted.is_empty():
			own = made
		elif made.touched():
			own._adopt(merge({"drinks": own.drinks, "deleted": own.deleted}, {"drinks": made.drinks, "deleted": made.deleted}))
	if not own.touched():
		return {}
	var list := own.to_send()
	var known := _read(_joined_path())
	return {} if str(known.get("list", "")) == _text(list["drinks"], list["deleted"]).md5_text() else list


## The bar has them now. The list made signed out is this admin's from here on, and nobody else's who signs in here.
func old_list_joined(list: Dictionary) -> void:
	_write(_joined_path(), {"list": _text(list["drinks"], list["deleted"]).md5_text()})
	var claims := _read(dir.path_join("cocktails_joined.json"))
	if not claims.has("signed_out"):
		_write(dir.path_join("cocktails_joined.json"), {"signed_out": who})


func _joined_path() -> String:
	return dir.path_join("cocktails_joined_%s.json" % who.validate_filename())


## Which admin's the list made signed out has become, or "".
func _joined_by() -> String:
	return str(_read(dir.path_join("cocktails_joined.json")).get("signed_out", ""))


## The bar's list and this device's in one (the site does the same sums: server/tikiBar/bar.js): drink by drink the newest copy wins, a drink only one side has is kept,
## and a deletion stands for the copy that was deleted and any older one. Starters nobody has touched never add to the bar's.
static func merge(theirs: Dictionary, ours: Dictionary) -> Dictionary:
	var gone: Dictionary = theirs["deleted"].duplicate()
	for id in ours["deleted"]:
		gone[id] = maxi(int(gone.get(id, 0)), int(ours["deleted"][id]))
	var out: Array = []
	var at := {}
	for d in theirs["drinks"]:
		at[d["id"]] = out.size()
		out.append(d)
	for d in ours["drinks"]:
		if at.has(d["id"]):
			var held: Dictionary = out[at[d["id"]]]
			if int(d["edited"]) > int(held["edited"]) or (int(d["edited"]) == int(held["edited"]) and _worn_down(held, d)):
				out[at[d["id"]]] = d
		elif int(d["edited"]) > 0:
			at[d["id"]] = out.size()
			out.append(d)
	out = out.filter(func(d): return not gone.has(d["id"]) or int(d["edited"]) > int(gone[d["id"]]))
	for d in out:
		gone.erase(d["id"])
	return {"drinks": out, "deleted": gone}


## Whether `held` is `ours` after a trip through a version that knew less: the first one turned every glass it did not
## know into a rocks glass, and dropped the fields it did not know, without counting that as an edit.
static func _worn_down(held: Dictionary, ours: Dictionary) -> bool:
	if held["glass"] == "rocks" and not ours["glass"] in FIRST_SIX:
		return true
	return ours.keys().any(func(k): return not held.has(k)) and held.keys().all(func(k): return ours.has(k))


# ---------------------------------------------------------------- pieces

func _done() -> void:
	_shown = _text(drinks, deleted)
	save()
	changed.emit()
	kept.emit()


func _adopt(list: Dictionary) -> void:
	drinks = list["drinks"].duplicate(true)
	deleted = list["deleted"].duplicate()


func _open(path: String) -> void:
	var data := _read(path)
	if data.get("drinks") is Array:
		_take(data, _stamp_of(path))
		return
	if FileAccess.file_exists(path):  # damaged: set aside, not written over
		DirAccess.copy_absolute(path, path + ".damaged")
	drinks = seeds()
	deleted = {}
	save()


## Reads a list in. One from before edits were timed (version 1) is compared with the starters: whatever differs was
## edited at `stamp`, and a starter that is missing was deleted.
func _take(data: Dictionary, stamp: int) -> void:
	drinks = []
	deleted = {}
	for d in data["drinks"]:
		if d is Dictionary:
			drinks.append(_clean(d))
	if int(data.get("version", 1)) >= 2:
		if data.get("deleted") is Dictionary:
			for id in data["deleted"]:
				deleted[str(id)] = int(data["deleted"][id])
		return
	var starters := {}
	for s in seeds():
		starters[s["id"]] = s
	for d in drinks:
		d["edited"] = 0 if starters.has(d["id"]) and _same(starters[d["id"]], d) else stamp
	for id in starters:
		if find(id).is_empty():
			deleted[id] = 0


func _path(id: String) -> String:
	if shared:
		return dir.path_join("cocktails_edit_%s.json" % id.validate_filename())
	return dir.path_join("cocktails.json" if id == "" else "cocktails_%s.json" % id.validate_filename())


static func _stamp_of(path: String) -> int:
	return maxi(1, int(FileAccess.get_modified_time(path)) * 1000)


## Now in ms, but always later than `after` (a device's clock may be behind another's).
static func _now(after: int) -> int:
	return maxi(int(Time.get_unix_time_from_system() * 1000.0), after + 1)


static func _read(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary:
		return {}
	return json.data


static func _write(path: String, data: Dictionary) -> bool:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		push_warning("could not save " + path)
		return false
	var ok := f.store_string(JSON.stringify(data, "\t"))
	f.close()
	return ok


static func _text(list: Array, gone: Dictionary) -> String:
	return JSON.stringify([list, gone], "", true)


## The same drink, whenever it was edited.
static func _same(a: Dictionary, b: Dictionary) -> bool:
	var x := _clean(a)
	var y := _clean(b)
	x["edited"] = 0
	y["edited"] = 0
	return _text([x], {}) == _text([y], {})


static func new_id() -> String:
	return "d%d_%d" % [Time.get_unix_time_from_system(), randi() % 100000]


## The vessel to draw for a saved name: one from a newer version than this is shown as a rocks glass, but stays saved.
static func shown_glass(id: String) -> String:
	return id if GlassKinds.PLACES.has(id) else "rocks"


static func blank() -> Dictionary:
	return {"id": new_id(), "name": "", "glass": "rocks", "colour": COLOURS[0],
		"ingredients": [{"amount": "", "item": ""}], "method": "", "garnish": "", "notes": "", "rating": 0, "edited": 0}


static func _clean(d: Dictionary) -> Dictionary:
	var out := blank()
	for k in out.keys():
		if d.has(k):
			out[k] = d[k]
	if not (out["glass"] is String or out["glass"] is StringName) or out["glass"] == "":
		out["glass"] = "rocks"  # (a name we do not know is a newer version's: kept as it is, see shown_glass)
	for k in d:  # what a newer version saved and this one does not know is kept with the drink
		if not out.has(k):
			out[k] = d[k]
	if out.has("dress") and not out["dress"] is Dictionary:
		out.erase("dress")
	out["rating"] = clampi(int(out["rating"]), 0, 5)
	out["edited"] = maxi(0, int(out["edited"]))
	var ing: Array = []
	if out["ingredients"] is Array:
		for i in out["ingredients"]:
			if i is Dictionary:
				ing.append({"amount": str(i.get("amount", "")), "item": str(i.get("item", ""))})
	out["ingredients"] = ing
	for k in ["id", "name", "colour", "method", "garnish", "notes"]:
		out[k] = str(out[k])
	return out


static func _ing(pairs: Array) -> Array:
	var out: Array = []
	for i in range(0, pairs.size(), 2):
		out.append({"amount": pairs[i], "item": pairs[i + 1]})
	return out


## Six classic tiki drinks, from the usual published specs (Trader Vic's Mai Tai, Beachbum Berry's versions of
## Don the Beachcomber's Zombie and Navy Grog, Pusser's Painkiller, the modern Jungle Bird).
static func seeds() -> Array:
	return [
		{"id": "seed_mai_tai", "name": "Mai Tai", "glass": "rocks", "colour": "#d8892f",
			"ingredients": _ing(["2 oz", "Aged Jamaican rum", "3/4 oz", "Lime juice", "1/2 oz", "Orange curaçao",
				"1/4 oz", "Orgeat", "1/4 oz", "Rich simple syrup"]),
			"method": "Shake with crushed ice. Pour unstrained into a double old fashioned glass.",
			"garnish": "Spent lime shell, mint sprig", "notes": "", "rating": 0, "edited": 0},
		{"id": "seed_zombie", "name": "Zombie", "glass": "highball", "colour": "#c0562a",
			"ingredients": _ing(["1 1/2 oz", "Gold Puerto Rican rum", "1 1/2 oz", "Aged Jamaican rum",
				"1 oz", "151 Demerara rum", "3/4 oz", "Lime juice", "1/2 oz", "Don's mix (grapefruit, cinnamon syrup)",
				"1/2 oz", "Falernum", "1 tsp", "Grenadine", "6 drops", "Pernod", "1 dash", "Angostura bitters"]),
			"method": "Flash blend with 6 oz crushed ice. Pour into a tall glass and top with ice.",
			"garnish": "Mint sprig", "notes": "", "rating": 0, "edited": 0},
		{"id": "seed_painkiller", "name": "Painkiller", "glass": "coconut", "colour": "#f1dfa6",
			"ingredients": _ing(["2 oz", "Navy rum", "4 oz", "Pineapple juice", "1 oz", "Orange juice",
				"1 oz", "Cream of coconut"]),
			"method": "Shake with ice. Pour over ice.",
			"garnish": "Grated nutmeg, pineapple wedge", "notes": "", "rating": 0, "edited": 0},
		{"id": "seed_jungle_bird", "name": "Jungle Bird", "glass": "rocks", "colour": "#a3253a",
			"ingredients": _ing(["1 1/2 oz", "Blackstrap rum", "3/4 oz", "Campari", "1 1/2 oz", "Pineapple juice",
				"1/2 oz", "Lime juice", "1/2 oz", "Demerara syrup"]),
			"method": "Shake with ice. Strain over fresh ice.",
			"garnish": "Pineapple wedge", "notes": "", "rating": 0, "edited": 0},
		{"id": "seed_navy_grog", "name": "Navy Grog", "glass": "tiki_mug", "colour": "#f0b84a",
			"ingredients": _ing(["1 oz", "Demerara rum", "1 oz", "Dark Jamaican rum", "1 oz", "White Puerto Rican rum",
				"3/4 oz", "Lime juice", "3/4 oz", "White grapefruit juice", "1 oz", "Honey mix (1:1)",
				"3/4 oz", "Soda water"]),
			"method": "Shake with ice. Strain over an ice cone.",
			"garnish": "Ice cone, straw", "notes": "", "rating": 0, "edited": 0},
		{"id": "seed_daiquiri", "name": "Daiquiri", "glass": "coupe", "colour": "#e0e6c0",
			"ingredients": _ing(["2 oz", "White rum", "1 oz", "Lime juice", "3/4 oz", "Simple syrup"]),
			"method": "Shake hard with ice. Double strain into a chilled coupe.",
			"garnish": "Lime wheel", "notes": "", "rating": 0, "edited": 0},
	]
