# Manim prompt: Video 1, why can't a model just read text?

Follow `video/bert/README.md` for colours, objects and technical rules. Scene
numbers match `transcript.txt`. Target length: about 7 minutes.

Idea in one line: show each fix failing in front of the viewer, and let the
failure point to the next idea. Similar things sit close together. The
sentence decides where a word sits.

## Scene 1. The pain
**On screen:** first only numbers. Three inputs (square feet, bedrooms, zip
code) flow into a "price model" box, and a price comes out. Caption: "All
numbers in, a price out."
**Animation:** the numbers flow in, the price writes in. Hold. Then the caption
changes to "But a lot of what we know is not a number." and the whole pipeline
slides up.
**Then text and images:** a "description" card with "Oceanfront, near the
school." (oceanfront and school in yellow) and a "photo" card with a simple
picture icon appear below the model.
**The failure:** the description moves up toward the model and bounces back. A
grey connector with right-angle bends (up, across, up into the model) appears,
with a red cross on the horizontal part. Red caption: "Models like this are not
built to take text directly."
**Detail:** illustrative numbers.
**Leads to scene 2:** plain fade.

## Scene 2. First try: one-hot
Six values for the `front view` column: ocean front, river front, school,
playground, park, mountain. Eight houses, so values repeat.
**Start:** the description card from scene 1 moves to the top and shrinks.
Caption: "Start simpler: a column that takes only a few fixed values." The card
fades as the table appears.
**Step 1, the column:** a table with `house` and `front view`, eight rows
(house 1 to house 8). Values are coloured, so repeats are easy to see.
**Step 2, repeats:** the two "ocean front" and the two "school" rows pulse
yellow. Caption: "Many houses share the same value."
**Step 3, unique values:** each value is copied to a "unique values" list on
the right. A repeat flies to the entry that is already there and fades. Six
entries remain.
**Step 4, indexes:** each unique value gets a yellow index in an "index"
column: 0, 1, 2 ... in the order of the list (ocean front 0, school 1, river
front 2, playground 3, park 4, mountain 5). Caption: "Give each one an index:
0, 1, 2 ... in order."
**Step 5, replace:** the front view column turns into those indexes.
Caption: "Every value is a number now. Could the model just use the index?"
**Step 5b, why not the index:** everything fades. Two lines appear:
`river front (2) - ocean front (0) = 2` and `mountain (5) - playground (3) = 2`,
with the value names in their colours and the indexes in yellow. Red caption:
"The same difference, 2, but it means nothing. An index is only a name." Then
the lines fade and the caption becomes "One number is not enough. Use one on/off
switch for every unique value."
**Step 6, the switches:** six columns in index order. Above each column: the
index (yellow) and, above it, the value name written sideways in its colour.
Row 1, river front: six grey "off" switches with a 0 under each, label "river
front, index 2". Then the switch at index 2 slides on (yellow, knob to the
right), its 0 turns into a yellow 1, and the name above it pulses. Square
brackets appear around the row. Caption: "A row of numbers like this is
called a vector."
Row 2, park, below river front: the same six off switches, then the switch at
index 4 slides on. Brackets. Caption: "Same switches, a different one on: park has
its own vector."
**Step 7, the matrix:** the whole dataset, converted. Columns are the six
positions: the index (yellow) on top, the value name (coloured) under it.
Rows are the eight houses, each with its house number and its front view text
on the left. For each house in turn: the column header with the same name gets
a yellow frame, the row's value text pulses, and the row's vector appears with
its single 1 in yellow. Caption: "Now go back to the data. Each house gets the
vector of its front view." Then the naming, in four captions: "Every house is now a vector." Then the
vectors pulse: "The vector we generate is called an embedding." Then a strip
appears under the matrix, `front view text -> [encoder] -> vector = embedding`:
"Turning text into a vector is called encoding, done by an encoder." Finally:
"Our encoder is called one-hot encoding." The matrix stays for scene 3.

## Scene 3. It breaks: it does not scale
**On screen:** the same table, but the columns keep multiplying.
**Animation:** a counter climbs: 10, 10,000, 500,000. The table stretches to
the right until it leaves the screen. Then a sentence of 20 words appears as
20 rows, each with a single yellow dot in a very wide row of grey zeros. A red
total appears: 10,000,000 numbers.
**Contrast pair:** "4 values, 4 numbers" on the left, "500,000 values,
500,000 numbers" on the right.

## Scene 4. Second try: dense vectors
**On screen:** the wide table collapses into two columns.
**Animation:** the zeros and ones morph into the values from the notebook:
riverfront (1, 0), oceanfront (0, 1), yard (0.5, 1), school (0.5, 0.5).
**Leads to scene 5:** the small table slides to the corner.

## Scene 5. It breaks: the numbers mean nothing
**On screen:** a 2-D plane with four arrows, one per value.
**Animation:** arrows grow from the origin one at a time. A yellow arc between
riverfront and oceanfront shows a right angle, with "similarity 0". Another
arc shows yard close to oceanfront. A red note: "A yard is closer to the
ocean than the river is?"
**The idea (yellow, centred):** "Similar things should sit close together."
Then riverfront's arrow rotates to sit next to oceanfront's, to show what we
want.
**Note:** use the cosine values from the notebook if shown.

## Scene 6. The idea: learn meaning from the company a word keeps
**On screen:** the sentence "I deposited ___ at the bank."
**Animation:** the words "cash" and "money" both drop into the blank. On the
plane they appear as two dots that move next to each other.
**Second half:** four arrows, king, man, woman, queen. Draw "king" minus
"man", then add "woman", and the result lands on "queen". Show it as a
parallelogram.
**Detail:** illustrative positions. Say so in a code comment.

## Scene 7. It breaks again: one word, two meanings
**On screen:** two sentences stacked: "She sat on the bank of the river." and
"She put money in the bank." The word "bank" is yellow in both.
**Animation:** two arrows run from the two "bank"s into one box labelled
"one vector". The box shows a blurry mix of two colours. A red note: "a blurry
average".
**Detail:** on the plane, a river cluster and a money cluster. The single
vector sits in the empty middle, close to neither.

## Scene 8. The idea: let the sentence decide
**On screen:** the same box from scene 7.
**Animation:** the box splits in two. Each half slides to its own cluster: one
to river, one to money. Label: "contextual embeddings".

## Scene 9. Payoff and hook
**On screen:** three cards appear in turn: "Dense vectors keep it small",
"Meaning = closeness, learned from context", "Same word, different places".
**Animation:** the cards shrink to the left. A roadmap appears on the right:
Tokenizer (lit yellow), Self attention, Masked language model.
**Last 10 seconds:** the roadmap fades. Two boxes, "walking" and "walks",
appear with a big yellow "?" between them and the question "What is a word?"
**Hold the final frame** for a beat so the next video can open on it.
