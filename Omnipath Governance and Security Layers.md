# Omnipath Governance and Security Layers

This document provides a detailed overview of the governance and security layers proposed in **Phase 3** of the Omnipath Recovery and SaaS Enhancement Plan. These layers are critical for transforming Omnipath into a secure, multi-tenant SaaS platform.

---

## 1. Authentication & Authorization

**Objective**: To establish and enforce the identity of users and clients, ensuring that only legitimate entities can access the system. This is the first line of defense for the entire platform.

Authentication confirms *who* a user or system is, while authorization determines *what* they are allowed to do. The proposed strategy employs a multi-faceted approach to handle different use cases securely.

### Implementation Strategy

A three-tiered authentication model is recommended to cover machine-to-machine, user-to-machine, and third-party interactions:

| Method | Use Case | Implementation Details |
|---|---|---|
| **API Keys** | **Machine-to-Machine (M2M) Communication**: For programmatic access by clients, scripts, or other backend services. | 1.  **Generation**: Create a secure mechanism to generate cryptographically strong, random API keys (e.g., 64-character alphanumeric strings).<br>2.  **Storage**: Store a hashed version of the API key in the database (e.g., using SHA-256), never the plaintext key.<br>3.  **Management**: Build an interface for tenants to issue, revoke, and rotate their own API keys.<br>4.  **Transmission**: Require clients to send the API key in a standard HTTP header, such as `Authorization: Bearer <api_key>`. |
| **JSON Web Tokens (JWT)** | **User Authentication**: For human users interacting with the system via the frontend control console or other web interfaces. | 1.  **Token Issuance**: After a user authenticates with credentials (e.g., username/password), the server signs and issues a short-lived JWT.<br>2.  **Payload**: The JWT payload should contain the user ID, role, tenant ID, and an expiration timestamp (`exp`).<br>3.  **Stateless Verification**: Since JWTs are self-contained and cryptographically signed, API endpoints can verify the token's signature without needing a database lookup, making the process highly scalable.<br>4.  **Security**: Use a strong signing algorithm (e.g., RS256) and transport tokens over HTTPS. Implement a refresh token mechanism to manage session lifetimes securely. |
| **OAuth 2.0** | **Third-Party Integrations**: For granting external applications delegated, limited access to a user's Omnipath resources without sharing credentials. | 1.  **Flows**: Implement standard OAuth 2.0 grant flows, such as the Authorization Code flow for web applications.<br>2.  **Scopes**: Define granular permission scopes (e.g., `missions:read`, `agents:write`) that users can consent to.<br>3.  **Provider**: Act as an OAuth 2.0 provider, issuing access tokens to authorized third-party applications. This is crucial for building an ecosystem around Omnipath. |

---

## 2. Role-Based Access Control (RBAC)

**Objective**: To enforce the principle of least privilege by ensuring that authenticated users and clients can only perform actions that are explicitly permitted for their assigned role. This layer works in tandem with authentication to provide fine-grained control over the system.

### Implementation Strategy

A robust RBAC system involves defining roles, mapping permissions to those roles, and enforcing these permissions at the application level.

#### Step 1: Define Roles

Establish a clear hierarchy of roles tailored to a multi-tenant SaaS environment. These roles separate responsibilities between system administrators and tenant users.

| Role | Scope | Description |
|---|---|---|
| `system_admin` | Global | Has full administrative control over the entire platform, including managing tenants, setting global policies, and monitoring system health. This role is for internal Obvex Blackvault operators. |
| `tenant_admin` | Tenant-Specific | Has administrative control within their own tenant space. Can manage users, assign roles, issue API keys, and view billing information for their organization. |
| `tenant_user` | Tenant-Specific | A standard user within a tenant. Can create and manage agents and missions as permitted by their assigned permissions, but cannot manage users or tenant-level settings. |
| `tenant_viewer` | Tenant-Specific | A read-only user. Can view agents and mission logs but cannot create, modify, or delete any resources. |

#### Step 2: Define Permissions

Break down system actions into granular, atomic permissions. This allows for flexible and precise control over what each role can do.

**Permission Naming Convention**: `resource:action`

**Example Permissions**:
- `agent:create`
- `agent:read`
- `agent:update`
- `agent:delete`
- `mission:execute`
- `mission:read`
- `user:create`
- `user:assign_role`
- `billing:read`

#### Step 3: Create a Permissions Matrix

Map the defined permissions to the roles. This matrix serves as the single source of truth for the RBAC policy.

| Permission | `system_admin` | `tenant_admin` | `tenant_user` | `tenant_viewer` |
|---|:---:|:---:|:---:|:---:|
| `agent:create` | ✅ | ✅ | ✅ | ❌ |
| `agent:read` | ✅ | ✅ | ✅ | ✅ |
| `mission:execute` | ✅ | ✅ | ✅ | ❌ |
| `user:create` | ✅ | ✅ | ❌ | ❌ |
| `user:assign_role` | ✅ | ✅ | ❌ | ❌ |
| `billing:read` | ✅ | ✅ | ❌ | ❌ |

#### Step 4: Enforce RBAC in the Application

Integrate the RBAC policy directly into the API layer to ensure no unauthorized action can be performed.

1.  **Token-Based Roles**: The user's role should be included in their JWT upon login. This allows the backend to determine the user's role from the token without extra database queries.
2.  **FastAPI Decorator**: Implement a custom dependency (decorator) in FastAPI that can be applied to any API endpoint. This decorator will:
    a.  Decode the JWT to extract the user's role.
    b.  Check the permissions matrix to see if the user's role is authorized to perform the action associated with the endpoint.
    c.  If authorized, allow the request to proceed. If not, return a `403 Forbidden` error.

**Example Decorator Usage**:
```python
from .security import rbac_enforcer

@router.post("/agents", dependencies=[Depends(rbac_enforcer(required_permission="agent:create"))])
def create_agent(agent_data: AgentModel):
    # This code will only execute if the user has the 'agent:create' permission
    return agent_service.create(agent_data)
```

---

## Other Key Governance Layers

While Authentication and RBAC are foundational, the other layers mentioned in Phase 3 are essential for a complete governance framework:

| Governance Layer | Description |
|---|---|
| **Immutable Audit Trail** | Enhances the `Archivist` agent to create a secure, tamper-proof log of all critical system events (e.g., logins, API calls, resource changes). This is crucial for security forensics, compliance (e.g., SOC 2), and dispute resolution. |
| **Input Validation & Sanitization** | Strengthens the `mission_validator` by using strict data schemas (e.g., Pydantic models) for all incoming API requests. This prevents a wide range of security vulnerabilities, including injection attacks and data corruption. |
| **Resource Management** | Implements rate limiting and resource quotas to protect the platform from denial-of-service attacks and ensure fair usage among tenants. This is vital for maintaining system stability and performance in a shared SaaS environment. |
