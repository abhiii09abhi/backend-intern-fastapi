# 🌐 FastAPI Multi-Tenant Backend

> A production-ready multi-tenant backend system built with FastAPI and MongoDB, featuring complete data isolation, role-based access control, and seamless organization migration.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-00a393?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-6.0+-47A248?style=flat&logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [API Documentation](#-api-documentation)
- [Authentication Flow](#-authentication-flow)
- [Database Schema](#-database-schema)
- [Testing](#-testing)
- [Deployment](#-deployment)
- [Tech Stack](#-tech-stack)
- [Contributing](#-contributing)

## 🎯 Overview

This project implements a complete multi-tenant backend solution where each organization maintains isolated data storage with its own:

- **Admin Account** - Full control over organization resources
- **Tenant Users** - Role-based access (user/editor/admin)
- **Item Collections** - Isolated data storage per organization
- **Migration Support** - Safe organization renaming with data preservation
- **JWT Authentication** - Secure token-based authentication

### Multi-Tenant Architecture Benefits

```
Organization A          Organization B          Organization C
    ├── Admin              ├── Admin              ├── Admin
    ├── Users (10)         ├── Users (50)         ├── Users (5)
    └── Items (1000)       └── Items (5000)       └── Items (250)
         ↓                      ↓                      ↓
    Collection A          Collection B          Collection C
   (Fully Isolated)     (Fully Isolated)     (Fully Isolated)
```

## ✨ Key Features

### 🏢 Organization Management

- **Create Organization** - Automatically generates isolated MongoDB collections
- **Update Organization** - Rename with seamless data migration
- **Delete Organization** - Clean removal of all associated data
- **Secure Admin Storage** - Argon2 password hashing

### 🔐 Authentication & Authorization

- **JWT-based Authentication** - Stateless token management
- **Role-Based Access Control** - Three-tier permission system
- **Admin-Only Routes** - Protected organization management endpoints
- **User-Specific Access** - Tenant users restricted to their organization

### 👥 User Management

Administrators can:
- Add new tenant users
- Assign and update roles (user/editor/admin)
- Remove users from the organization
- Manage user permissions

### 📦 Item CRUD Operations

Each tenant collection supports:
- **Create** - Add new items with validation
- **Read** - Paginated retrieval with filtering
- **Update** - Modify existing items
- **Delete** - Remove items
- **Search** - Full-text search capabilities
- **Sort & Filter** - Advanced querying options

### 🔄 Organization Migration

Safe rename operations featuring:
- New collection creation
- Automatic data migration (`$out` aggregation or batch copy)
- Optional old collection cleanup
- Atomic master record updates
- Zero-downtime transitions

## 🏗️ Architecture

### Project Structure

```
backend_intern_fastapi/
│
├── app/
│   ├── main.py                    # FastAPI app initialization
│   ├── config.py                  # Environment configuration
│   ├── dependencies.py            # JWT middleware & dependencies
│   │
│   ├── services/
│   │   └── auth_service.py        # Authentication logic
│   │
│   ├── db/
│   │   ├── client.py              # MongoDB connection
│   │   └── master_repo.py         # Organization repository
│   │
│   ├── models/
│   │   ├── pydantic_models.py     # Organization DTOs
│   │   └── tenant_models.py       # Tenant item schemas
│   │
│   └── routers/
│       ├── admin_router.py        # Admin authentication
│       ├── org_router.py          # Organization CRUD
│       ├── tenant_router.py       # Tenant item operations
│       └── user_router.py         # User management
│
├── run.py                         # Application entry point
├── requirements.txt               # Python dependencies
└── README.md                      # Documentation
```

### Data Flow Diagram

```
Client Request
     ↓
[JWT Validation]
     ↓
[Role Check]
     ↓
[Route Handler]
     ↓
[Service Layer]
     ↓
[MongoDB Repository]
     ↓
[Organization Collection]
     ↓
Response
```

## 🚀 Installation

### Prerequisites

- Python 3.9 or higher
- MongoDB 6.0 or higher
- pip (Python package manager)

### Step-by-Step Setup

1. **Clone the Repository**

```bash
git clone https://github.com/abhiii09abhi/backend-intern-fastapi.git
cd backend-intern-fastapi
```

2. **Create Virtual Environment**

```bash
python -m venv .venv
```

3. **Activate Virtual Environment**

**Windows:**
```bash
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
source .venv/bin/activate
```

4. **Install Dependencies**

```bash
pip install -r requirements.txt
```

5. **Start the Server**

```bash
python run.py
```

The server will start on `http://127.0.0.1:8000`

### Verify Installation

Access the interactive API documentation:
- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
# MongoDB Configuration
MONGODB_URL=mongodb://localhost:27017
MASTER_DB_NAME=master_db

# JWT Configuration
JWT_SECRET_KEY=your-super-secret-key-change-this
JWT_ALGORITHM=HS256
JWT_EXPIRATION_MINUTES=30

# Server Configuration
HOST=0.0.0.0
PORT=8000
RELOAD=true
```

### MongoDB Setup

Default connection: `mongodb://localhost:27017`

**Database Structure:**
- `master_db` - Stores organization metadata
- `org_<slugified_name>` - Individual organization collections
- `<collection_name>_users` - Optional user collections per organization

## 📚 API Documentation

### Base URL
```
http://127.0.0.1:8000/api/v1
```

### Endpoints Overview

#### Organization Management

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/organizations` | Create new organization | No |
| PUT | `/organizations/{org_name}` | Update organization name | Admin |
| DELETE | `/organizations/{org_name}` | Delete organization | Admin |

#### Authentication

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/auth/admin/login` | Admin login | No |
| POST | `/auth/user/login` | Tenant user login | No |

#### User Management

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/users` | Create tenant user | Admin |
| GET | `/users` | List all users | Admin |
| PUT | `/users/{user_id}` | Update user role | Admin |
| DELETE | `/users/{user_id}` | Remove user | Admin |

#### Tenant Items

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/items` | Create item | User |
| GET | `/items` | Get items (paginated) | User |
| GET | `/items/{item_id}` | Get specific item | User |
| PUT | `/items/{item_id}` | Update item | User |
| DELETE | `/items/{item_id}` | Delete item | User |

### Example Requests

**Create Organization:**
```json
POST /api/v1/organizations
{
  "name": "Acme Corp",
  "admin_email": "admin@acme.com",
  "admin_password": "SecurePass123!"
}
```

**Admin Login:**
```json
POST /api/v1/auth/admin/login
{
  "email": "admin@acme.com",
  "password": "SecurePass123!"
}
```

**Create Item:**
```json
POST /api/v1/items
Authorization: Bearer <jwt_token>
{
  "name": "Product A",
  "description": "High-quality product",
  "price": 99.99
}
```

## 🔐 Authentication Flow

### JWT Token Structure

**Admin Token:**
```json
{
  "admin_id": "507f1f77bcf86cd799439011",
  "org_name": "AcmeCorp",
  "role": "admin",
  "exp": 1640000000
}
```

**Tenant User Token:**
```json
{
  "user_id": "507f1f77bcf86cd799439012",
  "org_name": "AcmeCorp",
  "role": "user",
  "exp": 1640000000
}
```

### Authentication Middleware

Routes are protected using dependency injection:

```python
@router.get("/items")
async def get_items(current_user: dict = Depends(get_current_user)):
    # Automatically validates JWT and extracts user info
    pass

@router.post("/users")
async def create_user(
    current_user: dict = Depends(require_role("admin"))
):
    # Only admins can access
    pass
```

## 🗄️ Database Schema

### Master Database (Organizations)

```javascript
{
  "_id": ObjectId("..."),
  "name": "AcmeCorp",
  "slug": "acmecorp",
  "collection_name": "org_acmecorp",
  "admin_email": "admin@acme.com",
  "admin_password_hash": "$argon2id$...",
  "created_at": ISODate("2024-01-01T00:00:00Z"),
  "updated_at": ISODate("2024-01-01T00:00:00Z")
}
```

### Tenant Collection (Items)

```javascript
{
  "_id": ObjectId("..."),
  "name": "Product A",
  "description": "High-quality product",
  "price": 99.99,
  "created_at": ISODate("2024-01-01T00:00:00Z"),
  "updated_at": ISODate("2024-01-01T00:00:00Z")
}
```

### User Collection (Optional)

```javascript
{
  "_id": ObjectId("..."),
  "email": "user@acme.com",
  "password_hash": "$argon2id$...",
  "role": "user",
  "created_at": ISODate("2024-01-01T00:00:00Z")
}
```

## 🧪 Testing

### Postman Collection

A comprehensive Postman collection is included for testing all endpoints.

**Test Workflow:**
1. Create Organization
2. Admin Login (auto-saves token)
3. Create Tenant User
4. Tenant User Login
5. Create Items
6. Get Items (pagination, filtering)
7. Update Organization (rename & migrate)
8. Delete Organization

**Automated Variables:**
- Tokens automatically stored in environment
- IDs captured from responses
- Multi-tenant isolation validated

### Running Tests

```bash
# Import the Postman collection
# Run the collection with the environment file
# All tests include assertions for validation
```

## 🚀 Deployment

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "run.py"]
```


### Quick Deploy to Render

1. Push code to GitHub
2. Connect repository to Render
3. Add environment variables
4. Deploy automatically

## 🛠️ Tech Stack

| Technology | Purpose | Version |
|------------|---------|---------|
| **FastAPI** | Web framework | 0.104+ |
| **MongoDB** | Database | 6.0+ |
| **Motor** | Async MongoDB driver | 3.3+ |
| **PyJWT** | JWT authentication | 2.8+ |
| **Argon2** | Password hashing | 23.1+ |
| **Pydantic** | Data validation | 2.0+ |
| **Uvicorn** | ASGI server | 0.24+ |

## 📝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

##  Acknowledgments

- FastAPI documentation and community
- MongoDB documentation
- Backend Developer Intern Assignment specifications

## 📧 Contact

**Developer**: Abhi  
**Repository**: [backend-intern-fastapi](https://github.com/abhiii09abhi/backend-intern-fastapi)

---
