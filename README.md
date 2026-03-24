# AegisIA Trading Platform

Plataforma de trading con IA orientada a **análisis institucional**, bots automatizados, arbitraje, copy-trading, billing/referrals y panel admin.

---

## 1) Qué incluye el proyecto

### Backend (FastAPI + MongoDB)
- Autenticación email/password + OAuth session.
- Conexión de exchanges vía CCXT (keys por usuario).
- Trading manual (spot/futures), bots, run-cycle, PnL y stats.
- AegisIA:
  - chat,
  - market analysis / prediction,
  - institutional signal bundle,
  - WorldMonitor status.
- Pipeline de conocimiento y entrenamiento:
  - ingest/validate/sync,
  - backtests,
  - quant training,
  - retraining policy.
- Arbitrage engine (depth + fees/slippage).
- Profit sharing, referrals y copy trading.
- Endpoints admin para observabilidad/operación.

### Frontend (React)
- Dashboard de usuario.
- Trading manual con chart.
- Gestión de bots.
- Settings (exchanges, billing profile).
- Panel admin (stats, pipeline, training config, billing config, users).
- Widget/ventana de AegisIA.

---

## 2) Requisitos de instalación

### Sistema
- Python 3.10+
- Node 18+
- npm
- MongoDB (local o remoto)

### Dependencias runtime críticas (backend)
Estas son obligatorias para validación real sin stubs:
- `motor`
- `ccxt`
- `cryptography`
- `numpy`

El backend expone chequeo en:
- `GET /api/health/runtime-dependencies`

---

## 3) Configuración de entorno

Crea `backend/.env` (ejemplo):

```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=aegisia
CORS_ORIGINS=http://localhost:3000
FRONTEND_URL=http://localhost:3000
```

> Si usas Mongo Atlas, coloca tu connection string en `MONGO_URL`.

---

## 4) Instalación y arranque

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm start
```

---

## 5) Acceso admin solicitado

Se dejó fijo para acceso administrativo principal:
- **Email:** `dannyriveralloret@gmail.com`
- **Password:** `admin@aegisia`

Comportamiento implementado:
- Esa cuenta se asegura/actualiza en startup del backend.
- El email admin queda reservado para evitar registros de usuario normal con ese correo.
- Para ese email, el login exige esa contraseña.

---

## 6) Cómo funciona AegisIA (alto nivel)

### Flujo
1. Carga conocimiento local (`indicators/strategies/regimes/source_repositories`).
2. Sincroniza repos externos (incluyendo WorldMonitor si está configurado y sincronizado).
3. Construye snapshot de mercado (ticker + OHLCV + indicadores).
4. Calcula predicción (`buy/sell/hold`) con score direccional.
5. Genera señal institucional por confluencias:
   - macro bias,
   - estructura,
   - liquidez,
   - sesión,
   - confianza del predictor.
6. Expone endpoints para consumo por frontend/admin.

---

## 7) Endpoints clave

### Auth
- `POST /api/auth/register`
- `POST /api/auth/login`

### AegisIA
- `POST /api/aegisia/chat`
- `GET /api/aegisia/history`
- `GET /api/aegisia/market-analysis`
- `GET /api/aegisia/predict`
- `GET /api/aegisia/institutional-signal`
- `GET /api/aegisia/world-monitor-status`
- `POST /api/aegisia/execute-trade`

### Bots
- `GET /api/bots`
- `POST /api/bots`
- `POST /api/bots/{bot_id}/start`
- `POST /api/bots/{bot_id}/run-cycle`
- `POST /api/bots/{bot_id}/stop`

### Admin
- `GET /api/admin/stats`
- `GET /api/admin/aegisia/pipeline/status`
- `POST /api/admin/aegisia/pipeline/ingest`
- `POST /api/admin/aegisia/pipeline/validate`
- `POST /api/admin/aegisia/pipeline/sync-repositories`
- `POST /api/admin/aegisia/pipeline/backtest-running-bots`
- `POST /api/admin/aegisia/pipeline/quant-train-running-bots`
- `POST /api/admin/aegisia/pipeline/retraining-policy`
- `GET /api/admin/aegisia/institutional-report`

---

## 8) MongoDB: ¿está listo para correr?

Sí. El backend usa MongoDB como datastore principal para:
- usuarios/sesiones,
- exchange keys,
- trades/bots/runtime events,
- pipeline jobs/knowledge cache,
- billing/referrals/profit_shares,
- copy trading links,
- learning/training artifacts.

Con `MONGO_URL` y `DB_NAME` correctos, el sistema está preparado para correr sobre MongoDB.

---

## 9) Verificaciones rápidas recomendadas

1. `GET /api/health/runtime-dependencies`
2. Login admin con correo/clave indicada.
3. Conectar al menos 1 exchange en Settings.
4. `GET /api/aegisia/world-monitor-status`
5. `GET /api/aegisia/institutional-signal?symbol=BTC/USDT&timeframe=1h`
6. Crear bot y ejecutar `run-cycle`.

---

## 10) Notas

- Para resultados de mercado reales, necesitas dependencias runtime completas + conectividad a exchanges/APIs.
- Si faltan dependencias, usa el endpoint de health para detectarlas antes de pruebas E2E.
