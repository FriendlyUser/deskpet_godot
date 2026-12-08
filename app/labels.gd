class_name Labels
## Every piece of text the app shows, in one place, so all of it can be renamed or translated
## without touching code.
##
## [b]How it works.[/b] Each label has a key (such as [code]"menu.quit"[/code]) and a default
## text in [constant DEFAULTS] below. When the app starts, [BuddyConfig] reads two optional files
## and lays them over the defaults, later ones winning:
## [br]1. [code]res://config/labels.json[/code]: ships inside every build (for game makers).
## [br]2. [code]user://labels.json[/code]: this computer only (written by Buddy Studio's Labels tab).
## [br]Both are plain JSON objects of [code]"key": "text"[/code] pairs. Keys that are missing simply
## keep their default, so a file only needs the labels you want to change.
##
## [b]Placeholders.[/b] Some labels contain words in braces, such as [code]{name}[/code] or
## [code]{bpm}[/code]. The app fills those in. Keep them in your own text if you want the value
## shown; leave them out if you do not.
##
## [b]Dance moves.[/b] Each built-in move can be renamed with the key [code]"move.<id>"[/code],
## for example [code]"move.moonwalk": "Space Glide"[/code]. A character's own dances are named in
## its [code]character.json[/code] instead (see docs/MAKING_CHARACTERS.md).
##
## [b]Languages.[/b] English is in [constant DEFAULTS]. Every other language is a file in
## [constant TRANSLATIONS] named after its code ([code]zh_CN.json[/code], [code]zh_TW.json[/code],
## [code]ja.json[/code], [code]ko.json[/code], [code]de.json[/code], [code]es.json[/code],
## [code]fr.json[/code]):
## the same [code]"key": "text"[/code] pairs, plus [code]"language.name"[/code], the language's
## name in itself, for the Settings page. [method use_language] picks one; a key the file does not
## have stays in English. A label that is renamed in the files above still wins over the
## translation, unless its text is just the English default (the project's labels.json lists
## every label, mostly unchanged), so a renamed label is not lost when the language changes.
## A new language needs no code: add its file ([method languages] finds it).
##
## [b]Using it in code.[/b]
## [codeblock]
## button.text = Labels.text("studio.save")
## label.text = Labels.text("menu.tempo_bpm", {"bpm": 120})
## [/codeblock]
## Add a new key to [constant DEFAULTS] whenever you add text to the UI; the automatic tests
## check that every key used in a script is listed here.

## The text of every label, before anything renames it. Grouped by where it appears.
const DEFAULTS := {
	# ---- The app ---------------------------------------------------------------------------
	"app.name": "Buddy Studio Desktop",
	"app.embedded_help": "Buddy Studio Desktop lives on your desktop, not inside the Godot editor.\n\nTo let it out:\n1. Stop the project (F8).\n2. Click \"Game\" at the top of the editor.\n3. Open the menu at the right-hand end of the bar (three dots).\n4. Untick \"Embed Game on Next Play\".\n5. Press F5 again. The mate drops in at the bottom of your screen.",
	"app.report_title": "{app} characters",
	"app.import_title": "Add a buddy",
	"app.import_done": "Added: {names}",
	"app.import_failed": "Could not add it:\n{reason}",
	"app.studio_title": "Buddy Studio",
	"app.settings_title": "{app} - Settings",
	"app.help_title": "{app} - Help",
	"app.achievement_unlocked": "Achievement unlocked",
	"app.close": "Close",
	"app.background": "Float over apps",
	"app.background_on": "Stop floating",
	"app.reminders": "Reminders",
	"app.background_unavailable": "A mate can float over your other apps only in the Android app.",
	"app.overlay_permission": "Allow \"display over other apps\" for {app} in the settings that open, then come back.",
	"app.notify_stop": "Stop",
	"app.notify_channel": "Floating mate",
	"app.notify_channel_note": "The mate that walks over your other apps.",
	"app.notify_floating": "{name} is floating over your other apps.",

	# ---- The right-click menu ---------------------------------------------------------------
	"menu.dance": "Dance!",
	"menu.stop_dancing": "Stop dancing",
	"menu.dance_move": "Dance move",
	"menu.routine": "Routine",
	"menu.moves_to_use": "Moves to use",
	"menu.own_dances": "{name}'s own dances",
	"menu.built_in_moves": "Built-in moves",
	"menu.all_moves_on": "Switch them all back on",
	"menu.party": "Dance party (everyone, non-stop)",
	"menu.tempo": "Tempo",
	"menu.tempo_bpm": "{bpm} BPM",
	"menu.sit": "Sit down",
	"menu.nap": "Take a nap",
	"menu.seek_play": "Play hide and seek",
	"menu.seek_mates": "Play hide and seek with {name}",
	"menu.seek_stop": "Stop hide and seek",
	"menu.race": "Race the mates...",
	"menu.fish": "Go fishing",
	"menu.fish_stop": "Stop fishing",
	"menu.wander": "Wander around",
	"menu.auto_dance": "Dance on its own",
	"menu.gravity": "Fall to the floor when dropped",
	"menu.effects": "Notes and sparkles",
	"menu.sounds": "Sounds",
	"menu.character": "Character",
	"menu.character_broken": "{name} (could not load, see log)",
	"menu.studio": "Buddy Studio...",
	"menu.import": "Add a buddy from a file...",
	"menu.open_characters_folder": "Open characters folder",
	"menu.open_inbox": "Open inbox folder",
	"menu.reload_characters": "Reload characters",
	"menu.check_characters": "Check characters...",
	"menu.size": "Size",
	"menu.size_percent": "{percent}%",
	"menu.hat": "Hat",
	"menu.colour": "Colour",
	"menu.add_mate": "Add another mate",
	"menu.remove_mate": "Remove this mate",
	"menu.always_on_top": "Always on top",
	"menu.click_through": "Click through empty space",
	"menu.settings": "Settings...",
	"menu.help": "Help...",
	"menu.about": "About {app}...",
	"menu.quit": "Quit",
	"menu.call_back": "Call the mates back",
	"menu.actions": "Actions",
	"menu.auto_actions": "Do actions on its own",
	"menu.own_actions": "{name}'s actions",
	"menu.collide": "Bump into each other",
	"menu.mingle": "Meet up and dance together",
	"menu.break_reminder": "Remind me to take breaks",
	"menu.break_snooze": "Remind me again in {minutes} minutes",
	"menu.reminders": "Reminders",
	"menu.reminders_open": "Reminders and calendar...",
	"menu.reminders_new": "New reminder...",
	"menu.reminders_next": "Next: {title}, {when}",
	"menu.group_dance": "Dance",
	"menu.group_play": "Play",
	"menu.group_games": "Games",
	"menu.group_look": "Look",
	"menu.group_mates": "Mates",
	"menu.group_options": "Options",
	"menu.group_help": "Help",
	"menu.section_behaviour": "Behaviour",
	"menu.section_reminders": "Reminders",
	"menu.section_desktop": "On the desktop",
	"menu.remind_done": "Done: {title}",
	"menu.remind_snooze": "Remind me again in {minutes} min",
	"menu.pet": "Pet",
	"menu.treat": "Give a treat",
	"menu.treat_biscuit": "Biscuit",
	"menu.treat_apple": "Apple",
	"menu.treat_cupcake": "Cupcake",
	"menu.treat_carrot": "Carrot",
	"menu.stick": "Poke with a stick",
	"menu.climb": "Climb onto a window",
	"menu.get_down": "Get down",
	"menu.bed": "Go to bed",
	"menu.trampoline": "Bounce on the trampoline",

	# ---- Hats and colours (ui/hat_art.gd, ui/colour_variants.gd): "hat.<id>" for each hat, ----------
	# ---- "colour.<id>" for each colour variant -----------------------------------------------------
	"hat.none": "No hat",
	"hat.party": "Party hat",
	"hat.crown": "Crown",
	"hat.top_hat": "Top hat",
	"hat.cowboy": "Cowboy hat",
	"hat.witch": "Witch's hat",
	"hat.bobble": "Bobble hat",
	"hat.chef": "Chef's hat",
	"hat.santa": "Santa hat",
	"hat.flowers": "Flower crown",
	"hat.bow": "Bow",
	"colour.own": "Its own colours",
	"colour.rose": "Rose",
	"colour.gold": "Gold",
	"colour.mint": "Mint",
	"colour.sky": "Sky",
	"colour.lilac": "Lilac",
	"colour.midnight": "Midnight",
	"colour.snow": "Snow",

	# ---- Break reminders (see app/break_reminders.gd). "break.message_<id>" is what the buddy -------
	# ---- with that id says; any other buddy says "break.message". ---------------------------------
	"break.title": "{name} says",
	"break.message": "Time for a break! Stand up, stretch and rest your eyes for a minute.",
	"break.message_remix": "Let's drop the beat for a minute! Stand up and stretch.",
	"break.message_kori": "Brr, you've been sitting a while! Stand up, stretch and have some water.",
	"break.message_ember": "You're on fire! Cool down with a break and a stretch.",
	"break.message_lightbulb": "Bright idea: switch off for a minute! Stand up, stretch and rest your eyes.",
	"break.message_sherlock": "Elementary: you need a break. Stand up and stretch your legs.",
	"break.message_dracula": "Even I leave my coffin now and then. Up you get, and stretch!",
	"break.message_pebble": "Waddle break! Stand up, stretch and have a sip of water.",
	"break.message_scarecrow": "Don't sit as still as me! Stand up and stretch a bit.",
	"break.message_jester": "Jest a moment! Up you get for a stretch and a laugh.",
	"break.message_frankie": "It's alive! Stand up and stretch some life back into your legs.",
	"break.message_biscuit": "Woof! Time for walkies: stand up, stretch and take a little stroll.",
	"break.message_twiga": "Reach for the treetops! Stand up, stretch your neck and rest your eyes.",
	"break.message_kibo": "Swing into a break! Stand up, reach your arms up high and stretch.",
	"break.message_hana": "Time for a twirl! Stand up, stretch your arms and rest your eyes.",
	"break.message_lark": "Rest a verse: stand up, stretch, and look out of the window.",
	"break.message_rowan": "Even a swordsman lowers his blade. Take a break and stretch!",
	"break.message_mochi": "Paws for a moment! Stand up and have a long stretch, like a cat.",
	"break.message_panda": "Bamboo break! Stand up, have a good long stretch and rest your eyes.",

	# ---- Timers (app/timers.gd): a mate's Timer submenu, the chip above its head, its notes and the ---
	# ---- Settings page's Timers card. "menu.timer_<id>" and "timer.done_<id>" are each timer for -----
	# ---- something (Timers.PRESETS). A ring's note is headed "break.title". --------------------------
	"menu.timer": "Timer",
	"menu.timer_one_minute": "1 minute",
	"menu.timer_minutes": "{minutes} minutes",
	"menu.timer_tea": "Tea ({minutes} minutes)",
	"menu.timer_pasta": "Pasta ({minutes} minutes)",
	"menu.timer_nap": "Power nap ({minutes} minutes)",
	"menu.timer_focus": "Focus session ({focus} + {rest} minutes)",
	"menu.timer_left": "{time} left",
	"menu.timer_add": "Add {minutes} minutes",
	"menu.timer_cancel": "Cancel the timer",
	"menu.timer_stop": "Stop the timer",
	"menu.timer_snooze": "Ring again in {minutes} minutes",
	"menu.timer_focus_left": "Focus: {time} left",
	"menu.timer_break_left": "Break: {time} left",
	"menu.timer_break_now": "Take the break now",
	"menu.timer_focus_now": "Start focusing now",
	"menu.timer_focus_next": "Start the next focus session",
	"menu.timer_focus_more": "{minutes} more minutes of focus",
	"menu.timer_focus_end": "End the focus session",
	"menu.timer_focus_count": "Focus sessions today: {count}",
	"timer.done": "Time's up!",
	"timer.done_tea": "Your tea is ready!",
	"timer.done_pasta": "The pasta is ready!",
	"timer.done_nap": "Nap's over! Rise and shine.",
	"timer.focus_start": "Let's focus for {minutes} minutes!",
	"timer.break_title": "Break time: {minutes} minutes",
	"timer.break_over": "Break's over! Click me when you're ready to focus again.",
	"timer.break_over_touch": "Break's over! Tap me when you're ready to focus again.",
	"timer.chip_focus": "Focus {time}",
	"timer.chip_break": "Break {time}",
	"timer.chip_ready": "Ready?",
	"settings.timers": "Timers",
	"settings.timer_focus": "Focus for",
	"settings.timer_break": "Then a break of",
	"settings.timer_minutes": "{minutes} minutes",
	"settings.timer_note": "Right-click a mate and choose Timer. It counts down above its head, and when the time is up it dances and tells you, and again now and then until you click it. A focus session is a stretch of focus, then a break, again and again: after each break, click the mate when you are ready to go on. Timers stop when you quit.",
	"settings.timer_note_touch": "Hold a finger on a mate and choose Timer. It counts down above its head and tells you when the time is up: tap it to stop it. In a focus session, tap it after each break when you are ready to go on. Timers stop when you quit.",
	"settings.timer_breaks_note": "While a focus session counts, the break reminders wait: it has breaks of its own.",
	"settings.timer_breaks_wait": "A focus session is on: the reminders wait until it is over.",
	"settings.reset_confirm_timers": "Put the tempo, every switch, the moves, the floor, the language, the break reminders and the focus session lengths back to how they started?\n\nYour characters and mates are kept.",
	"settings.reset_confirm_timers_no_breaks": "Put the tempo, every switch, the moves, the floor, the language and the focus session lengths back to how they started?\n\nYour characters and mates are kept.",

	# ---- Reminders and the calendar (app/reminders.gd, ui/reminders_view.gd). "remind.date" and ---
	# ---- the two after it are how a date is written: %a the day's name, %-d the day, %B the -------
	# ---- month's name, %-m its number, %Y the year (the Calendar library's placeholders). ----------
	"remind.title": "Reminders and calendar",
	"remind.close": "Close",
	"remind.zoom_out": "Smaller",
	"remind.zoom_in": "Bigger",
	"remind.zoom_fit": "Fit",
	"remind.calendar": "Calendar",
	"remind.calendar_note": "A dot marks a day with something on it. Click a day to see it, and to put a new date on it.",
	"remind.today": "Today",
	"remind.tomorrow": "Tomorrow",
	"remind.yesterday": "Yesterday",
	"remind.day_0": "Sun",
	"remind.day_1": "Mon",
	"remind.day_2": "Tue",
	"remind.day_3": "Wed",
	"remind.day_4": "Thu",
	"remind.day_5": "Fri",
	"remind.day_6": "Sat",
	"remind.month_1": "January",
	"remind.month_2": "February",
	"remind.month_3": "March",
	"remind.month_4": "April",
	"remind.month_5": "May",
	"remind.month_6": "June",
	"remind.month_7": "July",
	"remind.month_8": "August",
	"remind.month_9": "September",
	"remind.month_10": "October",
	"remind.month_11": "November",
	"remind.month_12": "December",
	"remind.date": "%a %-d %B",
	"remind.date_year": "%a %-d %B %Y",
	"remind.month_year": "%B %Y",
	"remind.all_day": "{day}, all day",
	"remind.all_day_until": "{day} to {last}, all day",
	"remind.now": "now",
	"remind.minutes": "{minutes} min",
	"remind.hours": "{hours} h",
	"remind.hours_minutes": "{hours} h {minutes} min",
	"remind.in": "in {length}",
	"remind.ago": "{length} ago",
	"remind.repeat_none": "Once",
	"remind.repeat_daily": "Every day",
	"remind.repeat_weekdays": "Every weekday (Monday to Friday)",
	"remind.repeat_weekly": "Every week",
	"remind.repeat_monthly": "Every month",
	"remind.repeat_yearly": "Every year",
	"remind.summary_every": "every {length} (next: {next})",
	"remind.summary_once": "once, {next}",
	"remind.summary_repeat": "{repeat} at {time}, from {from}",
	"remind.prompt_title": "{name} reminds you",
	"remind.prompt_timer": "The time is up",
	"remind.prompt_when": "{when} ({soon})",
	"remind.prompt_more": "Waiting after this one: {count}",
	"remind.no_title": "(no name)",
	"remind.open": "Open the link",
	"remind.done": "Done",
	"remind.snooze": "In {minutes} min",
	"remind.turn_off": "Turn reminders off",
	"remind.options": "When to say it",
	"remind.lead": "A calendar event",
	"remind.lead_at_start": "When it starts",
	"remind.lead_before": "{length} before",
	"remind.all_day_time": "An all-day event, at",
	"remind.snooze_time": "\"Remind me again\" waits",
	"remind.week_start": "Weeks start on",
	"remind.options_note": "Your own reminders are said at their own time. A note stays up until you answer it, and waits while a full-screen game or video is in front.",
	"notify.channel": "Reminders",
	"notify.text": "Tap, and a buddy tells you.",
	"notify.missed": "While you were away",
	"remind.who": "Who tells you",
	"remind.who_any": "Whichever buddy is free",
	"remind.who_gone": "{name} (not installed)",
	"remind.who_act_other": "Another buddy's own (a hop instead)",
	"remind.who_tried": "{name} showed you.",
	"remind.who_nobody": "No buddy is on the desktop to show you.",
	"remind.who_note": "The buddy you pick says your reminders whenever it is out and has nothing else on. Otherwise another buddy says them, so none is late. A buddy that does not have the move you picked hops instead. A dance or an action it does over and over until you answer the note.",
	"remind.coming_up": "Coming up",
	"remind.on_day": "{day}",
	"remind.everything": "Everything coming up",
	"remind.nothing_that_day": "Nothing on this day.",
	"remind.nothing_coming": "Nothing is coming up in the next {days} days.",
	"remind.day_count": "On this day: {count}",
	"remind.own": "Your reminders",
	"remind.on_off": "Switch on or off",
	"remind.remove": "Remove",
	"remind.its_colour": "Its colour",
	"remind.its_sound": "Its sound",
	"remind.look_note": "Pick one in the list above to give it a colour and a sound of its own.",
	"remind.colour_gold": "Gold",
	"remind.colour_red": "Red",
	"remind.colour_orange": "Orange",
	"remind.colour_green": "Green",
	"remind.colour_teal": "Teal",
	"remind.colour_blue": "Blue",
	"remind.colour_purple": "Purple",
	"remind.colour_pink": "Pink",
	"remind.colour_custom": "Custom ({hex})",
	"remind.colour_pick": "Custom colour...",
	"remind.colour_pick_title": "Custom colour",
	"remind.switched_off": "(off) {what}",
	"remind.new": "New reminder",
	"remind.new_title": "Remind me to",
	"remind.new_title_hint": "Drink some water",
	"remind.new_kind": "When",
	"remind.kind_once": "Once, in so many minutes",
	"remind.kind_every": "Again and again, every so many minutes",
	"remind.kind_date": "On a day, at a time",
	"remind.new_minutes": "Minutes",
	"remind.new_day": "Day",
	"remind.new_time": "Time",
	"remind.new_repeat": "Repeat",
	"remind.new_link": "Link to open",
	"remind.new_colour": "Colour",
	"remind.new_sound": "Sound",
	"remind.add": "Add the reminder",
	"remind.added": "Added.",
	"remind.problem_no_title": "Say what to remind you of first.",
	"remind.problem_bad_minutes": "Choose between 1 minute and a week.",
	"remind.problem_in_the_past": "That time has gone by already: pick a later one, or make it repeat.",
	"remind.problem_too_many": "There is no room for more: remove one first.",
	"remind.problem_bad_link": "The link has to be a web address that starts with https:// or http://.",
	"remind.problem_empty": "That file is empty.",
	"remind.problem_not_a_calendar": "That is not a calendar file (.ics).",
	"remind.problem_no_events": "That calendar has no events in it.",
	"remind.problem_too_big": "That calendar is too big to read.",
	"remind.problem_not_saved": "The calendar could not be saved on this computer.",
	"remind.problem_no_file": "The file could not be read: it may have been moved or deleted.",
	"remind.problem_bad_address": "That is not a web address: it has to start with https://, http:// or webcal://.",
	"remind.problem_not_fetched": "The calendar could not be fetched from that address.",
	"remind.problem_no_calendar": "That calendar is not in the list any more.",
	"remind.calendars": "Calendars",
	"remind.calendars_note": "Add a calendar file (.ics) saved from your calendar app, or the web address your calendar gives for subscribing to it. Its events show in the calendar, and a buddy reminds you of them.",
	"remind.calendars_drop": "You can also drop a calendar file on a buddy.",
	"remind.add_file": "Add a calendar file...",
	"remind.add_file_title": "Add a calendar file",
	"remind.file_kind": "Calendar files",
	"remind.add_web": "Add from a web address...",
	"remind.add_web_title": "Add a calendar from the web",
	"remind.add_web_caption": "The calendar's address (https:// or webcal://):",
	"remind.read_again": "Read again",
	"remind.reading": "Reading the calendar...",
	"remind.calendar_line": "{name}   ({from}, events: {count})",
	"remind.from_file": "a file",
	"remind.from_web": "from the web",
	"remind.unnamed_calendar": "Calendar",
	"remind.web_calendar": "Web calendar",
	"remind.calendar_read": "The calendar was read. Events: {count}.",
	"remind.unknown_repeats": "Events that repeat in a way {app} does not know, shown on their first date only: {count}.",
	"remind.unknown_zones": "Times in these time zones are taken as this computer's time, as the file does not explain them: {zones}",
	"remind.left_out": "Events that could not be read, and were left out: {count}.",

	# ---- Hide and seek (engine/hide_and_seek.gd): the prompt above the bushes ----------------------
	"seek.title": "Hide and seek",
	"seek.hiding": "{name} is running off to hide. Watch!",
	"seek.watch": "Keep your eyes on the bushes. {name} is sneaky!",
	"seek.find": "Where is {name}? Click a bush.",
	"seek.not_here": "Not there! Try another bush.",
	"seek.found": "You found {name}! It took {tries} tries.",
	"seek.found_first": "You found {name} first time!",
	"seek.counting": "{name} is counting. {hider} runs off to hide.",
	"seek.coming": "{name}: Ready or not, here I come!",
	"seek.mate_found": "{name} found {hider}! Now they swap.",
	"seek.no_room": "There is not enough room for the bushes here.",

	# ---- The mates' race (ui/race_view.gd) ------------------------------------------------------
	"race.title": "Mate race",
	"race.pick": "Who races?",
	"race.laps": "Laps",
	"race.start": "Start the race",
	"race.again": "Race again",
	"race.close": "Close",
	"race.need": "Tick at least one mate.",
	"race.too_many": "At most {most} mates can race at once.",
	"race.go": "Go!",
	"race.lap": "Lap {lap} of {laps}",
	"race.place": "{place}. {name}",
	"race.winner": "{name} wins the race!",
	# ---- Fishing (engine/fishing.gd): the notes above a mate that fishes --------------------------
	"fish.title": "Fishing",
	"fish.boot": "An old boot!",
	"fish.coin": "A coin!",
	"fish.no_room": "There is not enough room for a pond here.",
	"fish.no_floor": "A pond needs the floor to lie on.",

	# ---- Routines (named lists of moves, see engine/routine.gd) -----------------------------
	"routine.disco_fever": "Disco Fever",
	"routine.street": "Street",
	"routine.acrobat": "Acrobat",
	"routine.chill": "Chill",

	# ---- Buddy Studio: tabs and shared buttons ------------------------------------------------
	"studio.tab_settings": "Settings",
	"studio.tab_buddies": "Buddies",
	"studio.tab_animations": "Animations",
	"studio.tab_preview": "Preview",
	"studio.tab_export": "Export GIF / PNG",
	"studio.tab_ai": "AI prompts",
	"studio.tab_keys": "AI keys",
	"studio.tab_labels": "Labels",
	"studio.tab_help": "Help",
	"studio.help_search": "Search the help",
	"studio.help_none": "No page mentions that.",
	"studio.search_guessed": "Nothing has \"{typed}\". Showing \"{found}\".",
	"studio.help_button": "Help",
	"studio.help_back": "Settings",

	# ---- The in-app help: the About and credits page (see toolkit/help_pages.gd) -----------------
	"help.about_title": "About and credits",
	"help.about_heading": "About {app}",
	"help.about_intro": "{app} is a little buddy that lives on your desktop and dances, and a toolkit for making buddies of your own.",
	"help.about_version": "Version",
	"help.about_made_by": "Made by",
	"help.about_contact": "Contact",
	"help.about_more": "For more information, questions, ideas or custom buddies, e-mail {email}.",
	"help.about_privacy_heading": "Privacy",
	"help.about_privacy": "{app} has no account, ads or tracking, and nothing you do leaves your phone. The privacy policy is at {link}.",
	"help.about_thanks_heading": "Thanks",
	"help.about_thanks": "Remix, Kori, Ember, Lightbulb, Pebble, Scarecrow, Jester, Lark, Rowan, Biscuit, Twiga, Kibo, Hana, Mochi and Panda are original characters made for {app}. Sherlock, Dracula and Frankie are chibi versions of public-domain characters from the stories of Arthur Conan Doyle, Bram Stoker and Mary Shelley. {app} is built with the Godot engine.",
	"help.about_ai_heading": "Made with AI",
	"help.about_ai": "Most of {app}'s code, its help and guides, its translations (Simplified and Traditional Chinese, Japanese, Korean, German, Spanish and French), and the scripts that make the pictures of its buddies were written by Claude, Anthropic's AI model, working in Claude Code with {author}, who directed the work. Pebble, Lark, Rowan, Biscuit, Mochi, Sherlock and Dracula are made from pictures {author} made with an AI image generator, and Twiga and Kibo from an AI-generated picture {author} supplied, and Hana from another: a script cuts each picture into parts and animates them like a cut-out puppet. Scarecrow, Jester and Frankie follow AI-generated reference pictures, which are not in the app; they, Kori, Ember and Lightbulb are drawn by scripts, out of shapes, and Remix by the app's own code. Panda follows a picture of four views that {author} supplied, counted as AI-generated too: no pixel of it is in the app, and a script draws Panda from a model in three dimensions fitted to it. No AI sound or video generator was used.",
	"help.about_ai_bushes": "The bushes of hide and seek are cut out of an AI-generated picture {author} supplied.",
	"help.about_ai_fishing": "The pond, the old boot and the coin of fishing are cut out of AI-generated pictures {author} supplied.",
	"help.about_ai_in_app": "{app} itself only uses AI if you add your own Google Gemini or Anthropic Claude key in Buddy Studio's AI keys tab, and then only when you press a button that says so.",
	"help.about_ai_none": "This version of {app} has no AI features: it never contacts an AI service.",
	"help.about_licenses": "The licenses of the Godot engine and the other open-source parts {app} is built from are on the \"Open-source licenses\" page.",
	"help.licenses_title": "Open-source licenses",
	"help.licenses_heading": "Open-source licenses",
	"help.licenses_intro": "{app} is built with the Godot engine and the open-source libraries below. Their licenses ask for these notices to go with every copy of the app. Thank you to everyone who made them.",
	"help.licenses_components": "Libraries inside the Godot engine",
	"help.licenses_texts": "The license texts",
	"help.licenses_steamworks": "The Steam features use the Steamworks SDK, (c) Valve Corporation, under the Steamworks SDK Access Agreement.",
	"studio.ok": "OK",
	"studio.cancel": "Cancel",
	"studio.save": "Save",
	"studio.browse": "Browse...",
	"studio.close": "Close",
	"studio.copy": "Copy to clipboard",
	"studio.copied": "Copied to the clipboard.",
	"studio.working": "Working...",
	"studio.write_failed": "Could not write {path}",

	# ---- The Settings page (tools/studio/settings_tab.gd) ----------------------------------------
	"settings.mate": "This mate",
	"settings.character": "Character",
	"settings.size": "Size",
	"settings.hat": "Hat",
	"settings.colour": "Colour",
	"settings.edit_character": "Edit this character...",
	"settings.touch_help": "Tap the mate to poke it, double-tap to make it dance, drag it to carry it, and hold a finger on it for the menu.",
	"settings.behaviour": "What the mates do",
	"settings.hide_from_taskbar": "Keep the mates out of the taskbar",
	"settings.floor_height": "Floor height",
	"settings.floor_pixels": "pixels",
	"settings.floor_note": "How far above the taskbar the mates stand. At 0 they stand on the taskbar; they never stand so high that they would not fit on the screen.",
	"settings.language": "Language",
	"settings.language_auto": "Like the computer ({language})",
	"settings.language_note": "The help pages, and the names of the buddies and their own dances, are in English.",
	"settings.language_reopen": "Show Buddy Studio in the new language now? It is made again, and anything not saved in its other tabs is lost. If not, it changes the next time Buddy Studio opens.",
	"settings.reminders": "Reminders",
	"settings.reminders_note": "A buddy hops and holds up a note when one of your reminders is due, or an event of a calendar you added. Switched off, nothing is said until you switch it on again.",
	"settings.phone": "This phone",
	"settings.background_mate": "Float over other apps",
	"settings.background_mate_note": "While the app is in the background, a mate walks about over your other apps, and the phone rings for your reminders. The notification has a Stop button. Android asks first for permission to draw over other apps.",
	"settings.background_start": "Float over apps now",
	"settings.quit": "Quit the app",
	"settings.quit_note": "Closes the app, and the mate floating over your other apps with it.",
	"settings.sounds_title": "Sounds",
	"settings.sounds": "Play sounds",
	"settings.sounds_note": "A buddy plays a short sound when a reminder comes up, a timer rings or it calls a break. Switched off, they all keep quiet.",
	"settings.sound_volume": "Volume",
	"settings.sound_volume_value": "{percent}%",
	"settings.sound_reminder": "Reminders",
	"settings.sound_timer": "Timers",
	"settings.sound_break": "Breaks",
	"settings.sound_play": "Play",
	"settings.sound_own": "Your own sounds",
	"settings.sound_add": "Add a sound...",
	"settings.sound_add_title": "Add a sound",
	"settings.sound_file_kind": "Sound files",
	"settings.sound_own_note": "WAV, OGG and MP3 files, up to {megabytes} MB each. A sound longer than {seconds} seconds is cut off there. If you remove one that a reminder plays, that reminder plays the usual sound.",
	"settings.sound_added": "Added {name}.",
	"settings.sound_removed": "Removed {name}.",
	"settings.sound_problem_kind": "That is not a WAV, OGG or MP3 file.",
	"settings.sound_problem_too_big": "That file is too big: {megabytes} MB at most.",
	"settings.sound_problem_unreadable": "That file could not be read as a sound.",
	"settings.sound_problem_too_many": "There is no room for more sounds: remove one first.",
	"settings.sound_problem_not_saved": "The sound could not be saved.",
	"settings.sound_problem_exists": "There is already a sound of that name in the folder: it was left as it is.",
	"settings.sound_folder": "Your own sounds are read from:",
	"settings.sound_folder_gone": "The folder you chose is not there: {path}. The usual folder is used until it is back.",
	"settings.sound_choose_folder": "Choose a folder...",
	"settings.sound_choose_folder_title": "Choose a folder for your own sounds",
	"settings.sound_scan": "Scan again",
	"settings.sound_scanned": "Sounds in the folder: {count}.",
	"settings.sound_folder_problem": "That folder cannot be used.",
	"settings.sound_chosen_note": "The files in a folder you chose are yours: the app only reads them, and never removes or replaces one.",
	"sound.usual": "The usual sound ({name})",
	"sound.none": "No sound",
	"sound.chime": "Chime",
	"sound.alarm": "Alarm",
	"sound.eating": "Eating",
	"sound.sleeping": "Sleeping",
	"sound.missing": "{name} (file missing)",
	"settings.breaks": "Break reminders",
	"settings.break_buddy": "Buddy",
	"settings.break_every": "Every",
	"settings.break_minutes": "{minutes} minutes",
	"settings.break_message": "Message",
	"settings.break_act": "What it does",
	"settings.break_act_hop": "A happy hop",
	"settings.break_act_dance": "A little dance",
	"settings.break_try": "Try it now",
	"settings.break_next": "Next reminder in about {minutes} minutes.",
	"settings.break_waiting": "{name} is not on the desktop: its reminder waits until it is.",
	"settings.break_not_here": "Put {name} on the desktop to see its reminder.",
	"settings.break_note": "Each buddy has its own reminder, counted while it is on the desktop. A click on the buddy puts its note away.",
	"settings.interact": "Petting and treats",
	"settings.petting": "Petting",
	"settings.petting_note": "Stroke a mate to and fro with the pointer, without pressing a button, or roll the mouse wheel over it. Pet in its menu works too.",
	"settings.petting_note_touch": "Hold a finger on a mate and choose Pet.",
	"settings.feeding": "Treats",
	"settings.feeding_note": "Right-click a mate and choose Give a treat, or click it with the middle mouse button.",
	"settings.feeding_note_touch": "Hold a finger on a mate and choose Give a treat.",
	"settings.moods": "Moods",
	# The note under Moods says only what this build has: with petting ("_pat"), with treats ("_full").
	"settings.moods_note": "A mate poked again and again gets dizzy.",
	"settings.moods_note_pat": "A mate poked again and again gets dizzy. A pat puts it right.",
	"settings.moods_note_full": "After three treats close together, a mate is full up for a minute or so. One poked again and again gets dizzy.",
	"settings.moods_note_full_pat": "After three treats close together, a mate is full up for a minute or so. One poked again and again gets dizzy, and a pat puts it right.",
	"settings.toys": "Toys",
	"settings.stick": "Poke with a stick",
	"settings.stick_note": "Right-click a mate and choose Poke with a stick. A stick comes in from one side and gives it a few pokes.",
	"settings.stick_note_touch": "Hold a finger on a mate and choose Poke with a stick.",
	"settings.bed": "Bed",
	"settings.bed_note": "Right-click a mate and choose Go to bed. A bed springs up, and it sleeps in it, tucked in, until you click it.",
	"settings.bed_note_touch": "Hold a finger on a mate and choose Go to bed. Tap it to wake it up.",
	"settings.trampoline": "Trampoline",
	"settings.trampoline_note": "Right-click a mate and choose Bounce on the trampoline. Click it while it bounces for a big one, with a somersault.",
	"settings.trampoline_note_touch": "Hold a finger on a mate and choose Bounce on the trampoline. Tap it while it bounces for a big one.",
	"settings.games": "Games",
	"settings.hide_and_seek": "Hide and seek",
	"settings.hide_and_seek_note": "Right-click a mate and choose Play hide and seek. It hides behind one of the bushes and sneaks about: keep track of it, then click the bush it is behind.",
	"settings.hide_and_seek_note_touch": "Hold a finger on a mate and choose Play hide and seek. Then tap the bush it is behind.",
	"settings.hide_and_seek_mates": "Hide and seek for two mates",
	"settings.hide_and_seek_mates_note": "With two mates on one screen, choose Play hide and seek with... in a mate's menu: one counts while the other hides.",
	"settings.racing": "Mate race",
	"settings.racing_note": "Right-click a mate and choose Race the mates... Tick who races, then watch them run round the track.",
	"settings.racing_note_touch": "Hold a finger on a mate and choose Race the mates... in its menu.",
	"settings.fishing": "Fishing",
	"settings.fishing_note": "Right-click a mate and choose Go fishing. A pond appears beside it, and after a good while something bites: an old boot or a coin, which it lands on the bank. Click a boot to kick it, or a coin to pick it up.",
	"settings.fishing_note_touch": "Hold a finger on a mate and choose Go fishing. Tap a boot to kick it, or a coin to pick it up.",
	"settings.break_away_note": "Time away from the computer ({minutes} minutes or more without the keyboard or mouse) counts as a break.",
	"settings.tempo": "Tempo",
	"settings.collide": "Mates bump into each other",
	"settings.window": "On the desktop",
	"settings.characters": "Your characters",
	"settings.characters_saved_in": "Characters you add or make are saved in:",
	"settings.open_folder": "Open folder",
	"settings.copy_path": "Copy path",
	"settings.change_folder": "Change...",
	"settings.change_folder_title": "Choose a folder for your characters",
	"settings.usual_folder": "Use the usual folder",
	"settings.folder_changed": "Your characters are now saved in {path}",
	"settings.add_character": "Add a character from a file...",
	"settings.reloaded": "Found {count} characters.",
	"settings.saving": "Saving",
	"settings.auto_save": "Save changes as I make them",
	"settings.auto_save_off": "Changes now last until you quit, unless you press \"Save now\".",
	"settings.save_now": "Save now",
	"settings.reset": "Reset to defaults",
	"settings.reset_confirm": "Put the tempo, every switch, the moves, the floor, the language and the break reminders back to how they started?\n\nYour characters and mates are kept.",
	"settings.reset_confirm_no_breaks": "Put the tempo, every switch, the moves, the floor and the language back to how they started?\n\nYour characters and mates are kept.",
	"settings.saved_in": "Settings are saved in:",
	"settings.status_saved": "Saved.",
	"settings.status_saved_to": "Saved to {path}",
	"settings.status_unsaved": "Not saved yet.",
	"settings.status_reset": "Everything is back to its default.",
	"settings.status_throwaway": "This run was started without saved settings, so nothing here is saved.",
	"settings.frame_rate": "Smoothness",
	"settings.fps_value": "{fps} frames a second",
	"settings.fps_screen": "As smooth as the screen",
	"settings.autostart": "Start when I log in",
	"settings.autostart_note": "{app} starts by itself each time you log in to this computer.",
	"settings.autostart_on": "{app} will start when you log in.",
	"settings.autostart_off": "{app} will no longer start when you log in.",
	"settings.pause_for_fullscreen": "Hide during full-screen games and videos",
	"settings.pause_note": "The mates on that screen step aside and rest until it closes. {app} only looks at which window is in front, about once a second: nothing is added to the game.",
	"settings.perching": "Perch on other windows",
	"settings.perching_note": "Now and then a mate climbs up onto another window's title bar, sits and naps there, and rides along when you move the window. Drop a mate on a title bar and it stands on it. {app} only looks at where the windows are, about once a second: nothing is added to the other programs.",
	"settings.battery_saver": "Save power on battery",
	"settings.ui_scale": "Interface size",
	"settings.ui_scale_auto": "Like the screen",
	"settings.ui_scale_value": "{percent}%",
	"settings.workshop_browse": "Find more on the Steam Workshop",
	"settings.achievements": "Achievements",
	"settings.achievements_count": "{count} of {total} unlocked.",
	"settings.achievements_steam": "They are on Steam too.",
	"settings.achievement_hidden": "a secret until you find it",
	"settings.achievement_done": "Unlocked",

	# ---- Buddy Studio: Buddies tab ------------------------------------------------------------
	"studio.buddies_heading": "Your buddies",
	"studio.new_buddy": "New buddy...",
	"studio.import_folder": "Import folder...",
	"studio.import_files": "Import files (PNG, GIF, ZIP)...",
	"studio.add_sprites": "Add sprites to this buddy...",
	"studio.duplicate": "Make an editable copy...",
	"studio.rename": "Rename...",
	"studio.delete": "Delete...",
	"studio.open_folder": "Open its folder",
	"studio.reload": "Reload list",
	"studio.where_workshop": "from the Steam Workshop",
	"studio.workshop_share": "Share on the Steam Workshop...",
	"studio.workshop_update": "Update it on the Steam Workshop...",
	"studio.workshop_title": "Share {name} on the Steam Workshop",
	"studio.workshop_item_title": "Title",
	"studio.workshop_description": "Description",
	"studio.workshop_visibility": "Who can see it",
	"studio.workshop_public": "Everyone",
	"studio.workshop_friends": "My Steam friends",
	"studio.workshop_private": "Only me",
	"studio.workshop_unlisted": "Anyone with the link",
	"studio.workshop_note": "What changed (for an update)",
	"studio.workshop_terms": "By sharing it you agree to the Steam Workshop terms of service. Only share pictures you made or are allowed to share.",
	"studio.workshop_terms_link": "Read the terms",
	"studio.workshop_send": "Share",
	"studio.workshop_preparing": "Getting {name} ready to share...",
	"studio.workshop_sending": "Sharing: {percent}%",
	"studio.workshop_done": "{name} is on the Steam Workshop.",
	"studio.workshop_agreement": "{name} was sent, but nobody else can see it until you accept the Steam Workshop agreement on its page, which is opening in Steam now.",
	"studio.workshop_failed": "Could not share {name}: {reason}",
	"studio.workshop_read_only": "{name} came from the Steam Workshop, so Steam looks after its files. Make an editable copy to change it.",
	"studio.check": "Check its files",
	"studio.check_hint": "Press \"Check its files\" for a report on this buddy's pictures and animations.",
	"studio.where_builtin": "comes with the app",
	"studio.where_user": "your folder",
	"studio.kind_drawn": "drawn in code",
	"studio.kind_pictures": "pictures",
	"studio.new_title": "New buddy",
	"studio.new_name": "Name",
	"studio.new_start": "Start from",
	"studio.new_from_template": "The example pictures (replace them later)",
	"studio.new_from_files": "Pictures or GIFs from my computer",
	"studio.new_from_drawn": "Drawn in code (needs the Godot editor)",
	"studio.new_where": "Save it in",
	"studio.rename_title": "Rename buddy",
	"studio.duplicate_title": "Copy of {name}",
	"studio.delete_confirm": "Move \"{name}\" to the recycle bin?\n{folder}",
	"studio.read_only": "{name} lives in a read-only place. Make an editable copy first.",
	"studio.done_renamed": "Renamed to {name}.",
	"studio.done_deleted": "Moved {name} to the recycle bin.",
	"studio.drop_hint": "Tip: drag pictures, GIFs, folders or ZIP files onto this window to add them.",

	# ---- Buddy Studio: Animations tab ---------------------------------------------------------
	"studio.anim_add_pictures": "Add pictures...",
	"studio.anim_replace": "Replace this animation's pictures...",
	"studio.anim_export": "Export this animation...",
	"studio.anim_prompt": "AI prompt for this animation",

	# ---- The animation editor (tools/animation_editor.gd) ---------------------------------------
	"editor.title": "{app} - animation editor",
	"editor.character": "Character",
	"editor.animations": "Animations",
	"editor.new_name_hint": "new name, e.g. dance_spin",
	"editor.add": "Add animation",
	"editor.remove": "Remove animation",
	"editor.play": "Play",
	"editor.pause": "Pause",
	"editor.frame_of": "Frame {frame} of {count}",
	"editor.show_sheet": "Show the whole picture",
	"editor.heading_character": "The character",
	"editor.name": "Name in the menu",
	"editor.height": "Height on screen (pixels)",
	"editor.facing": "The artwork faces",
	"editor.facing_right": "right",
	"editor.facing_left": "left",
	"editor.pixel_art": "Pixel art (keep hard edges)",
	"editor.fps": "Usual frames per second",
	"editor.heading_animation": "This animation",
	"editor.picture": "Picture (or folder of frames)",
	"editor.folder_of_frames": "{name}  (folder of frames)",
	"editor.columns": "Columns in the picture",
	"editor.rows": "Rows in the picture",
	"editor.start": "First cell (0 = top left)",
	"editor.count": "Frames used (0 = all the rest)",
	"editor.clip_fps": "Frames per second (0 = usual)",
	"editor.loop": "Repeat (loop)",
	"editor.menu_name": "Name in the Dance move menu",
	"editor.menu_name_hint": "for dances; empty = from its name",
	"editor.scale": "Size (1 = same as idle)",
	"editor.heading_feet": "Feet",
	"editor.own_feet": "Set the feet myself (click the picture)",
	"editor.feet_x": "Feet: pixels from the left",
	"editor.feet_y": "Feet: pixels from the top",
	"editor.heading_timing": "Timing of single frames",
	"editor.frame_ms": "This frame lasts (milliseconds)",
	"editor.same_time": "Give every frame the same time again",
	"editor.rename": "Rename animation",
	"editor.rename_caption": "New name (walk, sit, dance_spin...)",
	"editor.undo": "Undo",
	"editor.unsaved": "Not saved yet",
	"editor.unsaved_title": "Changes not saved",
	"editor.unsaved_question": "{name} has changes that are not saved yet. Save them first?",
	"editor.discard": "Don't save",
	"editor.fps_per_frame": "Every frame has a time of its own. Press \"Give every frame the same time again\" to use frames per second.",
	"editor.no_animations": "No animations yet. Type a name under the list (idle, walk, dance_spin...) and press \"Add animation\", then choose its picture.",

	# ---- The character preview (tools/character_preview.gd) -------------------------------------
	"preview.title": "{app} - character preview",
	"preview.character": "Character",
	"preview.do": "Do",
	"preview.tempo": "Tempo",
	"preview.size": "Size",
	"preview.show_feet": "Show feet",
	"preview.check": "Check character",
	"preview.report_hint": "Press \"Check character\" for a report on the character's files.",
	"preview.stand": "Stand",
	"preview.walk": "Walk to and fro",
	"preview.sit": "Sit",
	"preview.nap": "Nap",
	"preview.drop": "Drop from above",
	"preview.random": "Random dances",
	"preview.dances": "Dances",

	# ---- Buddy Studio: Export tab ---------------------------------------------------------------
	"studio.export_heading": "Export animations as GIF or PNG",
	"studio.export_character": "Buddy",
	"studio.export_source": "What to export",
	"studio.export_source_clip": "An animation, exactly as drawn",
	"studio.export_source_show": "A performance (the buddy doing a move)",
	"studio.export_clip": "Animation",
	"studio.export_all_clips": "(every animation)",
	"studio.export_action": "Move",
	"studio.action_random": "Random dances",
	"studio.action_stand": "Stand",
	"studio.action_walk": "Walk",
	"studio.action_sit": "Sit",
	"studio.action_nap": "Nap",
	"studio.export_seconds": "Length (seconds)",
	"studio.export_fps": "Frames per second",
	"studio.export_format": "Format",
	"studio.export_gif": "Animated GIF",
	"studio.export_sheet": "PNG sprite sheet",
	"studio.export_frames": "PNG frames (one file each)",
	"studio.export_scale": "Size (%)",
	"studio.export_columns": "Sheet columns",
	"studio.export_transparent": "Transparent background",
	"studio.export_background": "Background colour",
	"studio.export_folder": "Save to folder",
	"studio.export_go": "Export",
	"studio.export_open": "Open export folder",
	"studio.export_preview_hint": "The exported animation plays here.",
	"studio.export_done": "Saved {path}",
	"studio.export_failed": "Export failed: {reason}",

	# ---- Buddy Studio: AI prompts tab -----------------------------------------------------------
	"studio.ai_heading": "Write a prompt for your favourite AI image tool",
	"studio.ai_note": "Nothing here calls an AI or costs anything. Copy the prompt into any image generator you already use, save what it makes, then add it with Buddies > Add sprites.",
	"studio.ai_name": "Buddy name",
	"studio.ai_description": "What it looks like",
	"studio.ai_personality": "Personality",
	"studio.ai_style": "Art style",
	"studio.ai_colours": "Main colours",
	"studio.ai_background": "Background",
	"studio.ai_bg_transparent": "Transparent",
	"studio.ai_bg_green": "Solid green (removed automatically)",
	"studio.ai_frame_size": "Frame size (pixels)",
	"studio.ai_what": "Prompt for",
	"studio.ai_new_dance": "...or a new dance called",
	"studio.ai_kind_gif": "Animated GIF (for video and animation AIs)",
	"studio.ai_reference": "A character reference sheet",
	"studio.ai_whole_pack": "Every animation (one prompt each)",
	"studio.ai_columns": "Columns",
	"studio.ai_rows": "Rows",
	"studio.ai_generate": "Write the prompt",
	"studio.ai_save": "Save next to the buddy",
	"studio.ai_saved": "Saved {path}",
	"studio.ai_own_key": "With your own AI key (optional)",
	"studio.ai_no_key": "Add your own Google Gemini or Anthropic key in the AI keys tab to use these buttons. Without one, nothing here contacts an AI.",
	"studio.ai_text_only": "Your Anthropic key can write the description. Drawing pictures needs a Google Gemini key.",
	"studio.ai_key_ready": "These buttons use your own key and are billed to your account by the provider.",
	"studio.ai_improve": "Write the description with my AI",
	"studio.ai_draw": "Draw this picture with Gemini",
	"studio.ai_confirm": "This sends the prompt to {provider} with your own key. The provider may charge your account for it.\n\nSend it?",
	"studio.ai_improved": "{provider} wrote the description. Change anything you like, then write the prompt.",
	"studio.ai_one_picture": "Pick one picture to draw (the reference sheet or one animation), not every animation at once.",
	"studio.ai_drawn_check": "Drawn by Gemini as {file}. AI pictures rarely line up with the grid exactly: check the frames in the Animations tab.",

	# ---- Buddy Studio: AI keys tab ------------------------------------------------------------
	"studio.keys_heading": "Your own AI key (optional)",
	"studio.keys_note": "The toolkit comes with no key and never uses AI by itself. If you have your own Google Gemini or Anthropic key, paste it here: the AI prompts tab can then write descriptions and (with Gemini) draw pictures, and asks you first every time. Requests go straight from this computer to the provider, who bills your account.",
	"studio.keys_paste": "Paste your key here",
	"studio.keys_show": "Show",
	"studio.keys_remove": "Remove",
	"studio.keys_test": "Test",
	"studio.keys_get": "Get a key...",
	"studio.keys_none": "No key added.",
	"studio.keys_saved": "Key saved on this computer: {key}",
	"studio.keys_from_env": "Using the key in the {variable} environment variable: {key}",
	"studio.keys_model_text": "Model for text",
	"studio.keys_model_image": "Model for pictures",
	"studio.keys_model_other": "Other (type its name)...",
	"studio.keys_refresh": "Refresh the list",
	"studio.keys_models_builtin": "The built-in list of models. Save your key (or press Refresh) to get the latest from {provider}; listing models is free.",
	"studio.keys_models_fetched": "The latest models from {provider}, as of {date}.",
	"studio.keys_models_failed": "Could not get the latest models, so the list is as before. ({reason})",
	"studio.keys_models_updated": "Got {count} models from {provider}.",
	"studio.keys_claude_text_only": "Claude writes text only, so it is used for descriptions, not pictures.",
	"studio.keys_text_provider": "Write descriptions with",
	"studio.keys_where": "Keys are kept only on this computer, encrypted, in {path}. They are never put in buddies, exports, logs or builds.",
	"studio.keys_done_saved": "Saved your {provider} key.",
	"studio.keys_done_removed": "Removed your {provider} key from this computer.",
	"studio.keys_test_ok": "Your {provider} key works.",

	# ---- Buddy Studio: Labels tab ---------------------------------------------------------------
	"studio.labels_heading": "Rename anything the app shows",
	"studio.labels_filter": "Search",
	"studio.labels_key": "Label",
	"studio.labels_default": "Default",
	"studio.labels_yours": "Your text",
	"studio.labels_target": "Save for",
	"studio.labels_target_user": "This computer",
	"studio.labels_target_project": "The project (ships with every build)",
	"studio.labels_reset": "Reset all",
	"studio.labels_saved": "Saved {count} renamed labels to {path}. The menu uses them straight away.",

}

## The folder of translations: one [code]<code>.json[/code] file per language.
const TRANSLATIONS := "res://config/translations"
## The language [constant DEFAULTS] are written in.
const ENGLISH := "en"

# Labels laid over DEFAULTS by BuddyConfig: key -> text.
static var _overrides: Dictionary = {}
# The language in use, and its texts (key -> text; empty for English).
static var _language := ENGLISH
static var _translation: Dictionary = {}
# The languages there are ([code, name] pairs), once looked for.
static var _languages: Array = []
## False in the web build, which cannot draw Chinese, Japanese or Korean characters: a browser lets
## Godot use none of the system's fonts, and the app brings none of its own (the tests set it).
static var draws_cjk := not OS.has_feature("web")


## The text for [param key], with any [code]{placeholders}[/code] filled in from [param values].
## [param fallback] is used for keys that are not in [constant DEFAULTS] (such as
## [code]"move.<id>"[/code]); without one, the key itself is shown, so a missing label is
## easy to spot.
static func text(key: String, values: Dictionary = {}, fallback: String = "") -> String:
	var result := _raw(key, fallback)
	if not result.contains("{"):
		return result  # nothing to fill in
	# "{app}" is always available, so any label can mention the app's (renamable) name.
	var filled := values.duplicate()
	if not filled.has("app"):
		filled["app"] = app_name()
	return result.format(filled)


## The app's name, as it is shown in window titles and dialogs. (Read without filling in
## placeholders, so a name that happens to contain "{app}" cannot loop forever.)
static func app_name() -> String:
	return _raw("app.name", "")


## The text of a label before placeholders are filled in: the renamed text, else the
## translation, else the default, else [param fallback], else the key itself. (A "renamed" text
## that is only the English default gives way to the translation: see "Languages" above.)
static func _raw(key: String, fallback: String) -> String:
	var override: Variant = _overrides.get(key)
	var translated: Variant = _translation.get(key)
	if override is String and not (translated is String and override == default_text(key)):
		return override
	if translated is String:
		return translated
	if DEFAULTS.has(key):
		return DEFAULTS[key]
	if fallback != "":
		return fallback
	return key


# ---- Languages -------------------------------------------------------------------------------

## Every language the app can be shown in, as [code][code, name][/code] pairs: English first, then
## one for each file in [constant TRANSLATIONS], by code. The name is the language's own
## ("日本語"), from the file's [code]"language.name"[/code].
# What a translation file holds: read as plain JSON after the // comment lines at its top (as every
# file the app ships is, and quickly, by Godot's own reader: every file is read at each start, to
# list the languages), and only should that fail by the more forgiving reader, which also takes
# comments and trailing commas anywhere (and is far slower).
static func _parse_translation(text: String) -> Variant:
	var start := 0
	while start < text.length():
		var line_end := text.find("\n", start)
		if line_end < 0:
			line_end = text.length()
		var line := text.substr(start, line_end - start).strip_edges()
		if line != "" and not line.begins_with("//"):
			break
		start = line_end + 1
	var json := JSON.new()
	if json.parse(text.substr(start)) == OK:
		return json.data
	return SpritePackLoader.parse_json(text)


static func languages() -> Array:
	if _languages.is_empty():
		var found: Array = []
		for file in SpritePackLoader.list_files(TRANSLATIONS):
			if file.get_extension().to_lower() != "json":
				continue
			var code := file.get_basename()
			var table := read_translation(code)
			if not table.is_empty():
				found.append([code, str(table.get("language.name", code))])
		found.sort_custom(func(a: Array, b: Array) -> bool: return (a[0] as String) < (b[0] as String))
		_languages = [[ENGLISH, "English"]]
		_languages.append_array(found)
	return _languages


## True if the app can be shown in the language [param code].
static func has_language(code: String) -> bool:
	for entry: Array in languages():
		if entry[0] == code:
			return true
	return false


## The texts of the language [param code] (key -> text), from its file in [constant TRANSLATIONS];
## empty if there is none, or it cannot be read. Only text values are kept.
static func read_translation(code: String) -> Dictionary:
	if code == ENGLISH or code.contains("/") or code.contains("\\") or code.contains(".."):
		return {}
	var path := TRANSLATIONS.path_join(code + ".json")
	if not FileAccess.file_exists(path):
		return {}
	var data: Variant = _parse_translation(FileAccess.get_file_as_string(path))
	if not data is Dictionary:
		Log.error("%s is not a JSON object, so it was ignored" % path)
		return {}
	var table := {}
	for key: Variant in (data as Dictionary).keys():
		if key is String and data[key] is String:
			table[key] = data[key]
	return table


## Shows the app in the language [param code] from now on (English for a code there is no file
## for). Text that is already on the screen keeps its old language until it is made again.
static func use_language(code: String) -> void:
	_translation = read_translation(code) if has_language(code) else {}
	_language = code if not _translation.is_empty() else ENGLISH
	# Godot picks the fallback fonts (for Chinese, Japanese and Korean characters, and the shapes the
	# Chinese characters take: simplified or traditional) by the locale, among
	# other things.
	TranslationServer.set_locale(_language)


## The language in use (a code such as "en", "zh_CN" or "ja").
static func language() -> String:
	return _language


## The language to use for the setting [param chosen] ([member AppSettings.language]): itself if
## the app has it, else the one that best fits Steam's language (when the app is on Steam), else
## the first of the user's languages that the app has ([method best_of]): [param theirs], best
## first (the tests give one), else the system's.
static func resolve(chosen: String, theirs: PackedStringArray = OS.get_preferred_locales()) -> String:
	if chosen != "" and has_language(chosen):
		return chosen
	var from_steam := steam_locale(SteamService.current().game_language() if SteamService.current() != null else "")
	if from_steam != "":
		return best_language(from_steam)
	# (The system's list is new in Godot 4.8: Windows and macOS give every language the user reads,
	# other systems just the one. An empty list: the system's one.)
	return best_of(theirs if not theirs.is_empty() else PackedStringArray([OS.get_locale()]))


## The language the app has for the first of [param locales] that it has one for (see
## [method best_language]), or English if it has none. Someone who reads Italian first and
## Japanese second gets Japanese, which the app has, rather than English. Where Chinese, Japanese
## and Korean cannot be drawn ([member draws_cjk]), they are passed over: chosen on the Settings
## page they show as boxes, but they are never picked for someone who has not asked for them.
static func best_of(locales: PackedStringArray) -> String:
	for locale: String in locales:
		var found := best_language(locale)
		if not draws_cjk and found.get_slice("_", 0) in ["zh", "ja", "ko"]:
			continue
		if found != ENGLISH or locale.replace("-", "_").get_slice("_", 0).to_lower() == ENGLISH:
			return found
	return ENGLISH


## The language the app has that best fits the locale [param locale] ("ja_JP", "zh_Hans_CN",
## "pt-BR"...), or English. Chinese follows the locale's script (Hant or Hans) or, without one,
## its region: Taiwan, Hong Kong and Macau get Traditional Chinese (zh_TW), everywhere else
## Simplified (zh_CN), and neither is ever given the other's translation ("zh-Hans-HK" is
## simplified characters); a translation made for the very place, in the same characters
## (zh_HK, say), comes first. Android writes the script last, after a '#' ("zh_TW_#Hant").
static func best_language(locale: String) -> String:
	var parts := locale.replace("-", "_").replace("#", "").split("_", false)
	if parts.is_empty():
		return ENGLISH
	var lang := parts[0].to_lower()
	# The region: the last part that is not a script (four letters: "Hans", "Hant", "Latn"...).
	var region := ""
	var script := ""
	for part: String in parts.slice(1):
		if part.length() != 4 or part.is_valid_int():
			region = part.to_upper()
		else:
			script = part.to_upper()
	var whole := lang + ("_" + region if region != "" else "")
	if lang == "zh":
		# The script, where there is one, says which characters; else the region does.
		var traditional_region := region in ["TW", "HK", "MO"]
		var traditional := script == "HANT" or (script != "HANS" and traditional_region)
		if region != "" and traditional == traditional_region and has_language(whole):
			return whole
		var wanted := "zh_TW" if traditional else "zh_CN"
		return wanted if has_language(wanted) else ENGLISH
	if has_language(whole):
		return whole
	if has_language(lang):
		return lang
	for entry: Array in languages():
		if (entry[0] as String).split("_")[0] == lang:
			return entry[0]
	return ENGLISH


## Steam's name for a language ("schinese", "japanese"...) as a locale, or "" for one it does not
## know (see the Steamworks list of API language codes).
static func steam_locale(steam_language: String) -> String:
	const STEAM := {"english": "en", "schinese": "zh_CN", "tchinese": "zh_TW", "japanese": "ja", "koreana": "ko",
		"french": "fr", "german": "de", "spanish": "es", "latam": "es_419", "brazilian": "pt_BR",
		"portuguese": "pt", "russian": "ru", "italian": "it", "polish": "pl", "turkish": "tr", "ukrainian": "uk",
		"thai": "th", "vietnamese": "vi", "dutch": "nl", "swedish": "sv", "danish": "da", "finnish": "fi",
		"norwegian": "nb", "czech": "cs", "hungarian": "hu", "romanian": "ro", "greek": "el", "bulgarian": "bg",
		"indonesian": "id", "arabic": "ar"}
	return STEAM.get(steam_language.to_lower(), "")


## The menu name of a dance move. Built-in moves can be renamed with "move.<id>"; a
## character's own dances keep the name from its character.json.
static func move_name(move: DanceMove) -> String:
	if move.clip != "":
		return move.display_name
	return text("move." + move.id, {}, move.display_name)


## Replaces every renamed label at once (BuddyConfig calls this after reading the files).
static func set_overrides(overrides: Dictionary) -> void:
	_overrides = {}
	for key: Variant in overrides.keys():
		if key is String and overrides[key] is String:
			_overrides[key] = overrides[key]


## The labels renamed so far: key -> text.
static func overrides() -> Dictionary:
	return _overrides.duplicate()


## Every label that can be renamed, as [code][key, default text][/code] pairs, sorted by key.
## This is [constant DEFAULTS] plus one "move.<id>" entry for every built-in dance move.
static func entries() -> Array:
	var list: Array = []
	for key: String in DEFAULTS.keys():
		list.append([key, DEFAULTS[key]])
	for move in Moves.all():
		list.append(["move." + move.id, move.display_name])
	list.sort_custom(func(a: Array, b: Array) -> bool: return (a[0] as String) < (b[0] as String))
	return list


## The default text of [param key] ("" for a key nobody knows).
static func default_text(key: String) -> String:
	if DEFAULTS.has(key):
		return DEFAULTS[key]
	if key.begins_with("move."):
		var move := Moves.find(key.trim_prefix("move."))
		if move != null:
			return move.display_name
	return ""
