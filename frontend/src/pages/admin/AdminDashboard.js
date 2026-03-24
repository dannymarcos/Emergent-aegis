import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Users, DollarSign, TrendingUp, CheckCircle, XCircle, Wallet, Share2 } from 'lucide-react';
import { toast } from 'sonner';
import { ResponsiveContainer, AreaChart, Area, CartesianGrid, XAxis, YAxis, Tooltip, BarChart, Bar, Legend } from 'recharts';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AdminDashboard = () => {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [pendingUsers, setPendingUsers] = useState([]);
  const [botCatalog, setBotCatalog] = useState([]);
  const [pipelineStatus, setPipelineStatus] = useState(null);
  const [profitShares, setProfitShares] = useState([]);
  const [trainingConfig, setTrainingConfig] = useState({
    auto_training_enabled: true,
    training_interval_hours: 2,
    historical_lookback_days: 180,
    supported_libraries: ['Stable-Baselines3', 'FinRL', 'vectorbt', 'Freqtrade'],
    last_training_status: 'not_started',
    last_training_at: null
  });
  const [billingConfig, setBillingConfig] = useState({
    commission_enabled: true,
    platform_commission_pct: 20,
    referral_share_pct: 5,
    platform_wallet_address: '',
    referral_base_url: window.location.origin,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [statsRes, usersRes, pendingRes, botsRes, trainingRes, pipelineRes, billingRes] = await Promise.all([
        axios.get(`${API}/admin/stats`, { withCredentials: true }),
        axios.get(`${API}/admin/users`, { withCredentials: true }),
        axios.get(`${API}/admin/pending-users`, { withCredentials: true }),
        axios.get(`${API}/admin/bots/catalog`, { withCredentials: true }),
        axios.get(`${API}/admin/bots/training-config`, { withCredentials: true }),
        axios.get(`${API}/admin/aegisia/pipeline/status`, { withCredentials: true }),
        axios.get(`${API}/admin/billing/config`, { withCredentials: true })
      ]);

      setStats(statsRes.data);
      setUsers(usersRes.data.users);
      setPendingUsers(pendingRes.data.users);
      setBotCatalog(botsRes.data.bots || []);
      setTrainingConfig((prev) => ({ ...prev, ...trainingRes.data }));
      setPipelineStatus(pipelineRes.data);
      setBillingConfig((prev) => ({ ...prev, ...(billingRes.data.config || {}) }));
      setProfitShares(billingRes.data.recent_profit_shares || []);
    } catch (error) {
      toast.error('Error al cargar datos del panel');
    } finally {
      setLoading(false);
    }
  };

  const handleApproveUser = async (userId) => {
    try {
      await axios.post(`${API}/admin/approve-user/${userId}`, {}, { withCredentials: true });
      toast.success('Usuario aprobado');
      loadData();
    } catch (error) {
      toast.error('Error al aprobar usuario');
    }
  };

  const handleRejectUser = async (userId) => {
    try {
      await axios.post(`${API}/admin/reject-user/${userId}`, {}, { withCredentials: true });
      toast.success('Usuario rechazado');
      loadData();
    } catch (error) {
      toast.error('Error al rechazar usuario');
    }
  };

  const handleSaveTrainingConfig = async () => {
    try {
      const response = await axios.put(`${API}/admin/bots/training-config`, trainingConfig, { withCredentials: true });
      setTrainingConfig((prev) => ({ ...prev, ...response.data.config }));
      toast.success('Configuración de entrenamiento guardada');
    } catch (error) {
      toast.error('Error al guardar configuración de entrenamiento');
    }
  };

  const handleQueueRetraining = async () => {
    try {
      const response = await axios.post(`${API}/admin/bots/retrain`, {}, { withCredentials: true });
      setTrainingConfig((prev) => ({ ...prev, last_training_status: response.data.status, last_training_at: response.data.requested_at }));
      toast.success('Reentrenamiento global encolado');
    } catch (error) {
      toast.error('Error al encolar reentrenamiento');
    }
  };

  const handleSaveBillingConfig = async () => {
    try {
      const response = await axios.put(`${API}/admin/billing/config`, billingConfig, { withCredentials: true });
      setBillingConfig(response.data.config);
      setProfitShares(response.data.recent_profit_shares || []);
      toast.success('Billing config guardada');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al guardar billing config');
    }
  };

  const runPipelineAction = async (endpoint, successMessage) => {
    try {
      await axios.post(`${API}${endpoint}`, {}, { withCredentials: true });
      toast.success(successMessage);
      loadData();
    } catch (error) {
      toast.error('Error ejecutando pipeline');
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

  const daily = stats?.analytics?.daily || [];
  const monthly = stats?.analytics?.monthly || [];

  return (
    <Layout>
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Panel Administrativo</h1>
          <p className="text-[#A1A1AA] mt-1">Gestión de usuarios, cobros, referidos, estadísticas y entrenamiento</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
          <Card className="bg-[#121212] border-[#27272A]"><CardHeader><CardTitle className="text-white flex items-center gap-2"><Users size={20} />Total Usuarios</CardTitle></CardHeader><CardContent><p className="text-3xl font-bold text-white mono">{stats?.total_users || 0}</p></CardContent></Card>
          <Card className="bg-[#121212] border-[#27272A]"><CardHeader><CardTitle className="text-white flex items-center gap-2"><DollarSign size={20} />P&amp;L Total</CardTitle></CardHeader><CardContent><p className={`text-3xl font-bold mono ${stats?.total_pnl >= 0 ? 'text-positive' : 'text-negative'}`}>${stats?.total_pnl?.toFixed(2) || '0.00'}</p></CardContent></Card>
          <Card className="bg-[#121212] border-[#27272A]"><CardHeader><CardTitle className="text-white flex items-center gap-2"><Wallet size={20} />Comisiones</CardTitle></CardHeader><CardContent><p className="text-3xl font-bold text-white mono">${Number(stats?.total_commissions_usd || 0).toFixed(2)}</p></CardContent></Card>
          <Card className="bg-[#121212] border-[#27272A]"><CardHeader><CardTitle className="text-white flex items-center gap-2"><Share2 size={20} />Referidos</CardTitle></CardHeader><CardContent><p className="text-3xl font-bold text-white mono">{stats?.total_referrals || 0}</p><p className="text-xs text-[#A1A1AA] mt-2">Rewards: ${Number(stats?.total_referral_rewards_usd || 0).toFixed(2)}</p></CardContent></Card>
          <Card className="bg-[#121212] border-[#27272A]"><CardHeader><CardTitle className="text-white flex items-center gap-2"><TrendingUp size={20} />Bots Activos</CardTitle></CardHeader><CardContent><p className="text-3xl font-bold text-white mono">{stats?.active_bots || 0}</p></CardContent></Card>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <Card className="bg-[#121212] border-[#27272A]"><CardHeader><CardTitle className="text-white">P&amp;L Diario Global</CardTitle></CardHeader><CardContent><div className="h-72"><ResponsiveContainer width="100%" height="100%"><AreaChart data={daily}><CartesianGrid strokeDasharray="3 3" stroke="#27272A" /><XAxis dataKey="period" stroke="#A1A1AA" /><YAxis stroke="#A1A1AA" /><Tooltip /><Area type="monotone" dataKey="profit_loss_usd" stroke="#00D4FF" fill="#00D4FF33" /></AreaChart></ResponsiveContainer></div></CardContent></Card>
          <Card className="bg-[#121212] border-[#27272A]"><CardHeader><CardTitle className="text-white">Operaciones Mensuales Globales</CardTitle></CardHeader><CardContent><div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={monthly}><CartesianGrid strokeDasharray="3 3" stroke="#27272A" /><XAxis dataKey="period" stroke="#A1A1AA" /><YAxis stroke="#A1A1AA" /><Tooltip /><Legend /><Bar dataKey="operations" fill="#00D4FF" /><Bar dataKey="winning_operations" fill="#00FF88" /><Bar dataKey="losing_operations" fill="#EF4444" /></BarChart></ResponsiveContainer></div></CardContent></Card>
        </div>

        {pendingUsers.length > 0 && (
          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader><CardTitle className="text-white">Usuarios Pendientes de Aprobación</CardTitle></CardHeader>
            <CardContent>
              <div className="space-y-3">
                {pendingUsers.map((user) => (
                  <div key={user.user_id} className="flex items-center justify-between p-4 bg-[#1E1E1E] rounded border border-[#27272A]">
                    <div>
                      <p className="text-white font-medium">{user.name}</p>
                      <p className="text-sm text-[#A1A1AA]">{user.email}</p>
                      <p className="text-xs text-[#52525B]">Registrado: {new Date(user.created_at).toLocaleDateString()}</p>
                    </div>
                    <div className="flex gap-2">
                      <Button onClick={() => handleApproveUser(user.user_id)} className="bg-[#00FF88]/10 text-[#00FF88] border border-[#00FF88]/20 hover:bg-[#00FF88]/20"><CheckCircle size={16} className="mr-1" /> Aprobar</Button>
                      <Button onClick={() => handleRejectUser(user.user_id)} className="bg-red-500/10 text-red-500 border border-red-500/20 hover:bg-red-500/20"><XCircle size={16} className="mr-1" /> Rechazar</Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader><CardTitle className="text-white">Sistema de Cobros y Referidos</CardTitle></CardHeader>
          <CardContent className="space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
              <div><Label className="text-white">Cobro automático habilitado</Label><div className="mt-3"><Switch checked={!!billingConfig.commission_enabled} onCheckedChange={(checked) => setBillingConfig((prev) => ({ ...prev, commission_enabled: checked }))} /></div></div>
              <div><Label className="text-white">Comisión plataforma (%)</Label><Input type="number" min="0" max="100" value={billingConfig.platform_commission_pct} onChange={(e) => setBillingConfig((prev) => ({ ...prev, platform_commission_pct: Number(e.target.value) || 0 }))} className="mt-2 bg-[#1E1E1E] border-[#27272A] text-white" /></div>
              <div><Label className="text-white">Porción para referidos (%)</Label><Input type="number" min="0" max="100" value={billingConfig.referral_share_pct} onChange={(e) => setBillingConfig((prev) => ({ ...prev, referral_share_pct: Number(e.target.value) || 0 }))} className="mt-2 bg-[#1E1E1E] border-[#27272A] text-white" /></div>
              <div><Label className="text-white">Base URL referido</Label><Input value={billingConfig.referral_base_url || ''} onChange={(e) => setBillingConfig((prev) => ({ ...prev, referral_base_url: e.target.value }))} className="mt-2 bg-[#1E1E1E] border-[#27272A] text-white" /></div>
            </div>
            <div>
              <Label className="text-white">Wallet destino de la plataforma</Label>
              <Input value={billingConfig.platform_wallet_address || ''} onChange={(e) => setBillingConfig((prev) => ({ ...prev, platform_wallet_address: e.target.value }))} className="mt-2 bg-[#1E1E1E] border-[#27272A] text-white" placeholder="Dirección de billetera donde deben depositar" />
            </div>
            <Button onClick={handleSaveBillingConfig} className="bg-[#00D4FF] text-black">Guardar billing config</Button>
          </CardContent>
        </Card>

        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader><CardTitle className="text-white">Entrenamiento Automático de Bots</CardTitle></CardHeader>
          <CardContent className="space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-[#1E1E1E] border border-[#27272A] rounded p-4"><p className="text-xs text-[#A1A1AA] uppercase">Estado</p><p className="text-lg text-white font-semibold capitalize">{trainingConfig.last_training_status || 'not_started'}</p></div>
              <div className="bg-[#1E1E1E] border border-[#27272A] rounded p-4"><p className="text-xs text-[#A1A1AA] uppercase">Último disparo</p><p className="text-sm text-white">{trainingConfig.last_training_at ? new Date(trainingConfig.last_training_at).toLocaleString() : 'Sin ejecuciones'}</p></div>
              <div className="bg-[#1E1E1E] border border-[#27272A] rounded p-4"><p className="text-xs text-[#A1A1AA] uppercase">Librerías</p><p className="text-sm text-white">{(trainingConfig.supported_libraries || []).join(' • ')}</p></div>
            </div>
            <div className="flex items-center justify-between border border-[#27272A] rounded p-4 bg-[#1E1E1E]">
              <div><Label className="text-white">Auto-training habilitado</Label><p className="text-xs text-[#A1A1AA] mt-1">Permite reentrenar bots con histórico según la frecuencia definida.</p></div>
              <Switch checked={!!trainingConfig.auto_training_enabled} onCheckedChange={(checked) => setTrainingConfig((prev) => ({ ...prev, auto_training_enabled: checked }))} />
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div><Label className="text-white">Intervalo de entrenamiento (horas)</Label><Input type="number" min="1" value={trainingConfig.training_interval_hours} onChange={(e) => setTrainingConfig((prev) => ({ ...prev, training_interval_hours: Number(e.target.value) || 1 }))} className="mt-2 bg-[#1E1E1E] border-[#27272A] text-white" /></div>
              <div><Label className="text-white">Lookback histórico (días)</Label><Input type="number" min="30" value={trainingConfig.historical_lookback_days} onChange={(e) => setTrainingConfig((prev) => ({ ...prev, historical_lookback_days: Number(e.target.value) || 30 }))} className="mt-2 bg-[#1E1E1E] border-[#27272A] text-white" /></div>
            </div>
            <div className="flex flex-wrap gap-3">
              <Button onClick={handleSaveTrainingConfig} className="bg-[#00D4FF] text-black">Guardar training config</Button>
              <Button onClick={handleQueueRetraining} variant="outline" className="border-[#27272A] text-white">Reentrenar ahora</Button>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader><CardTitle className="text-white">Acciones del Pipeline AegisIA</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-3">
              <Button onClick={() => runPipelineAction('/admin/aegisia/pipeline/ingest', 'Ingesta ejecutada')} className="bg-[#00D4FF] text-black hover:bg-[#33DDFF]">Ejecutar ingesta</Button>
              <Button onClick={() => runPipelineAction('/admin/aegisia/pipeline/validate', 'Validación ejecutada')} variant="outline" className="border-[#27272A] text-white">Validar datasets</Button>
              <Button onClick={() => runPipelineAction('/admin/aegisia/pipeline/sync-repositories', 'Repositorios sincronizados')} variant="outline" className="border-[#27272A] text-white">Sincronizar repos externos</Button>
              <Button onClick={() => runPipelineAction('/admin/aegisia/pipeline/backtest-running-bots', 'Backtests ejecutados')} variant="outline" className="border-[#27272A] text-white">Lanzar backtests</Button>
              <Button onClick={() => runPipelineAction('/admin/aegisia/pipeline/refresh-learning', 'Aprendizaje refrescado')} variant="outline" className="border-[#27272A] text-white">Refrescar aprendizaje</Button>
            </div>
            <div className="space-y-2">
              {(pipelineStatus?.latest_jobs || []).slice(0, 5).map((job, idx) => (
                <div key={`${job.job_type}-${idx}`} className="bg-[#1E1E1E] border border-[#27272A] rounded p-3 text-sm">
                  <p className="text-white font-medium">{job.job_type}</p>
                  <p className="text-[#A1A1AA]">Estado: {job.status}</p>
                  {job.dataset && <p className="text-[#A1A1AA]">Dataset: {job.dataset}</p>}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader><CardTitle className="text-white">Últimos profit shares / cobros</CardTitle></CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="text-left text-[#A1A1AA]"><th className="p-3">Trade</th><th className="p-3">User</th><th className="p-3">Gross</th><th className="p-3">Comisión</th><th className="p-3">Referral</th><th className="p-3">Wallet plataforma</th></tr></thead>
                <tbody>
                  {profitShares.map((share) => (
                    <tr key={share.trade_id} className="border-t border-[#27272A]">
                      <td className="p-3 mono text-white">{share.trade_id}</td>
                      <td className="p-3 mono text-white">{share.user_id}</td>
                      <td className="p-3 mono text-white">${Number(share.gross_profit_usd || 0).toFixed(2)}</td>
                      <td className="p-3 mono text-white">${Number(share.commission_amount_usd || 0).toFixed(2)}</td>
                      <td className="p-3 mono text-positive">${Number(share.referral_amount_usd || 0).toFixed(2)}</td>
                      <td className="p-3 text-[#A1A1AA] break-all">{share.platform_wallet_address || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader><CardTitle className="text-white">Usuarios y Referidos</CardTitle></CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="text-left text-[#A1A1AA]"><th className="p-3">Usuario</th><th className="p-3">Código</th><th className="p-3">Referido por</th><th className="p-3">P&amp;L</th><th className="p-3">Referral wallet</th></tr></thead>
                <tbody>
                  {users.map((user) => (
                    <tr key={user.user_id} className="border-t border-[#27272A]">
                      <td className="p-3"><p className="text-white">{user.name}</p><p className="text-xs text-[#A1A1AA]">{user.email}</p></td>
                      <td className="p-3 mono text-white">{user.referral_code || '—'}</td>
                      <td className="p-3 mono text-white">{user.referred_by_code || '—'}</td>
                      <td className={`p-3 mono ${user.total_pnl >= 0 ? 'text-positive' : 'text-negative'}`}>${user.total_pnl?.toFixed(2) || '0.00'}</td>
                      <td className="p-3 text-[#A1A1AA] break-all">{user.referral_wallet_address || user.payout_wallet_address || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader><CardTitle className="text-white">Catálogo de Bots (20 templates)</CardTitle></CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
              {botCatalog.map((bot) => (
                <div key={bot.bot_id} className="bg-[#1E1E1E] border border-[#27272A] rounded p-4">
                  <p className="text-white font-medium">{bot.name}</p>
                  <p className="text-xs text-[#A1A1AA] mt-1">{bot.description}</p>
                  <p className="text-xs text-[#A1A1AA] mt-2">{(bot.library_stack || []).join(' • ')}</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </Layout>
  );
};

export default AdminDashboard;
