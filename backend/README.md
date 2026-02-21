# Backend

## Run
```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

## Phase 1 endpoints
- `POST /analyze` (multipart form-data with `image`)
  - returns: `analysis_id`, masks, 10 shirt previews, 10 background previews
- `GET /recommendations/{analysis_id}`
  - returns: top 5 and avoid 5 variants, with contrast + harmony evidence
