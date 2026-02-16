import React, { useState, useEffect, useRef } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { createChart } from 'lightweight-charts';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Search, RefreshCw } from 'lucide-react';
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
      const filtered = markets.filter(m => 
        m.toLowerCase().includes(searchQuery.toLowerCase())
      );
      setFilteredMarkets(filtered.slice(0, 50));
    }
  }, [searchQuery, markets]);

  const loadExchanges = async () => {
    try {
      const response = await axios.get(`${API}/exchanges/keys`, { withCredentials: true });
      const connected = response.data.keys.filter(k => k.is_connected);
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
      const response = await axios.get(
        `${API}/exchanges/${selectedExchange}/markets`,
        { withCredentials: true }
      );
      setMarkets(response.data.markets || []);
      setFilteredMarkets(response.data.markets?.slice(0, 50) || []);
    } catch (error) {
      console.error('Error loading markets:', error);
    }
  };

  const loadBalance = async () => {
    try {
      const response = await axios.get(
        `${API}/exchanges/${selectedExchange}/balance`,
        { withCredentials: true }
      );
      setBalance(response.data);
    } catch (error) {
      console.error('Error loading balance:', error);
    }
  };

  const loadMarketData = async () => {
    try {
      const chartResponse = await axios.get(
        `${API}/market/chart/${selectedExchange}/${encodeURIComponent(selectedSymbol)}?timeframe=1h`,
        { withCredentials: true }
      );
      
      if (chartResponse.data.data && chartResponse.data.data.length > 0) {
        updateChart(chartResponse.data.data);
      }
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
        layout: {
          background: { color: '#121212' },
          textColor: '#A1A1AA',
        },
        grid: {
          vertLines: { color: '#1E1E1E' },
          horzLines: { color: '#1E1E1E' },
        },
        crosshair: {
          mode: 1,
        },
        rightPriceScale: {
          borderColor: '#27272A',
        },
        timeScale: {
          borderColor: '#27272A',
          timeVisible: true,
        },
      });

      const candlestickSeries = chart.addCandlestickSeries({
        upColor: '#00FF88',
        downColor: '#FF3B30',
        borderVisible: false,
        wickUpColor: '#00FF88',
        wickDownColor: '#FF3B30',
      });

      chartRef.current = { chart, series: candlestickSeries };

      const handleResize = () => {
        chart.applyOptions({ width: chartContainerRef.current.clientWidth });
      };
      window.addEventListener('resize', handleResize);
    }

    const chartData = data.map(candle => ({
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
            <Button onClick={() => window.location.href = '/settings'} className="bg-[#00D4FF] text-black">
              Ir a Configuración
            </Button>
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Select value={selectedExchange} onValueChange={setSelectedExchange}>
              <SelectTrigger className="w-48">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {exchanges.map(ex => (
                  <SelectItem key={ex.key_id} value={ex.exchange_id}>
                    {ex.exchange_id.toUpperCase()}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            
            <div className="text-white">
              <p className="text-xs text-[#A1A1AA]">Balance Total</p>
              <p className="text-lg font-bold mono">${balance?.total_balance_usd?.toFixed(2) || '0.00'}</p>
            </div>
          </div>

          <Button onClick={loadMarketData} variant="outline" size="sm" className="gap-2">
            <RefreshCw size={16} /> Actualizar
          </Button>
        </div>

        <div className="grid grid-cols-12 gap-4">
          <div className="col-span-2 bg-[#121212] border border-[#27272A] rounded-sm p-4 h-[calc(100vh-180px)] overflow-y-auto">
            <div className="mb-4">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-[#A1A1AA]" size={16} />
                <Input
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Buscar par..."
                  className="pl-10"
                />
              </div>
            </div>

            <div className="space-y-1">
              {filteredMarkets.map((market) => (
                <button
                  key={market}
                  onClick={() => setSelectedSymbol(market)}
                  className={`w-full text-left px-3 py-2 rounded text-sm transition-colors ${
                    selectedSymbol === market
                      ? 'bg-[#00D4FF]/10 text-[#00D4FF] border-l-2 border-[#00D4FF]'
                      : 'text-[#A1A1AA] hover:bg-[#1E1E1E]'
                  }`}
                >
                  {market}
                </button>
              ))}
            </div>
          </div>

          <div className="col-span-7 bg-[#121212] border border-[#27272A] rounded-sm p-4">
            <div className="mb-3">
              <h2 className="text-2xl font-bold text-white mono">{selectedSymbol}</h2>
              <p className="text-xs text-[#A1A1AA]">{selectedExchange.toUpperCase()}</p>
            </div>
            <div ref={chartContainerRef} />
          </div>

          <div className="col-span-3 bg-[#121212] border border-[#27272A] rounded-sm p-4">
            <Tabs defaultValue="spot">
              <TabsList className="grid grid-cols-2 w-full mb-4 bg-[#1E1E1E]">
                <TabsTrigger 
                  value="spot" 
                  onClick={() => setOrderForm({...orderForm, market_type: 'spot'})}
                >
                  Spot
                </TabsTrigger>
                <TabsTrigger 
                  value="futures"
                  onClick={() => setOrderForm({...orderForm, market_type: 'futures'})}
                >
                  Futures
                </TabsTrigger>
              </TabsList>

              <TabsContent value="spot">
                <form onSubmit={handleTrade} className="space-y-4">
                  <div className="grid grid-cols-2 gap-2">
                    <Button
                      type="button"
                      onClick={() => setOrderForm({...orderForm, side: 'buy'})}
                      className={orderForm.side === 'buy' ? 'bg-[#00FF88] text-black hover:bg-[#00FF88]/80' : 'bg-[#1E1E1E] hover:bg-[#2E2E2E]'}
                    >
                      COMPRAR
                    </Button>
                    <Button
                      type="button"
                      onClick={() => setOrderForm({...orderForm, side: 'sell'})}
                      className={orderForm.side === 'sell' ? 'bg-[#FF3B30] text-white hover:bg-[#FF3B30]/80' : 'bg-[#1E1E1E] hover:bg-[#2E2E2E]'}
                    >
                      VENDER
                    </Button>
                  </div>

                  <div>
                    <Label>Tipo de Orden</Label>
                    <Select value={orderForm.type} onValueChange={(v) => setOrderForm({...orderForm, type: v})}>
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="market">Market</SelectItem>
                        <SelectItem value="limit">Limit</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {orderForm.type === 'limit' && (
                    <div>
                      <Label>Precio ({quote})</Label>
                      <Input
                        type="number"
                        step="any"
                        value={orderForm.price}
                        onChange={(e) => setOrderForm({...orderForm, price: e.target.value})}
                        placeholder="0.00"
                      />
                    </div>
                  )}

                  <div>
                    <Label>Cantidad ({base})</Label>
                    <Input
                      type="number"
                      step="any"
                      value={orderForm.amount}
                      onChange={(e) => setOrderForm({...orderForm, amount: e.target.value})}
                      required
                      placeholder="0.00"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <Label className="text-xs">Stop Loss</Label>
                      <Input
                        type="number"
                        step="any"
                        value={orderForm.stop_loss}
                        onChange={(e) => setOrderForm({...orderForm, stop_loss: e.target.value})}
                        placeholder="Opcional"
                        className="text-sm"
                      />
                    </div>
                    <div>
                      <Label className="text-xs">Take Profit</Label>
                      <Input
                        type="number"
                        step="any"
                        value={orderForm.take_profit}
                        onChange={(e) => setOrderForm({...orderForm, take_profit: e.target.value})}
                        placeholder="Opcional"
                        className="text-sm"
                      />
                    </div>
                  </div>

                  {orderForm.amount && (orderForm.type === 'market' || orderForm.price) && (
                    <div className="bg-[#1E1E1E] p-3 rounded-sm">
                      <div className="flex justify-between text-sm">
                        <span className="text-[#A1A1AA]">Total</span>
                        <span className="text-white mono font-bold">
                          {orderForm.type === 'limit' 
                            ? (parseFloat(orderForm.amount) * parseFloat(orderForm.price || 0)).toFixed(2)
                            : '~Market'
                          } {quote}
                        </span>
                      </div>
                    </div>
                  )}

                  <Button
                    type="submit"
                    className={`w-full font-bold uppercase ${
                      orderForm.side === 'buy'
                        ? 'bg-[#00FF88] text-black hover:bg-[#00FF88]/80'
                        : 'bg-[#FF3B30] text-white hover:bg-[#FF3B30]/80'
                    }`}
                  >
                    {orderForm.side === 'buy' ? 'COMPRAR' : 'VENDER'} {base}
                  </Button>
                </form>
              </TabsContent>

              <TabsContent value="futures">
                <form onSubmit={handleTrade} className="space-y-4">
                  <div>
                    <Label>Apalancamiento: {orderForm.leverage}x</Label>
                    <Input
                      type="range"
                      min="1"
                      max="125"
                      value={orderForm.leverage}
                      onChange={(e) => setOrderForm({...orderForm, leverage: parseInt(e.target.value)})}
                      className="w-full"
                    />
                    <div className="flex justify-between text-xs text-[#A1A1AA] mt-1">
                      <span>1x</span>
                      <span>125x</span>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    <Button
                      type="button"
                      onClick={() => setOrderForm({...orderForm, side: 'buy'})}
                      className={orderForm.side === 'buy' ? 'bg-[#00FF88] text-black' : 'bg-[#1E1E1E]'}
                    >
                      LONG
                    </Button>
                    <Button
                      type="button"
                      onClick={() => setOrderForm({...orderForm, side: 'sell'})}
                      className={orderForm.side === 'sell' ? 'bg-[#FF3B30] text-white' : 'bg-[#1E1E1E]'}
                    >
                      SHORT
                    </Button>
                  </div>

                  <div>
                    <Label>Cantidad ({base})</Label>
                    <Input
                      type="number"
                      step="any"
                      value={orderForm.amount}
                      onChange={(e) => setOrderForm({...orderForm, amount: e.target.value})}
                      required
                      placeholder="0.00"
                    />
                  </div>

                  <Button
                    type="submit"
                    className={`w-full font-bold uppercase ${
                      orderForm.side === 'buy'
                        ? 'bg-[#00FF88] text-black'
                        : 'bg-[#FF3B30] text-white'
                    }`}
                  >
                    {orderForm.side === 'buy' ? 'LONG' : 'SHORT'} {orderForm.leverage}x
                  </Button>
                </form>
              </TabsContent>
            </Tabs>
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default TradingPro;