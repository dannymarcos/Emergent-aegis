"""
Script para entrenar los modelos Aegis automáticamente
Este script puede ser ejecutado por el admin para entrenar todos los bots
"""
import asyncio
import sys
import os
sys.path.insert(0, '/app/backend')

from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from exchange_service import ExchangeService
from encryption import decrypt_data
from bots.aegis_trainer import AegisTrainer
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv('/app/backend/.env')

async def train_all_bots():
    """
    Entrenar bots para todos los timeframes principales
    Usa BTC/USDT como símbolo de entrenamiento
    """
    # Connect to database
    mongo_url = os.environ['MONGO_URL']
    client = AsyncIOMotorClient(mongo_url)
    db = client[os.environ['DB_NAME']]
    
    # Initialize services
    exchange_service = ExchangeService()
    trainer = AegisTrainer(exchange_service)
    
    # Get admin user (first user)
    admin = await db.users.find_one({"role": "admin"})
    
    if not admin:
        logger.error("No admin user found. Please register first.")
        return
    
    logger.info(f"Admin found: {admin['email']}")
    
    # Get exchange keys
    exchange_keys = await db.exchange_api_keys.find(
        {"user_id": admin["user_id"], "is_connected": True},
        {"_id": 0}
    ).to_list(100)
    
    if not exchange_keys:
        logger.error("No connected exchanges found. Please connect an exchange first.")
        return
    
    logger.info(f"Found {len(exchange_keys)} connected exchanges")
    
    # Use first available exchange for training
    key_doc = exchange_keys[0]
    exchange_id = key_doc["exchange_id"]
    
    logger.info(f"Using {exchange_id} for training")
    
    # Initialize exchange
    exchange = await exchange_service.initialize_exchange(
        exchange_id,
        key_doc["api_key"],
        decrypt_data(key_doc["api_secret_encrypted"]),
        decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
        key_doc.get("testnet", False)
    )
    
    # Timeframes to train
    timeframes = ['1m', '5m', '10m', '15m', '30m', '1h', '2h', '3h', '4h']
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Starting training for {len(timeframes)} timeframes")
    logger.info(f"Symbol: BTC/USDT")
    logger.info(f"Exchange: {exchange_id}")
    logger.info(f"Algorithm: PPO")
    logger.info(f"{'='*60}\n")
    
    # Train
    results = await trainer.train_multiple_timeframes(
        exchange,
        exchange_id,
        'BTC/USDT',
        timeframes,
        algorithm='PPO'
    )
    
    # Summary
    logger.info(f"\n{'='*60}")
    logger.info("TRAINING SUMMARY")
    logger.info(f"{'='*60}")
    
    successful = 0
    failed = 0
    
    for timeframe, result in results.items():
        if 'error' in result:
            logger.error(f"❌ {timeframe}: FAILED - {result['error']}")
            failed += 1
        else:
            logger.info(f"✅ {timeframe}: SUCCESS - Model saved to {result.get('model_path', 'N/A')}")
            successful += 1
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Total: {len(results)} | Successful: {successful} | Failed: {failed}")
    logger.info(f"{'='*60}\n")
    
    # Close connections
    await exchange.close()
    client.close()

if __name__ == "__main__":
    asyncio.run(train_all_bots())
