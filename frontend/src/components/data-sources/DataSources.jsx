import React, { useState } from 'react';
import { Plus } from 'lucide-react';
import OverviewTab from './tabs/OverviewTab';
import UploadTab from './tabs/UploadTab';
import IntegrationsTab from './tabs/IntegrationsTab';
import UploadedDataGallery from './UploadedDataGallery';
import { useDarkMode } from '../../context/DarkModeContext';

import { useGlobalState } from '../../context/GlobalStateContext';

const DataSources = ({ setCurrentPage }) => {
  const { darkMode } = useDarkMode();
  /* Upload State (Consumed from Global Context for persistence) */
  const { uploadState, updateUploadState } = useGlobalState();

  const [activeTab, setActiveTab] = useState('overview');
  const [viewMode, setViewMode] = useState('tabs'); // 'tabs' or 'gallery'
  const [galleryData, setGalleryData] = useState([]);

  const handleViewGallery = (data) => {
    setGalleryData(data);
    setViewMode('gallery');
  };

  const handleBackToTabs = () => {
    setViewMode('tabs');
  };



  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'upload', label: 'Upload' },
    { id: 'integrations', label: 'Integrations' }
  ];

  return (
    <div className={`p-8 min-h-screen transition-colors duration-500 ${darkMode ? 'bg-[#0B1020]' : ''}`}>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className={`text-3xl font-bold mb-2 ${darkMode ? 'text-white' : 'text-slate-900'}`}>Data Sources</h1>
          <p className={`${darkMode ? 'text-slate-300' : 'text-slate-600'}`}>
            {viewMode === 'gallery' ? 'Visualize your uploaded data' : 'Manage your product catalog connections'}
          </p>
        </div>
        {viewMode === 'tabs' && (
          <div className="flex gap-3">
            <button
              onClick={() => setViewMode('gallery')}
              className="px-6 py-3 bg-white text-slate-600 border border-slate-200 rounded-lg font-semibold hover:bg-slate-50 hover:text-blue-600 flex items-center gap-2 shadow-sm transition-all duration-200"
            >
              View Gallery
            </button>
            <button className="px-6 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 flex items-center gap-2 shadow-md hover:shadow-lg transition-all duration-200">
              <Plus className="w-5 h-5" />
              Add New Source
            </button>
          </div>
        )}
      </div>

      {viewMode === 'gallery' ? (
        <UploadedDataGallery data={galleryData} onBack={handleBackToTabs} />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm">
          <div className="border-b border-slate-200">
            <div className="flex gap-1 p-2">
              {tabs.map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`px-4 py-2 rounded-lg font-medium transition-all duration-200 ${activeTab === tab.id
                    ? 'bg-blue-50 text-blue-600 shadow-sm'
                    : 'text-slate-600 hover:bg-slate-50'
                    }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div className="p-6">
            {activeTab === 'overview' && <OverviewTab uploadState={uploadState} />}
            {activeTab === 'upload' && (
              <UploadTab
                onViewGallery={handleViewGallery}
                setCurrentPage={setCurrentPage}
                uploadState={uploadState}
                updateUploadState={updateUploadState}
              />
            )}
            {activeTab === 'integrations' && <IntegrationsTab />}
          </div>
        </div>
      )}
    </div>
  );
};

export default DataSources;
