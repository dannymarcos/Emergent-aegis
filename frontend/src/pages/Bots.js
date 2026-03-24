import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Play, Square, Settings as SettingsIcon, Info, Activity, TrendingUp } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const BotsManagement = () => {
  const [availableBots, setAvailableBots] = useState([]);
  const [userBotInstances, setUserBotInstances] = useState([]);
  const [exchanges, setExchanges] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showConfigDialog, setShowConfigDialog] = useState(false);
  const [selectedBotTemplate, setSelectedBotTemplate] = useState(null);
  const [configForm, setConfigForm] = useState({
    exchange_id: '',
    symbol: 'BTC/USDT',
    market_type: 'spot',
    leverage: 1,
    capital_usd: 100,
    timeframe: '1h',
    history_limit: 120,
    strategy_params: {}
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [botsRes, instancesRes, exchangesRes] = await Promise.all([
        axios.get(`${API}/bots/catalog`, { withCredentials: true }),
        axios.get(`${API}/bots`, { withCredentials: true }),
        axios.get(`${API}/exchanges/keys`, { withCredentials: true })
      ]);

      setAvailableBots(botsRes.data.bots);
      setUserBotInstances(instancesRes.data.bots);
      setExchanges(exchangesRes.data.keys.filter(k => k.is_connected));
    } catch (error) {
      toast.error('Error al cargar bots');
    } finally {
      setLoading(false);
    }
  };

  const handleConfigureBot = (botTemplate) => {
    setSelectedBotTemplate(botTemplate);
    const defaultParams = botTemplate.default_params || {};
    setConfigForm({
      exchange_id: exchanges[0]?.exchange_id || '',
      symbol: 'BTC/USDT',
      market_type: 'spot',
      leverage: 1,
      capital_usd: defaultParams.position_size_usd || defaultParams.amount_per_order || 100,
      timeframe: '1h',
      history_limit: 120,
      strategy_params: defaultParams
    });
    setShowConfigDialog(true);
  };

  const handleActivateBot = async (e) => {
    e.preventDefault();

    if (userBotInstances.length >= 20) {
      toast.error('Máximo 20 instancias de bots permitidas');
      return;
    }

    try {
      await axios.post(`${API}/bots`, {
        name: selectedBotTemplate.name,
        bot_template_id: selectedBotTemplate.bot_id,
        exchange_id: configForm.exchange_id,
        symbol: configForm.symbol,
        market_type: configForm.market_type,
        leverage: configForm.market_type === 'futures' ? configForm.leverage : 1,
        capital_usd: Number(configForm.capital_usd),
        timeframe: configForm.timeframe,
        history_limit: Number(configForm.history_limit),
        strategy_params: {
          ...configForm.strategy_params,
          capital_usd: Number(configForm.capital_usd),
          timeframe: configForm.timeframe,
          history_limit: Number(configForm.history_limit)
        }
      }, { withCredentials: true });

      toast.success(`Bot "${selectedBotTemplate.name}" activado`);
      setShowConfigDialog(false);
      loadData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al activar bot');
    }
  };

  const handleStartBot = async (botId) => {
    try {
      const response = await axios.post(`${API}/bots/${botId}/start`, {}, { withCredentials: true });
      const signal = response.data?.signal?.action?.toUpperCase?.() || 'HOLD';
      toast.success(`Bot iniciado: señal ${signal}`);
      loadData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al iniciar bot');
    }
  };

  const handleRunCycle = async (botId) => {
    try {
      const response = await axios.post(`${API}/bots/${botId}/run-cycle`, {}, { withCredentials: true });
      toast.success(`Ciclo ejecutado: ${response.data?.signal?.action?.toUpperCase?.() || 'HOLD'}`);
      loadData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al ejecutar ciclo');
    }
  };

  const handleStopBot = async (botId) => {
    try {
      await axios.post(`${API}/bots/${botId}/stop`, {}, { withCredentials: true });
      toast.success('Bot detenido');
      loadData();
    } catch (error) {
      toast.error('Error al detener bot');
    }
  };

  const handleDeleteBot = async (botId) => {
    if (!window.confirm('¿Desactivar esta instancia del bot?')) return;
    try {
      await axios.delete(`${API}/bots/${botId}`, { withCredentials: true });
      toast.success('Bot desactivado');
      loadData();
    } catch (error) {
      toast.error('Error al desactivar bot');
    }
  };

  const getBotInstance = (templateId) => userBotInstances.filter(b => b.bot_template_id === templateId);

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
      <div className="space-y-6" data-testid="bots-management-page">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Gestión de Bots de Trading</h1>
          <p className="text-[#A1A1AA] mt-1">
            Tienes {userBotInstances.length}/20 instancias activas |
            {' '}{userBotInstances.filter(b => b.status === 'running').length} ejecutándose
          </p>
        </div>

        {userBotInstances.length > 0 && (
          <div className="mb-8">
            <h2 className="text-xl font-bold text-white mb-4">Instancias Activas</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {userBotInstances.map((instance) => (
                <Card key={instance.bot_id} className="bg-[#121212] border-[#27272A]" data-testid={`bot-instance-${instance.bot_id}`}>
                  <CardHeader>
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <CardTitle className="text-white text-lg">{instance.name}</CardTitle>
                        <CardDescription className="uppercase text-xs">{instance.exchange_id}</CardDescription>
                      </div>
                      <span className={`px-2 py-1 rounded text-xs uppercase ${
                        instance.status === 'running' ? 'bg-[#00FF88]/10 text-[#00FF88]' :
                        instance.status === 'error' ? 'bg-red-500/10 text-red-500' :
                        'bg-[#52525B]/10 text-[#A1A1AA]'
                      }`}>
                        {instance.status}
                      </span>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-2 gap-3 text-sm">
                      <div>
                        <p className="text-[#A1A1AA]">Par</p>
                        <p className="text-white mono">{instance.symbol}</p>
                      </div>
                      <div>
                        <p className="text-[#A1A1AA]">Mercado</p>
                        <p className="text-white uppercase">{instance.market_type}</p>
                      </div>
                      <div>
                        <p className="text-[#A1A1AA]">Capital</p>
                        <p className="text-white mono">${Number(instance.capital_usd || 0).toFixed(2)}</p>
                      </div>
                      <div>
                        <p className="text-[#A1A1AA]">Leverage</p>
                        <p className="text-white mono">{instance.market_type === 'futures' ? `${instance.leverage}x` : '1x'}</p>
                      </div>
                      <div>
                        <p className="text-[#A1A1AA]">Histórico</p>
                        <p className="text-white mono">{instance.history_limit || 0} velas</p>
                      </div>
                      <div>
                        <p className="text-[#A1A1AA]">Timeframe</p>
                        <p className="text-white mono">{instance.timeframe || '1h'}</p>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                      <div className="bg-[#1E1E1E] p-3 rounded border border-[#27272A]">
                        <p className="text-xs text-[#A1A1AA] flex items-center gap-1"><Activity size={12} /> Señal actual</p>
                        <p className="text-lg font-bold text-white uppercase">{instance.last_signal || 'hold'}</p>
                        <p className="text-xs text-[#A1A1AA] mt-1">Confianza: {Number(instance.last_signal_confidence || 0).toFixed(2)}</p>
                      </div>
                      <div className="bg-[#1E1E1E] p-3 rounded border border-[#27272A]">
                        <p className="text-xs text-[#A1A1AA] flex items-center gap-1"><TrendingUp size={12} /> Rendimiento</p>
                        <p className={`text-lg font-bold mono ${Number(instance.total_profit_usd || 0) >= 0 ? 'text-positive' : 'text-negative'}`}>
                          ${Number(instance.total_profit_usd || 0).toFixed(2)}
                        </p>
                        <p className={`text-xs mono ${Number(instance.profit_loss_pct || 0) >= 0 ? 'text-positive' : 'text-negative'}`}>
                          {Number(instance.profit_loss_pct || 0).toFixed(2)}%
                        </p>
                      </div>
                    </div>

                    <div className="bg-[#1E1E1E] p-3 rounded border border-[#27272A] text-sm space-y-1">
                      <p className="text-[#A1A1AA]">Precio inicial: <span className="text-white mono">{instance.initial_price ? Number(instance.initial_price).toFixed(6) : '—'}</span></p>
                      <p className="text-[#A1A1AA]">Precio actual: <span className="text-white mono">{instance.current_price ? Number(instance.current_price).toFixed(6) : '—'}</span></p>
                      <p className="text-[#A1A1AA]">Cantidad operada: <span className="text-white mono">{instance.last_order_amount ? Number(instance.last_order_amount).toFixed(8) : '—'}</span></p>
                      <p className="text-[#A1A1AA]">Trades: <span className="text-white mono">{instance.total_trades || 0}</span> | Win rate: <span className="text-white mono">{Number(instance.win_rate || 0).toFixed(2)}%</span></p>
                      <p className="text-[#A1A1AA]">Motivo: <span className="text-white">{instance.last_signal_reason || 'Pendiente.'}</span></p>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      {instance.status === 'running' ? (
                        <>
                          <Button
                            onClick={() => handleRunCycle(instance.bot_id)}
                            className="flex-1 bg-[#00D4FF] text-black hover:bg-[#33DDFF]"
                          >
                            <Play size={14} className="mr-1" /> Ejecutar ciclo
                          </Button>
                          <Button
                            onClick={() => handleStopBot(instance.bot_id)}
                            className="flex-1 bg-red-500/10 text-red-500 border border-red-500/20 hover:bg-red-500/20"
                            data-testid={`stop-${instance.bot_id}`}
                          >
                            <Square size={14} className="mr-1" /> Detener
                          </Button>
                        </>
                      ) : (
                        <Button
                          onClick={() => handleStartBot(instance.bot_id)}
                          className="flex-1 bg-[#00FF88]/10 text-[#00FF88] border border-[#00FF88]/20 hover:bg-[#00FF88]/20"
                          data-testid={`start-${instance.bot_id}`}
                        >
                          <Play size={14} className="mr-1" /> Iniciar
                        </Button>
                      )}
                      <Button
                        onClick={() => handleDeleteBot(instance.bot_id)}
                        variant="outline"
                        className="border-[#27272A]"
                        data-testid={`delete-${instance.bot_id}`}
                      >
                        Desactivar
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        )}

        <div>
          <h2 className="text-xl font-bold text-white mb-4">Bots Disponibles (20 Estrategias)</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {availableBots.map((bot) => {
              const instances = getBotInstance(bot.bot_id);
              const isAvailable = bot.available;

              return (
                <Card
                  key={bot.bot_id}
                  className={`bg-[#121212] border-[#27272A] hover:border-[#3F3F46] transition-colors ${!isAvailable ? 'opacity-50' : ''}`}
                  data-testid={`bot-template-${bot.bot_id}`}
                >
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <CardTitle className="text-white text-base">{bot.name}</CardTitle>
                      {!isAvailable && (
                        <span className="text-xs bg-yellow-500/10 text-yellow-500 px-2 py-1 rounded">No instalado</span>
                      )}
                    </div>
                    <CardDescription className="text-xs min-h-[40px]">{bot.description}</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="mb-3 space-y-2">
                      <div>
                        <p className="text-[10px] uppercase tracking-wider text-[#A1A1AA] mb-1">Librerías</p>
                        <div className="flex flex-wrap gap-1">
                          {(bot.library_stack || []).map((lib) => (
                            <span key={lib} className="text-[10px] px-2 py-1 rounded bg-[#1E1E1E] text-[#00D4FF] border border-[#27272A]">
                              {lib}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-1">
                        {(bot.supported_market_types || []).map((marketType) => (
                          <span key={marketType} className="text-[10px] px-2 py-1 rounded bg-[#00FF88]/10 text-[#00FF88] uppercase">
                            {marketType}
                          </span>
                        ))}
                      </div>

                      {bot.training?.enabled && (
                        <p className="text-[11px] text-[#A1A1AA]">
                          Auto-training cada {bot.training.default_interval_hours || 24}h con histórico de {bot.training.lookback_days || 180} días
                        </p>
                      )}
                    </div>

                    {instances.length > 0 && (
                      <p className="text-xs text-[#A1A1AA] mb-3">
                        {instances.length} instancia{instances.length > 1 ? 's' : ''} activa{instances.length > 1 ? 's' : ''}
                      </p>
                    )}

                    <Button
                      onClick={() => handleConfigureBot(bot)}
                      disabled={!isAvailable || userBotInstances.length >= 20}
                      className="w-full bg-[#00D4FF] text-black hover:bg-[#33DDFF] disabled:opacity-50"
                      data-testid={`activate-${bot.bot_id}`}
                    >
                      <SettingsIcon size={14} className="mr-2" />
                      Activar Bot
                    </Button>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>

        <Card className="bg-[#1E1E1E] border-[#27272A]">
          <CardHeader>
            <div className="flex items-center gap-2">
              <Info className="text-[#00D4FF]" size={20} />
              <CardTitle className="text-white text-lg">Runtime coordinado</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="text-[#A1A1AA] text-sm space-y-2">
            <p>Cada bot usa la API del exchange conectado por el usuario, el símbolo elegido, tipo spot/futures, capital definido por el cliente, timeframe e histórico de velas.</p>
            <p>Al iniciar o ejecutar ciclo se recalculan señal <code className="mono text-[#00D4FF]">buy / sell / hold</code>, precio inicial, precio actual, cantidad, histórico y P&amp;L porcentual/USD.</p>
            <p className="text-white font-medium mt-4">📂 Los 20 templates siguen vinculados a su stack de librerías configurado: Stable-Baselines3, FinRL, vectorbt y Freqtrade.</p>
          </CardContent>
        </Card>

        <Dialog open={showConfigDialog} onOpenChange={setShowConfigDialog}>
          <DialogContent className="bg-[#121212] border-[#27272A] text-white max-w-md">
            <DialogHeader>
              <DialogTitle>Configurar {selectedBotTemplate?.name}</DialogTitle>
            </DialogHeader>

            <form onSubmit={handleActivateBot} className="space-y-4">
              <div>
                <Label>Exchange</Label>
                <Select value={configForm.exchange_id} onValueChange={(v) => setConfigForm({...configForm, exchange_id: v})}>
                  <SelectTrigger data-testid="config-exchange-select">
                    <SelectValue placeholder="Selecciona exchange" />
                  </SelectTrigger>
                  <SelectContent>
                    {exchanges.map((ex) => (
                      <SelectItem key={ex.key_id} value={ex.exchange_id}>
                        {ex.exchange_id.toUpperCase()}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label>Cripto / Par</Label>
                <Input
                  value={configForm.symbol}
                  onChange={(e) => setConfigForm({...configForm, symbol: e.target.value})}
                  placeholder="BTC/USDT"
                  data-testid="config-symbol-input"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label>Mercado</Label>
                  <Select value={configForm.market_type} onValueChange={(v) => setConfigForm({...configForm, market_type: v})}>
                    <SelectTrigger data-testid="config-market-type">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="spot">Spot</SelectItem>
                      <SelectItem value="futures">Futures</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Timeframe</Label>
                  <Select value={configForm.timeframe} onValueChange={(v) => setConfigForm({...configForm, timeframe: v})}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {['5m', '15m', '1h', '4h', '1d'].map(tf => (
                        <SelectItem key={tf} value={tf}>{tf}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label>Capital del cliente (USD)</Label>
                  <Input
                    type="number"
                    min="1"
                    step="0.01"
                    value={configForm.capital_usd}
                    onChange={(e) => setConfigForm({...configForm, capital_usd: e.target.value})}
                    placeholder="100"
                  />
                </div>
                <div>
                  <Label>Velas históricas</Label>
                  <Input
                    type="number"
                    min="50"
                    max="500"
                    step="1"
                    value={configForm.history_limit}
                    onChange={(e) => setConfigForm({...configForm, history_limit: e.target.value})}
                    placeholder="120"
                  />
                </div>
              </div>

              {configForm.market_type === 'futures' && (
                <div>
                  <Label>Apalancamiento: {configForm.leverage}x</Label>
                  <Input
                    type="range"
                    min="1"
                    max="125"
                    value={configForm.leverage}
                    onChange={(e) => setConfigForm({...configForm, leverage: parseInt(e.target.value)})}
                    className="w-full"
                  />
                  <div className="flex justify-between text-xs text-[#A1A1AA]">
                    <span>1x</span>
                    <span>125x</span>
                  </div>
                </div>
              )}

              <div className="bg-[#1E1E1E] p-3 rounded border border-[#27272A]">
                <p className="text-xs text-[#A1A1AA] mb-2">Parámetros de Estrategia base:</p>
                <pre className="text-xs text-white mono overflow-x-auto">
                  {JSON.stringify({
                    ...(selectedBotTemplate?.default_params || {}),
                    capital_usd: Number(configForm.capital_usd),
                    timeframe: configForm.timeframe,
                    history_limit: Number(configForm.history_limit)
                  }, null, 2)}
                </pre>
              </div>

              <div className="flex gap-3">
                <Button type="button" onClick={() => setShowConfigDialog(false)} variant="outline" className="flex-1">
                  Cancelar
                </Button>
                <Button
                  type="submit"
                  className="flex-1 bg-[#00D4FF] text-black"
                  disabled={!configForm.exchange_id || Number(configForm.capital_usd) <= 0}
                  data-testid="submit-bot-config"
                >
                  Activar Bot
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>
    </Layout>
  );
};

export default BotsManagement;
