class_name IngredientCells
extends RefCounted
## Which cell of textures/ingredients.png is which. Written by tools/render_ingredients.py: do not edit.

const ACROSS := 10
const CELL := 128
const NAMES: PackedStringArray = [
	"rum_white", "rum_gold", "rum_dark", "rum_overproof", "rum_spiced", "rum_coconut", "cachaca", "gin",
	"vodka", "tequila_blanco", "tequila_reposado", "mezcal", "bourbon", "rye", "scotch", "cognac",
	"pisco", "curacao_orange", "curacao_blue", "maraschino", "falernum", "red_bitter", "absinthe", "coffee_liqueur",
	"amaretto", "vermouth", "bitters", "bitters_orange", "rum_aged", "vermouth_dry", "herbal", "allspice",
	"syrup_simple", "syrup_demerara", "syrup_grenadine", "syrup_orgeat", "juice_cranberry", "plain", "aperitivo", "amaro",
	"elderflower", "banana_liqueur", "cacao", "cassis", "peach_liqueur", "melon_liqueur", "berry_liqueur", "ginger_liqueur",
	"sherry", "port", "wine_red", "wine_white", "champagne", "beer", "soda", "tonic",
	"ginger_beer", "cola", "lemonade", "syrup_cinnamon", "syrup_vanilla", "syrup_passion", "syrup_raspberry", "syrup_ginger",
	"syrup_maple", "lime_cordial", "jug_tomato", "jug_apple", "jug_other", "milk", "water", "honey",
	"lime", "lemon", "orange", "grapefruit", "pineapple", "passion_fruit", "coconut", "banana",
	"cherry", "mint", "cucumber", "ginger", "cinnamon", "nutmeg", "vanilla", "egg",
	"sugar", "coffee", "olive", "cream", "ice_cubes", "ice_crushed", "strawberry", "raspberry",
	"blackberry", "cranberry", "apple", "peach", "mango", "watermelon", "basil", "rosemary",
	"chili", "salt", "star_anise", "orchid",
]
