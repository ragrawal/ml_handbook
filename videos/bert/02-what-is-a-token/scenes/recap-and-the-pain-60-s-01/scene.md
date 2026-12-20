---
title: Recap and the pain (60 s)
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'Last time we saw that a model needs a vector for every piece of text, and

    that the vector should depend on the sentence around it.


    I kept saying "a vector for every word". Today we ask the question I skipped:

    what is a "word", really? The answer matters, because everything that comes

    after is built on it.


    Let me give these things a name. So far I called them keys. From now on, I

    will call them tokens. And the part that cuts text into tokens, and gives each

    token an integer id, is called a tokenizer. It has two jobs.

    - Encode: text to tokens to ids.

    - Decode: ids back to text.


    Everything in this video is about doing those two jobs well.'
  show: 'Start on the last frame of video 1: "walking", "walks", "?".


    The question dissolves. The word "key" in a corner crossfades into "token". A
    tokenizer box appears in the middle. An arrow labelled "encode" runs from a sentence,
    through the box, to a row of token boxes with ids. A second arrow labelled "decode"
    runs back.'
  notes: Use the sentence "Tom walks to the bank."
pace: null
---
