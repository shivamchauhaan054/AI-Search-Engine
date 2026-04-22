import React, { useState, useEffect } from 'react';
import { RefreshCw, Edit, Settings, FileText, ShoppingBag, Plus, CheckCircle, Clock } from 'lucide-react';
import { apiService } from '../../../services/api.service';

const OverviewTab = ({ uploadState }) => {
  const [stats, setStats] = useState({ total_products: 0, last_sync: 'Never' });
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await apiService.products.getStats();
        setStats(data);
      } catch (error) {
        console.error("Failed to fetch stats", error);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, []);

  const handleSync = async () => {
    setSyncing(true);
    try {
      await apiService.products.sync();
      // Optimistic update or refresh stats
      const data = await apiService.products.getStats();
      setStats(data);
    } catch (error) {
      console.error("Sync failed", error);
    } finally {
      // Small delay just to show visually it did something if it was too fast
      setTimeout(() => setSyncing(false), 500);
    }
  };

  // Determine display values based on API stats
  // If stats.total_products > 0, it means we have data in DB, so it's active.
  const displayCount = stats.total_products || 0;
  const isActive = displayCount > 0;
  const displayStatus = isActive ? 'Active' : 'Inactive';
  const displayStatusColor = isActive ? 'bg-green-100 text-green-700' : 'bg-slate-100 text-slate-500';

  const sources = [
    {
      type: 'CSV Upload',
      icon: FileText,
      iconColor: 'text-blue-600',
      status: displayStatus,
      statusColor: displayStatusColor,
      description: `${loading ? '...' : displayCount.toLocaleString()} products indexed`,
      lastSync: stats.last_sync
    },
    {
      type: 'Shopify',
      icon: ShoppingBag,
      iconColor: 'text-slate-400',
      status: 'Coming Soon',
      statusColor: 'bg-slate-100 text-slate-500',
      description: 'Connect your Shopify store',
      lastSync: '-'
    }
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {sources.map((source, i) => (
          <div key={i} className={`p-6 border-2 border-slate-200 rounded-xl transition-all duration-200 ${source.status === 'Coming Soon' ? 'opacity-70' : 'hover:border-blue-300 hover:shadow-md'}`}>
            <div className="flex items-center justify-between mb-4">
              <source.icon className={`w-8 h-8 ${source.iconColor}`} />
              <span className={`px-3 py-1 ${source.statusColor} rounded-full text-xs font-semibold`}>
                {source.status}
              </span>
            </div>
            <h3 className="font-bold text-lg mb-1 text-slate-900">{source.type}</h3>
            <p className="text-sm text-slate-600 mb-4">{source.description}</p>

            {source.type === 'CSV Upload' && (
              <div className="flex gap-2">
                <button
                  onClick={handleSync}
                  disabled={syncing}
                  className="flex-1 px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50 transition-colors flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <RefreshCw className={`w-4 h-4 ${syncing ? 'animate-spin' : ''}`} />
                  {syncing ? 'Syncing...' : 'Sync'}
                </button>
                <button className="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50 transition-colors">
                  <Edit className="w-4 h-4" />
                </button>
              </div>
            )}

            {source.type === 'Shopify' && (
              <div className="flex gap-2">
                <button disabled className="flex-1 px-4 py-2 border border-slate-200 rounded-lg text-sm font-medium text-slate-400 cursor-not-allowed">
                  Connect
                </button>
              </div>
            )}
          </div>
        ))}

        <div className="p-6 border-2 border-dashed border-slate-300 rounded-xl flex flex-col items-center justify-center text-center hover:border-blue-400 hover:bg-blue-50/50 transition-all cursor-pointer group">
          <Plus className="w-12 h-12 text-slate-400 mb-3 group-hover:text-blue-600 transition-colors" />
          <h3 className="font-bold text-lg mb-1 text-slate-900">Add Source</h3>
          <p className="text-sm text-slate-600">Connect a new data source</p>
        </div>
      </div>
    </div>
  );
};

export default OverviewTab;
