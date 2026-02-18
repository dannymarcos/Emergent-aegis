import React from 'react';
import Sidebar from './Sidebar';
import TopBar from './TopBar';
import ClawdBot from './ClawdBot';

const Layout = ({ children }) => {
  return (
    <div className="flex h-screen bg-[#0A0A0A]">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <TopBar />
        <main className="flex-1 overflow-auto p-6">
          {children}
        </main>
      </div>
      <ClawdBot />
    </div>
  );
};

export default Layout;