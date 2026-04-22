import React from 'react';
import Sidebar from './Sidebar';
import Header from './Header';
import { useDarkMode } from '../../context/DarkModeContext';

const Layout = ({ children, currentPage, setCurrentPage, onLogout }) => {
  const { darkMode } = useDarkMode();

  return (
    <div className={`flex h-screen transition-colors duration-500 ${darkMode ? 'bg-[#0B1020]' : 'bg-slate-50'}`}>
      <Sidebar currentPage={currentPage} setCurrentPage={setCurrentPage} onLogout={onLogout} />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header />
        <main className="flex-1 overflow-y-auto">
          {children}
        </main>
      </div>
    </div>
  );
};

export default Layout;
