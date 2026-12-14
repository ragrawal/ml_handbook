# Manim prompt: Video 3, making tokens fit a model

Follow `video/bert/README.md` for colours, objects and technical rules. Scene
numbers match `transcript.txt`. Target length: about 6 minutes.

Idea in one line: each special token arrives because a problem just appeared
on screen. Show the problem first, then the token.

All ids, counts and matrices come from the notebook's code, not typed by hand.

## Scene 1. Recap and the pain
**On screen:** start on the last frame of video 2: the ragged rows.
**Animation:** three token rows with different lengths (6, 5 and 12 are
placeholders: use the notebook's batch). A yellow rectangle outline tries to
wrap them and does not fit. A label: "a model reads a rectangle".

## Scene 2. First try: stack them
**On screen:** the same three rows.
**Animation:** grey [PAD] boxes fill the short rows to the right until all
rows match. The longest row gets a red vertical cut line. The part past the
line fades out. In one case the cut falls through a word's pieces, to show
"it can even cut a word in half".
**Detail:** show "max length" as a bracket along the top.

## Scene 3. It breaks again: the model may read the filler
**On screen:** the padded matrix.
**Animation:** below it, a second matrix of the same shape appears: teal 1s for
real tokens, red 0s for [PAD]. A model arrow reads across and skips the red
cells. Label: "attention mask".
**Note:** one short line, "next video: how it uses the mask".

## Scene 4. New pain: one vector for a whole sentence
**On screen:** a token row, each token with its own vector below it.
**Animation:** a question mark over the row: "which vector is the sentence?"
A new [CLS] box slides in at the start. Arrows from every token flow into
it. The [CLS] vector is lifted out and sent to a "classifier" box.

## Scene 5. New pain: two sentences at once
**On screen:** two sentences, A and B, side by side.
**Animation:** they join into one row: [CLS], A tokens, [SEP], B tokens,
[SEP]. Below, a "token_type_ids" row appears: 0s under A (blue), 1s under B
(orange).
**Detail:** use "Tom walks to the bank." and "The bank gave Tom a loan." from
the notebook.

## Scene 6. New pain: training by hiding words
**On screen:** a sentence row.
**Animation:** one token is covered by a [MASK] box. A yellow "?" above it,
and the model's guess appears as a faded word. Caption: "to train, hide a word
and guess it".

## Scene 7. The idea: one token, one problem
**On screen:** five cards: [PAD] 0, [UNK] 1, [CLS] 2, [SEP] 3, [MASK] 4.
**Animation:** each card appears next to its problem as I name it (lengths
differ; unseen character; one summary vector; where a sentence ends; hide a
word). Then the five cards slide to the left edge of a vocabulary list. The
real pieces fill in after them.
**Note:** these ids are the notebook's. Real BERT's are different, so put
"our ids" in a small caption.

## Scene 8. In the real world
**On screen:** three small cards.
**Animation:** "ships with the model", "BERT: about 30,000 pieces", "GPT:
bytes, nothing unknown". They appear one by one and fade.

## Scene 9. Payoff and hook
**On screen:** three lists leave a tokenizer box: input ids, token type ids,
attention mask.
**Animation:** they move to the right and become the input of a blank box
labelled "next video". Then two sentences appear: "She sat on the bank of the
river." and "She put money in the bank." Both go through the tokenizer. Both
"bank" boxes show the same id and glow yellow together. A red "same id".
**Final card:** "Next: self attention". Hold for a beat.
