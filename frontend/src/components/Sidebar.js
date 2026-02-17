import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LayoutDashboard, Bot, CandlestickChart, ArrowRightLeft, Newspaper, Settings, LogOut, Shield } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';

const Sidebar = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { logout, user } = useAuth();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const menuItems = [
    { icon: LayoutDashboard, label: 'Dashboard', path: '/dashboard' },
    { icon: Bot, label: 'Bots', path: '/bots' },
    { icon: CandlestickChart, label: 'Trading', path: '/trading' },
    { icon: ArrowRightLeft, label: 'Arbitrage', path: '/arbitrage' },
    { icon: Newspaper, label: 'News', path: '/news' },
    { icon: Settings, label: 'Settings', path: '/settings' },
  ];

  // Add admin link if user is admin
  const isAdmin = user?.role === 'admin';

  return (
    <div className="w-20 bg-[#121212] border-r border-[#27272A] flex flex-col items-center py-6 space-y-6">
      {/* Logo */}
      <div className="text-[#00D4FF] font-bold text-xl mb-4 text-center">
        AI
      </div>

      {/* Menu Items */}
      <nav className="flex-1 flex flex-col space-y-4">
        {menuItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path;
          
          return (
            <Link
              key={item.path}
              to={item.path}
              data-testid={`sidebar-${item.label.toLowerCase()}-link`}
              className={`w-12 h-12 flex items-center justify-center rounded-sm transition-all ${
                isActive
                  ? 'bg-[#00D4FF] text-black shadow-[0_0_15px_rgba(0,212,255,0.3)]'
                  : 'text-[#A1A1AA] hover:text-[#00D4FF] hover:bg-[#1E1E1E]'
              }`}
              title={item.label}
            >
              <Icon size={20} />
            </Link>
          );
        })}

        {/* Admin Panel Link */}
        {isAdmin && (
          <Link
            to="/admin"
            data-testid="sidebar-admin-link"
            className={`w-12 h-12 flex items-center justify-center rounded-sm transition-all ${
              location.pathname === '/admin'
                ? 'bg-red-500 text-white shadow-[0_0_15px_rgba(239,68,68,0.3)]'
                : 'text-red-400 hover:text-red-500 hover:bg-red-500/10'
            }`}
            title="Admin Panel"
          >
            <Shield size={20} />
          </Link>
        )}
      </nav>

      {/* Logout */}
      <button
        onClick={handleLogout}
        data-testid="sidebar-logout-button"
        className="w-12 h-12 flex items-center justify-center rounded-sm text-[#FF3B30] hover:bg-red-500/10 transition-all"
        title="Logout"
      >
        <LogOut size={20} />
      </button>
    </div>
  );
};

export default Sidebar;