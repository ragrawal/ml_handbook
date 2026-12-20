---
title: Payoff and hook (40 s)
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'Let''s look at where we are. "Tom walks to the bank" is now: tom, walk, ##s,

    to, the, bank. Nothing unknown. And "walk" is shared with "walked" and

    "walking".


    We can cut any text into pieces and give each piece an id.


    But a model does not eat sentences. It eats rectangles of numbers. Sentences

    come in different lengths. Some tasks need two sentences at once. And to

    train, we will need to hide words. None of that fits a plain list of ids.


    That is the next video: the special tokens, and how a batch is built.'
  show: '"Tom walks to the bank." becomes the row "tom, walk, ##s, to, the, bank"
    with ids under it.


    A teal check next to "walk": shared with "walked" and "walking". Then three rows
    of different lengths slide in below, and a yellow "?" appears over the ragged
    right edge.


    Hold the final frame: the ragged rows. Video 3 opens on them.'
  notes: ''
pace: null
---
