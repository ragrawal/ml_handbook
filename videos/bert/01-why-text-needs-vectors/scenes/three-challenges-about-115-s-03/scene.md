---
title: Three challenges (about 115 s)
class: Challenges
beats:
- id: beat-01
  title: The idea has problems
  say: While representing words as vector is a great idea, as we think about sentences
    and paragraphs, there are few challenges.
  show: 'Caption: "A great idea. Three problems." The three problems appear as a row
    of grey labels along the top, one by one, as they are said: "1 Scale", "2 Learning
    the vectors", "3 One word, many meanings". The first is highlighted yellow when
    the next block starts.'
  notes: The row on screen is the map for the rest of the video. Keep it along the
    top, so it never collides with the pictures. The problem being discussed is yellow.
- id: beat-02
  title: Scale
  say: First, scale. English has more than five hundred thousand words, and many words
    come in variations, such as run, running, runs and so on. Does it make sense to
    create a vector for each of them? Probably not.
  show: 'The number "500,000+" in red, with "words" under it. Under it, four forms
    of one word appear in a row: run, running, runs, runner. A red question mark:
    "A vector for each?"


    The forms fade except "run". Caption: "Probably not."'
  notes: '"500,000+" is the figure the author gave for English. Illustrative; do not
    claim a source on screen.'
- id: beat-03
  title: Cut text into pieces
  say: In the next video, we will see how tokenization solves this problem by cutting
    sentences into small pieces of known tokens. Tokenization is the first step towards
    leveraging textual data in our models.
  show: 'The sentence "i like ultrarunning" appears as plain text. Boxes then draw
    around the pieces, one at a time, left to right, splitting words where needed.
    Each piece is a rounded box; the ones that continue a word carry a `##` in front,
    in teal. Caption: "Cut text into pieces from a fixed list: tokenization."'
  notes: 'Example sentence: "I like ultrarunning" -> i, like, ultra, ##run, ##ning.
    Checked with a WordPiece tokenizer (uncased) on the vocabulary file of all-mpnet-base-v2,
    which is essentially BERT''s. Not yet checked with `bert-base-uncased` itself.
    "running" and "runners" are single tokens in that vocabulary, so "I like running"
    would show no split. A word like "ultrarunning" is needed to show one. The pieces
    on screen must be exactly the tokenizer''s output.


    NEW SPOKEN TEXT: the sentence about the example. Cut it if the example is dropped.'
- id: beat-04
  title: Learning the vectors
  say: Second is how do we learn vector representation of words. For small set of
    tokens, we can potentially hand pick vector positions. But this is not possible
    for thousands of words. Hence we need a way to learn these vector representation
    of words.  A lot of NLP research in the last decade has focused on this problem.
    Models like Word2Vec laid the foundation for this work.
  show: 'The four vectors of scene 2 block 7 appear again on the plane, but now with
    a red question mark on each tip and the caption "Who decides where each one goes?"


    A small grey tag appears at the side: "Word2Vec" (a name only, no diagram).'
  notes: Say once that the earlier positions were made up. Word2Vec is a name to remember,
    not something we explain in this video.
- id: beat-05
  title: One word, many meanings
  say: Lastly the same word can have different meaning in different context. For instance,
    consider the setence "I was sitting near the river bank" and "I deposited money
    in the bank". The word "bank" is in both, but it means very different things and
    so it's vector representation should be also different. This is the foundation
    of modern language models.
  show: 'Caption: "One word, one vector?" The 2-D plane (x and y axes) appears with
    one arrow, "bank", pointing up and to the right (about 45 degrees), in yellow.
    This is the starting vector: one "bank", no sentence yet.


    The first sentence, "I was sitting near the river bank", fades in at the bottom
    left. Its "bank" is blue. A blue copy of the "bank" arrow leaves the starting
    vector and turns towards the y-axis (steep, about 80 degrees). The yellow starting
    vector stays, dimmed.


    The second sentence, "I deposited money in the bank", fades in at the bottom right.
    Its "bank" is pink. A pink copy leaves the starting vector and turns the other
    way, towards the x-axis (flat, about 10 degrees). Both sentences, the blue vector
    and the pink vector are on screen together. Two colours mean two different vectors,
    one per sentence.


    Caption in teal: "The sentence decides."'
  notes: 'The angles and the colours are illustrative. Nothing here is computed from
    a model. The point is that the same word gets a different vector in each sentence.


    Each copy turns slowly (about 2 s). The turn starts when its sentence appears,
    not before. Keep both sentences on screen to the end of the block.'
- id: beat-06
  title: The hook to the next video
  say: 'We will take these one at a time. And we start with the first: before we can
    give a word a vector, what exactly do we cut text into?'
  show: Caption fades. Only the row of three problems remains, with "1 Scale" in yellow.
    Then it fades to the question "What do we cut text into?", which is also the first
    frame of video 2.
  notes: NEW SPOKEN TEXT, the whole block. The old draft ended with no pointer to
    video 2. Keep the last frame the same as the first frame of `02-what-is-a-token`.
pace: null
---
