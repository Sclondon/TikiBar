class_name AccountLink
extends Node
## Fetches the bar's drinks and, for somebody who may change them, sends the changes, through the page the game is shown in
## (the site's /tiki-bar, also what the arcade cart opens; its side is src/pages/TikiBar/bar.ts). Window messages:
##   game -> page   {type: "TIKIBAR_HELLO", version: 2}: what is on the bar, and may whoever is here change it? Asked at
##                  start, when the page comes back to the front or online, and again after a while when it failed
##   page -> game   {type: "TIKIBAR_BAR", canEdit: false, drinks: <the drinks, or null if nobody has put any on it>}
##                  or, to an admin of the site: canEdit: true, who: <account id>, bar: {drinks, deleted}, or null;
##                  with joined: true after a JOIN, saved: true after a CHANGE; or failed: true and nothing else to go by
##   game -> page   {type: "TIKIBAR_JOIN", who, list}: the drinks an admin has here from when everybody had a list of their
##                  own; once
##                  {type: "TIKIBAR_CHANGE", who, list}: the whole list, after every change
## Nothing is sent until the bar has been fetched and taken in, and the site joins what it is sent to what it has, drink by
## drink, so nothing is written over. It takes changes from admins only, whatever is said here.
## (Version 1 of the game asked with no version and is answered as it always was: a list of your own on your account.)
## Only the page the game is in is listened to, and only when it is the site or this machine.

const PAGES := "^https://([a-z0-9-]+\\\\.)*(waysidestation\\\\.com|scareathon\\\\.rip)$|^http://(localhost|127\\\\.0\\\\.0\\\\.1)(:\\\\d+)?$"
const TRY_AGAIN := 20.0  # seconds

var book: DrinkBook
var hosted := false  # inside another page
var answered := false  # the page has said something, if only that it could not find out
var linked := false  # the bar has been taken in: changes go up
var posted: Array[Dictionary] = []  # what was said, where there is no browser to carry it (the tests)

var _callback: JavaScriptObject
var _again := 0.0
var _joining := {}  # the old list that has been sent to join


func _ready() -> void:
	book.kept.connect(send)
	if not OS.has_feature("web"):
		return
	if not JavaScriptBridge.eval("window.parent !== window", true):  # opened by itself: there is no page to ask
		answered = true
		book.visit(DrinkBook.seeds())
		return
	hosted = true
	_callback = JavaScriptBridge.create_callback(_on_message)
	JavaScriptBridge.get_interface("window").tikiBarPage = _callback
	JavaScriptBridge.eval("""(function () {
		var pages = new RegExp('%s');
		var hello = function () { window.parent.postMessage({ type: 'TIKIBAR_HELLO', version: 2 }, '*'); };
		window.tikiBarSay = function (message) { if (window.tikiBarOrigin) window.parent.postMessage(message, window.tikiBarOrigin); };
		window.addEventListener('message', function (e) {
			if (e.source !== window.parent || !pages.test(e.origin) || !e.data || e.data.type !== 'TIKIBAR_BAR') return;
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
		posted.append({"type": "TIKIBAR_HELLO", "version": 2})


func send() -> void:
	if hosted and linked:
		_say({"type": "TIKIBAR_CHANGE", "who": book.who, "list": book.to_send()})


func _say(message: Dictionary) -> void:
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
	if said.get("type") != "TIKIBAR_BAR":
		return
	answered = true
	_again = 0.0
	var who := str(said.get("who", ""))
	if said.get("failed", false) == true:
		_again = TRY_AGAIN
		if book.can_edit and who == book.who:  # they were changing it a moment ago: their copy goes on, and is sent later
			linked = false
			return
		linked = false
		book.visit(null)
		return
	if said.get("canEdit") != true or who == "":
		linked = false
		var list: Variant = said.get("drinks")
		book.visit(DrinkBook.seeds() if list == null else list)
		return
	book.edit_as(who)
	var answer := book.take_bar(said.get("bar"))
	if answer == "bad":
		linked = false
		_again = TRY_AGAIN
		return
	linked = true
	if said.get("saved", false) == true:  # (anything it still lacks has been changed since, and is on its way)
		return
	if said.get("joined", false) == true and not _joining.is_empty():
		book.old_list_joined(_joining)
	elif said.get("joined", false) != true:
		_joining = book.old_list()
		if not _joining.is_empty():
			_say({"type": "TIKIBAR_JOIN", "who": who, "list": _joining})
	if answer == "send":
		send()
