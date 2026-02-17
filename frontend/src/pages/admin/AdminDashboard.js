import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Users, DollarSign, TrendingUp, TrendingDown, CheckCircle, XCircle } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AdminDashboard = () => {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [pendingUsers, setPendingUsers] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [statsRes, usersRes, pendingRes] = await Promise.all([
        axios.get(`${API}/admin/stats`, { withCredentials: true }),
        axios.get(`${API}/admin/users`, { withCredentials: true }),
        axios.get(`${API}/admin/pending-users`, { withCredentials: true })
      ]);
      
      setStats(statsRes.data);
      setUsers(usersRes.data.users);
      setPendingUsers(pendingRes.data.users);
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
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Panel Administrativo</h1>
          <p className="text-[#A1A1AA] mt-1">Gestión completa de usuarios y estadísticas</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <Users size={20} />
                Total Usuarios
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-3xl font-bold text-white mono">{stats?.total_users || 0}</p>
            </CardContent>
          </Card>

          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <DollarSign size={20} />
                P&L Total
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className={`text-3xl font-bold mono ${stats?.total_pnl >= 0 ? 'text-positive' : 'text-negative'}`}>
                ${stats?.total_pnl?.toFixed(2) || '0.00'}
              </p>
            </CardContent>
          </Card>

          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <TrendingUp size={20} />
                Bots Activos
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-3xl font-bold text-white mono">{stats?.active_bots || 0}</p>
            </CardContent>
          </Card>

          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <Users size={20} />
                Pendientes
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-3xl font-bold text-yellow-500 mono">{pendingUsers.length}</p>
            </CardContent>
          </Card>
        </div>

        {pendingUsers.length > 0 && (
          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <CardTitle className="text-white">Usuarios Pendientes de Aprobación</CardTitle>
            </CardHeader>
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
                      <Button
                        onClick={() => handleApproveUser(user.user_id)}
                        className="bg-[#00FF88]/10 text-[#00FF88] border border-[#00FF88]/20 hover:bg-[#00FF88]/20"
                      >
                        <CheckCircle size={16} className="mr-1" /> Aprobar
                      </Button>
                      <Button
                        onClick={() => handleRejectUser(user.user_id)}
                        className="bg-red-500/10 text-red-500 border border-red-500/20 hover:bg-red-500/20"
                      >
                        <XCircle size={16} className="mr-1" /> Rechazar
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader>
            <CardTitle className="text-white">Todos los Usuarios</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-[#27272A]">
                    <th className="text-left text-[#A1A1AA] p-3">Usuario</th>
                    <th className="text-left text-[#A1A1AA] p-3">Email</th>
                    <th className="text-left text-[#A1A1AA] p-3">Balance</th>
                    <th className="text-left text-[#A1A1AA] p-3">P&L</th>
                    <th className="text-left text-[#A1A1AA] p-3">Bots</th>
                    <th className="text-left text-[#A1A1AA] p-3">Estado</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((user) => (
                    <tr key={user.user_id} className="border-b border-[#27272A] hover:bg-[#1E1E1E]">
                      <td className="p-3 text-white">{user.name}</td>
                      <td className="p-3 text-[#A1A1AA]">{user.email}</td>
                      <td className="p-3 text-white mono">${user.total_balance?.toFixed(2) || '0.00'}</td>
                      <td className={`p-3 mono ${user.total_pnl >= 0 ? 'text-positive' : 'text-negative'}`}>
                        ${user.total_pnl?.toFixed(2) || '0.00'}
                      </td>
                      <td className="p-3 text-white mono">{user.bot_count || 0}</td>
                      <td className="p-3">
                        <span className={`px-2 py-1 rounded text-xs ${
                          user.status === 'active' ? 'bg-[#00FF88]/10 text-[#00FF88]' :
                          user.status === 'pending' ? 'bg-yellow-500/10 text-yellow-500' :
                          'bg-red-500/10 text-red-500'
                        }`}>
                          {user.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>
    </Layout>
  );
};

export default AdminDashboard;
