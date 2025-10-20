# Pharmacy PMS Lite

A lightweight Pharmacy Management System (PMS) with flexible location encoding for safe dispensing, accurate inventory control, and end-to-end traceability.

## Features

- **Flexible Location Encoding**: Human-readable 3-level hierarchy (Cabinet-Drawer-Box) with deterministic codes
- **Role-Based Access Control**: Admin, Pharmacist, Technician, and Auditor roles with fine-grained permissions
- **Inventory Management**: Put-away, pick, move, cycle count operations with ACID transactions
- **Prescription Management**: Intake, reserve, dispense workflows with audit trails
- **RESTful API**: FastAPI-based with automatic OpenAPI documentation
- **SQLite Database**: File-based, zero-config database with easy migration to PostgreSQL
- **Comprehensive Testing**: Unit tests for encoding logic and API endpoints

## Quick Start

### Prerequisites

- Python 3.11+
- Git

### Installation

1. **Clone and navigate to the project:**
   ```powershell
   cd d:\MinorProject\pharmacy-pms-lite
   ```

2. **Setup the project:**
   ```powershell
   .\scripts\setup.ps1
   ```
   This will:
   - Create the `.env` file from `.env.example`
   - Initialize the SQLite database
   - Seed with sample data (admin user, items, locations)

3. **Start the development server:**
   ```powershell
   .\scripts\run_dev.ps1
   ```

4. **Access the application:**
   - API: http://localhost:8000
   - Interactive API docs: http://localhost:8000/docs
   - Health check: http://localhost:8000/health

### Default Credentials

- **Username**: admin
- **Password**: admin123

*Change these in `.env` before production use!*

## Project Structure

```
pharmacy-pms-lite/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Configuration settings
│   ├── api/                 # API route handlers
│   │   ├── auth.py         # Authentication endpoints
│   │   ├── locations.py    # Location encoding/decoding
│   │   └── inventory.py    # Inventory operations
│   ├── models/             # SQLModel database models
│   │   ├── user.py
│   │   ├── item.py
│   │   ├── location.py
│   │   ├── stock.py
│   │   ├── prescription.py
│   │   └── audit.py
│   ├── schemas/            # Pydantic request/response schemas
│   ├── security/           # Authentication and RBAC
│   ├── encoding/           # Location code encoding/decoding
│   ├── db/                 # Database session and initialization
│   └── web/                # Web templates and static files
├── tests/                  # Test suite
├── scripts/                # PowerShell automation scripts
├── docs/                   # Documentation
└── migrations/             # Database migration scripts
```

## Location Encoding

The system uses a deterministic, human-readable location encoding scheme:

**Format**: `C{cc}-D{dd}-B{bb}`
- `C{cc}`: Cabinet (01-99)
- `D{dd}`: Drawer (01-99)  
- `B{bb}`: Box (01-99)

**Examples**:
- `C01-D03-B05` = Cabinet 1, Drawer 3, Box 5
- `C12-D34-B56` = Cabinet 12, Drawer 34, Box 56

### API Usage

```python
# Encode location
POST /locations/encode
{
  "cabinet": 1,
  "drawer": 3, 
  "box": 5
}
# Returns: {"location_code": "C01-D03-B05"}

# Decode location
POST /locations/decode
{
  "location_code": "C01-D03-B05"
}
# Returns: {"cabinet": 1, "drawer": 3, "box": 5}

# Validate location
POST /locations/validate
{
  "location_code": "C01-D03-B05"
}
# Returns: {"is_valid": true, "error_message": null}
```

## API Endpoints

### Authentication
- `POST /auth/login` - Login and get JWT token
- `GET /auth/me` - Get current user info

### Locations
- `POST /locations/encode` - Encode cabinet/drawer/box to location code
- `POST /locations/decode` - Decode location code to components
- `POST /locations/validate` - Validate location code format

### Inventory
- `GET /inventory/stock` - Query stock levels with filtering
- `GET /inventory/health` - Health check

## Database Schema

### Core Tables
- **users**: User accounts with roles
- **items**: Pharmaceutical items (medicines, supplies)
- **cabinets/drawers/boxes**: Physical storage hierarchy
- **locations**: Encoded location references
- **stock_lots**: Inventory with expiry dates and quantities
- **prescriptions/prescription_lines**: Prescription management
- **dispenses**: Dispensing records
- **audit_log**: Append-only audit trail

### Key Constraints
- Non-negative stock quantities
- Unique location codes
- Referential integrity between storage levels
- ACID transactions for inventory operations

## Development Commands

```powershell
# Setup database and seed data
.\scripts\setup.ps1

# Start development server with hot reload
.\scripts\run_dev.ps1

# Run test suite
.\scripts\test.ps1

# Run specific tests
D:/MinorProject/.venv/Scripts/python.exe -m pytest tests/test_location_code.py -v

# Lint code
D:/MinorProject/.venv/Scripts/python.exe -m ruff check app/
D:/MinorProject/.venv/Scripts/python.exe -m black app/

# Check types
D:/MinorProject/.venv/Scripts/python.exe -m mypy app/
```

## Configuration

Edit `.env` file for configuration:

```env
# Database
DATABASE_URL=sqlite:///./pharmacy_pms.db

# Security  
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# Admin User
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123

# Server
HOST=0.0.0.0
PORT=8000
```

## Role-Based Permissions

| Role | Permissions |
|------|-------------|
| **Admin** | Full access to all operations |
| **Pharmacist** | Inventory ops, prescriptions, dispensing, audit view |
| **Technician** | Inventory operations (put-away, pick, move) |
| **Auditor** | Read-only access to stock and audit logs |

## Upgrading to PostgreSQL

1. Install PostgreSQL driver:
   ```powershell
   D:/MinorProject/.venv/Scripts/pip.exe install psycopg2-binary
   ```

2. Update `DATABASE_URL` in `.env`:
   ```env
   DATABASE_URL=postgresql://username:password@localhost/pharmacy_pms
   ```

3. Run database initialization:
   ```powershell
   .\scripts\setup.ps1
   ```

## Production Deployment

1. **Security**: Change default passwords and JWT secret
2. **Database**: Use PostgreSQL or secure SQLite file permissions
3. **HTTPS**: Use reverse proxy (nginx, Traefik) with SSL certificates
4. **Logging**: Configure structured logging with log aggregation
5. **Backup**: Implement database backup strategy
6. **Monitoring**: Add health checks and monitoring endpoints

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Run the test suite: `.\scripts\test.ps1`
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Support

For questions or issues, please check:
1. API documentation: http://localhost:8000/docs
2. Test examples in `tests/` directory
3. Configuration in `.env.example`