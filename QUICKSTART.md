# Quick Start Guide

Get ARIA v2 running in 5 minutes.

## 1. Prerequisites
```bash
# Verify Docker is installed
docker --version
docker-compose --version

# Start Ollama (local LLM - required for chat feature)
ollama serve
```

In a new terminal, verify Ollama is responding:
```bash
curl http://localhost:11434/api/tags
```

## 2. Start the Stack
```bash
cd docker
docker-compose -f docker-compose.dev.yml up -d
```

Wait ~30 seconds for services to initialize.

## 3. Open the App
```
http://localhost:5173
```

## 4. Login
```
Username: admin
Password: admin123
```

## 5. Try It Out

### Chat with the System
1. Type: "How do I fix RIG pressure issues?"
2. Click "Ask"
3. System returns AI-generated troubleshooting + referenced cases

### Leave Feedback
1. Click thumbs up/down on any case
2. System learns and improves future results

### Access Admin Dashboard
1. Click "Admin" button in top-right
2. View escalation statistics and cases requiring attention

## Stopping the Stack
```bash
docker-compose -f docker-compose.dev.yml stop
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Port 5173 already in use | `docker ps` to find other service, or change port in docker-compose |
| Frontend shows blank page | Hard refresh (Ctrl+F5), check browser console for errors |
| 422 errors on API calls | Check request format in http://localhost:8000/api/docs |
| Backend won't start | Check Ollama is running (`ollama serve` in terminal) |
| "React is not defined" error | Clear browser cache and restart frontend container |

## Key URLs

- **Frontend**: http://localhost:5173
- **API Docs (Swagger)**: http://localhost:8000/api/docs
- **Database (pgAdmin optional)**: Not included in dev stack
- **Redis Commander (optional)**: Not included in dev stack

## Next Steps

- See [DEPLOYMENT.md](DEPLOYMENT.md) for production setup
- See [README.md](README.md) for full feature documentation
- See [API Endpoints](#api-endpoints) below for integration details

## API Endpoints Quick Reference

### Authentication
```bash
POST /api/auth/login          # Login with credentials
GET  /api/auth/me             # Get current user
```

### Chat & Search
```bash
POST /api/query/ask           # Query with LLM synthesis + cases
POST /api/query/search        # Raw search (no LLM)
```

### Feedback
```bash
POST /api/feedback/quick      # Rate a case helpful/not helpful
GET  /api/feedback/stats/{id} # Get feedback statistics for case
```

### Admin (requires admin role)
```bash
GET  /api/escalation/admin/list              # List all escalations
GET  /api/escalation/admin/item/{id}         # Get escalation details
PUT  /api/escalation/admin/item/{id}         # Update escalation
POST /api/escalation/admin/item/{id}/resolve # Resolve & create KB entry
GET  /api/escalation/admin/stats             # Get escalation statistics
```

## Development Workflow

### Frontend Development
```bash
# Frontend hot-reloads automatically as you edit src files
cd frontend
npm run dev
```

### Backend Development
```bash
# Backend auto-reloads via uvicorn watch
# (Configured in docker-compose.dev.yml)
# Edit app/* files and changes auto-apply

# To run without Docker:
cd backend
pip install -r requirements.txt
export DATABASE_URL=postgresql://postgres:sagar@localhost/rig_system_dev
uvicorn app.main:app --reload
```

### Database Migrations
```bash
# Create a new migration after changing models
docker exec rig_backend_dev alembic revision --autogenerate -m "Add new_column to users"

# Apply migrations
docker exec rig_backend_dev alembic upgrade head
```

## Demo Accounts

| Username | Password | Role | Permissions |
|----------|----------|------|-------------|
| admin | admin123 | admin | All features + admin dashboard |
| user | user123 | user | Chat only (if seeded) |

## Common Development Tasks

### Clear All Data (Start Fresh)
```bash
docker-compose -f docker-compose.dev.yml down -v
docker-compose -f docker-compose.dev.yml up -d
```

### View Backend Logs in Real-Time
```bash
docker logs -f rig_backend_dev
```

### Execute Backend Commands
```bash
# Seed a sample user
docker exec rig_backend_dev python scripts/seed_admin.py

# Test database connection
docker exec rig_backend_dev python scripts/test_db.py

# Ingest knowledge base
docker exec rig_backend_dev python scripts/ingest_knowledge_base.py
```

### Access Database Directly
```bash
# Connect to PostgreSQL CLI
docker exec -it rig_postgres_dev psql -U postgres -d rig_system_dev

# List all tables
\dt

# Exit
\q
```

### Run Tests
```bash
# (Test framework can be added as needed)
docker exec rig_backend_dev pytest tests/
```

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                    Frontend (React)                  │
│  Vite | React Router | Axios API Client             │
│  Port 5173                                           │
└────────────────────┬────────────────────────────────┘
                     │ HTTP/JSON
                     │
┌────────────────────▼────────────────────────────────┐
│                 Backend (FastAPI)                    │
│  JWT Auth | Route: /api/query, /api/escalation  │
│  Port 8000                                          │
└─────┬──────────────┬──────────────┬────────────────┘
      │              │              │
      ▼              ▼              ▼
 ┌─────────┐   ┌─────────┐   ┌────────────┐
 │PostgreSQL   │ Redis    │   │ ChromaDB   │
 │Port 5432    │Port 6379 │   │ Vector DB  │
 └─────────┘   └─────────┘   └────────────┘
      
External:
 ┌────────────┐
 │ Ollama LLM │ (llama3:8b)
 │Port 11434  │
 └────────────┘
```

**Data Flow for Query:**
1. User submits question in Chat UI
2. Frontend sends POST to `/api/query/ask` with JWT token
3. Backend:
   - Embeds question using sentence-transformers
   - Retrieves similar cases from ChromaDB (semantic search)
   - Ranks results using multi-signal ranking:
     - 40% similarity score
     - 30% feedback-driven relevance
     - 20% recency
     - 10% popularity
   - Sends top results + question to Ollama LLM
   - Ollama generates expert troubleshooting response
4. Backend returns response + cited cases to frontend
5. Frontend displays answer + cases with similarity scores
6. User can rate case helpful/not helpful → updates ranking signals

## Performance Notes

- **LLM Synthesis**: First query takes 5-10s (Ollama cold start), subsequent queries 2-3s
- **Vector Search**: ChromaDB ensures sub-100ms searches even with 10k+ cases
- **Database**: PostgreSQL handles up to 100k escalations + feedback records efficiently
- **Scaling**: Redis enables multi-worker Celery for async jobs if needed

## Known Limitations

1. **Ollama Dependency**: Requires local Ollama running; no fallback to API-based LLM
2. **Single LLM Model**: Currently hardcoded to llama3:8b; can be made configurable
3. **No User Registration**: Admin must seed users via script
4. **No Email Notifications**: Escalations require manual dashboard checks
5. **Knowledge Base Ingestion**: Manual script; could be automated via API
6. **No Rate Limiting**: Add if deployed publicly
7. **SQLite Limitations**: ChromaDB uses SQLite; upgrade to PostgreSQL for production clusters

## File Organization

- `/frontend` - React application (Vite dev server)
- `/backend` - FastAPI backend + services
- `/docker` - Docker Compose configurations
- `/database` - SQL initialization scripts
- `/scripts` - Utility scripts (seed, ingest, migrate)
- `/docs` - Documentation
- `/data` - Runtime data (ChromaDB, knowledge base)

## Getting Help

1. **Check Logs**: `docker logs rig_backend_dev`
2. **API Documentation**: http://localhost:8000/api/docs (interactive Swagger)
3. **See [DEPLOYMENT.md](DEPLOYMENT.md)** for detailed troubleshooting
4. **See [README.md](README.md)** for full feature documentation

## What's Next?

- [ ] Customize knowledge base with your RIG fault logs
- [ ] Add more users via `backend/scripts/seed_admin.py`
- [ ] Configure email notifications for escalations
- [ ] Set up automated CI/CD pipeline
- [ ] Add monitoring and alerting
- [ ] Scale to production with load balancing
