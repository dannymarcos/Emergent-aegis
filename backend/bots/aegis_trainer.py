"""
Sistema de entrenamiento para bots de trading usando Stable-Baselines3
Incluye descarga de datos históricos, entrenamiento y validación
"""
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from stable_baselines3 import PPO, A2C, SAC, TD3, DQN
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from stable_baselines3.common.callbacks import EvalCallback, StopTrainingOnRewardThreshold
from stable_baselines3.common.monitor import Monitor

from trading_env import CryptoTradingEnv, prepare_trading_features, get_feature_columns

logger = logging.getLogger(__name__)

# Exchange commissions (trading fees)
EXCHANGE_COMMISSIONS = {
    'binance': 0.001,      # 0.1%
    'bybit': 0.001,        # 0.1%
    'okx': 0.0008,         # 0.08%
    'kucoin': 0.001,       # 0.1%
    'kraken': 0.0016,      # 0.16%
    'gateio': 0.002,       # 0.2%
    'mexc': 0.002,         # 0.2%
    'coinex': 0.002,       # 0.2%
    'bingx': 0.0005,       # 0.05%
    'bitget': 0.001,       # 0.1%
    'htx': 0.002,          # 0.2%
    'bitmart': 0.0025,     # 0.25%
}

class AegisTrainer:
    """
    Entrenador de bots Aegis usando Reinforcement Learning
    """
    
    def __init__(
        self,
        exchange_service,
        model_dir: str = "/app/backend/bots/trained_models"
    ):
        self.exchange_service = exchange_service
        self.model_dir = model_dir
        os.makedirs(model_dir, exist_ok=True)
        
        self.trained_models = {}
        self.training_history = []
    
    async def fetch_historical_data(
        self,
        exchange,
        symbol: str,
        timeframe: str,
        limit: int = 10000
    ) -> pd.DataFrame:
        """
        Obtener datos históricos del exchange
        
        Args:
            exchange: Instancia del exchange
            symbol: Par de trading (ej: BTC/USDT)
            timeframe: Timeframe (1m, 5m, 15m, 1h, etc.)
            limit: Número de velas a obtener
        
        Returns:
            DataFrame con datos OHLCV
        """
        try:
            logger.info(f"Fetching {limit} candles of {symbol} {timeframe}")
            
            ohlcv = await self.exchange_service.get_ohlcv(
                exchange, symbol, timeframe, limit=limit
            )
            
            df = pd.DataFrame(
                ohlcv,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            logger.info(f"Fetched {len(df)} candles from {df['timestamp'].min()} to {df['timestamp'].max()}")
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching historical data: {e}")
            raise
    
    def prepare_data(
        self,
        df: pd.DataFrame,
        train_split: float = 0.8
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Preparar datos para entrenamiento y validación
        
        Args:
            df: DataFrame con datos OHLCV
            train_split: Porcentaje de datos para entrenamiento
        
        Returns:
            (train_df, test_df)
        """
        # Preparar features
        df_with_features = prepare_trading_features(df)
        
        # Split train/test
        split_idx = int(len(df_with_features) * train_split)
        train_df = df_with_features.iloc[:split_idx].reset_index(drop=True)
        test_df = df_with_features.iloc[split_idx:].reset_index(drop=True)
        
        logger.info(f"Train data: {len(train_df)} samples, Test data: {len(test_df)} samples")
        
        return train_df, test_df
    
    def create_env(
        self,
        df: pd.DataFrame,
        commission: float = 0.001,
        initial_balance: float = 10000.0
    ) -> Monitor:
        """
        Crear entorno de trading
        
        Args:
            df: DataFrame con datos preparados
            commission: Comisión del exchange
            initial_balance: Balance inicial
        
        Returns:
            Entorno monitoreado
        """
        feature_cols = get_feature_columns()
        
        env = CryptoTradingEnv(
            df=df,
            initial_balance=initial_balance,
            commission=commission,
            features=feature_cols
        )
        
        # Wrap con Monitor para tracking
        monitored_env = Monitor(env)
        
        return monitored_env
    
    def train_agent(
        self,
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
        exchange_id: str,
        symbol: str,
        timeframe: str,
        algorithm: str = 'PPO',
        total_timesteps: int = 100000,
        learning_rate: float = 0.0003
    ) -> Tuple[object, Dict]:
        """
        Entrenar agente de RL
        
        Args:
            train_df: Datos de entrenamiento
            test_df: Datos de evaluación
            exchange_id: ID del exchange
            symbol: Par de trading
            timeframe: Timeframe usado
            algorithm: Algoritmo RL (PPO, A2C, SAC, TD3, DQN)
            total_timesteps: Steps totales de entrenamiento
            learning_rate: Learning rate
        
        Returns:
            (modelo_entrenado, estadísticas)
        """
        logger.info(f"Training {algorithm} agent for {symbol} {timeframe} on {exchange_id}")
        
        # Get commission for this exchange
        commission = EXCHANGE_COMMISSIONS.get(exchange_id, 0.001)
        
        # Create environments
        train_env = DummyVecEnv([lambda: self.create_env(train_df, commission)])
        train_env = VecNormalize(train_env, norm_obs=True, norm_reward=True)
        
        eval_env = DummyVecEnv([lambda: self.create_env(test_df, commission)])
        eval_env = VecNormalize(eval_env, norm_obs=True, norm_reward=True, training=False)
        
        # Create model
        algorithms = {
            'PPO': PPO,
            'A2C': A2C,
            'SAC': SAC,
            'TD3': TD3,
            'DQN': DQN
        }
        
        AlgoClass = algorithms.get(algorithm, PPO)
        
        # Model parameters
        model_kwargs = {
            'policy': 'MlpPolicy',
            'env': train_env,
            'learning_rate': learning_rate,
            'verbose': 1,
            'tensorboard_log': f"{self.model_dir}/tensorboard"
        }
        
        # SAC and TD3 need special handling (continuous action space)
        if algorithm in ['SAC', 'TD3']:
            logger.warning(f"{algorithm} requires continuous action space. Using PPO instead.")
            AlgoClass = PPO
        
        model = AlgoClass(**model_kwargs)
        
        # Callbacks
        eval_callback = EvalCallback(
            eval_env,
            best_model_save_path=f"{self.model_dir}/{exchange_id}_{symbol.replace('/', '_')}_{timeframe}",
            log_path=f"{self.model_dir}/logs",
            eval_freq=5000,
            deterministic=True,
            render=False
        )
        
        # Train
        logger.info(f"Starting training for {total_timesteps} timesteps...")
        model.learn(
            total_timesteps=total_timesteps,
            callback=eval_callback,
            progress_bar=True
        )
        
        # Save final model
        model_name = f"aegis_{exchange_id}_{symbol.replace('/', '_')}_{timeframe}_{algorithm}"
        model_path = os.path.join(self.model_dir, model_name)
        model.save(model_path)
        train_env.save(f"{model_path}_vecnormalize.pkl")
        
        logger.info(f"Model saved to {model_path}")
        
        # Training stats
        stats = {
            'exchange_id': exchange_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'algorithm': algorithm,
            'total_timesteps': total_timesteps,
            'commission': commission,
            'model_path': model_path,
            'trained_at': datetime.now().isoformat()
        }
        
        self.training_history.append(stats)
        self.trained_models[f"{exchange_id}_{timeframe}"] = model
        
        return model, stats
    
    async def train_multiple_timeframes(
        self,
        exchange,
        exchange_id: str,
        symbol: str,
        timeframes: List[str] = None,
        algorithm: str = 'PPO'
    ) -> Dict[str, Dict]:
        """
        Entrenar modelos para múltiples timeframes
        
        Args:
            exchange: Instancia del exchange
            exchange_id: ID del exchange
            symbol: Par de trading
            timeframes: Lista de timeframes (default: varios comunes)
            algorithm: Algoritmo RL a usar
        
        Returns:
            Dict con resultados por timeframe
        """
        if timeframes is None:
            timeframes = ['1m', '5m', '15m', '30m', '1h', '2h', '4h']
        
        results = {}
        
        for timeframe in timeframes:
            try:
                logger.info(f"\n{'='*50}")
                logger.info(f"Training for {timeframe}")
                logger.info(f"{'='*50}\n")
                
                # Fetch data
                df = await self.fetch_historical_data(
                    exchange, symbol, timeframe, limit=5000
                )
                
                # Prepare data
                train_df, test_df = self.prepare_data(df)
                
                # Train
                model, stats = self.train_agent(
                    train_df, test_df,
                    exchange_id, symbol, timeframe,
                    algorithm=algorithm,
                    total_timesteps=50000  # Reducido para rapidez
                )
                
                results[timeframe] = stats
                
                logger.info(f"✅ Completed training for {timeframe}")
                
            except Exception as e:
                logger.error(f"Error training {timeframe}: {e}")
                results[timeframe] = {'error': str(e)}
        
        return results
    
    def load_model(
        self,
        exchange_id: str,
        symbol: str,
        timeframe: str,
        algorithm: str = 'PPO'
    ) -> Optional[object]:
        """
        Cargar modelo entrenado
        
        Args:
            exchange_id: ID del exchange
            symbol: Par de trading
            timeframe: Timeframe
            algorithm: Algoritmo usado
        
        Returns:
            Modelo cargado o None
        """
        model_name = f"aegis_{exchange_id}_{symbol.replace('/', '_')}_{timeframe}_{algorithm}"
        model_path = os.path.join(self.model_dir, model_name)
        
        if not os.path.exists(f"{model_path}.zip"):
            logger.warning(f"Model not found: {model_path}")
            return None
        
        try:
            algorithms = {
                'PPO': PPO,
                'A2C': A2C,
                'DQN': DQN
            }
            
            AlgoClass = algorithms.get(algorithm, PPO)
            model = AlgoClass.load(model_path)
            
            logger.info(f"Model loaded from {model_path}")
            return model
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return None
    
    def predict_action(
        self,
        model,
        observation: np.ndarray
    ) -> Tuple[int, float]:
        """
        Predecir acción usando modelo entrenado
        
        Args:
            model: Modelo de SB3
            observation: Observación del entorno
        
        Returns:
            (acción, confianza)
        """
        action, _ = model.predict(observation, deterministic=True)
        
        # Para discrete action space
        if isinstance(action, (int, np.integer)):
            confidence = 0.8  # Placeholder
        else:
            action = int(action[0])
            confidence = 0.8
        
        return action, confidence
