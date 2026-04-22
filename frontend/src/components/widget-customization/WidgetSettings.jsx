import React from 'react';
import { Palette, Type, MessageSquare, Image, Layout } from 'lucide-react';
import { useDarkMode } from '../../context/DarkModeContext';

const WidgetSettings = ({ settings, onUpdate }) => {
    const { darkMode } = useDarkMode();

    const handleChange = (key, value) => {
        onUpdate({ ...settings, [key]: value });
    };

    const fonts = [
        { name: 'Inter', value: 'Inter, sans-serif' },
        { name: 'Roboto', value: 'Roboto, sans-serif' },
        { name: 'Open Sans', value: '"Open Sans", sans-serif' },
        { name: 'Lato', value: 'Lato, sans-serif' },
        { name: 'Poppins', value: 'Poppins, sans-serif' },
    ];

    return (
        <div className="h-full overflow-y-auto pr-2 custom-scrollbar">
            <div className="space-y-8 pb-10">

                {/* Section: Appearance */}
                <section>
                    <h3 className={`text-lg font-semibold mb-4 flex items-center gap-2 ${darkMode ? 'text-white' : 'text-slate-800'}`}>
                        <Palette size={20} className={darkMode ? 'text-cyan-400' : 'text-indigo-500'} />
                        Appearance
                    </h3>
                    <div className={`rounded-xl border p-5 shadow-sm space-y-6 ${darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10' : 'bg-white border-slate-200'}`}>

                        {/* Primary Color */}
                        <div>
                            <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>Primary Color</label>
                            <div className="flex items-center gap-4">
                                <input
                                    type="color"
                                    value={settings.primaryColor}
                                    onChange={(e) => handleChange('primaryColor', e.target.value)}
                                    className="h-10 w-20 p-1 rounded border border-slate-200 cursor-pointer"
                                />
                                <input
                                    type="text"
                                    value={settings.primaryColor}
                                    onChange={(e) => handleChange('primaryColor', e.target.value)}
                                    className="flex-1 px-3 py-2 border border-slate-200 rounded-lg text-sm text-slate-600 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all"
                                    placeholder="#000000"
                                />
                            </div>
                        </div>

                        {/* Font Family */}
                        <div>
                            <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>Font Family</label>
                            <div className="grid grid-cols-2 lg:grid-cols-3 gap-2">
                                {fonts.map((f) => (
                                    <button
                                        key={f.name}
                                        onClick={() => handleChange('font', f.value)}
                                        className={`px-3 py-2 text-sm border rounded-lg transition-all text-left ${settings.font === f.value
                                            ? 'border-indigo-500 ring-1 ring-indigo-500 bg-indigo-50 text-indigo-700'
                                            : 'border-slate-200 hover:border-slate-300 text-slate-600 bg-white'
                                            }`}
                                        style={{ fontFamily: f.value }}
                                    >
                                        {f.name}
                                    </button>
                                ))}
                            </div>
                        </div>

                    </div>
                </section>

                {/* Section: Text & Content */}
                <section>
                    <h3 className={`text-lg font-semibold mb-4 flex items-center gap-2 ${darkMode ? 'text-white' : 'text-slate-800'}`}>
                        <Type size={20} className={darkMode ? 'text-cyan-400' : 'text-indigo-500'} />
                        Text & Content
                    </h3>
                    <div className={`rounded-xl border p-5 shadow-sm space-y-6 ${darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10' : 'bg-white border-slate-200'}`}>

                        {/* Widget Title */}
                        <div>
                            <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>Widget Title</label>
                            <input
                                type="text"
                                value={settings.title}
                                onChange={(e) => handleChange('title', e.target.value)}
                                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all"
                                placeholder="e.g. Support Team"
                            />
                        </div>

                        {/* Subtitle */}
                        <div>
                            <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>Subtitle</label>
                            <input
                                type="text"
                                value={settings.subtitle}
                                onChange={(e) => handleChange('subtitle', e.target.value)}
                                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all"
                                placeholder="e.g. We typically reply in minutes"
                            />
                        </div>

                        {/* Search Placeholder */}
                        <div>
                            <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>Search Placeholder</label>
                            <input
                                type="text"
                                value={settings.searchPlaceholder}
                                onChange={(e) => handleChange('searchPlaceholder', e.target.value)}
                                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all"
                                placeholder="e.g. Try: I need a dress..."
                            />
                        </div>

                        {/* Welcome Message */}
                        <div>
                            <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>Welcome Message</label>
                            <textarea
                                rows={3}
                                value={settings.welcomeMessage}
                                onChange={(e) => handleChange('welcomeMessage', e.target.value)}
                                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all resize-none"
                                placeholder="Message shown when chat opens..."
                            />
                        </div>

                    </div>
                </section>

                {/* Section: Brand Identity */}
                <section>
                    <h3 className={`text-lg font-semibold mb-4 flex items-center gap-2 ${darkMode ? 'text-white' : 'text-slate-800'}`}>
                        <Image size={20} className={darkMode ? 'text-cyan-400' : 'text-indigo-500'} />
                        Brand Identity
                    </h3>
                    <div className={`rounded-xl border p-5 shadow-sm ${darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10' : 'bg-white border-slate-200'}`}>
                        <div className="flex items-center gap-4">
                            <div className="w-16 h-16 bg-slate-100 rounded-full border border-slate-200 flex items-center justify-center overflow-hidden">
                                {settings.logo ? (
                                    <img src={settings.logo} alt="Logo" className="w-full h-full object-cover" />
                                ) : (
                                    <MessageSquare className="text-slate-400" />
                                )}
                            </div>
                            <div>
                                <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>Company Logo URL</label>
                                <input
                                    type="text"
                                    value={settings.logo || ''}
                                    onChange={(e) => handleChange('logo', e.target.value)}
                                    className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all mb-2"
                                    placeholder="https://example.com/logo.png"
                                />
                                <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-500'}`}>Recommended size: 128x128px (PNG/JPG)</p>
                            </div>
                        </div>
                    </div>
                </section>

            </div>
        </div>
    );
};

export default WidgetSettings;
