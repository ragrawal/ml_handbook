---
title: 'It breaks again: the model may read the filler (40 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'But there is a catch. PAD is not a word. The model should not treat it like

    one.


    So every batch carries a second matrix, the same shape: the attention mask.

    It has a 1 for every real token and a 0 for every PAD. The model uses it to

    skip the filler. In the next video we will see exactly how.'
  show: 'The padded matrix.


    Below it, a second matrix of the same shape appears: teal 1s for real tokens,
    red 0s for [PAD]. A model arrow reads across and skips the red cells. Label: "attention
    mask".


    One short line, "next video: how it uses the mask".'
  notes: ''
pace: null
---
