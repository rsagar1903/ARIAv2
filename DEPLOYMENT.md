# RIG Troubleshooting System - Deployment Guide

## Pre-Deployment Checklist

### System Requirements
- [ ] Docker & Docker Compose installed
- [ ] Ollama running locally (`http://localhost:11434`)
- [ ] At least 8GB free disk space
- [ ] Ports available: 5173 (frontend), 8000 (backend), 5432 (postgres), 6379 (redis)

### Environment Configuration
- [ ] `.env` file exists in `/docker` directory
- [ ] `OLLAMA_BASE_URL` points to Ollama instance
- [ ] `SECRET_KEY` updated for production (run command below)
- [ ] `DATABASE_URL` configured correctly

Generate a secure SECRET_KEY:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Development Deployment

### 1. Start Services
```bash
cd /docker
docker-compose -f docker-compose.dev.yml up -d
```

**Expected Output:**
```
Creating network "docker_default" with the default driver
Creating rig_postgres_dev ... done
Creating rig_redis_dev ... done
Creating rig_backend_dev ... done
Creating rig_frontend_dev ... done
```

### 2. Verify All Services Running
```bash
docker-compose -f docker/docker-compose.dev.yml ps
```

**Expected Status:**
```
NAME                 COMMAND                  STATUS              PORTS
rig_postgres_dev     "docker-entrypoint..." Up (healthy)  5432/tcp
rig_redis_dev        "redis-server"           Up                  6379/tcp
rig_backend_dev      "uvicorn app.main..." Up               8000/tcp
rig_frontend_dev     "vite"                   Up               5173/tcp
```

### 3. Access the Application
- Frontend: http://localhost:5173
- API Docs: http://localhost:8000/api/docs
- Login with: `admin` / `admin123`

### 4. Verify Database is Initialized
```bash
docker logs rig_backend_dev | grep -i "alembic\|migrate"
```

Look for:
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl with target metadata...
INFO  [alembic.runtime.migration] Finished; 1 steps were run
```

## Production Deployment

### 1. Build Production Images
```bash
cd /docker
docker-compose -f docker-compose.yml build
```

### 2. Start Production Stack
```bash
docker-compose -f docker-compose.yml up -d
```

### 3. Verify All Services
```bash
docker-compose -f docker-compose.yml ps
```

All containers should show `Up (healthy)` status with health checks passing.

### 4. Run Database Migrations (if first deploy)
```bash
docker exec rig_backend alembic upgrade head
```

### 5. Check Health
```bash
curl http://localhost:8000/api/health
```

Expected response:
```json
{"status": "healthy", "version": "1.0.0"}
```

## Testing & Validation

### Frontend Tests

1. **Login Flow**
   - Navigate to http://localhost:5173
   - Enter: `admin` / `admin123`
   - Verify redirected to chat page
   - Check console (F12) for no errors

2. **Chat Query**
   - Type: "How do I troubleshoot RIG pressure stabilization?"
   - Click "Ask"
   - Verify:
     - Response appears within 10 seconds
     - Retrieved cases show below response
     - Similarity scores display (e.g., 0.87 or "N/A")

3. **Feedback System**
   - Click thumbs up/down on a case
   - Verify status message appears
   - Check Network tab (F12) - POST to `/api/feedback/quick` should return 200

4. **Admin Dashboard**
   - Click "Admin" button in header (only visible for admin users)
   - Verify:
     - Escalations table loads
     - Stats cards show counts
     - Can view escalation details

5. **Navigation & Logout**
   - Test top navigation (links between Chat and Admin)
   - Click "Logout"
   - Verify redirected to login page
   - Verify localStorage token cleared

### API Tests

#### Authentication
```bash
# Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Response should include access_token
```

#### Query Endpoint
```bash
# Assuming you have TOKEN from login response
curl -X POST http://localhost:8000/api/query/ask \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"RIG pressure issue","top_k":3}'
```

#### Feedback Endpoint
```bash
curl -X POST http://localhost:8000/api/feedback/quick \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"case_id":"<case-id>","is_helpful":true}'
```

#### Admin Stats
```bash
curl -X GET http://localhost:8000/api/escalation/admin/stats \
  -H "Authorization: Bearer $TOKEN"

# Expected response:
# {"total": 5, "pending": 2, "in_progress": 1, "resolved": 2, "critical_priority": 1, "high_priority": 2}
```

## Troubleshooting

### All containers immediately exit

**Check logs:**
```bash
docker-compose -f docker-compose.dev.yml logs backend
docker-compose -f docker-compose.dev.yml logs postgres
```

**Common causes:**
- Ollama not running: `ollama serve` in separate terminal
- Port already in use: `lsof -i :5173` (replace with port number)
- Database connection failed: Check DATABASE_URL in .env

### Frontend shows blank page / 404

**Solution:**
1. Hard refresh: Ctrl+F5
2. Check browser console (F12) for errors
3. Verify Vite server running: `docker logs rig_frontend_dev`
4. Check Network tab - look for failed requests to /src/main.jsx

### "React is not defined" in browser console

**Check:**
- Vite config has `@vitejs/plugin-react`: `/frontend/vite.config.js`
- All .jsx files have `import React` at top
- Clear Vite cache: `docker exec rig_frontend_dev rm -rf node_modules/.vite`
- Restart frontend: `docker restart rig_frontend_dev`

### 422 Unprocessable Entity errors

**Debug steps:**
1. Check request body matches API schema in `/api/docs`
2. Look at error detail in response (usually includes missing field)
3. Common mistakes:
   - Missing required fields
   - Wrong data types (e.g., string instead of boolean)
   - Invalid enum values

**Example debugging:**
```bash
curl -X POST http://localhost:8000/api/feedback/quick \
  -H "Content-Type: application/json" \
  -d '{"case_id":"123","is_helpful":"yes"}' 2>&1 | jq .
# Error: is_helpful must be boolean, not string
```

### Backend can't connect to Ollama

**Verify Ollama is running:**
```bash
curl http://localhost:11434/api/tags

# If fails, ensure Ollama is started:
ollama serve

# Test specific model:
curl http://localhost:11434/api/generate -d '{
  "model": "llama3:8b",
  "prompt": "hello",
  "stream": false
}'
```

### Database migrations failed

**Check migration status:**
```bash
docker exec rig_backend_dev alembic current
```

**Fix:**
```bash
# View available migrations
docker exec rig_backend_dev alembic history

# Reset and re-run (CAUTION: loses data)
docker exec rig_backend_dev alembic downgrade base
docker exec rig_backend_dev alembic upgrade head
```

## Performance Optimization

### For Production

1. **Disable Debug Mode**
   - Set `DEBUG=false` in `.env`

2. **Use Production Nginx**
   - `docker-compose.yml` includes optimized Nginx config
   - Gzip compression enabled
   - Cache headers configured

3. **Optimize Database**
   - Add indexes on frequently searched columns
   - Review slow query logs in PostgreSQL

4. **ChromaDB Persistence**
   - Ensure volume mount for `/app/data/chromadb`
   - Monitor disk usage: `du -sh backend/data/chromadb`

### Database Backups

**Production backup:**
```bash
docker exec rig_postgres pg_dump -U postgres rig_system_dev > rig_backup.sql
```

**Restore:**
```bash
docker exec -i rig_postgres psql -U postgres rig_system_dev < rig_backup.sql
```

## Monitoring & Logs

### View Container Logs
```bash
# All services
docker-compose -f docker-compose.dev.yml logs -f

# Specific service
docker logs -f rig_backend_dev

# Last 100 lines
docker logs --tail=100 rig_backend_dev
```

### Performance Monitoring
```bash
# Check resource usage
docker stats

# Check which containers are using most CPU/memory
docker stats --no-stream
```

## Shutdown & Cleanup

### Stop Services (keeps data)
```bash
docker-compose -f docker-compose.dev.yml stop
```

### Stop & Remove Containers (keeps volumes)
```bash
docker-compose -f docker-compose.dev.yml down
```

### Full Cleanup (removes everything including data!)
```bash
docker-compose -f docker-compose.dev.yml down -v
```

## Next Steps

1. **Ingest Knowledge Base**
   - Place RIG fault logs CSV/XLSX in `backend/data/knowledge_base/`
   - Run: `docker exec rig_backend_dev python scripts/ingest_knowledge_base.py`

2. **Add Users**
   - Run: `docker exec rig_backend_dev python scripts/seed_admin.py`

3. **Configure Health Checks**
   - Edit docker-compose files if health check timeouts occur
   - Default: 10 second startup, 5 second check interval

4. **Setup CI/CD**
   - Use provided docker-compose build for automated deployments
   - Recommended: GitHub Actions or similar

5. **Scale Beyond Development**
   - Consider separate database server (external RDS)
   - Use load balancer for multiple backend instances
   - Configure Redis for Celery across multiple workers
