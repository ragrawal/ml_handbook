---
title: 'First try: stack them (50 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'The fix is simple. Pick a length, and fill every short sentence with a filler

    token until it matches. That token is called PAD. A sentence that is too long

    gets cut at that length. That is called truncation.


    Two things to watch. Truncation works on tokens, not words, so it can even cut

    a word in half. And the length is a trade-off: too small and we cut real

    words, too large and we waste compute on padding.'
  show: 'The same three rows.


    Grey [PAD] boxes fill the short rows to the right until all rows match. The longest
    row gets a red vertical cut line. The part past the line fades out. In one case
    the cut falls through a word''s pieces, to show "it can even cut a word in half".


    Show "max length" as a bracket along the top.'
  notes: ''
pace: null
---
