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
    
    def _load_advanced_indicators(self) -> Dict:
        """Cargar indicadores técnicos avanzados (de TA-Lib, Pandas-TA, etc.)"""
        return {
            "Ichimoku_Cloud": {
                "name": "Ichimoku Cloud",
                "purpose": "Sistema completo de trading japonés con soporte/resistencia dinámica",
                "components": {
                    "Tenkan-sen": "Media de 9 períodos - Línea de conversión",
                    "Kijun-sen": "Media de 26 períodos - Línea base",
                    "Senkou Span A": "Promedio Tenkan/Kijun proyectado 26 períodos adelante",
                    "Senkou Span B": "Media de 52 períodos proyectada 26 adelante",
                    "Chikou Span": "Precio actual proyectado 26 períodos atrás"
                },
                "signals": {
                    "Precio sobre nube": "Tendencia alcista fuerte",
                    "Precio bajo nube": "Tendencia bajista fuerte",
                    "Precio en nube": "Consolidación - esperar",
                    "TK cross alcista": "Tenkan cruza arriba de Kijun - COMPRA",
                    "TK cross bajista": "Tenkan cruza abajo de Kijun - VENTA"
                },
                "best_for": ["Swing Trading", "Position Trading"],
                "timeframes": ["4h", "1d"],
                "explanation": "Ichimoku es un sistema completo que muestra soporte/resistencia, momentum y dirección de tendencia en un solo gráfico. La 'nube' actúa como zona de soporte/resistencia dinámica."
            },
            "ADX": {
                "name": "Average Directional Index",
                "purpose": "Medir fuerza de tendencia (no dirección)",
                "signals": {
                    "ADX < 20": "No hay tendencia - mercado lateral",
                    "ADX 20-25": "Tendencia débil emergiendo",
                    "ADX 25-50": "Tendencia fuerte",
                    "ADX > 50": "Tendencia muy fuerte (posible agotamiento)",
                    "+DI > -DI": "Tendencia alcista",
                    "-DI > +DI": "Tendencia bajista"
                },
                "best_for": ["Trend Following", "Filtro de señales"],
                "explanation": "ADX NO indica dirección, solo fuerza. Úsalo con otros indicadores para filtrar señales en mercados laterales."
            },
            "Parabolic_SAR": {
                "name": "Parabolic Stop and Reverse",
                "purpose": "Trailing stop loss dinámico y señales de reversión",
                "signals": {
                    "Puntos debajo del precio": "Tendencia alcista - mantener LONG",
                    "Puntos arriba del precio": "Tendencia bajista - mantener SHORT",
                    "SAR flip": "Reversión de tendencia - cambiar posición"
                },
                "best_for": ["Trend Following", "Trailing stops"],
                "explanation": "SAR acelera conforme la tendencia avanza. Excelente para trailing stops pero da muchas señales falsas en laterales."
            },
            "VWAP": {
                "name": "Volume Weighted Average Price",
                "purpose": "Precio promedio ponderado por volumen - nivel institucional",
                "signals": {
                    "Precio > VWAP": "Compradores controlan - sesgo alcista",
                    "Precio < VWAP": "Vendedores controlan - sesgo bajista",
                    "Rebote en VWAP": "Zona de soporte/resistencia fuerte",
                    "Volumen alto en VWAP": "Nivel de interés institucional"
                },
                "best_for": ["Day Trading", "Scalping", "Trading institucional"],
                "timeframes": ["1m", "5m", "15m", "intradía"],
                "explanation": "VWAP es usado por instituciones para medir calidad de ejecución. Rebotes en VWAP son señales potentes."
            },
            "OBV": {
                "name": "On Balance Volume",
                "purpose": "Acumulación/distribución institucional",
                "signals": {
                    "OBV sube + precio sube": "Confirmación alcista fuerte",
                    "OBV baja + precio baja": "Confirmación bajista fuerte",
                    "OBV sube + precio lateral": "Acumulación - probable ruptura alcista",
                    "OBV baja + precio lateral": "Distribución - probable ruptura bajista",
                    "Divergencia": "Precio nuevo high pero OBV no - reversión probable"
                },
                "best_for": ["Confirmación de tendencia", "Detectar acumulación"],
                "explanation": "OBV rastrea flujo de dinero inteligente. Divergencias con precio son señales muy poderosas."
            },
            "Stochastic": {
                "name": "Stochastic Oscillator",
                "purpose": "Momentum y sobrecompra/sobreventa",
                "signals": {
                    "%K < 20": "Sobreventa - posible COMPRA",
                    "%K > 80": "Sobrecompra - posible VENTA",
                    "%K cruza %D alcista": "Señal de COMPRA",
                    "%K cruza %D bajista": "Señal de VENTA",
                    "Divergencia alcista": "Precio baja pero Stoch sube - COMPRA",
                    "Divergencia bajista": "Precio sube pero Stoch baja - VENTA"
                },
                "best_for": ["Swing Trading", "Reversiones"],
                "parameters": "14 períodos (estándar), 3,3 (suavizado)",
                "explanation": "Stochastic compara precio de cierre con rango de precios. Excelente para timing de entradas en niveles extremos."
            },
            "Fibonacci": {
                "name": "Fibonacci Retracements",
                "purpose": "Niveles de soporte/resistencia basados en proporción áurea",
                "levels": {
                    "23.6%": "Retroceso menor - tendencia muy fuerte",
                    "38.2%": "Retroceso moderado - nivel común",
                    "50.0%": "Mitad del movimiento - psicológico",
                    "61.8%": "Nivel dorado - soporte/resistencia fuerte",
                    "78.6%": "Retroceso profundo - última defensa de tendencia"
                },
                "signals": {
                    "Rebote en 38.2% o 61.8%": "Continuación de tendencia probable",
                    "Ruptura de 78.6%": "Tendencia rota - posible reversión",
                    "Confluencia con EMA": "Nivel MUY fuerte"
                },
                "best_for": ["Swing Trading", "Identificar niveles de entrada"],
                "explanation": "Fibonacci se auto-cumple porque muchos traders lo usan. Niveles 38.2% y 61.8% son los más respetados."
            },
            "ATR": {
                "name": "Average True Range",
                "purpose": "Medir volatilidad para ajustar stops y objetivos",
                "uses": {
                    "Stop Loss": "1.5x - 2x ATR desde entrada",
                    "Take Profit": "2x - 3x ATR para ratio 2:1",
                    "Position Sizing": "Menor ATR = posición mayor, Mayor ATR = posición menor",
                    "Filtro de breakout": "Breakout con ATR alto = más confiable"
                },
                "signals": {
                    "ATR creciente": "Volatilidad aumenta - tendencia fuerte o pánico",
                    "ATR decreciente": "Volatilidad baja - consolidación",
                    "ATR muy bajo": "Compresión - explosión próxima"
                },
                "best_for": ["Gestión de riesgo", "Ajuste dinámico de stops"],
                "explanation": "ATR no da señales de compra/venta directas. Úsalo para dimensionar riesgo correctamente."
            },
            "CCI": {
                "name": "Commodity Channel Index",
                "purpose": "Detectar sobrecompra/sobreventa y ciclos de mercado",
                "signals": {
                    "CCI > +100": "Sobrecompra - posible corrección",
                    "CCI < -100": "Sobreventa - posible rebote",
                    "CCI cruza 0 alcista": "Momentum positivo",
                    "CCI cruza 0 bajista": "Momentum negativo",
                    "Divergencia": "Señal de reversión potente"
                },
                "best_for": ["Trading de ciclos", "Commodities", "Crypto"],
                "explanation": "CCI mide desviación del precio respecto a su media. Originalmente para commodities pero funciona en todos los mercados."
            },
            "Williams_R": {
                "name": "Williams %R",
                "purpose": "Momentum y timing de reversiones",
                "signals": {
                    "%R > -20": "Sobrecompra extrema",
                    "%R < -80": "Sobreventa extrema",
                    "Salida de zona -80": "Posible inicio de rally",
                    "Entrada a zona -20": "Posible inicio de corrección"
                },
                "best_for": ["Timing de entradas", "Scalping"],
                "explanation": "Similar a Stochastic pero más sensible. Útil para timing preciso pero genera más señales falsas."
            }
        }
    
    def _load_market_conditions(self) -> Dict:
        """Cargar análisis de condiciones de mercado"""
        return {
            "trending_market": {
                "characteristics": [
                    "Precio hace HH y HL (alcista) o LH y LL (bajista)",
                    "ADX > 25",
                    "Precio alejado de medias móviles",
                    "Momentum fuerte (RSI sostenido >50 o <50)"
                ],
                "best_strategies": ["Trend Following", "Momentum", "Breakout"],
                "indicators_to_use": ["EMA", "MACD", "ADX", "Parabolic SAR"],
                "avoid": ["Mean Reversion", "Oscillator overbought/oversold"],
                "explanation": "En tendencia fuerte, las señales de sobreventa/sobrecompra NO funcionan. Sigue la tendencia hasta que ADX baje o aparezca divergencia."
            },
            "ranging_market": {
                "characteristics": [
                    "Precio oscila entre soporte y resistencia",
                    "ADX < 20",
                    "Medias móviles planas o entrelazadas",
                    "Múltiples rechazos en niveles"
                ],
                "best_strategies": ["Mean Reversion", "Range Trading", "Scalping"],
                "indicators_to_use": ["RSI", "Stochastic", "Bollinger Bands", "Support/Resistance"],
                "avoid": ["Trend Following", "Breakout prematuro"],
                "explanation": "En mercados laterales, compra soporte y vende resistencia. Espera confirmación de breakout antes de seguir tendencia."
            },
            "volatile_market": {
                "characteristics": [
                    "ATR creciente rápido",
                    "Velas grandes con mechas",
                    "Gaps frecuentes",
                    "Noticias o eventos"
                ],
                "best_strategies": ["Breakout", "Momentum extremo", "News trading"],
                "indicators_to_use": ["ATR", "Bollinger Bands expansion", "Volume"],
                "risk_management": [
                    "Reducir tamaño de posición 50%",
                    "Ampliar stops (2x ATR)",
                    "Tomar ganancias más rápido",
                    "Evitar if inexperienced"
                ],
                "explanation": "Alta volatilidad = mayor riesgo. Stops muy ajustados se barrerán. Respeta el ATR."
            },
            "low_volatility": {
                "characteristics": [
                    "ATR decreciendo",
                    "Velas pequeñas",
                    "Bollinger Bands comprimiéndose",
                    "Volumen bajo"
                ],
                "best_strategies": ["Esperar", "Prepararse para breakout", "Scalping micro"],
                "warning": "Compresión de volatilidad SIEMPRE precede expansión",
                "setup": "Posicionarse ANTES del breakout cuando Bollinger Bands están más estrechas",
                "explanation": "Baja volatilidad es temporal. Prepárate para explosión en cualquier dirección."
            },
            "bull_market": {
                "characteristics": [
                    "Tendencia alcista de largo plazo",
                    "Higher highs, higher lows en timeframes altos",
                    "Correcciones compradas rápidamente",
                    "Volumen aumenta en subidas"
                ],
                "best_strategies": ["Buy the dip", "Trend Following alcista", "Holding"],
                "psychology": "Optimismo general",
                "tip": "Compra correcciones al 38.2% o 50% Fibonacci, no vendas en sobrecompra",
                "explanation": "En bull market, 'sobrecomprado puede estarlo más'. No pelear la tendencia."
            },
            "bear_market": {
                "characteristics": [
                    "Tendencia bajista de largo plazo",
                    "Lower highs, lower lows",
                    "Rallies vendidos rápidamente",
                    "Volumen aumenta en caídas"
                ],
                "best_strategies": ["Short selling", "Cash", "Sell rallies"],
                "psychology": "Pesimismo y miedo",
                "tip": "Vende rallies al 38.2% o 50% Fibonacci, no compres en sobreventa",
                "explanation": "En bear market, 'sobrevendido puede venderse más'. Espera capitulación final."
            }
        }
    
    def _load_candlestick_patterns(self) -> Dict:
        """Cargar patrones de velas japonesas"""
        return {
            "Doji": {
                "appearance": "Cuerpo muy pequeño, mechas largas",
                "meaning": "Indecisión - compradores y vendedores equilibrados",
                "context": "En tendencia: posible reversión. En lateral: continuación",
                "reliability": "Media - necesita confirmación",
                "action": "Esperar vela siguiente para confirmar"
            },
            "Hammer": {
                "appearance": "Cuerpo pequeño arriba, mecha inferior larga (2x cuerpo)",
                "meaning": "Rechazo de precios bajos - presión compradora",
                "context": "En tendencia bajista: reversión alcista",
                "reliability": "Alta si aparece en soporte",
                "action": "COMPRA si siguiente vela cierra arriba del hammer"
            },
            "Shooting_Star": {
                "appearance": "Cuerpo pequeño abajo, mecha superior larga",
                "meaning": "Rechazo de precios altos - presión vendedora",
                "context": "En tendencia alcista: reversión bajista",
                "reliability": "Alta si aparece en resistencia",
                "action": "VENTA si siguiente vela cierra abajo de shooting star"
            },
            "Engulfing_Alcista": {
                "appearance": "Vela verde grande que envuelve completamente vela roja anterior",
                "meaning": "Cambio de poder a compradores",
                "context": "En tendencia bajista o soporte",
                "reliability": "Muy alta",
                "action": "COMPRA fuerte - uno de los patrones más confiables"
            },
            "Engulfing_Bajista": {
                "appearance": "Vela roja grande que envuelve completamente vela verde anterior",
                "meaning": "Cambio de poder a vendedores",
                "context": "En tendencia alcista o resistencia",
                "reliability": "Muy alta",
                "action": "VENTA fuerte"
            },
            "Morning_Star": {
                "appearance": "3 velas: roja grande, doji/pequeña, verde grande",
                "meaning": "Reversión alcista mayor",
                "context": "Al final de tendencia bajista",
                "reliability": "Muy alta - patrón de reversión premium",
                "action": "COMPRA agresiva con stop bajo el mínimo"
            },
            "Evening_Star": {
                "appearance": "3 velas: verde grande, doji/pequeña, roja grande",
                "meaning": "Reversión bajista mayor",
                "context": "Al final de tendencia alcista",
                "reliability": "Muy alta",
                "action": "VENTA agresiva con stop sobre el máximo"
            },
            "Three_White_Soldiers": {
                "appearance": "3 velas verdes consecutivas con cierres ascendentes",
                "meaning": "Presión compradora fuerte y sostenida",
                "context": "Inicio o continuación de tendencia alcista",
                "reliability": "Alta",
                "action": "COMPRA - momentum alcista establecido"
            },
            "Three_Black_Crows": {
                "appearance": "3 velas rojas consecutivas con cierres descendentes",
                "meaning": "Presión vendedora fuerte y sostenida",
                "context": "Inicio o continuación de tendencia bajista",
                "reliability": "Alta",
                "action": "VENTA - momentum bajista establecido"
            }
        }
    
    def _load_institutional_strategies(self) -> Dict:
        """Cargar estrategias institucionales y cuantitativas"""
        return {
            "momentum_strategy": {
                "name": "Momentum Trading",
                "origin": "Jegadeesh and Titman (1993)",
                "concept": "Activos con buen desempeño reciente tienden a continuar",
                "implementation": "Comprar ganadores de 3-12 meses, vender perdedores",
                "timeframe": "Medio plazo (semanas a meses)",
                "win_rate": "55-65%",
                "edge": "Behavioral finance - herding, underreaction",
                "risk": "Reversión súbita en cambios de régimen",
                "indicator_combo": "ROC + RSI + Volume"
            },
            "mean_reversion": {
                "name": "Mean Reversion",
                "origin": "Estadística básica",
                "concept": "Precios tienden a revertir a su media",
                "implementation": "Comprar sobreventa extrema, vender sobrecompra extrema",
                "timeframe": "Corto plazo (horas a días)",
                "win_rate": "60-70%",
                "edge": "Overreaction, profit taking",
                "risk": "No funciona en tendencias fuertes",
                "indicator_combo": "Bollinger Bands + RSI + Stochastic"
            },
            "pairs_trading": {
                "name": "Statistical Arbitrage (Pairs Trading)",
                "origin": "Morgan Stanley 1980s",
                "concept": "Explotar desviaciones de relación histórica entre activos correlacionados",
                "implementation": "Long underperformer, Short outperformer",
                "timeframe": "Corto-medio plazo",
                "win_rate": "65-75%",
                "edge": "Market neutral, baja correlación con mercado",
                "risk": "Correlación puede romperse permanentemente",
                "example": "BTC/ETH, Gold/Silver"
            },
            "breakout_volatility": {
                "name": "Volatility Breakout",
                "origin": "Turtle Traders",
                "concept": "Entrar en breakout de rango con volatilidad comprimida",
                "implementation": "Comprar breakout de máximo 20-días con ATR bajo",
                "timeframe": "Medio plazo",
                "win_rate": "40-50%",
                "edge": "Captura tendencias mayores con R:R alto",
                "risk": "Muchas señales falsas",
                "indicator_combo": "Donchian Channels + ATR + Volume"
            },
            "market_microstructure": {
                "name": "Order Flow / Market Microstructure",
                "origin": "HFT firms",
                "concept": "Explotar desequilibrios de oferta/demanda a corto plazo",
                "implementation": "Analizar order book, detectar grandes órdenes institucionales",
                "timeframe": "Ultra corto (segundos a minutos)",
                "win_rate": "52-58%",
                "edge": "Velocidad, información de flujo",
                "risk": "Requiere latencia ultra baja",
                "indicators": "VWAP, Order book imbalance, Tape reading"
            },
            "carry_trade": {
                "name": "Carry Trade",
                "origin": "Macro hedge funds",
                "concept": "Ganar diferencial de tasa de interés/funding",
                "implementation": "Long high yield, Short low yield",
                "timeframe": "Largo plazo (meses a años)",
                "win_rate": "60-70%",
                "edge": "Earn while waiting",
                "risk": "Unwinding violento en crisis",
                "crypto_version": "Staking yields, DeFi yields"
            }
        }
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
    
    async def analyze_market_and_recommend(
        self,
        ohlcv_data: List,
        symbol: str,
        timeframe: str,
        user_id: str
    ) -> str:
        """
        Analizar mercado en tiempo real y dar recomendación con razonamiento profundo
        """
        try:
            from clawdbot.analyzer import MarketAnalyzer
            
            analyzer = MarketAnalyzer(self.db)
            analysis = await analyzer.analyze_market_realtime(ohlcv_data, symbol, timeframe)
            
            if 'error' in analysis:
                return f"Error en análisis: {analysis['error']}"
            
            # Generar respuesta con razonamiento profundo
            response = f"📊 **ANÁLISIS PROFUNDO DE {symbol} ({timeframe})**\n\n"
            
            # Condición de mercado
            market_cond = analysis['market_condition']
            response += f"🌍 **Condición de Mercado**: {market_cond}\n"
            
            if market_cond in self.knowledge_base['market_conditions']:
                cond_info = self.knowledge_base['market_conditions'][market_cond]
                response += f"• {cond_info.get('explanation', '')}\n\n"
            
            # Tendencia
            trend = analysis['trend']
            response += f"📈 **Tendencia**: {trend['direction']} (Fuerza: {trend['strength']})\n"
            response += f"• Precio vs EMA20: {'Arriba ✅' if trend['above_ema20'] else 'Abajo ❌'}\n"
            response += f"• Precio vs EMA50: {'Arriba ✅' if trend['above_ema50'] else 'Abajo ❌'}\n"
            response += f"• Precio vs EMA200: {'Arriba ✅' if trend['above_ema200'] else 'Abajo ❌'}\n\n"
            
            # Momentum
            momentum = analysis['momentum']
            response += f"⚡ **Momentum**: {momentum['overall']}\n"
            response += f"• RSI: {momentum['rsi']:.1f} ({momentum['rsi_signal']})\n"
            response += f"• MACD: {momentum['macd_signal']}\n"
            response += f"• Stochastic: {momentum['stoch_signal']}\n\n"
            
            # Volatilidad
            volatility = analysis['volatility']
            response += f"📊 **Volatilidad**: {volatility['level']}\n"
            response += f"• ATR: {volatility['atr_percentage']:.2f}% del precio\n"
            response += f"• Bollinger Width: {volatility['bb_width']:.4f}\n\n"
            
            # Volumen
            volume = analysis['volume']
            response += f"📦 **Volumen**: {volume['signal']} (Ratio: {volume['ratio']:.2f}x)\n\n"
            
            # Patrones de velas
            patterns = analysis.get('candlestick_patterns', [])
            if patterns:
                response += f"🕯️ **Patrones Detectados**: {', '.join(patterns)}\n"
                for pattern in patterns:
                    if pattern in self.knowledge_base['candlestick_patterns']:
                        pattern_info = self.knowledge_base['candlestick_patterns'][pattern]
                        response += f"• {pattern}: {pattern_info['meaning']}\n"
                response += "\n"
            
            # Señal final
            signal = analysis['signal']
            response += f"🎯 **RECOMENDACIÓN**: {signal['action']}\n"
            response += f"📊 **Confianza**: {signal['confidence']*100:.0f}%\n"
            response += f"📝 **Score**: {signal['score']:.1f}\n\n"
            
            response += f"💡 **Razonamiento**:\n"
            for reason in signal['reasoning']:
                response += f"  • {reason}\n"
            
            # Estrategia recomendada
            response += f"\n📚 **Estrategia Recomendada**:\n"
            if market_cond in self.knowledge_base['market_conditions']:
                cond = self.knowledge_base['market_conditions'][market_cond]
                best_strategies = cond.get('best_strategies', [])
                response += f"• Para esta condición: {', '.join(best_strategies)}\n"
                response += f"• Indicadores clave: {', '.join(cond.get('indicators_to_use', []))}\n"
                if 'avoid' in cond:
                    response += f"• Evitar: {', '.join(cond['avoid'])}\n"
            
            # Gestión de riesgo
            response += f"\n🛡️ **Gestión de Riesgo**:\n"
            atr = analysis['indicators']['atr']
            price = analysis['indicators']['current_price']
            stop_loss = price - (atr * 2)
            take_profit = price + (atr * 3)
            
            if signal['action'] in ['BUY', 'STRONG_BUY']:
                response += f"• Stop Loss sugerido: ${stop_loss:.2f} (2x ATR)\n"
                response += f"• Take Profit sugerido: ${take_profit:.2f} (3x ATR)\n"
                response += f"• Risk/Reward ratio: 1:1.5\n"
            
            if volatility['level'] == 'high':
                response += f"• ⚠️ ALTA VOLATILIDAD: Reducir tamaño de posición 50%\n"
            
            response += f"\n⏰ **Análisis realizado**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC"
            
            # Guardar análisis para aprendizaje
            self.learning_stats['total_analyses'] += 1
            
            return response
            
        except Exception as e:
            logger.error(f"Error in market analysis: {e}")
            return f"Error realizando análisis: {str(e)}"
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
