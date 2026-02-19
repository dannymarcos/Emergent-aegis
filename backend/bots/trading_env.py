"""
Trading Environment para entrenar con RL usando FinRL y Stable-Baselines3
Diseñado para trabajar con datos de exchanges reales y comisiones
"""
import gymnasium as gym
from gymnasium import spaces
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class CryptoTradingEnv(gym.Env):
    """
    Entorno de trading de criptomonedas para Reinforcement Learning
    Compatible con Stable-Baselines3
    """
    
    metadata = {'render_modes': ['human']}
    
    def __init__(
        self,
        df: pd.DataFrame,
        initial_balance: float = 10000.0,
        commission: float = 0.001,  # 0.1% comisión
        max_steps: int = None,
        features: List[str] = None,
        price_column: str = 'close'
    ):
        """
        Args:
            df: DataFrame con datos OHLCV y features calculados
            initial_balance: Balance inicial en USDT
            commission: Comisión del exchange (ej: 0.001 = 0.1%)
            max_steps: Máximo de steps por episodio
            features: Lista de columnas a usar como features
            price_column: Columna del precio actual
        """
        super().__init__()
        
        self.df = df.reset_index(drop=True)
        self.initial_balance = initial_balance
        self.commission = commission
        self.max_steps = max_steps or len(df)
        self.price_column = price_column
        
        # Features a usar (si no se especifican, usar todas excepto timestamp)
        if features is None:
            self.features = [col for col in df.columns if col not in ['timestamp', 'time']]
        else:
            self.features = features
        
        # Definir espacios de acción y observación
        # Acción: 0 = Hold, 1 = Buy, 2 = Sell
        self.action_space = spaces.Discrete(3)
        
        # Observación: features + balance + holdings
        n_features = len(self.features) + 2  # +2 para balance y holdings
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(n_features,),
            dtype=np.float32
        )
        
        # Estado del trading
        self.current_step = 0
        self.balance = initial_balance
        self.holdings = 0.0  # Cantidad de crypto que tenemos
        self.total_profit = 0.0
        self.trades = []
        
        # Para estadísticas
        self.episode_rewards = []
        self.episode_profits = []
    
    def reset(self, seed=None, options=None):
        """Reset el entorno al estado inicial"""
        super().reset(seed=seed)
        
        self.current_step = 0
        self.balance = self.initial_balance
        self.holdings = 0.0
        self.total_profit = 0.0
        self.trades = []
        
        return self._get_observation(), {}
    
    def _get_observation(self) -> np.ndarray:
        """Obtener observación actual del entorno"""
        # Features del mercado
        row = self.df.iloc[self.current_step]
        features = row[self.features].values.astype(np.float32)
        
        # Normalizar balance y holdings
        normalized_balance = self.balance / self.initial_balance
        current_price = row[self.price_column]
        normalized_holdings = (self.holdings * current_price) / self.initial_balance if current_price > 0 else 0
        
        # Combinar todo
        observation = np.concatenate([
            features,
            [normalized_balance, normalized_holdings]
        ]).astype(np.float32)
        
        return observation
    
    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, Dict]:
        """
        Ejecutar una acción en el entorno
        
        Args:
            action: 0 = Hold, 1 = Buy, 2 = Sell
        
        Returns:
            observation, reward, terminated, truncated, info
        """
        # Obtener precio actual
        current_price = self.df.iloc[self.current_step][self.price_column]
        
        # Ejecutar acción
        reward = 0.0
        action_name = ['hold', 'buy', 'sell'][action]
        
        if action == 1:  # Buy
            if self.balance > 0:
                # Comprar con todo el balance disponible
                amount = self.balance / current_price
                commission_paid = self.balance * self.commission
                amount_after_commission = (self.balance - commission_paid) / current_price
                
                self.holdings += amount_after_commission
                self.balance = 0
                
                self.trades.append({
                    'step': self.current_step,
                    'action': 'buy',
                    'price': current_price,
                    'amount': amount_after_commission,
                    'commission': commission_paid
                })
                
                # Penalizar ligeramente por hacer trade (para evitar overtrading)
                reward -= 0.01
                
        elif action == 2:  # Sell
            if self.holdings > 0:
                # Vender todas las holdings
                sell_value = self.holdings * current_price
                commission_paid = sell_value * self.commission
                final_value = sell_value - commission_paid
                
                # Calcular profit
                if len(self.trades) > 0 and self.trades[-1]['action'] == 'buy':
                    buy_price = self.trades[-1]['price']
                    profit_pct = ((current_price - buy_price) / buy_price) - (2 * self.commission)
                    reward = profit_pct * 10  # Amplificar reward basado en profit
                
                self.balance = final_value
                self.holdings = 0
                
                self.trades.append({
                    'step': self.current_step,
                    'action': 'sell',
                    'price': current_price,
                    'amount': self.holdings,
                    'commission': commission_paid
                })
        
        # Calcular portfolio value total
        portfolio_value = self.balance + (self.holdings * current_price)
        self.total_profit = portfolio_value - self.initial_balance
        
        # Reward basado en el cambio de portfolio value
        reward += (portfolio_value / self.initial_balance - 1) * 0.1
        
        # Avanzar step
        self.current_step += 1
        
        # Check si terminó el episodio
        terminated = self.current_step >= len(self.df) - 1
        truncated = self.current_step >= self.max_steps
        
        # Info adicional
        info = {
            'step': self.current_step,
            'action': action_name,
            'balance': self.balance,
            'holdings': self.holdings,
            'portfolio_value': portfolio_value,
            'total_profit': self.total_profit,
            'total_trades': len(self.trades)
        }
        
        if terminated or truncated:
            self.episode_rewards.append(reward)
            self.episode_profits.append(self.total_profit)
            info['episode'] = {
                'total_profit': self.total_profit,
                'total_trades': len(self.trades),
                'final_portfolio_value': portfolio_value,
                'return_pct': (portfolio_value / self.initial_balance - 1) * 100
            }
        
        return self._get_observation(), reward, terminated, truncated, info
    
    def render(self):
        """Render del estado actual"""
        portfolio_value = self.balance + (self.holdings * self.df.iloc[self.current_step][self.price_column])
        print(f"Step: {self.current_step}, Balance: ${self.balance:.2f}, "
              f"Holdings: {self.holdings:.6f}, Portfolio: ${portfolio_value:.2f}, "
              f"Profit: ${self.total_profit:.2f}")


def prepare_trading_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Preparar features técnicos para el entorno de trading
    
    Args:
        df: DataFrame con columnas OHLCV
    
    Returns:
        DataFrame con features adicionales
    """
    df = df.copy()
    
    # Convertir a float
    for col in ['open', 'high', 'low', 'close', 'volume']:
        if col in df.columns:
            df[col] = df[col].astype(float)
    
    # Price changes
    df['returns'] = df['close'].pct_change()
    df['log_returns'] = np.log(df['close'] / df['close'].shift(1))
    
    # Moving averages
    df['sma_7'] = df['close'].rolling(window=7).mean()
    df['sma_25'] = df['close'].rolling(window=25).mean()
    df['sma_99'] = df['close'].rolling(window=99).mean()
    
    # Exponential moving averages
    df['ema_7'] = df['close'].ewm(span=7, adjust=False).mean()
    df['ema_25'] = df['close'].ewm(span=25, adjust=False).mean()
    
    # RSI
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))
    
    # MACD
    exp1 = df['close'].ewm(span=12, adjust=False).mean()
    exp2 = df['close'].ewm(span=26, adjust=False).mean()
    df['macd'] = exp1 - exp2
    df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()
    df['macd_diff'] = df['macd'] - df['signal']
    
    # Bollinger Bands
    df['bb_middle'] = df['close'].rolling(window=20).mean()
    bb_std = df['close'].rolling(window=20).std()
    df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
    df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
    df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
    
    # Volume indicators
    df['volume_ma'] = df['volume'].rolling(window=20).mean()
    df['volume_ratio'] = df['volume'] / df['volume_ma']
    
    # Price momentum
    df['momentum'] = df['close'] - df['close'].shift(10)
    df['rate_of_change'] = df['close'].pct_change(periods=10)
    
    # Volatility
    df['volatility'] = df['returns'].rolling(window=20).std()
    
    # High-Low range
    df['hl_pct'] = (df['high'] - df['low']) / df['close']
    
    # Drop NaN values
    df = df.dropna()
    
    # Normalize features (except price)
    feature_cols = [col for col in df.columns if col not in ['timestamp', 'time', 'open', 'high', 'low', 'close', 'volume']]
    
    for col in feature_cols:
        # Z-score normalization
        mean = df[col].mean()
        std = df[col].std()
        if std > 0:
            df[f'{col}_norm'] = (df[col] - mean) / std
        else:
            df[f'{col}_norm'] = 0
    
    return df


def get_feature_columns() -> List[str]:
    """
    Obtener lista de columnas de features para el modelo
    """
    return [
        'returns', 'log_returns',
        'sma_7', 'sma_25', 'sma_99',
        'ema_7', 'ema_25',
        'rsi',
        'macd', 'signal', 'macd_diff',
        'bb_width',
        'volume_ratio',
        'momentum', 'rate_of_change',
        'volatility',
        'hl_pct'
    ]
