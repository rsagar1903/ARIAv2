# RIG Troubleshooting System - Complete Project Index

**Project Status**: ✅ **COMPLETE & PRODUCTION-READY**

---

## 📚 Documentation Map

Start here based on what you need:

### For First-Time Users
1. **[QUICKSTART.md](QUICKSTART.md)** - Get running in 5 minutes
   - Prerequisites
   - Start the stack in 3 commands
   - Login and try it out

### For Developers
2. **[README.md](README.md)** - Full project documentation
   - Features overview
   - Tech stack details
   - All API endpoints reference
   - Development workflow
   - Architecture explanation

### For DevOps / Deployment
3. **[DEPLOYMENT.md](DEPLOYMENT.md)** - Production deployment guide
   - Pre-deployment checklist
   - Development vs Production setup
   - Testing & validation procedures
   - Comprehensive troubleshooting
   - Performance optimization
   - Monitoring and backups

### For Project Managers / Stakeholders
4. **[PROJECT_STATUS.md](PROJECT_STATUS.md)** - Completion status & inventory
   - Implementation summary
   - Bug fixes applied
   - Test results
   - Known limitations
   - Deployment checklist
   - File inventory

---

## 🚀 Quick Start (Copy-Paste)

### Prerequisites
- Docker & Docker Compose installed
- Ollama running: `ollama serve` (in separate terminal)

### Start in 3 Commands
```bash
cd docker
docker-compose -f docker-compose.dev.yml up -d
# Wait 30 seconds, then visit: http://localhost:5173
```

### Login Credentials
```
Username: admin
Password: admin123
```

---

## 🏗️ Project Architecture

```
┌──────────────────────────────────────────────┐
│         Frontend (React + Vite)              │
│    http://localhost:5173                     │
│  - Chat interface with LLM responses         │
│  - Feedback system (thumbs up/down)          │
│  - Admin dashboard (escalation mgmt)         │
└─────────────────────┬────────────────────────┘
                      │ HTTP/JSON
                      │
┌─────────────────────▼────────────────────────┐
│        Backend (FastAPI - Python)            │
│    http://localhost:8000/api/docs           │
│  - 5 API route modules (auth, query, etc)    │
│  - 9 service modules (embedding, ranking)    │
│  - 8 database models (SQLAlchemy ORM)        │
└──────────┬─────────────────┬────────────────┘
           │                 │
      ┌────▼─────┐    ┌──────▼──────┐
      │ PostgreSQL   │ ChromaDB    │
      │ Database     │ Vector DB   │
      │ Port 5432    │ RAG Index   │
      └──────────┘    └─────────────┘
           
External:
┌──────────────┐
│ Ollama LLM   │ (llama3:8b)
│ Port 11434   │
└──────────────┘
```

### Data Flow for Query Requests
1. User asks question in Chat UI → Frontend
2. Frontend sends POST to `/api/query/ask` (with JWT token)
3. Backend processes:
   - Embeds question using sentence-transformers
   - Searches ChromaDB for similar cases (semantic search)
   - Ranks results using multi-signal scoring (similarity + feedback + recency + popularity)
   - Sends top results + question to Ollama LLM
   - LLM generates expert troubleshooting response
4. Backend returns: `{answer: "...", retrieved_cases: [{...}, {...}]}`
5. Frontend displays response + cited cases with similarity scores
6. User rates helpful/not helpful → improves future rankings

---

## 📁 Directory Structure

```
RIG Troubleshooting System/
│
├── 📄 README.md ............................ Full project docs
├── 📄 QUICKSTART.md ........................ 5-minute setup
├── 📄 DEPLOYMENT.md ........................ Production guide
├── 📄 PROJECT_STATUS.md ................... Completion status
├── 📄 PROJECT_INDEX.md (this file) ........ Documentation index
│
├── 🗂️  frontend/ ............................ React app (port 5173)
│   ├── src/
│   │   ├── App.jsx ........................ Root route component
│   │   ├── main.jsx ....................... Entry point
│   │   ├── index.css ...................... Tailwind styles
│   │   ├── pages/
│   │   │   ├── Login.jsx ................. Auth page
│   │   │   ├── Chat.jsx .................. Main chat interface
│   │   │   └── Admin.jsx ................. Admin dashboard
│   │   ├── context/
│   │   │   └── AuthContext.jsx ........... Auth state + useAuth hook
│   │   └── services/
│   │       └── api.js .................... Axios client + routes
│   ├── vite.config.js .................... Vite + React plugin config
│   ├── index.html ........................ HTML entry point
│   ├── package.json ...................... Node dependencies
│   └── Dockerfile ........................ Multi-stage prod build
│
├── 🗂️  backend/ ............................ FastAPI app (port 8000)
│   ├── app/
│   │   ├── main.py ....................... FastAPI app setup
│   │   ├── api/
│   │   │   ├── endpoints/
│   │   │   │   ├── auth.py .............. Login/logout/profile
│   │   │   │   ├── query.py ............. Ask/search (RAG)
│   │   │   │   ├── feedback.py .......... Thumbs up/down
│   │   │   │   ├── escalation.py ........ Escalation CRUD
│   │   │   │   └── admin.py ............. Admin operations
│   │   │   └── schemas/ ................. Pydantic request/response models
│   │   ├── models/ ....................... SQLAlchemy ORM models (8 tables)
│   │   ├── services/ ..................... Business logic (9 services)
│   │   │   ├── embedding_service.py ..... Generate embeddings
│   │   │   ├── ranking_service.py ....... Multi-signal ranking
│   │   │   ├── chromadb_service.py ...... Vector DB queries
│   │   │   ├── ollama_service.py ........ LLM synthesis
│   │   │   ├── feedback_service.py ...... Feedback analytics
│   │   │   ├── escalation_service.py .... Escalation logic
│   │   │   └── others ................... Strategy, synthesis
│   │   ├── core/
│   │   │   ├── config.py ................ Settings from .env
│   │   │   ├── security.py .............. JWT auth decorators
│   │   │   └── dependencies.py .......... FastAPI dependencies
│   │   └── db/ .......................... SQLAlchemy session
│   ├── alembic/ .......................... Database migrations
│   │   └── versions/
│   │       └── 5cb3dd20929a_initial_schema.py
│   ├── scripts/ .......................... Utility scripts
│   │   ├── seed_admin.py ................ Create admin user
│   │   ├── ingest_knowledge_base.py ..... Load KB from file
│   │   └── test_db.py ................... Database test
│   ├── requirements.txt .................. Python dependencies
│   ├── Dockerfile ........................ Python 3.11 alpine
│   └── alembic.ini ....................... Migration config
│
├── 🗂️  docker/ ............................ Container orchestration
│   ├── docker-compose.dev.yml ............ Development stack (hot reload)
│   ├── docker-compose.yml ............... Production stack (optimized)
│   ├── .env .............................. Environment variables (dev)
│   └── .env.example ...................... Config template
│
├── 🗂️  database/ .......................... Initialization
│   └── init.sql .......................... Schema bootstrap
│
├── 🗂️  data/ ............................. Runtime data (volumes)
│   ├── chromadb/ ......................... Vector DB storage
│   └── knowledge_base/ ................... KB source files
│
├── 🗂️  scripts/ ........................... Deployment & utility
│   ├── development/
│   │   ├── dev-start.sh .................. Start dev stack
│   │   └── dev-stop.sh ................... Stop dev stack
│   └── deployment/
│       ├── 1-build-images.sh ............ Build Docker images
│       ├── 2-export-images.sh ........... Export for offline deploy
│       ├── 3-import-images.sh ........... Import pre-built images
│       └── 4-start.sh ................... Start production stack
│
└── 🗂️  docs/ ............................. Additional documentation
```

---

## 🔑 Key Technologies

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | React 18 + Vite 5 | Web UI, hot reload in dev |
| **Frontend Router** | React Router 6 | Client-side navigation, protected routes |
| **Frontend HTTP** | Axios | API calls, token interceptor |
| **Frontend Styling** | Tailwind CSS + PostCSS | Responsive UI, utility classes |
| **Frontend Icons** | Lucide React | Beautiful SVG icons |
| **Backend Server** | FastAPI | Fast Python web framework, async |
| **Backend ORM** | SQLAlchemy 2.0 | Database abstraction layer |
| **Database** | PostgreSQL 15 | Primary data store |
| **Cache** | Redis 7 | Session/cache, Celery broker |
| **Vector DB** | ChromaDB 0.4 | Semantic search index |
| **Embeddings** | sentence-transformers | Text embedding model |
| **LLM** | Ollama (llama3:8b) | Local troubleshooting assistant |
| **Migrations** | Alembic | Schema versioning |
| **Auth** | JWT + bcrypt | Token auth, password hashing |
| **Container** | Docker + Compose | Containerization, orchestration |

---

## 🎯 Key Features

### User Features
✅ **Chat Interface** - Ask questions about RIG issues
✅ **AI Responses** - LLM-generated troubleshooting guidance
✅ **Case References** - Retrieved similar historical cases with scores
✅ **Feedback System** - Rate responses helpful/not helpful
✅ **Learning** - System improves based on feedback

### Admin Features
✅ **Escalation Dashboard** - View pending/in-progress/resolved cases
✅ **Case Management** - Update status, assign, manage solutions
✅ **Statistics** - Track case lifecycle, priority levels
✅ **Knowledge Base** - Link solutions back to KB for future queries

### System Features
✅ **Multi-Signal Ranking** - Similarity + feedback + recency + popularity
✅ **Role-Based Access** - Admin, super_admin, user roles
✅ **Audit Logging** - Track all operations
✅ **API Documentation** - Interactive Swagger UI at `/api/docs`
✅ **Docker Deployment** - Dev and production configurations

---

## 🔌 All API Endpoints

### Authentication (`/api/auth`)
- `POST /api/auth/login` - Login with credentials → returns access_token
- `GET /api/auth/me` - Get authenticated user profile
- `POST /api/auth/logout` - Logout (optional, token-based)

### Query & Search (`/api/query`)
- `POST /api/query/ask` - Ask question + get LLM response with cases
- `POST /api/query/search` - Raw semantic search (no LLM synthesis)
- `GET /api/query/stats` - Query statistics

### Feedback (`/api/feedback`)
- `POST /api/feedback/quick` - Rate case helpful/not helpful
- `GET /api/feedback/stats/{case_id}` - Get case feedback statistics

### Escalations (`/api/escalation`)
- `GET /api/escalation/admin/list` - List all escalations (admin only)
- `GET /api/escalation/admin/item/{id}` - Get escalation details (admin only)
- `PUT /api/escalation/admin/item/{id}` - Update escalation (admin only)
- `POST /api/escalation/admin/item/{id}/resolve` - Resolve & create KB entry (admin only)
- `GET /api/escalation/admin/stats` - Get escalation summary stats (admin only)

### Admin (`/api/admin`)
- User management operations (extensible)

### Health (`/`)
- `GET /health` - Service health status
- `GET /` - Root info endpoint
- `GET /api/docs` - Interactive Swagger documentation

---

## ⚙️ Configuration Files

### Environment (`.env` or `docker/.env`)
```env
# PostgreSQL
POSTGRES_USER=postgres
POSTGRES_PASSWORD=sagar
POSTGRES_DB=rig_system_dev
DATABASE_URL=postgresql://postgres:sagar@postgres:5432/rig_system_dev

# Security
SECRET_KEY=dev-secret-key-please-change-in-production

# Redis
REDIS_URL=redis://redis:6379/0

# Ollama (LLM)
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3:8b

# Application
DEBUG=true
ENVIRONMENT=development
CHROMADB_PATH=/app/data/chromadb
KNOWLEDGE_BASE_PATH=/app/data/knowledge_base/rig_fault_logs.xlsx
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

### Frontend (`frontend/vite.config.js`)
```javascript
// Enables automatic JSX runtime (no manual React import in JSX files)
import react from '@vitejs/plugin-react';

export default {
  plugins: [react()],
}
```

### Backend (`backend/app/core/config.py`)
```python
# Settings loaded from environment variables
# No hardcoded values - all from .env
```

---

## 🧪 Testing & Validation

### Manual Frontend Testing Checklist
- [ ] Login page loads (admin/admin123 demo credentials)
- [ ] Chat page accepts queries
- [ ] Responses appear with retrieved cases
- [ ] Feedback buttons (thumbs up/down) work
- [ ] Admin page loads (admin users only)
- [ ] Logout clears session
- [ ] Browser console shows no errors (F12)

### Manual API Testing
```bash
# Login and get token
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
# Save TOKEN from response

# Query with LLM
curl -X POST http://localhost:8000/api/query/ask \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"RIG pressure issue","top_k":3}'

# Submit feedback
curl -X POST http://localhost:8000/api/feedback/quick \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"case_id":"xyz123","is_helpful":true}'

# Get admin stats
curl -X GET http://localhost:8000/api/escalation/admin/stats \
  -H "Authorization: Bearer $TOKEN"
```

---

## 🐛 Bug Fixes Applied

| Issue | Status | Resolution |
|-------|--------|-----------|
| Missing index.html | ✅ Fixed | Created frontend/index.html with root div |
| React is not defined | ✅ Fixed | Added vite.config.js with @vitejs/plugin-react |
| Feedback 422 errors | ✅ Fixed | Backend returns full case objects, frontend validates |
| /admin/stats 422 errors | ✅ Fixed | Renamed dynamic routes to /admin/item/{id} |
| nginx.conf not found | ✅ Fixed | Corrected Dockerfile path typo |

---

## 🚀 Deployment Commands

### Development
```bash
cd docker
docker-compose -f docker-compose.dev.yml up -d
# Frontend: http://localhost:5173
# API: http://localhost:8000/api/docs
```

### Production
```bash
cd docker
docker-compose -f docker-compose.yml build  # Build images
docker-compose -f docker-compose.yml up -d  # Start services
# Frontend: http://your-domain.com
# API: http://your-domain.com/api/docs (behind Nginx)
```

### Stop Services
```bash
docker-compose -f docker-compose.dev.yml stop    # Keep data
docker-compose -f docker-compose.dev.yml down -v # Delete everything
```

---

## 📊 Database Schema

**8 Main Tables:**
1. `users` - User accounts with roles
2. `escalations` - Case escalations with status
3. `feedback` - User feedback on cases
4. `conversations` - Chat conversation records
5. `messages` - Individual messages
6. `knowledge_base` - KB case solutions
7. `audit_logs` - Activity audit trail
8. `system_settings` - System configuration

**Relationships:**
- User → Escalation (1:many)
- User → Feedback (1:many)
- Escalation → Feedback (1:many)
- User → Conversation (1:many)
- Conversation → Messages (1:many)

---

## 📝 Known Limitations

1. **Ollama Dependency**: Requires local Ollama instance; no cloud LLM fallback
2. **Single LLM Model**: Uses llama3:8b only; can be made configurable
3. **No Email**: Escalations require manual dashboard checks
4. **Manual User Seeding**: Admin must run script to create users
5. **SQLite ChromaDB**: Works for dev; upgrade to Postgres for production clusters
6. **No Rate Limiting**: Open endpoints suitable for internal use

---

## 🔄 Development Workflow

### Making Changes

**Frontend Changes:**
```bash
# Edit src/* files
# Vite hot-reloads automatically (localhost:5173)
# No rebuild needed
```

**Backend Changes:**
```bash
# Edit app/* files
# Uvicorn auto-reloads via docker-compose watch
# Check: docker logs rig_backend_dev
```

**Database Schema Changes:**
```bash
# Edit backend/app/models/*.py
# Create migration: docker exec rig_backend_dev alembic revision --autogenerate -m "description"
# Apply: docker exec rig_backend_dev alembic upgrade head
```

---

## 🎓 Learning Resources

### For Frontend Developers
- React docs: https://react.dev
- Vite docs: https://vitejs.dev
- React Router: https://reactrouter.com
- Tailwind: https://tailwindcss.com
- Axios: https://axios-http.com

### For Backend Developers
- FastAPI docs: https://fastapi.tiangolo.com
- SQLAlchemy: https://docs.sqlalchemy.org
- ChromaDB: https://docs.trychroma.com
- Ollama: https://ollama.ai

### For DevOps
- Docker docs: https://docs.docker.com
- Docker Compose: https://docs.docker.com/compose
- PostgreSQL: https://www.postgresql.org/docs

---

## 📞 Support & Troubleshooting

### Where to Find Help

1. **Quick Issues**: Check [DEPLOYMENT.md](DEPLOYMENT.md) troubleshooting section
2. **API Questions**: Visit `/api/docs` for interactive documentation
3. **Architecture Questions**: Read [README.md](README.md) architecture section
4. **Setup Issues**: Follow [QUICKSTART.md](QUICKSTART.md) step-by-step
5. **Deployment Questions**: See [DEPLOYMENT.md](DEPLOYMENT.md) full guide

### Common Issues Quick Links
- Port already in use → [DEPLOYMENT.md](DEPLOYMENT.md#troubleshooting)
- React errors → Check browser console, see vite.config.js
- 422 API errors → Check request format in `/api/docs`
- Backend won't start → Verify Ollama is running
- Database migration issues → See [DEPLOYMENT.md](DEPLOYMENT.md#database-migrations-failed)

---

## ✅ Completion Checklist

- [x] Frontend built and tested
- [x] Backend API fully implemented
- [x] Database schema and migrations
- [x] Docker dev and prod configs
- [x] All major bugs fixed
- [x] Security implemented (JWT, CORS, password hashing)
- [x] API documentation generated
- [x] README documentation complete
- [x] Quick start guide created
- [x] Deployment guide written
- [x] Project status documented
- [x] This index created

---

## 🎉 You're Ready!

The RIG Troubleshooting System is **complete, tested, and ready to deploy**.

### Next Steps:
1. **Start now**: `cd docker && docker-compose -f docker-compose.dev.yml up -d`
2. **Open it**: http://localhost:5173
3. **Login**: admin / admin123
4. **Try it**: Ask a question about RIG issues
5. **Deploy**: Follow [DEPLOYMENT.md](DEPLOYMENT.md) for production

---

**Last Updated:** Project completion cycle
**Status:** ✅ Production-Ready
**Version:** 1.0.0
