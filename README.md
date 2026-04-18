# Request Desk - Python Web App (Network Programming)

`Request Desk` is a full Python web application with front-end and back-end.
Users can submit requests, view them in a dashboard, and delete requests from the UI.

The project uses no external dependencies and no database. Data is stored in `data/submissions.json`.

## Technology Stack

- Front-end: `HTML`, `CSS`, `JavaScript` (in `static/`)
- Back-end: `Python` (`http.server` in `server.py`)
- Storage: local `JSON` file (`data/submissions.json`)

## Implemented Functionality

- HTTP server in Python (`http.server` + `ThreadingHTTPServer`)
- Static front-end served by the same back-end
- Request submission form with validation
- Dashboard counters: total, pending, resolved
- Latest requests list and full requests table
- Delete request action directly from table row
- Local JSON persistence in `data/submissions.json`

## API Endpoints

- `GET /api/submissions` - returns all requests (newest first) and stats
- `POST /api/submissions` - creates a new request
- `DELETE /api/submissions/{id}` - deletes request by id

### POST Body Example

```json
{
  "name": "Test User",
  "email": "test@example.com",
  "topic": "feature",
  "priority": "high",
  "message": "Please add quick export for reports."
}
```

Allowed values:
- `topic`: `general`, `bug`, `feature`, `support`, `other`
- `priority`: `low`, `medium`, `high`

## Project Structure

- `server.py` - back-end server, routing, validation, JSON storage
- `client.py` - optional terminal API client (`POST` request helper)
- `static/index.html` - page layout
- `static/style.css` - page styling
- `static/app.js` - front-end logic (load, submit, delete)
- `data/submissions.json` - persisted requests

## Run Locally

1. Start server:
```bash
python server.py
```

2. Open browser:
```text
http://127.0.0.1:8000
```

3. Optional terminal client:
```bash
python client.py
```

## Quick Smoke Test (manual)

1. Submit one request from the form.
2. Verify it appears in dashboard and table.
3. Click `Delete` on that row.
4. Verify the row disappears and counters update.

## Commit Notes

- Project is Python-only (no `node_modules` needed).
- Keep `data/submissions.json` clean before commit/review when needed.
