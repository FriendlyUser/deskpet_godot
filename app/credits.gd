class_name Credits
## Who made Buddy Studio Desktop, and how to reach them. Shown on the "About and
## credits" page of the in-app help (Buddy Studio > Help, or right-click a mate > Help and
## about...), in the README, and by [code]--help[/code] on the command line.
##
## The About page is built from here in code, so it is always there, even in a build whose
## config/help/ pages have all been rewritten.

## The toolkit's author.
const AUTHOR := "David Li"
## Where to write for more information, questions, or custom buddies.
const EMAIL := "davidli012345@gmail.com"
## The Android app's privacy policy, on friendlyuser.github.io (built from the astro-tech-blog
## repository, public/privacy/pocket-buddies.html), so the address keeps working even if this
## repository is made private. privacy.html at the top of this repository is the same text.
## Google Play wants it linked in the app as well as on the store listing.
const PRIVACY_URL := "https://friendlyuser.github.io/privacy/pocket-buddies.html"

## For the tests only, which set it and put it back: true or false makes
## [method has_privacy_policy] answer that on any system. Null (as the app always leaves it)
## asks the system.
static var privacy_policy_for_tests: Variant = null


## The app's version, from Project Settings > Application > Config > Version.
static func version() -> String:
	return str(ProjectSettings.get_setting("application/config/version", ""))


## True where the policy at [constant PRIVACY_URL] is about this build, so the About page links
## it: the Android app. It asks for one permission, to show a reminder as a notification
## ([PhoneNotifications]), and not for the internet, and that page says so. The other builds can
## reach Steam, web calendars and, with a key, an AI service, which the page does not cover, so
## they do not link it.
static func has_privacy_policy() -> bool:
	if privacy_policy_for_tests != null:
		return privacy_policy_for_tests
	return OS.has_feature("android")


## One line for the command line's --help.
static func line() -> String:
	return "Made by %s. More information: %s" % [AUTHOR, EMAIL]
