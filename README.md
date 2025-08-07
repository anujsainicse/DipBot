# 🤖 DipBot - Cryptocurrency Trading Bot

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![Node](https://img.shields.io/badge/node-18+-green.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-00CED1.svg)
![React](https://img.shields.io/badge/React-18+-61DAFB.svg)
![TypeScript](https://img.shields.io/badge/TypeScript-5+-3178C6.svg)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791.svg)
![Redis](https://img.shields.io/badge/Redis-7-DC382D.svg)

## 📋 Overview

DipBot is a sophisticated cryptocurrency trading bot designed to identify and capitalize on market dips. Built with a modern microservices architecture, it features real-time market analysis, automated trading strategies, and a comprehensive web dashboard for monitoring and control.

## 🚀 Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/DipBot.git
cd DipBot

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Initial setup (install dependencies, build containers)
make setup

# Start development environment
make dev

# Access the services
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
# Database Admin: http://localhost:8080
```

## 🏗️ Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[React/TypeScript UI]
        UI -->|WebSocket| WS[WebSocket Handler]
        UI -->|REST API| API[API Gateway]
    end
    
    subgraph "Backend Layer"
        API --> AUTH[Auth Service]
        API --> TRADE[Trading Engine]
        WS --> STREAM[Market Stream]
        
        TRADE --> STRATEGY[Strategy Manager]
        STRATEGY --> SIGNAL[Signal Generator]
        SIGNAL --> ANALYZER[Market Analyzer]
    end
    
    subgraph "Data Layer"
        ANALYZER --> REDIS[(Redis Cache)]
        TRADE --> PG[(PostgreSQL)]
        STREAM --> REDIS
        AUTH --> PG
    end
    
    subgraph "External Services"
        ANALYZER --> EXCHANGE[Exchange APIs]
        TRADE --> EXCHANGE
        STREAM --> EXCHANGE
    end
    
    style UI fill:#61DAFB
    style API fill:#00CED1
    style PG fill:#336791
    style REDIS fill:#DC382D
```

## 🛠️ Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL 15
- **Cache**: Redis 7
- **ORM**: SQLAlchemy 2.0
- **Task Queue**: Celery
- **WebSocket**: python-socketio

### Frontend
- **Framework**: React 18 + TypeScript 5
- **Build Tool**: Vite
- **State Management**: Redux Toolkit
- **UI Components**: Material-UI v5
- **Charts**: Recharts
- **WebSocket Client**: socket.io-client

### DevOps
- **Containerization**: Docker & Docker Compose
- **CI/CD**: GitHub Actions
- **Testing**: Pytest (Backend), Jest (Frontend)
- **Code Quality**: Black, Flake8, ESLint, Prettier

## 📁 Project Structure

```
DipBot/
├── backend/
│   ├── app/
│   │   ├── api/           # API endpoints
│   │   ├── core/          # Core configuration
│   │   ├── models/        # Database models
│   │   ├── services/      # Business logic
│   │   ├── strategies/    # Trading strategies
│   │   └── utils/         # Utilities
│   ├── tests/             # Backend tests
│   ├── alembic/           # Database migrations
│   ├── requirements.txt   # Python dependencies
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── pages/         # Page components
│   │   ├── services/      # API services
│   │   ├── store/         # Redux store
│   │   ├── hooks/         # Custom React hooks
│   │   └── utils/         # Utilities
│   ├── public/            # Static assets
│   ├── package.json       # Node dependencies
│   ├── tsconfig.json      # TypeScript config
│   ├── vite.config.ts     # Vite configuration
│   └── Dockerfile
├── .github/
│   └── workflows/
│       └── ci.yml         # CI/CD pipeline
├── docker-compose.yml     # Docker services
├── Makefile              # Development commands
├── .env.example          # Environment variables template
└── README.md             # This file
```

## 💻 Development Workflow

### Local Development

1. **Backend Development**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```

2. **Frontend Development**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

### Using Docker Compose

```bash
# Start all services
make dev

# View logs
make logs

# Run tests
make test

# Stop services
docker-compose down

# Clean up everything
make clean
```

### Database Migrations

```bash
# Create a new migration
cd backend
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## 🧪 Testing

```bash
# Run all tests
make test

# Backend tests only
cd backend && pytest

# Frontend tests only
cd frontend && npm test

# Test coverage
cd backend && pytest --cov=app
cd frontend && npm run test:coverage
```

## 📚 API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

### Key Endpoints

- `POST /api/auth/login` - User authentication
- `GET /api/market/prices` - Get current market prices
- `GET /api/trading/positions` - Get active positions
- `POST /api/trading/orders` - Place new order
- `GET /api/strategies` - List available strategies
- `WS /ws/market` - Real-time market data stream

## 🔧 Configuration

All configuration is managed through environment variables. See `.env.example` for required variables.

### Key Configuration Areas

- **Exchange API Keys**: Required for trading
- **Database Connection**: PostgreSQL credentials
- **Redis Connection**: Cache configuration
- **JWT Secret**: For authentication
- **Trading Parameters**: Risk management settings

## 🚢 Deployment

### Production Deployment

1. Set production environment variables
2. Build production images:
   ```bash
   docker-compose -f docker-compose.prod.yml build
   ```
3. Deploy using your preferred orchestration tool (Kubernetes, Docker Swarm, etc.)

### Security Considerations

- Never commit `.env` files
- Use secrets management in production
- Enable HTTPS/TLS
- Implement rate limiting
- Regular security audits

## 📝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/DipBot/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/DipBot/discussions)
- **Email**: support@dipbot.example.com

## 🙏 Acknowledgments

- Exchange APIs for market data
- Open source community for amazing tools
- Contributors and testers

---

**⚠️ Disclaimer**: Cryptocurrency trading involves substantial risk. This bot is for educational purposes. Always test strategies thoroughly and never invest more than you can afford to lose.