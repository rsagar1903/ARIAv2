# ARIA v2

An air-gapped-ready troubleshooting assistant powered by retrieval and local LLM inference.

## Technician Quick Link

For organization machine deployment and first-time setup, use:
- [Technician Setup Guide](docs/TECHNICIAN_SETUP.md)
- [Handover and Signoff](docs/PHASE_6_HANDOVER_AND_SIGNOFF.md)

## Features

- **Hybrid Retrieval (Approach 3)**: Multi-signal ranking combining similarity, feedback-driven relevance, recency, and popularity
- **LLM-Powered Synthesis**: Generate expert troubleshooting guidance from retrieved cases using Ollama
- **Smart Escalation**: Admin dashboard for case escalation and knowledge base management
- **Feedback Learning**: Quick thumbs-up/down feedback to improve relevance scoring
- **Knowledge Base**: ChromaDB vector database with semantic search
- **Role-Based Access**: Admin and user roles with different capabilities

## Tech Stack

### Frontend
- React 18 with React Router
- Vite (dev server with hot reload)
- Tailwind CSS
- Axios for API calls
- Lucide React icons

### Backend
- FastAPI (Python)
- PostgreSQL (database)
- Redis (caching)
- ChromaDB (vector search)
- Ollama (local LLM)
- SQLAlchemy ORM
- Pydantic schemas

### DevOps
- Docker & Docker Compose
- Development and production configurations

## Quick Setup

### Prerequisites
- Docker & Docker Compose
- Ollama running locally on `http://localhost:11434`
- Port 5173 (frontend), 8000 (backend), 5432 (postgres), 6379 (redis) available

### Start the Dev Stack

```bash
cd docker
docker-compose -f docker-compose.dev.yml up -d
```

This starts:
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/api/docs

### Initial Login

Demo credentials:
- Username: `admin`
- Password: `admin123`

## Project Structure

```
.
├── frontend/
│   ├── src/
│   │   ├── pages/         # Chat, Login, Admin pages
│   │   ├── context/       # Auth state management
│   │   ├── services/      # API client (Axios)
│   │   ├── App.jsx        # Router setup
│   │   └── main.jsx       # Entry point
│   ├── package.json
│   ├── vite.config.js     # Vite + React plugin config
│   └── Dockerfile
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── endpoints/ # Route handlers
│   │   │   └── schemas/   # Request/Response models
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── services/      # Business logic
│   │   ├── core/          # Security, config, dependencies
│   │   ├── db/            # Database session
│   │   └── main.py        # FastAPI app
│   ├── requirements.txt
│   ├── Dockerfile
│   └── alembic/           # Database migrations
├── docker/
│   ├── docker-compose.dev.yml
│   ├── docker-compose.yml
│   └── .env.example
└── database/
    └── init.sql           # Initial schema
```

## Key Endpoints

### Authentication
- `POST /api/auth/login` - Login with credentials
- `GET /api/auth/me` - Get current user
- `POST /api/auth/logout` - Logout

### Query & Search
- `POST /api/query/ask` - Ask a question & get answer with cases
- `POST /api/query/search` - Raw search (no LLM synthesis)
- `GET /api/query/stats` - Search statistics

### Feedback
- `POST /api/feedback/quick` - Quick thumbs up/down on a case
- `GET /api/feedback/stats/{case_id}` - Case feedback stats

### Escalations (Admin)
- `GET /api/escalation/admin/list` - List all escalations
- `GET /api/escalation/admin/item/{id}` - Get escalation details
- `PUT /api/escalation/admin/item/{id}` - Update escalation
- `POST /api/escalation/admin/item/{id}/resolve` - Resolve & create KB entry
- `GET /api/escalation/admin/stats` - Escalation statistics

## Usage

### As a User

1. **Login**: Use demo credentials (admin/admin123)
2. **Chat**: Describe your RIG issue in the chat
3. **Review Results**: System returns:
   - AI-synthesized troubleshooting guidance
   - Retrieved historical cases
   - Similarity scores
4. **Provide Feedback**: Rate results helpful/not helpful to improve rankings

### As an Admin

1. **Access Admin Panel**: Login as admin, click "Admin" in header
2. **View Escalations**: See all pending/in-progress/resolved cases
3. **Manage**: Update status, assign, add solutions
4. **Create KB Entry**: When resolving, add solution back to knowledge base

## Development

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

Vite runs with hot reload on `http://localhost:5173`

### Backend Development

The backend runs in Docker with hot reload via uvicorn:
```bash
docker-compose -f docker/docker-compose.dev.yml up rig_backend_dev
```

Changes to `backend/app` automatically reload.

### Database Migrations

Alembic is configured. To create a migration:
```bash
docker exec rig_backend_dev alembic revision --autogenerate -m "description"
docker exec rig_backend_dev alembic upgrade head
```

## API Documentation

Once backend is running, visit http://localhost:8000/api/docs for interactive Swagger UI.

## Troubleshooting

### 422 Unprocessable Entity
Usually means invalid request payload. Check the error detail in response body.

### React is not defined
Frontend issue - ensure Vite config includes `@vitejs/plugin-react` and all JSX files have `import React` at top.  
Solution: Hard refresh browser (Ctrl+F5), check browser console for exact error location.

### Backend failing to start
- Check Ollama is running: `curl http://localhost:11434/api/tags`
- Verify database migrations: `docker logs rig_backend_dev`
- Check PostgreSQL is healthy: `docker logs rig_postgres_dev`

### Feedback not working  
Ensure case_id is valid string and is_helpful is boolean. Check /api/docs for exact schema.

## Production Deployment

Use `docker-compose.yml` (production config):
```bash
cd docker
docker-compose -f docker-compose.yml up -d
```

This uses:
- Production Nginx for frontend (compiled build)
- Health checks on all services
- Environment variables from `.env`

## Notes

- Knowledge base is seeded with sample RIG cases from `backend/data/knowledge_base/`
- ChromaDB persists to `backend/data/chromadb/`
- All user data is encrypted and stored in PostgreSQL
- Admin operations are audit-logged

## Support

For issues:
1. Check browser console (F12) for frontend errors
2. Check `docker logs <container_name>` for backend errors
3. Verify all services running: `docker ps`
4. Review API docs at `/api/docs`
