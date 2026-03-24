import React, { useState, useEffect, useRef } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { createChart } from 'lightweight-charts';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Search, RefreshCw, Activity, TrendingUp } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const TradingPro = () => {
  const chartContainerRef = useRef(null);
  const chartRef = useRef(null);

  const [exchanges, setExchanges] = useState([]);
  const [selectedExchange, setSelectedExchange] = useState('');
  const [markets, setMarkets] = useState([]);
  const [filteredMarkets, setFilteredMarkets] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSymbol, setSelectedSymbol] = useState('BTC/USDT');
  const [balance, setBalance] = useState(null);
  const [marketMeta, setMarketMeta] = useState({ indicators: {}, ticker: {} });
  const [loading, setLoading] = useState(true);

  const [orderForm, setOrderForm] = useState({
    side: 'buy',
    type: 'market',
    amount: '',
    price: '',
    market_type: 'spot',
    leverage: 1,
    stop_loss: '',
    take_profit: ''
  });

  useEffect(() => {
    loadExchanges();
  }, []);

  useEffect(() => {
    if (selectedExchange) {
      loadMarkets();
      loadBalance();
    }
  }, [selectedExchange]);

  useEffect(() => {
    if (selectedExchange && selectedSymbol) {
      loadMarketData();
      const interval = setInterval(loadMarketData, 10000);
      return () => clearInterval(interval);
    }
  }, [selectedExchange, selectedSymbol]);

  useEffect(() => {
    if (markets.length > 0) {
      const filtered = markets.filter((m) => m.toLowerCase().includes(searchQuery.toLowerCase()));
      setFilteredMarkets(filtered.slice(0, 50));
    }
  }, [searchQuery, markets]);

  const loadExchanges = async () => {
    try {
      const response = await axios.get(`${API}/exchanges/keys`, { withCredentials: true });
      const connected = response.data.keys.filter((k) => k.is_connected);
      setExchanges(connected);
      if (connected.length > 0) {
        setSelectedExchange(connected[0].exchange_id);
      }
    } catch (error) {
      toast.error('Error al cargar exchanges');
    } finally {
      setLoading(false);
    }
  };

  const loadMarkets = async () => {
    try {
      const response = await axios.get(`${API}/exchanges/${selectedExchange}/markets`, { withCredentials: true });
      setMarkets(response.data.markets || []);
      setFilteredMarkets(response.data.markets?.slice(0, 50) || []);
    } catch (error) {
      console.error('Error loading markets:', error);
    }
  };

  const loadBalance = async () => {
    try {
      const response = await axios.get(`${API}/exchanges/${selectedExchange}/balance`, { withCredentials: true });
      setBalance(response.data);
    } catch (error) {
      console.error('Error loading balance:', error);
    }
  };

  const loadMarketData = async () => {
    try {
      const chartResponse = await axios.get(`${API}/market/chart/${selectedExchange}/${encodeURIComponent(selectedSymbol)}?timeframe=1h`, { withCredentials: true });
      if (chartResponse.data.data && chartResponse.data.data.length > 0) {
        updateChart(chartResponse.data.data);
      }
      setMarketMeta({
        indicators: chartResponse.data.indicators || {},
        ticker: chartResponse.data.ticker || {},
      });
    } catch (error) {
      console.error('Error loading market data:', error);
    }
  };

  const updateChart = (data) => {
    if (!chartContainerRef.current) return;

    if (!chartRef.current) {
      const chart = createChart(chartContainerRef.current, {
        width: chartContainerRef.current.clientWidth,
        height: 600,
        layout: { background: { color: '#121212' }, textColor: '#A1A1AA' },
        grid: { vertLines: { color: '#1E1E1E' }, horzLines: { color: '#1E1E1E' } },
        crosshair: { mode: 1 },
        rightPriceScale: { borderColor: '#27272A' },
        timeScale: { borderColor: '#27272A', timeVisible: true },
      });

      const candlestickSeries = chart.addCandlestickSeries({
        upColor: '#00FF88',
        downColor: '#FF3B30',
        borderVisible: false,
        wickUpColor: '#00FF88',
        wickDownColor: '#FF3B30',
      });

      chartRef.current = { chart, series: candlestickSeries };
      const handleResize = () => chart.applyOptions({ width: chartContainerRef.current.clientWidth });
      window.addEventListener('resize', handleResize);
    }

    const chartData = data.map((candle) => ({
      time: Math.floor(candle[0] / 1000),
      open: candle[1],
      high: candle[2],
      low: candle[3],
      close: candle[4]
    }));

    chartRef.current.series.setData(chartData);
    chartRef.current.chart.timeScale().fitContent();
  };

  const handleTrade = async (e) => {
    e.preventDefault();
    if (!selectedExchange) {
      toast.error('Conecta un exchange primero');
      return;
    }

    try {
      await axios.post(`${API}/trades`, {
        exchange_id: selectedExchange,
        symbol: selectedSymbol,
        order_type: orderForm.type,
        side: orderForm.side,
        market_type: orderForm.market_type,
        amount: parseFloat(orderForm.amount),
        price: orderForm.price ? parseFloat(orderForm.price) : null,
        leverage: orderForm.leverage,
        stop_loss: orderForm.stop_loss ? parseFloat(orderForm.stop_loss) : null,
        take_profit: orderForm.take_profit ? parseFloat(orderForm.take_profit) : null
      }, { withCredentials: true });

      toast.success('Orden ejecutada exitosamente');
      setOrderForm({ ...orderForm, amount: '', price: '', stop_loss: '', take_profit: '' });
      loadBalance();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al ejecutar orden');
    }
  };

  const getBaseQuote = () => {
    if (!selectedSymbol) return { base: '', quote: '' };
    const [base, quote] = selectedSymbol.split('/');
    return { base, quote };
  };

  const { base, quote } = getBaseQuote();
  const capabilities = exchanges.find((ex) => ex.exchange_id === selectedExchange)?.capabilities || {};
  const indicators = marketMeta.indicators || {};

  if (loading) {
    return (
      <Layout>
        <div className="flex items-center justify-center h-full">
          <div className="inline-block w-12 h-12 border-4 border-[#00D4FF] border-t-transparent rounded-full animate-spin"></div>
        </div>
      </Layout>
    );
  }

  if (exchanges.length === 0) {
    return (
      <Layout>
        <div className="flex items-center justify-center h-full">
          <div className="text-center">
            <p className="text-white text-xl mb-4">No hay exchanges conectados</p>
            <p className="text-[#A1A1AA] mb-6">Conecta un exchange para comenzar a tradear</p>
            <Button onClick={() => window.location.href = '/settings'} className="bg-[#00D4FF] text-black">Ir a Configuración</Button>
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-4 flex-wrap">
            <Select value={selectedExchange} onValueChange={setSelectedExchange}>
              <SelectTrigger className="w-48"><SelectValue /></SelectTrigger>
              <SelectContent>
                {exchanges.map((ex) => (
                  <SelectItem key={ex.key_id} value={ex.exchange_id}>{ex.exchange_id.toUpperCase()}</SelectItem>
                ))}
              </SelectContent>
            </Select>

            <div className="text-white">
              <p className="text-xs text-[#A1A1AA]">Balance Total</p>
              <p className="text-lg font-bold mono">${balance?.total_balance_usd?.toFixed(2) || '0.00'}</p>
            </div>
            <div className="text-white">
              <p className="text-xs text-[#A1A1AA]">Último precio</p>
              <p className="text-lg font-bold mono">{marketMeta.ticker?.last?.toFixed?.(4) || marketMeta.ticker?.last || '—'}</p>
            </div>
          </div>

          <Button onClick={loadMarketData} variant="outline" size="sm" className="gap-2">
            <RefreshCw size={16} /> Actualizar
          </Button>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-6 gap-4">
          <div className="xl:col-span-1 bg-[#121212] border border-[#27272A] rounded-sm p-4 h-[calc(100vh-180px)] overflow-y-auto">
            <div className="mb-4">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-[#A1A1AA]" size={16} />
                <Input value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} placeholder="Buscar par..." className="pl-10" />
              </div>
            </div>
            <div className="space-y-1">
              {filteredMarkets.map((market) => (
                <button key={market} onClick={() => setSelectedSymbol(market)} className={`w-full text-left px-3 py-2 rounded text-sm transition-colors ${selectedSymbol === market ? 'bg-[#00D4FF]/10 text-[#00D4FF] border-l-2 border-[#00D4FF]' : 'text-[#A1A1AA] hover:bg-[#1E1E1E]'}`}>
                  {market}
                </button>
              ))}
            </div>
          </div>

          <div className="xl:col-span-3 bg-[#121212] border border-[#27272A] rounded-sm p-4">
            <div className="mb-3">
              <h2 className="text-2xl font-bold text-white mono">{selectedSymbol}</h2>
              <p className="text-xs text-[#A1A1AA]">{selectedExchange.toUpperCase()} • 1h</p>
            </div>
            <div ref={chartContainerRef} />
          </div>

          <div className="xl:col-span-2 space-y-4">
            <div className="bg-[#121212] border border-[#27272A] rounded-sm p-4">
              <h3 className="text-white font-bold mb-3 flex items-center gap-2"><Activity size={16} /> Indicadores del gráfico</h3>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="bg-[#1E1E1E] p-3 rounded"><p className="text-[#A1A1AA] text-xs">RSI(14)</p><p className="text-white mono">{indicators.rsi_14 ?? '—'}</p></div>
                <div className="bg-[#1E1E1E] p-3 rounded"><p className="text-[#A1A1AA] text-xs">MACD</p><p className="text-white mono">{indicators.macd ?? '—'}</p></div>
                <div className="bg-[#1E1E1E] p-3 rounded"><p className="text-[#A1A1AA] text-xs">MACD Señal</p><p className="text-white mono">{indicators.macd_signal ?? '—'}</p></div>
                <div className="bg-[#1E1E1E] p-3 rounded"><p className="text-[#A1A1AA] text-xs">EMA20 / EMA50</p><p className="text-white mono">{indicators.ema_20 ?? '—'} / {indicators.ema_50 ?? '—'}</p></div>
                <div className="bg-[#1E1E1E] p-3 rounded"><p className="text-[#A1A1AA] text-xs">Bollinger</p><p className="text-white mono">{indicators.bollinger_upper ?? '—'} / {indicators.bollinger_lower ?? '—'}</p></div>
                <div className="bg-[#1E1E1E] p-3 rounded"><p className="text-[#A1A1AA] text-xs">ATR / Volumen</p><p className="text-white mono">{indicators.atr_14 ?? '—'} / {indicators.avg_volume_20 ?? '—'}</p></div>
              </div>
            </div>

            <div className="bg-[#121212] border border-[#27272A] rounded-sm p-4">
              <h3 className="text-white font-bold mb-3 flex items-center gap-2"><TrendingUp size={16} /> Estado API / Exchange</h3>
              <div className="grid grid-cols-2 gap-2 text-xs">
                {Object.entries(capabilities).map(([key, value]) => (
                  <div key={key} className="bg-[#1E1E1E] rounded p-2 flex items-center justify-between">
                    <span className="text-[#A1A1AA] uppercase">{key.replaceAll('_', ' ')}</span>
                    <span className={value ? 'text-positive' : 'text-negative'}>{value ? 'YES' : 'NO'}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-[#121212] border border-[#27272A] rounded-sm p-4">
              <Tabs defaultValue="spot">
                <TabsList className="grid grid-cols-2 w-full mb-4 bg-[#1E1E1E]">
                  <TabsTrigger value="spot" onClick={() => setOrderForm({ ...orderForm, market_type: 'spot' })}>Spot</TabsTrigger>
                  <TabsTrigger value="futures" onClick={() => setOrderForm({ ...orderForm, market_type: 'futures' })}>Futures</TabsTrigger>
                </TabsList>

                <TabsContent value="spot">
                  <form onSubmit={handleTrade} className="space-y-4">
                    <div className="grid grid-cols-2 gap-2">
                      <Button type="button" onClick={() => setOrderForm({ ...orderForm, side: 'buy' })} className={orderForm.side === 'buy' ? 'bg-[#00FF88] text-black hover:bg-[#00FF88]/80' : 'bg-[#1E1E1E] hover:bg-[#2E2E2E]'}>COMPRAR</Button>
                      <Button type="button" onClick={() => setOrderForm({ ...orderForm, side: 'sell' })} className={orderForm.side === 'sell' ? 'bg-[#FF3B30] text-white hover:bg-[#FF3B30]/80' : 'bg-[#1E1E1E] hover:bg-[#2E2E2E]'}>VENDER</Button>
                    </div>
                    <div><Label>Tipo de Orden</Label><Select value={orderForm.type} onValueChange={(v) => setOrderForm({ ...orderForm, type: v })}><SelectTrigger><SelectValue /></SelectTrigger><SelectContent><SelectItem value="market">Market</SelectItem><SelectItem value="limit">Limit</SelectItem></SelectContent></Select></div>
                    {orderForm.type === 'limit' && <div><Label>Precio ({quote})</Label><Input type="number" step="any" value={orderForm.price} onChange={(e) => setOrderForm({ ...orderForm, price: e.target.value })} placeholder="0.00" /></div>}
                    <div><Label>Cantidad ({base})</Label><Input type="number" step="any" value={orderForm.amount} onChange={(e) => setOrderForm({ ...orderForm, amount: e.target.value })} placeholder="0.00" required /></div>
                    <div><Label>Stop Loss</Label><Input type="number" step="any" value={orderForm.stop_loss} onChange={(e) => setOrderForm({ ...orderForm, stop_loss: e.target.value })} placeholder="Opcional" /></div>
                    <div><Label>Take Profit</Label><Input type="number" step="any" value={orderForm.take_profit} onChange={(e) => setOrderForm({ ...orderForm, take_profit: e.target.value })} placeholder="Opcional" /></div>
                    <Button type="submit" className={`w-full ${orderForm.side === 'buy' ? 'bg-[#00FF88] text-black hover:bg-[#00FF88]/80' : 'bg-[#FF3B30] text-white hover:bg-[#FF3B30]/80'}`}>{orderForm.side === 'buy' ? 'BUY' : 'SELL'} {selectedSymbol}</Button>
                  </form>
                </TabsContent>

                <TabsContent value="futures">
                  <form onSubmit={handleTrade} className="space-y-4">
                    <div className="grid grid-cols-2 gap-2">
                      <Button type="button" onClick={() => setOrderForm({ ...orderForm, side: 'buy' })} className={orderForm.side === 'buy' ? 'bg-[#00FF88] text-black hover:bg-[#00FF88]/80' : 'bg-[#1E1E1E] hover:bg-[#2E2E2E]'}>LONG</Button>
                      <Button type="button" onClick={() => setOrderForm({ ...orderForm, side: 'sell' })} className={orderForm.side === 'sell' ? 'bg-[#FF3B30] text-white hover:bg-[#FF3B30]/80' : 'bg-[#1E1E1E] hover:bg-[#2E2E2E]'}>SHORT</Button>
                    </div>
                    <div><Label>Tipo de Orden</Label><Select value={orderForm.type} onValueChange={(v) => setOrderForm({ ...orderForm, type: v })}><SelectTrigger><SelectValue /></SelectTrigger><SelectContent><SelectItem value="market">Market</SelectItem><SelectItem value="limit">Limit</SelectItem></SelectContent></Select></div>
                    {orderForm.type === 'limit' && <div><Label>Precio ({quote})</Label><Input type="number" step="any" value={orderForm.price} onChange={(e) => setOrderForm({ ...orderForm, price: e.target.value })} placeholder="0.00" /></div>}
                    <div><Label>Leverage</Label><Input type="number" min="1" max="125" value={orderForm.leverage} onChange={(e) => setOrderForm({ ...orderForm, leverage: parseInt(e.target.value) || 1 })} /></div>
                    <div><Label>Cantidad ({base})</Label><Input type="number" step="any" value={orderForm.amount} onChange={(e) => setOrderForm({ ...orderForm, amount: e.target.value })} placeholder="0.00" required /></div>
                    <div><Label>Stop Loss</Label><Input type="number" step="any" value={orderForm.stop_loss} onChange={(e) => setOrderForm({ ...orderForm, stop_loss: e.target.value })} placeholder="Opcional" /></div>
                    <div><Label>Take Profit</Label><Input type="number" step="any" value={orderForm.take_profit} onChange={(e) => setOrderForm({ ...orderForm, take_profit: e.target.value })} placeholder="Opcional" /></div>
                    <Button type="submit" className={`w-full ${orderForm.side === 'buy' ? 'bg-[#00FF88] text-black hover:bg-[#00FF88]/80' : 'bg-[#FF3B30] text-white hover:bg-[#FF3B30]/80'}`}>{orderForm.side === 'buy' ? 'LONG' : 'SHORT'} {selectedSymbol}</Button>
                  </form>
                </TabsContent>
              </Tabs>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default TradingPro;
