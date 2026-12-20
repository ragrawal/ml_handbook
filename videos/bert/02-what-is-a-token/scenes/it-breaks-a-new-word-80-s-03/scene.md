---
title: 'It breaks: a new word (80 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: "Now try this one: \"Tom walks to the bank.\"\n\nOur sentences have \"walked\"\
    \ and \"walking\". They never have \"walks\". So the\ntokenizer gives the model:\
    \ tom, UNK, to, the, bank.\n\nLook at what happened. \"Walks\" has a clear meaning,\
    \ and a clear link to\n\"walking\". All of it is gone. The model sees a blank.\n\
    \nTwo problems come out of this.\n- Unknown words lose all their information.\n\
    - Known words look unrelated. \"Walked\" and \"walking\" get two different ids,\n\
    \  and nothing says they share a root.\n\nReal text makes it worse. Names, typos,\
    \ numbers and new words never stop\ncoming. A word-level vocabulary on real text\
    \ grows to millions of entries.\nEach entry later becomes a row in a big table\
    \ inside the model. Most of those\nrows are seen so rarely that they never train\
    \ well."
  show: '"Tom walks to the bank." with the vocabulary panel beside it.


    A yellow box moves word by word and lights up each id. On "walks" the box turns
    red and lands on [UNK] with id 1. The row becomes "tom [UNK] to the bank". Then
    "walked" and "walking" appear with their two different ids and a red "unrelated?".


    A ticker of new words scrolls in (names, typos, numbers). A counter climbs to
    "millions". Next to it, a grid of table rows fades from bright to grey, to show
    that most rows are rarely trained.'
  notes: ''
pace: null
---
