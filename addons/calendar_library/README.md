# Calendar library

The calendar of the Reminders window (`ui/reminders_view.gd`) is laid out by this library: the
weeks of a month, the names of the days, and dates put into words (`app/reminder_text.gd`).

- From: https://github.com/peterhoglund/calendar-library (commit `dacf9e5`, 6 March 2026)
- Licence: MIT, (c) 2024 peterhoglund (see `LICENSE.txt`)
- Taken: `calendar.gd` and `calendar_locale.gd`, as they are but for the change below.

## The one change

The three places that work out a weekday (`Calendar.get_weekday()`, `Calendar.Date.get_weekday()`
and `Calendar._get_shifted_weekday()`) ended with `... % 7`. In GDScript `%` keeps the sign of a
negative number, so in the first years of a century (1900 to 1914, 2000 to 2014, 2100 to 2114...)
they gave a weekday below zero, and the month was laid out wrong. They now end with
`posmod(..., 7)`. `tests/run_tests.gd` checks every month from 1900 to 2199 against the app's
own calendar arithmetic (which is checked against Godot's).
