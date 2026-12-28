class_name IngredientMatch
extends RefCounted
## Finds the picture for an ingredient written any way the user likes ("Aged Jamaican rum", "fresh lime juice", "2 dashes
## Peychaud's"). It only ever reads the words; it never changes them.
##
## Each line of RULES is a picture and the phrases that mean it. A phrase counts when all its words are there, in any order.
## The phrase with the most words wins; between equals the one whose words come last (in "vanilla vodka" the vodka), then the
## one higher in the list. "~" in front makes a phrase a last resort, unless the
## name ends with it. Plurals, accents and capitals do not matter.
## Test: tests/ingredients.gd.

const NOTHING := ""
const PLAIN := "plain"  # a bottle that could be anything

const RULES := [
	# rum: how it is made beats where it is from
	["rum_overproof", "overproof rum, 151 rum, 151, 126 rum, wray nephew, navy strength rum, high proof rum, rum fire"],
	["rum_coconut", "coconut rum, coconut liqueur, malibu"],
	["rum_spiced", "spiced rum, sailor jerry, captain morgan, kraken"],
	["rum_dark", "dark rum, black rum, blackstrap rum, blackstrap, navy rum, black strap rum, goslings, gosling, myers rum, pusser, dark demerara rum, dark jamaican rum"],
	["rum_white", "white rum, light rum, silver rum, blanco rum, blanc rum, clear rum, plata rum, carta blanca, agricole, agricole rum, agricole blanc rum, clairin, bacardi"],
	["rum_gold", "gold rum, golden rum, amber rum, oro rum, rum"],
	["rum_aged", "aged rum, anejo rum, old rum, vieux rum, year rum, reserve rum, extra rum, xo rum, aged agricole rum, vieux agricole rum, smith cross, appleton, el dorado, plantation, planteray, mount gay, havana club, jamaican rum, demerara rum, jamaica rum, martinique rum, barbados rum, guyana rum, guyanese rum"],
	["rum_dark", "aged navy rum, aged dark rum, aged black rum, dark aged jamaican rum"],
	["cachaca", "cachaca"],
	# clear spirits
	["gin", "gin, dry gin, tom gin, genever, tanqueray, hendrick, beefeater, bombay sapphire, plymouth"],
	["berry_liqueur", "sloe gin, cherry heering, heering, cherry liqueur, chambord, raspberry liqueur, framboise, creme framboise, creme mure, mure, blackberry liqueur, strawberry liqueur, creme fraise, cherry brandy, blackberry brandy"],
	["vodka", "vodka, tito"],
	["tequila_blanco", "tequila, blanco tequila, silver tequila, plata tequila, white tequila"],
	["tequila_reposado", "reposado tequila, reposado, anejo tequila, gold tequila, aged tequila, extra anejo tequila"],
	["mezcal", "mezcal, sotol, raicilla"],
	["pisco", "pisco, singani"],
	# whiskey and brandy
	["bourbon", "bourbon, bourbon whiskey, bourbon whisky, whiskey, whisky, tennessee whiskey"],
	["rye", "rye, rye whiskey, rye whisky, canadian whisky, canadian whiskey"],
	["scotch", "scotch, scotch whisky, scotch whiskey, islay, islay scotch, laphroaig, lagavulin, irish whiskey, irish whisky, japanese whisky, japanese whiskey, single malt, peated whisky"],
	["cognac", "cognac, brandy, armagnac, calvados, applejack, apple brandy, vsop, spanish brandy, grape brandy, pear brandy"],
	# liqueurs
	["curacao_blue", "blue curacao, blue curacao liqueur"],
	["curacao_orange", "curacao, orange curacao, dry curacao, triple sec, cointreau, grand marnier, orange liqueur, combier, orange brandy"],
	["maraschino", "maraschino, maraschino liqueur, luxardo, luxardo maraschino, luxardo maraschino liqueur"],
	["falernum", "falernum, velvet falernum, falernum liqueur, falernum syrup"],
	["allspice", "allspice dram, pimento dram, allspice liqueur, allspice, pimento liqueur, dram"],
	["red_bitter", "campari, red bitter, bitter aperitivo, campari bitter, red aperitivo"],
	["aperitivo", "aperol, aperitivo, select aperitivo, aperol aperitivo"],
	["amaro", "amaro, cynar, fernet, fernet branca, averna, montenegro, ramazzotti, nonino, amer picon, jagermeister, suze"],
	["herbal", "chartreuse, green chartreuse, yellow chartreuse, benedictine, galliano, strega, genepy, herbal liqueur"],
	["absinthe", "absinthe, pernod, pastis, ricard, herbsaint, ouzo, sambuca, anisette, arak, anise liqueur"],
	["elderflower", "elderflower, elderflower liqueur, elderflower cordial, elderflower syrup, st germain"],
	["coffee_liqueur", "coffee liqueur, coffee liquor, kahlua, tia maria, mr black, creme cafe, espresso liqueur"],
	["amaretto", "amaretto, disaronno, almond liqueur"],
	["banana_liqueur", "banana liqueur, creme banane, creme banana, giffard banane, 99 banana"],
	["cacao", "creme cacao, cacao liqueur, chocolate liqueur, white creme cacao, dark creme cacao, cacao"],
	["cassis", "cassis, creme cassis, blackcurrant liqueur"],
	["peach_liqueur", "peach liqueur, peach schnapps, apricot liqueur, apricot brandy, peach brandy, creme peche"],
	["melon_liqueur", "melon liqueur, midori"],
	["ginger_liqueur", "ginger liqueur, domaine canton, ginger brandy"],
	# wine and vermouth
	["vermouth", "vermouth, sweet vermouth, red vermouth, rosso vermouth, italian vermouth, punt mes, carpano antica, antica formula, cocchi torino, vermouth torino, dubonnet"],
	["vermouth_dry", "dry vermouth, white vermouth, bianco vermouth, blanc vermouth, french vermouth, extra dry vermouth, noilly prat, lillet, lillet blanc, cocchi americano"],
	["sherry", "sherry, cream sherry, dry sherry, fino, fino sherry, amontillado, amontillado sherry, oloroso, oloroso sherry, manzanilla, pedro ximenez, pedro ximenez sherry, madeira, marsala"],
	["port", "port, ruby port, tawny port, port wine, tawny"],
	["champagne", "champagne, prosecco, cava, sparkling wine, brut, cremant, sparkling rose, dry champagne"],
	["wine_red", "red wine, merlot, malbec, cabernet, pinot noir"],
	["wine_white", "white wine, riesling, sauvignon blanc, chardonnay, dry white wine"],
	["beer", "beer, lager, pilsner, ale, stout, ipa"],
	# bitters
	["bitters_orange", "orange bitters"],
	["bitters", "bitters, angostura, angostura bitters, peychaud, peychaud bitters, aromatic bitters, chocolate bitters, mole bitters, tiki bitters, lime bitters, lemon bitters, grapefruit bitters, peach bitters, cherry bitters, celery bitters, cranberry bitters, ginger bitters, coffee bitters"],
	# syrups and sweet things
	["syrup_orgeat", "orgeat, almond syrup, orgeat syrup, macadamia orgeat, macadamia nut syrup"],
	["syrup_grenadine", "grenadine, pomegranate syrup, pomegranate grenadine, grenadine syrup"],
	["syrup_demerara", "demerara syrup, demerara simple syrup, rich demerara syrup, brown sugar syrup, cane syrup, sugar cane syrup, turbinado syrup, rich brown sugar syrup, muscovado syrup"],
	["syrup_simple", "simple syrup, sugar syrup, rich simple syrup, gomme syrup, gum syrup, simple, gomme, bar syrup, white sugar syrup, rich syrup, rich sugar syrup"],
	["syrup_cinnamon", "cinnamon syrup, cinnamon simple syrup, cinnamon bark syrup"],
	["syrup_vanilla", "vanilla syrup, vanilla simple syrup, vanilla sugar syrup"],
	["syrup_ginger", "ginger syrup, ginger simple syrup"],
	["syrup_passion", "passion fruit syrup, passionfruit syrup, fassionola, passion fruit simple syrup, passionfruit simple syrup, fassionola syrup"],
	["syrup_raspberry", "raspberry syrup, strawberry syrup, raspberry simple syrup, strawberry simple syrup, berry syrup"],
	["syrup_maple", "maple syrup, maple"],
	["honey", "honey, honey syrup, honey mix, honey simple syrup, honey ginger syrup, honey cordial"],
	["sugar", "sugar, sugar cube, brown sugar, demerara sugar, caster sugar, superfine sugar, powdered sugar, cane sugar, white sugar, cube sugar"],
	# fizzy and soft
	["ginger_beer", "ginger beer, ginger ale, spicy ginger beer"],
	["tonic", "tonic, tonic water"],
	["soda", "soda, soda water, club soda, seltzer, sparkling water, carbonated water, mineral water, sparkling mineral water, grapefruit soda, orange soda"],
	["cola", "cola, coke, coca cola, pepsi"],
	["lemonade", "lemonade, lemon soda, lemon lime soda, sprite, 7up, 7 up, bitter lemon, limonata"],
	["water", "water"],
	# juice of its own
	["lime_cordial", "lime cordial, rose lime, rose lime juice, rose lime cordial, sweetened lime juice"],
	["juice_cranberry", "cranberry juice, cranberry cocktail, cranberry juice cocktail"],
	["jug_tomato", "tomato juice, tomato, clamato, bloody mary mix"],
	["jug_apple", "apple juice, apple cider, cider, pressed apple juice, cloudy apple juice"],
	["grapefruit", "grapefruit, grapefruit juice, white grapefruit juice, pink grapefruit juice, don mix, pink grapefruit, white grapefruit"],
	["passion_fruit", "passion fruit, passionfruit, lilikoi, maracuja, passion fruit puree, passion fruit juice, passionfruit juice, passionfruit puree"],
	["pineapple", "pineapple, pineapple juice, pineapple wedge, pineapple puree"],
	["coconut", "coconut, coconut cream, cream coconut, coco lopez, coconut milk, coconut water, coconut puree, coconut syrup"],
	["lime", "lime, lime juice, lime zest, lime peel, spent lime shell"],
	["lemon", "lemon, lemon juice, sour mix, lemon peel, lemon zest, yuzu, sweet sour mix"],
	["orange", "orange, orange juice, blood orange, blood orange juice, orange peel, orange zest, tangerine, mandarin, clementine, satsuma"],
	["banana", "banana, banana puree"],
	["strawberry", "strawberry, strawberry puree"],
	["raspberry", "raspberry, raspberry puree"],
	["blackberry", "blackberry, blackberry puree"],
	["cranberry", "cranberry"],
	["apple", "apple, green apple"],
	["peach", "peach, peach puree, white peach puree, peach nectar"],
	["mango", "mango, mango puree, mango juice, mango nectar"],
	["watermelon", "watermelon, watermelon juice"],
	["cherry", "cherry, maraschino cherry, luxardo cherry, luxardo maraschino cherry, brandied cherry, cocktail cherry, amarena cherry, bourbon cherry, rum cherry"],
	["cucumber", "cucumber, cucumber juice, cucumber water"],
	["olive", "olive, olive brine, olive juice"],
	# leaves, spices, kitchen things
	["mint", "mint, spearmint, mint leaf, mint sprig"],
	["basil", "basil, thai basil, sage, shiso"],
	["rosemary", "rosemary, thyme, rosemary sprig"],
	["ginger", "ginger, ginger juice, ginger root, fresh ginger juice"],
	["cinnamon", "cinnamon, cinnamon stick, cinnamon bark"],
	["nutmeg", "nutmeg, grated nutmeg"],
	["vanilla", "vanilla, vanilla extract, vanilla bean, vanilla pod"],
	["star_anise", "star anise, anise star"],
	["chili", "chili, chile, chilli, jalapeno, habanero, serrano"],
	["salt", "salt, saline, saline solution, salt solution, salt water"],
	["egg", "egg, egg white, egg yolk, white egg"],
	["coffee", "coffee, espresso, cold brew, cold brew coffee, coffee bean"],
	["cream", "cream, heavy cream, whipped cream, double cream, single cream, half half"],
	["milk", "milk, oat milk, almond milk, whole milk, condensed milk"],
	["ice_crushed", "crushed ice, pebble ice, shaved ice, cracked ice"],
	["ice_cubes", "ice, ice cube"],
	["orchid", "orchid, edible orchid, edible flower"],
	# drinks we have no picture of: a plain bottle, or a plain jug of juice, never somebody else's
	["plain", "cream liqueur, irish cream, baileys, rum cream, rum cream liqueur, orange flower water, orange blossom water, rose water, rosewater, creme menthe, white creme menthe, creme violette, violette, kirsch, kirschwasser, aquavit, akvavit, batavia arrack, arrack, frangelico, hazelnut liqueur, pimm, drambuie, creme yvette, limoncello, lemon liqueur, pineapple liqueur, passion fruit liqueur, coffee syrup, hibiscus syrup, agave syrup, agave nectar, agave, molasses, soju, sake, shochu, baijiu, kombucha, honey liqueur, vanilla liqueur, cinnamon liqueur, mint liqueur, mint syrup, basil syrup, mint tea syrup, tea syrup, chili liqueur, apple schnapps, grappa, eau vie, ~liqueur, ~creme, ~syrup, ~cordial, ~schnapps, ~spirit, ~brandy, ~shrub, ~wine, ~liquor"],
	["jug_other", "~juice, ~nectar, ~puree, guava, guava juice, guava nectar, papaya juice, lychee juice"],
]

## Words that say it is food or a mixture nobody bottled: "gin-soaked raisins", "rum cake", "olive oil". Better no picture than a wrong one.
const NOT_THIS := ["crumb", "raisin", "cake", "cookie", "cracker", "nog", "eggnog", "oil", "butter", "vinegar", "sauce", "jam", "marmalade", "jelly", "tea", "candy",
	"chip", "ham", "bacon", "pepper", "powder", "dust", "paper", "umbrella", "straw"]
## Words that carry nothing: left out before counting.
const FILLER := ["of", "the", "a", "an", "de", "di", "du", "la", "le", "and", "fresh", "freshly", "squeezed", "organic", "good", "quality", "your", "favorite", "favourite", "s"]
const KEEP_S := ["bitters", "cassis", "schnapps", "pastis", "citrus", "molasses", "hibiscus", "anis", "punt", "mes", "myers"]
const ACCENTS := {"à": "a", "á": "a", "â": "a", "ä": "a", "ã": "a", "å": "a", "ç": "c", "è": "e", "é": "e", "ê": "e", "ë": "e", "ì": "i", "í": "i", "î": "i", "ï": "i",
	"ñ": "n", "ò": "o", "ó": "o", "ô": "o", "ö": "o", "õ": "o", "ù": "u", "ú": "u", "û": "u", "ü": "u", "ā": "a", "ē": "e", "ī": "i", "ō": "o", "ū": "u"}
const SAME := {"rhum": "rum", "ron": "rum", "whiskies": "whisky", "curacoa": "curacao", "curaco": "curacao", "chilies": "chili", "creme": "creme", "anejo": "anejo", "yr": "year", "chillies": "chili", "leaves": "leaf",
	"grenadin": "grenadine", "angosturas": "angostura", "daiquiri": "daiquiri", "pinapple": "pineapple", "amaretti": "amaretto"}

static var _phrases: Array = []  # of [picture, words, last resort, place in the list]
static var _known := {}  # text -> picture


## The picture's name (in IngredientCells), or "" when nothing fits.
static func find(text: String) -> String:
	if not _known.has(text):
		if _known.size() > 600:  # the editor asks for every letter typed
			_known.clear()
		_known[text] = _look(text)
	return _known[text]


static func _look(text: String) -> String:
	# first what stands outside brackets; "rye or bourbon" is its first half; then the brackets ("Don's mix (grapefruit, ...)")
	var plain := ""
	var aside := ""
	var deep := 0
	for c in text:
		if c in "([":
			deep += 1
			aside += " , "
		elif c in ")]":
			deep = maxi(0, deep - 1)
		elif deep > 0:
			aside += c
		else:
			plain += c
	var weak := NOTHING  # a last resort is kept back while anything better may still turn up
	for part: String in [plain, aside]:
		for half: String in part.to_lower().replace(" or ", "|").replace("/", "|").split("|", false):
			var got := _best(words(half))
			if got[0] != NOTHING and not got[1]:
				return got[0]
			if weak == NOTHING:
				weak = got[0]
	return weak


## The words that matter, in lower case, without accents, plurals or filler.
static func words(text: String) -> PackedStringArray:
	var t := text.to_lower().replace("’", "'").replace("'s", "")
	var tidy := ""
	for c in t:
		c = ACCENTS.get(c, c)
		tidy += c if (c >= "a" and c <= "z") or (c >= "0" and c <= "9") else ("" if c == "'" else " ")
	var out := PackedStringArray()
	for w in tidy.split(" ", false):
		if w in FILLER:
			continue
		w = SAME.get(w, w)
		if not w in KEEP_S and w.length() > 3:
			if w.ends_with("ies"):
				w = w.left(-3) + "y"
			elif w.ends_with("oes") or w.ends_with("ches") or w.ends_with("shes") or w.ends_with("sses"):
				w = w.left(-2)
			elif w.ends_with("s") and not (w.ends_with("ss") or w.ends_with("us") or w.ends_with("is")):
				w = w.left(-1)
		out.append(w)
	return out


## [picture, whether it was only a last resort]
static func _best(said: PackedStringArray) -> Array:
	if _phrases.is_empty():
		_prepare()
	var refuse := false
	for w in said:
		if w in NOT_THIS:
			refuse = true
	var best := NOTHING
	var best_score := -1.0
	var best_weak := false
	for p in _phrases:
		var need: PackedStringArray = p[1]
		if refuse and need.size() < said.size():  # only an exact match gets past those words
			continue
		var last := 0
		for w in need:
			var at := said.rfind(w)
			if at < 0:
				last = -1
				break
			last = maxi(last, at)
		if last < 0:
			continue
		var ends := last == said.size() - 1  # "habanero liqueur" is some liqueur, not a chili
		var score: float = (0.5 if p[2] and not ends else float(need.size())) + 0.01 * last
		if score > best_score + 0.0001:
			best = p[0]
			best_score = score
			best_weak = p[2]
	return [best, best_weak]


static func _prepare() -> void:
	for rule in RULES:
		for phrase: String in (rule[1] as String).split(",", false):
			phrase = phrase.strip_edges()
			var need := words(phrase.trim_prefix("~"))
			_phrases.append([rule[0], need, phrase.begins_with("~")])
			if (rule[0] as String).begins_with("rum_") and need.size() == 1 and need[0] != "rum":  # "Pusser's" and "Pusser's rum"
				need = need.duplicate()
				need.append("rum")
				_phrases.append([rule[0], need, false])
