# Video 2 of 3: What should a token be?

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

Series: build a small BERT from scratch. Chapter 6 (tokenizer), part 2.
One question: what do we cut text into?
The "aha": words are too big and characters are too small, so let the data
pick the pieces.
Length: about 9 minutes, about 1,300 spoken words. Times are rough.
Notebook link in the description. No code on screen.

Skeleton: pain -> try -> it breaks -> idea (repeated) -> payoff and hook.

Follow `resources/video/bert/README.md` for colours, objects and technical rules. Target length: about 9 minutes. Idea in one line: every choice of piece size breaks in a way you can
see. Then BPE finds the middle by counting pairs. All ids, counts and vocabulary sizes come from the notebook's code,
not typed by hand.

## Scene 1: Recap and the pain (60 s)

@manim Start on the last frame of video 1: "walking", "walks", "?".
@manim The question dissolves. The word "key" in a corner crossfades into "token". A tokenizer box appears in the
  middle. An arrow labelled "encode" runs from a sentence, through the box, to a row of token boxes with ids. A
  second arrow labelled "decode" runs back.
@note Use the sentence "Tom walks to the bank."

Last time we saw that a model needs a vector for every piece of text, and
that the vector should depend on the sentence around it.

I kept saying "a vector for every word". Today we ask the question I skipped:
what is a "word", really? The answer matters, because everything that comes
after is built on it.

Let me give these things a name. So far I called them keys. From now on, I
will call them tokens. And the part that cuts text into tokens, and gives each
token an integer id, is called a tokenizer. It has two jobs.
- Encode: text to tokens to ids.
- Decode: ids back to text.

Everything in this video is about doing those two jobs well.

## Scene 2: First try: the simplest tokenizer (60 s)

@manim Three cards in a row: "clean up", "split on spaces", "look up".
@manim A sentence passes through the three cards. On the right, a vocabulary panel (word and id). The first two rows
  are [PAD] 0 and [UNK] 1. A grey caption: "built from 48 sentences".
@manim Show only the first few vocabulary rows, then scroll.

Let's build the simplest one we can. Three steps.
- Clean up: lowercase the text and remove punctuation, so that "The" and
  "the" are the same.
- Split on spaces.
- Look every word up in a list, called a vocabulary, and write down its id.

I build the vocabulary from a small set of 48 short sentences.

What if we meet a word that was never in those sentences? We cannot invent an
id, because the model has never seen it. So we keep one special token for
this case: UNKNOWN, or UNK. Every word we do not know becomes UNK.

Round trip works. Text to ids, ids back to text.

## Scene 3: It breaks: a new word (80 s)

@manim "Tom walks to the bank." with the vocabulary panel beside it.
@manim A yellow box moves word by word and lights up each id. On "walks" the box turns red and lands on [UNK] with id
  1. The row becomes "tom [UNK] to the bank". Then "walked" and "walking" appear with their two different ids and
  a red "unrelated?".
@manim A ticker of new words scrolls in (names, typos, numbers). A counter climbs to "millions". Next to it, a grid of
  table rows fades from bright to grey, to show that most rows are rarely trained.

Now try this one: "Tom walks to the bank."

Our sentences have "walked" and "walking". They never have "walks". So the
tokenizer gives the model: tom, UNK, to, the, bank.

Look at what happened. "Walks" has a clear meaning, and a clear link to
"walking". All of it is gone. The model sees a blank.

Two problems come out of this.
- Unknown words lose all their information.
- Known words look unrelated. "Walked" and "walking" get two different ids,
  and nothing says they share a root.

Real text makes it worse. Names, typos, numbers and new words never stop
coming. A word-level vocabulary on real text grows to millions of entries.
Each entry later becomes a row in a big table inside the model. Most of those
rows are seen so rarely that they never train well.

## Scene 4: The idea: break it into pieces we know (40 s)

@manim Three option cards: "map to [UNK]", "add to the vocabulary", "break into known pieces".
@manim The first two get a red cross, one after the other. The third glows teal. "walks" splits into "walk" and "##s".

So what can we do with a new word? Three options.
- One: map it to UNK. Safe, but we lose the information.
- Two: add it to the vocabulary. But the model is already trained. A new id
  would point to a row nobody has trained, so it would be random.
- Three: break it into pieces we already know. "Walks" is "walk" plus "s".

Option three is the one worth building. The question is: how small should the
pieces be?

## Scene 5: The other extreme: characters (50 s)

@manim "walks" turned into w, a, l, k, s boxes.
@manim Two bars appear, a short one for word tokens and a long one for character tokens, using the notebook's averages
  (about 6.5 and 31.0 per sentence). A "5x" label. Then a square grid grows from 1 x 1 to 5 x 5 with "5x longer =
  about 25x work".
@manim A slider labelled "piece size" from "characters" to "words". A yellow marker lands in the middle on "subwords".

Let's try the smallest pieces possible: single characters.

The vocabulary becomes tiny, a few dozen symbols. And nothing is ever unknown,
because you can spell anything.

But look at the cost. Sentences become about five times longer. A lone "b"
carries almost no meaning. And later in the series we will see that the cost
of attention grows with the square of the length. Five times longer means
roughly 25 times more work. On top of that, the model has to spend effort
learning to spell before it can learn meaning.

So: words are too big, and characters are too small. We want something in
between. Common words stay whole. Rare words break into pieces that mean
something and can be reused, like "walk" plus "s", or "paint" plus "er".
These pieces are called subwords.

## Scene 6: The idea: let the data pick the pieces (70 s)

@manim Four words as character boxes with counts: walked, walking, jumped, jumping.
@manim A panel on the right counts the top three pairs. The winning pair turns yellow in every word, then merges into
  one box. Repeat a few times slowly, then speed up. A "new pieces" list grows: wa, wal, walk, ##ed, ##ing.
@manim "ing" and "##ing" side by side, with a note: "## means this piece continues a word".
@manim A counter "stop at the size you choose, BERT: about 30,000".
@note Confirm the merge order against the notebook run.

But how do we choose the pieces? We could write rules by hand, but language is
too messy. So let the data tell us.

Here is the intuition. If two pieces keep showing up side by side, they
probably belong together.

Start with every word split into characters. Count every pair of neighbouring
pieces. Take the most frequent pair and merge it into one new piece. Then
repeat.

Watch four words: walked, walking, jumped, jumping. The letters "w" and "a"
sit together most often, so they merge into "wa". Then "wal". Then "walk".
Endings that repeat across words, like "ed" and "ing", become pieces of their
own.

After many merges, frequent words are single tokens, and common endings are
tokens too. This method is called Byte Pair Encoding, or BPE.

One bit of notation, which BERT uses. A piece that continues a word gets two
hashes in front. So "ing" at the start of a word is different from "##ing" at
the end of one.

You stop when you reach the vocabulary size you chose. BERT uses about
30,000.

## Scene 7: Using it: longest match first (60 s)

@manim "painter" as letter boxes.
@manim A yellow bracket covers the whole word, then shrinks one letter at a time. Each try is listed with "no". At
  "paint" it turns teal and says "found". The bracket moves on to "er", which becomes "##er". The result row reads
  "paint ##er".
@manim "walks" becomes "walk ##s". "dances" becomes "danc ##es" with a grey note: "follows counts, not grammar".
@manim "naive" with the accent. Every try for the accented character fails. The whole word turns into a red [UNK].

Now, how do we split a new word with this vocabulary? Longest match first.
Start at the beginning of the word. Take the longest piece that is in the
vocabulary. Then continue from where it ended.

Take "painter". We never saw it. But "paint" is a piece, and "##er" is a
piece. So: paint, ##er. The meaning survives.

And "walks" is now "walk", "##s", not UNK.

It follows counts, not grammar. "Dances" becomes "danc" plus "##es", simply
because "danc" was shared by "danced" and "dancing". And if a character never
appeared in our text, like the "i with two dots" in "naive", no piece
matches, and the whole word still becomes UNK. It is rare now, but it is not
gone.

## Scene 8: Payoff and hook (40 s)

@manim "Tom walks to the bank." becomes the row "tom, walk, ##s, to, the, bank" with ids under it.
@manim A teal check next to "walk": shared with "walked" and "walking". Then three rows of different lengths slide in
  below, and a yellow "?" appears over the ragged right edge.
@manim Hold the final frame: the ragged rows. Video 3 opens on them.

Let's look at where we are. "Tom walks to the bank" is now: tom, walk, ##s,
to, the, bank. Nothing unknown. And "walk" is shared with "walked" and
"walking".

We can cut any text into pieces and give each piece an id.

But a model does not eat sentences. It eats rectangles of numbers. Sentences
come in different lengths. Some tasks need two sentences at once. And to
train, we will need to hide words. None of that fits a plain list of ids.

That is the next video: the special tokens, and how a batch is built.

## Check before recording (not spoken)

- Scene 2: "48 short sentences" is from the notebook text. Confirm the corpus
  still has 48.
- Scene 3: confirm "walks" becomes UNK in the notebook output.
- Scene 5: "about five times longer" and "25 times" are from the notebook.
  Confirm the ratio in the output (the earlier animation showed 31.0 vs 6.5
  tokens per sentence, about 4.8x).
- Scene 6: merge order (wa, wal, walk, ed, ing) comes from the earlier
  animation, not a fresh run. Confirm against the notebook.
- Scene 7: confirm "painter" gives paint + ##er and "dances" gives danc +
  ##es.
- Left for the notebook only: the "seen only once" trick, the BPE vs
  WordPiece note, and why the subword vocabulary is larger on the toy corpus.
  If a viewer compares vocabulary sizes, that last one will confuse them.
  Decide whether to mention it in one line.
