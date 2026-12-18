# The channel: Unboxing ML

Tagline: **Intuition beyond formulas.**

## What it is

Machine learning ideas, explained so that you could have invented them. Every
video starts with the problem that made the idea necessary, draws the idea, and
only then shows the formula. The code lives in the book notebooks.

## Promise to the viewer

1. Pain first. You see why the idea had to exist.
2. A picture before a formula.
3. You could have invented it. We rebuild it step by step, and watch each
   attempt break.
4. The formula comes last, as one line you already understand.
5. Code is in the notebook, linked in the description. Never on screen.

## Who it is for

People who have done an ML course or used the libraries. They can compute the
answer, but they could not explain why it works. They know a little Python.

## Splash screen

`splash/unboxing_ml_intro.py` plays before every video. A 3D polyhedron unfolds,
locks into a cage, and "UNBOXING ML" appears. About 8.5 seconds. The render
commands are at the top of the file.

Brand colours (splash): background `#070B14`, cyan `#00E5FF`, teal `#1DE9B6`,
gold `#FFD54F`, white text. Font: Montserrat.

The series videos use a different palette (yellow, red, teal, grey), described in
`resources/video/bert/README.md`. Decide whether to move them to the brand colours.

## Recurring ritual

Every video ends with "The formula, last." The formula appears alone on screen,
with each part coloured by the idea it stands for.
