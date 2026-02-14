import React from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Bell, User } from 'lucide-react';

const TopBar = () => {
  const { user } = useAuth();

  return (
    <div className="h-16 bg-[#121212] border-b border-[#27272A] px-6 flex items-center justify-between">
      <div>
        <h1 className="text-xl font-bold text-white tracking-tight">ProTrade Terminal</h1>
        <p className="text-xs text-[#A1A1AA]">Multi-Exchange Trading Platform</p>
      </div>

      <div className="flex items-center space-x-4">
        {/* Notifications */}
        <button 
          className="w-10 h-10 rounded-sm bg-[#1E1E1E] border border-[#27272A] flex items-center justify-center hover:border-[#00D4FF] transition-all"
          data-testid="notifications-button"
        >
          <Bell size={18} className="text-[#A1A1AA]" />
        </button>

        {/* User */}
        <div className="flex items-center space-x-3 px-3 py-2 rounded-sm bg-[#1E1E1E] border border-[#27272A]">
          {user?.picture ? (
            <img src={user.picture} alt={user.name} className="w-8 h-8 rounded-full" />
          ) : (
            <div className="w-8 h-8 rounded-full bg-[#00D4FF] flex items-center justify-center">
              <User size={16} className="text-black" />
            </div>
          )}
          <div>
            <p className="text-sm font-medium text-white">{user?.name}</p>
            <p className="text-xs text-[#A1A1AA] uppercase tracking-wider">{user?.kyc_status}</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TopBar;