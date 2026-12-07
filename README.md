# Gourav Srivastava
### Technical Product Owner · AI & GenAI Products · B2B SaaS & Fintech

**At a glance**

- 🤖 **Shipped an LLM product:** resume parser on the OpenAI GPT API. Parsing accuracy went from **89% → 96%** through test-set evaluation and an automated hallucination test suite. [Read the AI case study →](./case-studies/AI-Resume-Parser)
- 📈 **Delivery outcomes:** velocity ↑15% · sprint predictability 80%+ · client feedback turnaround ↓80% · operational efficiency ↑20%
- 🏦 **Enterprise fintech:** Technical PO at Basware, with finance customers in 100+ countries
- 🧭 **Delivery under a fixed date:** [gaming platform auth plan](./Interview-Assignment) with critical path, RAID log, vendor decision and go/no-go gate

📄 [Resume](./resume/Gourav_Srivastava_Resume_PO.docx) · 💼 [LinkedIn](https://www.linkedin.com/in/gouravs26) · CSPO · SAFe 6.0

---

> I build products where business complexity meets engineering precision —  
> turning ambiguous enterprise problems into structured, measurable, and shipped solutions.

3.8 years in product and delivery roles (nearly 2 as Product Owner / Technical Product Owner) and 8+ years of total experience, across B2B SaaS, LLM-powered products, and fintech platforms with customers in 100+ countries. CSPO certified · B.Tech, MBA.

**Currently:** Technical Project Manager at Techindustan, in the AI-native delivery team, delivering with Claude and GitHub Copilot. Before that, I led discovery for a B2C iGaming platform for an international client.

I operate at the layer where product strategy meets execution: defining *what* to build and *why*, aligning engineering and business stakeholders around shared outcomes, and holding the line on measurable impact over output.

---

## What I Bring

| Dimension | In practice |
|---|---|
| **Product Strategy** | Framing the right problem before solutioning; translating ambiguity into a testable hypothesis and a prioritised roadmap |
| **Discovery & Research** | Structuring stakeholder interviews, synthesising user pain into ranked opportunity areas with business context |
| **Execution Rigour** | End-to-end backlog ownership — epics, user stories, acceptance criteria, sprint planning, DoR/DoD, and release governance |
| **Metrics & Outcomes** | Defining success *before* building; separating input metrics from output metrics; designing for measurability from day one |
| **Stakeholder Alignment** | Navigating multi-stakeholder environments across finance, engineering, operations, and C-suite without losing delivery momentum |
| **Data & Validation** | Validating product numbers with SQL to find data-quality issues (incorrect numbers, mismatches) and get them fixed; defining success metrics before build |
| **GenAI & LLM Products** | Prompt and AI-workflow design on the OpenAI GPT API; evaluating AI output against test sets; human-in-the-loop, bias and personal-data safeguards |
| **Platform Thinking** | Designing for scale — API-first integrations, automation pipelines, configurability over one-off customisation |

---

## Impact at a Glance

| Company | Product | Role | Outcome |
|---|---|---|---|
| **Techindustan** (current) | AI-native delivery team · earlier: B2C iGaming platform | Technical Project Manager | Delivering with Claude & GitHub Copilot · Led iGaming discovery: requirements, scope & delivery planning |
| **Basware** | Financial Reporting & Consolidation Platform | Technical Product Owner | Velocity ↑15% · Sprint completion >80% sustained · Data-quality issues found via SQL & fixed · Self-service tooling adopted by 3 teams |
| **Connoisseur Infotech** | AI Resume Parser + ERP Integrations | Product Owner | LLM product (OpenAI GPT) shipped · 5 integrations · Operational efficiency ↑20% · Sprint completion 0 → 80%+ |
| **Comprinno Technology** | Incident & Project Automation | Associate Project Manager | Client feedback turnaround ↓80% · Manual incident steps eliminated · Exceptional Execution award 2023 |

---

## Case Studies

---

### 01 · Financial Reporting Platform
`Enterprise SaaS` · `Fintech` · `Multi-entity Consolidation` · `SAFe Delivery`

*Basware · Technical Product Owner · Nov 2024 – Jun 2026*

**The Problem**

Enterprise finance teams were consolidating data across multiple business units and legal entities through a fragile patchwork of spreadsheets and manual reconciliation. Reporting cycles were slow, error-prone, and invisible to executive stakeholders until deadlines had already slipped.

**The Insight**

The data existed. The problem was the absence of a standardised consolidation structure that could aggregate across entities without custom workarounds for each business unit. Solving for data structure before dashboards was the right delivery sequence — a call that prevented a common trap: building visibility on top of unreliable foundations.

**What I Did**

- Drove product discovery through finance controller and CFO-office interviews to separate the actual bottleneck (consolidation accuracy) from the stated request (better dashboards)
- Prioritised consolidation capabilities in the roadmap before reporting enhancements — a deliberate sequencing decision anchored in reducing data risk upstream
- Introduced SAFe sprint cadence and a Definition of Ready (DoR) gate to eliminate mid-sprint scope ambiguity and unplanned rework
- Aligned engineering, finance, and business unit stakeholders on a phased roadmap with clear entry/exit criteria per phase
- Owned end-to-end backlog: epics, story refinement, acceptance criteria, sprint planning, and release sign-off
- Validated consolidation and dashboard numbers with SQL, found data-quality issues (incorrect numbers, mismatches) and got them fixed

**Outcomes**

- Team velocity improved ~15% through backlog hygiene and upstream clarity on requirements
- Sprint completion rate sustained consistently above 80%
- Reduced manual reporting effort and improved financial data confidence across multi-entity consolidation
- Self-service tooling adopted across 3 teams

📁 [View Case Study →](./case-studies/Financial-Reporting-Platform)

---

### 02 · Incident Management Automation
`Platform Integration` · `Prometheus · PagerDuty · Jira Service Management · Slack` · `MTTA / MTTR`

*Comprinno Technology · Associate Project Manager · Jan 2023 – Jul 2024*

**The Problem**

Production incidents were being handled reactively across four disconnected tools. Engineers manually triaged alerts, hand-typed tickets, and notified stakeholders through separate channels — introducing compounding delays at every handoff. For a platform with enterprise SLA commitments, this was a structural risk, not a process gap.

**The Insight**

Every minute between detection and acknowledgement widens the blast radius. The fix was not better tooling in isolation — it was eliminating the human handoffs *between* tools entirely. The data needed to route and resolve each incident already existed across the stack; the workflow just wasn't connected.

**What I Did**

- Mapped the full incident lifecycle from Prometheus alert trigger to engineer resolution and identified five manual touchpoints that could be fully automated without reducing decision quality
- Defined the target-state workflow: Prometheus → AlertManager → PagerDuty → Jira Service Management → Slack, with zero manual intervention required for ticket creation, routing, or stakeholder notification
- Wrote user stories with hard acceptance criteria: ticket created within 60 seconds of alert, priority mapped from PagerDuty severity, service ownership routing automated, Slack notification triggered in parallel
- Coordinated delivery across engineering, operations, and support stakeholders with clear ownership boundaries at each integration point

**Outcomes**

- Client feedback turnaround reduced by ~80% through the Jira–Slack integration
- Manual incident creation and stakeholder notification steps fully eliminated
- Established a scalable, auditable pipeline with end-to-end traceability from alert to resolution

📁 [View Case Study →](./case-studies/Jira-Service-Desk-Integration)

---

### 03 · AI Resume Parser
`GenAI / LLM (OpenAI GPT)` · `AI Evaluation` · `Responsible AI` · `0→1 Product` · `ERP Integration`

*Connoisseur Infotech · Product Owner · Jul 2024 – Nov 2024*

**The Problem**

Recruiters were spending the majority of their screening time on low-signal, high-volume work: manually extracting data from resumes, re-applying evaluation criteria inconsistently, and delaying shortlisting decisions because the pipeline couldn't keep pace with candidate volume.

**The Insight**

The bottleneck was not evaluator judgment — recruiters were good at their job. The problem was the upstream cost of getting candidates *to* the evaluation stage. Automating structured extraction (not scoring, not final decisions) would free recruiter capacity for the work that actually required human judgment, while improving consistency on the work that did not.

**What I Did**

- Ran structured discovery interviews with recruiters and hiring managers to validate the hypothesis: screening time, not evaluation quality, was the primary constraint
- Defined the product scope: resume parsing (PDF and DOCX), structured candidate data extraction, AI-generated candidate summaries, and job-to-candidate scoring — deliberately excluding interview scheduling and offer management to keep focus on the highest-value layer
- Set hard accuracy and performance thresholds in acceptance criteria (parsing accuracy >95%, processing time <10 seconds per resume) rather than leaving quality as a post-launch conversation
- Designed the prompts and AI workflows on the OpenAI GPT API behind extraction and candidate summaries
- Evaluated AI output against a test set of sample resumes. Early accuracy (89%) was low because the test data was too thin, so I expanded the test set and built an automated test suite, run with a single command, that also catches hallucinated skills and details
- Weighed cost per resume, response time and GPT model choice, and chose an LLM over a rules-based parsing library to handle widely varying resume layouts
- Kept recruiters in the loop for every shortlisting decision, checked scoring for bias (names, career gaps, colleges), and set rules for handling personal data in resumes
- Delivered 5 ERP and communication integrations, including real-time event and notification flows, connecting the parser to downstream recruitment and onboarding workflows
- Owned the full backlog across five epics from discovery through launch

**Success Metrics Defined Pre-Build**

| Metric | Target |
|---|---|
| Resume screening time | ↓ 50% |
| Candidate processing speed | ↑ 40% |
| Parsing accuracy | > 95% → **achieved 96%** (from 89%) |
| Candidate match accuracy | > 85% |
| Hiring cycle time | ↓ 20% |

**Outcomes**

- **Parsing accuracy raised from 89% to 96%**, beating the >95% target
- Operational efficiency improved ~20% through the ERP and communication integrations
- Post-launch defects reduced by writing negative scenarios and edge cases into acceptance criteria
- Sprint completion scaled from near-zero to 80%+ within one quarter through structured agile delivery

📁 [View Case Study →](./case-studies/AI-Resume-Parser) · [AI approach & responsible AI →](./case-studies/AI-Resume-Parser#ai-approach--responsible-ai)

---

### 04 · Release Notes Automation
`Internal Tooling` · `Workflow Automation` · `Jira + Confluence + AI`

**The Problem**

Post-sprint release notes were a 2-hour manual process every sprint: reviewing completed Jira stories one by one, writing summaries in inconsistent formats, and notifying stakeholders days after sprint close. A communication artefact that should take minutes was becoming a recurring delivery tax.

**The Insight**

The data needed to generate release notes already existed in Jira at sprint close — completed stories, story types, and feature descriptions. The gap was the translation layer between structured Jira data and readable stakeholder communication. This was an automation problem, not a writing problem.

**What I Did**

- Defined a trigger-based workflow: sprint close in Jira → completed stories extracted automatically → AI-generated summary → Confluence page published → stakeholders notified without manual intervention
- Enforced format standardisation *before* automating — resolving inconsistency at the source rather than embedding it into the pipeline
- Aligned stakeholders on a consistent release note structure so the output was immediately usable, not just fast

**Outcomes**

| Metric | Before | After |
|---|---|---|
| Release notes creation time | ~2 hours | ~10 minutes |
| Format consistency | Variable per sprint | Standardised |
| Stakeholder notification | Manual / delayed | Automatic at sprint close |

📁 [View Case Study →](./case-studies/Release-Notes)

---

### 05 · Gaming Platform Auth: Delivery Plan Against a Fixed Launch Date
`iGaming` · `Multi-tenant Platform` · `Compliance & KYC` · `Interview Exercise`

**The Problem**

A multi-tenant online gaming platform needed authentication and authorization delivered for a licence-fixed launch in Canada (excluding Ontario), with LATAM to follow. Four engineering teams were involved, the identity vendor was not yet chosen, and compliance and legal had to sign off on KYC, responsible gaming and data residency.

**What I Did**

- Planned a 16-week phased delivery (T-16 → T-0) around an MVP slice: one brand, one market, web, where a real player can log in and place one real-money bet, before expanding to all brands and partners
- Mapped the critical path across four teams, compliance and the vendor, and named the vendor decision as the dependency blocking three teams
- Drove the identity-vendor decision to a deadline: a hard decision date ahead of the risk trigger, procurement and legal committed to it, and teams unblocked meanwhile on a mocked identity provider
- Built a RAID log where every risk has a concrete trigger (e.g. "no signed contract by T-13"), not "monitor closely"
- Wrote a go/no-go checklist with a hard "No" condition per item (e.g. a self-excluded test player can place a bet), plus an amber stakeholder update and calls on six judgement scenarios

📁 [View Exercise →](./Interview-Assignment)

---

## Repository Structure

```
Portfolio/
├── case-studies/             # Full case studies: PRDs, user stories, acceptance criteria, metrics
│   ├── Financial-Reporting-Platform/
│   ├── AI-Resume-Parser/
│   ├── Jira-Service-Desk-Integration/
│   └── Release-Notes/
├── Interview-Assignment/     # Gaming platform auth delivery plan (brief + response)
├── agile-artifacts/          # Roadmap, acceptance criteria, user story examples
├── backlog/                  # Prioritisation framework with an applied example
├── Comprinno/                # Jira Service Desk walkthrough video, execution award
├── resume/                   # Current resume
└── product-metrics.md        # Quantified outcomes by company and role
```

📄 [Download resume](./resume/Gourav_Srivastava_Resume_PO.docx)

---

## Certifications

- **CSPO**: Certified Scrum Product Owner · Scrum Alliance
- **SAFe® 6.0**: Complete Scaled Agile Framework In-Depth
- **AWS Certified Cloud Practitioner**
- **Machine Learning for PMs**: Managing ML Projects · ML Foundations for Product Managers · Human Factors in AI (Duke University)
- **Generative AI for Product Managers**
- **Oracle ERP**: Functional Principles of EBS & SaaS (SCM)

---

## Connect

**LinkedIn:** [linkedin.com/in/gouravs26](https://www.linkedin.com/in/gouravs26)  
**GitHub:** [github.com/GouravSrivastava-PO](https://github.com/GouravSrivastava-PO)

