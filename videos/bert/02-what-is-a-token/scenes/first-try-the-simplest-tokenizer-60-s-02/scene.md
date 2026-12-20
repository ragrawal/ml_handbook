---
title: 'First try: the simplest tokenizer (60 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: "Let's build the simplest one we can. Three steps.\n- Clean up: lowercase the\
    \ text and remove punctuation, so that \"The\" and\n  \"the\" are the same.\n\
    - Split on spaces.\n- Look every word up in a list, called a vocabulary, and write\
    \ down its id.\n\nI build the vocabulary from a small set of 48 short sentences.\n\
    \nWhat if we meet a word that was never in those sentences? We cannot invent an\n\
    id, because the model has never seen it. So we keep one special token for\nthis\
    \ case: UNKNOWN, or UNK. Every word we do not know becomes UNK.\n\nRound trip\
    \ works. Text to ids, ids back to text."
  show: 'Three cards in a row: "clean up", "split on spaces", "look up".


    A sentence passes through the three cards. On the right, a vocabulary panel (word
    and id). The first two rows are [PAD] 0 and [UNK] 1. A grey caption: "built from
    48 sentences".


    Show only the first few vocabulary rows, then scroll.'
  notes: ''
pace: null
---
