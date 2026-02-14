import React, { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import axios from 'axios';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Arbitrage = () => {
  const [opportunities, setOpportunities] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadOpportunities();
    const interval = setInterval(loadOpportunities, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const loadOpportunities = async () => {
    try {
      const response = await axios.get(`${API}/arbitrage/opportunities`, { withCredentials: true });
      setOpportunities(response.data.opportunities);
    } catch (error) {
      if (!loading) toast.error('Failed to load arbitrage opportunities');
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
      <div className="space-y-6" data-testid="arbitrage-page">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Arbitrage Opportunities</h1>
          <p className="text-[#A1A1AA] mt-1">Real-time price differences across your connected exchanges</p>
        </div>

        {opportunities.length === 0 ? (
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-12 text-center">
            <p className="text-[#A1A1AA]">No arbitrage opportunities found at the moment.</p>
            <p className="text-sm text-[#52525B] mt-2">Connect more exchanges to find opportunities.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {opportunities.map((opp, idx) => (
              <div key={idx} className="bg-[#121212] border border-[#27272A] rounded-sm p-6 hover:border-[#3F3F46] transition-colors" data-testid={`arbitrage-opportunity-${idx}`}>
                <div className="grid grid-cols-1 md:grid-cols-5 gap-4 items-center">
                  <div>
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Symbol</p>
                    <p className="text-lg font-bold text-white mono">{opp.symbol}</p>
                  </div>
                  <div>
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Buy From</p>
                    <p className="text-white">{opp.buy_exchange}</p>
                    <p className="text-sm mono text-[#A1A1AA]">${opp.buy_price.toFixed(2)}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-2xl text-[#00D4FF]">→</p>
                  </div>
                  <div>
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Sell To</p>
                    <p className="text-white">{opp.sell_exchange}</p>
                    <p className="text-sm mono text-[#A1A1AA]">${opp.sell_price.toFixed(2)}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">Profit</p>
                    <p className="text-2xl font-bold text-positive mono">+{opp.profit_percentage}%</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
};

export default Arbitrage;