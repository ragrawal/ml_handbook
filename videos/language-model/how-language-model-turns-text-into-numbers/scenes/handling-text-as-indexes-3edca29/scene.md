---
title: Handling Text As Indexes
class: StudioScene
beats:
- id: beat-1d2dfcade047
  title: ''
  say: To develop the intuition of how to convert text into numbers, let's consider
    a typical housing dataset.
  show: 'Display a housing dataset with 8 rows and populated with reasonable value
    of house age, size and number of bedrooms and price. Highlight price with yellow
    color. Also include house ID as the first column. '
  notes: ''
- id: beat-d454f3bdca2e4dedbe05cae8069bca78
  title: ''
  say: 'Let''s assume we have an additional information that describes the view from
    the front of the house. This particular field can take several different possible
    values. '
  show: 'Between bedrooms and price, add another column for "frontview" and randomly
    populate the rows with one of the following values "lake", river, school, "mountain".
    Move price to the right to make space for frontview. Use different colors to highlight
    different values. '
  notes: ''
- id: beat-7fea416d3ea64f6cac944044bff7fc97
  title: ''
  say: 'An idea someone can propose is to convert text into random numeric values
    so that we can use it in our numerical equation. One way to do this is to identify
    unique values and assign them index number and replace textual values with index
    position. '
  show: 'Remove age, size, bedroom and price column and move the remaining dataset
    to the left.  On the right create a new list for front view. Initially it will
    be empty and then we have individual values from the dataset flying to the list.
    If the value exists then it gets dropped to that otherwise it gets added to the
    bottom of the list. As we add a new value, we assign an index number to the value.
    Once all the 8 houses are processed, we fly the numerical values from the list
    to the frontview column and overwrite the frontview with the associated numerical
    value. Make sure to keep consistent color for the front view values. '
  notes: ''
- id: beat-090d82e7123347b79a0636e9c257140e
  title: ''
  say: There is a problem with this approach. These numerical indexes have no meaning.
    For instance, consider the distance between river and lake and river and mountain.
    While they both are 1, we know that lake is much similar to river than a mountain
  show: "Transition into a blank page and show following two equations \n| river (1)\
    \ - lake (2)| = | river (1) - mountain (0) | = 1\n\ncaption: Numerical Indexes\
    \ carry no meaningful information. "
  notes: ''
music:
  volume: 5.0
---
