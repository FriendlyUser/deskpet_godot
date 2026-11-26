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


## The app's version, from Project Settings > Application > Config > Version.
static func version() -> String:
	return str(ProjectSettings.get_setting("application/config/version", ""))


## One line for the command line's --help.
static func line() -> String:
	return "Made by %s. More information: %s" % [AUTHOR, EMAIL]
