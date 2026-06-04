# Hospital Cloud Adversarial Tester

Hospital Cloud Adversarial Testing Platform: Using red-team thinking to simulate extreme scenarios such as "cloud account suspension/malicious freeze," verifying HIS emergency response process vulnerabilities and generating remediation checklists.

## Target Roles

- **IT Department (Red Team Lead)**: Leads adversarial testing, discovers system vulnerabilities
- **Medical Affairs Department (Risk Threshold Confirmation)**: Confirms business interruption risk tolerance
- **Medical Insurance Office (Compliance Verification)**: Verifies business continuity compliance requirements

## Trigger Scenarios

When cloud vendors experience the following extreme situations, verify whether hospital HIS emergency response processes have vulnerabilities:

1. Cloud account suspended/maliciously frozen
2. Core service interruption exceeds RTO threshold
3. Network partition causes multi-campus disconnection

## Core Modules

| Module | Function |
|--------|----------|
| M1 Scenario Card Engine | State-machine-driven fault scenario simulation |
| M2 Red Team Playbook Engine | Vulnerability detection and response recording |
| M3 Vulnerability Analysis Engine | Gap identification and severity scoring |
| M4 Report Generator | HTML/JSON/scorecard output |
| M5 API+CLI Access Layer | FastAPI + Typer CLI |
| M6 Audit Chain Engine | HMAC chain integrity verification |

## Tech Stack

- **Python FastAPI** - API service
- **Typer** - CLI command line tool
- **SQLite** - Local data storage
- **Pydantic** - Data validation
- **Jinja2** - HTML report templates
- **HMAC-SHA256** - Audit chain integrity

## Directory Structure

```
hospital-cloud-adversarial-tester/
├── src/
│   ├── scenario/      # M1 Scenario Card Engine
│   ├── redteam/      # M2 Red Team Playbook Engine
│   ├── vuln/         # M3 Vulnerability Analysis Engine
│   ├── report/       # M4 Report Generator
│   ├── audit/        # M6 Audit Chain Engine
│   └── api/          # M5 API+CLI
├── data/
│   └── scenario_cards/  # Scenario card sample data
├── tests/
├── templates/         # HTML report templates
└── README.md
```

## Deployment

### Docker Local Deployment (Recommended)

```bash
docker build -t hospital-cloud-adversarial-tester .
docker run -p 8000:8000 \
  -e HMAC_SECRET=your-secret-key \
  hospital-cloud-adversarial-tester
```

### pip Installation

```bash
pip install -r requirements.txt
python -m src.api.main
```

## Configuration

Copy `.env.example` to `.env` and fill in the necessary configuration:

```bash
cp .env.example .env
```

Main configuration items:
- `HMAC_SECRET` - Audit chain integrity key
- `LOG_DIR` - Audit log directory
- `DB_PATH` - SQLite database path

## Usage

### CLI Usage

```bash
# List all scenario cards
python -m src.api.cli scenario list

# Load a scenario card
python -m src.api.cli scenario load <scenario_id>

# Start a drill
python -m src.api.cli drill start --scenario <scenario_id>

# Submit a response step
python -m src.api.cli drill step --step-id <step_id> --response "..."

# Complete the drill and generate report
python -m src.api.cli drill complete

# View drill status
python -m src.api.cli drill status

# Query audit logs
python -m src.api.cli audit query --start-time "2024-01-01"
```

### API Usage

After starting the service, access `http://localhost:8000/docs` to view the OpenAPI documentation.

```bash
# Health check
curl http://localhost:8000/health

# Start a drill
curl -X POST http://localhost:8000/drill/start \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "account_suspended_001"}'

# Submit a response
curl -X POST http://localhost:8000/drill/step \
  -H "Content-Type: application/json" \
  -d '{"step_id": "step_001", "response": "Contacted cloud vendor"}'

# Complete the drill
curl -X POST http://localhost:8000/drill/complete

# Get the report
curl http://localhost:8000/report/latest
```

## API Routes Reference

| Route | Method | Description |
|-------|--------|-------------|
| `/health` | GET | Liveness probe |
| `/ready` | GET | Readiness check |
| `/metrics` | GET | Monitoring metrics |
| `/scenario` | GET | List scenario cards |
| `/scenario/{id}` | GET | Scenario card details |
| `/scenario/{id}/load` | POST | Load scenario card |
| `/drill/start` | POST | Start a drill |
| `/drill/step` | POST | Submit response |
| `/drill/complete` | POST | Complete drill |
| `/drill/status` | GET | Drill status |
| `/report` | GET | Historical reports |
| `/report/{id}` | GET | Report details |

## Development

```bash
# Install development dependencies
pip install -r requirements.txt

# Run tests
pytest tests/ -v

# Code linting
ruff check src/

# API documentation
# Visit http://localhost:8000/docs
```

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
