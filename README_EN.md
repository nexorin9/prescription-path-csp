# Prescription Path Constraint Solver (Prescription Path CSP)

Model medical insurance review rules, drug interactions, allergy history, and price limits as a finite constraint system. Input patient diagnosis and current medications, use CP-SAT to backward-enumerate "safely prescribable prescription paths", and output "safe prescription ranges" instead of "violation warnings". Help doctors avoid rejections at the source rather than intercepting them afterward.

## Core Features

- **Constraint Modeling Engine**: Models drug interactions, dosage limits, route restrictions, time windows, insurance rules, and allergy contraindications as CP-SAT processable constraints
- **CP-SAT Solver**: Based on Google OR-Tools CP-SAT solver, enumerates all safe prescription combinations that satisfy constraints
- **Prescription Recommendation Engine**: Integrates constraint solving results to generate user-friendly prescription suggestions

## Tech Stack

- **Python**: Data models, constraint modeling engine, CP-SAT solver
- **TypeScript/Node.js**: CLI tool, Web API service
- **Google OR-Tools**: CP-SAT constraint solving

## Directory Structure

```
prescription-path-csp/
├── src/
│   ├── data/           # Data model layer
│   │   ├── drug_dict.py
│   │   ├── drug_interaction.py
│   │   └── patient.py
│   ├── engine/         # Constraint modeling engine
│   │   └── constraint_model.py
│   ├── solver.py       # CP-SAT solver
│   ├── recommendation_engine.py  # Recommendation engine
│   └── cli.py          # Python CLI entry point
├── data/               # Sample data
│   ├── drugs_sample.json
│   ├── interactions_sample.json
│   ├── patients_sample.json
│   └── insurance_rules_sample.yaml
├── ts-cli/             # TypeScript CLI tool
└── ts-api/            # TypeScript Web API service
```

## Installation

### Environment Requirements

- Python 3.8+
- Node.js 16+ (for CLI and API)

### Installation Steps

```bash
# 1. After cloning, enter the directory
cd prescription-path-csp

# 2. Install Python dependencies
pip install ortools>=9.0
pip install -r requirements.txt

# 3. Install Node.js CLI dependencies
cd ts-cli && npm install && npm run build && cd ..

# 4. Install Node.js API dependencies
cd ts-api && npm install && npm run build && cd ..
```

## Quick Start

### Method 1: Python CLI (Recommended)

```bash
# Query safe prescriptions
python -m src.cli prescribe --patient-id P001

# List all drugs
python -m src.cli list-drugs

# Check drug interactions
python -m src.cli check-interaction --drug-a D001 --drug-b D002

# Batch prescription detection
python -m src.cli batch --input batch_requests.json -o results.csv

# Prescription history tracing
python -m src.cli history --patient-id P001

# Medical insurance rule conflict detection
python -m src.cli check-rules
```

### Method 2: TypeScript CLI

```bash
cd ts-cli
node dist/index.js prescribe --patient-id P001
node dist/index.js list-drugs
node dist/index.js check-interaction --drug-a D001 --drug-b D002
```

### Method 3: Web API + Visualization Interface

```bash
cd ts-api
npm start
```

Then access:
- Visualization interface: http://localhost:3000
- API endpoint: http://localhost:3000/api/drugs

## Usage

### Python CLI Detailed Usage

#### Basic Prescription Query

```bash
# Query by patient ID
python -m src.cli prescribe --patient-id P001

# Specify diagnosis
python -m src.cli prescribe --patient-id P001 --diagnosis J18.9

# Add allergy information
python -m src.cli prescribe --patient-id P001 --allergies D005

# Add current medications
python -m src.cli prescribe --patient-id P001 --current-meds D007,D011

# Limit candidate drug range
python -m src.cli prescribe --patient-id P001 --drugs D001 D002 D003

# JSON format output
python -m src.cli prescribe --patient-id P001 -f json -o result.json
```

#### Batch Processing

```bash
# JSON batch request
python -m src.cli batch --input batch_requests.json -o results.csv

# YAML batch request
python -m src.cli batch --input batch_requests.yaml -o results.json
```

#### History Tracing

```bash
# Analyze specified patient history
python -m src.cli history --patient-id P001

# List all patients with history
python -m src.cli history --list

# Generate overall summary report
python -m src.cli history --summary

# Find potential interactions in historical prescriptions
python -m src.cli history --find-interactions
```

### TypeScript CLI Detailed Usage

```bash
# Prescription query
node dist/index.js prescribe --patient-id P001 --diagnosis J18.9

# List drugs
node dist/index.js list-drugs

# Check interactions
node dist/index.js check-interaction --drug-a D001 --drug-b D002
```

### Web API Endpoints

| Method | Path | Description |
|------|------|------|
| GET | `/api/health` | Health check |
| GET | `/api/drugs` | Get drug list |
| GET | `/api/interactions?drug=CODE` | Query drug interactions |
| GET | `/api/patients/:id` | Get patient information |
| POST | `/api/prescribe` | Prescription path solving |
| POST | `/api/prescribe/batch` | Batch prescription detection |

#### API Call Examples

```bash
# Health check
curl http://localhost:3000/api/health

# Get drug list
curl http://localhost:3000/api/drugs

# Query interactions
curl "http://localhost:3000/api/interactions?drug=D001&drug=D002"

# Prescription solving
curl -X POST http://localhost:3000/api/prescribe \
  -H "Content-Type: application/json" \
  -d '{"patient_id": "P001", "diagnosis": "J18.9"}'
```

## Input/Output Examples

**Input**: Patient P001, diagnosis J06.901 (acute upper respiratory infection), current medication D007

**Command**:
```bash
python -m src.cli prescribe --patient-id P001 --diagnosis J06.901 --current-meds D007
```

**Output**:
```
Patient: Zhang San (ID: P001)
Diagnosis: Primary Hypertension
Allergy: D003
Current Medication: D007

Candidate Drug Count: 50
Safe Drug Count: 42
Warning Drug Count: 5
Contraindicated Drug Count: 3

【Safe Drugs】
  • D001 Acetaminophen (Tablet, 500mg)
  • D005 Banlangen Granules (Granules, 10g)
  ...

【Warning Drugs】
  ⚠ D010 Ibuprofen
    - Interaction with current medication D007

【Contraindicated Drugs】
  ✗ D003 Aspirin
    - Patient allergy record
```

## Development

```bash
# Run tests
python -m pytest tests/ -v

# Run health check
python scripts/health_check.py

# Run performance benchmark
python scripts/benchmark.py

# View logs
tail -f logs/solver.log
```

## Documentation

For more detailed documentation, see the `docs/` directory:

- [User Guide](docs/user_guide.md) — Complete usage instructions
- [API Reference](docs/api_reference.md) — API endpoint details
- [Troubleshooting](docs/troubleshooting.md) — Common issues and solutions
- [Examples](docs/examples.md) — 10+ practical usage examples

## Related Projects

This project belongs to the prescription safety assistance tool in the medical information field, complementing DRG/DIP intelligent review and prescription review systems.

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
