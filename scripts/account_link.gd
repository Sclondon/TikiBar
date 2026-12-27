class_name AccountLink
extends Node
## Keeps the DrinkBook on the player's account through the page the game is shown in (the site's /tiki-bar, also what the
## arcade cart opens). Window messages:
##   game -> page   {type: "TIKIBAR_HELLO"}: whose list is it? Asked at start, when the page comes back to the front or
##                  online, and again after a while when the list could not be fetched
##   page -> game   {type: "TIKIBAR_ACCOUNT", who: <account id, or "">, save: <their list, or null>, failed: <bool>}
##   game -> page   {type: "TIKIBAR_SAVE", who: <account id>, save: <the whole list>}: after every change
## Nothing is sent until the account's own list has been fetched and taken in, so a list that could not be fetched is
## never written over. Only the page the game is in is listened to, and only when it is the site or this machine.

const PAGES := "^https://([a-z0-9-]+\\\\.)*(waysidestation\\\\.com|scareathon\\\\.rip)$|^http://(localhost|127\\\\.0\\\\.0\\\\.1)(:\\\\d+)?$"
const TRY_AGAIN := 20.0  # seconds

var book: DrinkBook
var hosted := false  # inside another page
var linked := false  # the account's list has been taken in: changes go up
var posted: Array[Dictionary] = []  # what was said, where there is no browser to carry it (the tests)

var _callback: JavaScriptObject
var _again := 0.0


func _ready() -> void:
	book.kept.connect(send)
	if not OS.has_feature("web") or not JavaScriptBridge.eval("window.parent !== window", true):
		return
	hosted = true
	_callback = JavaScriptBridge.create_callback(_on_message)
	JavaScriptBridge.get_interface("window").tikiBarPage = _callback
	JavaScriptBridge.eval("""(function () {
		var pages = new RegExp('%s');
		var hello = function () { window.parent.postMessage({ type: 'TIKIBAR_HELLO' }, '*'); };
		window.tikiBarSay = function (message) { if (window.tikiBarOrigin) window.parent.postMessage(message, window.tikiBarOrigin); };
		window.addEventListener('message', function (e) {
			if (e.source !== window.parent || !pages.test(e.origin) || !e.data || e.data.type !== 'TIKIBAR_ACCOUNT') return;
			window.tikiBarOrigin = e.origin;
			window.tikiBarPage(JSON.stringify(e.data));
		});
		document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible') hello(); });
		window.addEventListener('online', hello);
		window.tikiBarHello = hello;
	})();""" % PAGES, true)
	hello()


func _process(delta: float) -> void:
	if _again > 0.0:
		_again -= delta
		if _again <= 0.0:
			hello()


func hello() -> void:
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.tikiBarHello()", true)
	else:
		posted.append({"type": "TIKIBAR_HELLO"})


func send() -> void:
	if not (hosted and linked):
		return
	var message := {"type": "TIKIBAR_SAVE", "who": book.who, "save": book.to_save()}
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.tikiBarSay(%s)" % JSON.stringify(message), true)
	else:
		posted.append(message.duplicate(true))


func _on_message(args: Array) -> void:
	if args.is_empty():
		return
	var said: Variant = JSON.parse_string(str(args[0]))
	if said is Dictionary:
		receive(said)


## Takes in what the page has said (the tests say it too).
func receive(said: Dictionary) -> void:
	if said.get("type") != "TIKIBAR_ACCOUNT":
		return
	_again = 0.0
	linked = false
	var who := str(said.get("who", ""))
	if who == "":  # signed out: this device's copy goes on
		return
	book.switch_to(who)
	var answer: String = "bad" if said.get("failed", false) else book.take_account(said.get("save"))
	if answer == "bad":
		_again = TRY_AGAIN
		return
	linked = true
	if answer == "send":
		send()
