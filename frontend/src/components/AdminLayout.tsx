import React from 'react';
import AdminNavbar from './AdminNavBar';

interface AdminLayoutProps {
  children: React.ReactNode;
}

export default function AdminLayout({ children }: AdminLayoutProps) {
  return (
    <div 
      className="min-h-screen p-2 sm:p-5 md:p-7 font-sans text-ink bg-canvas transition-colors duration-200"
    >
      <div className="min-h-[calc(100vh-1rem)] md:min-h-[calc(100vh-2.5rem)] bg-panel border border-line rounded-2xl md:rounded-[2rem] shadow-lg shadow-black/5 overflow-hidden flex flex-col backdrop-blur-2xl transition-colors duration-200">
        <AdminNavbar />
        <div className="flex-1 px-3 sm:px-6 md:px-8 pb-6 md:pb-8 overflow-x-hidden">
          {children}
        </div>
      </div>
    </div>
  );
}
