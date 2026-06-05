# Image Generation Prompts (for ChatGPT / DALL·E)

Create each image below and save it in this `docs/` folder using the **exact
filename** in each heading, so the README picks it up automatically.

**Global style to keep all images consistent** — paste this at the start of every prompt:

> *Clean professional infographic, flat vector style, pure white background (#FFFFFF), crisp modern sans-serif labels, soft drop shadows, generous spacing, a calm blue/teal/green accent palette, high resolution 16:9. Use clean, recognizable real product logos/icons where named (Kafka, Apache Spark, PyTorch, scikit-learn, ChromaDB, LangGraph, Grafana, Loki, JIRA, PagerDuty, AWS S3, Google Cloud Storage, Python, Docker, Airflow). No watermark, no gibberish text, no clutter.*

There are **14 images**. Items marked **(terminal screenshot)** show program
output — you can either screenshot a real `python run.py` run, or generate the
mockup with the prompt provided.

---

## 1. `project-overview.png` — Platform overview banner

> Clean professional infographic, flat vector style, pure white background, 16:9. A high-level overview banner of an "AI-Powered Log Intelligence & Autonomous Incident Response" platform. Left to right horizontal flow of five labeled rounded cards connected by arrows: (1) "Log Sources" with small server/database icons, (2) "Drain3 Log Parsing" with a document-to-structure icon, (3) "ML Anomaly Detection" with a PyTorch flame icon and a small line-chart spike, (4) "Autonomous Agent" with a robot/gear icon, (5) "Incident Ticket & Alert" with a JIRA and PagerDuty style icon. A thin "Monitoring" bar with a Grafana icon runs along the bottom. Calm blue/teal/green accents, soft shadows, modern sans-serif labels. No watermark, no gibberish text.

## 2. `setup-env-overview.png` — Local environment setup

> Clean professional infographic, flat vector style, pure white background, 16:9. Diagram titled "Local Environment Setup". Show a developer laptop on the left with a Python logo. An arrow to a labeled box "venv (isolated environment)" containing small package chips: PyTorch, scikit-learn, pandas, Drain3, LangGraph. Another arrow to a dashed optional box "Docker (optional)" containing four small container icons labeled Kafka, Loki, Grafana, ChromaDB. A small ".env" file icon feeds keys (Groq, JIRA, PagerDuty, AWS/GCP) into the venv box. Calm blue/teal accents, soft shadows, clean sans-serif labels. No watermark, no gibberish text.

## 3. `high-level-architecture.png` — High-level architecture

> Clean professional architecture diagram, flat vector style, pure white background, 16:9. Title "High-Level Architecture". Three labeled column groups with arrows between them: COLUMN 1 "Log Sources" listing App Servers, HDFS/Spark, OpenStack, BGL with small icons. COLUMN 2 "Ingestion & Processing" showing a Kafka icon then a stacked box "Drain3 Parser + Feature Extraction + Isolation Forest + LSTM (PyTorch)". COLUMN 3 split into two stacked boxes: top "PagerDuty Alert — 30-min pre-failure warning" with a PagerDuty-style bell icon, bottom "LangGraph Incident Agent: 1) query metrics 2) ChromaDB runbook RAG 3) change correlation 4) JIRA ticket". A full-width bottom bar "Monitoring: Grafana + Loki" with the Grafana icon. Calm blue/teal/green palette, soft shadows. No watermark, no gibberish text.

## 4. `data-flow.png` — Data flow overview

> Clean professional flowchart, flat vector style, pure white background, 16:9. Title "Data Flow". A left-to-right pipeline of connected rounded nodes with small icons and short labels: "Tail logs (Filebeat)" → "Kafka topics" → "Drain3 templates" → "5-min feature windows" → "Isolation Forest + LSTM scores" → "Consensus anomaly" → "PagerDuty pre-failure alert" → "LangGraph agent (RAG + root cause)" → "JIRA ticket" → "Parquet archive to S3/GCS". Use a flowing arrow path. Calm blue/teal gradient accents on nodes, white background, clean sans-serif labels, soft shadows. No watermark, no gibberish text.

## 5. `drain3-parsing.png` — Drain3 template extraction example *(terminal screenshot)*

> Clean terminal screenshot mockup on a pure white page background, 16:9. A single rounded terminal window with a light theme (white background, dark text, subtle colored syntax). Title bar reads "Drain3 Template Mining". Content shows three raw log lines at top in gray, e.g. "Received request GET /api/v1/orders status=200 latency_ms=87", a downward arrow labeled "Drain3", then a highlighted mined template "Received request <*> <*> status=200 <*>" in teal, and a small summary line "9,000 logs → 32 templates" in green. Crisp monospaced font, soft shadow on the window. No watermark, no gibberish text.

## 6. `lstm-anomaly-chart.png` — LSTM anomaly score chart

> Clean data-visualization chart, flat style, pure white background, 16:9. Title "LSTM Sequence Reconstruction Error — Pre-failure Detection". A single line chart: x-axis "time (5-min windows)", y-axis "reconstruction error / anomaly score". The line stays low and flat for most of the chart (labeled "normal baseline"), then rises sharply near the right. A vertical dashed orange line labeled "Pre-failure warning (-30 min)" sits before a vertical solid red line labeled "Outage". A horizontal dashed gray line labeled "alert threshold". Shade the area above threshold in light red. Calm blue line, white background, clean sans-serif labels, light gridlines. No watermark, no gibberish text.

## 7. `anomaly-timeline.png` — Consensus voting / anomaly timeline

> Clean infographic timeline, flat vector style, pure white background, 16:9. Title "Consensus Anomaly Detection". Three horizontal detector lanes stacked, each labeled on the left: "Statistical Baseline", "Isolation Forest", "LSTM Sequence". Each lane is a row of small cells across time, mostly light gray with a few colored (anomalous) cells clustered on the right. Below them a fourth highlighted lane "Confirmed Anomaly (>=2 votes agree)" with bold teal cells only where at least two lanes overlap. A callout arrow points to the first confirmed cell labeled "first alert: 30 min before outage". White background, soft shadows, clean sans-serif labels. No watermark, no gibberish text.

## 8. `runbook-rag.png` — RAG over runbooks

> Clean professional diagram, flat vector style, pure white background, 16:9. Title "RAG over Runbooks". On the left a stack of document icons labeled "Runbooks & Post-mortems". An arrow "embed" into a cylinder/database icon labeled "ChromaDB Vector Store" (with a small fallback tag "TF-IDF offline"). On the right an "Incident query: top error templates" box with a magnifying-glass icon, arrow into the vector store, and a results panel listing three ranked items: "runbook_db_connection_pool (0.32)", "postmortem_checkout_outage (0.31)", "runbook_openstack_spawn (0.18)". Calm blue/teal accents, white background, clean sans-serif labels, soft shadows. No watermark, no gibberish text.

## 9. `incident-agent-workflow.png` — LangGraph agent workflow

> Clean professional flow diagram, flat vector style, pure white background, 16:9. Title "LangGraph Autonomous Incident Agent". A robot/agent icon at the top center, then four connected step nodes in sequence (use a graph/state-machine look with rounded nodes and directional arrows): Step 1 "Gather metrics + log context" (chart icon), Step 2 "Search runbook RAG" (database + magnifier icon), Step 3 "Correlate change history" (git-branch icon), Step 4 "Create JIRA ticket + resolution plan" (ticket icon). A small Groq + LangGraph logo chip near the agent icon. Calm teal/green accents, white background, clean sans-serif labels, soft shadows. No watermark, no gibberish text.

## 10. `incident-ticket.png` — Auto-created incident ticket *(screenshot)*

> Clean UI mockup on a pure white page background, 16:9. A single rounded card resembling a JIRA incident ticket with a light theme. Header chip "OPS" + title "[Auto] Pre-failure anomaly — likely DB connection pool". A red "Severity: High" badge. Sections with small headings: "Incident Summary", "Metrics Evidence" (three bullet lines), "Suspected Root Cause: Deploy orders-service v2.3 removed legacy index", and a numbered "Resolution Plan" with four short steps. Small JIRA-style and PagerDuty-style icons in the corner. Crisp sans-serif, soft shadow on the card. No watermark, no gibberish text.

## 11. `cloud-architecture.png` — Cloud connectivity (AWS / GCP)

> Clean cloud architecture diagram, flat vector style, pure white background, 16:9. Title "Cloud-Connectable Log Archive". Center box "Pipeline → Parquet writer". Three branching arrows to three destinations: (1) a local folder icon labeled "Local (default)", (2) an AWS S3 bucket icon labeled "s3://bucket (boto3)", (3) a Google Cloud Storage bucket icon labeled "gs://bucket". A small note tag "graceful fallback to local if no credentials". Use official-looking AWS and Google Cloud logos/icons. Calm blue/teal accents, white background, clean sans-serif labels, soft shadows. No watermark, no gibberish text.

## 12. `mlops-architecture.png` — MLOps / CI/CD architecture

> Clean MLOps architecture infographic, flat vector style, pure white background, 16:9. Title "MLOps, CI/CD & Monitoring". A loop/pipeline of nodes with icons: "GitHub Actions (CI: tests + model validation)" → "Airflow DAGs (daily baseline refresh, weekly LSTM retrain)" with an Airflow icon → "Runbook re-index (RAG update)" with a ChromaDB icon → "Deploy" → "Monitor: MTTD/MTTR tracker + alert tuning" with a Grafana icon, arrow looping back to GitHub. Use recognizable GitHub, Airflow, Grafana logos. Calm blue/green accents, white background, clean sans-serif labels, soft shadows. No watermark, no gibberish text.

## 13. `grafana-dashboard.png` — Grafana monitoring dashboard *(dashboard screenshot)*

> Clean dashboard UI mockup on a pure white background, 16:9, light theme (not dark). Title "Log Intelligence — Anomaly & MTTD/MTTR" with a small Grafana icon. A grid of panels: top-left a time-series "Log Volume per Window", top-right a multi-line "Anomaly Score Timeline (baseline · iforest · lstm)" with a spike on the right, middle a state-timeline "Pre-failure Warning Window", a heatmap "Top Error Cluster Heatmap", and a bottom row of four stat panels showing big numbers: "MTTD 8 min", "MTTR 45 min", "Lead 30 min", and a small table "Auto-created Tickets". Calm blue/teal/green panel accents on white, clean sans-serif. No watermark, no gibberish text.

## 14. `terminal-pipeline-run.png` — Full pipeline run *(terminal screenshot)*

> Clean terminal screenshot mockup on a pure white page background, 16:9, light terminal theme (white background, dark text, subtle color highlights). A single rounded terminal window titled "python run.py". Show eight section headers as horizontal divider lines with labels: "1 Log Ingestion", "2 Drain3 Template Mining", "3 Feature Extraction", "4 Anomaly Models", "5 Pre-failure Detection", "6 Autonomous Incident Agent", "7 Compressed Log Archive", "8 MTTD/MTTR Benchmark". Near the bottom show a small bordered table with rows "MTTD 45→8 (82%)" and "MTTR 240→45 (81%)", and a green line "Pre-failure warning issued 30 minutes before the outage." Crisp monospaced font, soft shadow on the window. No watermark, no gibberish text.

---

### Tip for the two "screenshot" terminal images (#5, #14)

For the most authentic look you can capture the **real output** instead of generating it:

```bash
python run.py
```

…then screenshot the terminal and save it as `docs/terminal-pipeline-run.png`.
Both real screenshots and the generated mockups work with the README.
