
# Automation Workflow
# Maithili Global English News

## 1. Objective

Define the end-to-end automated news discovery,
research, editorial, production and publishing
workflow for Maithili Global English News.

The platform should use AI-assisted technologies
and Python automation to minimise repetitive
manual work while maintaining factual accuracy,
editorial quality and human accountability.

## 2. End-to-End Workflow Overview

The standard news production pipeline consists
of the following stages:

1. News Discovery.
2. News Collection and Deduplication.
3. Story Selection and Prioritisation.
4. Multi-Source Research.
5. Fact Verification.
6. Editorial Report Generation.
7. English Narration Script Generation.
8. Editorial Script Approval.
9. Text-to-Speech Generation.
10. Visual Generation and Asset Acquisition.
11. Video Assembly.
12. Quality Control.
13. Final Human Publishing Approval.
14. YouTube Publishing.
15. Publication Verification.
16. Analytics and Performance Monitoring.

Each stage must maintain its processing status
and relevant output records.

## 3. Stage 1: News Discovery

Objective:

Identify relevant and important news developments
from permitted and reliable sources.

Possible discovery sources:

- Official government websites.
- Official press releases.
- Authorised RSS feeds.
- Permitted news APIs.
- Licensed news data services.
- Established news publishers.
- International institutions.
- Other approved information sources.

Activities:

- Collect news headlines.
- Collect available article metadata.
- Identify publication dates.
- Identify publishers.
- Extract source URLs.
- Identify relevant news categories.
- Capture initial news summaries where permitted.

Output:

A collection of potential news stories
for further processing.

## 4. Stage 2: News Collection and Deduplication

Objective:

Organise collected news items and identify
duplicate or closely related reports.

Activities:

- Normalise collected headlines.
- Compare similar headlines.
- Identify duplicate source URLs.
- Identify multiple reports about the same event.
- Group related news items.
- Preserve original source references.
- Identify the earliest available reporting source.

Output:

A deduplicated collection of news candidates.

Do not discard potentially important updates
merely because they relate to an existing story.

## 5. Stage 3: Story Selection and Prioritisation

Objective:

Identify news stories suitable for publication.

Evaluate candidates based on:

- Public interest.
- News relevance.
- Significance.
- Timeliness.
- Source reliability.
- Availability of supporting information.
- International or regional importance.
- Audience relevance.
- Editorial suitability.

Activities:

- Assign preliminary news categories.
- Identify the main development.
- Evaluate story importance.
- Identify potentially sensitive content.
- Prioritise stories for research.
- Flag stories requiring additional review.

Output:

An approved list of stories for detailed research.

Final story selection remains subject to
editorial judgement.

## 6. Stage 4: Multi-Source Research

Objective:

Collect sufficient reliable information
to understand the selected news story.

Activities:

- Identify primary sources.
- Identify relevant secondary sources.
- Collect official statements.
- Retrieve supporting documents.
- Compare independent news reports.
- Establish event timelines.
- Identify important people and organisations.
- Collect relevant background information.
- Identify conflicting accounts.
- Record source publication dates and URLs.

Output:

A structured research dataset containing
the available information and source references.

Follow SOURCE_POLICY.md.

## 7. Stage 5: Fact Verification

Objective:

Verify important factual claims before
generating the editorial report.

Activities:

- Extract important factual claims.
- Map claims to supporting sources.
- Verify names and identities.
- Verify dates and locations.
- Verify statistics and financial figures.
- Identify unsupported statements.
- Identify conflicting evidence.
- Classify claims using approved verification statuses.
- Record verification notes.
- Flag high-impact unresolved claims.

Output:

A structured claim verification record.

A story must not proceed as fully verified
when material claims remain unsupported.

Follow FACT_VERIFICATION.md.

## 8. Stage 6: Editorial Report Generation

Objective:

Generate an original and informative
English-language research report.

The AI system should:

- Use the verified research information.
- Create an original headline.
- Prepare a structured report.
- Explain the main development.
- Include relevant background.
- Present important facts in logical order.
- Include official statements where available.
- Identify disputed information.
- Clearly attribute allegations.
- Include relevant unresolved questions.
- Maintain a neutral editorial tone.

The report must be independently structured
and must not reproduce copyrighted publisher content.

Output:

An original English research report
with supporting source references.

Follow EDITORIAL_GUIDELINES.md.

## 9. Stage 7: English Narration Script Generation

Objective:

Convert the researched editorial report into
a natural and engaging English narration script.

The narration script should:

- Preserve the verified facts.
- Use conversational English.
- Be suitable for professional news narration.
- Have an engaging introduction.
- Present information in a logical sequence.
- Use smooth transitions.
- Avoid unnecessary repetition.
- Maintain an appropriate narration duration.
- Include a suitable closing where required.

Do not introduce new factual claims
during script adaptation.

Output:

A narration-ready English script.

The research report and narration script
must be maintained as separate deliverables.

## 10. Stage 8: Editorial Script Approval

Objective:

Obtain human editorial approval before
audio and video production.

The reviewer should examine:

- Headline accuracy.
- Research completeness.
- Factual correctness.
- Source reliability.
- Claim verification.
- Editorial neutrality.
- Copyright compliance.
- English grammar and readability.
- Narration quality.
- Sensitive-content requirements.

Possible approval statuses:

- PENDING.
- APPROVED.
- REJECTED.
- REVISION_REQUIRED.

If changes are requested:

- Return the script for revision.
- Recheck affected factual claims.
- Update the verification records.
- Submit the revised script for approval.

Only approved scripts may proceed
to voiceover generation.

## 11. Stage 9: Text-to-Speech Generation

Objective:

Generate professional English narration audio
using the approved TTS provider and voice.

Activities:

- Load the approved narration script.
- Apply approved voice settings.
- Apply pronunciation guidance.
- Generate audio.
- Save the output in the required format.
- Validate audio file integrity.
- Review pronunciation and speaking pace.
- Check audio clarity and completeness.

Output:

An approved English voiceover audio file.

Follow TTS_VOICE_SETTINGS.md.

## 12. Stage 10: Visual Generation and Asset Acquisition

Objective:

Prepare relevant visual assets for the news video.

Possible assets:

- Original AI-generated illustrations.
- Licensed photographs.
- Authorized news footage.
- Original motion graphics.
- Charts and statistical graphics.
- Maps and geographical visuals.
- Other approved media assets.

Activities:

- Identify visual requirements.
- Generate or acquire appropriate assets.
- Verify media licensing.
- Record asset references.
- Check image and video quality.
- Ensure visual consistency with the news report.
- Identify illustrative AI-generated material where necessary.

Do not present fictional AI-generated scenes
as authentic footage of real events.

Output:

A validated collection of visual assets.

Follow COPYRIGHT_POLICY.md and VIDEO_PRODUCTION.md.

## 13. Stage 11: Video Assembly

Objective:

Combine approved narration, visuals and
supporting elements into the final news video.

Preferred technologies:

- Python.
- MoviePy.
- FFmpeg.

Activities:

- Prepare the video timeline.
- Insert channel intro.
- Add news headlines.
- Arrange relevant visuals.
- Integrate voiceover.
- Generate and insert subtitles.
- Add licensed background music.
- Insert transitions.
- Add channel branding.
- Insert channel outro.
- Render the final video.

Output:

A rendered MP4 news video.

Follow VIDEO_PRODUCTION.md.

## 14. Stage 12: Quality Control

Objective:

Validate the complete rendered video
before final publishing approval.

### Content Validation

- Confirm that the video matches the approved script.
- Check factual consistency.
- Check names, dates and locations.
- Check headlines and on-screen text.
- Check source references.
- Identify misleading visuals.

### Audio Validation

- Verify narration clarity.
- Check pronunciation.
- Check audio-video synchronisation.
- Check background music volume.
- Check for clipping or distortion.
- Check for unexpected silence.

### Video Validation

- Verify aspect ratio.
- Verify resolution.
- Verify frame rate.
- Check subtitle synchronisation.
- Check visual quality.
- Check branding consistency.
- Check rendering errors.
- Confirm file integrity.

### Copyright Validation

- Verify image permissions.
- Verify video permissions.
- Verify music licensing.
- Verify third-party asset restrictions.
- Check applicable disclosure requirements.

Output:

A quality control report with the final
validation status.

Possible statuses:

- PENDING.
- PASSED.
- FAILED.
- REVISION_REQUIRED.

Videos that fail quality control must
return to the appropriate production stage.

## 15. Stage 13: Final Human Publishing Approval

Objective:

Obtain final human approval for the
completed and validated video.

The reviewer must examine:

- Final rendered video.
- Approved narration script.
- Audio quality.
- Visual accuracy.
- Subtitle accuracy.
- Copyright compliance.
- Thumbnail.
- YouTube title and description.
- Applicable AI disclosures.
- Publishing configuration.

The reviewer must explicitly approve
the final video before public publishing.

Approval of the original narration script
does not automatically approve the final video.

## 16. Stage 14: YouTube Publishing

Objective:

Publish the approved video using
the authorised YouTube account.

Activities:

- Prepare the final video metadata.
- Validate the video file.
- Authenticate through OAuth 2.0.
- Upload using the YouTube Data API.
- Configure video visibility.
- Upload the thumbnail.
- Configure tags and category.
- Assign the appropriate playlist.
- Apply applicable disclosure settings.
- Record the returned YouTube video ID.

Use resumable uploads where supported.

Never publish automatically without
the required final human approval.

Follow YOUTUBE_PUBLISHING.md.

## 17. Stage 15: Publication Verification

Objective:

Confirm that the video has been
successfully uploaded and configured.

Verify:

- YouTube video ID.
- Channel identity.
- Video title.
- Video description.
- Thumbnail.
- Tags and category.
- Playlist assignment.
- Visibility status.
- Processing status.
- Published video URL.

Record the final publishing result.

If the upload or configuration fails,
record the error and follow the recovery process.

## 18. Stage 16: Analytics and Performance Monitoring

Objective:

Monitor published video performance
and improve future production.

Collect available metrics such as:

- Impressions.
- Impressions click-through rate.
- Views.
- Watch time.
- Average view duration.
- Audience retention.
- Unique viewers.
- Returning viewers.
- Subscribers gained.
- Traffic sources.
- Audience engagement.

Activities:

- Retrieve analytics through available YouTube tools.
- Record performance over defined periods.
- Identify high-performing topics.
- Evaluate headline effectiveness.
- Evaluate thumbnail performance.
- Examine audience retention.
- Identify areas for improvement.

Use analytics to improve editorial and
production decisions without compromising
factual accuracy.

## 19. Error Handling and Recovery

Every workflow stage should maintain
appropriate error handling.

Possible failures include:

- News source unavailable.
- API rate limits.
- Authentication failures.
- Incomplete research results.
- Invalid AI responses.
- Fact verification failures.
- TTS generation failures.
- Visual generation failures.
- Rendering errors.
- File corruption.
- YouTube upload failures.

The system should:

- Record the failed stage.
- Record the error details.
- Preserve completed outputs.
- Retry temporary failures where appropriate.
- Use configured fallback services where available.
- Avoid duplicate processing or publishing.
- Escalate unresolved failures for human review.

Do not silently skip mandatory verification
or editorial approval stages.

## 20. Workflow Status Management

Maintain a structured processing status
for every news story.

Recommended statuses:

- DISCOVERED.
- SELECTED.
- RESEARCH_IN_PROGRESS.
- RESEARCH_COMPLETED.
- VERIFICATION_IN_PROGRESS.
- VERIFIED.
- REPORT_GENERATED.
- SCRIPT_GENERATED.
- EDITORIAL_APPROVAL_PENDING.
- EDITORIAL_APPROVED.
- TTS_IN_PROGRESS.
- VOICEOVER_COMPLETED.
- VISUALS_READY.
- VIDEO_IN_PROGRESS.
- VIDEO_COMPLETED.
- QUALITY_CHECK_PENDING.
- QUALITY_CHECK_PASSED.
- FINAL_APPROVAL_PENDING.
- FINAL_APPROVED.
- PUBLISHING_IN_PROGRESS.
- PUBLISHED.
- PUBLICATION_VERIFIED.
- FAILED.
- REJECTED.

Maintain timestamps and processing history
for each status transition.

## 21. Workflow Traceability

Every news story must have a unique
story identifier.

Maintain links between:

- Story ID.
- Research records.
- Source references.
- Claim verification records.
- Editorial report.
- Narration script.
- Editorial approval.
- Voiceover file.
- Visual assets.
- Final video.
- Quality control report.
- Publishing record.
- YouTube video ID.
- Analytics records.

This allows the complete production history
to be traced from news discovery to publication.

## 22. Core Automation Principle

The automation platform should reduce
manual repetitive work without compromising
journalistic accuracy or editorial responsibility.

AI may assist with research, writing,
voiceover and video production.

Human approval remains mandatory before
editorial production and public publishing.
