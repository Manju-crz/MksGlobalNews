
# Data and Knowledge Management
# Maithili Global English News

## 1. Objective

Establish a centralised and reliable data management
and knowledge architecture for Maithili Global
English News.

The objective is to maintain a common source of truth
for project instructions, editorial guidelines,
technical architecture, news research, generated
content and production records.

The architecture should allow ChatGPT and Python-based
applications to access relevant project knowledge
while maintaining consistency, security and traceability.

## 2. Central Source of Truth

The central project knowledge repository will act
as the primary source of truth for approved
project documentation and decisions.

Recommended approach:

- Maintain project documentation in GitHub.
- Use version control for all documentation changes.
- Store structured application data in PostgreSQL.
- Use vector search for semantic retrieval where required.
- Make approved project documentation available
  to the ChatGPT Project.
- Allow Python applications to retrieve
  relevant project knowledge.

All project components should follow the latest
approved documentation and architecture decisions.

## 3. Knowledge Categories

Maintain the following knowledge categories:

### A. Project Documentation

- Project overview.
- Project instructions.
- Editorial guidelines.
- Copyright policy.
- Language guidelines.
- News categories.
- Source policy.
- Fact verification.
- TTS voice settings.
- Video production guidelines.
- YouTube publishing guidelines.
- Architecture decisions.
- AI model strategy.
- Data management.
- Automation workflow.
- Quality assurance checklist.

### B. News Research

- News story identification.
- Research reports.
- Source references.
- Extracted factual claims.
- Verification records.
- Conflicting information.
- Editorial decisions.

### C. Generated Content

- Original headlines.
- Research reports.
- English narration scripts.
- YouTube titles.
- Video descriptions.
- Tags and metadata.

### D. Production Information

- Voiceover files.
- Visual assets.
- Subtitle files.
- Generated videos.
- Thumbnails.
- Production metadata.
- Quality assurance records.

### E. Conversation and Decision History

- Important project discussions.
- Approved project decisions.
- Architecture discussions.
- Technical implementation decisions.
- Project change summaries.
- Relevant conversation summaries.

## 4. Storage Architecture

### 4.1 GitHub

Primary purpose:

Version-controlled project documentation,
application source code and configuration templates.

Maintain:

- Markdown documentation.
- Python source code.
- Prompt templates.
- Configuration templates.
- Architecture decision records.
- Test cases.
- Documentation change history.

Benefits:

- Version control.
- Change tracking.
- Collaboration.
- Historical documentation.
- Controlled updates.

GitHub should act as the canonical repository
for approved project documentation.

### 4.2 PostgreSQL

Primary purpose:

Maintain structured application data
and operational records.

Potential information to store:

- News story records.
- Source metadata.
- Claim verification records.
- Editorial approval records.
- AI generation metadata.
- TTS generation records.
- Video production records.
- YouTube publishing records.
- Analytics records.
- Processing status.
- Conversation metadata.

Use appropriate relationships between
news stories, sources, claims and production records.

### 4.3 File and Media Storage

Maintain generated and acquired production
assets in an appropriate file storage system.

Examples:

- Research documents.
- Voiceover audio.
- Generated images.
- Licensed photographs.
- Subtitle files.
- Rendered videos.
- Thumbnails.
- Licensing evidence.

Possible storage options include:

- Local project storage during development.
- Cloud object storage for production.
- Other approved file storage services.

Store file references and metadata in PostgreSQL
where appropriate rather than storing large
media files directly in ordinary database records.

### 4.4 Vector Search

Purpose:

Enable semantic retrieval of relevant
project documentation and historical knowledge.

Potential information to index:

- Project instructions.
- Editorial guidelines.
- Architecture decisions.
- Approved prompts.
- Research reports.
- Historical project discussions.
- Relevant knowledge documents.

The retrieval system should:

- Return relevant document references.
- Preserve document version information.
- Identify the source of retrieved information.
- Prefer current approved documentation.
- Avoid using outdated or superseded instructions.

Vector search is an optional retrieval component
and should not replace the canonical repository.

### 4.5 OpenAI Conversations

Purpose:

Maintain API-side conversation continuity
for interactions with the OpenAI API.

Potential use cases:

- Continue API-based project discussions.
- Maintain conversation context.
- Support multi-step AI workflows.
- Preserve relevant API interaction history.

Important distinction:

OpenAI API Conversations maintain API-side
conversation state.

They do not automatically synchronise
with ChatGPT Project conversations,
ChatGPT Project files or ChatGPT Memory.

A separate integration is required if information
must move between these environments.

## 5. ChatGPT Project Integration

Project documentation should be made available
within the Maithili Global English News
ChatGPT Project.

The ChatGPT Project may use its available
project instructions, uploaded files and
conversation context to assist with project work.

Recommended practices:

- Maintain approved Markdown files in the project.
- Update project files when canonical documentation
  changes.
- Use consistent document naming conventions.
- Maintain document versions and update dates.
- Keep important project decisions documented.
- Avoid relying exclusively on historical
  conversation messages as permanent documentation.

ChatGPT Project context and the central repository
must be treated as separate storage environments
unless an explicit synchronization mechanism
has been implemented.

## 6. Python Application Integration

Python applications should retrieve relevant
project knowledge before generating important outputs.

The application should support:

- Accessing approved project documentation.
- Retrieving relevant editorial instructions.
- Loading approved prompt templates.
- Accessing news research records.
- Retrieving source references.
- Accessing claim verification records.
- Recording AI generation results.
- Maintaining production metadata.

The application should use the latest approved
documentation version wherever possible.

Avoid hardcoding project instructions
inside multiple Python modules.

## 7. Knowledge Synchronization

GitHub or the central knowledge repository
will act as the canonical source of truth
for approved project documentation.

The synchronization architecture should support:

### ChatGPT Project

- Access to relevant project documentation.
- Updates to uploaded project files when necessary.
- Consistent document versions.
- Access to approved project decisions.

### Python Application

- Retrieval of documentation from the central repository.
- Retrieval of relevant knowledge through search.
- Access to approved prompt templates.
- Recording of application-generated updates.

### API Conversations

- Maintain API-side conversation continuity.
- Retrieve project knowledge separately when required.
- Store important approved decisions in the
  central knowledge repository.

### Synchronization Rules

- Every document must have a unique identifier.
- Maintain document version information.
- Record the last updated timestamp.
- Record the source of each update.
- Maintain a change summary.
- Identify conflicting updates.
- Require review before approving significant changes.
- Avoid overwriting newer approved documentation
  with older versions.

Do not assume that a change in one environment
automatically updates every other environment.

## 8. Document Version Management

Maintain version information for every
important project document.

Recommended metadata:

- Document ID.
- Document name.
- Document version.
- Document status.
- Created date.
- Last updated date.
- Updated by.
- Change summary.
- Repository reference.

Suggested document statuses:

- DRAFT.
- UNDER_REVIEW.
- APPROVED.
- DEPRECATED.

Only approved documents should be treated
as authoritative project instructions.

When a document is replaced, retain its
historical version through source control.

## 9. News Story Data Management

Every news story should have a unique
story identifier.

Recommended information:

- Story ID.
- Original headline.
- Approved headline.
- News category.
- Event date.
- Publication date.
- Location.
- Research report.
- Narration script.
- Source references.
- Claim verification records.
- Editorial status.
- Voiceover status.
- Video production status.
- Publishing status.
- YouTube video ID, where applicable.

Maintain separate records for research,
verification, editorial approval and production.

This will make the complete news production
process traceable.

## 10. Conversation Knowledge Management

Important project discussions may contain
decisions and technical information that should
be preserved for future use.

Recommended practices:

- Identify significant project decisions.
- Summarise approved technical discussions.
- Record architecture changes.
- Preserve important implementation decisions.
- Store relevant conversation summaries.
- Link decisions to their supporting discussions.
- Avoid treating unapproved suggestions
  as final project decisions.

Do not automatically treat every AI-generated
response as an approved project instruction.

## 11. Data Security

Protect all project data and application credentials.

Mandatory requirements:

- Never store API keys in Markdown files.
- Never commit passwords or secret tokens to GitHub.
- Use environment variables or secure secrets management.
- Restrict access to sensitive project information.
- Protect OAuth credentials and refresh tokens.
- Use appropriate database access controls.
- Apply secure authentication.
- Maintain appropriate access logs.
- Avoid storing unnecessary personal information.

Review security requirements whenever
new external services are integrated.

## 12. Data Backup and Recovery

Maintain regular backups of important
project documentation and operational data.

Backup coverage should include:

- GitHub documentation and source code.
- PostgreSQL records.
- Research metadata.
- Editorial approval records.
- Important production assets.
- Licensing and permission records.
- Publishing history.

Define appropriate backup frequency
and retention periods.

Periodically verify that backups can
be successfully restored.

## 13. Data Retention

Maintain appropriate retention policies
for different types of information.

Recommended categories:

### Permanent Project Knowledge

- Approved project documentation.
- Architecture decisions.
- Editorial policies.
- Important project decisions.

### Historical Editorial Records

- Approved research reports.
- Source references.
- Claim verification records.
- Published narration scripts.
- Editorial approvals.
- Correction history.

### Production Records

- Generated voiceovers.
- Visual assets.
- Rendered videos.
- Thumbnails.
- Publishing metadata.

### Temporary Data

- Intermediate AI responses.
- Temporary processing files.
- Failed generation outputs.
- Unnecessary cached information.

Retention periods should be defined according
to operational, legal and storage requirements.

## 14. Data Integrity and Traceability

Maintain traceability between:

- News stories and research sources.
- News stories and factual claims.
- Claims and supporting evidence.
- Reports and narration scripts.
- Narration scripts and voiceovers.
- Voiceovers and rendered videos.
- Videos and YouTube publishing records.
- Published videos and analytics.

The system should make it possible to identify
which source material, instructions and AI models
were used to generate a published news video.

## 15. Core Data Management Principle

Maintain a reliable and version-controlled
central source of truth for Maithili Global
English News.

All applications and AI components should
retrieve relevant approved knowledge rather
than relying on inconsistent or outdated
copies of project information.

Data security, accuracy, consistency
and traceability must remain priorities.
