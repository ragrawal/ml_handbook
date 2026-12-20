# Video 3 of 3: Making tokens fit a model

> **How to read this file.** A line `## Scene N: ...` starts a scene. A scene is cut into **blocks**, each with a heading
> `### Block N: title`. Inside a block there are three kinds of text:
> - `@manim ...` (plus the indented lines under it): a **cue**, what the viewer sees. No labels, one beat per cue.
> - `@note ...`: a **side note** for whoever builds the scene (data to use, "illustrative", things to check). It is not shown.
> - Every other line: **what you say**.
>
> The cues and notes of a block go with the words of that block. A scene with no block headings is one block. Text before the
> first scene, and the sections marked "not spoken", are notes. Print a scene block by block:
> `uv run python tools/script.py blocks <video> <scene>`. Only the words: `... spoken ...`. Only the cues: `... cues ...`.

## About this video (not spoken)

Series: build a small BERT from scratch. Chapter 6 (tokenizer), part 3.
One question: what does a model need besides the pieces?
The "aha": every special token exists to solve one specific problem.
Length: about 6 minutes, about 900 spoken words. Times are rough.
Notebook link in the description. No code on screen.

Skeleton: pain -> try -> it breaks -> idea (repeated) -> payoff and hook.
Order follows the problems, not the notebook: batch first because it is the
most concrete, then each special token as the next problem appears.

Follow `resources/video/bert/README.md` for colours, objects and technical rules. Target length: about 6 minutes. Idea in one line: each special token arrives because a problem just
appeared on screen. Show the problem first, then the token. All ids, counts and matrices come from the notebook's
code, not typed by hand.

## Scene 1: Recap and the pain (40 s)

@manim Start on the last frame of video 2: the ragged rows.
@manim Three token rows with different lengths (6, 5 and 12 are placeholders: use the notebook's batch). A yellow
  rectangle outline tries to wrap them and does not fit. A label: "a model reads a rectangle".

Last time we built a tokenizer. It cuts any text into pieces and gives each
piece an id.

So we are done? Not quite. Feed the output to a model and you hit a wall. A
model does not read one list of ids. It reads a rectangle of numbers, a whole
batch of sentences at once.

Look at three sentences. One has 6 tokens. One has 5. One has 12. Stack them
up and they do not make a rectangle.

## Scene 2: First try: stack them (50 s)

@manim The same three rows.
@manim Grey [PAD] boxes fill the short rows to the right until all rows match. The longest row gets a red vertical cut
  line. The part past the line fades out. In one case the cut falls through a word's pieces, to show "it can even
  cut a word in half".
@manim Show "max length" as a bracket along the top.

The fix is simple. Pick a length, and fill every short sentence with a filler
token until it matches. That token is called PAD. A sentence that is too long
gets cut at that length. That is called truncation.

Two things to watch. Truncation works on tokens, not words, so it can even cut
a word in half. And the length is a trade-off: too small and we cut real
words, too large and we waste compute on padding.

## Scene 3: It breaks again: the model may read the filler (40 s)

@manim The padded matrix.
@manim Below it, a second matrix of the same shape appears: teal 1s for real tokens, red 0s for [PAD]. A model arrow
  reads across and skips the red cells. Label: "attention mask".
@manim One short line, "next video: how it uses the mask".

But there is a catch. PAD is not a word. The model should not treat it like
one.

So every batch carries a second matrix, the same shape: the attention mask.
It has a 1 for every real token and a 0 for every PAD. The model uses it to
skip the filler. In the next video we will see exactly how.

## Scene 4: New pain: one vector for a whole sentence (45 s)

@manim A token row, each token with its own vector below it.
@manim A question mark over the row: "which vector is the sentence?" A new [CLS] box slides in at the start. Arrows
  from every token flow into it. The [CLS] vector is lifted out and sent to a "classifier" box.

Next problem. Say you want to classify a sentence: positive or negative. You
need one vector for the whole sentence. But the model gives you one vector per
token. Which one do you pick?

BERT's answer: add a new token at the very start of every input, called CLS,
for classification. It is not a real word, so the model is free to use it to
collect information from all the other tokens. And since it always sits in the
same place, it is easy to find.

## Scene 5: New pain: two sentences at once (50 s)

@manim Two sentences, A and B, side by side.
@manim They join into one row: [CLS], A tokens, [SEP], B tokens, [SEP]. Below, a "token_type_ids" row appears: 0s under
  A (blue), 1s under B (orange).
@note Use "Tom walks to the bank." and "The bank gave Tom a loan." from the notebook.

Some tasks take two sentences. For example: "do these two sentences use the
word bank in the same sense?"

We join them into one sequence: CLS, sentence A, SEP, sentence B, SEP. SEP
means separator. It marks where each sentence ends.

We add one more list, called token type ids. It marks every token with a 0 if
it belongs to sentence A, and a 1 if it belongs to sentence B.

## Scene 6: New pain: training by hiding words (40 s)

@manim A sentence row.
@manim One token is covered by a [MASK] box. A yellow "?" above it, and the model's guess appears as a faded word.
  Caption: "to train, hide a word and guess it".

The last one is for training. To train a masked language model, we hide some
words in a sentence and ask the model to guess them. The hidden words are
replaced with a token called MASK.

We do not use it today. But the vocabulary is frozen once the model is
trained, so MASK has to be there from the start. I will show why it matters
in the video after next.

## Scene 7: The idea: one token, one problem (30 s)

@manim Five cards: [PAD] 0, [UNK] 1, [CLS] 2, [SEP] 3, [MASK] 4.
@manim Each card appears next to its problem as I name it (lengths differ; unseen character; one summary vector; where
  a sentence ends; hide a word). Then the five cards slide to the left edge of a vocabulary list. The real pieces
  fill in after them.
@note These ids are the notebook's. Real BERT's are different, so put "our ids" in a small caption.

Let's line them up, with the one we already met.
- UNK: a character we have never seen.
- PAD: sentences have different lengths.
- CLS: we need one vector for the whole input.
- SEP: where does a sentence end?
- MASK: we hide a word to train.

None of these are in raw text. Each one exists to solve exactly one problem.
That is why I put them at the start of the vocabulary, with small, fixed ids.

## Scene 8: In the real world (30 s)

@manim Three small cards.
@manim "ships with the model", "BERT: about 30,000 pieces", "GPT: bytes, nothing unknown". They appear one by one and
  fade.

In practice you rarely train your own tokenizer. Every pre-trained model
ships with the one it was trained on, and you must use that one, because the
model's table of vectors is tied to its ids.

BERT has about 30,000 pieces. GPT works on bytes, so nothing is ever unknown.
The code for every step, and a comparison with the Hugging Face library, is in
the notebook linked below.

## Scene 9: Payoff and hook (45 s)

@manim Three lists leave a tokenizer box: input ids, token type ids, attention mask.
@manim They move to the right and become the input of a blank box labelled "next video". Then two sentences appear:
  "She sat on the bank of the river." and "She put money in the bank." Both go through the tokenizer. Both "bank"
  boxes show the same id and glow yellow together. A red "same id".
@manim A final card: "Next: self attention". Hold for a beat.

Here is what leaves our tokenizer: three lists. The input ids, the token type
ids and the attention mask. That is exactly what the next video takes in.

One last thing. Remember "bank"?

"She sat on the bank of the river."
"She put money in the bank."

Run both through our tokenizer. Same token. Same id. The tokenizer cannot tell
the two banks apart, and that is not its job.

Making them different is the job of the next video: self attention. See you
there.

## Check before recording (not spoken)

- Scene 1: the 6, 5 and 12 token counts are placeholders. Take them from the
  notebook's batch example (it uses max_length 12 and truncates the third
  sentence).
- Scene 2: the notebook says a common choice is to pad to the longest sentence
  in each batch. Say that if you want to be accurate about practice.
- Scene 4: "positive or negative" is my example, not in the notebook.
- Scene 7: the notebook puts the special tokens first in the vocabulary
  (PAD 0, UNK 1, CLS 2, SEP 3, MASK 4). Real BERT uses other ids. Do not show
  both without saying so.
- Scene 9: run both sentences to confirm "bank" has the same id in each.
- The pre-trained BERT / Hugging Face walkthrough and the table of other
  tokenizers stay in the notebook only.
