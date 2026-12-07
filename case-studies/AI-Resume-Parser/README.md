# AI Resume Parser Platform

`Connoisseur Infotech` · Product Owner · Jul 2024 – Nov 2024

**Artifacts in this folder:** [PRD](./PRD.md) · [User Stories](./USER_STORIES.md) · [Success Metrics](./SUCCESS_METRICS.md)

## Overview

Led product delivery for an LLM-powered Resume Parser platform built on the OpenAI GPT API, designed to automate candidate screening and reduce manual recruitment effort.

The platform used GPT models, through prompts and AI workflows I designed, to extract candidate information from resumes and map it to job requirements.

---

## Business Problem

Recruiters spent significant time manually reviewing resumes.

Challenges included:

* High screening effort.
* Inconsistent candidate evaluation.
* Delayed hiring cycles.
* Difficulty identifying suitable candidates at scale.

---

## Product Goal

Build an AI-driven solution capable of:

* Parsing resumes automatically.
* Extracting structured candidate data.
* Matching candidates against job requirements.
* Reducing recruiter workload.

---

## My Role

Product Owner

### Responsibilities

* Product discovery, including weekly conversations with users.
* Stakeholder interviews.
* Backlog ownership.
* Sprint planning.
* User story definition.
* Acceptance criteria creation.
* Release planning.
* Designing the prompts and AI workflows behind parsing and summaries.
* Evaluating AI output quality (test set, automated test suite, hallucination checks) and setting responsible-AI safeguards.

---

## Key Features

### Resume Parsing

Extracted:

* Candidate Name
* Contact Information
* Skills
* Experience
* Education
* Certifications

### AI Matching Engine

* Job-to-candidate scoring.
* Skill matching.
* Experience relevance analysis.

### Recruiter Dashboard

* Candidate ranking.
* Search and filtering.
* Hiring insights.

### ERP & Communication Integrations

5 integrations delivered, including real-time event and notification flows.

* Recruitment workflow integration.
* Candidate data synchronization.
* Automated onboarding workflows.

---

## AI Approach & Responsible AI

### 1. Model & prompts

* **Model:** OpenAI GPT, called through the API.
* **Prompt & workflow design (my part):** prompts for structured extraction (name, contact, skills, experience, education, certifications), candidate summaries, and job-to-candidate matching.

### 2. Defining "good" before building

The targets went into acceptance criteria, so quality was a release condition and not something to discuss after launch.

| What we measured | Target | Result |
|---|---|---|
| Parsing accuracy (fields extracted correctly) | > 95% | **96%** (from 89% at first test) |
| Candidate match accuracy | > 85% | |
| Processing time per resume | < 10 seconds | |

### 3. The evaluation story: 89% → 96%

* **What we found:** the first accuracy result was **89%**, below target. The main cause was the **test data**: the set of sample resumes was too small to show where extraction was going wrong.
* **What we changed:**
  * **Expanded the test set** so failures became visible and could be fixed.
  * **Built an automated test suite that runs with a single command,** so every prompt or model change could be re-tested in full instead of spot-checked.
  * **Added hallucination tests:** checks that the model doesn't invent skills or details that aren't in the resume.
* **Result:** parsing accuracy rose to **96%**, beating the >95% target.

### 4. Trade-offs

* **Why an LLM, not a standard parsing library:** resume layouts vary too widely for fixed parsing rules, and an LLM handles that variation better.
* **Cost vs. quality vs. speed:** weighed cost per resume, response time (<10 s target) and a cheaper vs. a more capable GPT model.

### 5. Responsible AI

* **Human-in-the-loop:** the tool supports recruiters and never makes the decision. It extracts, summarises and ranks, and a recruiter makes every shortlisting decision. Automatic rejection was explicitly out of scope.
* **Bias & fairness:** resume screening is a high-risk use of AI, so scoring was checked for signals that should not affect a candidate's rank, such as names, career gaps and college.
* **Personal data (PII):** resumes are full of personal data, so we set rules for handling it: who can access it, how long it is kept, and not sending data the model doesn't need.

---

## Sample User Story

**As a Recruiter**

I want resumes to be parsed automatically

So that I can quickly identify qualified candidates without manual review.

### Acceptance Criteria

* Resume processed within 10 seconds.
* Candidate profile generated automatically.
* Skills extracted with high accuracy.
* Matching score displayed.

---

## Success Metrics

* Reduced manual screening effort.
* Faster candidate shortlisting.
* Improved recruiter productivity.
* Higher candidate processing capacity.

---

## Outcome

**Parsing accuracy: 89% → 96%** (target >95%) · Operational efficiency ↑20% through 5 ERP & communication integrations.

Delivered an AI-enabled recruitment solution that improved hiring efficiency, streamlined recruiter workflows, and enabled scalable candidate evaluation through automation and structured data extraction.
