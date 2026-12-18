# Video 1 of 3: Why can't a model just read text?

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

Series: build a small BERT from scratch. Chapter 6 (tokenizer), part 1.
One question: how do we turn text into numbers that mean something?
The "aha": similar things should sit close together, and the sentence around a
word should decide where that word sits.
Length: about 5 minutes, about 675 spoken words (scene 1: 128, scene 2: 266, scene 3: 281). Times are rough.
Notebook link in the description. No code on screen.

Skeleton: pain -> try -> it breaks -> idea -> three open problems -> hook.
The viewer leaves with three problems and a promise: video 2 solves the first one (what do we cut text into?).

Follow `resources/video/bert/README.md` for colours, objects and technical rules. Idea in one line: show each fix failing in
front of the viewer, and let the failure point to the next idea. Similar things sit close together. The sentence decides where
a word sits.

## Review of this draft (not spoken)

What changed against the earlier draft, and what the author should decide. Delete this section when done.

1. **Scene numbering.** Blocks were numbered 8 and 9 in scene 3, and scene 3 held three problems in one block. Blocks now restart at 1 in each scene.
   Scene 3 is split so that each problem is its own block with its own picture.
2. **Spoken text.** Only typos and grammar are fixed ("nubers", "ml", "few challenges", the "1. 2. 3." list becomes "First, Second, Third" because a list does not read aloud).
   Everything else is the author's wording. New spoken lines are marked with `@note NEW SPOKEN TEXT`, so you can cut them.
3. **The tokenisation example.** "I like running" does not split in BERT's vocabulary: "running" and "runners" are single tokens.
   Scene 3 block 3 now uses "I like ultrarunning" -> `ultra, ##run, ##ning`. The `bert-base-uncased` vocabulary is not cached here, so I checked it on the vocabulary of `all-mpnet-base-v2`, which is essentially BERT's.
   Re-run it with `bert-base-uncased` when you can, and tell me if the pieces differ.

5. **Gap: the missing hook.** The old draft ended on the "bank" problem with no pointer to video 2. Scene 3, block 6 is new and closes the loop (see story rules: end on a question the next video answers).
6. **Gap: scene 2 block 7 shows 2-D vectors.** The positions are made up. Say so in a note (done) and do not claim they are learned. Problem 2 in scene 3 then says why we cannot place them by hand.
7. **Gap: the model box.** Scene 1 shows a linear formula. The picture is a house, not a language model. That is fine, but keep it labelled "House Price Prediction Model" and do not call it a neural network.
8. **Time.** The old times were too long. Re-counted from the words at 145 words a minute: scene 1 about 53 s, scene 2 about 110 s, scene 3 about 115 s, so about 5 minutes. Scene 2 has seven blocks for 266 words, so some blocks are only a few seconds; if that feels choppy, merge blocks 2 and 3.

## Scene 1: The pain (about 60 s)

### Block 1: Numbers in, a price out

@manim The box "House Price Prediction Model" appears at the centre. Below it, the formula is built left to right:
  "Price = β + θ1 × age + θ2 × size + θ3 × bedrooms".
@manim A simple house (a rectangle with a triangle on top) comes in on the left. Inside the rectangle, three lines:
  "age: 28 years", "size: 1,500 sq ft", "bedrooms: 2". They appear one by one. An arrow runs from the house to the box.
@manim The three numbers fly from the house into the formula, then "$412K" comes out on the right of the box in teal.
  Caption (grey): "Numbers go in, a number comes out."
@note Illustrative numbers: 28, 1,500, 2 and $412K. The values of β and θ are not shown.
@note Use Text, not MathTex (no LaTeX). The Greek letters are plain Unicode.

At the heart of ML models are numerical equations, and these handle numbers easily. Given the age, size and bedrooms of a house, a model can be trained to predict its price.

### Block 2: A lot of what we know is not a number

@manim The caption changes to "But a lot of what we know is not a number." The whole pipeline (house, arrow, model, price) slides up and shrinks to make room.
@manim Two cards appear below the model: a "description" card with the text "Oceanfront, near the school."
  ("Oceanfront" and "school" in yellow), and a "photo" card with a simple picture icon.
@note Photo card: a rectangle with a sun and a hill. It only appears here and is not used again. Text is the subject of the series.

But a lot of the information in the world exists as text and images. A listing can have a description, something like: "Oceanfront, near the school."

That one line is an important signal for the price, and we cannot ignore it.

### Block 3: Text just bounces off

@manim The description card moves up toward the model and bounces back, like it hit a wall.
@manim A grey connector with right-angle bends (up, across, up into the model) appears, with a red cross on the horizontal part.
  Red caption: "Models like this are not built to take text directly."
@note Show the bounce first, then draw the connector. The failure comes before the explanation.

But the numerical equations at the heart of ML models cannot handle text. So how do we deal with text in ML models?

### Block 4: Where this series goes

@manim Plain fade into scene 2.

In this series of videos, we will see how text becomes meaningful numbers that ML models can use. Along the way, we will build BERT, one of the earlist modern language models.

## Scene 2: Words as vectors (about 110 s)

### Block 1: Start simpler: a column with a few fixed values

@manim The description card from scene 1 appears at the centre, moves to the top and shrinks. Caption: "Start simpler: a column that takes
  only a few fixed values." The card fades as the table of the next block appears.
@note Scenes are independent. Scene 2 draws the card again; it does not carry it over from scene 1. The last frame of scene 1 is a fade, so the redraw looks continuous.

Before we deal with whole paragraphs of text, let's first understand how to handle a textual categorical value, that is, a field that can only take a few fixed text values. Assume one of the fields in the housing data is "front view". It can have values such as ocean front, river front, school, playground, park and mountain.

### Block 2: Eight houses, repeated values

@manim A table with two columns, `house` and `front view`, and eight rows (house 1 to house 8). Each value has its own colour (`KEY_COLORS`), so repeats are easy to see.
@manim The two "ocean front" rows and the two "school" rows pulse yellow. Caption: "Many houses share the same value."
@note Six distinct values over eight rows, so exactly two values repeat. Suggested rows: ocean front, school, river front, ocean front, playground, school, park, mountain.

Here are eight houses, each with a front view.

### Block 3: Collect the unique values

@manim Each value is copied to a "unique values" list on the right. A repeat flies to the entry that is already there
  and fades. Six entries remain.

To use this column in an ML model, one idea is to give each value a number. The first step is to collect the unique values. There are six.

### Block 4: Give each key an index

@manim Each key gets a yellow index in an "index" column: 0, 1, 2 ... in the order of the list (ocean front 0, school
  1, river front 2, playground 3, park 4, mountain 5). Caption: "Give each one an index: 0, 1, 2 ... in
  order."
@note Order of first appearance in the table, not alphabetical. Keep it the same in block 6 (river front 2, ocean front 0, mountain 5, playground 3).

Now we give each key an index. We simply go down the list in order, starting at zero.

### Block 5: A key for the unknown

@manim Caption: "What if a house shows up with a view we have never seen?" A grey "lake front" appears at the right. A
  seventh entry, `[UNK]` (light grey), is added at the bottom of the list with index 6. Caption: "Keep one extra key for
  anything unknown: [UNK]." An arrow points from "lake front" to `[UNK]`; then both fade.

To handle values that were not in our training data, we also add a placeholder key, [UNK], and give it an index too.

### Block 6: Why the index alone is not enough

@manim The front view column turns into those indexes. Caption: "Every value is a number now. Could the model just use
  the index?"
@manim Everything fades. Two lines appear: `river front (2) - ocean front (0) = 2` and `mountain (5) - playground (3) =
  2`, with the value names in their colours and the indexes in yellow. Red caption: "The same difference, 2, but
  it means nothing. An index is only a name." Then the lines fade and the caption becomes "One number is not
  enough. What if each value is its own dimension?"
@note The last caption sets up block 7. Keep "dimension" in the caption only. The words say "vector in a multidimensional space".

We could stop here and replace every value with its index. In general, this does not work, because these numbers carry no meaning, and it is hard for a model to make sense of them. For example, the difference between river front and ocean front is 2, and so is the difference between mountain and playground. But we know that river front and ocean front are much closer to each other than mountain and playground are. An index is only a name. The difference between two indexes means nothing.

### Block 7: What if each value is a vector?

@manim Caption: "What if each word is a vector in a multidimensional space?" Two axes appear from one origin, drawn as a 2-D corner (no labels on the axes).
@manim Arrows grow from the origin one at a time: river front and ocean front point in nearly the same direction (close together). Then mountain and playground,
  pointing in clearly different directions, far from each other and far from river front. Each arrow has its value name, in its own colour, at the tip.
@manim Two thin yellow arcs: a small one between river front and ocean front ("close"), a wide one between mountain and playground ("far").
@note Illustrative positions, picked by hand to make the point. They are not learned. Scene 3, block 4 says so out loud.
@note Check every label on a frame. Four arrows in a corner is where labels collide.

So what if we stop using a single number and think of a multidimensional space instead? Each word can be represented as a vector in that space. Similar values sit close to each other, and different values are far apart.

## Scene 3: Three challenges (about 115 s)

### Block 1: The idea has problems

@manim Caption: "A great idea. Three problems." The three problems appear as a row of grey labels along the top, one by one, as they are said:
  "1 Scale", "2 Learning the vectors", "3 One word, many meanings". The first is highlighted yellow when the next block starts.
@note The row on screen is the map for the rest of the video. Keep it along the top, so it never collides with the pictures. The problem being discussed is yellow.

While this looks like a great idea, there are a few challenges we have to work through. Let me give you three.

### Block 2: Scale

@manim The number "500,000+" in red, with "words" under it. Under it, four forms of one word appear in a row: run, running, runs, runner. A red question mark: "A vector for each?"
@manim The forms fade except "run". Caption: "Probably not."
@note "500,000+" is the figure the author gave for English. Illustrative; do not claim a source on screen.

First, scale. English has more than five hundred thousand words, and many words come in variations, such as run, running, runs and so on. Does it make sense to create a vector for each of them? Probably not.

### Block 3: Cut text into pieces

@manim The sentence "i like ultrarunning" appears as plain text. Boxes then draw around the pieces, one at a time, left to right, splitting words where needed. Each piece is a rounded box;
  the ones that continue a word carry a `##` in front, in teal. Caption: "Cut text into pieces from a fixed list: tokenization."
@note Example sentence: "I like ultrarunning" -> i, like, ultra, ##run, ##ning. Checked with a WordPiece tokenizer (uncased) on the vocabulary file of all-mpnet-base-v2, which is essentially BERT's.
  Not yet checked with `bert-base-uncased` itself. "running" and "runners" are single tokens in that vocabulary, so "I like running" would show no split. A word like "ultrarunning" is needed to show one.
  The pieces on screen must be exactly the tokenizer's output.
@note NEW SPOKEN TEXT: the sentence about the example. Cut it if the example is dropped.

The way out is to break a large chunk of text into smaller pieces from a fixed vocabulary. This process is called tokenization. For example, a sentence gets cut into pieces, and a word that is not in the vocabulary is built from smaller pieces. In the next video we will look at tokenization in detail. It is the first step of building a language model.

### Block 4: Learning the vectors

@manim The four vectors of scene 2 block 7 appear again on the plane, but now with a red question mark on each tip and the caption "Who decides where each one goes?"
@manim A small grey tag appears at the side: "Word2Vec" (a name only, no diagram).
@note Say once that the earlier positions were made up. Word2Vec is a name to remember, not something we explain in this video.

Second, learning the vectors. We talked about representing each word as a vector, but we have no idea how to find those vectors. The positions I drew were picked by hand. A lot of NLP research in the last decade has focused on this problem, and we will come to it in later videos. Models like Word2Vec laid the foundation for this work.

### Block 5: One word, many meanings

@manim Caption: "One word, one vector?" The 2-D plane (x and y axes) appears with one arrow, "bank", pointing up and to the right (about 45 degrees), in yellow. This is the starting vector: one "bank", no sentence yet.
@manim The first sentence, "I was sitting near the river bank", fades in at the bottom left. Its "bank" is blue. A blue copy of the "bank" arrow leaves the starting vector and turns towards the y-axis (steep, about 80 degrees).
  The yellow starting vector stays, dimmed.
@manim The second sentence, "I deposited money in the bank", fades in at the bottom right. Its "bank" is pink. A pink copy leaves the starting vector and turns the other way, towards the x-axis (flat, about 10 degrees).
  Both sentences, the blue vector and the pink vector are on screen together. Two colours mean two different vectors, one per sentence.
@manim Caption in teal: "The sentence decides."
@note The angles and the colours are illustrative. Nothing here is computed from a model. The point is that the same word gets a different vector in each sentence.
@note Each copy turns slowly (about 2 s). The turn starts when its sentence appears, not before. Keep both sentences on screen to the end of the block.

Third, one word can have different meanings. Consider two sentences: "I was sitting near the river bank" and "I deposited money in the bank". The word "bank" is in both, but it means very different things. So the vector for a word cannot be fixed. It has to be computed from the words around it. This is the foundation of modern language models.

### Block 6: The hook to the next video

@manim Caption fades. Only the row of three problems remains, with "1 Scale" in yellow. Then it fades to the question "What do we cut text into?", which is also the first frame of video 2.
@note NEW SPOKEN TEXT, the whole block. The old draft ended with no pointer to video 2. Keep the last frame the same as the first frame of `02-what-is-a-token`.

We will take these one at a time. And we start with the first: before we can give a word a vector, what exactly do we cut text into?

## Build notes: how we will make the video (not spoken)

Ideas for the build, so the picture matches the script. Nothing here is drawn yet.

**Reuse.** Scenes 1 to 3 need a shared `common.py` with: `house()` (rectangle + triangle), `card(title, text)`, `token_box(text, color)` (rounded box, small index under it),
`caption(text, color)` (bottom, grey by default, red or teal by meaning), `value_table(rows)`, `plane()` (2-D corner with arrows). The old scenes `s01` to `s09` in `scenes/bert/01-why-text-needs-vectors/` are from the old script. Reuse their helpers; the scene files will be redone.

**Scene map.** Old files `s01_pain` to `s09_payoff` become three files: `s01_pain`, `s02_words_as_vectors` (blocks 1 to 7), `s03_challenges`. Old scenes 3 (scale) to 8 (contextual) are cut or folded into scene 3. The `[sync]` list in `video.toml` gets a new length (3 scenes, 4 / 7 / 6 blocks).

**Polish ideas**
- *Pulse, then name.* Whatever the voice names becomes yellow for a moment, then returns to its own colour (ocean front pulses when "ocean front" is said).
- *Failure first.* The bounce in scene 1 and the red "same difference, 2" in scene 2 are the two strongest moments. Give each a short, clear sound-free beat (a quarter second of stillness before the red appears).
- *Index as a name.* In scene 2 block 6, draw the indexes as small name tags (like a hotel room number) and not as measurements, to back the line "an index is only a name".
- *Same position, same meaning.* Keep the 2-D plane in the same place in scene 2 block 7 and scene 3 block 4, so the viewer sees the same arrows come back with question marks.
- *Bank as the closing image.* In scene 3 block 5 the two "bank" vectors should move apart slowly, like a cell splitting, so the picture shows "one word becomes two".
- *Pace.* Scene 2 is the longest. Keep the table (blocks 2 to 4) quick, and give the time to blocks 6 and 7. Use `[pace]` in `video.toml` only if the voice is not enough.
- *Last frame = first frame.* End on the plain question "What do we cut text into?" on the dark background, with the same font as the title of video 2.
- *Captions.* One caption on screen at a time, bottom centre, 28 pt, grey. Never two captions together.

**Checks before we build**
1. Run the BERT tokenizer and fix scene 3 block 3 (needs the `bert-base-uncased` vocab; none is cached here).
2. Confirm the "500,000+" figure for scale, or say "hundreds of thousands" in the words and on screen.
3. Confirm the index order in scene 2 block 4 against the notebook, so video 1 and the notebook agree.
4. Decide review items 4 and 5 (the BERT wording and the hook).
