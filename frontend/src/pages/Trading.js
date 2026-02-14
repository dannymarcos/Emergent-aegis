import React, { useState, useEffect, useRef } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { createChart } from 'lightweight-charts';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Trading = () => {
  const chartContainerRef = useRef(null);
  const chartRef = useRef(null);
  const [exchanges, setExchanges] = useState([]);
  const [selectedExchange, setSelectedExchange] = useState('');
  const [symbol, setSymbol] = useState('BTC/USDT');
  const [orderData, setOrderData] = useState({
    side: 'buy',
    order_type: 'market',
    amount: '',
    price: '',
    market_type: 'spot',
    leverage: 1
  });

  useEffect(() => {
    loadExchanges();
  }, []);

  useEffect(() => {
    if (chartContainerRef.current && !chartRef.current) {
      const chart = createChart(chartContainerRef.current, {
        width: chartContainerRef.current.clientWidth,
        height: 500,
        layout: {
          background: { color: '#121212' },
          textColor: '#A1A1AA',
        },
        grid: {
          vertLines: { color: '#1E1E1E' },
          horzLines: { color: '#1E1E1E' },
        },
        timeScale: {
          borderColor: '#27272A',
        },
      });

      const candlestickSeries = chart.addCandlestickSeries({
        upColor: '#00FF88',
        downColor: '#FF3B30',
        borderVisible: false,
        wickUpColor: '#00FF88',
        wickDownColor: '#FF3B30',
      });

      // Mock data
      const mockData = [];
      let basePrice = 45000;
      for (let i = 0; i < 100; i++) {
        const time = Math.floor(Date.now() / 1000) - (100 - i) * 3600;
        const open = basePrice + (Math.random() - 0.5) * 1000;
        const close = open + (Math.random() - 0.5) * 500;
        const high = Math.max(open, close) + Math.random() * 200;
        const low = Math.min(open, close) - Math.random() * 200;
        mockData.push({ time, open, high, low, close });
        basePrice = close;
      }

      candlestickSeries.setData(mockData);
      chartRef.current = chart;

      const handleResize = () => {
        chart.applyOptions({ width: chartContainerRef.current.clientWidth });
      };
      window.addEventListener('resize', handleResize);

      return () => {
        window.removeEventListener('resize', handleResize);
        chart.remove();
        chartRef.current = null;
      };
    }
  }, []);

  const loadExchanges = async () => {
    try {
      const response = await axios.get(`${API}/exchanges/keys`, { withCredentials: true });
      setExchanges(response.data.keys);
      if (response.data.keys.length > 0) {
        setSelectedExchange(response.data.keys[0].exchange_id);
      }
    } catch (error) {
      toast.error('Failed to load exchanges');
    }
  };

  const handleTrade = async (e) => {
    e.preventDefault();
    if (!selectedExchange) {
      toast.error('Please connect an exchange first');
      return;
    }

    try {
      await axios.post(`${API}/trades`, {
        ...orderData,
        exchange_id: selectedExchange,
        symbol,
        amount: parseFloat(orderData.amount),
        price: orderData.price ? parseFloat(orderData.price) : null
      }, { withCredentials: true });
      toast.success('Trade executed successfully');
      setOrderData({ ...orderData, amount: '', price: '' });
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Trade failed');
    }
  };

  return (
    <Layout>
      <div className="space-y-6" data-testid="trading-page">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Manual Trading</h1>
          <p className="text-[#A1A1AA] mt-1">Trade manually with professional charts</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Chart */}
          <div className="lg:col-span-2 bg-[#121212] border border-[#27272A] rounded-sm p-4">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-xl font-bold text-white mono">{symbol}</h2>
                <p className="text-xs text-[#A1A1AA]">{selectedExchange || 'Select exchange'}</p>
              </div>
            </div>
            <div ref={chartContainerRef} data-testid="trading-chart" />
          </div>

          {/* Order Form */}
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <h2 className="text-xl font-bold text-white mb-4">Place Order</h2>
            <form onSubmit={handleTrade} className="space-y-4">
              <div>
                <Label>Exchange</Label>
                <Select value={selectedExchange} onValueChange={setSelectedExchange}>
                  <SelectTrigger data-testid="select-trading-exchange">
                    <SelectValue placeholder="Select exchange" />
                  </SelectTrigger>
                  <SelectContent>
                    {exchanges.map((ex) => (
                      <SelectItem key={ex.key_id} value={ex.exchange_id}>{ex.exchange_id}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label>Symbol</Label>
                <Input value={symbol} onChange={(e) => setSymbol(e.target.value)} placeholder="BTC/USDT" />
              </div>

              <div>
                <Label>Side</Label>
                <div className="grid grid-cols-2 gap-2">
                  <Button
                    type="button"
                    onClick={() => setOrderData({...orderData, side: 'buy'})}
                    className={orderData.side === 'buy' ? 'bg-[#00FF88] text-black' : 'bg-[#1E1E1E]'}
                  >
                    BUY
                  </Button>
                  <Button
                    type="button"
                    onClick={() => setOrderData({...orderData, side: 'sell'})}
                    className={orderData.side === 'sell' ? 'bg-[#FF3B30] text-white' : 'bg-[#1E1E1E]'}
                  >
                    SELL
                  </Button>
                </div>
              </div>

              <div>
                <Label>Order Type</Label>
                <Select value={orderData.order_type} onValueChange={(v) => setOrderData({...orderData, order_type: v})}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="market">Market</SelectItem>
                    <SelectItem value="limit">Limit</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label>Market Type</Label>
                <Select value={orderData.market_type} onValueChange={(v) => setOrderData({...orderData, market_type: v})}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="spot">Spot</SelectItem>
                    <SelectItem value="futures">Futures</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {orderData.market_type === 'futures' && (
                <div>
                  <Label>Leverage</Label>
                  <Input
                    type="number"
                    value={orderData.leverage}
                    onChange={(e) => setOrderData({...orderData, leverage: parseInt(e.target.value) || 1})}
                    min="1"
                    max="125"
                  />
                </div>
              )}

              <div>
                <Label>Amount</Label>
                <Input
                  type="number"
                  step="any"
                  value={orderData.amount}
                  onChange={(e) => setOrderData({...orderData, amount: e.target.value})}
                  required
                  data-testid="trade-amount-input"
                  placeholder="0.001"
                />
              </div>

              {orderData.order_type === 'limit' && (
                <div>
                  <Label>Price</Label>
                  <Input
                    type="number"
                    step="any"
                    value={orderData.price}
                    onChange={(e) => setOrderData({...orderData, price: e.target.value})}
                    placeholder="45000"
                  />
                </div>
              )}

              <Button
                type="submit"
                data-testid="execute-trade-button"
                className={`w-full font-bold uppercase tracking-wider text-xs ${
                  orderData.side === 'buy'
                    ? 'bg-[#00FF88] text-black hover:bg-[#00FF88]/80'
                    : 'bg-[#FF3B30] text-white hover:bg-[#FF3B30]/80'
                }`}
              >
                {orderData.side === 'buy' ? 'BUY' : 'SELL'} {symbol}
              </Button>
            </form>
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default Trading;