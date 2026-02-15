# ProTrade Terminal - Multi-Exchange Trading Platform

Plataforma profesional de trading automatizado que conecta con más de 10 exchanges de criptomonedas.

## 🚀 Características

### ✅ Exchanges Soportados (12+)
- Binance
- Bybit
- OKX
- KuCoin
- Kraken
- Gate.io
- MEXC
- Coinex
- BingX
- Bitget
- HTX
- Bitmart

### ✅ Funcionalidades Principales

1. **Autenticación Dual**
   - Email + Contraseña (tradicional)
   - Google OAuth (Emergent-managed)
   - Sistema KYC básico integrado

2. **Gestión de Bots (hasta 20 por usuario)**
   - Crear, iniciar, detener y eliminar bots
   - Soporte para spot y futuros
   - Apalancamiento configurable (1x-125x)
   - Estadísticas de P&L en tiempo real

3. **Trading Manual**
   - Gráficos profesionales (LightWeight Charts)
   - Órdenes market y limit
   - Soporte spot y futuros con leverage
   - Stop loss y take profit

4. **Arbitraje**
   - Detección automática de oportunidades entre exchanges
   - Actualización en tiempo real
   - Cálculo de porcentajes de ganancia

5. **Noticias Crypto**
   - Feed actualizado de noticias
   - Fuentes gratuitas (Financial Modeling Prep API)
   - Integración con CoinGecko para datos de mercado

6. **Dashboard**
   - Estadísticas globales
   - Resumen de P&L
   - Bots activos vs totales
   - Exchanges conectados

## 🤖 Integración de Tu Bot

### Ubicación del Bot
Coloca tu archivo de bot en: `/app/backend/bots/trading_bot.mts`

### API Disponible para el Bot

Tu bot puede usar los siguientes endpoints (ver BOT_INTEGRATION.md para más detalles)

## 🔐 Seguridad

- API keys encriptadas con Fernet (AES-128)
- Sesiones JWT con expiración de 7 días
- Cookies httpOnly, secure, sameSite="none"
- KYC básico para verificación de usuarios

## 📝 Documentación Adicional

- [Integración del Bot](BOT_INTEGRATION.md)
- [Testing Auth](auth_testing.md)
