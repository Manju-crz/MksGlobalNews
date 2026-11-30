
# Architecture Decision Records (ADR)

## Project: Maithili Global English News

This document records important technical and architectural decisions for the project.

Each decision should include its objective, rationale, status and implementation considerations.

---

## ADR-001: Project Identity

**Decision:**  
Create Maithili Global English News as an independent news publication and YouTube channel.

**Reason:**  
Establish a distinct editorial identity, brand presence and publishing platform.

**Consequences:**
- Maintain consistent channel branding.
- Use the same project identity across documentation, automation and publishing.
- Produce original English-language news content.

**Status:** ACCEPTED

---

## ADR-002: Editorial Approach

**Decision:**  
Use original AI-assisted journalism based on independently researched and verified information.

**Reason:**  
Avoid unauthorized reproduction of third-party news content and establish a distinct editorial voice.

**Consequences:**
- AI may assist with research, analysis, report generation and narration.
- Important factual claims must be supported by traceable evidence.
- Original headlines and editorial structures must be generated.
- Human editorial review remains mandatory.

**Status:** ACCEPTED

---

## ADR-003: Publishing Approval

**Decision:**  
Require human approval before publishing any news video.

**Reason:**  
Prevent misinformation, factual inaccuracies, copyright violations and editorial errors.

**Consequences:**
- Editorial approval is required before TTS and video production proceed.
- The final rendered video must undergo quality review.
- YouTube publishing must remain blocked until final approval is recorded.
- Automated workflows must not bypass approval requirements.

**Status:** ACCEPTED

---

## ADR-004: Shared AI Knowledge Repository

**Decision:**  
Maintain a central project knowledge repository accessible to ChatGPT-based workflows and Python automation.

**Reason:**  
Ensure that project instructions, editorial guidelines, architecture decisions and production standards remain consistent across different AI interfaces and automation components.

**Proposed Approach:**
- GitHub: Canonical version-controlled repository for project documentation and source code.
- PostgreSQL: Structured project records, workflow status and metadata.
- Vector Search: Retrieval of relevant project documentation and historical knowledge when required.
- ChatGPT Project: Project instructions and reference documentation for interactive work.
- Python Application: Programmatic retrieval of relevant project knowledge before generating outputs.

**Consequences:**
- Documentation changes must be version-controlled.
- API automation must retrieve the latest approved instructions.
- ChatGPT Project files and API-side knowledge must be synchronized through an explicit integration process.
- ChatGPT conversation history must not be assumed to synchronize automatically with the OpenAI API.

**Implementation Note:**  
The central repository should act as the source of truth. Synchronization mechanisms must record document versions, update timestamps and change summaries.

**Status: PROPOSED**

---

## ADR-005: AI Conversation Management

**Decision:**  
Use OpenAI API Conversations for persistent API-side interactions where conversation continuity is required.

**Reason:**  
Maintain relevant context across multiple API interactions without repeatedly transmitting the entire conversation history.

**Implementation Considerations:**
- Maintain conversation identifiers against the relevant project or workflow.
- Separate conversations where different news stories require independent context.
- Retrieve relevant project instructions from the central knowledge repository.
- Store important workflow metadata separately from conversation content.
- Apply suitable retention and security controls.
- Do not use API conversation history as the only source of permanent project knowledge.

**Consequences:**
- API conversation continuity can support multi-stage AI workflows.
- Project documentation remains independently version-controlled.
- Conversation state and project knowledge must be managed as separate architectural components.

**Status: PROPOSED**

---

## ADR-006: Automated Media Production

**Decision:**  
Use Python with FFmpeg and/or MoviePy for automated news video production.

**Reason:**  
Provide a flexible and programmable solution for combining narration, visuals, subtitles, background music and channel branding.

**Proposed Components:**
- Python: Workflow orchestration and production automation.
- FFmpeg: Audio/video processing, encoding and rendering.
- MoviePy: Programmatic video composition where useful.
- TTS Provider: English narration generation.
- Image Generation Services: Original AI-generated visual assets.
- YouTube Data API: Video upload and publishing operations.

**Consequences:**
- Production steps can be automated and repeated consistently.
- Video templates can standardize branding and layout.
- Rendering errors must be detected before publication.
- Generated and acquired media assets must comply with copyright and licensing requirements.
- Human approval remains mandatory before publishing.

**Status: PROPOSED**

---

## Decision Management Guidelines

For every new architectural decision:

1. Assign a unique ADR number.
2. Describe the decision clearly.
3. Record the reason for the decision.
4. Document implementation consequences.
5. Identify dependencies and risks.
6. Assign an appropriate status.
7. Update this document when a decision changes.

## ADR Status Definitions

- **PROPOSED:** Decision is under consideration and not yet implemented.
- **ACCEPTED:** Decision has been approved.
- **IMPLEMENTED:** Decision has been implemented and is operational.
- **DEPRECATED:** Decision is no longer recommended.
- **SUPERSEDED:** Decision has been replaced by another ADR.

## Future Architecture Decisions

The following topics may require separate ADRs as the platform develops:

- News discovery and news data provider selection.
- AI model and API configuration.
- TTS provider selection.
- Database and media storage architecture.
- Authentication and API security.
- Workflow orchestration and job scheduling.
- Monitoring, logging and error handling.
- YouTube publishing and analytics integration.
- Deployment and infrastructure strategy.
