
from openai import OpenAI

client = OpenAI()

# Create a persistent API conversation
conversation = client.conversations.create()

# Save this ID in PostgreSQL
conversation_id = conversation.id

# First interaction
response = client.responses.create(
    model="gpt-6-luna",
    conversation=conversation_id,
    instructions="""
    You are the editorial assistant
    for Maithili Global News.
    Follow our project editorial guidelines.
    Generate original Maithili news scripts.
    """,
    input="Prepare an original report about a news story."
)

print(response.output_text)

# Subsequent interaction:
# Reuse the same conversation ID
response2 = client.responses.create(
    model="gpt-6-luna",
    conversation=conversation_id,
    instructions="""
    You are the editorial assistant
    for Maithili Global News.
    Follow our project editorial guidelines.
    """,
    input="Now convert that report into natural Maithili."
)

print(response2.output_text)
