import React, { useState, useEffect } from 'react';
import { Search, MousePointer, Zap, TrendingUp, Download, ArrowUp, Loader2, Flame } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { useDarkMode } from '../../context/DarkModeContext';
import { apiService } from '../../services/api.service';

const DashboardHome = ({ setCurrentPage }) => {
  const { darkMode } = useDarkMode();
  const [timeRange, setTimeRange] = useState('This Year');

  const [loading, setLoading] = useState(true);
  const [hasLoadedOnce, setHasLoadedOnce] = useState(false);
  const [data, setData] = useState({
    stats: [],
    trendData: [],
    funnelData: [],
    topQueries: [],
    failedSearches: []
  });

  useEffect(() => {
    let cancelled = false;
    let inFlight = false;

    const fetchData = async ({ showSpinner } = { showSpinner: false }) => {
      if (inFlight) return;
      inFlight = true;
      console.log("DashboardHome: Start fetching data, timeRange:", timeRange);
      if (showSpinner) setLoading(true);
      try {
        const result = await apiService.analytics.getDashboardData(timeRange);
        console.log("DashboardHome: Data fetched successfully:", result);
        if (!cancelled) setData(result);
      } catch (err) {
        console.error("DashboardHome: Failed to fetch dashboard data", err);
      } finally {
        console.log("DashboardHome: Finally block reached, setting loading false");
        if (!cancelled) {
          if (showSpinner) setLoading(false);
          setHasLoadedOnce(true);
        }
        inFlight = false;
      }
    };
    fetchData({ showSpinner: !hasLoadedOnce });

    // Realtime refresh:
    // - Poll every 5s while dashboard is mounted
    // - Listen for BroadcastChannel messages from AI assistant searches
    const poll = setInterval(() => fetchData({ showSpinner: false }), 5000);

    let bc;
    try {
      bc = new BroadcastChannel('analytics');
      bc.onmessage = (evt) => {
        if (evt?.data?.type === 'search') fetchData({ showSpinner: false });
      };
    } catch {
      // ignore (older browsers)
    }

    return () => {
      cancelled = true;
      clearInterval(poll);
      try { bc?.close(); } catch { /* ignore */ }
    };
  }, [timeRange, hasLoadedOnce]);

  if (loading) {
    return (
      <div className={`flex items-center justify-center min-h-screen ${darkMode ? 'bg-[#0B1020]' : 'bg-slate-50'}`}>
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="w-10 h-10 animate-spin text-blue-600" />
          <p className={darkMode ? 'text-white' : 'text-slate-900'}>Loading Dashboard...</p>
        </div>
      </div>
    );
  }

  const { stats, trendData, funnelData, topQueries, failedSearches } = data;

  return (
    <div className={`p-8 space-y-6 min-h-screen transition-colors duration-500 ${darkMode ? 'bg-[#0B1020]' : ''}`}>
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">
          <span className={darkMode ? 'text-white' : 'text-slate-900'}>Your Store at a </span>
          <span className="bg-gradient-to-r from-blue-600 to-cyan-500 bg-clip-text text-transparent">Glance</span>
        </h1>
        <p className={darkMode ? 'text-slate-400' : 'text-slate-600'}>Real-time snapshot of revenue, orders, and customers</p>
      </div>

      <div className="flex justify-end mb-6 -mt-16">
        <button
          onClick={() => setCurrentPage && setCurrentPage('upload')}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors shadow-lg shadow-blue-500/20"
        >
          <Zap className="w-4 h-4" />
          Setup New Store
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat, i) => (
          <div key={i} className={`rounded-xl border p-6 transition-all duration-300 ${darkMode
            ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10 hover:scale-105 hover:shadow-xl hover:shadow-blue-500/20'
            : 'bg-white border-slate-200 hover:shadow-lg'
            }`}>
            <div className="flex items-center justify-between mb-4">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${stat.color}`}>
                {/* Icon mapping needs to be handled if icons are strings or components */}
                {/* For now assuming backend returns strings we map manually or simplisticly */}
                {/* Re-using icons from import for simplicity since backend doesn't send component */}
                <Search className="w-6 h-6" />
              </div>
              <span className={`px-3 py-1 rounded-full text-sm font-semibold flex items-center gap-1 ${darkMode ? 'bg-green-500/20 text-green-400' : 'bg-green-100 text-green-700'
                }`}>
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
        <div className={`lg:col-span-2 rounded-xl border p-6 transition-all duration-300 ${darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10' : 'bg-white border-slate-200 hover:shadow-lg'
          }`}>
          <div className="flex items-center justify-between mb-6">
            <h3 className={`text-lg font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>Search Volume Trend</h3>
            <div className={`flex rounded-lg p-1 gap-1 ${darkMode ? 'bg-slate-700' : 'bg-slate-100'}`}>
              {['7 Days', '30 Days', '90 Days'].map((range) => (
                <button
                  key={range}
                  onClick={() => setTimeRange(range)}
                  className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all ${timeRange === range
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
        <div className={`rounded-xl border p-6 transition-all duration-300 ${darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10' : 'bg-white border-slate-200 hover:shadow-lg'
          }`}>
          <h3 className={`text-lg font-bold mb-6 ${darkMode ? 'text-white' : 'text-slate-900'}`}>Search Funnel</h3>
          <div className="space-y-6">
            {funnelData && funnelData.map((item, i) => (
              <div key={i} className="space-y-2">
                <div className="flex justify-between items-center">
                  <span className={darkMode ? 'text-slate-300' : 'text-slate-600'}>{item.label}</span>
                  <span className={darkMode ? 'text-white' : 'text-slate-900'}>
                    {item.value.toLocaleString()} ({item.percent}%)
                    {item.percent > 100 && (
                      <span className="inline-flex items-center ml-2 align-middle" title="Over 100% (multiple actions per search)">
                        <Flame className="w-4 h-4 text-orange-500" />
                      </span>
                    )}
                  </span>
                </div>
                <div className={`h-2 rounded-full ${darkMode ? 'bg-slate-700' : 'bg-slate-100'}`}>
                  <div className={`h-2 rounded-full ${item.color}`} style={{ width: `${Math.min(100, item.percent)}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className={`rounded-xl border p-6 transition-all duration-300 ${darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10' : 'bg-white border-slate-200 hover:shadow-lg'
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
                  <th className={`px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider ${darkMode ? 'text-slate-300' : 'text-slate-600'
                    }`}>Query</th>
                  <th className={`px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider ${darkMode ? 'text-slate-300' : 'text-slate-600'
                    }`}>Count</th>
                  <th className={`px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider ${darkMode ? 'text-slate-300' : 'text-slate-600'
                    }`}>CTR</th>
                </tr>
              </thead>
              <tbody className={`divide-y ${darkMode ? 'divide-slate-700' : 'divide-slate-100'}`}>
                {topQueries.map((row, i) => (
                  <tr key={i} className={`transition-colors ${darkMode ? 'hover:bg-slate-700' : 'hover:bg-slate-50'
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

        <div className={`rounded-xl border p-6 transition-all duration-300 ${darkMode ? 'bg-white/5 backdrop-blur-xl border-white/10 hover:bg-white/10' : 'bg-white border-slate-200 hover:shadow-lg'
          }`}>
          <div className="flex items-center justify-between mb-6">
            <h3 className={`font-bold text-lg ${darkMode ? 'text-white' : 'text-slate-900'}`}>Failed Searches</h3>
            <button className="text-sm text-blue-600 font-semibold hover:text-blue-700">View All</button>
          </div>
          <div className="space-y-3">
            {(!failedSearches || failedSearches.length === 0) ? (
              <div className={`p-6 border rounded-lg text-center ${darkMode ? 'bg-white/5 border-white/10 text-slate-300' : 'bg-slate-50 border-slate-200 text-slate-600'}`}>
                <p className="text-sm font-semibold">No failed searches yet</p>
                <p className="text-xs mt-1 opacity-80">When a search returns 0 results, it will show up here.</p>
              </div>
            ) : (
              failedSearches.map((item, i) => (
                <div key={i} className={`p-4 border rounded-lg transition-colors ${darkMode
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
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardHome;
