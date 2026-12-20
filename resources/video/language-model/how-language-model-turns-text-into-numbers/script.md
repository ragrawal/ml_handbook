# How Language Model Turns Text Into Numbers

## Outline

Since the launch of ChatGPT, how we interact with computers is changing very fast. Underlying this techncology is however a fundamental problem of how to deal with text. ML Models are numerical equations that can handle numbers. So how can we convert text and images into numbers. This video gives a high a high level understand of how texts are converted into meaningful numbers and some of the challenges that these language model address.

## Scene 1: How does a model read text

### Block 1: A familiar interaction

When I use ChatGPT, I can type a question in plain language. That feels natural. But what does a language model actually receive when I type those words?

@manim Type “What does oceanfront mean?” into a simple chat bubble.

@manim Slide the bubble to the left and reveal a box labeled “Language model.” Pause the bubble at the model’s input as the question is asked.

### Block 2: Numbers are easy to feed in

Think about traditional ML model such as linear regression that predicts house prices. I can give it the age of a house, its size, and the number of bedrooms. Those are already numbers. But the listing also says, “Oceanfront, a short walk to school.” That tells me something useful. How do I give those words to the model?

@manim Replace the chat diagram with a house card and a box labeled “Price model.” Reveal “28 years,” “1,500 square feet,” and “2 bedrooms,” then send those numbers into the box.

@manim Reveal the listing “Oceanfront, a short walk to school.” Highlight “Oceanfront” and “walk to school,” then move the listing toward the model and pause it at the input.

### Block 3: The question this video answers

That’s what I want to understand in this video. How do we turn text into numbers that a model can learn from? Let’s start with the simplest idea: give each word a number.

@manim Keep the listing on screen and fade the rest of the diagram. Reveal the question “How do we turn text into numbers a model can learn from?”

@manim As you say “give each word a number,” pull oceanfront and school out of the listing into two rows. Leave an empty space beside each word for the next scene to fill.

## Removed scene 2: Numbers are easy to feed in

Think about traditional ML model such as linear regression that predicts house prices. I can give it the age of a house, its size, and the number of bedrooms. Those are already numbers. But the listing also says, “Oceanfront, a short walk to school.” That tells me something useful. How do I give those words to the model?

@manim Replace the chat diagram with a house card and a box labeled “Price model.” Reveal “28 years,” “1,500 square feet,” and “2 bedrooms,” then send those numbers into the box.

@manim Reveal the listing “Oceanfront, a short walk to school.” Highlight “Oceanfront” and “walk to school,” then move the listing toward the model and pause it at the input.

