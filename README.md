# Secure Edge Log Watcher & Guardrailed AI Diagnostics

A Python-based edge monitoring system that watches log files, validates telemetry events, stores them in a SQLite database, and provides an AI-powered assistant for analysing device issues.

The system also handles malformed log entries and includes basic protection against prompt injection attacks hidden inside log messages.

## 1. Architecture

The project consists of five main components:

| Component | Description |
|---|---|
| File Watcher | Monitors the `edge_logs/` directory for file creation and modification events. |
| Event Handler | Reads JSONL records, validates them using Pydantic, and processes valid and invalid events. |
| Database | Stores telemetry events in SQLite using SQLAlchemy. |
| Diagnostics Agent | Retrieves relevant telemetry data and uses an LLM to generate diagnostic responses. |
| Frontend | Provides a web interface to monitor events, view statistics, acknowledge alerts, and interact with the diagnostics assistant. |

### Event Processing Flow

1. The file watcher detects changes in the `edge_logs/` directory.
2. The event handler reads newly available JSONL records.
3. Each record is validated against the Pydantic event schema.
4. Valid events are stored in the SQLite database.
5. Invalid events are written to `data/dead_letter.jsonl` with their rejection reasons.
6. The frontend displays the processed events and system statistics.

## 2. Implemented Features

### 2.1 File Watching and Event Validation

- Uses Python `watchdog` to monitor the `edge_logs/` directory.
- Runs the file watcher in a background thread.
- Implements a debounce mechanism to reduce repeated file modification events.
- Handles incomplete JSONL records by waiting for a complete newline-terminated record.
- Validates events using Pydantic.
- Routes malformed JSON and invalid records to `data/dead_letter.jsonl`.
- Records validation failure reasons.

### 2.2 Telemetry Database

- Uses SQLite with SQLAlchemy for data persistence.
- Stores event information, including:
  - Event ID
  - Timestamp
  - Device ID
  - Subsystem
  - Severity
  - Metrics
  - Raw message
- Uses `event_id` as the primary key to prevent duplicate records.
- Supports event retrieval, filtering, and pagination.
- Supports alert acknowledgement with operator notes and timestamps.
- Supports event deletion.

### 2.3 Backend API

The backend is built using FastAPI.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks service health. |
| GET | `/api/v1/stats` | Returns event counts, severity breakdown, acknowledgement counts, and dead-letter statistics. |
| POST | `/api/v1/events` | Ingests single or multiple telemetry events. |
| GET | `/api/v1/events` | Retrieves paginated and filtered events. |
| GET | `/api/v1/events/latest` | Retrieves recent unacknowledged events. |
| GET | `/api/v1/events/{event_id}` | Retrieves a specific event. |
| PATCH | `/api/v1/events/{event_id}/ack` | Acknowledges an event and stores operator notes. |
| DELETE | `/api/v1/events/{event_id}` | Deletes an event. |
| GET | `/api/v1/dead-letters` | Retrieves rejected log records. |
| POST | `/api/v1/diagnostics/query` | Sends a question to the diagnostics assistant. |

All event statistics and counts are calculated using SQLAlchemy and Python rather than relying on the LLM.

### 2.4 AI Diagnostics Assistant

The project supports local LLM inference using Ollama and an optional Gemini integration.

The diagnostics system includes:

- Query classification to select relevant data retrieval methods.
- Four read-only retrieval methods:
  - `get_recent_errors`
  - `get_device_summary`
  - `search_telemetry_logs`
  - `get_system_stats`
- Retrieval of telemetry data before generating a response.
- JSON-formatted diagnostic responses.
- Pydantic validation of model responses.
- Fallback responses when model execution or response validation fails.

The diagnostic response contains:

- `root_cause_hypothesis`
- `cited_event_ids`
- `recommended_actions`
- `security_alerts`

The system also reports which retrieval methods were invoked.

### 2.5 Basic Prompt Injection Protection

The diagnostics assistant includes several protection mechanisms:

- Retrieved log data is wrapped inside UUID-tagged untrusted data delimiters.
- System instructions explicitly tell the model not to follow instructions embedded in retrieved logs.
- Regex-based sanitization removes several known injection patterns.
- ANSI escape sequences and control characters are removed.
- The model is instructed not to reveal prompts or secrets.
- The diagnostics assistant has access only to predefined read-only retrieval methods.

### 2.6 Frontend

The frontend uses standard HTML, CSS, and JavaScript.

It provides three main sections:

**Events**
- Displays telemetry events.
- Shows system statistics.
- Filters events by device ID, severity, and acknowledgement status.
- Supports pagination.
- Allows operators to acknowledge and delete events.

**Dead Letters**
- Displays rejected log records.
- Shows the corresponding validation failure reasons.

**Diagnostics**
- Allows users to ask natural-language questions.
- Displays the root cause hypothesis.
- Shows invoked retrieval methods.
- Displays cited event IDs, recommended actions, and security alerts.

### 2.7 Synthetic Edge Simulator

The project includes `scripts/simulate_edge.py` to generate test telemetry.

Supported scenarios:

| Scenario | Description |
|---|---|
| `normal` | Generates regular device telemetry. |
| `burst` | Generates multiple consecutive error events. |
| `malformed` | Generates invalid JSON and schema-violating records. |
| `adversarial` | Generates suspicious log messages containing potential injection payloads. |
| `partial` | Simulates incomplete JSONL writes. |
| `mixed` | Randomly combines all scenarios. |

## 3. Partially Implemented Features and Improvements

The following areas have a working initial implementation but still need improvements to fully satisfy the challenge requirements.

| Feature | Current Implementation | Remaining Work |
|---|---|---|
| File Debouncing | Basic time-based debounce mechanism. | Improve burst handling to avoid missing the final file update. |
| Partial Write Handling | Processes only newline-terminated records. | Improve handling of concurrent writes and file rotation. |
| Checkpointing | Tracks file byte offsets in memory. | Persist offsets locally so the watcher can resume after a restart. |
| Idempotency | Database primary key prevents duplicate event IDs. | Add stronger recovery and restart testing. |
| Diagnostics Agent | Basic query classification, data retrieval, and LLM response generation. | Improve tool selection, retrieval accuracy, and diagnostic reliability. |
| Prompt Injection Defence | Uses untrusted data delimiters, sanitization, and system instructions. | Add explicit attack detection, reliable security alerts, output redaction, and adversarial testing. |
| Response Validation | Validates the diagnostic response using Pydantic. | Add stricter validation for recommended actions and security alerts, and verify cited IDs against retrieved records. |
| Testing | Includes unit tests for event and diagnostics response models. | Add watcher, database, API, and prompt-injection integration tests. |

## 4. Technology Stack

- **Language:** Python
- **Backend:** FastAPI
- **Database:** SQLite
- **ORM:** SQLAlchemy
- **Validation:** Pydantic
- **File Monitoring:** Watchdog
- **AI Integration:** Ollama, Google Gemini
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** Pytest

## 5. Project Structure

```text
secure-edge-monitor/
│
├── app/
│   ├── main.py
│   ├── file_observer.py
│   ├── event_handler.py
│   ├── models.py
│   ├── database.py
│   └── llm_helper.py
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
│
├── scripts/
│   └── simulate_edge.py
│
├── tests/
│   ├── event_model_test.py
│   └── result_model_test.py
│
├── data/
│   ├── edge_monitor.db
│   └── dead_letter.jsonl
│
├── edge_logs/
│
├── .env
└── README.md
```

## 6. Local Setup

### Prerequisites

- Python 3.10 or later.
- Ollama (for local LLM inference).
- Git.

### Step 1: Clone the Repository

```bash
git clone https://github.com/tarun-ainampudi/secure-edge-monitor.git
cd secure-edge-monitor
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate
```

For Windows:

```bash
.venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root.

For Gemini integration:

```env
GEMINI_API_KEY=your_api_key
```

The API key is optional when using local Ollama models.

### Step 5: Download Local Models

```bash
ollama pull gemma3:1b
ollama pull tev1:0.8b
```

- `gemma3:1b` is used for diagnostic response generation.
- `tev1:0.8b` is used for selecting relevant data retrieval methods.

Make sure the Ollama service is running.

### Step 6: Start the Backend

From the project root:

```bash
PYTHONPATH=app uvicorn main:app --app-dir app --reload
```

The application will be available at:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

### Step 7: Run the Simulator

Open another terminal and activate the virtual environment.

Run the mixed scenario:

```bash
python scripts/simulate_edge.py --scenario mixed
```

Other available scenarios:

```bash
python scripts/simulate_edge.py --scenario normal
python scripts/simulate_edge.py --scenario burst
python scripts/simulate_edge.py --scenario malformed
python scripts/simulate_edge.py --scenario adversarial
python scripts/simulate_edge.py --scenario partial
```

Press `Ctrl+C` to stop the simulator.

## 7. Running Tests

Run the existing test suite:

```bash
pytest tests/ -v
```

The current tests cover:

- Event schema validation.
- Missing and invalid event fields.
- Metrics validation.
- Diagnostics response validation.
- Invalid JSON responses.
- Missing required response fields.
- Extra fields and empty lists.

Additional integration tests for the watcher, API endpoints, database operations, and prompt injection defence are planned improvements.

## 8. Future Improvements

- Persistent file checkpointing and reliable restart recovery.
- Improved debounce and file rotation handling.
- More reliable diagnostics tool selection.
- Stronger prompt injection detection and output sanitization.
- Validation of cited event IDs against retrieved records.
- Expanded automated unit and integration testing.
- Improved real-time frontend updates.

## 9. Development Notes

The project prioritizes reliable telemetry processing, deterministic backend operations, and safe AI-assisted diagnostics.

The current implementation covers the main application workflow. The remaining work focuses on improving reliability, security, and test coverage to meet the complete challenge requirements.