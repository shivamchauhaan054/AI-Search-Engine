import React, { useState } from 'react';
import { Search, MousePointer, Zap, TrendingUp, Download, ArrowUp } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { useDarkMode } from '../../context/DarkModeContext';

const Analytics = () => {
  const { darkMode } = useDarkMode();
  const [timeRange, setTimeRange] = useState('7 Days');

  const stats = [
    { label: 'Total Searches', value: '12,432', change: '+18%', icon: Search, color: 'text-blue-600 bg-blue-50' },
    { label: 'Click Rate', value: '62.5%', change: '+4.2%', icon: MousePointer, color: 'text-green-600 bg-green-50' },
    { label: 'Avg Response Time', value: '1.2s', change: '-0.3s', icon: Zap, color: 'text-orange-600 bg-orange-50' },
    { label: 'Conversion Rate', value: '8.9%', change: '+2.1%', icon: TrendingUp, color: 'text-purple-600 bg-purple-50' }
  ];

  // Mock data for the chart
  const trendData = [
    { name: 'Mon', volume: 420 },
    { name: 'Tue', volume: 580 },
    { name: 'Wed', volume: 390 },
    { name: 'Thu', volume: 720 },
    { name: 'Fri', volume: 650 },
    { name: 'Sat', volume: 890 },
    { name: 'Sun', volume: 1100 },
    { name: 'Mon', volume: 950 },
    { name: 'Tue', volume: 1200 },
    { name: 'Wed', volume: 880 },
    { name: 'Thu', volume: 1050 },
    { name: 'Fri', volume: 920 },
    { name: 'Sat', volume: 1150 },
    { name: 'Sun', volume: 1000 },
  ];

  const funnelData = [
    { label: 'Searches', value: 12432, percent: 100, color: 'bg-blue-600' },
    { label: 'Results Shown', value: 11890, percent: 96, color: 'bg-indigo-500' },
    { label: 'Clicks', value: 7432, percent: 60, color: 'bg-purple-500' },
    { label: 'Add to Cart', value: 2234, percent: 18, color: 'bg-violet-500' },
    { label: 'Purchases', value: 1106, percent: 9, color: 'bg-fuchsia-500' }
  ];

  const topQueries = [
    { query: 'wireless headphones under $100', count: 432, ctr: 68 },
    { query: 'laptop for video editing', count: 389, ctr: 72 },
    { query: 'best gaming mouse 2024', count: 356, ctr: 55 },
    { query: '4k monitor 27 inch', count: 298, ctr: 81 },
    { query: 'mechanical keyboard quiet', count: 267, ctr: 63 }
  ];

  const failedSearches = [
    { query: 'red widgets size xl', count: 23 },
    { query: 'bluetooth adapter usb 3.0', count: 18 },
    { query: 'cable organizer desk mount', count: 15 },
    { query: 'smart bulb alexa compatible', count: 12 }
  ];

  return (
    <div className={`p-8 space-y-6 min-h-screen transition-colors duration-500 ${darkMode ? 'bg-[#0B1020]' : ''}`}>
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">
          <span className={darkMode ? 'text-white' : 'text-slate-900'}>Analytics & </span>
          <span className="bg-gradient-to-r from-blue-600 to-cyan-500 bg-clip-text text-transparent">Insights</span>
        </h1>
        <p className={darkMode ? 'text-slate-400' : 'text-slate-600'}>Track performance and understand user behavior</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat, i) => (
          <div key={i} className={`rounded-xl border p-6 transition-all duration-300 ${
            darkMode 
              ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10 hover:scale-105 hover:shadow-xl hover:shadow-blue-500/20' 
              : 'bg-white border-slate-200 hover:shadow-lg'
          }`}>
            <div className="flex items-center justify-between mb-4">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${stat.color}`}>
                <stat.icon className="w-6 h-6" />
              </div>
              <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-semibold flex items-center gap-1">
                <ArrowUp className="w-3 h-3" />
                {stat.change}
              </span>
            </div>
            <p className={`text-sm mb-1 font-medium ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>{stat.label}</p>
            <p className={`text-3xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Search Volume Chart */}
        <div className={`lg:col-span-2 rounded-xl border p-6 transition-all duration-300 ${
          darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10' : 'bg-white border-slate-200 hover:shadow-lg'
        }`}>
          <div className="flex items-center justify-between mb-6">
            <h3 className={`text-lg font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>Search Volume Trend</h3>
            <div className={`flex rounded-lg p-1 gap-1 ${darkMode ? 'bg-slate-700' : 'bg-slate-100'}`}>
              {['7 Days', '30 Days', '90 Days'].map((range) => (
                <button
                  key={range}
                  onClick={() => setTimeRange(range)}
                  className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all ${
                    timeRange === range
                      ? 'bg-blue-600 text-white shadow-sm'
                      : darkMode
                        ? 'text-slate-300 hover:text-white hover:bg-slate-600'
                        : 'text-slate-600 hover:text-slate-900 hover:bg-white/50'
                  }`}
                >
                  {range}
                </button>
              ))}
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={trendData}
                margin={{ top: 10, right: 10, left: 0, bottom: 0 }}
              >
                <defs>
                  <linearGradient id="colorVolume" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={darkMode ? '#334155' : '#e2e8f0'} />
                <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: darkMode ? '#94a3b8' : '#64748b', fontSize: 12 }} dy={10} />
                <YAxis axisLine={false} tickLine={false} tick={{ fill: darkMode ? '#94a3b8' : '#64748b', fontSize: 12 }} />
                <Tooltip
                  contentStyle={{ 
                    backgroundColor: darkMode ? '#1e293b' : '#fff', 
                    borderRadius: '8px', 
                    border: `1px solid ${darkMode ? '#475569' : '#e2e8f0'}`, 
                    boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                    color: darkMode ? '#fff' : '#1e293b'
                  }}
                  itemStyle={{ color: darkMode ? '#fff' : '#1e293b' }}
                />
                <Area type="monotone" dataKey="volume" stroke="#3b82f6" strokeWidth={3} fillOpacity={1} fill="url(#colorVolume)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Search Funnel */}
        <div className={`rounded-xl border p-6 transition-all duration-300 ${
          darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10' : 'bg-white border-slate-200 hover:shadow-lg'
        }`}>
          <h3 className={`text-lg font-bold mb-6 ${darkMode ? 'text-white' : 'text-slate-900'}`}>Search Funnel</h3>
          <div className="space-y-6">
            {funnelData.map((step, i) => (
              <div key={i}>
                <div className="flex justify-between mb-2">
                  <span className={`text-sm font-medium ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>{step.label}</span>
                  <span className={`text-sm font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>{step.value.toLocaleString()}</span>
                </div>
                <div className={`h-3 rounded-full overflow-hidden ${darkMode ? 'bg-slate-700' : 'bg-slate-100'}`}>
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${step.color}`}
                    style={{ width: `${step.percent}%` }}
                  ></div>
                </div>
                <p className={`text-xs mt-1 font-medium ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>{step.percent}% conversion</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className={`rounded-xl border p-6 transition-all duration-300 ${
          darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10' : 'bg-white border-slate-200 hover:shadow-lg'
        }`}>
          <div className="flex items-center justify-between mb-6">
            <h3 className={`font-bold text-lg ${darkMode ? 'text-white' : 'text-slate-900'}`}>Top Search Queries</h3>
            <button className="text-sm text-blue-600 font-semibold hover:text-blue-700 flex items-center gap-1">
              <Download className="w-4 h-4" />
              Export
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className={darkMode ? 'bg-slate-700' : 'bg-slate-50'}>
                <tr>
                  <th className={`px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                    darkMode ? 'text-slate-300' : 'text-slate-600'
                  }`}>Query</th>
                  <th className={`px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                    darkMode ? 'text-slate-300' : 'text-slate-600'
                  }`}>Count</th>
                  <th className={`px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider ${
                    darkMode ? 'text-slate-300' : 'text-slate-600'
                  }`}>CTR</th>
                </tr>
              </thead>
              <tbody className={`divide-y ${darkMode ? 'divide-slate-700' : 'divide-slate-100'}`}>
                {topQueries.map((row, i) => (
                  <tr key={i} className={`transition-colors ${
                    darkMode ? 'hover:bg-slate-700' : 'hover:bg-slate-50'
                  }`}>
                    <td className={`px-4 py-3 text-sm font-medium ${darkMode ? 'text-slate-200' : 'text-slate-900'}`}>{row.query}</td>
                    <td className={`px-4 py-3 text-sm font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`}>{row.count}</td>
                    <td className="px-4 py-3 text-sm">
                      <span className="px-2 py-1 bg-green-100 text-green-700 rounded text-xs font-semibold">
                        {row.ctr}%
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className={`rounded-xl border p-6 transition-all duration-300 ${
          darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10' : 'bg-white border-slate-200 hover:shadow-lg'
        }`}>
          <div className="flex items-center justify-between mb-6">
            <h3 className={`font-bold text-lg ${darkMode ? 'text-white' : 'text-slate-900'}`}>Failed Searches</h3>
            <button className="text-sm text-blue-600 font-semibold hover:text-blue-700">View All</button>
          </div>
          <div className="space-y-3">
            {failedSearches.map((item, i) => (
              <div key={i} className={`p-4 border rounded-lg transition-colors ${
                darkMode 
                  ? 'bg-red-900/20 border-red-800 hover:bg-red-900/30' 
                  : 'bg-red-50 border-red-200 hover:bg-red-100'
              }`}>
                <div className="flex justify-between items-start mb-2">
                  <p className={`text-sm font-medium ${darkMode ? 'text-slate-200' : 'text-slate-900'}`}>{item.query}</p>
                  <span className={`text-xs font-semibold ${darkMode ? 'text-slate-400' : 'text-slate-500'}`}>{item.count}x</span>
                </div>
                <p className={`text-xs mb-2 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>No results found</p>
                <button className="text-xs text-blue-600 font-semibold hover:text-blue-700">
                  Add to catalog
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Analytics;
