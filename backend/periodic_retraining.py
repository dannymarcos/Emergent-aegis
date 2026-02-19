"""
Sistema de re-entrenamiento periódico automático
Los modelos se reentrenan cada cierto período para aprender de nuevos datos
"""
import asyncio
import os
import sys
sys.path.insert(0, '/app/backend')

from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from exchange_service import ExchangeService
from encryption import decrypt_data
from bots.aegis_trainer import AegisTrainer
import logging
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv('/app/backend/.env')

async def periodic_retraining(interval_days: int = 7):
    """
    Re-entrenar modelos periódicamente
    
    Args:
        interval_days: Cada cuántos días reentrenar (default: 7 días)
    """
    while True:
        try:
            logger.info(f"\n{'='*60}")
            logger.info(f"Iniciando re-entrenamiento periódico")
            logger.info(f"Fecha: {datetime.now().isoformat()}")
            logger.info(f"{'='*60}\n")
            
            # Connect to database
            mongo_url = os.environ['MONGO_URL']
            client = AsyncIOMotorClient(mongo_url)
            db = client[os.environ['DB_NAME']]
            
            # Get admin user
            admin = await db.users.find_one({"role": "admin"})
            
            if not admin:
                logger.error("No admin user found. Skipping retraining.")
                await asyncio.sleep(interval_days * 24 * 60 * 60)  # Sleep for interval_days
                continue
            
            # Get exchange keys
            exchange_keys = await db.exchange_api_keys.find(
                {"user_id": admin["user_id"], "is_connected": True},
                {"_id": 0}
            ).to_list(100)
            
            if not exchange_keys:
                logger.error("No connected exchanges found. Skipping retraining.")
                await asyncio.sleep(interval_days * 24 * 60 * 60)
                continue
            
            # Initialize services
            exchange_service = ExchangeService()
            trainer = AegisTrainer(exchange_service)
            
            # Use first available exchange
            key_doc = exchange_keys[0]
            exchange_id = key_doc["exchange_id"]
            
            logger.info(f"Using {exchange_id} for retraining")
            
            # Initialize exchange
            exchange = await exchange_service.initialize_exchange(
                exchange_id,
                key_doc["api_key"],
                decrypt_data(key_doc["api_secret_encrypted"]),
                decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
                key_doc.get("testnet", False)
            )
            
            # Timeframes to retrain
            timeframes = ['5m', '15m', '1h', '4h']  # Solo timeframes más usados para rapidez
            
            # Train
            logger.info(f"Re-training {len(timeframes)} timeframes...")
            results = await trainer.train_multiple_timeframes(
                exchange,
                exchange_id,
                'BTC/USDT',
                timeframes,
                algorithm='PPO'
            )
            
            # Save retraining log
            retraining_log = {
                "timestamp": datetime.now().isoformat(),
                "exchange_id": exchange_id,
                "timeframes": timeframes,
                "results": results,
                "next_retraining": (datetime.now() + timedelta(days=interval_days)).isoformat()
            }
            
            await db.retraining_logs.insert_one(retraining_log)
            
            logger.info(f"\n{'='*60}")
            logger.info(f"Re-entrenamiento completado exitosamente")
            logger.info(f"Próximo re-entrenamiento: {retraining_log['next_retraining']}")
            logger.info(f"{'='*60}\n")
            
            # Close connections
            await exchange.close()
            client.close()
            
        except Exception as e:
            logger.error(f"Error in periodic retraining: {e}")
        
        # Sleep until next retraining
        logger.info(f"Esperando {interval_days} días para próximo re-entrenamiento...")
        await asyncio.sleep(interval_days * 24 * 60 * 60)

if __name__ == "__main__":
    # Re-entrenar cada 7 días por default
    interval_days = int(os.environ.get('RETRAINING_INTERVAL_DAYS', 7))
    asyncio.run(periodic_retraining(interval_days))
