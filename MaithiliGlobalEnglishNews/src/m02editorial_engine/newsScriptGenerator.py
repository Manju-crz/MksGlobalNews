
import os
import re
import json
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
from openai import OpenAI


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

load_dotenv()

API_KEY = os.getenv("OPENAI_API_KEY")

if not API_KEY:
    raise ValueError("OPENAI_API_KEY is missing from .env")

client = OpenAI(api_key=API_KEY)

RESEARCH_MODEL = os.getenv(
    "OPENAI_RESEARCH_MODEL", "gpt-6-astra"
)

WRITING_MODEL = os.getenv(
    "OPENAI_WRITING_MODEL", "gpt-6-astra"
)

OUTPUT_DIR = Path("generated_news")
OUTPUT_DIR.mkdir(exist_ok=True)


# ==========================================================
# 2. PROJECT INSTRUCTIONS
# ==========================================================

PROJECT_INSTRUCTIONS = """
You are an AI editorial assistant for
Maithili Global English News.

The publication language is English.
Maithili is the project/brand identity, not the
language of narration.

EDITORIAL REQUIREMENTS:

1. Produce original English news reports.
2. Maintain a neutral and professional tone.
3. Never reproduce complete copyrighted articles.
4. Never copy article paragraphs with minor edits.
5. Use independently structured sentences.
6. Never invent facts, figures, quotes or events.
7. Attribute statements to their original sources.
8. Distinguish allegations from established facts.
9. Identify conflicting or unverified information.
10. Preserve dates, names and factual details accurately.
11. Do not present assumptions as confirmed facts.
12. Clearly disclose information gaps.

Narration must be natural, conversational,
clear and suitable for professional English TTS.
"""


# ==========================================================
# 3. UTILITY FUNCTIONS
# ==========================================================

def create_safe_filename(headline):

    filename = re.sub(
        r"[^a-zA-Z0-9]+", "_", headline
    ).strip("_")

    return filename[:80] or "news_story"


def extract_url_citations(response):
    """
    Extract URL citations from the Responses API output.
    """

    payload = response.model_dump()
    citations = []
    seen_urls = set()

    def walk(obj):

        if isinstance(obj, dict):

            if obj.get("type") == "url_citation":

                url = obj.get("url")

                if url and url not in seen_urls:

                    citations.append({
                        "title": obj.get("title", ""),
                        "url": url
                    })

                    seen_urls.add(url)

            for value in obj.values():
                walk(value)

        elif isinstance(obj, list):

            for item in obj:
                walk(item)

    walk(payload)

    return citations


# ==========================================================
# 4. AUTOMATED NEWS RESEARCH
# ==========================================================

def research_news_story(news_story):

    headline = news_story.get("headline", "").strip()

    preferred_sources = news_story.get(
        "preferred_sources", []
    )

    if not headline:
        raise ValueError("News headline cannot be empty.")

    if not isinstance(preferred_sources, list):
        raise ValueError(
            "preferred_sources must be a list."
        )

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

    print("\nStarting automated news research...")
    print(f"Headline: {headline}")
    print(f"Preferred publishers: {preferred_source_text}")

    research_prompt = f"""
Research the following news story using live web search.

NEWS HEADLINE:
{headline}

PREFERRED PUBLISHERS:
{preferred_source_text}

RESEARCH INSTRUCTIONS:

1. Search for the exact headline and variations of it.
2. Prioritize matching articles from the preferred publishers.
3. Do not restrict research to preferred publishers.
4. Find independent corroborating reports.
5. Prefer official statements, primary documents and
   original announcements wherever available.
6. Verify the actual event and its publication date.
7. Identify the people and organizations involved.
8. Extract important dates, figures and statements.
9. Identify the latest known developments.
10. Identify conflicting or disputed information.
11. Record source URLs and publisher names.
12. Do not reproduce complete copyrighted articles.
13. Summarize facts in your own words.
14. Do not assume that a headline is accurate.
15. If the story cannot be reliably identified,
    report insufficient evidence.

IMPORTANT:

Do not invent source URLs, article titles,
publication dates, quotes or facts.

OUTPUT FORMAT:

Start your response with exactly one of:

RESEARCH_STATUS: SUFFICIENT
or
RESEARCH_STATUS: INSUFFICIENT

Then provide:

# 1. Story Identification
Explain the actual event and whether the supplied
headline accurately describes it.

# 2. Research Findings
Summarize the important verified information.

# 3. Timeline
List relevant dates and events.

# 4. Key People and Organizations
Identify the relevant stakeholders.

# 5. Important Facts and Figures
List supported figures and factual claims.

# 6. Official Statements
Include relevant statements and their attribution.

# 7. Conflicting or Unverified Information
Identify unresolved issues and information gaps.

# 8. Source Register
For every source provide:
- Publisher
- Article headline
- URL
- Publication date, if available
- Relevant information obtained

# 9. Research Conclusion
Explain what can safely be reported and what
should not be stated as fact.

Mark the research INSUFFICIENT if the story cannot
be reliably identified or lacks adequate evidence.
"""

    response = client.responses.create(
        model=RESEARCH_MODEL,

        tools=[
            {
                "type": "web_search",
                "search_context_size": "high"
            }
        ],

        tool_choice="required",

        reasoning={
            "effort": "high"
        },

        input=research_prompt,

        max_output_tokens=6000
    )

    research_text = response.output_text

    if not research_text:
        raise RuntimeError(
            "Research returned an empty response."
        )

    citations = extract_url_citations(response)

    # Build source_material automatically.
    source_material = {
        "headline": headline,
        "preferred_sources": preferred_sources,
        "research_date": datetime.now(
            timezone.utc
        ).isoformat(),
        "research_report": research_text,
        "citations": citations
    }

    if "RESEARCH_STATUS: INSUFFICIENT" in research_text.upper():

        print("\nResearch is insufficient.")
        print("News generation has been stopped.")

        research_file = (
            OUTPUT_DIR /
            f"{create_safe_filename(headline)}_research.md"
        )

        research_file.write_text(
            research_text,
            encoding="utf-8"
        )

        return None

    print("\nResearch completed successfully.")
    print(f"Sources identified: {len(citations)}")

    return source_material


# ==========================================================
# 5. GENERATE NEWS REPORT AND ENGLISH NARRATION
# ==========================================================

def generate_news_script(news_story):

    headline = news_story["headline"]

    # Step 1: Automatically collect research
    source_material = research_news_story(news_story)

    if source_material is None:
        return None

    print("\nGenerating original news report...")

    # Step 2: Prepare research data for the AI
    research_json = json.dumps(
        source_material,
        ensure_ascii=False,
        indent=2
    )

    generation_prompt = f"""
Generate an original news report and narration script
using the following research material.

ORIGINAL INPUT HEADLINE:
{headline}

RESEARCH MATERIAL:
{research_json}

Follow these output sections.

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

- VERIFIED: Supported by reliable evidence.
- ATTRIBUTED: Reported by a named source.
- DISPUTED: Reliable sources provide conflicting accounts.
- UNVERIFIED: Insufficient evidence.

Explain important information gaps.

SECTION 4: ENGLISH NARRATION SCRIPT

Convert the report into a natural,
conversational English narration script.

Requirements:
- Suitable for YouTube news narration.
- Professional and neutral language.
- Smooth transitions between paragraphs.
- Clear sentences suitable for TTS.
- No unnecessary repetition.
- Preserve factual accuracy.
- Do not introduce new facts.
- Clearly attribute important statements.

SECTION 5: SOURCES

List the source publishers and URLs supplied
in the research material.

Do not invent references.

SECTION 6: EDITORIAL NOTES

Mention:
- Claims requiring additional verification.
- Important limitations.
- Potentially sensitive reporting issues.

IMPORTANT:
If the research material does not support a claim,
do not include that claim as an established fact.
"""

    response = client.responses.create(
        model=WRITING_MODEL,

        instructions=PROJECT_INSTRUCTIONS,

        reasoning={
            "effort": "medium"
        },

        input=generation_prompt,

        max_output_tokens=6000
    )

    generated_content = response.output_text

    if not generated_content:
        raise RuntimeError(
            "News generation returned an empty response."
        )

    # ======================================================
    # 6. SAVE OUTPUT FILES
    # ======================================================

    filename = create_safe_filename(headline)

    # Save research report
    research_file = (
        OUTPUT_DIR / f"{filename}_research.md"
    )

    research_file.write_text(
        source_material["research_report"],
        encoding="utf-8"
    )

    # Save complete research metadata
    metadata_file = (
        OUTPUT_DIR / f"{filename}_sources.json"
    )

    metadata_file.write_text(
        json.dumps(
            source_material,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    # Save final generated report and narration
    output_file = (
        OUTPUT_DIR / f"{filename}_news_script.md"
    )

    output_file.write_text(
        generated_content,
        encoding="utf-8"
    )

    print("\nNews generation completed successfully!")

    print(f"Research report: {research_file}")
    print(f"Source metadata: {metadata_file}")
    print(f"News script: {output_file}")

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
            print("GENERATED NEWS REPORT")
            print("=" * 70)

            print(result)

            print("\n" + "=" * 70)
            print("PROCESS COMPLETED")
            print("=" * 70)

    except Exception as error:

        print("\nERROR:", str(error))
