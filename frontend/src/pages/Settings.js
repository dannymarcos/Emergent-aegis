import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Plus, Trash2, CheckCircle, XCircle, Copy, Wallet, Share2 } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Settings = () => {
  const [exchanges, setExchanges] = useState([]);
  const [supportedExchanges, setSupportedExchanges] = useState([]);
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [loading, setLoading] = useState(true);
  const [formData, setFormData] = useState({
    exchange_id: '',
    api_key: '',
    api_secret: '',
    api_passphrase: '',
    testnet: false
  });
  const [billingProfile, setBillingProfile] = useState({
    referral_link: '',
    referral_code: '',
    referred_by_code: '',
    payout_wallet_address: '',
    referral_wallet_address: '',
    platform_wallet_address: '',
    platform_commission_pct: 20,
    referral_share_pct: 5,
    platform_commissions_paid_usd: 0,
    referral_earnings_usd: 0,
    referral_conversions: 0
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [exchangesRes, supportedRes, billingRes] = await Promise.all([
        axios.get(`${API}/exchanges/keys`, { withCredentials: true }),
        axios.get(`${API}/exchanges`, { withCredentials: true }),
        axios.get(`${API}/profile/billing`, { withCredentials: true })
      ]);
      setExchanges(exchangesRes.data.keys);
      setSupportedExchanges(supportedRes.data.exchanges);
      setBillingProfile(billingRes.data.profile);
    } catch (error) {
      toast.error('Failed to load settings');
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/exchanges/keys`, formData, { withCredentials: true });
      toast.success('Exchange connected successfully');
      setShowAddDialog(false);
      loadData();
      setFormData({ exchange_id: '', api_key: '', api_secret: '', api_passphrase: '', testnet: false });
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to connect exchange');
    }
  };

  const handleDelete = async (keyId) => {
    if (!window.confirm('Are you sure you want to disconnect this exchange?')) return;
    try {
      await axios.delete(`${API}/exchanges/keys/${keyId}`, { withCredentials: true });
      toast.success('Exchange disconnected');
      loadData();
    } catch (error) {
      toast.error('Failed to disconnect exchange');
    }
  };

  const handleSaveBilling = async () => {
    try {
      const response = await axios.put(`${API}/profile/billing`, {
        payout_wallet_address: billingProfile.payout_wallet_address || null,
        referral_wallet_address: billingProfile.referral_wallet_address || null,
      }, { withCredentials: true });
      setBillingProfile(response.data.profile);
      toast.success('Billing profile updated');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update billing profile');
    }
  };

  const copyText = async (value, label) => {
    try {
      await navigator.clipboard.writeText(value);
      toast.success(`${label} copied`);
    } catch {
      toast.error(`Failed to copy ${label}`);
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
      <div className="space-y-6" data-testid="settings-page">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Settings</h1>
          <p className="text-[#A1A1AA] mt-1">Manage your account, wallets and exchange connections</p>
        </div>

        <Tabs defaultValue="exchanges" className="space-y-6">
          <TabsList className="bg-[#121212] border border-[#27272A]">
            <TabsTrigger value="exchanges">Exchanges</TabsTrigger>
            <TabsTrigger value="profile">Billing & Referrals</TabsTrigger>
          </TabsList>

          <TabsContent value="exchanges" className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold text-white">Connected Exchanges</h2>
                <p className="text-sm text-[#A1A1AA]">Manage your exchange API connections</p>
              </div>
              <Button
                onClick={() => setShowAddDialog(true)}
                data-testid="add-exchange-button"
                className="bg-[#00D4FF] text-black hover:bg-[#33DDFF] font-bold uppercase tracking-wider text-xs px-6 py-3 rounded-sm shadow-[0_0_15px_rgba(0,212,255,0.3)] transition-all"
              >
                <Plus size={16} className="mr-2" /> Add Exchange
              </Button>
            </div>

            {exchanges.length === 0 ? (
              <div className="bg-[#121212] border border-[#27272A] rounded-sm p-12 text-center">
                <p className="text-[#A1A1AA] mb-4">No exchanges connected</p>
                <Button onClick={() => setShowAddDialog(true)} className="bg-[#00D4FF] text-black">
                  Connect Your First Exchange
                </Button>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {exchanges.map((ex) => (
                  <div key={ex.key_id} className="bg-[#121212] border border-[#27272A] rounded-sm p-6 hover:border-[#3F3F46] transition-colors" data-testid={`exchange-card-${ex.exchange_id}`}>
                    <div className="flex items-start justify-between mb-4">
                      <div>
                        <h3 className="text-lg font-bold text-white capitalize">{ex.exchange_id}</h3>
                        <p className="text-xs text-[#A1A1AA]">API Key: {ex.api_key.substring(0, 8)}***</p>
                      </div>
                      {ex.is_connected ? (
                        <CheckCircle className="text-positive" size={20} />
                      ) : (
                        <XCircle className="text-negative" size={20} />
                      )}
                    </div>
                    <div className="flex justify-between items-center">
                      <span className={`text-xs px-2 py-1 rounded ${ex.is_connected ? 'bg-[#00FF88]/10 text-[#00FF88]' : 'bg-red-500/10 text-red-500'}`}>
                        {ex.is_connected ? 'Connected' : 'Disconnected'}
                      </span>
                      <Button
                        onClick={() => handleDelete(ex.key_id)}
                        className="bg-[#1E1E1E] text-red-500 border border-[#27272A] hover:border-red-500 px-3 py-2"
                        data-testid={`delete-exchange-${ex.key_id}`}
                      >
                        <Trash2 size={14} />
                      </Button>
                    </div>
                    <div className="mt-4 grid grid-cols-2 gap-2 text-[11px]">
                      {Object.entries(ex.capabilities || {}).slice(0, 6).map(([key, value]) => (
                        <div key={key} className="bg-[#1E1E1E] border border-[#27272A] rounded px-2 py-1 flex items-center justify-between">
                          <span className="text-[#A1A1AA] uppercase">{key.replaceAll('_', ' ')}</span>
                          <span className={value ? 'text-positive' : 'text-negative'}>{value ? 'YES' : 'NO'}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          <TabsContent value="profile" className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-[#121212] border border-[#27272A] rounded-sm p-5">
                <p className="text-xs text-[#A1A1AA] uppercase">Platform fee</p>
                <p className="text-2xl font-bold text-white mt-2">{Number(billingProfile.platform_commission_pct || 0).toFixed(2)}%</p>
                <p className="text-xs text-[#A1A1AA] mt-1">sobre ganancias netas generadas en plataforma</p>
              </div>
              <div className="bg-[#121212] border border-[#27272A] rounded-sm p-5">
                <p className="text-xs text-[#A1A1AA] uppercase">Referral share</p>
                <p className="text-2xl font-bold text-white mt-2">{Number(billingProfile.referral_share_pct || 0).toFixed(2)}%</p>
                <p className="text-xs text-[#A1A1AA] mt-1">del fee de plataforma se distribuye al referido</p>
              </div>
              <div className="bg-[#121212] border border-[#27272A] rounded-sm p-5">
                <p className="text-xs text-[#A1A1AA] uppercase">Referral earnings</p>
                <p className="text-2xl font-bold text-positive mt-2">${Number(billingProfile.referral_earnings_usd || 0).toFixed(2)}</p>
                <p className="text-xs text-[#A1A1AA] mt-1">conversiones: {billingProfile.referral_conversions || 0}</p>
              </div>
            </div>

            <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6 space-y-5">
              <div>
                <h2 className="text-xl font-bold text-white mb-1">Wallets & Referral</h2>
                <p className="text-sm text-[#A1A1AA]">Define dónde recibes pagos de referral y dónde debes depositar las comisiones de plataforma.</p>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label className="text-white flex items-center gap-2"><Wallet size={16} /> Wallet para cobros / retiros</Label>
                  <Input
                    value={billingProfile.payout_wallet_address || ''}
                    onChange={(e) => setBillingProfile((prev) => ({ ...prev, payout_wallet_address: e.target.value }))}
                    placeholder="Tu dirección de billetera para cobros"
                  />
                </div>
                <div className="space-y-2">
                  <Label className="text-white flex items-center gap-2"><Share2 size={16} /> Wallet para bonos de referido</Label>
                  <Input
                    value={billingProfile.referral_wallet_address || ''}
                    onChange={(e) => setBillingProfile((prev) => ({ ...prev, referral_wallet_address: e.target.value }))}
                    placeholder="Tu dirección para recibir referidos"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-[#1E1E1E] border border-[#27272A] rounded p-4 space-y-2">
                  <p className="text-xs text-[#A1A1AA] uppercase">Tu código de referido</p>
                  <div className="flex gap-2">
                    <Input value={billingProfile.referral_code || ''} readOnly />
                    <Button type="button" variant="outline" onClick={() => copyText(billingProfile.referral_code || '', 'Referral code')}>
                      <Copy size={14} />
                    </Button>
                  </div>
                </div>
                <div className="bg-[#1E1E1E] border border-[#27272A] rounded p-4 space-y-2">
                  <p className="text-xs text-[#A1A1AA] uppercase">Link de referido</p>
                  <div className="flex gap-2">
                    <Input value={billingProfile.referral_link || ''} readOnly />
                    <Button type="button" variant="outline" onClick={() => copyText(billingProfile.referral_link || '', 'Referral link')}>
                      <Copy size={14} />
                    </Button>
                  </div>
                </div>
              </div>

              <div className="bg-[#1E1E1E] border border-[#27272A] rounded p-4 space-y-1">
                <p className="text-xs text-[#A1A1AA] uppercase">Dirección de depósito de la plataforma</p>
                <div className="flex gap-2">
                  <Input value={billingProfile.platform_wallet_address || 'Pendiente de configurar por admin'} readOnly />
                  <Button type="button" variant="outline" onClick={() => copyText(billingProfile.platform_wallet_address || '', 'Platform wallet')} disabled={!billingProfile.platform_wallet_address}>
                    <Copy size={14} />
                  </Button>
                </div>
                <p className="text-xs text-[#A1A1AA]">Tus ganancias positivas generan una comisión automática de plataforma y el admin controla esta dirección desde su panel.</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-[#1E1E1E] border border-[#27272A] rounded p-4">
                  <p className="text-xs text-[#A1A1AA] uppercase">Comisiones pagadas</p>
                  <p className="text-xl font-bold text-white mt-2">${Number(billingProfile.platform_commissions_paid_usd || 0).toFixed(2)}</p>
                </div>
                <div className="bg-[#1E1E1E] border border-[#27272A] rounded p-4">
                  <p className="text-xs text-[#A1A1AA] uppercase">Te refirió</p>
                  <p className="text-xl font-bold text-white mt-2">{billingProfile.referred_by_code || 'Sin referente'}</p>
                </div>
              </div>

              <Button onClick={handleSaveBilling} className="bg-[#00D4FF] text-black">
                Guardar configuración de billing
              </Button>
            </div>
          </TabsContent>
        </Tabs>

        <Dialog open={showAddDialog} onOpenChange={setShowAddDialog}>
          <DialogContent className="bg-[#121212] border-[#27272A] text-white max-w-md">
            <DialogHeader>
              <DialogTitle>Connect Exchange</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleAdd} className="space-y-4">
              <div>
                <Label>Exchange</Label>
                <Select value={formData.exchange_id} onValueChange={(v) => setFormData({...formData, exchange_id: v})}>
                  <SelectTrigger data-testid="select-exchange">
                    <SelectValue placeholder="Select exchange" />
                  </SelectTrigger>
                  <SelectContent>
                    {supportedExchanges.map((ex) => (
                      <SelectItem key={ex} value={ex}>{ex}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>API Key</Label>
                <Input value={formData.api_key} onChange={(e) => setFormData({...formData, api_key: e.target.value})} required data-testid="api-key-input" placeholder="Your API key" />
              </div>
              <div>
                <Label>API Secret</Label>
                <Input type="password" value={formData.api_secret} onChange={(e) => setFormData({...formData, api_secret: e.target.value})} required data-testid="api-secret-input" placeholder="Your API secret" />
              </div>
              <div>
                <Label>API Passphrase (Optional)</Label>
                <Input value={formData.api_passphrase} onChange={(e) => setFormData({...formData, api_passphrase: e.target.value})} placeholder="Required for some exchanges" />
              </div>
              <Button type="submit" className="w-full bg-[#00D4FF] text-black" data-testid="submit-add-exchange">
                Connect Exchange
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>
    </Layout>
  );
};

export default Settings;
