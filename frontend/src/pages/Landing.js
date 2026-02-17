import React, { useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { ArrowRight, Shield, Zap, Globe, Bot } from 'lucide-react';

const MatrixRain = () => {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;

    const columns = Math.floor(canvas.width / 20);
    const drops = Array(columns).fill(1);
    const chars = '01BTCETHXRP₿$€¥£';

    function draw() {
      ctx.fillStyle = 'rgba(10, 10, 10, 0.05)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#00D4FF';
      ctx.font = '15px monospace';

      for (let i = 0; i < drops.length; i++) {
        const text = chars[Math.floor(Math.random() * chars.length)];
        ctx.fillText(text, i * 20, drops[i] * 20);
        if (drops[i] * 20 > canvas.height && Math.random() > 0.975) drops[i] = 0;
        drops[i]++;
      }
    }

    const interval = setInterval(draw, 33);
    const handleResize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    window.addEventListener('resize', handleResize);

    return () => {
      clearInterval(interval);
      window.removeEventListener('resize', handleResize);
    };
  }, []);

  return <canvas ref={canvasRef} className="fixed inset-0 pointer-events-none opacity-30" style={{ zIndex: 0 }} />;
};

const Landing = () => {
  return (
    <div className="min-h-screen bg-[#0A0A0A] relative overflow-hidden">
      <MatrixRain />

      {/* Hero Section */}
      <div className="relative z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-24">
          <div className="text-center">
            <div className="mb-6 flex justify-center">
              <div className="inline-flex items-center gap-3 bg-[#00D4FF]/10 border border-[#00D4FF]/30 rounded-full px-6 py-3">
                <Bot className="text-[#00D4FF]" size={24} />
                <span className="text-[#00D4FF] font-bold tracking-wider">POWERED BY CLAWDBOT AI</span>
              </div>
            </div>

            <h1 className="text-5xl md:text-7xl font-bold text-white mb-6 tracking-tight">
              Multi-Exchange
              <span className="block text-[#00D4FF] mt-2">Trading Terminal</span>
            </h1>
            <p className="text-xl text-[#A1A1AA] mb-8 max-w-2xl mx-auto">
              20 Bots Automatizados | 12+ Exchanges | Trading con IA | Arbitraje Inteligente
            </p>
            <div className="flex gap-4 justify-center">
              <Link to="/register">
                <Button className="bg-[#00D4FF] text-black hover:bg-[#33DDFF] font-bold uppercase tracking-wider text-xs px-8 py-6 rounded-sm shadow-[0_0_20px_rgba(0,212,255,0.5)] transition-all" data-testid="landing-get-started-button">
                  Comenzar Ahora <ArrowRight className="ml-2" size={16} />
                </Button>
              </Link>
              <Link to="/login">
                <Button className="bg-[#1E1E1E] text-white border border-[#27272A] hover:border-[#00D4FF] hover:text-[#00D4FF] uppercase tracking-wider text-xs px-8 py-6 rounded-sm transition-all" data-testid="landing-login-button">
                  Iniciar Sesión
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Features */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-24">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-8 hover:border-[#00D4FF] hover:shadow-[0_0_20px_rgba(0,212,255,0.2)] transition-all">
            <Bot className="text-[#00D4FF] mb-4" size={40} />
            <h3 className="text-2xl font-bold text-white mb-3">ClawdBot IA</h3>
            <p className="text-[#A1A1AA]">
              Asistente inteligente que opera, analiza y te alerta 24/7
            </p>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-8 hover:border-[#3F3F46] transition-colors">
            <Globe className="text-[#00D4FF] mb-4" size={40} />
            <h3 className="text-2xl font-bold text-white mb-3">12+ Exchanges</h3>
            <p className="text-[#A1A1AA]">
              Binance, Bybit, OKX, KuCoin y más con tus propias API keys
            </p>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-8 hover:border-[#3F3F46] transition-colors">
            <Zap className="text-[#00D4FF] mb-4" size={40} />
            <h3 className="text-2xl font-bold text-white mb-3">20 Bots</h3>
            <p className="text-[#A1A1AA]">
              Estrategias predefinidas para spot y futures con leverage
            </p>
          </div>

          <div className="bg-[#121212] border border-[#27272A] rounded-sm p-8 hover:border-[#3F3F46] transition-colors">
            <Shield className="text-[#00D4FF] mb-4" size={40} />
            <h3 className="text-2xl font-bold text-white mb-3">Seguridad Total</h3>
            <p className="text-[#A1A1AA]">
              Encriptación de API keys, KYC y seguridad institucional
            </p>
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-24">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 text-center">
          <div>
            <p className="text-5xl font-bold text-[#00D4FF] mono mb-2">12+</p>
            <p className="text-[#A1A1AA]">Exchanges Conectados</p>
          </div>
          <div>
            <p className="text-5xl font-bold text-[#00D4FF] mono mb-2">20</p>
            <p className="text-[#A1A1AA]">Bots de Trading</p>
          </div>
          <div>
            <p className="text-5xl font-bold text-[#00D4FF] mono mb-2">24/7</p>
            <p className="text-[#A1A1AA]">Operación Continua</p>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="relative z-10 border-t border-[#27272A] py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center text-[#A1A1AA]">
          <p>© 2026 ProTrade Terminal. Powered by ClawdBot AI.</p>
        </div>
      </div>
    </div>
  );
};

export default Landing;