---
title: 'New pain: two sentences at once (50 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'Some tasks take two sentences. For example: "do these two sentences use the

    word bank in the same sense?"


    We join them into one sequence: CLS, sentence A, SEP, sentence B, SEP. SEP

    means separator. It marks where each sentence ends.


    We add one more list, called token type ids. It marks every token with a 0 if

    it belongs to sentence A, and a 1 if it belongs to sentence B.'
  show: 'Two sentences, A and B, side by side.


    They join into one row: [CLS], A tokens, [SEP], B tokens, [SEP]. Below, a "token_type_ids"
    row appears: 0s under A (blue), 1s under B (orange).'
  notes: Use "Tom walks to the bank." and "The bank gave Tom a loan." from the notebook.
pace: null
---
