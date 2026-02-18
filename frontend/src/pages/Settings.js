import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Plus, Trash2, CheckCircle, XCircle } from 'lucide-react';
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

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [exchangesRes, supportedRes] = await Promise.all([
        axios.get(`${API}/exchanges/keys`, { withCredentials: true }),
        axios.get(`${API}/exchanges`, { withCredentials: true })
      ]);
      setExchanges(exchangesRes.data.keys);
      setSupportedExchanges(supportedRes.data.exchanges);
    } catch (error) {
      toast.error('Failed to load exchanges');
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
          <p className="text-[#A1A1AA] mt-1">Manage your account and exchange connections</p>
        </div>

        <Tabs defaultValue="exchanges" className="space-y-6">
          <TabsList className="bg-[#121212] border border-[#27272A]">
            <TabsTrigger value="exchanges">Exchanges</TabsTrigger>
            <TabsTrigger value="profile">Profile</TabsTrigger>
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
                      <span className={`text-xs px-2 py-1 rounded ${
                        ex.is_connected ? 'bg-[#00FF88]/10 text-[#00FF88]' : 'bg-red-500/10 text-red-500'
                      }`}>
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
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          <TabsContent value="profile">
            <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
              <h2 className="text-xl font-bold text-white mb-4">Profile Settings</h2>
              <p className="text-[#A1A1AA]">Profile management coming soon...</p>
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
                <Input
                  value={formData.api_key}
                  onChange={(e) => setFormData({...formData, api_key: e.target.value})}
                  required
                  data-testid="api-key-input"
                  placeholder="Your API key"
                />
              </div>
              <div>
                <Label>API Secret</Label>
                <Input
                  type="password"
                  value={formData.api_secret}
                  onChange={(e) => setFormData({...formData, api_secret: e.target.value})}
                  required
                  data-testid="api-secret-input"
                  placeholder="Your API secret"
                />
              </div>
              <div>
                <Label>API Passphrase (Optional)</Label>
                <Input
                  value={formData.api_passphrase}
                  onChange={(e) => setFormData({...formData, api_passphrase: e.target.value})}
                  placeholder="Required for some exchanges"
                />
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