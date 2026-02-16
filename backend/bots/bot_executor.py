import subprocess
import json
import os
import logging
from pathlib import Path
from typing import Dict, Optional
import asyncio

logger = logging.getLogger(__name__)

class BotExecutor:
    """
    Ejecutor de bots de usuario
    """
    
    def __init__(self):
        self.bots_dir = Path("/app/backend/bots/user_bots")
        self.config_file = Path("/app/backend/bots/config/bot_config.json")
        self.logs_dir = Path("/var/log/bots")
        self.signals_dir = Path("/tmp")
        
        # Crear directorios si no existen
        self.bots_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
    
    def load_bot_config(self) -> Dict:
        """Cargar configuración de bots"""
        if self.config_file.exists():
            with open(self.config_file) as f:
                return json.load(f)
        return {}
    
    async def execute_bot(self, bot_id: str, user_id: str, exchange_id: str, 
                          symbol: str, market_type: str, leverage: int,
                          session_token: str, bot_params: Dict) -> Optional[Dict]:
        """
        Ejecutar un bot específico
        
        Args:
            bot_id: Identificador del bot (bot_01, bot_02, etc.)
            user_id: ID del usuario
            exchange_id: ID del exchange
            symbol: Par de trading
            market_type: spot o futures
            leverage: Apalancamiento
            session_token: Token de sesión
            bot_params: Parámetros del bot
            
        Returns:
            Señal generada por el bot o None
        """
        try:
            bot_file = self.bots_dir / f"{bot_id}.mts"
            
            if not bot_file.exists():
                logger.error(f"Bot file not found: {bot_file}")
                return None
            
            # Variables de entorno para el bot
            env = os.environ.copy()
            env.update({
                'BOT_ID': bot_id,
                'USER_ID': user_id,
                'EXCHANGE_ID': exchange_id,
                'SYMBOL': symbol,
                'MARKET_TYPE': market_type,
                'LEVERAGE': str(leverage),
                'SESSION_TOKEN': session_token,
                'BOT_CONFIG': json.dumps(bot_params),
                'API_URL': os.getenv('REACT_APP_BACKEND_URL', 'http://localhost:8001') + '/api'
            })
            
            # Log file
            log_file = self.logs_dir / f"{bot_id}.log"
            
            # Ejecutar bot
            with open(log_file, 'a') as log:
                process = await asyncio.create_subprocess_exec(
                    'node',
                    '--experimental-modules',
                    str(bot_file),
                    env=env,
                    stdout=log,
                    stderr=log
                )
                
                # Esperar con timeout
                try:
                    await asyncio.wait_for(process.wait(), timeout=60.0)
                except asyncio.TimeoutError:
                    process.kill()
                    logger.error(f"Bot {bot_id} timeout")
                    return None
            
            # Leer señal generada
            signal_file = self.signals_dir / f"{bot_id}_signal.json"
            if signal_file.exists():
                with open(signal_file) as f:
                    signal = json.load(f)
                # Limpiar archivo de señal
                signal_file.unlink()
                return signal
            
            return None
            
        except Exception as e:
            logger.error(f"Error executing bot {bot_id}: {e}")
            return None
    
    def get_available_bots(self) -> list:
        """
        Obtener lista de bots disponibles
        """
        bots = []
        config = self.load_bot_config()
        
        for i in range(1, 21):
            bot_id = f"bot_{i:02d}"
            bot_file = self.bots_dir / f"{bot_id}.mts"
            
            bot_info = {
                'bot_id': bot_id,
                'name': config.get(bot_id, {}).get('name', f'Bot {i}'),
                'description': config.get(bot_id, {}).get('description', ''),
                'available': bot_file.exists(),
                'default_params': config.get(bot_id, {}).get('default_params', {})
            }
            bots.append(bot_info)
        
        return bots