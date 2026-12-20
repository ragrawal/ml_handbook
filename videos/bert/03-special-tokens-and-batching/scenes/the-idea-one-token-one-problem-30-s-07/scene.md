---
title: 'The idea: one token, one problem (30 s)'
class: StudioScene
beats:
- id: beat-01
  title: ''
  say: 'Let''s line them up, with the one we already met.

    - UNK: a character we have never seen.

    - PAD: sentences have different lengths.

    - CLS: we need one vector for the whole input.

    - SEP: where does a sentence end?

    - MASK: we hide a word to train.


    None of these are in raw text. Each one exists to solve exactly one problem.

    That is why I put them at the start of the vocabulary, with small, fixed ids.'
  show: 'Five cards: [PAD] 0, [UNK] 1, [CLS] 2, [SEP] 3, [MASK] 4.


    Each card appears next to its problem as I name it (lengths differ; unseen character;
    one summary vector; where a sentence ends; hide a word). Then the five cards slide
    to the left edge of a vocabulary list. The real pieces fill in after them.'
  notes: These ids are the notebook's. Real BERT's are different, so put "our ids"
    in a small caption.
pace: null
---
