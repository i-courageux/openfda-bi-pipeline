# OpenFDA Drug Recall BI Pipeline
 
## Business case
[1–2 sentences: what question does this answer, and for whom?]
 
## Architecture
OpenFDA API -> Python/Pandas cleaning -> MySQL -> cron schedule -> Power BI
[Insert your architecture diagram image here]
 
## Setup
1. `python3 -m venv venv && source venv/bin/activate`
2. `pip install -r requirements.txt`
3. Run `schema.sql` in MySQL to create the database and tables
4. Copy `.env.example` to `.env` and fill in your MySQL credentials
5. `python pipeline.py` to run once manually
6. Schedule `run_pipeline.sh` with cron (see Step 4 of the build guide)
7. Open `dashboard.pbix` in Power BI Desktop and click Refresh
 
## Repo contents
- `pipeline.py` — collection, cleaning, and loading
- `schema.sql` — MySQL table definitions
- `run_pipeline.sh` — cron entry point
- `dashboard.pbix` — Power BI report
- `requirements.txt`
 
## Key findings
[2–3 bullet points: what did the data actually show?]