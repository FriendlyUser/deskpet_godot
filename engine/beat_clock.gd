class_name BeatClock
## The shared musical clock. Every mate reads the beat from the same clock, so they all
## stay in time with each other.
##
## A "beat" is one count of the music. At 120 BPM (beats per minute) there are two beats
## every second. [method beat] keeps counting up for as long as the app runs; changing the
## tempo carries on from the current beat instead of jumping.

## Optional replacement for the real clock, used by tests and tools to control time.
## When set, it must return the time in seconds as a float.
var time_source: Callable = Callable()

var _bpm := 120.0
var _base_beat := 0.0
var _base_time := 0.0


## The time in seconds since the app started (or from [member time_source], if set).
func seconds() -> float:
	if time_source.is_valid():
		return float(time_source.call())
	return Time.get_ticks_usec() / 1000000.0


## The current tempo in beats per minute.
func get_bpm() -> float:
	return _bpm


## Changes the tempo. The beat count carries on smoothly from where it is.
## The tempo is kept between 40 and 240 BPM.
func set_bpm(value: float) -> void:
	var now := seconds()
	_base_beat = _beat_at(now)
	_base_time = now
	_bpm = clampf(value, 40.0, 240.0)


## The current beat, counting up for as long as the app runs. 3.5 means "half way
## between the fourth and fifth beats" (counting from 0).
func beat() -> float:
	return _beat_at(seconds())


func _beat_at(now: float) -> float:
	return _base_beat + (now - _base_time) * _bpm / 60.0
