# Spectra - Lumina Backend

> **"Spectrum of financial analysis"** 📊

Backend de análisis financiero y gestión de datos para la plataforma Lumina. Proporciona APIs REST para el tracking de inversiones personales y análisis de cartera.

## 🚀 Quick Start

### Prerequisites
- Python 3.13+
- Virtual environment activated

### Setup

```bash
# Install dependencies
make install

# Start development server
make dev
```

The API will be available at:
- **Main API**: http://localhost:8000
- **Health Check**: http://localhost:8000/health
- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📁 Project Structure

```
spectra/
├── app/                 # Application code
│   ├── api/            # API routes
│   ├── core/           # Core configuration
│   ├── models/         # Database models
│   ├── services/       # Business logic
│   └── utils/          # Utilities
├── tests/              # Test files
├── data/               # Local data (SQLite, etc.)
└── docs/               # Documentation
```

## 🛠 Development Commands

```bash
# Install dependencies
make install

# Run development server with hot reload
make dev

# Run tests
make test

# Code formatting
make format

# Linting
make lint

# Clean cache files
make clean
```

## 🔧 Configuration

Copy `env.example` to `.env` and configure:

```bash
cp env.example .env
# Edit .env with your settings
```

### Environment Variables

- `ENVIRONMENT`: development/production
- `DATABASE_URL`: PostgreSQL connection (optional, defaults to SQLite)
- `ALPHAVANTAGE_API_KEY`: AlphaVantage API key
- `FINNHUB_API_KEY`: Finnhub API key

## 📊 API Endpoints (Planned)

### Core
- `GET /` - Root information
- `GET /health` - Health check
- `GET /api/v1/status` - API status

### Assets (TODO)
- `GET /api/v1/assets` - List assets
- `POST /api/v1/assets` - Create asset
- `GET /api/v1/assets/{id}` - Get asset details

### Transactions (TODO)
- `GET /api/v1/transactions` - List transactions
- `POST /api/v1/transactions` - Create transaction

### Portfolio (TODO)
- `GET /api/v1/portfolio/summary` - Portfolio overview
- `GET /api/v1/portfolio/allocation` - Asset allocation

## 🧪 Testing

```bash
# Run all tests
make test

# Run specific test file
pytest tests/test_main.py -v
```

## 📈 Roadmap

- [x] **Sprint 0**: Basic FastAPI setup with health endpoint
- [ ] **Sprint 1**: Assets and transactions CRUD
- [ ] **Sprint 2**: Price synchronization
- [ ] **Sprint 3**: Technical indicators
- [ ] **Sprint 4**: News and alerts

## 🤝 Development

This is part of the Lumina project:
- **Frontend**: Aurora (Next.js + shadcn/ui)
- **Backend**: Spectra (FastAPI + PostgreSQL)

## 📄 License

Private project - Lumina 2024
