from typing import List

# MAXIMUM CONTEXT BUDGET
MAX_CONTEXT_WORDS = 50


# CONVERSATION HISTORY
conversation = [
    "The user likes Toyota hybrid cars.",
    "The user is planning a vacation.",
    "The user is building a FastAPI application.",
    "The FastAPI application runs on port 8000.",
    "The application uses Python 3.12.",
    "The user recently learned Docker.",
    "The user likes biryani.",
    "The FastAPI project has a requirements.txt file.",
    "The user wants to deploy the FastAPI application.",
    "The application needs Docker deployment.",
]


# COUNT WORDS
def count_words(text: str) -> int:
    return len(text.split())


# BUILD LIMITED CONTEXT
def build_context(messages: List[str], max_words: int) -> str:
    selected_messages = []
    current_words = 0

    # Read latest messages first
    for message in reversed(messages):
        message_words = count_words(message)
        if current_words + message_words <= max_words:
            selected_messages.append(message)
            current_words += message_words

    # Restore original order
    selected_messages.reverse()
    return "\n".join(selected_messages)


# CREATE CONTEXT
final_context = build_context(conversation, MAX_CONTEXT_WORDS)


# DISPLAY RESULT
print("\nFINAL CONTEXT")
print("-" * 50)

print(final_context)

print("\nTOTAL WORDS:", count_words(final_context))
