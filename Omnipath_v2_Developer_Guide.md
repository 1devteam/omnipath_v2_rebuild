# Omnipath v2.0 Developer & Contributor Guide

**Author:** Manus AI
**Version:** 1.0
**Date:** December 22, 2025

## 1. Introduction

This guide serves as the primary resource for developers and contributors working on the Omnipath v2.0 codebase. It covers the project structure, environment setup, core architectural patterns, and guidelines for contributing new features, fixing bugs, and maintaining the system.

## 2. Project Architecture Overview

Omnipath v2.0 is built on a **clean architecture** and **Domain-Driven Design (DDD)** principles, separating concerns into distinct layers: Presentation (API), Application (Services), and Domain (Models).

### 2.1. Core Layers

| Layer | Directory | Primary Responsibility | Key Technologies |
| :--- | :--- | :--- | :--- |
| **Domain** | `backend/models/domain` | Defines the core business entities (e.g., `User`, `Agent`, `Mission`) and their relationships. | SQLAlchemy ORM, Pydantic |
| **Services** | `backend/services` | Contains the business logic, implementing use cases and orchestrating domain objects. | Python Classes, Dependency Injection |
| **Presentation** | `backend/api/routes` | Handles external communication, defining API endpoints and request/response schemas. | FastAPI, Pydantic Schemas |
| **Configuration** | `backend/config` | Manages application settings, environment variables, and logging configuration. | Pydantic Settings |

### 2.2. Key Architectural Components

The system is centered around three main functional areas:

1.  **Governance (`backend/services/auth`, `rbac`, `audit`):** Handles multi-tenancy, user authentication, role-based access control, and immutable audit logging.
2.  **Agent System (`backend/services/agent`):** Manages the lifecycle of agents, including creation (`AgentFactory`), state management (`BaseAgent`), and specialized logic (`CommanderAgent`, `GuardianAgent`).
3.  **Data Layer (`backend/models/base`):** Provides the database engine, session management, and the declarative base for all models.

## 3. Environment Setup

### 3.1. Prerequisites

The project requires the following to be installed:

*   Python 3.11+
*   Docker and Docker Compose (for production/staging environments)
*   Git

### 3.2. Local Development Setup

1.  **Clone the Repository:**
    ```bash
    git clone https://github.com/1devteam/onmiapath_v2.git
    cd omnipath_v2
    ```
2.  **Create a Virtual Environment:**
    ```bash
    python3.11 -m venv venv
    source venv/bin/activate
    ```
3.  **Install Dependencies:**
    ```bash
    pip install -r backend/requirements.txt
    ```
4.  **Run the Application (Development Mode):**
    The application uses a PostgreSQL database by default. For local development, you can use the provided `docker-compose.yml` to spin up the database and Redis.
    ```bash
    # Start the database and Redis containers
    docker-compose up -d db redis

    # Run the FastAPI application
    uvicorn backend.main:app --reload
    ```
    The API documentation will be available at `http://127.0.0.1:8000/docs`.

## 4. Testing and Quality Assurance

All new features and bug fixes **MUST** be accompanied by a comprehensive test suite. The project uses `pytest` for all testing.

### 4.1. Running Tests

To run the full test suite:

```bash
# Ensure you are in the project root and the virtual environment is active
pytest backend/
```

### 4.2. Test Structure

Tests are organized by the component they validate:

| Test File | Focus | Description |
| :--- | :--- | :--- |
| `test_governance_simulation.py` | Governance Layer | Validates Auth, RBAC, and Audit services. |
| `test_agent_core_simulation.py` | Agent System Core | Validates `BaseAgent` state transitions and `AgentFactory`. |
| `test_e2e_api_simulation.py` | E2E API Flow | Validates the full API lifecycle (Registration, Login, Mission Submission). |

**Note on Testing Database:** All tests use an **in-memory SQLite database** to ensure fast, isolated, and repeatable execution. The database dependency is automatically overridden in the test fixtures.

## 5. Contribution Guidelines

### 5.1. Branching Strategy

We use a **Git Flow**-like strategy:

*   **`main`:** Production-ready code. Only merges from `release` or `hotfix` branches are allowed.
*   **`develop`:** Integration branch for the next release. All feature branches are merged here.
*   **`feat/feature-name`:** New feature development. Branch off `develop`.
*   **`fix/bug-description`:** Bug fixes. Branch off `develop` (or `main` for hotfixes).

### 5.2. Code Style

*   Follow **PEP 8** standards.
*   Use `black` for code formatting and `isort` for import sorting.
*   All functions and classes **MUST** include docstrings explaining their purpose, parameters, and return values.

### 5.3. Submitting Changes

1.  Create a new branch from `develop`: `git checkout -b feat/my-new-feature develop`
2.  Implement your feature or fix, including comprehensive tests.
3.  Ensure all tests pass: `pytest backend/`
4.  Commit your changes with a descriptive message (e.g., `feat: Add new AgentType for data analysis`).
5.  Push your branch and open a **Pull Request** targeting the `develop` branch.

## 6. Next Steps for Rebuild

The core structure is validated. The next major tasks involve implementing the complex business logic within the service layer:

1.  **Implement `AuthService.authenticate_user`:** Complete the logic for token generation and validation.
2.  **Implement Agent Logic:** Fill out the core logic within `BaseAgent`, `CommanderAgent`, and `GuardianAgent` to handle mission execution, reflex substitution, and risk assessment.
3.  **Implement Mission Queue:** Integrate with Redis for asynchronous mission processing.

---
### References

[1] Omnipath v2.0: System Specification Sheet. Internal Document.
[2] Omnipath v2.0: Robust Test Suite Plan. Internal Document.
[3] Omnipath v2.0: Professional Documentation Suite Plan. Internal Document.
[4] Simulation Report. Internal Document.
