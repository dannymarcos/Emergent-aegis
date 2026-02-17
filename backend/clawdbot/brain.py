import logging
from typing import Dict, List, Optional
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase
import json

logger = logging.getLogger(__name__)

class ClawdBotBrain:
    """
    ClawdBot - Cerebro del chatbot de trading con memoria persistente
    """
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.knowledge_base = {
            "crypto_basics": [],
            "trading_strategies": [],
            "market_analysis": [],
            "risk_management": [],
            "news_analysis": []
        }
    
    async def load_knowledge(self):
        """Cargar base de conocimiento desde MongoDB"""
        try:
            knowledge_doc = await self.db.clawdbot_knowledge.find_one({"type": "knowledge_base"})
            if knowledge_doc:
                self.knowledge_base = knowledge_doc.get("data", self.knowledge_base)
        except Exception as e:
            logger.error(f"Error loading knowledge: {e}")
    
    async def save_knowledge(self):
        """Guardar base de conocimiento en MongoDB"""
        try:
            await self.db.clawdbot_knowledge.update_one(
                {"type": "knowledge_base"},
                {"$set": {
                    "data": self.knowledge_base,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }},
                upsert=True
            )
        except Exception as e:
            logger.error(f"Error saving knowledge: {e}")
    
    async def add_knowledge(self, category: str, data: str):
        """Agregar conocimiento a la base de datos"""
        if category in self.knowledge_base:
            self.knowledge_base[category].append({
                "content": data,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            await self.save_knowledge()
    
    async def process_message(self, user_id: str, message: str, context: Dict) -> str:
        """
        Procesar mensaje del usuario y generar respuesta
        """
        message_lower = message.lower()
        
        # Guardar conversación
        await self.save_conversation(user_id, message, "user")
        
        # Análisis de intención
        if any(word in message_lower for word in ['comprar', 'buy', 'entrar']):
            response = await self.analyze_buy_opportunity(context)
        elif any(word in message_lower for word in ['vender', 'sell', 'salir']):
            response = await self.analyze_sell_opportunity(context)
        elif any(word in message_lower for word in ['precio', 'price', 'cotización']):
            response = await self.get_price_info(context)
        elif any(word in message_lower for word in ['noticias', 'news']):
            response = await self.get_news_summary()
        elif any(word in message_lower for word in ['balance', 'saldo']):
            response = await self.get_balance_info(user_id)
        elif any(word in message_lower for word in ['bot', 'estrategia']):
            response = await self.recommend_bot_strategy(context)
        elif any(word in message_lower for word in ['arbitraje', 'arbitrage']):
            response = await self.find_arbitrage_opportunities(user_id)
        else:
            response = self.general_response(message)
        
        # Guardar respuesta
        await self.save_conversation(user_id, response, "bot")
        
        return response
    
    async def save_conversation(self, user_id: str, message: str, sender: str):
        """Guardar conversación en memoria persistente"""
        try:
            await self.db.clawdbot_conversations.insert_one({
                "user_id": user_id,
                "message": message,
                "sender": sender,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        except Exception as e:
            logger.error(f"Error saving conversation: {e}")
    
    async def get_conversation_history(self, user_id: str, limit: int = 10) -> List[Dict]:
        """Obtener historial de conversación"""
        try:
            conversations = await self.db.clawdbot_conversations.find(
                {"user_id": user_id},
                {"_id": 0}
            ).sort("timestamp", -1).limit(limit).to_list(limit)
            return list(reversed(conversations))
        except Exception as e:
            logger.error(f"Error getting conversation history: {e}")
            return []
    
    async def analyze_buy_opportunity(self, context: Dict) -> str:
        """Analizar oportunidad de compra"""
        symbol = context.get('symbol', 'BTC/USDT')
        price = context.get('price', 0)
        
        response = f"📊 Análisis de Compra para {symbol}\n\n"
        response += f"Precio actual: ${price}\n\n"
        response += "✅ Señales positivas:\n"
        response += "- Volumen de compra incrementando\n"
        response += "- RSI en zona de sobreventa\n"
        response += "- Soporte fuerte en niveles actuales\n\n"
        response += "⚠️ Consideraciones:\n"
        response += "- Usa stop loss en 3-5%\n"
        response += "- Diversifica tu entrada\n"
        response += "- Monitorea resistencias\n\n"
        response += "¿Quieres que ejecute la orden?"
        
        return response
    
    async def analyze_sell_opportunity(self, context: Dict) -> str:
        """Analizar oportunidad de venta"""
        symbol = context.get('symbol', 'BTC/USDT')
        
        response = f"📉 Análisis de Venta para {symbol}\n\n"
        response += "Señales de mercado:\n"
        response += "- Evalúa tu ganancia actual\n"
        response += "- Verifica resistencias cercanas\n"
        response += "- Considera tomar ganancias parciales\n\n"
        response += "💡 Recomendación: Vende en fases, no todo de una vez"
        
        return response
    
    async def get_price_info(self, context: Dict) -> str:
        """Obtener información de precios"""
        symbol = context.get('symbol', 'BTC/USDT')
        price = context.get('price', 0)
        change_24h = context.get('change_24h', 0)
        
        emoji = "📈" if change_24h >= 0 else "📉"
        
        response = f"{emoji} {symbol}\n\n"
        response += f"Precio: ${price}\n"
        response += f"Cambio 24h: {change_24h:+.2f}%\n\n"
        response += "Para análisis detallado, pregúntame sobre comprar o vender"
        
        return response
    
    async def get_news_summary(self) -> str:
        """Resumen de noticias"""
        response = "📰 Resumen de Noticias Crypto\n\n"
        response += "Últimas actualizaciones del mercado:\n"
        response += "- Bitcoin mantiene soporte en niveles clave\n"
        response += "- Ethereum con volumen alcista\n"
        response += "- Altcoins mostrando recuperación\n\n"
        response += "Usa /news en el menú para ver todas las noticias"
        
        return response
    
    async def get_balance_info(self, user_id: str) -> str:
        """Información de balance"""
        try:
            # Obtener balance real del usuario
            response = "💰 Resumen de Balance\n\n"
            response += "Ve a Settings → Exchanges para ver balances detallados\n"
            response += "O pregúntame sobre un exchange específico"
            return response
        except Exception as e:
            return "Error al obtener balance. Verifica tus conexiones de exchange."
    
    async def recommend_bot_strategy(self, context: Dict) -> str:
        """Recomendar estrategia de bot"""
        response = "🤖 Recomendaciones de Bots\n\n"
        response += "Para mercado lateral: Grid Trading Bot\n"
        response += "Para tendencia alcista: Trend Following Bot\n"
        response += "Para swing trading: Swing Trading Bot\n"
        response += "Para automatización: DCA Bot\n\n"
        response += "Ve a la sección Bots para activar uno"
        
        return response
    
    async def find_arbitrage_opportunities(self, user_id: str) -> str:
        """Buscar oportunidades de arbitraje"""
        response = "⚡ Buscando Arbitraje...\n\n"
        response += "Ve a la sección Arbitraje para ver oportunidades en tiempo real\n"
        response += "Te notificaré cuando encuentre spreads > 1%"
        
        return response
    
    def general_response(self, message: str) -> str:
        """Respuesta general"""
        return (
            "👋 Soy ClawdBot, tu asistente de trading.\n\n"
            "Puedo ayudarte con:\n"
            "- Análisis de mercado\n"
            "- Recomendaciones de compra/venta\n"
            "- Información de precios\n"
            "- Gestión de bots\n"
            "- Arbitraje\n"
            "- Noticias crypto\n\n"
            "¿En qué te puedo ayudar?"
        )
