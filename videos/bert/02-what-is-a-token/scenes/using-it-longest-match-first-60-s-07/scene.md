---
title: 'Using it: longest match first (60 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'Now, how do we split a new word with this vocabulary? Longest match first.

    Start at the beginning of the word. Take the longest piece that is in the

    vocabulary. Then continue from where it ended.


    Take "painter". We never saw it. But "paint" is a piece, and "##er" is a

    piece. So: paint, ##er. The meaning survives.


    And "walks" is now "walk", "##s", not UNK.


    It follows counts, not grammar. "Dances" becomes "danc" plus "##es", simply

    because "danc" was shared by "danced" and "dancing". And if a character never

    appeared in our text, like the "i with two dots" in "naive", no piece

    matches, and the whole word still becomes UNK. It is rare now, but it is not

    gone.'
  show: '"painter" as letter boxes.


    A yellow bracket covers the whole word, then shrinks one letter at a time. Each
    try is listed with "no". At "paint" it turns teal and says "found". The bracket
    moves on to "er", which becomes "##er". The result row reads "paint ##er".


    "walks" becomes "walk ##s". "dances" becomes "danc ##es" with a grey note: "follows
    counts, not grammar".


    "naive" with the accent. Every try for the accented character fails. The whole
    word turns into a red [UNK].'
  notes: ''
pace: null
---
