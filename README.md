# Conversational Filter System

AI-powered conversational data filtering for any dataset.

## ✅ Setup Complete!

Your API key is already configured. Just start the servers:

```bash
./start-all.sh
```

Or manually in two terminals:
```bash
# Terminal 1
cd backend && ./run_dev.sh

# Terminal 2
cd frontend && ./start.sh
```

Then open **http://localhost:3000**

**See QUICKSTART.md for detailed instructions.**

## Quick Start (Testing)

### 1. Set up backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Set up API key
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 2. Run tests (uses small dataset)

```bash
# Quick test (10 applications, instant scoring)
python test_api.py

# Start dev server (auto-reload)
./run_dev.sh
```

### 3. Test API manually

```bash
# Initialize with test dataset
curl -X POST http://localhost:8000/api/initialize \
  -H "Content-Type: application/json" \
  -d '{
    "config_path": "../configs/test.json",
    "dataset_path": "../data/test-sample.csv"
  }'

# Returns conversation_id and first_question
```

## Using Full Dataset

To use the full 2,041 applications:

```bash
curl -X POST http://localhost:8000/api/initialize \
  -H "Content-Type: application/json" \
  -d '{
    "config_path": "../configs/ambassador.json",
    "dataset_path": "../data/ambassador-applications.csv"
  }'
```

**Note:** First run will score all applications (~2 min, $5-8).
Subsequent runs use cache (instant, free).

## Development

**Test dataset:** 50 applications (`data/test-sample.csv`)
**Full dataset:** 2,041 applications (`data/ambassador-applications.csv`)

**Scoring is cached** - only pays API cost once per dataset+config combination.

## Frontend

### Quick Start

```bash
cd frontend
./start.sh
```

Or manually:

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at **http://localhost:3000** (backend must be at http://localhost:8000)

### Features

- **Conversational Chat Interface** - AI guides you through filtering
- **Real-time Data Funnel** - Visual representation of data reduction
- **Statistics Dashboard** - Score distributions and sample applications
- **Transparent Reasoning** - See why each question is asked
- **Modern Design** - Sophisticated dark theme with amber/blue accents
