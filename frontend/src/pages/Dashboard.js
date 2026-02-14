import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { TrendingUp, TrendingDown, Bot as BotIcon, ArrowRightLeft, Activity } from 'lucide-react';
import { toast } from 'sonner';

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

  return (
    <Layout>
      <div className="space-y-6" data-testid="dashboard-page">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Dashboard</h1>
          <p className="text-[#A1A1AA] mt-1">Overview of your trading activity</p>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6 hover:border-[#3F3F46] transition-colors" data-testid="stat-total-profit">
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

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6 hover:border-[#3F3F46] transition-colors" data-testid="stat-active-bots">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Active Bots</p>
                <p className="text-2xl font-bold text-white mt-2 mono">{stats?.active_bots || 0}/{stats?.total_bots || 0}</p>
              </div>
              <BotIcon className="text-[#00D4FF]" size={32} />
            </div>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6 hover:border-[#3F3F46] transition-colors" data-testid="stat-exchanges">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Exchanges</p>
                <p className="text-2xl font-bold text-white mt-2 mono">{stats?.connected_exchanges || 0}</p>
              </div>
              <ArrowRightLeft className="text-[#00D4FF]" size={32} />
            </div>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6 hover:border-[#3F3F46] transition-colors" data-testid="stat-total-trades">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Total Trades</p>
                <p className="text-2xl font-bold text-white mt-2 mono">{stats?.total_trades || 0}</p>
              </div>
              <Activity className="text-[#00D4FF]" size={32} />
            </div>
          </div>
        </div>

        {/* Recent Bots & News */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Recent Bots */}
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
                      <span className={`inline-block px-2 py-1 rounded text-xs uppercase ${
                        bot.status === 'running' ? 'bg-[#00FF88]/10 text-[#00FF88]' : 'bg-[#52525B]/10 text-[#52525B]'
                      }`}>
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

          {/* Latest News */}
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-6">
            <h2 className="text-xl font-bold text-white mb-4">Latest News</h2>
            {news.length === 0 ? (
              <p className="text-[#A1A1AA] text-center py-8">No news available</p>
            ) : (
              <div className="space-y-3">
                {news.map((item, idx) => (
                  <a
                    key={idx}
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="block p-3 bg-[#1E1E1E] rounded-sm border border-[#27272A] hover:border-[#00D4FF] transition-colors"
                    data-testid={`news-item-${idx}`}
                  >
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