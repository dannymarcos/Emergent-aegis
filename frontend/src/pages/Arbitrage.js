import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { ArrowRight, Send, AlertTriangle } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const ArbitrageManager = () => {
  const [opportunities, setOpportunities] = useState([]);
  const [exchanges, setExchanges] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showTransferDialog, setShowTransferDialog] = useState(false);
  const [selectedOpp, setSelectedOpp] = useState(null);
  const [transferForm, setTransferForm] = useState({
    from_exchange: '',
    to_exchange: '',
    currency: '',
    amount: ''
  });
  const [transferring, setTransferring] = useState(false);

  useEffect(() => {
    loadData();
    const interval = setInterval(loadOpportunities, 30000);
    return () => clearInterval(interval);
  }, []);

  const loadData = async () => {
    try {
      const [oppsRes, exchangesRes] = await Promise.all([
        axios.get(`${API}/arbitrage/opportunities`, { withCredentials: true }),
        axios.get(`${API}/exchanges/keys`, { withCredentials: true })
      ]);
      
      setOpportunities(oppsRes.data.opportunities);
      setExchanges(exchangesRes.data.keys.filter(k => k.is_connected));
    } catch (error) {
      if (!loading) toast.error('Error al cargar oportunidades');
    } finally {
      setLoading(false);
    }
  };

  const loadOpportunities = async () => {
    try {
      const response = await axios.get(`${API}/arbitrage/opportunities`, { withCredentials: true });
      setOpportunities(response.data.opportunities);
    } catch (error) {
      console.error('Error loading opportunities:', error);
    }
  };

  const handleInitiateTransfer = (opp) => {
    setSelectedOpp(opp);
    const [base] = opp.symbol.split('/');
    setTransferForm({
      from_exchange: opp.buy_exchange,
      to_exchange: opp.sell_exchange,
      currency: base,
      amount: ''
    });
    setShowTransferDialog(true);
  };

  const handleTransfer = async (e) => {
    e.preventDefault();
    setTransferring(true);

    try {
      const response = await axios.post(
        `${API}/arbitrage/transfer`,
        {
          from_exchange: transferForm.from_exchange,
          to_exchange: transferForm.to_exchange,
          currency: transferForm.currency,
          amount: parseFloat(transferForm.amount)
        },
        { withCredentials: true }
      );

      toast.success(response.data.message);
      toast.info(response.data.estimated_arrival);
      setShowTransferDialog(false);
      setTransferForm({ from_exchange: '', to_exchange: '', currency: '', amount: '' });
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al transferir');
    } finally {
      setTransferring(false);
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
      <div className="space-y-6" data-testid="arbitrage-manager-page">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Arbitraje entre Exchanges</h1>
          <p className="text-[#A1A1AA] mt-1">
            Diferencias de precio en tiempo real | {opportunities.length} oportunidades detectadas
          </p>
        </div>

        {exchanges.length < 2 && (
          <div className="bg-yellow-500/10 border border-yellow-500/20 rounded-sm p-4">
            <div className="flex items-center gap-3">
              <AlertTriangle className="text-yellow-500" size={20} />
              <p className="text-yellow-500">
                Necesitas al menos 2 exchanges conectados para detectar oportunidades de arbitraje.
              </p>
            </div>
          </div>
        )}

        {opportunities.length === 0 ? (
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-12 text-center">
            <p className="text-[#A1A1AA]">
              {exchanges.length < 2 
                ? 'Conecta más exchanges en Configuración para encontrar oportunidades'
                : 'No hay oportunidades de arbitraje rentables en este momento'}
            </p>
            <p className="text-sm text-[#52525B] mt-2">
              Las oportunidades se actualizan cada 30 segundos
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {opportunities.map((opp, idx) => (
              <div 
                key={idx} 
                className="bg-[#121212] border border-[#27272A] rounded-sm p-6 hover:border-[#3F3F46] transition-colors"
                data-testid={`arbitrage-opp-${idx}`}
              >
                <div className="grid grid-cols-1 md:grid-cols-6 gap-4 items-center">
                  {/* Símbolo */}
                  <div>
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Par</p>
                    <p className="text-lg font-bold text-white mono">{opp.symbol}</p>
                  </div>

                  {/* Exchange Compra */}
                  <div>
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Comprar en</p>
                    <p className="text-white font-medium">{opp.buy_exchange}</p>
                    <p className="text-sm mono text-positive">${opp.buy_price.toFixed(2)}</p>
                  </div>

                  {/* Flecha */}
                  <div className="flex justify-center">
                    <ArrowRight className="text-[#00D4FF]" size={32} />
                  </div>

                  {/* Exchange Venta */}
                  <div>
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Vender en</p>
                    <p className="text-white font-medium">{opp.sell_exchange}</p>
                    <p className="text-sm mono text-negative">${opp.sell_price.toFixed(2)}</p>
                  </div>

                  {/* Ganancia */}
                  <div className="text-center">
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Ganancia Potencial</p>
                    <p className="text-3xl font-bold text-positive mono">+{opp.profit_percentage}%</p>
                  </div>

                  {/* Acción */}
                  <div>
                    <Button
                      onClick={() => handleInitiateTransfer(opp)}
                      className="w-full bg-[#00D4FF] text-black hover:bg-[#33DDFF]"
                      data-testid={`execute-arbitrage-${idx}`}
                    >
                      <Send size={16} className="mr-2" />
                      Ejecutar
                    </Button>
                  </div>
                </div>

                {/* Advertencia */}
                <div className="mt-4 bg-[#1E1E1E] p-3 rounded border border-[#27272A]">
                  <p className="text-xs text-[#A1A1AA]">
                    <strong>Nota:</strong> Considera fees de trading (~0.1-0.2% por lado) y fees de transferencia blockchain.
                    Ganancia neta estimada: <span className="text-positive">~{Math.max(0, opp.profit_percentage - 0.5).toFixed(2)}%</span>
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Dialog de Transferencia */}
        <Dialog open={showTransferDialog} onOpenChange={setShowTransferDialog}>
          <DialogContent className="bg-[#121212] border-[#27272A] text-white max-w-md">
            <DialogHeader>
              <DialogTitle>Transferir para Arbitraje</DialogTitle>
            </DialogHeader>

            <form onSubmit={handleTransfer} className="space-y-4">
              {selectedOpp && (
                <div className="bg-[#1E1E1E] p-4 rounded border border-[#27272A]">
                  <p className="text-sm text-[#A1A1AA] mb-2">Oportunidad Seleccionada</p>
                  <p className="text-lg font-bold text-white">{selectedOpp.symbol}</p>
                  <p className="text-positive text-xl mono">+{selectedOpp.profit_percentage}%</p>
                </div>
              )}

              <div>
                <Label>Desde Exchange</Label>
                <Select value={transferForm.from_exchange} onValueChange={(v) => setTransferForm({...transferForm, from_exchange: v})}>
                  <SelectTrigger>
                    <SelectValue />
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
                <Label>Hacia Exchange</Label>
                <Select value={transferForm.to_exchange} onValueChange={(v) => setTransferForm({...transferForm, to_exchange: v})}>
                  <SelectTrigger>
                    <SelectValue />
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
                <Label>Moneda</Label>
                <Input
                  value={transferForm.currency}
                  onChange={(e) => setTransferForm({...transferForm, currency: e.target.value.toUpperCase()})}
                  placeholder="BTC, ETH, etc."
                  required
                />
              </div>

              <div>
                <Label>Cantidad</Label>
                <Input
                  type="number"
                  step="any"
                  value={transferForm.amount}
                  onChange={(e) => setTransferForm({...transferForm, amount: e.target.value})}
                  placeholder="0.001"
                  required
                />
              </div>

              <div className="bg-red-500/10 border border-red-500/20 rounded p-3">
                <p className="text-xs text-red-400">
                  <strong>Advertencia:</strong> La transferencia implica fees de blockchain y puede tardar 10-30 minutos.
                  Asegúrate de tener fondos suficientes y verifica las direcciones de depósito.
                </p>
              </div>

              <div className="flex gap-3">
                <Button 
                  type="button" 
                  onClick={() => setShowTransferDialog(false)} 
                  variant="outline" 
                  className="flex-1"
                  disabled={transferring}
                >
                  Cancelar
                </Button>
                <Button 
                  type="submit" 
                  className="flex-1 bg-[#00D4FF] text-black"
                  disabled={transferring}
                >
                  {transferring ? 'Transfiriendo...' : 'Confirmar Transferencia'}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>

        {/* Info adicional */}
        <div className="bg-[#1E1E1E] border border-[#27272A] rounded-sm p-6">
          <h3 className="text-white font-bold mb-3">Cómo Funciona el Arbitraje</h3>
          <div className="space-y-2 text-sm text-[#A1A1AA]">
            <p>1. Compra la criptomoneda en el exchange con menor precio</p>
            <p>2. Transfiere la criptomoneda al exchange con mayor precio</p>
            <p>3. Vende la criptomoneda y captura la diferencia de precio</p>
            <p className="text-yellow-500 mt-4">
              ⚠️ Ten en cuenta: Fees de trading, fees de red blockchain, slippage y tiempo de confirmación
            </p>
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default ArbitrageManager;