# Manim prompt: Video 2, what should a token be?

Follow `video/bert/README.md` for colours, objects and technical rules. Scene
numbers match `transcript.txt`. Target length: about 9 minutes.

Idea in one line: every choice of piece size breaks in a way you can see. Then
BPE finds the middle by counting pairs.

All ids, counts and vocabulary sizes come from the notebook's code, not typed
by hand.

## Scene 1. Recap and the pain
**On screen:** start on the last frame of video 1: "walking", "walks", "?".
**Animation:** the question dissolves. The word "key" in a corner crossfades
into "token". A tokenizer box appears in the middle. An arrow labelled
"encode" runs from a sentence, through the box, to a row of token boxes with
ids. A second arrow labelled "decode" runs back.
**Detail:** use the sentence "Tom walks to the bank."

## Scene 2. First try: the simplest tokenizer
**On screen:** three cards in a row: "clean up", "split on spaces", "look up".
**Animation:** a sentence passes through the three cards. On the right, a
vocabulary panel (word and id). The first two rows are [PAD] 0 and [UNK] 1.
A grey caption: "built from 48 sentences".
**Detail:** show only the first few vocabulary rows, then scroll.

## Scene 3. It breaks: a new word
**On screen:** "Tom walks to the bank." with the vocabulary panel beside it.
**Animation:** a yellow box moves word by word and lights up each id. On
"walks" the box turns red and lands on [UNK] with id 1. The row becomes
"tom [UNK] to the bank". Then "walked" and "walking" appear with their two
different ids and a red "unrelated?".
**Second half:** a ticker of new words scrolls in (names, typos, numbers). A
counter climbs to "millions". Next to it, a grid of table rows fades from
bright to grey, to show that most rows are rarely trained.

## Scene 4. The idea: break it into pieces we know
**On screen:** three option cards: "map to [UNK]", "add to the vocabulary",
"break into known pieces".
**Animation:** the first two get a red cross, one after the other. The third
glows teal. "walks" splits into "walk" and "##s".

## Scene 5. The other extreme: characters
**On screen:** "walks" turned into w, a, l, k, s boxes.
**Animation:** two bars appear, a short one for word tokens and a long one for
character tokens, using the notebook's averages (about 6.5 and 31.0 per
sentence). A "5x" label. Then a square grid grows from 1 x 1 to 5 x 5 with
"5x longer = about 25x work".
**Ending:** a slider labelled "piece size" from "characters" to "words". A
yellow marker lands in the middle on "subwords".

## Scene 6. The idea: let the data pick the pieces
**On screen:** four words as character boxes with counts: walked, walking,
jumped, jumping.
**Animation:** a panel on the right counts the top three pairs. The winning
pair turns yellow in every word, then merges into one box. Repeat a few times
slowly, then speed up. A "new pieces" list grows: wa, wal, walk, ##ed, ##ing.
**Notation moment:** "ing" and "##ing" side by side, with a note: "## means
this piece continues a word".
**Closing:** a counter "stop at the size you choose, BERT: about 30,000".
**Detail:** confirm the merge order against the notebook run.

## Scene 7. Using it: longest match first
**On screen:** "painter" as letter boxes.
**Animation:** a yellow bracket covers the whole word, then shrinks one letter
at a time. Each try is listed with "no". At "paint" it turns teal and says
"found". The bracket moves on to "er", which becomes "##er". The result row
reads "paint ##er".
**Quick second pass:** "walks" becomes "walk ##s". "dances" becomes
"danc ##es" with a grey note: "follows counts, not grammar".
**Third pass:** "naive" with the accent. Every try for the accented
character fails. The whole word turns into a red [UNK].

## Scene 8. Payoff and hook
**On screen:** "Tom walks to the bank." becomes the row
"tom, walk, ##s, to, the, bank" with ids under it.
**Animation:** a teal check next to "walk": shared with "walked" and "walking".
Then three rows of different lengths slide in below, and a yellow "?" appears
over the ragged right edge.
**Hold the final frame:** the ragged rows. Video 3 opens on them.
