"""
Aegis Trading Bot - Neural Network powered trading bot
Integrado con exchanges soportados en la plataforma
"""
import os
import numpy as np
import pandas as pd
from datetime import datetime, timezone
import logging
from typing import Dict, List, Optional, Tuple
import asyncio

logger = logging.getLogger(__name__)

class AegisTrader:
    """
    Bot de trading que usa el modelo Aegis-IA0003.Keras
    para tomar decisiones de compra/venta/hold
    """
    
    def __init__(self, db, exchange_service, model_path: str = None):
        self.db = db
        self.exchange_service = exchange_service
        self.model_path = model_path or os.path.join(os.path.dirname(__file__), "Aegis-IA0003.keras")
        self.model = None
        self.sb3_model = None  # Para modelos de Stable-Baselines3
        self.is_running = False
        self.trade_log = []
        
        # Try to load Keras model (fallback)
        try:
            import tensorflow as tf
            if os.path.exists(self.model_path):
                self.model = tf.keras.models.load_model(self.model_path)
                logger.info(f"Aegis Keras model loaded successfully from {self.model_path}")
        except Exception as e:
            logger.warning(f"Could not load Aegis Keras model: {e}. Will use SB3 models or rule-based mode.")
    
    def load_sb3_model(self, exchange_id: str, symbol: str, timeframe: str, algorithm: str = 'PPO'):
        """
        Cargar modelo entrenado de Stable-Baselines3
        
        Args:
            exchange_id: ID del exchange
            symbol: Par de trading
            timeframe: Timeframe
            algorithm: Algoritmo usado (PPO, A2C, DQN)
        """
        try:
            from bots.aegis_trainer import AegisTrainer
            trainer = AegisTrainer(self.exchange_service)
            self.sb3_model = trainer.load_model(exchange_id, symbol, timeframe, algorithm)
            if self.sb3_model:
                logger.info(f"SB3 model loaded: {exchange_id}_{symbol}_{timeframe}_{algorithm}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error loading SB3 model: {e}")
            return False
    
    def prepare_features(self, ohlcv_data: List) -> np.ndarray:
        """
        Preparar features para el modelo desde datos OHLCV
        
        Args:
            ohlcv_data: Lista de datos OHLCV [timestamp, open, high, low, close, volume]
        
        Returns:
            numpy array con features normalizados
        """
        try:
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df = df.astype({'open': float, 'high': float, 'low': float, 'close': float, 'volume': float})
            
            # Calcular indicadores técnicos básicos
            df['price_change'] = df['close'].pct_change()
            df['high_low_diff'] = (df['high'] - df['low']) / df['close']
            df['close_open_diff'] = (df['close'] - df['open']) / df['open']
            
            # SMA (Simple Moving Average)
            df['sma_5'] = df['close'].rolling(window=5).mean()
            df['sma_20'] = df['close'].rolling(window=20).mean()
            
            # RSI (Relative Strength Index)
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # Volume indicators
            df['volume_change'] = df['volume'].pct_change()
            
            # Drop NaN values
            df = df.dropna()
            
            # Select features for model
            features = df[['price_change', 'high_low_diff', 'close_open_diff', 
                          'rsi', 'volume_change']].tail(1).values
            
            # Normalize
            features = np.nan_to_num(features, nan=0.0)
            
            return features
            
        except Exception as e:
            logger.error(f"Error preparing features: {e}")
            return np.zeros((1, 5))
    
    def predict_action(self, features: np.ndarray) -> Tuple[str, float]:
        """
        Predecir acción usando el modelo Aegis
        
        Args:
            features: Array de features preparados
        
        Returns:
            Tuple (action, confidence) donde action es 'buy', 'sell', o 'hold'
        """
        # Priority 1: Use SB3 model if available
        if self.sb3_model is not None:
            try:
                from bots.aegis_trainer import AegisTrainer
                trainer = AegisTrainer(self.exchange_service)
                action_idx, confidence = trainer.predict_action(self.sb3_model, features)
                actions = ['hold', 'buy', 'sell']
                return actions[action_idx], confidence
            except Exception as e:
                logger.error(f"Error in SB3 prediction: {e}")
        
        # Priority 2: Use Keras model if available
        if self.model is not None:
            try:
                # Reshape for model input
                if len(features.shape) == 2:
                    features = features.reshape(1, -1)
                
                # Predict
                prediction = self.model.predict(features, verbose=0)
                
                # Interpret prediction (assuming output is [buy_prob, sell_prob, hold_prob])
                action_idx = np.argmax(prediction[0])
                confidence = float(prediction[0][action_idx])
                
                actions = ['buy', 'sell', 'hold']
                action = actions[action_idx]
                
                return action, confidence
                
            except Exception as e:
                logger.error(f"Error in Keras prediction: {e}")
        
        # Priority 3: Fallback to rule-based strategy using RSI
        rsi = features[0, 3] if len(features[0]) > 3 else 50
        if rsi < 30:
            return 'buy', 0.7
        elif rsi > 70:
            return 'sell', 0.7
        else:
            return 'hold', 0.5
    
    async def execute_trade(
        self,
        exchange,
        symbol: str,
        action: str,
        amount: float,
        market_type: str = 'spot',
        leverage: int = 1,
        user_id: str = None,
        bot_id: str = None,
        paper_trading: bool = False
    ) -> Optional[Dict]:
        """
        Ejecutar una operación de trading
        
        Args:
            exchange: Instancia del exchange
            symbol: Par de trading (ej: BTC/USDT)
            action: 'buy', 'sell', o 'hold'
            amount: Cantidad a operar
            market_type: 'spot' o 'futures'
            leverage: Apalancamiento para futures
            user_id: ID del usuario
            bot_id: ID del bot
            paper_trading: Si True, simula el trade sin ejecutarlo realmente
        
        Returns:
            Dict con información de la orden o None si es hold
        """
        if action == 'hold':
            logger.info(f"Action is HOLD for {symbol}, no trade executed")
            return None
        
        try:
            # Get current price
            ticker = await exchange.fetch_ticker(symbol)
            current_price = ticker['last']
            
            side = 'buy' if action == 'buy' else 'sell'
            
            # Paper Trading Mode (Simulación)
            if paper_trading:
                logger.info(f"[PAPER TRADING] Simulating {action} {amount} {symbol} at {current_price}")
                
                # Simular la orden sin ejecutarla realmente
                order = {
                    'id': f'paper_{datetime.now(timezone.utc).timestamp()}',
                    'status': 'filled',
                    'symbol': symbol,
                    'side': side,
                    'price': current_price,
                    'amount': amount,
                    'filled': amount,
                    'cost': current_price * amount,
                    'fee': {
                        'cost': current_price * amount * 0.001,
                        'currency': 'USDT'
                    }
                }
            else:
                # Real Trading Mode
                logger.info(f"[REAL TRADING] Executing {action} {amount} {symbol} at {current_price}")
                
                order = await self.exchange_service.create_order(
                    exchange,
                    symbol,
                    'market',
                    side,
                    amount,
                    None,  # price (None for market orders)
                    market_type,
                    leverage
                )
            
            # Log trade
            trade_record = {
                "trade_id": f"trade_{datetime.now(timezone.utc).timestamp()}",
                "user_id": user_id,
                "bot_id": bot_id,
                "symbol": symbol,
                "action": action,
                "side": side,
                "price": current_price,
                "amount": amount,
                "market_type": market_type,
                "leverage": leverage,
                "paper_trading": paper_trading,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "order_id": order.get('id'),
                "status": order.get('status', 'open')
            }
            
            # Save to database
            if self.db and user_id:
                await self.db.aegis_trades.insert_one(trade_record)
            
            self.trade_log.append(trade_record)
            
            mode = "PAPER" if paper_trading else "REAL"
            logger.info(f"[{mode}] Trade executed: {action} {amount} {symbol} at {current_price}")
            
            return trade_record
            
        except Exception as e:
            logger.error(f"Error executing trade: {e}")
            return None
    
    async def run_trading_cycle(
        self,
        exchange,
        symbol: str,
        amount: float,
        timeframe: str = '5m',
        market_type: str = 'spot',
        leverage: int = 1,
        user_id: str = None,
        bot_id: str = None,
        paper_trading: bool = False
    ) -> Dict:
        """
        Ejecutar un ciclo completo de trading:
        1. Obtener datos OHLCV
        2. Preparar features
        3. Predecir acción
        4. Ejecutar trade si corresponde
        
        Returns:
            Dict con resultado del ciclo
        """
        try:
            # Fetch OHLCV data
            ohlcv = await self.exchange_service.get_ohlcv(exchange, symbol, timeframe, limit=100)
            
            if not ohlcv or len(ohlcv) < 20:
                return {
                    "status": "error",
                    "message": "Insufficient OHLCV data"
                }
            
            # Prepare features
            features = self.prepare_features(ohlcv)
            
            # Predict action
            action, confidence = self.predict_action(features)
            
            logger.info(f"Prediction for {symbol}: {action} (confidence: {confidence:.2f})")
            
            # Execute trade if confidence is high enough
            trade_result = None
            if confidence > 0.6 and action != 'hold':
                trade_result = await self.execute_trade(
                    exchange, symbol, action, amount, 
                    market_type, leverage, user_id, bot_id, paper_trading
                )
            
            return {
                "status": "success",
                "symbol": symbol,
                "action": action,
                "confidence": confidence,
                "trade_executed": trade_result is not None,
                "trade_result": trade_result,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in trading cycle: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    async def get_trade_history(self, user_id: str = None, bot_id: str = None, limit: int = 100) -> List[Dict]:
        """
        Obtener historial de trades del bot
        
        Args:
            user_id: Filtrar por usuario
            bot_id: Filtrar por bot
            limit: Número máximo de trades a retornar
        
        Returns:
            Lista de trades
        """
        try:
            query = {}
            if user_id:
                query['user_id'] = user_id
            if bot_id:
                query['bot_id'] = bot_id
            
            trades = await self.db.aegis_trades.find(
                query,
                {"_id": 0}
            ).sort("timestamp", -1).limit(limit).to_list(limit)
            
            return trades
            
        except Exception as e:
            logger.error(f"Error fetching trade history: {e}")
            return []
    
    async def get_bot_statistics(self, user_id: str = None, bot_id: str = None) -> Dict:
        """
        Obtener estadísticas del bot
        
        Returns:
            Dict con estadísticas de trading
        """
        try:
            trades = await self.get_trade_history(user_id, bot_id, limit=1000)
            
            if not trades:
                return {
                    "total_trades": 0,
                    "buy_trades": 0,
                    "sell_trades": 0,
                    "total_volume": 0.0
                }
            
            buy_trades = [t for t in trades if t['action'] == 'buy']
            sell_trades = [t for t in trades if t['action'] == 'sell']
            
            total_volume = sum(t['amount'] * t['price'] for t in trades)
            
            return {
                "total_trades": len(trades),
                "buy_trades": len(buy_trades),
                "sell_trades": len(sell_trades),
                "total_volume": total_volume,
                "last_trade": trades[0] if trades else None
            }
            
        except Exception as e:
            logger.error(f"Error calculating statistics: {e}")
            return {}
