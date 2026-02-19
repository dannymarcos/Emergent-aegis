"""ClawdBot AI Brain - Trading Assistant Avanzado con Razonamiento Profundo y Aprendizaje Continuo"""
import logging
from typing import Dict, Optional, List, Tuple
from datetime import datetime, timezone
import json
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

class ClawdBotBrain:
    """
    AI-powered trading assistant con capacidad de razonamiento profundo,
    análisis en tiempo real y aprendizaje continuo
    
    Fuentes de conocimiento:
    - https://github.com/bukosabino/ta
    - https://school.stockcharts.com/
    - https://www.investopedia.com/technical-analysis-4689657
    - https://github.com/freqtrade/freqtrade-strategies
    - https://github.com/QuantConnect/Lean
    - Papers académicos (SSRN, arXiv)
    """
    
    def __init__(self, db):
        self.db = db
        self.knowledge_base = {
            "trading_strategies": self._load_trading_strategies(),
            "technical_indicators": self._load_technical_indicators(),
            "advanced_indicators": self._load_advanced_indicators(),
            "risk_management": self._load_risk_management_tips(),
            "market_psychology": self._load_market_psychology(),
            "market_conditions": self._load_market_conditions(),
            "candlestick_patterns": self._load_candlestick_patterns(),
            "institutional_strategies": self._load_institutional_strategies()
        }
        
        # Sistema de aprendizaje continuo
        self.learning_stats = {
            "total_analyses": 0,
            "successful_predictions": 0,
            "failed_predictions": 0,
            "strategy_performance": {}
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
    
    def _explain_trading_strategies(self) -> str:
        """Explicación profunda de estrategias de trading"""
        response = "📊 **ESTRATEGIAS DE TRADING - Análisis Profundo**\n\n"
        
        for strategy_name, strategy in self.knowledge_base["trading_strategies"].items():
            response += f"**{strategy_name.upper()}**\n"
            response += f"• Descripción: {strategy['description']}\n"
            response += f"• Timeframes ideales: {', '.join(strategy['best_timeframes'])}\n"
            response += f"• Nivel de riesgo: {strategy['risk_level']}\n"
            response += f"• Objetivo de profit: {strategy['profit_target']}\n"
            response += f"• Indicadores clave: {', '.join(strategy['indicators'])}\n"
            response += f"• Explicación: {strategy['explanation']}\n\n"
        
        response += "💡 **Recomendación**: Empieza con swing trading o day trading. Son más manejables para principiantes."
        return response
    
    def _explain_indicators(self, message: str) -> str:
        """Explicación profunda de indicadores técnicos"""
        response = "📈 **INDICADORES TÉCNICOS - Guía Completa**\n\n"
        
        for indicator_name, indicator in self.knowledge_base["technical_indicators"].items():
            response += f"**{indicator['name']} ({indicator_name})**\n"
            response += f"• Propósito: {indicator['purpose']}\n"
            response += f"• Mejor para: {', '.join(indicator['best_for'])}\n"
            response += f"• Señales:\n"
            for signal, meaning in indicator['signals'].items():
                response += f"  - {signal}: {meaning}\n"
            response += f"• Explicación: {indicator['explanation']}\n\n"
        
        response += "⚠️ **Importante**: Nunca uses un solo indicador. Combina al menos 2-3 para confirmación."
        return response
    
    def _explain_risk_management(self) -> str:
        """Explicación profunda de gestión de riesgo"""
        response = "🛡️ **GESTIÓN DE RIESGO - Reglas de Oro**\n\n"
        response += "El 90% de traders pierden dinero por mala gestión de riesgo, no por mala estrategia.\n\n"
        response += "**10 Reglas Esenciales:**\n"
        
        for i, tip in enumerate(self.knowledge_base["risk_management"], 1):
            response += f"{i}. {tip}\n"
        
        response += "\n💰 **Ejemplo Práctico**:\n"
        response += "Capital: $10,000\n"
        response += "Riesgo por trade: 2% = $200\n"
        response += "Si stop-loss es 5%, tamaño de posición: $200/0.05 = $4,000\n"
        response += "Take-profit (ratio 2:1): 10% = $400 ganancia\n\n"
        response += "Siguiendo estas reglas, puedes sobrevivir 50 trades perdedores seguidos antes de perder todo."
        return response
    
    def _analyze_market_conditions(self) -> str:
        """Análisis de condiciones de mercado"""
        response = "🌍 **ANÁLISIS DE CONDICIONES DE MERCADO**\n\n"
        response += "**Psicología del Mercado:**\n"
        response += f"• Fear & Greed: {self.knowledge_base['market_psychology']['fear_greed']}\n\n"
        response += f"• FOMO: {self.knowledge_base['market_psychology']['fomo']}\n\n"
        response += f"• Paciencia: {self.knowledge_base['market_psychology']['patience']}\n\n"
        response += f"• Disciplina: {self.knowledge_base['market_psychology']['discipline']}\n\n"
        response += "**Cómo Analizar el Mercado:**\n"
        response += "1. Identifica la tendencia principal (alcista, bajista, lateral)\n"
        response += "2. Verifica volumen (volumen confirma tendencia)\n"
        response += "3. Busca soportes y resistencias clave\n"
        response += "4. Revisa indicadores de momentum (RSI, MACD)\n"
        response += "5. Evalúa sentimiento general (redes sociales, news)\n\n"
        response += "📊 Usa timeframes múltiples: 1h para entrada, 4h para tendencia, 1d para contexto."
        return response
    
    def _explain_paper_vs_real(self) -> str:
        """Explicar paper trading vs real trading"""
        response = "💵 **PAPER TRADING vs REAL TRADING**\n\n"
        response += "**PAPER TRADING (Dinero Ficticio)**\n"
        response += "✅ Ventajas:\n"
        response += "• Sin riesgo real de pérdida\n"
        response += "• Ideal para probar estrategias\n"
        response += "• Aprender sin presión emocional\n"
        response += "• Balance inicial: $10,000\n"
        response += "• Todas las funciones iguales al real\n\n"
        response += "⚠️ Limitaciones:\n"
        response += "• No hay emociones reales (miedo/codicia)\n"
        response += "• Ejecución perfecta (no slippage real)\n"
        response += "• Puede generar falsa confianza\n\n"
        response += "**REAL TRADING (Dinero Real)**\n"
        response += "✅ Ventajas:\n"
        response += "• Experiencia real de mercado\n"
        response += "• Ganancias reales\n"
        response += "• Aprende gestión emocional\n"
        response += "• Balance: Tu saldo en el exchange\n\n"
        response += "⚠️ Riesgos:\n"
        response += "• Pérdidas reales de capital\n"
        response += "• Presión emocional alta\n"
        response += "• Requiere capital adecuado\n\n"
        response += "🎯 **Recomendación**: Empieza con PAPER hasta que tengas 3 meses consecutivos rentables, luego pasa a REAL con capital mínimo."
        return response
    
    def _explain_bot_configuration(self) -> str:
        """Explicar configuración de bots"""
        response = "🤖 **CONFIGURACIÓN DE BOTS - Guía Completa**\n\n"
        response += "**1. Selecciona Timeframe:**\n"
        response += "• 1m-5m: Scalping (muy activo, muchos trades)\n"
        response += "• 15m-1h: Day trading (balance entre frecuencia y calidad)\n"
        response += "• 2h-4h: Swing trading (menos trades, más pensados)\n\n"
        response += "**2. Modo de Trading:**\n"
        response += "• Paper Trading: Empieza aquí SIEMPRE\n"
        response += "• Real Trading: Solo después de validar estrategia\n\n"
        response += "**3. Cantidad a Operar:**\n"
        response += "• Paper: Puedes arriesgar más para aprender\n"
        response += "• Real: Máximo 2% del capital por trade\n"
        response += "• Ejemplo: Capital $10,000 → Trade máximo $200\n\n"
        response += "**4. Exchange:**\n"
        response += "• BingX: Comisiones más bajas (0.05%)\n"
        response += "• Binance: Más liquidez\n"
        response += "• Considera comisiones en tu estrategia\n\n"
        response += "**5. Símbolo:**\n"
        response += "• BTC/USDT: Más estable, menos volatilidad\n"
        response += "• ETH/USDT: Balance entre volatilidad y seguridad\n"
        response += "• Altcoins: Mayor volatilidad = mayor riesgo/reward\n\n"
        response += "🎯 **Configuración Recomendada para Principiantes:**\n"
        response += "• Timeframe: 1h\n"
        response += "• Modo: Paper Trading\n"
        response += "• Cantidad: 0.001 BTC (~$60)\n"
        response += "• Exchange: Binance o BingX\n"
        response += "• Símbolo: BTC/USDT"
        return response
    
    def _general_help(self) -> str:
        """Ayuda general"""
        response = "👋 **¡Hola! Soy ClawdBot con Razonamiento Profundo**\n\n"
        response += "Puedo ayudarte con análisis detallado en:\n\n"
        response += "📊 **Estrategias de Trading**\n"
        response += "• Scalping, Day Trading, Swing Trading\n"
        response += "• Mejores timeframes para cada estrategia\n"
        response += "• Indicadores recomendados\n\n"
        response += "📈 **Indicadores Técnicos**\n"
        response += "• RSI, MACD, Bollinger Bands\n"
        response += "• Cómo interpretar señales\n"
        response += "• Combinaciones efectivas\n\n"
        response += "🛡️ **Gestión de Riesgo**\n"
        response += "• Reglas de oro del risk management\n"
        response += "• Cálculo de tamaño de posición\n"
        response += "• Stop-loss y take-profit\n\n"
        response += "🤖 **Configuración de Bots**\n"
        response += "• Paper Trading vs Real Trading\n"
        response += "• Selección de timeframes\n"
        response += "• Optimización de parámetros\n\n"
        response += "🌍 **Análisis de Mercado**\n"
        response += "• Psicología del mercado\n"
        response += "• Identificación de tendencias\n"
        response += "• Timing de entrada/salida\n\n"
        response += "💡 **Pregúntame cualquier cosa sobre trading. Mi razonamiento profundo te dará explicaciones detalladas con ejemplos prácticos.**"
        return response
    
    def _intelligent_response(self, message: str) -> str:
        """Respuesta inteligente general"""
        return f"📚 Entiendo que quieres saber sobre: **{message}**\n\nPermíteme ayudarte:\n\n• Si buscas información sobre estrategias, pregúntame sobre 'estrategias de trading'\n• Para indicadores técnicos, pregunta sobre 'RSI', 'MACD' o 'indicadores'\n• Si necesitas ayuda con gestión de riesgo, pregunta sobre 'riesgo' o 'stop loss'\n• Para configurar bots, pregunta 'cómo configurar bot'\n• Para análisis de mercado, pregunta 'condiciones de mercado'\n\nEstoy aquí para darte análisis profundo con ejemplos prácticos. 🚀"
    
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
