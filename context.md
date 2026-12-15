# Project 4 Context: Financial Data API and Cloud Integration

- **Repository / Folder:** `fin_data_api`
- **Portfolio Project #:** 4 of 5
- **Recommended Build Order:** #3 / Last (serves validated outputs from earlier projects)
- **Estimated Effort:** 6–8 focused sessions (2–3 hours per session)
- **Current Status:** Active Build (ADRs locked in Phase 0: Render Free Docker, GitHub Projects, bundled read-only SQLite snapshot, Power BI + Excel Power Query)
- **Target Roles:** BI Engineer, Analytics Engineer, Consulting, Fintech
- **Niche Fit:** APIs, cloud integration, security hygiene, and enterprise delivery governance

## 1. Why This Project Exists (Outreach Provenance)
- **Ahmed Izhar (Program Governance Consultant — Deloitte):** Stated that basic literacy in APIs, cloud, integrations, and enterprise systems is a strong advantage in consulting and fintech; described his daily work as tracking delivery, risks, dependencies, and vendors across banking technology programs.
- **Minahil Mahmood Bhatti (HR Professional):** Emphasized conversational fluency in delivery/collaboration tools such as Jira and GitHub alongside communication.
- **Umair Ahmed Siddiqui (Business Analyst — HBL):** Highlighted taking requirements from business users and domain understanding.

## 2. Why Build Order #3 (Last)
1. Exposes validated datasets produced by earlier portfolio projects:
   - Institutional 13F funds & convergence signals from Projects 1 & 5 (`sec_13f_analyzer` / `sec_13f_autopilot`).
   - Company financial statements & ratios by ticker from Project 2 (`fin_report_pipeline`).
2. Integrates a notification hook when Project 5 publishes a new quarter.
3. Building last ensures upstream schemas and validated data contracts are already stable.

## 3. Portfolio & Environment Constraints
- **Budget / Tooling:** Free-tier cloud hosting only (verify current free-tier limits, sleep/cold-start behavior, and bandwidth rules before selecting); free-tier Jira or GitHub Projects.
- **Hardware / OS:** Windows laptop; Docker + GitHub Actions CI/CD.
- **Agent Quota:** Quota-limited CLI coding agent—Muhammad owns requirements, governance artifacts, API contract, and security decisions; AI builds scaffolding, Dockerfile, tests, and CI.

## 4. Locked Architecture Decisions
1. **Free-Tier Cloud Host (ADR-001):** Render Free Web Service (Docker + `render.yaml`, 512 MB RAM, 0.1 CPU, 750 hrs/mo, stateless, 15-min inactivity spin-down / ~50–60s cold start).
2. **Delivery Tracker (ADR-002):** GitHub Projects (backlog and milestones tracked in `docs/governance/delivery_plan.md`).
3. **Data Storage on Free Tier (ADR-003):** Bundled read-only SQLite snapshot (`data/api_snapshot.db`) refreshed via `scripts/sync_upstream.py` and GitHub Actions.
4. **Primary BI Consumers (ADR-004):** Both Power BI Web Connector and Excel Power Query (`From Web`) using parameterized `X-API-Key` headers, plus a verified Python `httpx` client.

## 5. Target Interview Story
> *"I exposed validated financial data through a secured, deployed API and ran the delivery like a small program, with a RAID log and status reporting."*
