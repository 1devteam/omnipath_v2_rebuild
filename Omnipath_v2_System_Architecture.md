# Omnipath v2.0 System Architecture Document

**Author:** Manus AI
**Version:** 1.0
**Date:** December 22, 2025

## 1. Introduction

This document details the high-level architecture of the Omnipath v2.0 system, focusing on its structure, components, interfaces, and the technologies used to realize the multi-agent AI platform.

## 2. Architectural Style and Principles

Omnipath v2.0 employs a **Microservice-Oriented Architecture (MOA)** for its core services, with a strong emphasis on **Clean Architecture** principles within each service boundary.

### 2.1. Key Principles

*   **Separation of Concerns:** Logic is strictly divided into Domain, Service, and Presentation layers.
*   **Dependency Rule:** Dependencies flow inward. The Presentation layer depends on the Service layer, which depends on the Domain layer. The Domain layer is independent of all others.
*   **Testability:** All core business logic is isolated in the Service layer, allowing for fast, independent unit and integration testing without external dependencies.
*   **Immutability:** Critical data, such as audit logs, is designed to be immutable to ensure compliance and integrity.

## 3. System Context and Components

The system is composed of three primary services and several supporting infrastructure components.

| Component | Type | Responsibility | Technology |
| :--- | :--- | :--- | :--- |
| **API Gateway** | Service | Handles all external requests, routing, authentication, and rate limiting. | FastAPI |
| **Agent Service** | Service | Manages the lifecycle, state, and execution of all AI agents. | Python, SQLAlchemy |
| **Governance Service** | Service | Provides Auth, RBAC, and Audit functionality. | Python, SQLAlchemy |
| **Database** | Infrastructure | Persistent storage for all system and agent data. | PostgreSQL (Production), SQLite (Testing) |
| **Event Bus** | Infrastructure | Asynchronous communication and mission queuing. | Redis |

## 4. Component Deep Dive

### 4.1. API Gateway (FastAPI)

The API Gateway is the single entry point for all client applications.

*   **Routing:** Endpoints are organized into logical routers (`auth_router`, `agent_router`, `mission_router`).
*   **Authentication:** Uses JWT (JSON Web Tokens) for stateless authentication.
*   **Dependency Injection:** Leverages FastAPI's dependency system to inject database sessions (`get_db`) and service instances.

### 4.2. Governance Service

This service is foundational for security and compliance.

*   **Authentication (`AuthService`):** Handles user registration, password hashing (using `bcrypt` in production), and JWT creation/validation.
*   **RBAC (`RBACService`):** Manages `Tenant`, `User`, and `Role` models, enforcing permissions based on the user's assigned roles.
*   **Audit (`AuditService`):** Implements an immutable, blockchain-like audit log where each entry's integrity is cryptographically linked to the previous one.

### 4.3. Agent Service

The core of the multi-agent system.

*   **Agent Models:** `Agent` entities track state (`AgentState`), type (`AgentType`), configuration, and ownership.
*   **`BaseAgent`:** An abstract class defining the state machine and core methods (`transition_state`, `execute_mission`).
*   **`AgentFactory`:** A service responsible for correctly instantiating the specialized agent classes (`CommanderAgent`, `GuardianAgent`) based on the requested `AgentType` and injecting necessary dependencies.
*   **Specialized Agents:**
    *   **`CommanderAgent`:** Responsible for high-level planning and reflex substitution (adapting to mission failures).
    *   **`GuardianAgent`:** Responsible for risk assessment and enforcement of safety thresholds before mission execution.

## 5. Data Model and Persistence

The system uses an **Object-Relational Mapper (ORM)**, SQLAlchemy, to manage persistence.

### 5.1. Key Relationships

| Model | Relationship | Description |
| :--- | :--- | :--- |
| `Tenant` | One-to-Many | A single tenant can have multiple users and agents. |
| `User` | One-to-Many | A user can have multiple roles and own multiple agents. |
| `Role` | Many-to-Many | Users can have multiple roles, and roles can have multiple permissions. |
| `Agent` | One-to-One | Each agent is owned by a single user. |
| `AuditLog` | Chain | Each log entry is cryptographically linked to the previous one. |

### 5.2. Testing Database Strategy

For testing, the system uses an in-memory SQLite database. This is achieved by overriding the `get_db` dependency in the test suite, ensuring that tests are fast, isolated, and do not rely on external services.

## 6. Deployment and Operations

The system is designed for containerized deployment using **Docker and Docker Compose**.

*   **`docker-compose.yml`:** Defines the services (API, Database, Redis) and their configuration.
*   **Environment Variables:** All configuration is managed via environment variables, as defined in `backend/config/settings.py`, ensuring portability across environments (development, staging, production).

---
### References

[1] Omnipath v2.0: System Specification Sheet. Internal Document.
[2] Omnipath v2.0: Robust Test Suite Plan. Internal Document.
[3] Omnipath v2.0: Professional Documentation Suite Plan. Internal Document.
[4] Simulation Report. Internal Document.
[5] Omnipath v2.0 Developer & Contributor Guide. Internal Document.
