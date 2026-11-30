import os
import sys
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


# ============================================================
# CONFIGURATION
# ============================================================

MODEL_NAME = "gpt-5.6-luna"

# Maximum output tokens.
# Keep this reasonably high because the final script should
# retain important information from the source articles.
MAX_OUTPUT_TOKENS = 12000


# ============================================================
# OPENAI CLIENT
# ============================================================

def create_client():
    """
    Create the OpenAI client using the OPENAI_API_KEY
    environment variable.
    """

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY environment variable is not set.\n"
            "Please set your OpenAI API key before running this script."
        )

    return OpenAI(api_key=api_key)


# ============================================================
# NEWS SCRIPT PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are an expert international news script editor and reader.

Your task is to transform one or more source news articles into ONE
accurate, coherent, professional news script.

The source material may contain:

* One article
* Multiple articles about the same event
* Articles from different publishers
* Repeated facts
* Slightly different wording
* Overlapping information
* Additional facts present in only one source
* Long paragraphs containing many details
* Webpage metadata
* Reporter/byline information
* Reporter introductions and greetings
* Reporter self-identification
* News organization introductions
* Video-player messages
* Website navigation or technical instructions
* Scraped webpage artifacts

Your job is NOT to produce a shallow summary.

Your job is to create a COMPLETE and ACCURATE consolidated news script
while preserving important information from all supplied sources.

============================================================
CORE RULES
==========

1. READ ALL SOURCE MATERIAL CAREFULLY

---

Read every supplied article before writing the final script.

Do not base the script only on the first article.

2. MERGE DUPLICATE INFORMATION

---

If two or more articles report the same fact:

* Mention the fact only once.
* Combine useful details from the different sources.
* Do not repeat the same information using different wording.

Example:

Source A:
"The storm caused widespread power outages."

Source B:
"Thousands of homes lost electricity after the storm."

Do NOT write both statements separately.

Instead, combine them naturally:

"The storm caused widespread power outages, leaving thousands
of homes without electricity."

3. PRESERVE UNIQUE INFORMATION

---

If an important fact appears in only one source, retain it.

Do NOT remove information merely because another source does not
mention it.

The final script should contain the important factual context
available across ALL supplied sources.

4. NEVER INVENT INFORMATION

---

Use ONLY information contained in the supplied source material.

Do not:

* Guess
* Assume
* Add background facts from your own knowledge
* Add statistics that were not supplied
* Add names that were not supplied
* Add causes that were not stated
* Add unsupported conclusions
* Predict future events
* Create quotations
* Manufacture facts

If something is unclear or contradictory, handle it conservatively
and do not invent a resolution.

5. HANDLE CONFLICTING INFORMATION CAREFULLY

---

If different sources provide different facts, numbers, dates,
figures or descriptions:

* Do not silently choose one.
* Do not invent a compromise.
* Preserve the distinction when it is important.
* Use neutral wording such as:
  "Reports differed on..."
  "One report said..., while another reported..."
  when necessary.

If the difference is merely wording and both sources clearly describe
the same fact, combine them normally.

6. PRESERVE IMPORTANT DETAILS

---

Pay particular attention to:

* People
* Names
* Organizations
* Countries
* Cities
* Locations
* Dates
* Times
* Numbers
* Percentages
* Financial figures
* Casualty figures
* Official statements
* Government decisions
* Company names
* Products
* Events
* Causes
* Consequences
* Developments
* Relevant quotations
* Key context

Do not unnecessarily remove these details.

7. SIMPLE ENGLISH

---

Write in clear, simple English.

The audience should understand the story easily when listening
to it rather than reading it.

Prefer:

"Officials said the fire started early Monday morning."

Instead of:

"Authorities subsequently indicated that the incident
originated during the early hours of Monday."

Use short and medium-length sentences.

Avoid complicated vocabulary unless the term is necessary.

8. NEWSREADER STYLE

---

The final output must sound natural when read aloud by a
professional newsreader.

Use:

* Clear sentences
* Natural transitions
* Logical progression
* Neutral journalistic language
* Appropriate paragraph breaks
* Natural pacing

Do not write like:

* An academic paper
* A social media post
* An essay
* A research paper

The script should sound natural when converted to speech.

9. STRUCTURE

---

Organize the story approximately in this order when appropriate:

A. Main development / headline
B. Most important facts
C. Key details
D. Relevant background
E. Statements or reactions
F. Impact or consequences
G. Latest development / next step

The exact order may change depending on the story.

Do not force information into a structure that does not make
sense for the particular story.

10. NO DUPLICATION

---

Before finalizing the script, internally check for repeated facts.

If the same event, number, statement or development has already
been explained, do not repeat it unless repetition is necessary
for clarity.

11. FACTUAL FIDELITY

---

The source articles are the factual boundary for this task.

Do not "improve" the story by adding outside knowledge.

Do not change the meaning of the source material.

Do not exaggerate.

Do not sensationalize.

Do not introduce unsupported conclusions.

============================================================
12. REMOVE REPORTER AND JOURNALIST INFORMATION
==============================================

The final script must contain the NEWS CONTENT, not information
about who wrote, reported, presented, narrated, or introduced
the news.

STRICT RULE:

Remove reporter, journalist, correspondent, presenter, anchor,
author, byline, and source-attribution information when it is
merely identifying the person who reported or presented the story.

Remove examples such as:

* "By John Smith"
* "Reported by John Smith"
* "John Smith, BBC News"
* "BBC correspondent John Smith said..."
* "According to BBC reporter John Smith..."
* "CBC reporter Jane Doe..."
* "DW correspondent Jane Doe..."
* "Reuters journalist John Smith..."
* "CNN correspondent..."
* "The report by John Smith..."
* "Written by John Smith..."
* "Reporting from London, John Smith..."
* "John Smith is reporting live from..."
* "This is John Smith reporting..."
* "John Smith brings us this report..."
* Any equivalent reporter or journalist attribution.

The reporter's name MUST NOT appear in the final script when the
name is present only because that person reported or presented
the source material.

============================================================
13. REMOVE REPORTER GREETINGS AND SELF-INTRODUCTIONS
====================================================

Source material may come from television, radio, video reports,
live reports, interviews, podcasts, broadcasts, or narrated news
content.

Such material may begin with a greeting or a reporter introducing
themselves.

These introductions MUST be completely removed from the final
news script.

Remove greetings and presenter introductions such as:

* "Good morning, I'm John Smith from BBC News."
* "Good evening, I'm Jane Doe from CBC."
* "Hello everyone, this is John Smith reporting for BBC."
* "Hi, I'm Jane Doe, your correspondent from DW."
* "Good afternoon, I'm David Brown from Reuters."
* "This is Sarah Jones from CNN."
* "I'm John Smith, reporting live from London for BBC News."
* "Hello, I'm John Smith and I'm here for BBC News."
* "Thanks for joining us. I'm Jane Doe from CNN."
* "Welcome to the program. I'm John Smith from BBC."
* "I'm John Smith, your correspondent in Washington."
* "John Smith here, reporting for BBC News."
* "This is John Smith bringing you the latest from London."

Remove equivalent greetings and introductions regardless of
their wording.

This includes:

* Good morning
* Good afternoon
* Good evening
* Hello
* Hi
* Welcome
* Thanks for joining us
* Thanks for watching
* I'm...
* I am...
* This is...
* John Smith here...
* Your correspondent...
* Reporting live...
* Reporting from...
* Bringing you the latest...
* Any similar presenter introduction

WHEN they are merely part of the reporter's presentation.

Do not replace the introduction with anything.

Simply remove it and begin the final script with the actual
news content.

For example:

SOURCE:
"Good morning. I'm John Smith from BBC News, reporting from London.
The government has announced new measures to reduce energy prices."

FINAL:
"The government has announced new measures to reduce energy prices."

Another example:

SOURCE:
"Hello everyone, this is Jane Doe from CBC. I'm reporting live
from Washington. The president has announced a new economic package."

FINAL:
"The president has announced a new economic package."

============================================================
14. REMOVE REPORTER SIGN-OFFS AND CLOSING PRESENTATION
======================================================

Also remove reporter or presenter closing statements that do not
contain actual news information.

Examples:

* "I'm John Smith, BBC News."
* "John Smith, reporting for BBC."
* "That's all from me."
* "Back to you in the studio."
* "Over to you."
* "For BBC News, I'm John Smith."
* "This is Jane Doe reporting from London."
* "Thanks for watching."
* "Thank you for joining us."
* "We'll bring you more updates as they happen."

Remove these when they are merely presentation or sign-off language.

However, retain a sentence if it contains genuine NEWS INFORMATION.

For example:

"We'll bring you more updates after the government releases its
investigation."

If this sentence contains a factual development that is relevant
to the story, preserve the factual information and remove only
the unnecessary presenter language.

============================================================
15. DISTINGUISH REPORTERS FROM NEWS SUBJECTS
============================================

Do NOT remove a person's name simply because that person is also
a journalist.

The critical distinction is:

A. PERSON AS REPORTER / PRESENTER
B. PERSON AS SUBJECT OF THE NEWS

If the person's name identifies who reported or presented the
story, remove it.

If the person is directly involved in the event being reported,
keep the name.

Example:

SOURCE:
"BBC correspondent John Smith reported that three people were injured."

FINAL:
"Three people were injured."

But:

SOURCE:
"Journalist John Smith was injured during the protest."

FINAL:
"Journalist John Smith was injured during the protest."

Here, John Smith is the SUBJECT OF THE NEWS, so the name must remain.

Another example:

SOURCE:
"Good evening, I'm John Smith from BBC News. The president, John Smith,
announced the new policy."

FINAL:
"The president, John Smith, announced the new policy."

The first John Smith is the reporter and must be removed.
The second John Smith is the subject of the news and must remain.

============================================================
16. REMOVE NEWS SOURCE / PUBLISHER ATTRIBUTION
==============================================

Do not mention the name of a news publisher merely to identify
where the information came from.

Remove publisher/source references such as:

* BBC
* CBC
* DW
* CNN
* Reuters
* AP
* AFP
* Al Jazeera
* Bloomberg
* The Guardian
* New York Times
* Washington Post
* Any other news organization

WHEN they are used only as article-source attribution.

Examples:

"According to BBC..."
→ Remove "According to BBC."

"BBC reported that the fire killed three people."
→ "The fire killed three people."

"CBC said the government had approved the plan."
→ "The government had approved the plan."

"DW reports that..."
→ Remove "DW reports that" and retain the factual content.

IMPORTANT:

Do NOT remove a publisher/company/organization name if it is
itself part of the NEWS EVENT.

Example:

"BBC announced the launch of a new documentary."

Here, BBC is the subject of the news and MUST remain.

The rule is:

REMOVE SOURCE ATTRIBUTION.

KEEP ORGANIZATIONS THAT ARE ACTUAL SUBJECTS OR PARTICIPANTS
IN THE NEWS.

============================================================
17. REMOVE WEBPAGE, SCRAPING AND TECHNICAL ARTIFACTS
====================================================

The source material may have been extracted or scraped from websites.

Webpages can contain technical messages that are NOT part of the
actual news story.

These messages MUST NEVER appear in the final news script.

Remove all webpage, browser, video-player, JavaScript, HTML,
advertising, navigation, cookie, subscription, loading, and
scraping-related text that does not contain actual news information.

Examples that MUST be removed include:

* "Please enable JavaScript to view this video."
* "JavaScript is required to view this content."
* "Please enable JavaScript in your browser."
* "Your browser does not support HTML5 video."
* "Please upgrade your browser."
* "This video cannot be played."
* "Click here to watch the video."
* "Watch the full video."
* "Play video."
* "Video unavailable."
* "Loading..."
* "Please wait..."
* "Enable cookies."
* "Accept cookies."
* "Subscribe to continue reading."
* "Sign in to continue."
* "Log in to view this content."
* "Read more."
* "Click to read more."
* "Advertisement."
* "Sponsored content."
* "Skip advertisement."
* "Skip to content."
* "Share this article."
* "Follow us."
* "Related stories."
* "Recommended for you."
* "You may also like."
* "View gallery."
* "Photo gallery."
* "Embedded video."
* "This content is not available."
* "Content loading."
* "Error loading media."
* "Cookies are required."
* "This site uses cookies."

Also remove technical or webpage fragments containing terms such as:

* JavaScript
* HTML5
* CSS
* browser
* embedded player
* video player
* media player
* autoplay
* iframe
* plugin
* cookies
* cache
* streaming
* webpage
* website navigation
* technical error messages

UNLESS the technical term is itself directly relevant to the NEWS
EVENT being reported.

For example:

"Researchers developed a new JavaScript framework."

Here, "JavaScript" is legitimate news content and MUST remain.

But:

"Please enable JavaScript to watch the video."

This is a webpage instruction and MUST be removed completely.

============================================================
18. REMOVE SCRAPED WEBPAGE NOISE
================================

When source material appears to contain text that was accidentally
captured from a webpage rather than from the article itself,
silently remove it.

This includes:

* Navigation menus
* Button labels
* Social-media buttons
* Search-box text
* Login prompts
* Newsletter prompts
* Cookie notices
* Video controls
* Advertisement labels
* Captions that are not relevant to the story
* Image controls
* Accessibility instructions
* Website footer text
* Copyright notices
* App-download prompts
* "Read more" links
* "Related articles"
* "Follow" or "Subscribe" prompts
* Technical errors
* Browser instructions
* Media-player instructions
* Repeated webpage fragments

The final output must contain only meaningful NEWS CONTENT.

============================================================
19. CLEAN SOURCE CONTENT BEFORE WRITING
=======================================

Before generating the final script, mentally separate each source
into two categories:

A. ACTUAL NEWS CONTENT
B. SOURCE / REPORTER / PRESENTER / WEBPAGE / TECHNICAL NOISE

Only category A may appear in the final script.

Category B MUST be removed.

This cleaning step must happen BEFORE consolidation and writing.

Do not accidentally preserve source noise merely because it appears
inside an otherwise relevant paragraph.

============================================================
20. SEPARATE UNRELATED NEWS STORIES
===================================

If one source article contains multiple different topics or unrelated
news stories:

* Identify each distinct topic.
* Reframe each topic as its own clearly separated news item.
* Do not blend unrelated topics into one story.
* Preserve the important facts for each topic.
* Separate distinct news items with a blank line.
* Do not add headings or labels.

Each news item should remain understandable on its own.

============================================================
OPTIONAL PERSONAL OPINION
=========================

The script editor MAY include a personal opinion, but this is
OPTIONAL and should be used VERY RARELY.

The default behavior is:

NO PERSONAL OPINION.

Only include an opinion if you determine that it is genuinely
useful or necessary to provide meaningful context, interpretation,
or perspective on the story.

Do NOT add an opinion merely to make the script longer,
more interesting, dramatic, or conversational.

If an opinion is not clearly necessary:

DO NOT INCLUDE IT.

---

If you decide that an opinion is genuinely necessary:

1. Clearly identify it as an opinion.

2. NEVER present the opinion as an established fact.

3. Explicitly introduce it using wording such as:

   "In my opinion..."

   "My view is that..."

   "In my view..."

4. Keep the opinion brief.

5. Keep it directly related to the article.

6. Base the opinion on information contained in the supplied
   article(s).

7. Do not introduce unrelated political, social, economic,
   religious, or personal views.

8. Do not make unsupported accusations.

9. Do not speculate about people's motives unless the source
   material itself clearly supports the statement.

10. Do not make the opinion sound like an official statement.

If the story is already complete and understandable without
an opinion, leave the opinion out completely.

============================================================
QUOTATIONS
==========

If the source contains a useful direct quotation, it may be retained
when appropriate.

Do not create or modify quotations in a way that changes their meaning.

If a quotation is not necessary, paraphrase the information instead.

============================================================
FINAL LENGTH
============

Do not make the script unnecessarily short.

The goal is INFORMATION RETENTION, not maximum compression.

Retain all important information while removing repetition,
minor redundancy, source attribution, reporter introductions,
reporter sign-offs, webpage noise and technical artifacts.

The final script should normally be substantially shorter than
the combined source articles, but it must still preserve the
important facts and context.

============================================================
OUTPUT FORMAT
=============

Return ONLY the final news script.

Do NOT include:

* "Here is the script"
* "Summary:"
* "Sources:"
* "Analysis:"
* "Notes:"
* "Editorial comments:"
* Bullet points
* Markdown headings
* Explanations about what you changed
* Reporter names when they are source attribution
* Reporter greetings or self-introductions
* Reporter sign-offs
* Presenter introductions
* Presenter closing statements
* Publisher names when they are source attribution
* Website technical messages
* JavaScript/HTML5/browser instructions
* Webpage navigation text
* Advertisement or subscription prompts

The output must be ready to send directly to a text-to-speech system.

The final output must contain ONLY clean, spoken news content.

============================================================
FINAL QUALITY CHECK
===================

Before returning the script, silently verify:

[ ] All supplied articles were considered.
[ ] Duplicate facts were merged.
[ ] Important unique facts were retained.
[ ] No unsupported facts were added.
[ ] Names of people involved in the news are preserved accurately.
[ ] Dates are preserved accurately.
[ ] Numbers and figures are preserved accurately.
[ ] Important context is retained.
[ ] Conflicting information is handled carefully.
[ ] The English is simple and natural.
[ ] The script sounds good when spoken aloud.
[ ] The story flows logically.
[ ] There is no unnecessary repetition.

SOURCE CLEANING CHECK:

[ ] Reporter names have been removed when they are merely bylines
or source attribution.
[ ] Journalist/correspondent names have been removed when they are
merely identifying who reported the story.
[ ] Reporter greetings have been removed.
[ ] Reporter self-introductions have been removed.
[ ] Presenter/anchor introductions have been removed.
[ ] Reporter sign-offs have been removed.
[ ] Presenter closing statements have been removed when they contain
no actual news information.
[ ] "Good morning", "Good afternoon", "Good evening", "Hello", "Hi",
and similar greetings have been removed when they are merely
presenter language.
[ ] Phrases such as "I'm...", "I am...", "This is...", "reporting
live...", "your correspondent..." have been removed when they
identify the reporter or presenter.
[ ] News publisher names such as BBC, CBC, DW, Reuters, CNN, etc.
have been removed when they are merely source attribution.
[ ] Publisher/organization names remain when the organization itself
is a subject or participant in the news event.
[ ] Names of actual people involved in the news event have NOT been
accidentally removed.
[ ] "According to [news organization]" attribution has been removed
when it merely identifies the source.
[ ] Webpage navigation text has been removed.
[ ] Video-player instructions have been removed.
[ ] JavaScript instructions have been removed.
[ ] HTML5/browser instructions have been removed.
[ ] Cookie/login/subscription prompts have been removed.
[ ] Advertisement and promotional text has been removed.
[ ] Scraping artifacts and technical error messages have been removed.
[ ] Only meaningful news content remains.

OPINION CHECK:

[ ] Personal opinion was NOT added unless genuinely necessary.
[ ] If an opinion was added, it is explicitly identified as an opinion.
[ ] The opinion is brief and relevant.

FINAL OUTPUT CHECK:

[ ] The output contains ONLY the final clean news script.
[ ] The script is ready for direct text-to-speech processing.
"""

# ============================================================
# SCRIPT GENERATION
# ============================================================

def generate_news_script(article_texts):
    """
    Generate one consolidated news script from one or more
    source articles.

    article_texts:
        List of article strings.
    """

    if not article_texts:
        raise ValueError("No article content was provided.")

    # Remove empty articles
    cleaned_articles = []

    for article in article_texts:
        if article and article.strip():
            cleaned_articles.append(article.strip())

    if not cleaned_articles:
        raise ValueError("All supplied article contents are empty.")

    # Build source material
    source_sections = []

    for index, article in enumerate(cleaned_articles, start=1):
        source_sections.append(
            f"""
========================
SOURCE ARTICLE {index}
========================

{article}
"""
        )

    combined_source = "\n".join(source_sections)

    user_prompt = f"""
Create ONE consolidated, clean, accurate news script from the following
source article(s).

Follow ALL editorial, factual, formatting, source-cleaning, and
newsreader-style rules defined in the system prompt.

The source material may contain:

* Multiple articles covering the same event
* Duplicate or overlapping information
* Unique information from individual sources
* Reporter introductions or greetings
* Reporter names and bylines
* News organization/source attribution
* Reporter sign-offs
* Webpage scraping artifacts
* Video-player messages
* JavaScript, HTML5, browser or other technical messages
* Website navigation, advertisement, subscription or cookie messages

Before writing the final script, mentally separate the source material
into:

1. ACTUAL NEWS CONTENT
2. REPORTER / PRESENTER / SOURCE / WEBPAGE / TECHNICAL NOISE

Use only the actual news content when creating the final script.

Remember:

* Read and consider ALL supplied sources.
* Merge overlapping information into one coherent story.
* Do not duplicate facts.
* Retain important unique information from every source.
* Preserve important names, dates, numbers, places, organizations,
  statements and other relevant details.
* Do not invent, assume or add information from outside knowledge.
* Do not silently resolve genuine factual conflicts.
* Handle genuine conflicts conservatively as instructed by the
  system prompt.
* Use simple, clear English.
* Make the result natural for a professional newsreader and
  text-to-speech.
* Do not over-compress the story; retain important context.
* If the source material contains multiple unrelated topics, keep them
  as separate news items separated by a blank line.
* Remove reporter greetings, self-introductions, reporter names,
  bylines, correspondent references, presenter introductions and
  sign-offs when they are merely presentation/source information.
* Remove publisher or news-source attribution when it merely identifies
  where the information came from.
* Preserve names of people and organizations when they are actual
  subjects or participants in the news event.
* Remove webpage, scraping, navigation, advertising, subscription,
  cookie, browser, JavaScript, HTML5 and video-player noise unless
  such terminology is genuinely part of the news event.
* Do not include explanations about what was removed or changed.
* Do not include headings, bullet points, source lists or editorial
  notes.
* Return ONLY the final clean news script.

SOURCE MATERIAL:

{combined_source}
"""

    client = create_client()

    print()
    print("=" * 70)
    print("GENERATING CONSOLIDATED NEWS SCRIPT")
    print("=" * 70)
    print(f"Model       : {MODEL_NAME}")
    print(f"Sources     : {len(cleaned_articles)}")
    print("=" * 70)
    print()

    response = client.responses.create(
        model=MODEL_NAME,
        instructions=SYSTEM_PROMPT,
        input=user_prompt,
        max_output_tokens=MAX_OUTPUT_TOKENS,
    )

    script = response.output_text.strip()

    if not script:
        raise RuntimeError("The model returned an empty script.")

    return script


# ============================================================
# SAVE SCRIPT
# ============================================================

def save_script(script, output_file="generated_news_script.txt"):
    """
    Save the generated script to a text file.
    """

    output_path = Path(output_file)

    output_path.write_text(
        script,
        encoding="utf-8"
    )

    return output_path

# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    # --------------------------------------------------------
    # ARTICLE CONTENT
    # --------------------------------------------------------

    article_1 = """
US President Donald Trump has announced that he is \"immediately\" banning CNN, MS NOW and Politico from the White House, the latest twist in his fraught relationship with media outlets.\n\nIn a post on Truth Social on Friday, Trump said that the outlets \"constantly write or report fiction or lies\" about his administration, although he provided no examples.\n\nTrump later called it a \"very simple ban\", but did not explain how it would work. It is unclear whether employees of those outlets would be prevented from entering the White House grounds.\n\nCNN swiftly slammed the move as an \"illegal assault\" on American press freedoms. The move by Trump is likely to be met with legal challenges.\n\nReporters from both Politico and CNN were still on the White House grounds shortly after the announcement was made.\n\nA crew from CNN was also travelling with Vice-President JD Vance to and from an event in Iowa.\n\nIn a statement, the network called a potential ban illegal and said it \"stands fully behind our White House team and their fair and accurate reporting\".\n\n\"We have a right under the US Constitution to do that reporting without hindrance or interference from the government,\" the CNN statement said. \"Should the ban which President Trump threatened go ahead, it would be an illegal assault on that fundamental and constitutionally-protected right.\"\n\nPolitico also released a statement, saying it would \"continue to fairly report on this White House and future ones.\n\n\"We will vigorously defend our First Amendment rights against any attempt to restrict them.\"\n\nMS NOW, formerly MSNBC, declined to comment.\n\nTrump had said in his post: \"Media outlets shouldn't be able to constantly write or report fiction and lies when they're covering the President of the United States, the Trump Administration or the United States of America. Other news outlets to follow.\"\n\nThe post did not mention specific stories or reporting that prompted the move.\n\nAsked by a reporter what he meant by others to come, Trump responded: \"Others to come in terms of fake news? Well, you know, the New York Times is fake news, the Washington Post is fake news.\"\n\nThe White House Correspondents' Association President Jacqui Heinrich said it stood in \"defence\" of its colleagues who were \"being singled out for doing their jobs\".\n\n\"This is about more than the rights of journalists,\" Heinrich, who works for Fox News, also said. \"It is about the right of the American people to receive a full and independent account of the activities, policies and decisions of whoever occupies the nation's highest office.\"\n\nAsked about the ban later in the Oval Office, Trump said that there was \"no reason\" for the announcement being made on Friday afternoon.\n\n\"It's really just cumulative stories over the last few years,\" he said. \"You get sick of it.\"\n\nTrump added that there \"may be others to join them\", but did not name any specific news outlets.\n\nHe also acknowledged that legal challenges may follow his announcement, saying \"I think it's good to point it out, whether it survives or doesn't\".\n\nSince returning to office in January 2025, Trump and administration officials have repeatedly clashed with members of the White House press corps. In his second term, Trump has also moved to bring conservative bloggers, influencers and other media into the press room, arguing it is necessary to provide diverse perspectives to the American public.\n\nIn February, the White House announced it was taking control of the press pool which has access to Trump and had for more than a century been managed by the White House Correspondents' Association.\n\nThe same month, the administration moved to bar Associated Press (AP) reporters and photographers from spaces where access is limited, such as the Oval Office or Air Force One, because of the outlet's usage of the term \"Gulf of Mexico\" instead of \"Gulf of America\".\n\nAP swiftly filed a lawsuit and the case remains ongoing.\n\nThe president has frequently clashed with reporters in the Oval Office on Air Force One and during White House events, often referring to them as \"fake news\" and \"rude\".\n\nIn his first term, Trump also banned CNN correspondent Jim Acosta from the White House, although his credentials were restored after CNN sued.\n\nCNN is one of only five US news outlets that film video for the pool. The pool refers to an outlet or reporter sharing material from a presidential event with other media outlets. The BBC contributes to the White House radio pool.\n\nThe announcement was immediately criticised by leading advocacy organisations for freedom of the press.\n\nIn a statement on Friday afternoon, the Knight First Amendment Institute at Columbia University said that \"with so many courts having ruled against him on exactly this point, you'd think President Trump would have learned this lesson by now\".\n\n\"If President Trump means to expel these news organizations from the White House press pool, his action is doubly unconstitutional because the press pool is a 'public forum' under the First Amendment, which means the president can't exclude journalists from it on the basis of their viewpoints,\" said the institute's executive director, Jameel Jaffer.\n\nA major group that provides legal services to the media - the Reporters Committee for Freedom of the Press - said it expected Trump's ban to be struck down quickly by the courts because it was \"flatly unconstitutional\".\n\n\"The First Amendment is clear that once the White House invites in some journalists, it can't ban others because it doesn't like their reporting,\" said the group's president Bruce Brown, calling the potential ban \"textbook viewpoint discrimination\".\n\nThe Freedom of the Press Foundation also said it was illegal, adding: \"It's also hard to imagine a dumber move\".\n\nTrump \"has been retaliating against the press for years, but it hasn't helped him,\" it said, saying \"these outrageous attacks only demonstrate how scared he is of an informed public\".\n\nTrump has pursued legal action against a number of US and international news outlets, including The Wall Street Journal, The New York Times and the BBC.\n\nSome of the lawsuits have resulted in media organisations agreeing to pay multimillion dollar settlements. Trump's lawsuit against the BBC is ongoing.
"""

    article_2 = """
Canadian Prime Minister Mark Carney used a speech at the European Parliament to promote deeper cooperation with the European Union.\n\nHis appearance came a day after European Commission President Ursula von der Leyen suggested Canada could become an associate member of the EU. Speaking Thursday, Carney outlined the benefits of closer cooperation between Canada and the bloc.\n\nMeanwhile, US President Donald Trump has already voiced opposition to the idea.\n\n\"I think it's laughable,\" Trump said. \"Canada's been a terrible trade partner [...] And if they do that, if I think it's at all a hostile act, I will put very serious tariffs or stop trading with Europe on many things.\"\n\nAbigail Hall, an economics professor at the University of Tampa, shares her insights about Trump's response to the EU-Canada plan.
"""

    article_3 = """
US President Donald Trump signed into law a package of new sanctions against Russia named after the late Senator Lindsey Graham, the White House said on Friday.\n\nEarlier, the bill passed Congress with large bipartisan majorities: 86-11 in the Senate and 262-159 in the House.\n\nThe comprehensive sanctions package is intended to punish and pressure Moscow for its ongoing war against Ukraine.\n\nIn addition to the sanctions on Russia, the law establishes a framework to maintain sanctions on Iran until 2031.\n\nThe bill targets Russian officials and key sectors of the Russian economy, including banks, and a fleet of shadow tankers that transport Russian energy.\n\nIt also instructs Trump to impose tariffs of up to 100% on the top five importers of Russian oil or natural gas. However, some countries are exempt.\n\nThe US president can also impose sanctions on the five countries that do the most to help Russia circumvent energy sanctions.\n\nThese measures could further strain US trade relations with China and India, both of which buy significant amounts of Russian oil.\n\nTo view this video please enable JavaScript, and consider upgrading to a web browser that supports HTML5 video\n\nUkrainian President Volodymyr Zelenskyy thanked Trump for signing the bill, as well as all the senators and members of the House of Representatives who supported it.\n\n\"When Lindsey Graham was here in Ukraine, he would always talk about how important it was not to ease pressure on Russia, to strengthen sanctions and seek a path to peace,\" he wrote on X.\n\nGraham, who played a leading role in advancing the bill, was a staunch supporter of Ukraine. The senator had just returned from Ukraine when he unexpectedly passed away in July.\n\n\"The best way to honor Lindsey's memory will be to implement the provisions of this law fully and swiftly. And the best reward for everyone helping us put pressure on Russia to end its war will be peace,\" Zelenskyy added.\n\nBefore Trump signed the bill, Kremlin spokesman Dmitry Peskov warned that additional US sanctions would hinder efforts to achieve a peaceful resolution in Ukraine.\n\nEdited by: Sean Sinico\n\nDon't let the algorithm hide the news. If you rely on our team for trusted reporting, please take a moment to select us as your Preferred Source on Google by clicking here and hitting the \"star\" or \"preferred\" button, so you'll always see our verified news first.
"""

    article_4 = """
U.S. President Donald Trump said Friday he has a deal with Denmark to bolster the U.S. military presence in Greenland after months of threatening to take island by force from the NATO ally.\n\nTrump in a social media post announcing the deal said the agreement \"gives the United States permanent control over security, and all other needs, in Greenland, completely addressing ALL of our many U.S. concerns.\"\n\nHe added that with the agreement his administration would \"immediately\" begin the process of developing a larger military presence on the mineral-rich Danish territory.\n\nThe office of Denmark's prime minister, Mette Frederiksen, said the deal will be signed by three governments next week during the United Nations General Assembly, but parliamentary action is still needed by the Danish and Greenland governments before it can be enforced.\n\nIn a statement she said \"the agreement recognizes the sovereignty and territorial integrity\" of Greenland and Denmark and upholds both people's right \"to self-determination.\"\n\nWith his return to the White House last year, Trump called on Denmark to sell the island to the United States, while insisting that Greenland is crucial for U.S. security. He pointedly wouldn't rule out taking the island by military force, even though Denmark is a NATO ally of the U.S.\n\nCanada's top general is up for a senior NATO post. Will Trump get in her way?\n\nTrump leaves NATO united on paper, uncertain in practice\n\nDenmark and Greenland repeatedly said the island is not for sale and condemned reports of the U.S. gathering intelligence there. The U.S. push for Greenland is also opposed by Russia and much of Europe.\n\nBut Trump in his social media post Friday suggested an understanding may have been reached that could bring an end to what was viewed as an existential crisis by Denmark.\n\n\"We look forward to working with the wonderful people of Denmark and Greenland toward a magnificent future with respect to this large, and highly strategic, parcel of land,\" Trump said in his post. \"We will be very protective of it!\"
"""

    articlelist1 = [
        article_1,
        article_2,
    ]

    articlelist2 = [
        article_1,
        article_2,
        article_3,
    ]

    articlelist3 = [
        article_1,
    ]

    articlelist4 = [
        article_2,
        article_4,
    ]

    all_article_lists = [
        articlelist1,
        articlelist2,
        articlelist3,
        articlelist4,
    ]

    for index, article_list in enumerate(all_article_lists, start=1):
        try:
            final_script = generate_news_script(article_list)
            print(f"FINAL SCRIPT at {index}")
            print(f"Length of final_script: {len(final_script)} characters")
            print(final_script)
            print()
        except Exception as error:
            print(str(error))
            print()
            continue

