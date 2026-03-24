import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { TrendingUp, TrendingDown, Bot as BotIcon, ArrowRightLeft, Activity, Wallet, Share2, DollarSign } from 'lucide-react';
import { toast } from 'sonner';
import { ResponsiveContainer, AreaChart, Area, CartesianGrid, XAxis, YAxis, Tooltip, BarChart, Bar, Legend } from 'recharts';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [bots, setBots] = useState([]);
  const [news, setNews] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [statsRes, botsRes, newsRes] = await Promise.all([
        axios.get(`${API}/dashboard/stats`, { withCredentials: true }),
        axios.get(`${API}/bots`, { withCredentials: true }),
        axios.get(`${API}/market/news?limit=5`, { withCredentials: true })
      ]);

      setStats(statsRes.data);
      setBots(botsRes.data.bots.slice(0, 5));
      setNews(newsRes.data.news);
    } catch (error) {
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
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
  const yearly = stats?.analytics?.yearly || [];

  return (
    <Layout>
      <div className="space-y-6" data-testid="dashboard-page">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Dashboard</h1>
          <p className="text-[#A1A1AA] mt-1">Overview of your trading activity, billing and referrals</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6" data-testid="stat-total-profit">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Total Profit</p>
                <p className={`text-2xl font-bold mt-2 mono ${stats?.total_profit_usd >= 0 ? 'text-positive' : 'text-negative'}`}>
                  ${stats?.total_profit_usd?.toFixed(2) || '0.00'}
                </p>
              </div>
              {stats?.total_profit_usd >= 0 ? <TrendingUp className="text-positive" size={32} /> : <TrendingDown className="text-negative" size={32} />}
            </div>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Platform Fees</p>
                <p className="text-2xl font-bold text-white mt-2 mono">${Number(stats?.platform_commissions_usd || 0).toFixed(2)}</p>
              </div>
              <DollarSign className="text-[#00D4FF]" size={32} />
            </div>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Referral Rewards</p>
                <p className="text-2xl font-bold text-positive mt-2 mono">${Number(stats?.billing?.referral_earnings_usd || 0).toFixed(2)}</p>
              </div>
              <Share2 className="text-[#00D4FF]" size={32} />
            </div>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6" data-testid="stat-total-trades">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Operations</p>
                <p className="text-2xl font-bold text-white mt-2 mono">{stats?.total_trades || 0}</p>
                <p className="text-xs text-[#A1A1AA] mt-2">Win rate: {Number(stats?.win_rate || 0).toFixed(2)}%</p>
              </div>
              <Activity className="text-[#00D4FF]" size={32} />
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Active Bots</p>
                <p className="text-2xl font-bold text-white mt-2 mono">{stats?.active_bots || 0}/{stats?.total_bots || 0}</p>
              </div>
              <BotIcon className="text-[#00D4FF]" size={32} />
            </div>
          </div>
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Connected Exchanges</p>
                <p className="text-2xl font-bold text-white mt-2 mono">{stats?.connected_exchanges || 0}</p>
              </div>
              <ArrowRightLeft className="text-[#00D4FF]" size={32} />
            </div>
          </div>
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Platform Wallet</p>
                <p className="text-sm font-bold text-white mt-2 break-all">{stats?.billing?.platform_wallet_address || 'Pending admin configuration'}</p>
              </div>
              <Wallet className="text-[#00D4FF]" size={32} />
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <h2 className="text-xl font-bold text-white mb-4">Daily P&amp;L</h2>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={daily}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#27272A" />
                  <XAxis dataKey="period" stroke="#A1A1AA" />
                  <YAxis stroke="#A1A1AA" />
                  <Tooltip />
                  <Area type="monotone" dataKey="profit_loss_usd" stroke="#00D4FF" fill="#00D4FF33" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <h2 className="text-xl font-bold text-white mb-4">Operations by Day</h2>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={daily}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#27272A" />
                  <XAxis dataKey="period" stroke="#A1A1AA" />
                  <YAxis stroke="#A1A1AA" />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="operations" fill="#00D4FF" />
                  <Bar dataKey="winning_operations" fill="#00FF88" />
                  <Bar dataKey="losing_operations" fill="#EF4444" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <h2 className="text-xl font-bold text-white mb-4">Monthly Summary</h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={monthly}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#27272A" />
                  <XAxis dataKey="period" stroke="#A1A1AA" />
                  <YAxis stroke="#A1A1AA" />
                  <Tooltip />
                  <Area type="monotone" dataKey="profit_loss_usd" stroke="#A855F7" fill="#A855F733" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <h2 className="text-xl font-bold text-white mb-4">Yearly Summary</h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={yearly}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#27272A" />
                  <XAxis dataKey="period" stroke="#A1A1AA" />
                  <YAxis stroke="#A1A1AA" />
                  <Tooltip />
                  <Bar dataKey="profit_loss_usd" fill="#F59E0B" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <h2 className="text-xl font-bold text-white mb-4">Recent Bots</h2>
            {bots.length === 0 ? (
              <p className="text-[#A1A1AA] text-center py-8">No bots created yet</p>
            ) : (
              <div className="space-y-3">
                {bots.map((bot) => (
                  <div key={bot.bot_id} className="flex items-center justify-between p-3 bg-[#1E1E1E] rounded-sm border border-[#27272A]" data-testid={`bot-item-${bot.bot_id}`}>
                    <div>
                      <p className="text-white font-medium">{bot.name}</p>
                      <p className="text-xs text-[#A1A1AA] mono">{bot.symbol}</p>
                    </div>
                    <div className="text-right">
                      <span className={`inline-block px-2 py-1 rounded text-xs uppercase ${bot.status === 'running' ? 'bg-[#00FF88]/10 text-[#00FF88]' : 'bg-[#52525B]/10 text-[#52525B]'}`}>
                        {bot.status}
                      </span>
                      <p className={`text-sm mono mt-1 ${bot.total_profit_usd >= 0 ? 'text-positive' : 'text-negative'}`}>
                        ${bot.total_profit_usd.toFixed(2)}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <h2 className="text-xl font-bold text-white mb-4">Latest News</h2>
            {news.length === 0 ? (
              <p className="text-[#A1A1AA] text-center py-8">No news available</p>
            ) : (
              <div className="space-y-3">
                {news.map((item, idx) => (
                  <a key={idx} href={item.url} target="_blank" rel="noopener noreferrer" className="block p-3 bg-[#1E1E1E] rounded-sm border border-[#27272A] hover:border-[#00D4FF] transition-colors" data-testid={`news-item-${idx}`}>
                    <p className="text-white text-sm line-clamp-2">{item.title}</p>
                    <p className="text-xs text-[#A1A1AA] mt-1">{item.source}</p>
                  </a>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default Dashboard;
