import pytest

from app.rag.smalltalk import detect_smalltalk, strip_leading_greeting


@pytest.mark.parametrize(
    "message",
    ["hi", "Hello!", "hey", "good morning", "goodmrng", "goodevng", "goodafternoon",
     "Good Evening", "Hellooo", "thanks", "bye", "how are you", "who are you", "help"],
)
def test_greetings_and_small_talk_are_detected(message):
    assert detect_smalltalk(message)


@pytest.mark.parametrize(
    "message",
    ["What are the eligibility requirements for a house loan?", "house loan", "help with loan",
     "interest rate", "What is ZX Bank's stock price tomorrow?", "evening banking hours"],
)
def test_real_questions_are_not_small_talk(message):
    assert detect_smalltalk(message) is None


def test_time_of_day_is_respected():
    assert detect_smalltalk("good morning").startswith("Good morning")
    assert detect_smalltalk("goodevng").startswith("Good evening")


def test_leading_greeting_is_stripped_from_real_questions():
    assert strip_leading_greeting("Hi, what documents does a house loan need?") == "what documents does a house loan need?"
    assert strip_leading_greeting("High interest rates?") == "High interest rates?"
    assert strip_leading_greeting("hello") == "hello"
