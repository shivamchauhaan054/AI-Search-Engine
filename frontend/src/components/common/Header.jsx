import React from 'react';
import { Search, Moon, Sun, LogOut, User } from 'lucide-react';
import { UserButton, useUser } from '@clerk/clerk-react';
import { useLanguage } from '../../context/LanguageContext';
import { useDarkMode } from '../../context/DarkModeContext';

const Header = () => {
  const { language, toggleLanguage, t } = useLanguage();
  const { darkMode, toggleDarkMode } = useDarkMode();
  const { user } = useUser();

  return (
    <header className={`border-b px-8 py-4 shadow-sm transition-colors duration-500 ${darkMode ? 'bg-[#0F172A]/80 backdrop-blur-xl border-slate-800' : 'bg-white border-slate-200'}`}>
      <div className="flex items-center justify-between gap-4">
        <div className="flex-1 max-w-xl relative">
          <Search className={`w-5 h-5 absolute left-3 top-1/2 -translate-y-1/2 ${darkMode ? 'text-slate-500' : 'text-slate-400'}`} />
          <input
            type="text"
            placeholder={t('searchPlaceholder')}
            className={`w-full pl-10 pr-4 py-2.5 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-300 ${
              darkMode 
                ? 'bg-white/5 backdrop-blur-sm border-slate-700 text-white placeholder-slate-400 hover:bg-white/10' 
                : 'bg-slate-50 border-slate-300 hover:bg-white'
            }`}
          />
        </div>

        <div className="flex items-center gap-3">
          {/* User Info */}
          <div className={`flex items-center gap-2 px-3 py-2 rounded-lg border ${
            darkMode 
              ? 'bg-white/5 backdrop-blur-sm border-slate-700 text-white' 
              : 'bg-white border-slate-200'
          }`}>
            <User className="w-4 h-4" />
            <span className="text-sm font-medium">{user?.firstName || user?.emailAddresses[0]?.emailAddress}</span>
          </div>

          <button
            onClick={toggleDarkMode}
            className={`p-2.5 rounded-lg border transition-all duration-300 ${
              darkMode 
                ? 'bg-white/5 backdrop-blur-sm border-slate-700 text-cyan-400 hover:bg-white/10 hover:scale-105' 
                : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
            title={darkMode ? 'Light Mode' : 'Dark Mode'}
          >
            {darkMode ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
          </button>
          
          <button
            onClick={toggleLanguage}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border text-sm font-medium transition-all duration-300 ${
              darkMode 
                ? 'bg-white/5 backdrop-blur-sm border-slate-700 text-white hover:bg-white/10' 
                : 'bg-white border-slate-200 hover:bg-slate-50'
            }`}
          >
            <span className="text-lg">{language === 'en' ? '🇺🇸' : '🇯🇵'}</span>
            <span>{language === 'en' ? 'English' : '日本語'}</span>
          </button>

          {/* Clerk User Button with Sign Out */}
          <div className="flex items-center">
            <UserButton 
              afterSignOutUrl="/"
              appearance={{
                elements: {
                  avatarBox: "w-10 h-10"
                }
              }}
            />
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;
