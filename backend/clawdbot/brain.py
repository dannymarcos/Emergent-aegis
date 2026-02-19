"""ClawdBot AI Brain - Trading Assistant con Razonamiento Profundo"""
import logging
from typing import Dict, Optional, List
from datetime import datetime, timezone
import json

logger = logging.getLogger(__name__)

class ClawdBotBrain:
    """AI-powered trading assistant con capacidad de razonamiento profundo"""
    
    def __init__(self, db):
        self.db = db
        self.knowledge_base = {
            "trading_strategies": self._load_trading_strategies(),
            "technical_indicators": self._load_technical_indicators(),
            "risk_management": self._load_risk_management_tips(),
            "market_psychology": self._load_market_psychology()
        }
    
    def _load_trading_strategies(self) -> Dict:
        """Cargar estrategias de trading"""
        return {
            "scalping": {
                "description": "Estrategia de operaciones rápidas (1-5 minutos)",
                "best_timeframes": ["1m", "5m"],
                "risk_level": "Alto",
                "profit_target": "0.5-2%",
                "indicators": ["RSI", "MACD", "Bollinger Bands"],
                "explanation": "El scalping busca aprovechar pequeños movimientos de precio. Requiere alta concentración y ejecución rápida."
            },
            "day_trading": {
                "description": "Operaciones que se abren y cierran en el mismo día",
                "best_timeframes": ["15m", "30m", "1h"],
                "risk_level": "Medio-Alto",
                "profit_target": "2-5%",
                "indicators": ["EMA", "RSI", "Volume"],
                "explanation": "Day trading requiere análisis técnico sólido y disciplina. No se mantienen posiciones overnight para evitar riesgo de gaps."
            },
            "swing_trading": {
                "description": "Operaciones de varios días a semanas",
                "best_timeframes": ["4h", "1d"],
                "risk_level": "Medio",
                "profit_target": "5-20%",
                "indicators": ["SMA 50/200", "MACD", "Fibonacci"],
                "explanation": "Swing trading captura 'swings' o cambios en la tendencia. Requiere paciencia y análisis de tendencias mayores."
            },
            "position_trading": {
                "description": "Inversión a largo plazo (meses a años)",
                "best_timeframes": ["1d", "1w"],
                "risk_level": "Bajo-Medio",
                "profit_target": "20-100%+",
                "indicators": ["SMA 200", "Fundamentales", "Sentimiento"],
                "explanation": "Position trading se basa en análisis fundamental y técnico de largo plazo. Menos estrés, mayor capital requerido."
            }
        }
    
    def _load_technical_indicators(self) -> Dict:
        """Cargar información sobre indicadores técnicos"""
        return {
            "RSI": {
                "name": "Relative Strength Index",
                "purpose": "Medir momentum y condiciones de sobrecompra/sobreventa",
                "signals": {
                    "< 30": "Sobreventa - Posible señal de COMPRA",
                    "> 70": "Sobrecompra - Posible señal de VENTA",
                    "50": "Neutral - Momentum equilibrado"
                },
                "best_for": ["Scalping", "Day Trading"],
                "explanation": "RSI mide la velocidad y cambio de movimientos de precio. Es excelente para identificar reversos potenciales."
            },
            "MACD": {
                "name": "Moving Average Convergence Divergence",
                "purpose": "Identificar cambios en tendencia y momentum",
                "signals": {
                    "Cruce alcista": "Línea MACD cruza arriba de Signal - COMPRA",
                    "Cruce bajista": "Línea MACD cruza abajo de Signal - VENTA",
                    "Divergencias": "Precio vs MACD divergen - Posible reverso"
                },
                "best_for": ["Day Trading", "Swing Trading"],
                "explanation": "MACD combina múltiples EMAs para mostrar momentum. Los cruces son señales poderosas de cambio de tendencia."
            },
            "Bollinger_Bands": {
                "name": "Bollinger Bands",
                "purpose": "Medir volatilidad y niveles de sobrecompra/sobreventa",
                "signals": {
                    "Precio toca banda inferior": "Posible COMPRA",
                    "Precio toca banda superior": "Posible VENTA",
                    "Bandas se estrechan": "Baja volatilidad - Explosión próxima",
                    "Bandas se expanden": "Alta volatilidad - Movimiento fuerte"
                },
                "best_for": ["Scalping", "Mean Reversion"],
                "explanation": "Bollinger Bands usan desviación estándar para medir volatilidad. Son excelentes para estrategias de reversión a la media."
            }
        }
    
    def _load_risk_management_tips(self) -> List[str]:
        """Cargar tips de gestión de riesgo"""
        return [
            "Nunca arriesgues más del 1-2% de tu capital en una sola operación",
            "Usa stop-loss SIEMPRE. El mercado puede moverse en tu contra rápidamente",
            "Regla 2:1 - Busca al menos 2% ganancia por cada 1% de riesgo",
            "No operes con emociones. Sigue tu plan de trading",
            "Diversifica: No pongas todo tu capital en un solo activo",
            "Empieza con paper trading hasta que seas consistentemente rentable",
            "Las comisiones se acumulan. Considera el costo total de cada trade",
            "En mercado lateral, reduce tu exposición. Mejor oportunidad vendrá",
            "No persigas pérdidas (revenge trading). Acepta pérdidas como parte del negocio",
            "Mantén un diario de trading. Aprende de tus errores"
        ]
    
    def _load_market_psychology(self) -> Dict:
        """Cargar información sobre psicología de mercado"""
        return {
            "fear_greed": "El mercado se mueve entre miedo y codicia. Cuando todos tienen miedo (FUD), puede ser buen momento para comprar. Cuando todos están eufóricos (FOMO), considera tomar ganancias.",
            "fomo": "Fear Of Missing Out - Evita entrar en trades por FOMO. Siempre habrá otra oportunidad.",
            "patience": "La paciencia es clave. Los mejores traders esperan configuraciones perfectas.",
            "discipline": "Disciplina > Estrategia. Una estrategia promedio ejecutada con disciplina supera una estrategia perfecta sin disciplina."
        }
    
    async def process_message(self, user_id: str, message: str, context: Dict) -> str:
        """
        Procesar mensaje con razonamiento profundo
        
        Args:
            user_id: ID del usuario
            message: Mensaje del usuario
            context: Contexto adicional (portfolio, trades recientes, etc.)
        
        Returns:
            Respuesta con análisis profundo
        """
        try:
            # Store conversation
            await self.db.clawdbot_conversations.insert_one({
                "user_id": user_id,
                "message": message,
                "context": context,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            
            message_lower = message.lower()
            
            # Razonamiento profundo para estrategias
            if any(word in message_lower for word in ["estrategia", "strategy", "cómo operar", "how to trade"]):
                return self._explain_trading_strategies()
            
            # Análisis de indicadores
            elif any(word in message_lower for word in ["rsi", "macd", "bollinger", "indicador", "indicator"]):
                return self._explain_indicators(message_lower)
            
            # Gestión de riesgo
            elif any(word in message_lower for word in ["riesgo", "risk", "pérdida", "loss", "stop"]):
                return self._explain_risk_management()
            
            # Análisis de mercado
            elif any(word in message_lower for word in ["mercado", "market", "precio", "price", "tendencia", "trend"]):
                return self._analyze_market_conditions()
            
            # Paper trading vs Real
            elif any(word in message_lower for word in ["paper", "ficticio", "real", "dinero"]):
                return self._explain_paper_vs_real()
            
            # Configuración de bot
            elif any(word in message_lower for word in ["bot", "configurar", "setup", "timeframe"]):
                return self._explain_bot_configuration()
            
            # Ayuda general
            elif any(word in message_lower for word in ["ayuda", "help", "qué puedes", "what can"]):
                return self._general_help()
            
            else:
                return self._intelligent_response(message)
        
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return "Lo siento, hubo un error procesando tu mensaje. Por favor intenta de nuevo."
    
    async def get_conversation_history(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Get conversation history for a user"""
        try:
            history = await self.db.clawdbot_conversations.find(
                {"user_id": user_id},
                {"_id": 0}
            ).sort("timestamp", -1).limit(limit).to_list(limit)
            return history
        except Exception as e:
            logger.error(f"Error fetching conversation history: {e}")
            return []
    
    async def add_knowledge(self, category: str, data: str):
        """Add knowledge to the bot (admin only)"""
        try:
            self.knowledge_base[category] = data
            await self.db.clawdbot_knowledge.update_one(
                {"category": category},
                {"$set": {"data": data, "updated_at": datetime.now(timezone.utc).isoformat()}},
                upsert=True
            )
        except Exception as e:
            logger.error(f"Error adding knowledge: {e}")
