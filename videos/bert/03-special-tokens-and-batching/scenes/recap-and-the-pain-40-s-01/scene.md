---
title: Recap and the pain (40 s)
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'Last time we built a tokenizer. It cuts any text into pieces and gives each

    piece an id.


    So we are done? Not quite. Feed the output to a model and you hit a wall. A

    model does not read one list of ids. It reads a rectangle of numbers, a whole

    batch of sentences at once.


    Look at three sentences. One has 6 tokens. One has 5. One has 12. Stack them

    up and they do not make a rectangle.'
  show: 'Start on the last frame of video 2: the ragged rows.


    Three token rows with different lengths (6, 5 and 12 are placeholders: use the
    notebook''s batch). A yellow rectangle outline tries to wrap them and does not
    fit. A label: "a model reads a rectangle".'
  notes: ''
pace: null
---
