"""ClawdBot AI Brain - Trading Assistant"""
import logging
from typing import Dict, Optional, List
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class ClawdBotBrain:
    """AI-powered trading assistant"""
    
    def __init__(self, db):
        self.db = db
        self.knowledge_base = {}
    
    async def process_message(self, user_id: str, message: str, context: Dict) -> str:
        """Process user message and generate response"""
        try:
            # Store conversation
            await self.db.clawdbot_conversations.insert_one({
                "user_id": user_id,
                "message": message,
                "context": context,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            
            # Simple response logic - in production, this would use an LLM
            message_lower = message.lower()
            
            if "balance" in message_lower or "saldo" in message_lower:
                return "Para ver tu balance, ve a la sección de Settings y revisa tus exchanges conectados."
            
            elif "bot" in message_lower:
                return "Puedes crear y gestionar bots de trading en la sección de Bots. Tenemos plantillas para Grid Trading, DCA, Scalping y más."
            
            elif "ayuda" in message_lower or "help" in message_lower:
                return "¡Hola! Soy ClawdBot, tu asistente de trading. Puedo ayudarte con:\n• Información sobre bots\n• Análisis de mercado\n• Configuración de exchanges\n• Estrategias de trading\n\n¿En qué puedo ayudarte?"
            
            else:
                return f"Entiendo que quieres saber sobre: {message}. Estoy aquí para ayudarte con trading, bots y análisis de mercado."
        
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
