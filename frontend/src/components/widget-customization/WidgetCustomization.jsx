import React, { useState } from 'react';
import WidgetSettings from './WidgetSettings';
import WidgetPreview from './WidgetPreview';
import AIAssistantPage from '../ecommerce/AIAssistantPage';
import { Monitor, Smartphone, Tablet } from 'lucide-react';
import { useLanguage } from '../../context/LanguageContext';
import { useDarkMode } from '../../context/DarkModeContext';

const WidgetCustomization = ({ setIsFullScreen, isFullScreen }) => {
    const { t } = useLanguage();
    const { darkMode } = useDarkMode();
    const [settings, setSettings] = useState({
        title: 'AI Shopping Assistant',
        subtitle: 'Your personal stylist and shopping expert. Tell me the occasion, mood, or style, and I\'ll curate the perfect collection for you.',
        searchPlaceholder: "Try: I'm going to my friend's sister wedding...",
        welcomeMessage: 'Hello! How can we Help You?',
        primaryColor: '#8b5cf6', // Indigo 500 -> Violet 500
        font: 'Inter, sans-serif',
        logo: ''
    });
    const [viewMode, setViewMode] = useState('desktop'); // 'desktop' | 'mobile'
    const [showProductGallery, setShowProductGallery] = useState(false);

    const handleApplyChanges = () => {
        // Mock save functionality
        console.log("Saving widget settings:", settings);

        // Show success alert
        // alert("Changes applied successfully! Launching AI Store...");

        // Setup Full Screen & Show Page
        setShowProductGallery(true);
        if (setIsFullScreen) setIsFullScreen(true);
    };

    // If showing ecommerce page, render only that
    // If showing ecommerce page, render only that
    if (showProductGallery || isFullScreen) {
        return (
            <div className="h-full w-full bg-white overflow-y-auto">
                {/* 
                    AIAssistantPage typically expects to be its own route. 
                    Since we are rendering it embedded, it should work fine given we added BrowserRouter. 
                 */}
                <AIAssistantPage />

                {/* Optional: Add a floating back button if the user wants to return to styling */}
                <button
                    onClick={() => {
                        setShowProductGallery(false);
                        if (setIsFullScreen) setIsFullScreen(false);
                    }}
                    className="fixed bottom-4 left-4 z-50 px-4 py-2 bg-slate-800 text-white rounded-full shadow-lg text-sm hover:bg-slate-700"
                >
                    Back to Customization
                </button>
            </div>
        );
    }

    return (
        <div className={`h-full flex flex-col transition-colors duration-500 ${darkMode ? 'bg-[#0B1020]' : ''}`}>
            <div className={`flex-none p-6 border-b flex justify-between items-center ${darkMode ? 'bg-[#0F172A]/80 backdrop-blur-xl border-slate-800' : 'bg-white border-slate-200'}`}>
                <div>
                    <h1 className={`text-2xl font-bold ${darkMode ? 'text-white' : 'text-slate-800'}`}>{t('widgetCustomization')}</h1>
                    <p className={darkMode ? 'text-slate-400' : 'text-slate-500'}>{t('customizeWidget')}</p>
                </div>
                <div className="flex gap-2">
                    <button
                        onClick={handleApplyChanges}
                        className="px-4 py-2 bg-indigo-600 text-white text-sm font-semibold rounded-md hover:bg-indigo-700 transition-colors shadow-sm"
                    >
                        {t('applyChanges')}
                    </button>
                    <button
                        onClick={() => {
                            setShowProductGallery(true);
                            if (setIsFullScreen) setIsFullScreen(true);
                        }}
                        className="px-4 py-2 bg-white border border-slate-200 text-slate-700 text-sm font-semibold rounded-md hover:bg-slate-50 transition-colors shadow-sm"
                    >
                        {t('newPage')}
                    </button>
                </div>
            </div>

            <div className="flex-1 overflow-hidden p-6">
                <div className="h-full grid grid-cols-1 lg:grid-cols-12 gap-6">
                    {/* Settings Panel - 4 columns */}
                    <div className="lg:col-span-4 h-full overflow-hidden">
                        <WidgetSettings settings={settings} onUpdate={setSettings} />
                    </div>

                    {/* Preview Panel - 8 columns */}
                    <div className={`lg:col-span-8 h-full rounded-2xl border overflow-hidden flex flex-col ${darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10' : 'bg-slate-50 border-slate-200'}`}>
                        <div className={`flex-none p-4 border-b flex justify-between items-center ${darkMode ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
                            <h2 className={`font-semibold flex items-center gap-2 ${darkMode ? 'text-white' : 'text-slate-700'}`}>
                                <Monitor size={20} className="text-indigo-500" />
                                {t('livePreview')}
                            </h2>
                            <div className="flex bg-slate-100 p-1 rounded-lg">
                                <button
                                    onClick={() => setViewMode('desktop')}
                                    className={`px-3 py-1.5 rounded-md text-sm font-medium transition-all flex items-center gap-2 ${viewMode === 'desktop' ? darkMode ? 'bg-slate-700 text-white shadow-sm' : 'bg-white text-slate-800 shadow-sm' : darkMode ? 'text-slate-300 hover:text-white' : 'text-slate-500 hover:text-slate-700'}`}
                                >
                                    <Monitor size={16} /> {t('desktop')}
                                </button>
                                <button
                                    onClick={() => setViewMode('tablet')}
                                    className={`px-3 py-1.5 rounded-md text-sm font-medium transition-all flex items-center gap-2 ${viewMode === 'tablet' ? darkMode ? 'bg-slate-700 text-white shadow-sm' : 'bg-white text-slate-800 shadow-sm' : darkMode ? 'text-slate-300 hover:text-white' : 'text-slate-500 hover:text-slate-700'}`}
                                >
                                    <Tablet size={16} /> {t('tablet')}
                                </button>
                                <button
                                    onClick={() => setViewMode('mobile')}
                                    className={`px-3 py-1.5 rounded-md text-sm font-medium transition-all flex items-center gap-2 ${viewMode === 'mobile' ? darkMode ? 'bg-slate-700 text-white shadow-sm' : 'bg-white text-slate-800 shadow-sm' : darkMode ? 'text-slate-300 hover:text-white' : 'text-slate-500 hover:text-slate-700'}`}
                                >
                                    <Smartphone size={16} /> {t('mobile')}
                                </button>
                            </div>
                        </div>

                        {/* Preview Container - Full Height */}
                        <div className={`flex-1 overflow-hidden p-4 flex items-center justify-center ${darkMode ? 'bg-slate-950' : 'bg-slate-200/50'}`}>
                            <WidgetPreview settings={settings} viewMode={viewMode} />
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default WidgetCustomization;
