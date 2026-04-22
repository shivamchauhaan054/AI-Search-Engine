import React from 'react';
import {
  LayoutDashboard,
  Database,
  Search,
  Settings,
  BarChart,
  Palette,
  LogOut,
  Sparkles
} from 'lucide-react';
import { useLanguage } from '../../context/LanguageContext';
import { useDarkMode } from '../../context/DarkModeContext';

const Sidebar = ({ currentPage, setCurrentPage, onLogout }) => {
  const { t } = useLanguage();
  const { darkMode } = useDarkMode();

  const menuItems = [
    { id: 'dashboard', icon: LayoutDashboard, label: t('dashboard') },
    { id: 'data', icon: Database, label: t('dataSources') },
    { id: 'search', icon: Search, label: t('searchConfig') },
    { id: 'assistant', icon: Sparkles, label: 'AI Assistant' },
    { id: 'widget', icon: Palette, label: t('widgetCustomization') },
    { id: 'settings', icon: Settings, label: t('settings') },
  ];

  return (
    <aside className={`w-80 flex flex-col shadow-xl border-r z-50 relative transition-colors duration-500 ${darkMode
      ? 'bg-[#0F172A] border-slate-800 text-white backdrop-blur-xl'
      : 'bg-[#F2F4F6] border-slate-200 text-slate-900'
      }`}>
      <div className={`px-4 pt-8 pb-3 border-b ${darkMode ? 'border-slate-800' : 'border-slate-200/60'}`}>
        <div className="flex items-center gap-2 px-2 mb-4">
          <img
            src="/logo_v3.png"
            alt="Logo"
            className="w-10 h-10 object-contain transition-transform duration-300 hover:scale-110 hover:rotate-6 drop-shadow-md"
          />
          <span className={`font-bold text-[17px] whitespace-nowrap overflow-hidden text-ellipsis tracking-tight ${darkMode ? 'text-white' : 'text-slate-900'
            }`}>
            {t('aiSearchEngine')}
          </span>
        </div>
      </div>

      <nav className="flex-1 p-4 space-y-1 mt-2">
        {menuItems.map(item => (
          <button
            key={item.id}
            onClick={() => setCurrentPage(item.id)}
            className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-300 ${currentPage === item.id
              ? darkMode
                ? 'bg-gradient-to-r from-blue-600 to-cyan-500 text-white shadow-lg shadow-blue-500/30'
                : 'bg-blue-600 text-white shadow-md shadow-blue-500/20'
              : darkMode
                ? 'text-slate-100 hover:bg-white/10 hover:text-white backdrop-blur-sm'
                : 'text-slate-800 hover:bg-white/50 hover:text-slate-900'
              }`}
          >
            <item.icon className={`w-5 h-5 ${currentPage === item.id ? 'text-white' : darkMode ? 'text-slate-200' : 'text-slate-700'
              }`} />
            <span className="font-semibold text-[15px] tracking-tight">{item.label}</span>
          </button>
        ))}
      </nav>

      <div className={`p-4 border-t mt-auto ${darkMode ? 'border-slate-800' : 'border-slate-200'}`}>
        <div className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-300 cursor-pointer ${darkMode ? 'hover:bg-white/5 backdrop-blur-sm' : 'hover:bg-white/50'
          }`}>
          <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center font-bold text-white shadow-md">
            JD
          </div>
          <div className="flex-1 min-w-0">
            <p className={`text-sm font-bold truncate tracking-tight ${darkMode ? 'text-white' : 'text-slate-900'}`}>John Doe</p>
            <p className={`text-xs truncate font-medium ${darkMode ? 'text-slate-300' : 'text-slate-600'}`}>Premium Plan</p>
          </div>
          <button
            onClick={onLogout}
            className="p-2 text-slate-400 hover:text-red-500 transition-colors"
            title="Sign Out"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
