@echo off
title PatientConnect — Demo Startup
color 0A

echo.
echo  ╔═══════════════════════════════════════════════════╗
echo  ║     PatientConnect — Patient Engagement System    ║
echo  ║              Demo Startup Script                  ║
echo  ╚═══════════════════════════════════════════════════╝
echo.

if not exist .env (
    echo [SETUP] Creating .env from example...
    copy .env.example .env
    echo.
    echo [!] IMPORTANT: Edit .env and add your Twilio credentials:
    echo     TWILIO_ACCOUNT_SID=ACxxxxxxxxxx
    echo     TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxx
    echo.
    pause
)

echo [1/6] Building and starting all services...
docker compose up -d --build
if %errorlevel% neq 0 (
    echo [ERROR] Docker compose failed. Is Docker Desktop running?
    pause
    exit /b 1
)

echo.
echo [2/6] Waiting 20 seconds for services to initialise...
timeout /t 20 /nobreak > nul

echo.
echo [3/6] Pulling Ollama model (first run may take a few minutes)...
docker exec patient-engagement-ollama-1 ollama pull llama3.2:3b 2>nul
if %errorlevel% neq 0 (
    echo [WARN] Could not pull model. Check Ollama container.
)

echo.
echo [4/6] Training ML no-show prediction model with seed data...
curl -s -X POST http://localhost:8080/api/ml/train/sync -H "Content-Type: application/json" > nul 2>&1
if %errorlevel% equ 0 (
    echo       ML model trained successfully.
) else (
    echo [WARN] ML training endpoint not ready. Will auto-train on first request.
)

echo.
echo [5/6] Starting public tunnel for WhatsApp webhook...
echo       Copy the URL shown and paste into:
echo       1. .env ^> TUNNEL_BASE_URL
echo       2. Twilio Console ^> Sandbox Settings ^> Webhook URL
echo          (append /webhook/whatsapp to the URL)
echo.
start "Cloudflare Tunnel" cmd /k "cloudflared tunnel --url http://localhost:8000 && pause"

echo.
echo [6/6] All services ready!
echo.
echo  ══════════════════════════════════════════════════════
echo   Staff Portal   →  http://localhost:3000
echo   API Docs        →  http://localhost:8080/docs
echo   ML Metrics      →  http://localhost:8080/api/ml/metrics
echo   MinIO Console  →  http://localhost:9001  (minioadmin / minioadmin)
echo   Celery Monitor →  http://localhost:5555
echo  ══════════════════════════════════════════════════════
echo.
echo   Demo patient:  Lakshmi Devi  ^|  +91 7801081329
echo   Sandbox join:  Send "join ^<your-word^>" to +1 415 523 8886
echo  ══════════════════════════════════════════════════════
echo.
pause
