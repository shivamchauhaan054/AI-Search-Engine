import React, { useState } from 'react';
import { MessageSquare, X, Send, Paperclip, Loader2, Sparkles, ArrowLeft } from 'lucide-react';

const WidgetPreview = ({ settings, viewMode = 'desktop', fullScreen = false, onBack }) => {
    const [isOpen, setIsOpen] = useState(true);

    // Default values to prevent crashes if settings are missing
    const {
        title = "Chatty Zilla",
        subtitle = "We reply immediately",
        welcomeMessage = "Hello! How can we help you?",
        searchPlaceholder = "Try: I'm going to my friend's sister wedding...",
        primaryColor = "#6366f1", // Indigo 500
        font = "Inter",
        logo = null, // URL or null
    } = settings || {};

    const isMobile = viewMode === 'mobile';
    const isTablet = viewMode === 'tablet';

    const getContainerStyle = () => {
        if (fullScreen) {
            // Full screen mode - no borders or device frames
            return 'w-full h-full';
        }
        if (isMobile) {
            return 'w-[320px] h-full rounded-[2.5rem] border-8 border-slate-800 shadow-xl ring-4 ring-slate-900/10'; // Mobile: Full available height
        } else if (isTablet) {
            return 'w-[768px] h-full rounded-[2rem] border-8 border-slate-800 shadow-xl ring-4 ring-slate-900/10'; // Tablet: 768px wide, Full height
        } else {
            // Desktop: Full container size, Browser Style
            return 'w-full h-full rounded-xl border border-slate-300 shadow-2xl';
        }
    };

    return (
        <div className={`relative h-full w-full flex items-center justify-center transition-all duration-300 ${isMobile ? 'p-4' : 'p-0'}`}>
            <div
                className={`relative flex flex-col transition-all duration-300 shadow-2xl overflow-hidden bg-slate-100 ${getContainerStyle()}`}
                style={{ fontFamily: font }}
            >
                {/* Helper for simulated devices status bar */}
                {(isMobile || isTablet) && !fullScreen && (
                    <div className="bg-slate-800 text-white text-[10px] px-6 py-2 flex justify-between items-center select-none shrink-0 z-20 relative">
                        <span>9:41</span>
                        <div className="flex gap-1.5">
                            <div className="w-3 h-3 bg-white rounded-full opacity-20"></div>
                            <div className="w-3 h-3 bg-white rounded-full opacity-20"></div>
                            <div className="w-3 h-3 bg-white rounded-full opacity-80"></div>
                        </div>
                    </div>
                )}

                {/* Desktop Browser Header */}
                {(!isMobile && !isTablet) && !fullScreen && (
                    <div className="bg-slate-800 px-4 py-3 flex items-center gap-4 shrink-0 z-20 relative select-none">
                        {/* Window Controls */}
                        <div className="flex gap-2">
                            <div className="w-3 h-3 rounded-full bg-red-500/80"></div>
                            <div className="w-3 h-3 rounded-full bg-yellow-500/80"></div>
                            <div className="w-3 h-3 rounded-full bg-green-500/80"></div>
                        </div>

                        {/* Address Bar */}
                        <div className="flex-1 bg-slate-700/50 rounded-md px-3 py-1 text-xs text-slate-400 flex items-center justify-center font-mono">
                            ai-assistant.preview
                        </div>

                        <div className="w-10"></div> {/* Spacer balance */}
                    </div>
                )}

                {/* Chat Interface Container */}
                <div className="flex-1 relative flex flex-col overflow-hidden bg-white">
                    {/* Back Button for Full Screen Mode */}
                    {fullScreen && onBack && (
                        <div className="absolute top-4 left-4 z-30">
                            <button
                                onClick={onBack}
                                className="p-3 bg-white/90 backdrop-blur-sm rounded-full shadow-lg hover:bg-white transition-all hover:scale-110"
                            >
                                <ArrowLeft className="w-5 h-5 text-slate-700" />
                            </button>
                        </div>
                    )}
                    
                    {/* Top Section - Colored Background */}
                    <div
                        className="flex-1 flex flex-col items-center justify-center p-6 text-center text-white relative overflow-hidden bg-gradient-to-br from-violet-600 to-indigo-600"
                        style={{}}
                    >
                        {/* Decorative Background Elements */}
                        <div className="absolute top-0 left-0 w-full h-full overflow-hidden opacity-10 pointer-events-none">
                            <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-white rounded-full blur-3xl"></div>
                            <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] bg-white rounded-full blur-3xl"></div>
                        </div>

                        {/* Icon */}
                        <div className="w-12 h-12 bg-white/20 backdrop-blur-sm rounded-xl flex items-center justify-center mb-4 text-white shadow-lg relative z-10">
                            <MessageSquare size={24} strokeWidth={2.5} />
                        </div>

                        {/* Text Content */}
                        <h2 className="text-2xl md:text-3xl font-bold text-white mb-3 relative z-10 leading-tight">
                            {title}
                        </h2>
                        <p className="text-white/90 text-sm md:text-base max-w-[90%] leading-relaxed relative z-10">
                            {subtitle}
                        </p>

                        {/* Search Bar Mockup */}
                        <div className="w-full mt-6 relative z-10">
                            <div className="bg-white rounded-full p-1.5 pl-5 pr-1.5 flex items-center shadow-lg">
                                <input
                                    type="text"
                                    placeholder={searchPlaceholder}
                                    className="text-slate-700 text-sm flex-1 bg-transparent border-none outline-none focus:ring-0 placeholder:text-slate-400 w-full min-w-0"
                                />
                                <button
                                    className="p-2 rounded-full text-white transition-opacity hover:opacity-90"
                                    style={{ backgroundColor: primaryColor }}
                                >
                                    <Send size={16} />
                                </button>
                            </div>
                        </div>

                        {/* Suggestion Pills */}
                        <div className="flex flex-wrap items-center justify-center gap-2 mt-4 text-[10px] opacity-90 max-w-[90%]">
                            <span className="opacity-90 mr-1">Try asking:</span>
                            <span className="bg-white/20 px-3 py-1 rounded-full backdrop-blur-sm cursor-pointer hover:bg-white/30 transition-colors">Summer wedding guest</span>
                            <span className="bg-white/20 px-3 py-1 rounded-full backdrop-blur-sm cursor-pointer hover:bg-white/30 transition-colors">Minimalist home office</span>
                            <span className="bg-white/20 px-3 py-1 rounded-full backdrop-blur-sm cursor-pointer hover:bg-white/30 transition-colors">Hiking gear for beginners</span>
                            <span className="bg-white/20 px-3 py-1 rounded-full backdrop-blur-sm cursor-pointer hover:bg-white/30 transition-colors">Date night outfit</span>
                            <span className="bg-white/20 px-3 py-1 rounded-full backdrop-blur-sm cursor-pointer hover:bg-white/30 transition-colors">Gift for tech lover</span>
                        </div>
                    </div>
                </div>

                {/* Bottom Section - White Background */}
                <div className="bg-white p-8 flex flex-col items-center justify-center text-center gap-4">
                    <div
                        className="w-16 h-16 rounded-2xl flex items-center justify-center mb-2"
                        style={{ color: primaryColor, backgroundColor: `${primaryColor}15` }}
                    >
                        <Sparkles size={32} />
                    </div>

                    <h3 className="text-xl font-bold text-slate-800">
                        Start Your AI Shopping Experience
                    </h3>

                    <p className="text-sm text-slate-500 max-w-xs">
                        Tell me what you're looking for - describe the occasion, your style preferences, or simply what you need!
                    </p>
                </div>
            </div>
        </div>
    );
};

export default WidgetPreview;
