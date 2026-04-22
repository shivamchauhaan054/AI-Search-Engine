import React from 'react';
import { ShoppingBag, Store, Package, CheckCircle } from 'lucide-react';

const IntegrationsTab = () => {
  const integrations = [
    { 
      name: 'Shopify', 
      icon: ShoppingBag, 
      status: 'Connected', 
      color: 'green',
      description: 'E-commerce platform integration',
      lastSync: 'Last synced 1 hour ago'
    },
    { 
      name: 'WooCommerce', 
      icon: Store, 
      status: 'Available', 
      color: 'slate',
      description: 'WordPress e-commerce integration'
    },
    { 
      name: 'Magento', 
      icon: Package, 
      status: 'Available', 
      color: 'slate',
      description: 'Enterprise e-commerce platform'
    }
  ];

  return (
    <div className="space-y-4">
      {integrations.map((integration, i) => (
        <div 
          key={i} 
          className="flex items-center justify-between p-6 border-2 border-slate-200 rounded-xl hover:border-blue-300 hover:shadow-md transition-all duration-200"
        >
          <div className="flex items-center gap-4 flex-1">
            <div className={`w-12 h-12 rounded-xl bg-slate-100 flex items-center justify-center ${
              integration.status === 'Connected' ? 'bg-green-50' : ''
            }`}>
              <integration.icon className={`w-6 h-6 ${
                integration.status === 'Connected' ? 'text-green-600' : 'text-slate-600'
              }`} />
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-1">
                <h3 className="font-bold text-lg text-slate-900">{integration.name}</h3>
                {integration.status === 'Connected' && (
                  <CheckCircle className="w-5 h-5 text-green-600" />
                )}
              </div>
              <p className="text-sm text-slate-600">{integration.description}</p>
              {integration.lastSync && (
                <p className="text-xs text-slate-500 mt-1">{integration.lastSync}</p>
              )}
            </div>
          </div>
          <button 
            className={`px-6 py-2 rounded-lg font-semibold transition-colors ${
              integration.status === 'Connected'
                ? 'bg-green-100 text-green-700 hover:bg-green-200'
                : 'bg-blue-600 text-white hover:bg-blue-700 shadow-md hover:shadow-lg'
            }`}
          >
            {integration.status === 'Connected' ? 'Manage' : 'Connect'}
          </button>
        </div>
      ))}
    </div>
  );
};

export default IntegrationsTab;
