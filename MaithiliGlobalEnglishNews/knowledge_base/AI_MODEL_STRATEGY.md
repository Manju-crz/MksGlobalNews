
# AI Model Strategy
# Maithili Global English News

## 1. Objective

Define a consistent strategy for selecting,
integrating, evaluating and managing AI models
used across the Maithili Global English News
production platform.

The objective is to use appropriate AI models
for individual processing tasks while maintaining
accuracy, reliability, performance and cost efficiency.

## 2. AI Model Responsibilities

Different AI models may be used for different
stages of the news production workflow.

### 2.1 News Research

Purpose:

Research important news developments using
multiple sources and available information.

Required capabilities:

- Multi-source research.
- Information extraction.
- Source comparison.
- Context identification.
- Entity recognition.
- Timeline identification.
- Evidence-based summarisation.

The research process must preserve source references
and distinguish reported information from verified facts.

### 2.2 Editorial Writing

Purpose:

Generate original and informative English-language
news research reports.

Required capabilities:

- High-quality language generation.
- Structured news writing.
- Contextual understanding.
- Clear and neutral communication.
- Original sentence construction.
- Consistent editorial style.
- Accurate use of supplied evidence.

The model must follow EDITORIAL_GUIDELINES.md.

### 2.3 Fact Verification and Reasoning

Purpose:

Assist in evaluating factual claims and
comparing available supporting evidence.

Required capabilities:

- Reasoning and analytical evaluation.
- Claim extraction.
- Evidence comparison.
- Contradiction identification.
- Source-based reasoning.
- Identification of missing information.
- Structured verification output.

AI-generated verification results must not
be treated as independent proof of factual accuracy.

Important claims must remain traceable to
their supporting sources.

### 2.4 English Narration Script Generation

Purpose:

Convert approved research reports into
natural and engaging English narration scripts.

Required capabilities:

- Natural conversational English.
- Professional news presentation style.
- Clear sentence construction.
- Logical storytelling.
- Smooth transitions.
- Appropriate narration length.
- Accurate preservation of factual information.

The narration script must not introduce
unverified information.

### 2.5 Text-to-Speech (TTS)

Purpose:

Convert approved English narration scripts
into professional news voiceovers.

Required capabilities:

- Natural English pronunciation.
- Consistent voice identity.
- Professional news presentation.
- Natural speaking pace.
- Appropriate pauses.
- Stable audio quality.
- Support for required audio formats.

The selected TTS provider must support
the required commercial usage and licensing terms.

### 2.6 Visual Generation

Purpose:

Generate original illustrative images,
graphics and other visual assets for news videos.

Required capabilities:

- Relevant visual generation.
- Consistent visual quality.
- Appropriate aspect ratios.
- Support for professional news presentation.
- Commercial usage permissions.
- Clear distinction between illustrations
  and authentic news footage.

Generated visuals must not misrepresent
real people or events.

## 3. Model Selection Criteria

Evaluate AI models and service providers
using the following criteria:

- Output quality.
- Factual reliability.
- Reasoning capability.
- English language quality.
- Source-grounded response capability.
- API availability.
- Integration compatibility.
- Response latency.
- Token or usage cost.
- Reliability and uptime.
- Rate limits.
- Data privacy and security.
- Commercial usage rights.
- Scalability.

The most expensive model should not automatically
be selected for every processing task.

Choose models according to the complexity
and importance of the individual task.

## 4. Model Configuration

Model IDs and provider configurations must
be maintained centrally.

Recommended configuration parameters:

- Provider name.
- Model ID.
- Model version.
- Processing task.
- API endpoint.
- Temperature or generation settings.
- Maximum output tokens.
- Timeout settings.
- Retry configuration.
- Fallback model.
- Cost configuration.
- Active or inactive status.

Do not hardcode model IDs throughout
the application source code.

Use environment variables or a central
configuration file wherever appropriate.

Never store API keys or secret credentials
inside Markdown files or source control.

## 5. Model Evaluation

Maintain a test dataset of representative
English-language news stories and narration scripts.

Evaluate each model using relevant metrics.

### Research Evaluation

- Relevance of collected information.
- Source quality.
- Completeness of research.
- Accuracy of extracted facts.
- Correct identification of conflicting information.

### Editorial Evaluation

- Factual accuracy against supplied evidence.
- Originality of writing.
- English grammar.
- Editorial neutrality.
- Contextual completeness.
- Headline accuracy.
- Readability.

### Fact Verification Evaluation

- Claim extraction accuracy.
- Evidence matching accuracy.
- Contradiction identification.
- Correct uncertainty handling.
- Unsupported claim detection.

### Narration Evaluation

- Natural English expression.
- Sentence clarity.
- Conversational flow.
- Suitable narration length.
- Pronunciation preparation.
- Consistency with the approved research report.

### TTS Evaluation

- Pronunciation accuracy.
- Voice naturalness.
- Speaking pace.
- Audio clarity.
- Loudness consistency.
- Absence of distortion.
- Voice consistency.

### Cost and Performance Evaluation

- Cost per news story.
- Cost per generated script.
- Cost per minute of narration.
- Average response time.
- API failure rate.
- Retry frequency.
- Overall production cost.

## 6. Model Testing and Benchmarking

Before adopting a new model:

1. Select representative news samples.
2. Run the same test inputs through candidate models.
3. Compare the generated outputs.
4. Evaluate factual and editorial quality.
5. Measure processing time.
6. Calculate estimated cost.
7. Review failure cases.
8. Document the evaluation results.
9. Approve the model for production use.

Maintain historical evaluation records
to identify quality changes after model updates.

## 7. Model Fallback Strategy

Define fallback models or alternative providers
for critical processing tasks.

Fallback mechanisms should cover:

- Temporary API failures.
- Service unavailability.
- Rate-limit errors.
- Request timeouts.
- Model deprecation.
- Unexpected output formats.
- Provider-side service interruptions.

Fallback execution must:

- Preserve the original task input.
- Maintain source references.
- Record the failed provider and model.
- Record the fallback provider and model.
- Validate the fallback output.
- Avoid silently accepting lower-quality results.

If no suitable fallback is available,
pause the affected processing stage
and request human intervention.

## 8. Output Validation

All AI-generated outputs must be validated
before moving to the next workflow stage.

Validation should include:

- Required field checks.
- Structured output validation.
- Source reference validation.
- Factual consistency checks.
- Editorial guideline compliance.
- Language quality checks.
- Detection of missing information.
- Detection of unsupported factual claims.

Invalid or incomplete outputs must be
returned for correction or additional processing.

## 9. Model Version Management

Maintain a record of the models used
for each generated news story.

Recommended metadata:

- Story ID.
- Processing task.
- AI provider.
- Model ID.
- Model version.
- Prompt version.
- Generation timestamp.
- Configuration parameters.
- Input reference.
- Output reference.
- Token or usage information.
- Estimated cost.
- Validation status.

This information will help reproduce,
debug and evaluate historical outputs.

## 10. Security and Data Privacy

- Protect API credentials.
- Use secure secrets management.
- Avoid transmitting unnecessary personal data.
- Follow provider data usage policies.
- Review third-party AI service terms.
- Restrict access to sensitive information.
- Maintain appropriate application logs.
- Never expose credentials in generated outputs.

## 11. Model Monitoring and Maintenance

Periodically evaluate production models.

Monitor:

- Output quality.
- Factual reliability.
- API availability.
- Processing latency.
- Usage cost.
- Error rates.
- Model deprecation notices.
- Provider policy changes.

Reassess model selection when better
performance, reliability or cost efficiency
can be achieved.

## 12. Human Oversight

AI models are assistance tools and must not
be treated as independent authorities.

Mandatory human review is required for:

- High-impact factual claims.
- Disputed news information.
- Sensitive political reporting.
- Crime and legal reporting.
- Potentially defamatory content.
- Unusual or conflicting AI outputs.
- Final editorial approval.
- Final video publishing approval.

Human editorial accountability remains mandatory.

## 13. Core AI Strategy

Use the most appropriate model for each task
rather than depending on a single model
for the entire production pipeline.

Prioritise factual accuracy, evidence-based
reasoning, editorial quality, reliability
and cost efficiency.

Model selection must remain flexible so that
the platform can integrate new AI providers
and technologies as the project evolves.
