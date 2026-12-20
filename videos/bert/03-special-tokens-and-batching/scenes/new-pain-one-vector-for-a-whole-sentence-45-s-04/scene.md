---
title: 'New pain: one vector for a whole sentence (45 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'Next problem. Say you want to classify a sentence: positive or negative. You

    need one vector for the whole sentence. But the model gives you one vector per

    token. Which one do you pick?


    BERT''s answer: add a new token at the very start of every input, called CLS,

    for classification. It is not a real word, so the model is free to use it to

    collect information from all the other tokens. And since it always sits in the

    same place, it is easy to find.'
  show: 'A token row, each token with its own vector below it.


    A question mark over the row: "which vector is the sentence?" A new [CLS] box
    slides in at the start. Arrows from every token flow into it. The [CLS] vector
    is lifted out and sent to a "classifier" box.'
  notes: ''
pace: null
---
