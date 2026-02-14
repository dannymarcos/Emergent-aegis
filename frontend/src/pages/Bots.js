import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Play, Square, Trash2, Plus } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Bots = () => {
  const [bots, setBots] = useState([]);
  const [exchanges, setExchanges] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    exchange_id: '',
    symbol: 'BTC/USDT',
    market_type: 'spot',
    leverage: 1
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [botsRes, exchangesRes] = await Promise.all([
        axios.get(`${API}/bots`, { withCredentials: true }),
        axios.get(`${API}/exchanges/keys`, { withCredentials: true })
      ]);
      setBots(botsRes.data.bots);
      setExchanges(exchangesRes.data.keys);
    } catch (error) {
      toast.error('Failed to load bots');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/bots`, formData, { withCredentials: true });
      toast.success('Bot created successfully');
      setShowCreateDialog(false);
      loadData();
      setFormData({ name: '', exchange_id: '', symbol: 'BTC/USDT', market_type: 'spot', leverage: 1 });
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create bot');
    }
  };

  const handleStart = async (botId) => {
    try {
      await axios.post(`${API}/bots/${botId}/start`, {}, { withCredentials: true });
      toast.success('Bot started');
      loadData();
    } catch (error) {
      toast.error('Failed to start bot');
    }
  };

  const handleStop = async (botId) => {
    try {
      await axios.post(`${API}/bots/${botId}/stop`, {}, { withCredentials: true });
      toast.success('Bot stopped');
      loadData();
    } catch (error) {
      toast.error('Failed to stop bot');
    }
  };

  const handleDelete = async (botId) => {
    if (!window.confirm('Are you sure you want to delete this bot?')) return;
    try {
      await axios.delete(`${API}/bots/${botId}`, { withCredentials: true });
      toast.success('Bot deleted');
      loadData();
    } catch (error) {
      toast.error('Failed to delete bot');
    }
  };

  if (loading) {
    return (
      <Layout>
        <div className="flex items-center justify-center h-full">
          <div className="inline-block w-12 h-12 border-4 border-[#00D4FF] border-t-transparent rounded-full animate-spin"></div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="space-y-6" data-testid="bots-page">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white tracking-tight">Trading Bots</h1>
            <p className="text-[#A1A1AA] mt-1">Manage up to 20 automated trading bots</p>
          </div>
          <Button
            onClick={() => setShowCreateDialog(true)}
            disabled={bots.length >= 20}
            data-testid="create-bot-button"
            className="bg-[#00D4FF] text-black hover:bg-[#33DDFF] font-bold uppercase tracking-wider text-xs px-6 py-3 rounded-sm shadow-[0_0_15px_rgba(0,212,255,0.3)] transition-all"
          >
            <Plus size={16} className="mr-2" /> Create Bot ({bots.length}/20)
          </Button>
        </div>

        {bots.length === 0 ? (
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-12 text-center">
            <p className="text-[#A1A1AA] mb-4">No bots created yet</p>
            <Button onClick={() => setShowCreateDialog(true)} className="bg-[#00D4FF] text-black">
              Create Your First Bot
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {bots.map((bot) => (
              <div key={bot.bot_id} className="bg-[#121212] border border-[#27272A] rounded-sm p-6 hover:border-[#3F3F46] transition-colors" data-testid={`bot-card-${bot.bot_id}`}>
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="text-lg font-bold text-white">{bot.name}</h3>
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">{bot.exchange_id}</p>
                  </div>
                  <span className={`px-2 py-1 rounded text-xs uppercase ${
                    bot.status === 'running' ? 'bg-[#00FF88]/10 text-[#00FF88]' : 'bg-[#52525B]/10 text-[#52525B]'
                  }`}>
                    {bot.status}
                  </span>
                </div>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-[#A1A1AA]">Symbol</span>
                    <span className="text-white mono">{bot.symbol}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-[#A1A1AA]">Market</span>
                    <span className="text-white uppercase">{bot.market_type}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-[#A1A1AA]">Leverage</span>
                    <span className="text-white mono">{bot.leverage}x</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-[#A1A1AA]">Profit</span>
                    <span className={`mono ${bot.total_profit_usd >= 0 ? 'text-positive' : 'text-negative'}`}>
                      ${bot.total_profit_usd.toFixed(2)}
                    </span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-[#A1A1AA]">Trades</span>
                    <span className="text-white mono">{bot.total_trades}</span>
                  </div>
                </div>

                <div className="flex gap-2">
                  {bot.status === 'running' ? (
                    <Button
                      onClick={() => handleStop(bot.bot_id)}
                      className="flex-1 bg-red-500/10 text-red-500 border border-red-500/20 hover:bg-red-500/20 uppercase tracking-wider text-xs"
                      data-testid={`stop-bot-${bot.bot_id}`}
                    >
                      <Square size={14} className="mr-1" /> Stop
                    </Button>
                  ) : (
                    <Button
                      onClick={() => handleStart(bot.bot_id)}
                      className="flex-1 bg-[#00FF88]/10 text-[#00FF88] border border-[#00FF88]/20 hover:bg-[#00FF88]/20 uppercase tracking-wider text-xs"
                      data-testid={`start-bot-${bot.bot_id}`}
                    >
                      <Play size={14} className="mr-1" /> Start
                    </Button>
                  )}
                  <Button
                    onClick={() => handleDelete(bot.bot_id)}
                    className="bg-[#1E1E1E] text-red-500 border border-[#27272A] hover:border-red-500 hover:bg-red-500/10 px-3"
                    data-testid={`delete-bot-${bot.bot_id}`}
                  >
                    <Trash2 size={14} />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}

        <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
          <DialogContent className="bg-[#121212] border-[#27272A] text-white">
            <DialogHeader>
              <DialogTitle>Create New Bot</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <Label>Bot Name</Label>
                <Input
                  value={formData.name}
                  onChange={(e) => setFormData({...formData, name: e.target.value})}
                  required
                  data-testid="bot-name-input"
                  placeholder="My Trading Bot"
                />
              </div>
              <div>
                <Label>Exchange</Label>
                <Select value={formData.exchange_id} onValueChange={(v) => setFormData({...formData, exchange_id: v})}>
                  <SelectTrigger data-testid="bot-exchange-select">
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
                <Input
                  value={formData.symbol}
                  onChange={(e) => setFormData({...formData, symbol: e.target.value})}
                  required
                  placeholder="BTC/USDT"
                />
              </div>
              <div>
                <Label>Market Type</Label>
                <Select value={formData.market_type} onValueChange={(v) => setFormData({...formData, market_type: v})}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="spot">Spot</SelectItem>
                    <SelectItem value="futures">Futures</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Leverage (Futures only)</Label>
                <Input
                  type="number"
                  value={formData.leverage}
                  onChange={(e) => setFormData({...formData, leverage: parseInt(e.target.value) || 1})}
                  min="1"
                  max="125"
                />
              </div>
              <Button type="submit" className="w-full bg-[#00D4FF] text-black" data-testid="submit-create-bot">
                Create Bot
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>
    </Layout>
  );
};

export default Bots;