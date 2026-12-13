# Tokenizer video: cue sheet

One row per moment on screen, in the order it happens. "When you say" is the idea from the
chapter that the moment goes with. Durations are the animation's own pacing at the moment
(about 3 min 20 s in total); to give yourself more room, add `self.wait(n)` where you need it
in `animations/tokenizer.py`.

Each beat is one method of the `Tokenizer` scene and one section file, so you can cut,
reorder and stretch them in your video editor:

    uv run poe render-video Tokenizer --save_sections

All numbers (ids, counts, vocabulary sizes) come from the same code as the notebook.
Illustrative only: the housing table in beat 1 and the vector values in beat 4.

---

## 1. Paragraph in, numbers out? (11 s)  `paragraph_vs_numbers`
Chapter: intro.

| When you say | On screen |
|---|---|
| "Earlier chapters used structured data" | Housing table (sqft, bedrooms, age) feeds a linear regression box; a price comes out |
| "But what about a paragraph?" | Table turns into three sentences about a bank; price becomes `???` |
| "Every model needs numbers" | Yellow question: "What are the numbers?" |

## 2. One-hot encoding (16 s)  `one_hot`
Chapter: From Categories to Vectors, Problem 1.

| When you say | On screen |
|---|---|
| "One way is one-hot encoding" | riverfront / oceanfront / yard / school table; the 1s light up yellow |
| "10 keys need 10 dimensions ... 500,000 words" | Three lines appear; the last one is red |
| "A 20-word sentence takes 10 million numbers" | Six rows of 48 cells, one yellow cell each; the total appears in yellow |

## 3. Dense vectors and meaning (18 s)  `dense_vectors`
Chapter: Problems 1 and 2.

| When you say | On screen |
|---|---|
| "Allow any value, not just 0 and 1" | Same four keys in two columns (1, 0, 0.5 ...) |
| "Now put them on a plane" | Table shrinks to the corner; axes and four coloured arrows appear |
| "Cosine measures similarity" | Yellow angle arcs; results appear one by one: 0.00, 0.89, 0.45 |
| "Both are waterfront, yet ..." | Yellow sentence at the bottom |

## 4. Same word, two meanings (14 s)  `same_word_two_meanings`
Chapter: Problem 3, Where This Section Is Going.

| When you say | On screen |
|---|---|
| "bank means two things" | Two sentences with "bank" in yellow |
| "Word2Vec gives one vector" | Both arrows point at one vector box |
| "ELMo and BERT: one vector per occurrence" | The box splits into two different vectors |
| "Over the next three chapters" | Roadmap cards for Chapters 6, 7, 8; Chapter 6 lights up |

## 5. What should the keys be? (19 s)  `what_are_keys`
Chapter: What Should the Keys Be?, What Does a Tokenizer Do?

| When you say | On screen |
|---|---|
| "8 words, 7 unique keys" | The sentence as word boxes; the two "the" boxes flash |
| "outstand, outstanding, outstandingly" | Three separate keys; red note says they look unrelated |
| "Break words into common pieces" | The row turns into `outstanding` + `##ly` |
| "A tokenizer has two jobs" | "The boy walked to the park." encodes down to ids 2, 24, 25, 9, 2, 26; decode arrow goes back to text |

## 6. Tokenizer v1: look every word up (24 s)  `word_lookup_breaks`
Chapter: Tokenizer v1, What Goes Wrong With v1?

| When you say | On screen |
|---|---|
| "Look each word up in the vocabulary" | "Tom walks to the bank." with a vocabulary panel; a yellow box moves to each word's id |
| "walks was never in the corpus" | The box turns red on `[UNK]` (id 1); "walks is not in the vocabulary" |
| "The model sees tom [UNK] to the bank" | Token row with a red `[UNK]` |
| "walked and walking are unrelated ids" | Yellow note with ids 25 and 40 |
| "What can we do about a new word?" | Three options; option 3 (break into known pieces) is highlighted |

## 7. How big should a token be? (13 s)  `words_chars_subwords`
Chapter: Finding the Right Number of Tokens, Why Not Split Into Characters?

| When you say | On screen |
|---|---|
| "Words: small sequences, unknown words" | Word row with `[UNK]`; vocabulary 154, 6.5 tokens per sentence |
| "Characters: tiny vocabulary, 5x longer" | 21 character boxes; vocabulary 24, 31.0 tokens |
| "Subwords are in between" | `tom walk ##s to the bank`; vocabulary 198, 10.8 tokens |
| "Subword vocabulary is larger here, only because the corpus is tiny" | Grey note at the bottom |

## 8. Learning subwords with BPE (30 s)  `bpe_merges`
Chapter: Tokenizer v2, Learning the Vocabulary.

| When you say | On screen |
|---|---|
| "Start with every word as characters" | Four words (walked, walking, jumped, jumping) as character boxes with their counts |
| "Count every adjacent pair" | Panel on the right with the three most frequent pairs |
| "Merge the most frequent one" | The winning pair turns yellow in every word, then merges |
| "Repeat" (8 times) | New piece is added to the "new pieces" list: wa, wal, walk, ##ed, walked, ##in, ##ing, ju |
| "Frequent endings become tokens" | `##ed` and `##ing` appear as their own pieces |

## 9. Longest match first (26 s)  `longest_match`
Chapter: Encoding a Word.

| When you say | On screen |
|---|---|
| "Take the longest piece in the vocabulary" | "painter" letters with a yellow bracket; the bracket shrinks one letter at a time; each try is listed with "no" or "found" |
| "paint matches, then continue" | Letters turn teal; `paint` and `##er` appear in the result row |
| "A character we never saw" | Same for "naïve"; the tries for `##ï` all fail |
| "The whole word becomes [UNK]" | Red `[UNK]` with a note |

## 10. Special tokens and batching (27 s)  `special_tokens_and_batching`
Chapter: Why Do We Need Special Tokens?, Putting It Together, Batching.

| When you say | On screen |
|---|---|
| "Each special token solves one problem" | Five cards: `[PAD]` 0, `[UNK]` 1, `[CLS]` 2, `[SEP]` 3, `[MASK]` 4, each with its purpose |
| "A sentence pair" | Two sentences; token, input_ids, token_type_ids and attention_mask rows appear (two halves of 10 positions) |
| "token_type_ids mark sentence B" | Orange boxes on the 1s |
| "Padding and the attention mask" | Pad positions show a red 0 in the mask |
| "A batch is a matrix" | input_ids and attention_mask for three sentences (3 x 12); red zeros mark padding |
| "Long sentences are truncated" | Yellow note with the cut sentence: "the children are dancing together" |

---

## Not animated (talk over a slide or the notebook)
Checking against the Hugging Face `tokenizers` library, pre-trained BERT, the table of other
tokenizers, and "More Things to Consider".
