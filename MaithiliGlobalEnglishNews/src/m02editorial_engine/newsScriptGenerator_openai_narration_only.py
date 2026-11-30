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
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================================
# 2. PROJECT INSTRUCTIONS
# ==========================================================

PROJECT_INSTRUCTIONS = """
You are an AI editorial assistant for Maithili Global English News.

The publication language is English.
Maithili is the project/brand identity, not the language of narration.

EDITORIAL REQUIREMENTS:

1. Produce original English news narration.
2. Maintain a neutral, accurate and professional tone.
3. Never reproduce complete copyrighted articles.
4. Never copy article paragraphs with minor edits.
5. Use independently structured sentences.
6. Never invent facts, figures, quotes or events.
7. Attribute statements to their original sources.
8. Distinguish allegations from established facts.
9. Identify conflicting or unverified information.
10. Preserve dates, names and factual details accurately.
11. Do not present assumptions as confirmed facts.
12. Clearly disclose material information gaps.

The final narration must sound natural when read aloud.
Use conversational but professional English, clear sentences,
smooth transitions and punctuation suitable for TTS.
"""


# ==========================================================
# 3. UTILITY FUNCTIONS
# ==========================================================

def create_safe_filename(headline):
    """Convert a headline into a Windows-safe filename."""

    filename = re.sub(
        r"[^a-zA-Z0-9]+", "_", headline
    ).strip("_")

    return filename[:80] or "news_story"


def extract_url_citations(response):
    """Extract URL citations returned by the Responses API."""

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


def clean_narration(text):
    """
    Remove accidental Markdown fences or a generic narration heading.
    The writing prompt already asks the model to return narration only.
    """

    text = (text or "").strip()

    # Remove Markdown code fences if the model accidentally adds them.
    text = re.sub(r"^\s*```(?:text|markdown)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```\s*$", "", text)

    # Remove a generic heading if one is accidentally included.
    text = re.sub(
        r"^\s*(?:#+\s*)?(?:FINAL\s+)?"
        r"(?:ENGLISH\s+)?NARRATION(?:\s+SCRIPT)?\s*:?\s*\n+",
        "",
        text,
        count=1,
        flags=re.I
    )

    return text.strip()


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

    print("\nStarting automated news research...")
    print(f"Headline: {headline}")
    print(f"Preferred publishers: {preferred_source_text}")

    current_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    research_prompt = f"""
Research the following news story using live web search.

CURRENT DATE (UTC):
{current_date}

NEWS HEADLINE:
{headline}

PREFERRED PUBLISHERS:
{preferred_source_text}

RESEARCH INSTRUCTIONS:

1. Search for the exact headline and variations of it.
2. Prioritize matching articles from the preferred publishers.
3. Do not restrict research to preferred publishers.
4. Find independent corroborating reports.
5. Prefer official statements, primary documents and original
   announcements wherever available.
6. Verify the actual event date separately from each article's
   publication date.
7. Identify the people and organizations involved.
8. Extract important dates, figures and statements.
9. Identify the latest known developments as of the current date.
10. Identify conflicting or disputed information.
11. Record source URLs and publisher names.
12. Do not reproduce complete copyrighted articles.
13. Summarize facts in your own words.
14. Do not assume that a headline is accurate.
15. Do not confuse a historical event with the current news event.
16. If the story cannot be reliably identified, report insufficient
    evidence.

IMPORTANT:

- Do not invent source URLs, article titles, publication dates,
  quotes or facts.
- Distinguish the article's publication date from the date on which
  the reported event occurred.
- Do not assign a date to an event unless the sources support it.
- Attribute allegations and claims to the person or publisher
  making them.
- If sources disagree, explain the disagreement rather than choosing
  one account without evidence.

OUTPUT FORMAT:

Start your response with exactly one of:

RESEARCH_STATUS: SUFFICIENT
or
RESEARCH_STATUS: INSUFFICIENT

Then provide:

# 1. Story Identification
Explain the actual event and whether the supplied headline accurately
describes it. State the relevant publication date and event date
separately when available.

# 2. Research Findings
Summarize the important supported information.

# 3. Timeline
List relevant dates and events. Clearly distinguish current events
from historical background.

# 4. Key People and Organizations
Identify the relevant stakeholders.

# 5. Important Facts and Figures
List supported figures and factual claims, with attribution.

# 6. Official Statements
Include relevant statements and their attribution.

# 7. Conflicting or Unverified Information
Identify unresolved issues and information gaps.

# 8. Source Register
For every source provide:
- Publisher
- Article headline
- Complete URL
- Publication date, if available
- Relevant information obtained

# 9. Research Conclusion
Explain what can safely be reported and what should not be stated
as fact.

Mark the research INSUFFICIENT if the story cannot be reliably
identified or lacks adequate evidence.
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
        raise RuntimeError("Research returned an empty response.")

    citations = extract_url_citations(response)

    source_material = {
        "headline": headline,
        "preferred_sources": preferred_sources,
        "research_date": datetime.now(timezone.utc).isoformat(),
        "research_report": research_text,
        "citations": citations
    }

    if "RESEARCH_STATUS: INSUFFICIENT" in research_text.upper():

        print("\nResearch is insufficient.")
        print("Narration generation has been stopped.")

        # Keep the research report only when research fails, so the
        # reason for stopping can be reviewed. No metadata files are
        # created during a successful run.
        failure_file = (
            OUTPUT_DIR /
            f"{create_safe_filename(headline)}_research_insufficient.md"
        )

        failure_file.write_text(
            research_text,
            encoding="utf-8"
        )

        print(f"Research diagnostic: {failure_file}")
        return None

    print("\nResearch completed successfully.")
    print(f"Source citations captured: {len(citations)}")

    return source_material


# ==========================================================
# 5. GENERATE FINAL ENGLISH NARRATION ONLY
# ==========================================================

def generate_news_script(news_story):

    headline = news_story["headline"]

    # Step 1: Research the story internally.
    source_material = research_news_story(news_story)

    if source_material is None:
        return None

    print("\nGenerating final English narration...")

    research_json = json.dumps(
        source_material,
        ensure_ascii=False,
        indent=2
    )

    generation_prompt = f"""
Create the FINAL ENGLISH NEWS NARRATION SCRIPT using the research
material below.

ORIGINAL INPUT HEADLINE:
{headline}

RESEARCH MATERIAL:
{research_json}

YOUR TASK:

Write one polished, original, ready-to-record news narration.

EDITORIAL REQUIREMENTS:

1. Use only information supported by the research material.
2. Preserve the correct event dates, publication dates, names,
   figures and sequence of events.
3. Do not confuse historical background with the current event.
4. Do not add facts from memory or outside the supplied research.
5. Attribute important claims to the relevant publisher,
   organization or person.
6. Treat allegations as allegations, not established facts.
7. If reliable sources disagree, use careful wording that reflects
   the disagreement.
8. Do not describe a claim as independently verified unless the
   research supports that classification.
9. Do not overstate the significance of the story.
10. Avoid repetition, filler and sensational language.
11. Use natural, conversational and professional English.
12. Make the narration smooth and easy for a human presenter
    or text-to-speech system to read aloud.
13. Use short-to-medium sentences and natural paragraph breaks.
14. Start with a compelling but factual opening.
15. Explain what happened, the relevant context, why it matters
    and what happens next, where the research supports it.
16. End with a concise closing thought. Do not add a channel
    sign-off or promotional message.

OUTPUT RULES — VERY IMPORTANT:

- Return ONLY the final narration script.
- Do NOT include the original headline as a heading.
- Do NOT include section numbers or section labels.
- Do NOT include a research report.
- Do NOT include a fact-verification table.
- Do NOT include a source list or URLs.
- Do NOT include metadata, editorial notes or explanations.
- Do NOT include labels such as "SECTION 4" or
  "ENGLISH NARRATION SCRIPT".
- Do NOT wrap the narration in Markdown code fences.
- The first line must be the actual spoken narration.
- The entire response must be ready to save as a plain .txt file
  and send directly to the TTS engine.

If the research is insufficient to produce a reliable narration,
return exactly:
NARRATION_STATUS: INSUFFICIENT
"""

    response = client.responses.create(
        model=WRITING_MODEL,
        instructions=PROJECT_INSTRUCTIONS,
        reasoning={
            "effort": "medium"
        },
        input=generation_prompt,
        max_output_tokens=3500
    )

    narration = clean_narration(response.output_text)

    if not narration:
        raise RuntimeError(
            "Narration generation returned an empty response."
        )

    if narration.strip().upper() == "NARRATION_STATUS: INSUFFICIENT":
        print("\nThe model determined that the research is insufficient.")
        print("No narration file was created.")
        return None

    # ======================================================
    # 6. SAVE ONLY THE FINAL NARRATION FILE
    # ======================================================

    filename = create_safe_filename(headline)

    narration_file = OUTPUT_DIR / f"{filename}_narration.txt"

    narration_file.write_text(
        narration + "\n",
        encoding="utf-8"
    )

    print("\nNews narration generated successfully!")
    print(f"Final narration: {narration_file}")

    return narration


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
            print("FINAL ENGLISH NARRATION")
            print("=" * 70)
            print()
            print(result)

            print("\n" + "=" * 70)
            print("PROCESS COMPLETED")
            print("=" * 70)

    except Exception as error:

        print("\nERROR:", str(error))
