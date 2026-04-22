import React from 'react';
import { ChevronRight, Trash2, Plus } from 'lucide-react';

const MappingTab = ({ columns = [], mapping = {}, onMappingChange }) => {
  // Default expected fields
  const schemaFields = [
    { key: 'title', label: 'Title', required: true },
    { key: 'price', label: 'Price', required: true },
    { key: 'asin', label: 'ASIN', required: false },
    { key: 'upc', label: 'UPC', required: false },
    { key: 'currency', label: 'Currency', required: false },
    { key: 'status', label: 'Status', required: false },
    { key: 'category', label: 'Category', required: false },
    { key: 'description', label: 'Description', required: false },
    { key: 'image_url', label: 'Image URL', required: false },
    { key: 'quantity', label: 'Inventory', required: false },
    { key: 'vendor', label: 'Vendor', required: false },
    { key: 'sku', label: 'SKU', required: false }
  ];

  const handleMapChange = (schemaKey, sourceCol) => {
    onMappingChange({ ...mapping, [schemaKey]: sourceCol });
  };

  return (
    <div className="space-y-6">
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <p className="text-sm text-blue-900">
          <strong>Column Mapping:</strong> Map your source columns to AI search schema fields.
          Required fields are marked with <span className="text-red-500">*</span>
        </p>
      </div>

      <div className="space-y-4">
        {schemaFields.map((field) => (
          <div key={field.key} className="flex items-center gap-4 p-4 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors">
            <div className="w-48 min-w-48">
              <p className="font-semibold text-sm text-slate-900">
                {field.label}
                {field.required && <span className="text-red-500 ml-1">*</span>}
              </p>
              <p className="text-xs text-slate-500 mt-0.5">AI Schema</p>
            </div>
            <ChevronRight className="w-5 h-5 text-slate-400 flex-shrink-0" />
            <select
              value={mapping[field.key] || ''}
              onChange={(e) => handleMapChange(field.key, e.target.value)}
              className="flex-1 px-4 py-2 border border-slate-300 rounded-lg bg-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="">Select Column...</option>
              {columns.map(col => (
                <option key={col} value={col}>{col}</option>
              ))}
            </select>
            {!field.required && mapping[field.key] && (
              <button
                onClick={() => handleMapChange(field.key, '')}
                className="p-2 hover:bg-slate-200 rounded-lg transition-colors text-slate-600 hover:text-red-600"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            )}
          </div>
        ))}
      </div>

      <div className="flex items-center justify-between pt-4 border-t border-slate-200">
        <p className="text-sm text-slate-500 italic">
          * Any columns not mapped above will be automatically stored as <strong>Metadata</strong> and verified by the AI.
        </p>
        {/* Save is handled by parent Upload action usually, or explicit save */}
      </div>
    </div>
  );
};

export default MappingTab;
