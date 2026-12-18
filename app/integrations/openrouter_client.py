import json
import os

import requests

from app.core.grammar_class_data import GRAMMAR_CLASS_SLUGS

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3.5-lightning:free")


def _request_json(prompt: str) -> dict:
    response = requests.post(
        OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": OPENROUTER_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        },
    )

    response.raise_for_status()
    data = response.json()
    content = data["choices"][0]["message"]["content"]
    content = content.replace("```json", "").replace("```", "").strip()
    return json.loads(content)


def build_sentences_prompt(word: str) -> str:
    """The enrichment prompt; the grammar class slugs come from GRAMMAR_CLASSES."""
    return f"""
    You are an English vocabulary assistant.

    Task:
    1. Check if the word \"{word}\" is a valid English word.
    2. If it is misspelled, suggest the correct spelling.
    3. Provide the Brazilian Portuguese and the Spanish (Spain) translations of the corrected word.
    4. Create 3 very simple English sentences using the corrected word.
    5. Provide a Brazilian Portuguese and a Spanish (Spain) translation of each sentence.
    6. Classify the corrected word into exactly one grammatical class using one of these slugs:
       {", ".join(GRAMMAR_CLASS_SLUGS)}.

    Return ONLY JSON with this shape, where \"translation\" is the Portuguese one:

    {{
      \"valid\": true,
      \"correct_word\": \"\",
      \"translation\": \"\",
      \"spanish\": \"\",
      \"grammar_class_slug\": \"\",
      \"sentences\": [
        {{\"english\": \"\", \"portuguese\": \"\", \"spanish\": \"\"}}
      ]
    }}
    """


def generate_sentences(word: str):
    return _request_json(build_sentences_prompt(word))


def generate_short_text(topic: str):
    prompt = f"""
    You are an English writing assistant.

    Task:
    1. Write one short beginner-friendly English text about \"{topic}\".
    2. The text should be 3 to 5 short sentences.
    3. Provide a natural Brazilian Portuguese translation and a natural Spanish (Spain) translation of the whole text.

    Return ONLY JSON with this shape:

    {{
      \"english\": \"\",
      \"portuguese\": \"\",
      \"spanish\": \"\"
    }}
    """

    return _request_json(prompt)
