---
title: 'The idea: let the data pick the pieces (70 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'But how do we choose the pieces? We could write rules by hand, but language
    is

    too messy. So let the data tell us.


    Here is the intuition. If two pieces keep showing up side by side, they

    probably belong together.


    Start with every word split into characters. Count every pair of neighbouring

    pieces. Take the most frequent pair and merge it into one new piece. Then

    repeat.


    Watch four words: walked, walking, jumped, jumping. The letters "w" and "a"

    sit together most often, so they merge into "wa". Then "wal". Then "walk".

    Endings that repeat across words, like "ed" and "ing", become pieces of their

    own.


    After many merges, frequent words are single tokens, and common endings are

    tokens too. This method is called Byte Pair Encoding, or BPE.


    One bit of notation, which BERT uses. A piece that continues a word gets two

    hashes in front. So "ing" at the start of a word is different from "##ing" at

    the end of one.


    You stop when you reach the vocabulary size you chose. BERT uses about

    30,000.'
  show: 'Four words as character boxes with counts: walked, walking, jumped, jumping.


    A panel on the right counts the top three pairs. The winning pair turns yellow
    in every word, then merges into one box. Repeat a few times slowly, then speed
    up. A "new pieces" list grows: wa, wal, walk, ##ed, ##ing.


    "ing" and "##ing" side by side, with a note: "## means this piece continues a
    word".


    A counter "stop at the size you choose, BERT: about 30,000".'
  notes: Confirm the merge order against the notebook run.
pace: null
---
