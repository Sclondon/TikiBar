extends SceneTree
## Does every ingredient, however it is written, get the right picture? No window, touches no saved list.
##   godot --headless --path . --audio-driver Dummy -s res://tests/ingredients.gd
## A line is: picture: names. "-" means no picture may be shown.

const WANT := {
	"rum_white": "White rum; light rum; Silver Rum; White Puerto Rican rum; 2 oz white rum; rhum agricole blanc; Rhum agricole; Aged white rum; Rum, white; BACARDI",
	"rum_gold": "rum; Gold Puerto Rican rum; Golden rum; amber rum; Ron; Trinidad rum; honey rum",
	"rum_dark": "Dark rum; Navy rum; Blackstrap rum; Dark Jamaican rum; black strap rum; Pusser's Rum; Goslings Black Seal; Black rum; rum, dark",
	"rum_aged": "Aged Jamaican rum; Demerara rum; aged rum; Añejo rum; Jamaican rum; 12 year rum; Smith & Cross; Appleton Estate; El Dorado 8 year; aged rums; Jamaican Rum (Appleton 12)",
	"rum_overproof": "151 Demerara rum; Overproof rum; Wray & Nephew; white overproof rum; 151; Hamilton 151 rum",
	"rum_spiced": "Spiced rum; Sailor Jerry; spiced dark rum", "rum_coconut": "Coconut rum; Malibu; coconut-flavored rum",
	"cachaca": "Cachaça; cachaca; Aged cachaça",
	"gin": "Gin; London dry gin; Old Tom gin; Plymouth gin; Hendrick's; navy strength gin; cucumber gin",
	"berry_liqueur": "Sloe gin; Cherry Heering; Chambord; raspberry liqueur; Crème de mûre; crème de framboise; cherry liqueur",
	"vodka": "Vodka; vanilla vodka; citrus vodka; Tito's; Vodka or gin",
	"tequila_blanco": "Tequila; blanco tequila; Silver tequila; tequila blanco", "tequila_reposado": "Reposado tequila; Tequila añejo; tequila reposado",
	"mezcal": "Mezcal; mezcal joven", "pisco": "Pisco",
	"bourbon": "Bourbon; bourbon whiskey; whiskey; whisky; honey whiskey; Bourbon or rye", "rye": "Rye; rye whiskey; Rye or bourbon; bonded rye", "scotch": "Scotch; Islay scotch; blended Scotch whisky; Irish whiskey; Laphroaig 10; Japanese whisky",
	"cognac": "Cognac; brandy; Apple brandy; calvados; VSOP cognac; Pierre Ferrand cognac",
	"curacao_blue": "Blue curaçao; blue curacao", "curacao_orange": "Orange curaçao; Dry curaçao; curacao; Triple sec; Cointreau; Grand Marnier; ORANGE CURACAO; orange liqueur",
	"maraschino": "Maraschino liqueur; Luxardo; maraschino; Luxardo Maraschino", "falernum": "Falernum; Velvet Falernum; John D. Taylor's Velvet Falernum",
	"allspice": "Allspice dram; allspice dram (St. Elizabeth); Pimento dram", "red_bitter": "Campari; red bitter; campari bitter",
	"aperitivo": "Aperol; aperitivo", "amaro": "Amaro; Cynar; Fernet-Branca; Averna", "herbal": "Green Chartreuse; Yellow Chartreuse; Bénédictine; chartreuse; Galliano",
	"absinthe": "Pernod; Absinthe; absinthe rinse; 6 drops Pernod; pastis; Herbsaint", "elderflower": "St-Germain; elderflower liqueur; Elderflower cordial",
	"coffee_liqueur": "Coffee liqueur; Kahlúa; Mr Black; Tia Maria", "amaretto": "Amaretto; Disaronno", "banana_liqueur": "Banana liqueur; Crème de banane",
	"cacao": "Crème de cacao; white creme de cacao; chocolate liqueur", "cassis": "Crème de cassis; cassis", "peach_liqueur": "Peach schnapps; peach liqueur; Apricot brandy; apricot liqueur",
	"melon_liqueur": "Midori; melon liqueur", "ginger_liqueur": "Ginger liqueur; Domaine de Canton",
	"vermouth": "Sweet vermouth; vermouth; Vermouth Rosso; Punt e Mes; Carpano Antica; vermouth, sweet", "vermouth_dry": "Dry vermouth; Lillet Blanc; blanc vermouth; dry French vermouth; Cocchi Americano",
	"sherry": "Fino sherry; Sherry; cream sherry; Amontillado; Pedro Ximénez sherry; oloroso", "port": "Ruby port; port; Tawny Port",
	"champagne": "Champagne; Prosecco; sparkling wine; cava; dry champagne", "wine_red": "Red wine; dry red wine", "wine_white": "Dry white wine; white wine", "beer": "Beer; lager; Mexican lager; pale ale",
	"bitters_orange": "Orange bitters; orange bitters (Regans')", "bitters": "Angostura bitters; bitters; Peychaud's bitters; Aromatic bitters; chocolate bitters; 2 dashes Angostura; grapefruit bitters; mole bitters; lime bitters",
	"syrup_orgeat": "Orgeat; orgeat syrup; almond syrup", "syrup_grenadine": "Grenadine; real grenadine; pomegranate syrup",
	"syrup_demerara": "Demerara syrup; rich Demerara syrup (2:1); Cane syrup; brown sugar syrup; demerara simple syrup", "syrup_simple": "Simple syrup; Rich simple syrup; sugar syrup; simple syrup (1:1); gum syrup; Rich syrup",
	"syrup_cinnamon": "Cinnamon syrup; cinnamon simple syrup", "syrup_vanilla": "Vanilla syrup", "syrup_ginger": "Ginger syrup", "syrup_passion": "Passion fruit syrup; passionfruit syrup; Fassionola",
	"syrup_raspberry": "Raspberry syrup", "syrup_maple": "Maple syrup", "honey": "Honey mix (1:1); Honey; honey syrup; honey-ginger syrup", "sugar": "Sugar cube; sugar cubes; sugar; superfine sugar; Demerara sugar",
	"ginger_beer": "Ginger beer; ginger ale; Spicy ginger beer; fever-tree ginger beer", "tonic": "Tonic water; tonic", "soda": "Soda water; club soda; seltzer; sparkling water; soda; Grapefruit soda; lime seltzer", "cola": "Cola; Coca-Cola; Mexican Coke",
	"lemonade": "Lemonade; bitter lemon; Sprite", "water": "Water; warm water", "lime_cordial": "Lime cordial; Rose's lime cordial; Rose's Lime Juice",
	"juice_cranberry": "Cranberry juice; white cranberry juice", "jug_tomato": "Tomato juice", "jug_apple": "Apple juice; apple cider; cloudy apple juice",
	"grapefruit": "White grapefruit juice; grapefruit juice; Pink grapefruit; Don's mix (grapefruit, cinnamon syrup); Don’s Mix #1", "passion_fruit": "Passion fruit; passionfruit puree; Passion-fruit juice; lilikoi",
	"pineapple": "Pineapple juice; fresh pineapple juice; pineapple wedges; pineapple", "coconut": "Cream of coconut; Coconut cream; Coco López; coconut milk; coconut water; Coconut",
	"lime": "Lime juice; fresh lime juice; freshly squeezed lime juice; limes; lime wedge; Lime (juiced); juice of 1 lime; lime or lemon juice", "lemon": "Lemon juice; lemon; lemon twist; sour mix",
	"orange": "Orange juice; orange; oranges; blood orange juice; orange peel; fresh orange juice", "banana": "Banana; ripe banana; bananas", "strawberry": "Strawberries; strawberry; 3 strawberries",
	"raspberry": "Raspberries", "blackberry": "Blackberries; muddled blackberries", "cranberry": "Cranberries", "apple": "Green apple; apples", "peach": "Peach puree; peaches; peach", "mango": "Mango puree; mangoes; mango nectar", "watermelon": "Watermelon juice",
	"cherry": "Maraschino cherry; cherries; Luxardo cherries; brandied cherries; cocktail cherry", "cucumber": "Cucumber slices; cucumber", "olive": "Olives; olive brine; green olive",
	"mint": "Mint leaves; fresh mint; mint sprig; 8 mint leaves", "basil": "Basil leaves", "rosemary": "Rosemary sprig", "ginger": "Fresh ginger; ginger juice; ginger root; muddled ginger", "cinnamon": "Cinnamon stick; ground cinnamon",
	"nutmeg": "Freshly grated nutmeg; nutmeg", "vanilla": "Vanilla extract; vanilla bean", "star_anise": "Star anise", "chili": "Jalapeño slices; chillies", "salt": "Salt; saline solution; Kosher salt",
	"egg": "Egg white; egg whites; egg; whole egg; Egg yolk; eggs", "coffee": "Espresso; cold brew coffee; coffee beans; hot coffee", "cream": "Heavy cream; cream; half and half; double cream", "milk": "Milk; oat milk",
	"ice_crushed": "Crushed ice; pebble ice", "ice_cubes": "Ice; ice cubes", "orchid": "Edible orchid",
	"plain": "Irish cream; Orange flower water; orange blossom water; rose water; Hibiscus syrup; agave nectar; Crème de violette; Drambuie; kirsch; Limoncello; pear liqueur; crème de menthe; mystery liqueur; falling-star spirit; agave syrup; lemongrass syrup; Hibiscus-habanero liqueur; mango liqueur; lime syrup; strawberry shrub",
	"jug_other": "Guava nectar; papaya juice; beet juice; fruit juice; cherry juice; kiwi juice",
	"-": "eggnog; bread crumbs; graham cracker crumbs; gin-soaked raisins; rum cake; olive oil; Virgin forest; original recipe; imported stuff; rumour; engine; aspirin; love; ; ???; 12; peppermint candy; butter; green tea; hot sauce; matcha powder; sportsmanship; begin",
}


func _initialize() -> void:
	var bad := 0
	var n := 0
	for want in WANT:
		if want != "-" and not IngredientIcon.has(want):
			print("NO PICTURE CALLED ", want)
			bad += 1
		for name: String in (WANT[want] as String).split(";"):
			var got := IngredientMatch.find(name.strip_edges())
			n += 1
			if got != ("" if want == "-" else want):
				bad += 1
				print("WRONG  '%s' gives '%s', wanted '%s'" % [name.strip_edges(), got, want])
	for rule in IngredientMatch.RULES:
		if not IngredientIcon.has(rule[0]):
			print("RULE FOR A PICTURE THAT IS NOT THERE: ", rule[0])
			bad += 1
	var seeds := {}
	for d in DrinkBook.seeds():
		for ing in d["ingredients"]:
			seeds[ing["item"]] = IngredientMatch.find(ing["item"])
	for s in seeds:
		print("STARTER  %-44s %s" % [s, seeds[s]])
		if seeds[s] in ["", "plain"]:
			bad += 1
	var t := Time.get_ticks_usec()
	for i in 200:
		IngredientMatch._look("fresh lime juice number %d" % i)
	print("TIME one new name takes %.2f ms" % [(Time.get_ticks_usec() - t) / 200000.0])
	print("INGREDIENTS %d names, %d wrong" % [n, bad])
	quit(1 if bad else 0)
