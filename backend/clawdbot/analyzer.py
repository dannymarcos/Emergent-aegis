"""
ClawdBot Análisis y Aprendizaje - Sistema de análisis de mercado en tiempo real
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

class MarketAnalyzer:
    """Analizador de mercado en tiempo real para ClawdBot"""
    
    def __init__(self, db):
        self.db = db
    
    async def analyze_market_realtime(
        self,
        ohlcv_data: List,
        symbol: str,
        timeframe: str
    ) -> Dict:
        """
        Análisis completo de mercado en tiempo real
        
        Returns:
            Dict con análisis completo: tendencia, momentum, volatilidad,
            señales, recomendación, confianza
        """
        try:
            # Convertir a DataFrame
            df = pd.DataFrame(
                ohlcv_data,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            df = df.astype({'open': float, 'high': float, 'low': float, 
                           'close': float, 'volume': float})
            
            # Calcular todos los indicadores
            indicators = self._calculate_all_indicators(df)
            
            # Detectar condición de mercado
            market_condition = self._detect_market_condition(df, indicators)
            
            # Detectar patrones de velas
            candlestick_patterns = self._detect_candlestick_patterns(df)
            
            # Análisis de tendencia multi-timeframe
            trend_analysis = self._analyze_trend(df, indicators)
            
            # Análisis de momentum
            momentum_analysis = self._analyze_momentum(indicators)
            
            # Análisis de volatilidad
            volatility_analysis = self._analyze_volatility(df, indicators)
            
            # Análisis de volumen
            volume_analysis = self._analyze_volume(df, indicators)
            
            # Generar señal final
            signal = self._generate_signal(
                trend_analysis,
                momentum_analysis,
                volatility_analysis,
                volume_analysis,
                market_condition,
                candlestick_patterns
            )
            
            # Guardar análisis en base de datos para aprendizaje
            await self._save_analysis(
                symbol, timeframe, signal, indicators, market_condition
            )
            
            return {
                "symbol": symbol,
                "timeframe": timeframe,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "market_condition": market_condition,
                "trend": trend_analysis,
                "momentum": momentum_analysis,
                "volatility": volatility_analysis,
                "volume": volume_analysis,
                "candlestick_patterns": candlestick_patterns,
                "indicators": indicators,
                "signal": signal,
                "confidence": signal['confidence'],
                "recommendation": signal['action'],
                "reasoning": signal['reasoning']
            }
            
        except Exception as e:
            logger.error(f"Error in market analysis: {e}")
            return {"error": str(e)}
    
    def _calculate_all_indicators(self, df: pd.DataFrame) -> Dict:
        """Calcular todos los indicadores técnicos"""
        try:
            import pandas_ta as ta
        except ImportError:
            logger.warning("pandas-ta not installed, using basic calculations")
            ta = None
        
        indicators = {}
        
        # Trend indicators
        df['ema_20'] = df['close'].ewm(span=20).mean()
        df['ema_50'] = df['close'].ewm(span=50).mean()
        df['ema_200'] = df['close'].ewm(span=200).mean()
        df['sma_200'] = df['close'].rolling(window=200).mean()
        
        indicators['ema_20'] = float(df['ema_20'].iloc[-1])
        indicators['ema_50'] = float(df['ema_50'].iloc[-1])
        indicators['ema_200'] = float(df['ema_200'].iloc[-1])
        indicators['current_price'] = float(df['close'].iloc[-1])
        
        # MACD
        exp1 = df['close'].ewm(span=12).mean()
        exp2 = df['close'].ewm(span=26).mean()
        df['macd'] = exp1 - exp2
        df['signal'] = df['macd'].ewm(span=9).mean()
        df['macd_hist'] = df['macd'] - df['signal']
        
        indicators['macd'] = float(df['macd'].iloc[-1])
        indicators['macd_signal'] = float(df['signal'].iloc[-1])
        indicators['macd_histogram'] = float(df['macd_hist'].iloc[-1])
        
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        indicators['rsi'] = float(df['rsi'].iloc[-1])
        
        # Bollinger Bands
        df['bb_middle'] = df['close'].rolling(window=20).mean()
        bb_std = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
        df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
        df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
        
        indicators['bb_upper'] = float(df['bb_upper'].iloc[-1])
        indicators['bb_middle'] = float(df['bb_middle'].iloc[-1])
        indicators['bb_lower'] = float(df['bb_lower'].iloc[-1])
        indicators['bb_width'] = float(df['bb_width'].iloc[-1])
        
        # ATR
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = np.max(ranges, axis=1)
        df['atr'] = true_range.rolling(14).mean()
        
        indicators['atr'] = float(df['atr'].iloc[-1])
        
        # Stochastic
        low_14 = df['low'].rolling(window=14).min()
        high_14 = df['high'].rolling(window=14).max()
        df['stoch_k'] = 100 * (df['close'] - low_14) / (high_14 - low_14)
        df['stoch_d'] = df['stoch_k'].rolling(window=3).mean()
        
        indicators['stoch_k'] = float(df['stoch_k'].iloc[-1])
        indicators['stoch_d'] = float(df['stoch_d'].iloc[-1])
        
        # ADX (simplified)
        indicators['price_change_pct'] = float((df['close'].iloc[-1] - df['close'].iloc[-20]) / df['close'].iloc[-20] * 100)
        
        # Volume
        df['volume_ma'] = df['volume'].rolling(window=20).mean()
        indicators['volume'] = float(df['volume'].iloc[-1])
        indicators['volume_ma'] = float(df['volume_ma'].iloc[-1])
        indicators['volume_ratio'] = float(df['volume'].iloc[-1] / df['volume_ma'].iloc[-1])
        
        return indicators
    
    def _detect_market_condition(self, df: pd.DataFrame, indicators: Dict) -> str:
        """Detectar condición actual del mercado"""
        price = indicators['current_price']
        ema_20 = indicators['ema_20']
        ema_50 = indicators['ema_50']
        bb_width = indicators['bb_width']
        atr = indicators['atr']
        
        # Trending up
        if price > ema_20 > ema_50 and indicators['price_change_pct'] > 5:
            return "trending_bullish"
        
        # Trending down
        elif price < ema_20 < ema_50 and indicators['price_change_pct'] < -5:
            return "trending_bearish"
        
        # High volatility
        elif bb_width > 0.1 or atr > price * 0.05:
            return "high_volatility"
        
        # Low volatility
        elif bb_width < 0.03:
            return "low_volatility"
        
        # Ranging
        else:
            return "ranging"
    
    def _detect_candlestick_patterns(self, df: pd.DataFrame) -> List[str]:
        """Detectar patrones de velas japonesas"""
        patterns = []
        
        if len(df) < 3:
            return patterns
        
        last = df.iloc[-1]
        prev = df.iloc[-2]
        prev2 = df.iloc[-3]
        
        body_last = abs(last['close'] - last['open'])
        body_prev = abs(prev['close'] - prev['open'])
        
        # Doji
        if body_last < (last['high'] - last['low']) * 0.1:
            patterns.append("Doji")
        
        # Hammer
        lower_wick = min(last['open'], last['close']) - last['low']
        upper_wick = last['high'] - max(last['open'], last['close'])
        if lower_wick > body_last * 2 and upper_wick < body_last:
            patterns.append("Hammer")
        
        # Shooting Star
        if upper_wick > body_last * 2 and lower_wick < body_last:
            patterns.append("Shooting_Star")
        
        # Engulfing Bullish
        if (prev['close'] < prev['open'] and  # prev is bearish
            last['close'] > last['open'] and  # last is bullish
            last['open'] < prev['close'] and
            last['close'] > prev['open']):
            patterns.append("Engulfing_Bullish")
        
        # Engulfing Bearish
        if (prev['close'] > prev['open'] and
            last['close'] < last['open'] and
            last['open'] > prev['close'] and
            last['close'] < prev['open']):
            patterns.append("Engulfing_Bearish")
        
        return patterns
    
    def _analyze_trend(self, df: pd.DataFrame, indicators: Dict) -> Dict:
        """Analizar tendencia"""
        price = indicators['current_price']
        ema_20 = indicators['ema_20']
        ema_50 = indicators['ema_50']
        ema_200 = indicators['ema_200']
        
        # Determine trend direction
        if price > ema_20 > ema_50 > ema_200:
            direction = "strong_bullish"
            strength = "strong"
        elif price > ema_20 > ema_50:
            direction = "bullish"
            strength = "medium"
        elif price < ema_20 < ema_50 < ema_200:
            direction = "strong_bearish"
            strength = "strong"
        elif price < ema_20 < ema_50:
            direction = "bearish"
            strength = "medium"
        else:
            direction = "neutral"
            strength = "weak"
        
        return {
            "direction": direction,
            "strength": strength,
            "above_ema20": price > ema_20,
            "above_ema50": price > ema_50,
            "above_ema200": price > ema_200
        }
    
    def _analyze_momentum(self, indicators: Dict) -> Dict:
        """Analizar momentum"""
        rsi = indicators['rsi']
        macd_hist = indicators['macd_histogram']
        stoch_k = indicators['stoch_k']
        
        # RSI analysis
        if rsi > 70:
            rsi_signal = "overbought"
        elif rsi < 30:
            rsi_signal = "oversold"
        elif rsi > 50:
            rsi_signal = "bullish"
        else:
            rsi_signal = "bearish"
        
        # MACD analysis
        macd_signal = "bullish" if macd_hist > 0 else "bearish"
        
        # Stochastic analysis
        if stoch_k > 80:
            stoch_signal = "overbought"
        elif stoch_k < 20:
            stoch_signal = "oversold"
        else:
            stoch_signal = "neutral"
        
        return {
            "rsi": rsi,
            "rsi_signal": rsi_signal,
            "macd_signal": macd_signal,
            "stoch_signal": stoch_signal,
            "overall": "bullish" if [rsi_signal, macd_signal, stoch_signal].count("bullish") >= 2 else "bearish"
        }
    
    def _analyze_volatility(self, df: pd.DataFrame, indicators: Dict) -> Dict:
        """Analizar volatilidad"""
        atr = indicators['atr']
        bb_width = indicators['bb_width']
        price = indicators['current_price']
        
        atr_pct = (atr / price) * 100
        
        if atr_pct > 5 or bb_width > 0.1:
            level = "high"
        elif atr_pct < 2 or bb_width < 0.03:
            level = "low"
        else:
            level = "normal"
        
        return {
            "level": level,
            "atr": atr,
            "atr_percentage": atr_pct,
            "bb_width": bb_width
        }
    
    def _analyze_volume(self, df: pd.DataFrame, indicators: Dict) -> Dict:
        """Analizar volumen"""
        volume_ratio = indicators['volume_ratio']
        
        if volume_ratio > 1.5:
            signal = "high"
        elif volume_ratio < 0.7:
            signal = "low"
        else:
            signal = "normal"
        
        return {
            "signal": signal,
            "ratio": volume_ratio,
            "current": indicators['volume'],
            "average": indicators['volume_ma']
        }
    
    def _generate_signal(
        self,
        trend: Dict,
        momentum: Dict,
        volatility: Dict,
        volume: Dict,
        market_condition: str,
        patterns: List[str]
    ) -> Dict:
        """Generar señal final basada en todos los análisis"""
        
        score = 0
        reasons = []
        
        # Trend scoring
        if trend['direction'] in ['strong_bullish', 'bullish']:
            score += 2
            reasons.append(f"Tendencia {trend['direction']}")
        elif trend['direction'] in ['strong_bearish', 'bearish']:
            score -= 2
            reasons.append(f"Tendencia {trend['direction']}")
        
        # Momentum scoring
        if momentum['overall'] == 'bullish':
            score += 1
            reasons.append("Momentum alcista")
        elif momentum['overall'] == 'bearish':
            score -= 1
            reasons.append("Momentum bajista")
        
        # RSI extremes
        if momentum['rsi_signal'] == 'oversold':
            score += 1
            reasons.append(f"RSI sobreventa ({momentum['rsi']:.1f})")
        elif momentum['rsi_signal'] == 'overbought':
            score -= 1
            reasons.append(f"RSI sobrecompra ({momentum['rsi']:.1f})")
        
        # Volume confirmation
        if volume['signal'] == 'high':
            score += 0.5 if score > 0 else -0.5
            reasons.append("Volumen alto confirma movimiento")
        
        # Candlestick patterns
        if 'Engulfing_Bullish' in patterns or 'Hammer' in patterns:
            score += 1
            reasons.append(f"Patrón alcista: {', '.join(patterns)}")
        elif 'Engulfing_Bearish' in patterns or 'Shooting_Star' in patterns:
            score -= 1
            reasons.append(f"Patrón bajista: {', '.join(patterns)}")
        
        # Market condition adjustment
        if market_condition == 'high_volatility':
            reasons.append("⚠️ Alta volatilidad - reducir tamaño")
        elif market_condition == 'low_volatility':
            reasons.append("💤 Baja volatilidad - esperar breakout")
        
        # Determine action and confidence
        if score >= 3:
            action = "STRONG_BUY"
            confidence = min(0.9, 0.6 + (score * 0.1))
        elif score >= 1.5:
            action = "BUY"
            confidence = min(0.8, 0.5 + (score * 0.1))
        elif score <= -3:
            action = "STRONG_SELL"
            confidence = min(0.9, 0.6 + (abs(score) * 0.1))
        elif score <= -1.5:
            action = "SELL"
            confidence = min(0.8, 0.5 + (abs(score) * 0.1))
        else:
            action = "HOLD"
            confidence = 0.5
        
        return {
            "action": action,
            "confidence": confidence,
            "score": score,
            "reasoning": reasons
        }
    
    async def _save_analysis(
        self,
        symbol: str,
        timeframe: str,
        signal: Dict,
        indicators: Dict,
        market_condition: str
    ):
        """Guardar análisis para aprendizaje futuro"""
        try:
            analysis_record = {
                "symbol": symbol,
                "timeframe": timeframe,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "signal": signal['action'],
                "confidence": signal['confidence'],
                "score": signal['score'],
                "market_condition": market_condition,
                "indicators": indicators,
                "reasoning": signal['reasoning']
            }
            
            await self.db.clawdbot_analyses.insert_one(analysis_record)
            
        except Exception as e:
            logger.error(f"Error saving analysis: {e}")


class ContinuousLearner:
    """Sistema de aprendizaje continuo para ClawdBot"""
    
    def __init__(self, db):
        self.db = db
    
    async def learn_from_trade(
        self,
        trade_id: str,
        entry_analysis: Dict,
        exit_price: float,
        profit_loss: float
    ):
        """Aprender de un trade completado"""
        try:
            # Determinar si fue exitoso
            was_successful = profit_loss > 0
            
            # Guardar resultado
            learning_record = {
                "trade_id": trade_id,
                "entry_analysis": entry_analysis,
                "exit_price": exit_price,
                "profit_loss": profit_loss,
                "was_successful": was_successful,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            await self.db.clawdbot_learning.insert_one(learning_record)
            
            # Actualizar estadísticas de estrategia
            strategy_used = entry_analysis.get('market_condition', 'unknown')
            await self._update_strategy_stats(strategy_used, was_successful, profit_loss)
            
        except Exception as e:
            logger.error(f"Error in learning from trade: {e}")
    
    async def _update_strategy_stats(
        self,
        strategy: str,
        was_successful: bool,
        profit_loss: float
    ):
        """Actualizar estadísticas de rendimiento de estrategia"""
        try:
            stats = await self.db.strategy_stats.find_one({"strategy": strategy})
            
            if not stats:
                stats = {
                    "strategy": strategy,
                    "total_trades": 0,
                    "successful_trades": 0,
                    "total_profit": 0.0,
                    "win_rate": 0.0
                }
            
            stats['total_trades'] += 1
            if was_successful:
                stats['successful_trades'] += 1
            stats['total_profit'] += profit_loss
            stats['win_rate'] = (stats['successful_trades'] / stats['total_trades']) * 100
            stats['updated_at'] = datetime.now(timezone.utc).isoformat()
            
            await self.db.strategy_stats.update_one(
                {"strategy": strategy},
                {"$set": stats},
                upsert=True
            )
            
        except Exception as e:
            logger.error(f"Error updating strategy stats: {e}")
    
    async def get_best_strategies(self, min_trades: int = 10) -> List[Dict]:
        """Obtener estrategias con mejor desempeño"""
        try:
            strategies = await self.db.strategy_stats.find(
                {"total_trades": {"$gte": min_trades}},
                {"_id": 0}
            ).sort("win_rate", -1).to_list(10)
            
            return strategies
            
        except Exception as e:
            logger.error(f"Error getting best strategies: {e}")
            return []
