class_name DrinkBook
extends RefCounted
## The list of cocktails, kept in user://cocktails.json (IndexedDB on the web, so it stays between visits).
## A first visit starts from a few classic tiki drinks (Claude's pick), which can be edited or deleted like any other.

signal changed

const PATH := "user://cocktails.json"
const GLASSES := ["tiki_mug", "highball", "rocks", "coupe", "hurricane", "coconut"]
## Liquid colours to pick from (sRGB hex).
const COLOURS := ["#d8892f", "#f0b84a", "#f1dfa6", "#e0e6c0", "#d24a2e", "#a3253a", "#e77fa2", "#3fa7c9", "#6cb84a",
	"#5a2d17"]

var drinks: Array = []  # of Dictionary: id, name, glass, colour, ingredients [{amount, item}], method, garnish, notes, rating


func load_or_seed() -> void:
	if FileAccess.file_exists(PATH):
		var f := FileAccess.open(PATH, FileAccess.READ)
		var data = JSON.parse_string(f.get_as_text())
		if data is Dictionary and data.get("drinks") is Array:
			drinks = []
			for d in data["drinks"]:
				if d is Dictionary:
					drinks.append(_clean(d))
			return
	drinks = seeds()
	save()


func save() -> void:
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	if f == null:
		push_warning("could not save " + PATH)
		return
	f.store_string(JSON.stringify({"version": 1, "drinks": drinks}, "\t"))
	f.close()
	changed.emit()


func find(id: String) -> Dictionary:
	for d in drinks:
		if d["id"] == id:
			return d
	return {}


func put(d: Dictionary) -> void:
	d = _clean(d)
	for i in drinks.size():
		if drinks[i]["id"] == d["id"]:
			drinks[i] = d
			save()
			return
	drinks.append(d)
	save()


func remove(id: String) -> void:
	for i in drinks.size():
		if drinks[i]["id"] == id:
			drinks.remove_at(i)
			save()
			return


func reset_to_seeds() -> void:
	drinks = seeds()
	save()


static func new_id() -> String:
	return "d%d_%d" % [Time.get_unix_time_from_system(), randi() % 100000]


static func blank() -> Dictionary:
	return {"id": new_id(), "name": "", "glass": "rocks", "colour": COLOURS[0],
		"ingredients": [{"amount": "", "item": ""}], "method": "", "garnish": "", "notes": "", "rating": 0}


static func _clean(d: Dictionary) -> Dictionary:
	var out := blank()
	for k in out.keys():
		if d.has(k):
			out[k] = d[k]
	if not (out["glass"] in GLASSES):
		out["glass"] = "rocks"
	out["rating"] = clampi(int(out["rating"]), 0, 5)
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
			"garnish": "Spent lime shell, mint sprig", "notes": "", "rating": 0},
		{"id": "seed_zombie", "name": "Zombie", "glass": "highball", "colour": "#c0562a",
			"ingredients": _ing(["1 1/2 oz", "Gold Puerto Rican rum", "1 1/2 oz", "Aged Jamaican rum",
				"1 oz", "151 Demerara rum", "3/4 oz", "Lime juice", "1/2 oz", "Don's mix (grapefruit, cinnamon syrup)",
				"1/2 oz", "Falernum", "1 tsp", "Grenadine", "6 drops", "Pernod", "1 dash", "Angostura bitters"]),
			"method": "Flash blend with 6 oz crushed ice. Pour into a tall glass and top with ice.",
			"garnish": "Mint sprig", "notes": "", "rating": 0},
		{"id": "seed_painkiller", "name": "Painkiller", "glass": "coconut", "colour": "#f1dfa6",
			"ingredients": _ing(["2 oz", "Navy rum", "4 oz", "Pineapple juice", "1 oz", "Orange juice",
				"1 oz", "Cream of coconut"]),
			"method": "Shake with ice. Pour over ice.",
			"garnish": "Grated nutmeg, pineapple wedge", "notes": "", "rating": 0},
		{"id": "seed_jungle_bird", "name": "Jungle Bird", "glass": "rocks", "colour": "#a3253a",
			"ingredients": _ing(["1 1/2 oz", "Blackstrap rum", "3/4 oz", "Campari", "1 1/2 oz", "Pineapple juice",
				"1/2 oz", "Lime juice", "1/2 oz", "Demerara syrup"]),
			"method": "Shake with ice. Strain over fresh ice.",
			"garnish": "Pineapple wedge", "notes": "", "rating": 0},
		{"id": "seed_navy_grog", "name": "Navy Grog", "glass": "tiki_mug", "colour": "#f0b84a",
			"ingredients": _ing(["1 oz", "Demerara rum", "1 oz", "Dark Jamaican rum", "1 oz", "White Puerto Rican rum",
				"3/4 oz", "Lime juice", "3/4 oz", "White grapefruit juice", "1 oz", "Honey mix (1:1)",
				"3/4 oz", "Soda water"]),
			"method": "Shake with ice. Strain over an ice cone.",
			"garnish": "Ice cone, straw", "notes": "", "rating": 0},
		{"id": "seed_daiquiri", "name": "Daiquiri", "glass": "coupe", "colour": "#e0e6c0",
			"ingredients": _ing(["2 oz", "White rum", "1 oz", "Lime juice", "3/4 oz", "Simple syrup"]),
			"method": "Shake hard with ice. Double strain into a chilled coupe.",
			"garnish": "Lime wheel", "notes": "", "rating": 0},
	]
