# PAO on YouTube

What goes up with the film. `make.py pao all` makes the two files:

    film/.build/pao/pao.mp4         the film: 1920 x 1080, 24 frames a second, 50 seconds
    film/.build/pao/thumbnail.png   the thumbnail: 1280 x 720

The film is already in the form YouTube asks for (H.264, yuv420p, AAC at 48 kHz, -14 LUFS,
the index at the front), so YouTube takes it as it is and does not have to guess.

## Title

    PAO: 5,000 Years Above Earth | A Wordless Animated Short

A title that says more about what happens, if the first does not find its viewers:

    A Starving Panda Wakes on the Moon After 5,000 Years | PAO

## Description

Paste this as it is:

    Five thousand years after the last people left the Moon, a cryo-pod runs out of power and
    a giant panda wakes up alone, inside a glass dome that is slowly losing its air. He is
    starving. Every stalk of bamboo has turned to stone. Then, high in a dead tree, a light
    comes on.

    PAO is a 50-second animated short with no words: one small panda, one last seed, and the
    long way home. Watch it with the sound on, and listen for the silence.

    How it was made: Claude, Anthropic's AI model, wrote this film as code. The story, every
    shot, the sets, the lighting and the sound are scripts; the sets are modelled with Forma
    and every frame is rendered with Blender. Pao is the panda from the desk-pet app Buddy
    Studio Desktop, the same model the app draws him from; his design follows a reference
    picture made with an AI image generator. The music and sounds are made by code from simple
    waves and noise. No AI image, video, music or voice generator made any frame or sound of
    the film.

## Tags

    animated short film, panda, sci-fi animation, 3D animation, no dialogue,
    wordless short film, moon, space, Earth from space, cute panda, PAO, Blender

## Settings

- **Category:** Film and Animation.
- **Language:** none is spoken. Set the video's language to English so the title and the
  description are matched to it.
- **Altered or synthetic content:** YouTube asks this of realistic footage that could be taken
  for real people, places or events. PAO is plainly a cartoon, so the answer is no; the
  description says how it was made.
- **Made for kids:** this is your choice. Nothing in the film is unsuitable for children, but
  marking it as made for kids turns off comments and some other features.
- **End screen:** none over the last five seconds. The title is up then, and the last frame is
  the film's poster. Put links in the description or a pinned comment.

## Thumbnail

`thumbnail.png` is a frame from the shot "earth" at 0.75 seconds in (film.py THUMBNAIL): his
face in the helmet, the Earth in the glass, the seed at his chest. It has no words on it.

If YouTube's thumbnail test is open to you, try it against the film's last frame, without the
title (`make.py pao thumb` with THUMBNAIL set to `dict(shot="leap", t=3.7)`): the panda in mid
leap across the face of the Earth.
