---
title: Words as vectors (about 110 s)
class: WordsAsVectors
beats:
- id: beat-01
  title: 'Start simpler: a column with a few fixed values'
  say: Before we deal with textual sentences and paragraphs, let's first understand
    how to handle a categorical value. Assume you have a housing dataset and one of
    the fields is front view. It can fixed list of values such as ocean front, school,
    playground, etc.
  show: 'The description card from scene 1 appears at the centre, moves to the top
    and shrinks. Caption: "Start simpler: a column that takes only a few fixed values."
    The card fades as the table of the next block appears.'
  notes: Scenes are independent. Scene 2 draws the card again; it does not carry it
    over from scene 1. The last frame of scene 1 is a fade, so the redraw looks continuous.
- id: beat-02
  title: Eight houses, repeated values
  say: Here are eight houses with different front view.
  show: 'A table with two columns, `house` and `front view`, and eight rows (house
    1 to house 8). Each value has its own colour (`KEY_COLORS`), so repeats are easy
    to see.


    The two "ocean front" rows and the two "school" rows pulse yellow. Caption: "Many
    houses share the same value."'
  notes: 'Six distinct values over eight rows, so exactly two values repeat. Suggested
    rows: ocean front, school, river front, ocean front, playground, school, park,
    mountain.'
- id: beat-03
  title: Collect the unique values
  say: Knowing the front view of the house is important for price prediction. But
    how do we convert this into a number. One idea might be to give each word a unique
    number. We can start with identifying unique values
  show: Each value is copied to a "unique values" list on the right. A repeat flies
    to the entry that is already there and fades. Six entries remain.
  notes: ''
- id: beat-04
  title: Give each key an index
  say: Now each word is simply assigned index number.
  show: 'Each key gets a yellow index in an "index" column: 0, 1, 2 ... in the order
    of the list (ocean front 0, school 1, river front 2, playground 3, park 4, mountain
    5). Caption: "Give each one an index: 0, 1, 2 ... in order."'
  notes: Order of first appearance in the table, not alphabetical. Keep it the same
    in block 6 (river front 2, ocean front 0, mountain 5, playground 3).
- id: beat-05
  title: A key for the unknown
  say: To handle words that were not in our training data, we also add a placeholder
    value, [UNK], and assign it a number too.
  show: 'Caption: "What if a house shows up with a view we have never seen?" A grey
    "lake front" appears at the right. A seventh entry, `[UNK]` (light grey), is added
    at the bottom of the list with index 6. Caption: "Keep one extra key for anything
    unknown: [UNK]." An arrow points from "lake front" to `[UNK]`; then both fade.'
  notes: ''
- id: beat-06
  title: Why the index alone is not enough
  say: We could stop here and replace every word with its numerical representation.
    However this approach doesn't work. The numbers carry no meaning. For example,
    the difference between river front and ocean front is 2, and so is the difference
    between mountain and playground. But we know that river front and ocean front
    are much closer to each other than mountain and playground are. The numerical
    representation of text is completely random and has no meanining to it that a
    model can leverage easily.
  show: 'The front view column turns into those indexes. Caption: "Every value is
    a number now. Could the model just use the index?"


    Everything fades. Two lines appear: `river front (2) - ocean front (0) = 2` and
    `mountain (5) - playground (3) = 2`, with the value names in their colours and
    the indexes in yellow. Red caption: "The same difference, 2, but it means nothing.
    An index is only a name." Then the lines fade and the caption becomes "One number
    is not enough. What if each value is its own dimension?"'
  notes: The last caption sets up block 7. Keep "dimension" in the caption only. The
    words say "vector in a multidimensional space".
- id: beat-07
  title: What if each value is a vector?
  say: One way to address this problem is thinking of each word as a vector in multidimensional
    space. Similar words such as ocean front and river front are close to each other
    and words that mean very different things are far apart.
  show: 'Caption: "What if each word is a vector in a multidimensional space?" Two
    axes appear from one origin, drawn as a 2-D corner (no labels on the axes).


    Arrows grow from the origin one at a time: river front and ocean front point in
    nearly the same direction (close together). Then mountain and playground, pointing
    in clearly different directions, far from each other and far from river front.
    Each arrow has its value name, in its own colour, at the tip.


    Two thin yellow arcs: a small one between river front and ocean front ("close"),
    a wide one between mountain and playground ("far").'
  notes: 'Illustrative positions, picked by hand to make the point. They are not learned.
    Scene 3, block 4 says so out loud.


    Check every label on a frame. Four arrows in a corner is where labels collide.'
pace: null
---
