# Synthetic India Fire Risk Analysis

A reproducible educational project with 1,000 synthetic records across Bengaluru, Mumbai, New Delhi, Chennai, Hyderabad and Kolkata. The supplied San Francisco CSV was used only as a schema reference (no more than its first 1,000 rows); its records and locations are not reused. Results are synthetic and are not official incident statistics.

The dashboard includes searchable city/cause/building filters, paged records, missing/duplicate summaries, filtered CSV export, descriptive statistics, distributions, correlation, temporal trends, and the requested chart families. The Relationships page shows response/damage, station distance/response, building age/severity, weather/count, and cause/severity associations with a fishbone of possible contributors. Associations do not prove causation.

## Run after extracting (two PowerShell terminals)

In both terminals, change directory to the extracted fire-risk-dashboard folder.

Backend:
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.app:app --reload

Frontend (second terminal):
cd frontend
npm install
npm run dev

Open the Vite URL shown in the terminal, usually http://localhost:5173. Regenerate the CSV from the project root with py backend/generate_data.py.
