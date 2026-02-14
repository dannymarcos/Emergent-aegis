import React from 'react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { ArrowRight, Shield, Zap, Globe } from 'lucide-react';

const Landing = () => {
  return (
    <div className="min-h-screen bg-[#0A0A0A]">
      {/* Hero Section */}
      <div className="relative overflow-hidden">
        {/* Grid Background */}
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#1f1f1f_1px,transparent_1px),linear-gradient(to_bottom,#1f1f1f_1px,transparent_1px)] bg-[size:4rem_4rem] opacity-20"></div>
        
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-24">
          <div className="text-center">
            <h1 className="text-5xl md:text-7xl font-bold text-white mb-6 tracking-tight">
              Multi-Exchange
              <span className="block text-[#00D4FF]">Trading Platform</span>
            </h1>
            <p className="text-xl text-[#A1A1AA] mb-8 max-w-2xl mx-auto">
              Connect to 10+ exchanges, automate trading with up to 20 bots, spot arbitrage opportunities, and trade with leverage.
            </p>
            <div className="flex gap-4 justify-center">
              <Link to="/register">
                <Button className="bg-[#00D4FF] text-black hover:bg-[#33DDFF] font-bold uppercase tracking-wider text-xs px-8 py-6 rounded-sm shadow-[0_0_15px_rgba(0,212,255,0.3)] transition-all" data-testid="landing-get-started-button">
                  Get Started <ArrowRight className="ml-2" size={16} />
                </Button>
              </Link>
              <Link to="/login">
                <Button className="bg-[#1E1E1E] text-white border border-[#27272A] hover:border-[#00D4FF] hover:text-[#00D4FF] uppercase tracking-wider text-xs px-8 py-6 rounded-sm transition-all" data-testid="landing-login-button">
                  Login
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Features */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-24">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-8 hover:border-[#3F3F46] transition-colors">
            <Globe className="text-[#00D4FF] mb-4" size={40} />
            <h3 className="text-2xl font-bold text-white mb-3">10+ Exchanges</h3>
            <p className="text-[#A1A1AA]">
              Connect to Binance, Bybit, OKX, KuCoin, Kraken, and more with your own API keys.
            </p>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-8 hover:border-[#3F3F46] transition-colors">
            <Zap className="text-[#00D4FF] mb-4" size={40} />
            <h3 className="text-2xl font-bold text-white mb-3">Automated Trading</h3>
            <p className="text-[#A1A1AA]">
              Deploy up to 20 bots per account with custom strategies for spot and futures markets.
            </p>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-8 hover:border-[#3F3F46] transition-colors">
            <Shield className="text-[#00D4FF] mb-4" size={40} />
            <h3 className="text-2xl font-bold text-white mb-3">Secure & Professional</h3>
            <p className="text-[#A1A1AA]">
              Bank-grade encryption for API keys, KYC verification, and institutional-level security.
            </p>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="border-t border-[#27272A] py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center text-[#A1A1AA]">
          <p>© 2026 ProTrade Terminal. All rights reserved.</p>
        </div>
      </div>
    </div>
  );
};

export default Landing;