import os
import re
import json
import time
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse

from dotenv import load_dotenv
from groq import Groq
from groq import APIConnectionError, APITimeoutError, RateLimitError, APIStatusError


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY is missing from your .env file. "
        "Create a GroqCloud API key and add GROQ_API_KEY=... to .env."
    )

# Groq-hosted OpenAI open-weight model.
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# Keep Groq results separate so the original GPT output is NOT overwritten.
OUTPUT_DIR = Path(os.getenv("GROQ_OUTPUT_DIR", "generated_news_groq"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Free-tier limits vary by account and may change.
# These limits keep each individual response reasonably bounded.
RESEARCH_MAX_COMPLETION_TOKENS = int(
    os.getenv("RESEARCH_MAX_COMPLETION_TOKENS", "3000")
)
WRITING_MAX_COMPLETION_TOKENS = int(
    os.getenv("WRITING_MAX_COMPLETION_TOKENS", "3500")
)

# Wait between research and writing calls to reduce the chance of
# exceeding a per-minute token limit on the free tier.
PAUSE_BETWEEN_CALLS_SECONDS = int(
    os.getenv("GROQ_PAUSE_SECONDS", "65")
)

client = Groq(api_key=GROQ_API_KEY)


# ==========================================================
# 2. PROJECT INSTRUCTIONS
# ==========================================================

PROJECT_INSTRUCTIONS = """
You are an AI editorial assistant for Maithili Global English News.

The publication language is English.
Maithili is the project/brand identity, not the language of narration.

EDITORIAL REQUIREMENTS:

1. Produce original English news reports.
2. Maintain a neutral, factual and professional tone.
3. Never reproduce complete copyrighted articles.
4. Never copy article paragraphs with minor edits.
5. Use independently structured sentences.
6. Never invent facts, figures, quotes, URLs or events.
7. Attribute statements to their original sources.
8. Distinguish allegations from established facts.
9. Identify conflicting or unverified information.
10. Preserve dates, names and factual details accurately.
11. Do not present assumptions as confirmed facts.
12. Clearly disclose information gaps.
13. Do not claim that a source was independently verified unless
    the source material actually supports that conclusion.

Narration must be natural, conversational, clear and suitable
for professional English text-to-speech.
Do not include section labels, source URLs, citations, research
notes or editorial instructions in the narration itself.
"""


# ==========================================================
# 3. UTILITY FUNCTIONS
# ==========================================================

def create_safe_filename(headline):
    """Convert a headline into a Windows-safe filename."""
    filename = re.sub(r"[^a-zA-Z0-9]+", "_", headline).strip("_")
    return filename[:100] or "news_story"


def extract_urls(text):
    """Extract unique HTTP/HTTPS URLs from model output."""
    raw_urls = re.findall(r"https?://[^\s<>\]\[\"']+", text or "")
    urls = []
    seen = set()

    for raw_url in raw_urls:
        url = raw_url.rstrip(".,;:!?)")
        if url not in seen:
            seen.add(url)
            urls.append(url)

    return urls


def build_source_metadata(research_text):
    """Build a simple source register from URLs explicitly returned."""
    urls = extract_urls(research_text)
    sources = []

    for url in urls:
        try:
            domain = urlparse(url).netloc.lower()
        except Exception:
            domain = ""

        sources.append({
            "publisher_or_domain": domain,
            "title": "",
            "url": url
        })

    return sources


def call_groq_with_retry(**kwargs):
    """
    Call Groq and retry transient rate-limit/network errors.
    Does not retry authentication or invalid-model errors.
    """
    max_attempts = 4

    for attempt in range(1, max_attempts + 1):
        try:
            return client.chat.completions.create(**kwargs)

        except RateLimitError as error:
            if attempt == max_attempts:
                raise

            wait_seconds = min(60 * attempt, 180)
            print(
                f"\nGroq rate limit reached. "
                f"Waiting {wait_seconds} seconds before retry "
                f"({attempt}/{max_attempts - 1})..."
            )
            time.sleep(wait_seconds)

        except (APIConnectionError, APITimeoutError):
            if attempt == max_attempts:
                raise

            wait_seconds = 10 * attempt
            print(
                f"\nTemporary Groq connection issue. "
                f"Retrying in {wait_seconds} seconds..."
            )
            time.sleep(wait_seconds)

    raise RuntimeError("Groq request failed after retry attempts.")


def get_response_text(response):
    """Safely obtain the assistant's text from a Groq chat completion."""
    if not response.choices:
        raise RuntimeError("Groq returned no completion choices.")

    content = response.choices[0].message.content

    if not content or not content.strip():
        raise RuntimeError("Groq returned an empty response.")

    return content.strip()


def research_status_is_insufficient(research_text):
    """
    Detect an explicit INSUFFICIENT status.
    The prompt asks the model to put the status at the beginning.
    """
    first_part = (research_text or "")[:1200].upper()
    return bool(
        re.search(r"RESEARCH_STATUS\s*:\s*INSUFFICIENT", first_part)
    )


def extract_narration(generated_content):
    """
    Extract only SECTION 4 from the complete editorial document.
    Section 5 is the stopping boundary.
    """
    pattern = (
        r"SECTION\s*4\s*:\s*ENGLISH\s+NARRATION\s+SCRIPT"
        r"\s*(.*?)"
        r"(?=SECTION\s*5\s*:|$)"
    )

    match = re.search(
        pattern,
        generated_content,
        flags=re.IGNORECASE | re.DOTALL
    )

    if not match:
        raise ValueError(
            "Could not find SECTION 4: ENGLISH NARRATION SCRIPT. "
            "The complete editorial output has been saved for inspection."
        )

    narration = match.group(1).strip()

    # Remove common non-spoken editorial prefaces.
    cleaned_lines = []
    for line in narration.splitlines():
        stripped = line.strip()

        if not stripped:
            cleaned_lines.append("")
            continue

        # Remove a draft/production note such as:
        # *Draft for Maithili Global English News...*
        if re.match(
            r"^\*?\s*(draft for|narration draft|voiceover note|"
            r"production note)\b",
            stripped,
            flags=re.IGNORECASE
        ):
            continue

        # Remove Markdown heading markers if any appear inside Section 4.
        stripped = re.sub(r"^#{1,6}\s*", "", stripped)

        # Remove Markdown bold/italic markers without changing words.
        stripped = stripped.replace("**", "").replace("__", "")
        stripped = stripped.replace("*", "").replace("_", "")

        cleaned_lines.append(stripped)

    narration = "\n".join(cleaned_lines).strip()

    if not narration:
        raise ValueError("The extracted narration is empty.")

    return narration


def save_text(path, content):
    path.write_text(content, encoding="utf-8")


# ==========================================================
# 4. AUTOMATED NEWS RESEARCH USING GROQ BROWSER SEARCH
# ==========================================================

def research_news_story(news_story):

    headline = news_story.get("headline", "").strip()
    preferred_sources = news_story.get("preferred_sources", [])

    if not headline:
        raise ValueError("News headline cannot be empty.")

    if not isinstance(preferred_sources, list):
        raise ValueError("preferred_sources must be a list.")

    preferred_sources = [
        source.strip()
        for source in preferred_sources
        if isinstance(source, str) and source.strip()
    ]

    preferred_source_text = (
        ", ".join(preferred_sources)
        if preferred_sources
        else "No preferred publishers specified"
    )

    print("\nStarting automated news research using GroqCloud...")
    print(f"Model: {GROQ_MODEL}")
    print(f"Headline: {headline}")
    print(f"Preferred publishers: {preferred_source_text}")

    research_prompt = f"""
You are conducting live news research for Maithili Global English News.

NEWS HEADLINE:
{headline}

PREFERRED PUBLISHERS:
{preferred_source_text}

RESEARCH INSTRUCTIONS:

1. Use live browser search. Do not answer from memory alone.
2. Search for the exact headline and meaningful variations.
3. Prioritize relevant reporting from the preferred publishers.
4. Do not restrict research exclusively to preferred publishers.
5. Find independent corroborating reports from reputable publishers.
6. Prefer official statements, primary documents and original
   announcements wherever available.
7. Identify the actual event and check whether the supplied headline
   accurately describes it.
8. Verify publication dates and event dates separately.
9. Identify people and organizations involved.
10. Extract important dates, figures and attributed statements.
11. Identify the latest developments available at research time.
12. Identify conflicting, disputed and unverified information.
13. Include direct source URLs in the Source Register.
14. Never invent source URLs, article titles, publication dates,
    quotes, figures or facts.
15. Do not reproduce complete copyrighted articles.
16. Summarize facts in your own words.
17. If the story cannot be reliably identified or evidence is inadequate,
    mark the research INSUFFICIENT.

IMPORTANT SOURCE RULES:

- A search result snippet is not equivalent to reading the full article.
- Do not claim to have accessed a source if you did not.
- Distinguish primary sources from secondary reporting.
- State clearly when a source could not be accessed.
- A preferred publisher being listed does not mean it published a
  matching article. State whether matching preferred-publisher coverage
  was actually found.
- Provide direct URLs for sources that you actually used.

OUTPUT FORMAT:

Start with exactly one of these lines:
RESEARCH_STATUS: SUFFICIENT
or
RESEARCH_STATUS: INSUFFICIENT

Then provide:

# 1. Story Identification
# 2. Research Findings
# 3. Timeline
# 4. Key People and Organizations
# 5. Important Facts and Figures
# 6. Official Statements
# 7. Conflicting or Unverified Information
# 8. Source Register

For every source in the Source Register include:
- Publisher
- Article headline or document title
- Direct URL
- Publication date, if available
- Relevant information obtained
- Whether it is a primary or secondary source

# 9. Research Conclusion

Explain what can safely be reported and what should not be stated as fact.
"""

    response = call_groq_with_retry(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a careful professional news researcher. "
                    "Use browser search and never fabricate evidence."
                )
            },
            {
                "role": "user",
                "content": research_prompt
            }
        ],
        tools=[
            {
                "type": "browser_search"
            }
        ],
        tool_choice="required",
        reasoning_effort="low",
        temperature=1,
        top_p=1,
        max_completion_tokens=RESEARCH_MAX_COMPLETION_TOKENS,
        stream=False
    )

    research_text = get_response_text(response)
    sources = build_source_metadata(research_text)

    source_material = {
        "headline": headline,
        "preferred_sources": preferred_sources,
        "research_date": datetime.now(timezone.utc).isoformat(),
        "research_model": GROQ_MODEL,
        "research_report": research_text,
        "citations": sources,
        "source_count": len(sources)
    }

    if research_status_is_insufficient(research_text):
        print("\nResearch status: INSUFFICIENT")
        print("Editorial generation has been stopped.")

        filename = create_safe_filename(headline)
        research_file = OUTPUT_DIR / f"{filename}_research.md"
        metadata_file = OUTPUT_DIR / f"{filename}_sources.json"

        save_text(research_file, research_text)
        save_text(
            metadata_file,
            json.dumps(source_material, ensure_ascii=False, indent=4)
        )

        print(f"Research report: {research_file}")
        print(f"Source metadata: {metadata_file}")

        return None

    if not sources:
        print(
            "\nWARNING: No direct URLs were extracted from the research "
            "response. The report will be retained, but source references "
            "must be checked manually."
        )

    print("\nResearch completed.")
    print(f"Unique direct URLs extracted: {len(sources)}")

    return source_material


# ==========================================================
# 5. GENERATE EDITORIAL REPORT AND NARRATION USING GROQ
# ==========================================================

def generate_news_script(news_story):

    headline = news_story["headline"]

    # Step 1: Conduct live research.
    source_material = research_news_story(news_story)

    if source_material is None:
        return None

    # Reduce the chance of exceeding Groq's per-minute token allowance.
    if PAUSE_BETWEEN_CALLS_SECONDS > 0:
        print(
            f"\nWaiting {PAUSE_BETWEEN_CALLS_SECONDS} seconds "
            "before the editorial-generation request..."
        )
        time.sleep(PAUSE_BETWEEN_CALLS_SECONDS)

    print("\nGenerating original news report and English narration...")

    research_json = json.dumps(
        source_material,
        ensure_ascii=False,
        indent=2
    )

    generation_prompt = f"""
Create a complete, original news editorial document and a separate
spoken narration section using the research material below.

ORIGINAL INPUT HEADLINE:
{headline}

RESEARCH MATERIAL:
{research_json}

STRICT REQUIREMENTS:

1. Use only information supported by the supplied research material.
2. Do not introduce new facts, quotes, dates or figures.
3. Attribute statements to named sources.
4. Clearly distinguish verified, attributed, disputed and unverified
   claims.
5. If the research does not independently establish a claim, do not
   label it VERIFIED.
6. Preserve source URLs exactly as supplied.
7. Do not invent sources.
8. If a source was inaccessible or not independently checked, disclose
   that limitation.
9. The narration must be natural, conversational English suitable for
   YouTube news narration and professional TTS.
10. The narration must NOT speak section headings, source lists,
    verification tables, citations, URLs or editorial notes.
11. Do not put a draft note or production instruction inside the
    narration section.
12. Do not exaggerate or sensationalize the story.

OUTPUT THE FOLLOWING SIX SECTIONS WITH THESE EXACT HEADINGS:

SECTION 1: ORIGINAL NEWS HEADLINE

Generate an accurate, concise and engaging headline.

SECTION 2: NEWS RESEARCH REPORT

Include:
- What happened?
- Who is involved?
- When and where did it happen?
- Why is it important?
- Relevant background.
- Official responses, if available.
- Wider implications.
- Current status and unresolved questions.

SECTION 3: FACT VERIFICATION

Classify important claims as:
- VERIFIED: Supported by reliable evidence in the supplied research.
- ATTRIBUTED: Reported by a named source but not independently
  established by the supplied material.
- DISPUTED: Reliable sources provide conflicting accounts.
- UNVERIFIED: Insufficient evidence.

Explain important information gaps. Do not force claims into VERIFIED.

SECTION 4: ENGLISH NARRATION SCRIPT

Provide ONLY the spoken narration paragraphs in this section.
Do not include a section title inside the narration body, a draft note,
bullet-point production directions, citations, URLs or source lists.
Write a coherent news narration with a clear opening, logical
transitions and a concise closing.

SECTION 5: SOURCES

List the source publishers, article/document titles and direct URLs
from the research material. Do not invent references.

SECTION 6: EDITORIAL NOTES

Mention claims requiring additional verification, important limitations,
sensitive reporting issues and any follow-up checks required before
publication.
"""

    response = call_groq_with_retry(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": PROJECT_INSTRUCTIONS
            },
            {
                "role": "user",
                "content": generation_prompt
            }
        ],
        reasoning_effort="medium",
        temperature=1,
        top_p=1,
        max_completion_tokens=WRITING_MAX_COMPLETION_TOKENS,
        stream=False
    )

    generated_content = get_response_text(response)

    # ======================================================
    # 6. SAVE OUTPUT FILES
    # ======================================================

    filename = create_safe_filename(headline)

    research_file = OUTPUT_DIR / f"{filename}_research.md"
    metadata_file = OUTPUT_DIR / f"{filename}_sources.json"
    output_file = OUTPUT_DIR / f"{filename}_news_script.md"
    narration_file = OUTPUT_DIR / f"{filename}_narration.txt"

    # Save the original research response.
    save_text(
        research_file,
        source_material["research_report"]
    )

    # Save source metadata and research details.
    save_text(
        metadata_file,
        json.dumps(
            source_material,
            ensure_ascii=False,
            indent=4
        )
    )

    # Save the complete editorial document.
    save_text(output_file, generated_content)

    # Extract and save only the spoken narration.
    narration_text = extract_narration(generated_content)
    save_text(narration_file, narration_text)

    print("\nNews generation completed successfully!")
    print(f"Research report: {research_file}")
    print(f"Source metadata: {metadata_file}")
    print(f"Complete news report: {output_file}")
    print(f"Narration-only text: {narration_file}")
    print(f"Source URLs recorded: {source_material['source_count']}")

    return generated_content


# ==========================================================
# 7. MAIN EXECUTION
# ==========================================================

if __name__ == "__main__":

    news_story = {
        "headline": (
            "Trump backs return of ex-Nvidia boss "
            "after 'Bring Jensen Back' campaign launched"
        ),

        "preferred_sources": [
            "bbc.com"
        ],

        "research_required": True
    }

    try:
        result = generate_news_script(news_story)

        if result:
            print("\n" + "=" * 70)
            print("GENERATED NEWS REPORT - GROQCLOUD")
            print("=" * 70)
            print(result)

            print("\n" + "=" * 70)
            print("PROCESS COMPLETED")
            print("=" * 70)

    except RateLimitError as error:
        print("\nGROQ RATE LIMIT ERROR:")
        print(error)
        print(
            "\nYou may have reached the free-tier request or token limit. "
            "Check your GroqCloud limits and try again later."
        )

    except APIStatusError as error:
        print("\nGROQ API ERROR:")
        print(f"HTTP status: {error.status_code}")
        print(error)

        if error.status_code == 401:
            print("Check whether GROQ_API_KEY in your .env file is correct.")
        elif error.status_code == 404:
            print(
                "The selected model may not be available to your account. "
                "Check the current Groq model catalogue."
            )

    except Exception as error:
        print("\nERROR:", str(error))
        raise

