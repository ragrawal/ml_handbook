
## Scene 4: Second try: dense vectors (40 s)

### Block 1: Short rows with any number

@manim A table of the six values with two numbers each (illustrative, not from the notebook): ocean front (0, 1),
  school (0.5, 0.5), river front (1, 0), playground (0.5, 1), park (1, 0.5), mountain (0.8, 0.8).
@manim The rows fade in one after another.

The way out is to drop the rule that every number must be 0 or 1. Let each
position hold any number.

Now just two positions can describe all six front views. River front is 1, 0.
Ocean front is 0, 1. Playground is 0.5, 1. School is 0.5, 0.5. And park and
mountain get two numbers each too. Short rows like this
are called dense vectors. With real numbers, a handful of positions can
describe as many values as we like.

Size, solved.

## Scene 5: It breaks: the numbers mean nothing (60 s)

### Block 1: What do these numbers mean?

@manim The small table of scene 4 in the corner (scene 5 draws it again), and a 2-D plane with three arrows: river
  front, ocean front, playground (three of the six are enough).

But look closer. What do these numbers mean?

### Block 2: Arrows: the right angle

@manim Arrows grow from the origin one at a time. A yellow arc between river front and ocean front shows a right angle,
  with "similarity 0". Another arc shows playground close to ocean front. A red note: "A playground is closer to
  the ocean than the river is?"
@note Use the cosine values from the notebook if shown.

Draw each vector as an arrow. River front and ocean front are both on the
water, yet their arrows sit at a right angle. Their similarity is zero. And a playground,
which is not on the water at all, lands closer to the ocean than the river
does.

Every value got its own unique vector. But the vectors say nothing about the
values.

### Block 3: The idea: similar things close together

@manim In yellow, centred: "Similar things should sit close together." Then river front's arrow rotates to sit next to
  ocean front's, to show what we want.

Here is the idea I want you to hold on to for the whole series. Similar
things should sit close together. If river front and ocean front were close, the
model could learn something about one and carry it over to the other.

And we cannot place half a million words by hand.

## Scene 6: The idea: learn meaning from the company a word keeps (60 s)

### Block 1: A word is known by the company it keeps

@manim The sentence "I deposited ___ at the bank."
@manim The words "cash" and "money" both drop into the blank. On the plane they appear as two dots that move next to
  each other.

Researchers found a way to let the data do it. The idea: a word is known by
the company it keeps.

Take "I deposited ___ at the bank." Both "cash" and "money" fit in the blank.
Words that show up in the same places probably mean something similar. So
they should get similar vectors.

### Block 2: King minus man plus woman

@manim Four arrows, king, man, woman, queen. Draw "king" minus "man", then add "woman", and the result lands on
  "queen". Show it as a parallelogram.
@note Illustrative positions. Say so in a code comment.

Models called Word2Vec and GloVe learned this from huge amounts of text. And
the result had real structure. Take the vector for "king", subtract "man", add
"woman", and you land close to "queen".

Nobody told the model about royalty or gender. It found it from patterns.

## Scene 7: It breaks again: one word, two meanings (50 s)

### Block 1: The word bank, twice

@manim Two sentences stacked: "She sat on the bank of the river." and "She put money in the bank." The word "bank" is
  yellow in both.

One problem is left. Think about the word "bank".

"She sat on the bank of the river."
"She put money in the bank."

### Block 2: One vector for two meanings

@manim Two arrows run from the two "bank"s into one box labelled "one vector". The box shows a blurry mix of two
  colours. A red note: "a blurry average".
@manim On the plane, a river cluster and a money cluster. The single vector sits in the empty middle, close to neither.

Same spelling, very different meaning. Word2Vec gives "bank" exactly one
vector. So it has to be a blurry average of both meanings. Not good for
either.

## Scene 8: The idea: let the sentence decide (40 s)

### Block 1: Every time a word appears, a new vector

@manim The two sentences, the river and money regions, and the one-vector box (scene 8 draws them again; nothing
  carries over from scene 7).

The fix came in 2018, with models like ELMo and BERT. A word no longer owns
one fixed vector. Every time a word appears, it gets its own vector, computed
from the sentence around it.

### Block 2: Two banks, two places

@manim The box splits in two. Each half slides to its own cluster: one to river, one to money. Label: "contextual
  embeddings".

So the "bank" by the river and the "bank" with the money end up in different
places. These are called contextual embeddings.

## Scene 9: Payoff and hook (45 s)

### Block 1: Three ideas

@manim Three cards appear in turn: "Dense vectors keep it small", "Meaning = closeness, learned from context", "Same
  word, different places".

Let's put it together. Three ideas.
- Dense vectors keep the size small.
- Meaning means closeness, and we learn it from context.
- The same word can sit in different places, depending on its sentence.

### Block 2: Where the series goes

@manim The cards shrink to the left. A roadmap appears on the right: Tokenizer (lit yellow), Self attention, Masked
  language model.

That is where this series is going. Three steps.
- First, the tokenizer: what do we attach vectors to?
- Then self attention: how can a word's vector depend on its neighbours?
- Then the masked language model: how do we learn all of this from plain
  text?

By the end, we will have a small BERT that gives those two banks different
vectors.

### Block 3: The question for the next video

@manim In the last 10 seconds the roadmap fades. Two boxes, "walking" and "walks", appear with a big yellow "?" between
  them and the question "What is a word?"
@manim Hold the final frame for a beat so the next video can open on it.

But I skipped something. I keep saying "a vector for every word". What is a
word? Is "walking" a word? Is "walks" another one? Before we can give
anything a vector, we have to decide what the pieces are. That is the next
video.

## Check before recording (not spoken)

- The two-number vectors in scene 4 are illustrative. I chose them so that river
  front and ocean front have similarity 0 (scene 5). They are not from the
  notebook, which I have not re-checked for this.
- "More than 500,000 words" and "10 million numbers" are from the notebook
  text (500,000 x 20 words). Source for the dictionary figure is not cited
  there.
- "King minus man plus woman is close to queen": notebook says "famous
  example". Say "famously" if you want to hedge.
- "Nobody told the model about royalty or gender" is my line, not in the
  notebook. Keep or cut.
  
  
 ## IGNORE 
 
 

Give each value a dimension of its own. Here are
three: ocean front, school and river front. Ocean front is one step along its own axis: 1, 0, 0. School is one step along
another: 0, 1, 0. River front is one step along the third: 0, 0, 1. Each value is now a point in this space. A point
like this, with a number for every dimension, is called a vector. And every pair is exactly the same distance apart, so
no value is closer to another, and no false order sneaks in. With seven keys we would need seven dimensions. We cannot
draw that, but it works the same way.

### Block 8: One on/off switch per key

@manim Seven columns in index order (the last is [UNK]). Above each column: the index (yellow) and, above it, the value
  name written sideways in its colour.
@manim Row 1 (river front): seven grey "off" switches with a 0 under each, label "river front, index 2". Then the
  switch at index 2 slides on (yellow, knob to the right), its 0 turns into a yellow 1, and the name above it
  pulses. Square brackets appear around the row. Caption: "That row is the vector for river front."

How do we write such a point down? Think of an electrical signal: a row of switches, one switch
for every key, each one either on or off. On means this value is
present. Off means it is not.

Take river front. Its index is 2. Here are the seven switches, one for each
key, lined up by index: ocean front is 0, school is 1, river front is 2,
playground is 3, park is 4, mountain is 5, unknown is 6. We start with
everything off, so there is a 0 under each switch. Now switch on number 2.
That gives us 0, 0, 1, 0, 0, 0, 0. That row of numbers is the vector for
river front.

### Block 9: Another vector: park

@manim Row 2 (park), below river front: the same seven off switches, then the switch at index 4 slides on. Brackets.
  Caption: "Same switches, a different one on: park has its own vector."

Take another one, below it: park. Its index is 4. Same seven switches, all off,
and this time we switch on number 4. The vector is 0, 0, 0, 0, 1, 0, 0. Every
value switches on its own position, and no position is "bigger" than another.

### Block 10: Back to the data: the matrix

@manim The whole dataset, converted. Columns are the seven positions (the last is [UNK]): the index (yellow) on top,
  the value name (coloured) under it. Rows are the eight houses, each with its house number and its front view
  text on the left. For each house in turn: the column header with the same name gets a yellow frame, the row's
  value text pulses, and the row's vector appears with its single 1 in yellow, **with a square bracket `[` before
  the first number and `]` after the last, so the row reads as one vector**. Caption: "Now go back to the data.
  Each house gets the vector of its front view."
@manim Then the `[UNK]` header pulses: "No house uses [UNK] yet. It waits for views we have never seen."

Now go back to the data. Look at the matrix. There is one column for every
key, with its index on top and its name below. House 1 has an ocean
front view, which is index 0, so its vector has a 1 in position 0. House 2 is
a school, index 1, a 1 in position 1. And so on, for every house. The last
column is unknown. No house uses it yet. It waits for views we have never
seen.

### Block 11: Name it: vector, embedding, encoder

@manim The caption becomes "Each row, in square brackets, is one vector." Then the naming, in four captions: "Every
  house is now a vector." Then the vectors pulse: "The vector we generate is called an embedding." Then a strip
  appears under the matrix, `front view text -> [encoder] -> vector = embedding`: "Turning text into a vector is
  called encoding, done by an encoder."

Each row, in square brackets, is one vector. Each house now has a vector of
seven numbers, with a single 1. This vector is
called an embedding. And the process of turning text into a vector is called
encoding. The thing that does it is an encoder.

### Block 12: One-hot encoding

@manim Finally the caption is "Our encoder is called one-hot encoding." The matrix stays for scene 3.

The encoder we just built has a name: one-hot encoding. It works. These
vectors are numbers, so the model can use them.

## Scene 3: It breaks: it does not scale (60 s)

### Block 1: Try the same thing on words

@manim A table of the seven keys (six values and [UNK]), each with its one-hot vector (one yellow 1 per row). The scene
  draws it itself. It does not carry anything over from scene 2.

Now try the same thing on words.

### Block 2: 500,000 words, 500,000 columns

@manim A counter climbs: 10, 10,000, 500,000. The table stretches to the right until it leaves the screen.

A big English dictionary lists more than 500,000 words. That is before names,
typos and new slang. So every word needs a row with 500,000 positions, and
only one of them is a 1.

### Block 3: A 20-word sentence: 10 million numbers

@manim Then a sentence of 20 words appears as 20 rows, each with a single yellow dot in a very wide row of grey zeros.
  A red total appears: 10,000,000 numbers.

A single 20-word sentence now takes 10 million numbers. Nearly all of them
are zero. It costs a lot of memory and a lot of compute, to say very little.

### Block 4: Seven keys against half a million

@manim Two captions: "7 keys, 7 numbers" on the left, "500,000 values, 500,000 numbers" on the right.

Six values and one unknown key need seven numbers. Half a million values need half a million.
That is the problem.

