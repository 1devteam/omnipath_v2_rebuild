# Omnipath v2.0

**Production-Ready Multi-Agent AI System with Emotional Intelligence**

Omnipath is a sophisticated, modular multi-agent platform designed for autonomous task execution with built-in emotional intelligence, risk assessment, and comprehensive governance layers.

---

## Features

### Core Capabilities

- **Multi-Agent Architecture**: Modular agent system with Commander, Guardian, and Archivist roles
- **Emotional Intelligence**: Agents track emotional states and apply learned behavioral patterns
- **Risk Assessment**: Built-in risk scoring and validation for all operations
- **Multi-Tenancy**: Complete tenant isolation with resource quotas
- **RBAC**: Role-based access control with granular permissions
- **Audit Trail**: Immutable, cryptographically signed audit logs
- **API Authentication**: Support for JWT tokens and API keys

### Production Features

- **PostgreSQL Database**: Production-grade relational database
- **Redis Integration**: Event bus and caching layer
- **Docker Support**: Containerized deployment
- **Health Checks**: Built-in health monitoring endpoints
- **CORS Support**: Configurable cross-origin resource sharing
- **Rate Limiting**: Protect against abuse and DoS attacks
- **Prometheus Metrics**: Ready for monitoring integration

---

## Architecture

### Directory Structure

```
omnipath-v2/
├── backend/
│   ├── agents/
│   │   ├── base/              # Base agent classes
│   │   ├── implementations/   # Concrete agent implementations
│   │   └── agent_factory.py   # Agent creation factory
│   ├── api/
│   │   └── routes/            # API endpoints
│   ├── config/
│   │   └── settings.py        # Configuration management
│   ├── core/
│   │   ├── agent_system/      # Agent lifecycle management
│   │   ├── event_bus/         # Event-driven communication
│   │   ├── memory/            # Memory management
│   │   └── state_machine/     # State management
│   ├── middleware/
│   │   ├── auth/              # Authentication middleware
│   │   ├── rate_limit/        # Rate limiting
│   │   └── logging/           # Request logging
│   ├── models/
│   │   ├── domain/            # Database models
│   │   └── schemas/           # Pydantic schemas
│   ├── services/
│   │   ├── auth/              # Authentication service
│   │   ├── rbac/              # RBAC service
│   │   ├── audit/             # Audit logging service
│   │   └── validation/        # Input validation
│   └── main.py                # Application entry point
├── docs/                      # Documentation
├── scripts/                   # Utility scripts
├── tests/                     # Test suites
├── docker-compose.yml         # Local development setup
├── Dockerfile                 # Production container
└── requirements.txt           # Python dependencies
```

### Agent System

#### Base Agent

All agents inherit from `BaseAgent` which provides:
- State machine lifecycle (PENDING → VALIDATING → INITIALIZING → RUNNING → COMPLETED/FAILED)
- Validation, initialization, execution, and shutdown hooks
- Error handling and recovery
- Resource management
- Execution tracking

#### Agent Types

1. **Commander Agent**: Decision-making with emotional intelligence
   - Evaluates signals with emotional context
   - Applies reflex substitutions
   - Calculates risk scores
   - Routes tasks

2. **Guardian Agent**: Safety validation
   - Validates risk scores
   - Blocks high-risk operations
   - Enforces safety thresholds

3. **Archivist Agent**: Memory management
   - Logs events and pulses
   - Manages persistent memory
   - Tracks emotional patterns

---

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

### Installation

#### Option 1: Docker (Recommended)

```bash
# Clone the repository
cd omnipath-v2

# Copy environment configuration
cp .env.example .env

# Edit .env with your configuration
nano .env

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend
```

The API will be available at `http://localhost:8000`

#### Option 2: Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up database
createdb omnipath

# Copy environment configuration
cp .env.example .env

# Edit .env with your configuration
nano .env

# Run database migrations (if using Alembic)
alembic upgrade head

# Start the application
uvicorn backend.main:app --reload
```

### First Steps

1. **Register a new tenant and user**:

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "username": "admin",
    "password": "secure_password",
    "full_name": "Admin User",
    "tenant_name": "My Organization"
  }'
```

2. **Login and get access token**:

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "secure_password"
  }'
```

3. **Create an agent**:

```bash
curl -X POST http://localhost:8000/api/v1/agents/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Commander",
    "agent_type": "commander",
    "mission_payload": {},
    "configuration": {
      "reflex_patterns": {}
    }
  }'
```

4. **Execute a mission**:

```bash
curl -X POST http://localhost:8000/api/v1/missions/execute \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "AGENT_ID",
    "command": "evaluate",
    "message": "Test mission",
    "payload": {
      "signal": "test_signal",
      "emotion": "neutral",
      "intensity": 5
    }
  }'
```

---

## Configuration

### Environment Variables

Key configuration options in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://omnipath:omnipath@localhost:5432/omnipath` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `SECRET_KEY` | Application secret key | Auto-generated |
| `JWT_SECRET_KEY` | JWT signing key | Auto-generated |
| `DEBUG` | Debug mode | `False` |
| `ENVIRONMENT` | Environment name | `development` |
| `MAX_AGENTS_PER_TENANT` | Agent limit per tenant | `100` |
| `RATE_LIMIT_PER_MINUTE` | API rate limit | `60` |

---

## Security

### Authentication

Omnipath supports two authentication methods:

1. **JWT Tokens** (for users):
   - Access tokens (30 minutes)
   - Refresh tokens (7 days)
   - Stateless verification

2. **API Keys** (for programmatic access):
   - SHA-256 hashed storage
   - Prefix-based identification
   - Expiration support

### Authorization (RBAC)

Four default roles with granular permissions:

| Role | Scope | Permissions |
|------|-------|-------------|
| `system_admin` | Global | Full system access |
| `tenant_admin` | Tenant | Full tenant management |
| `tenant_user` | Tenant | Agent and mission operations |
| `tenant_viewer` | Tenant | Read-only access |

### Audit Logging

All critical operations are logged with:
- Cryptographic signatures (HMAC-SHA256)
- Immutable storage
- Actor tracking
- State change capture

---

## API Documentation

Interactive API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Key Endpoints

#### Authentication
- `POST /api/v1/auth/register` - Register new user and tenant
- `POST /api/v1/auth/login` - Authenticate and get tokens
- `POST /api/v1/auth/refresh` - Refresh access token

#### Agents
- `POST /api/v1/agents/` - Create agent
- `GET /api/v1/agents/` - List agents
- `GET /api/v1/agents/{id}` - Get agent details
- `DELETE /api/v1/agents/{id}` - Delete agent

#### Missions
- `POST /api/v1/missions/execute` - Execute mission
- `GET /api/v1/missions/` - List missions
- `GET /api/v1/missions/{id}` - Get mission details

---

## Development

### Running Tests

```bash
pytest tests/
```

### Code Quality

```bash
# Format code
black backend/

# Lint code
flake8 backend/

# Type checking
mypy backend/
```

---

## Deployment

### Production Checklist

- [ ] Set strong `SECRET_KEY` and `JWT_SECRET_KEY`
- [ ] Use managed PostgreSQL (AWS RDS, Google Cloud SQL, etc.)
- [ ] Use managed Redis (AWS ElastiCache, Redis Cloud, etc.)
- [ ] Set `DEBUG=False`
- [ ] Set `ENVIRONMENT=production`
- [ ] Configure proper CORS origins
- [ ] Enable rate limiting
- [ ] Set up SSL/TLS certificates
- [ ] Configure monitoring (Prometheus, Grafana)
- [ ] Set up log aggregation (ELK, Datadog, etc.)
- [ ] Implement backup strategy
- [ ] Configure auto-scaling

### Kubernetes Deployment

Kubernetes manifests will be provided in the `k8s/` directory for production deployment.

---

## License

**Proprietary License**

This software is the intellectual property of Obvex Blackvault. All rights reserved.

Unauthorized copying, modification, distribution, or use of this software is strictly prohibited without explicit written permission.

---

## Support

For issues, questions, or licensing inquiries, please contact:
- **Email**: support@omnipath.ai
- **Documentation**: https://docs.omnipath.ai
- **GitHub**: https://github.com/ObvexBlackvault/Omnipath-v2

---

## Changelog

### v2.0.0 (2025)
- Complete architectural rebuild
- Production-grade security layers
- Multi-tenancy support
- RBAC implementation
- Immutable audit trail
- Docker containerization
- API authentication (JWT + API keys)
- Modular agent system
- State machine lifecycle
- PostgreSQL + Redis backend
