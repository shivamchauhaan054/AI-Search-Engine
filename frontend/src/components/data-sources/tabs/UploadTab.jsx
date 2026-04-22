import React, { useRef } from 'react';
import { Upload, CheckCircle, AlertCircle, X, Loader2, Eye, Sparkles } from 'lucide-react';
import Papa from 'papaparse';
import MappingTab from './MappingTab';
import { apiService } from '../../../services/api.service';

const UploadTab = ({ onViewGallery, setCurrentPage, uploadState, updateUploadState }) => {
  const { file, parsedData, columns, error, uploadStatus, mapping, dragActive } = uploadState;
  const inputRef = useRef(null);

  const setDragActive = (val) => updateUploadState({ dragActive: val });
  const setFile = (val) => updateUploadState({ file: val });
  const setParsedData = (val) => updateUploadState({ parsedData: val });
  const setColumns = (val) => updateUploadState({ columns: val });
  const setError = (val) => updateUploadState({ error: val });
  const setUploadStatus = (val) => updateUploadState({ uploadStatus: val });
  const setMapping = (val) => updateUploadState({ mapping: val });

  // Persistence: Hydrate state from localStorage if products exist in DB
  React.useEffect(() => {
    const hydrateState = async () => {
      // Only hydrate if we are in a "clean" state (no file yet)
      if (file) return;

      try {
        // 1. Check if we actually have products
        const stats = await apiService.products.getStats();
        if (stats.total_products > 0) {
          // 2. Check for stored filename
          const storedFile = localStorage.getItem('last_uploaded_file');
          if (storedFile) {
            const data = JSON.parse(storedFile);
            // Restore UI state
            updateUploadState({
              file: data.file,
              parsedData: data.parsedData || null,
              columns: data.columns || [],
              mapping: data.mapping || {},
              uploadStatus: 'success'
            });
          }
        }
      } catch (err) {
        console.warn("Hydration failed", err);
      }
    };
    hydrateState();
  }, []);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const processFile = (file) => {
    // Validate file type
    const validTypes = ['text/csv', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/vnd.ms-excel'];
    // Allow standard CSV/Excel mime types, plus common extensions logic if mime is generic
    if (!validTypes.includes(file.type) && !file.name.endsWith('.csv') && !file.name.endsWith('.xlsx')) {
      setError('Please upload a valid CSV or Excel file.');
      return;
    }

    updateUploadState({
      file: file,
      error: null,
      parsedData: null,
      columns: [],
      uploadStatus: null, // Reset status on new file
      mapping: {}
    });

    // Parse CSV for preview
    if (file.type === 'text/csv' || file.name.endsWith('.csv')) {
      Papa.parse(file, {
        header: true,
        preview: 5, // Access first 5 rows for preview
        complete: (results) => {
          if (results.data && results.data.length > 0) {
            const cols = Object.keys(results.data[0]);

            // Auto-Map Columns
            const lowerCols = cols.map(c => c.toLowerCase());
            const newMapping = {};

            const findMatch = (keywords) => {
              for (const kw of keywords) {
                const idx = lowerCols.findIndex(c => c.includes(kw) || c === kw);
                if (idx !== -1) return cols[idx];
              }
              return null;
            };

            // Schema keys to keywords map
            const autoRules = {
              title: ['title', 'name', 'product_name', 'item_name'],
              asin: ['asin', 'amazon_id'],
              upc: ['upc', 'ean', 'barcode', 'gtin'],
              currency: ['currency', 'curr'],
              price: ['price', 'cost', 'final_price', 'selling_price', 'amount'],
              category: ['category', 'cat', 'department', 'type'],
              description: ['description', 'desc', 'details', 'summary'],
              image_url: ['image', 'img', 'url', 'photo', 'link'],
              quantity: ['quantity', 'qty', 'stock', 'inventory', 'availability'],
              vendor: ['vendor', 'brand', 'manufacturer', 'seller'],
              sku: ['sku', 'id', 'item_id', 'code']
            };

            Object.keys(autoRules).forEach(key => {
              const match = findMatch(autoRules[key]);
              if (match) newMapping[key] = match;
            });

            updateUploadState({
              parsedData: results.data,
              columns: cols,
              mapping: newMapping
            });
          }
        },
        error: (err) => {
          setError('Failed to parse CSV file: ' + err.message);
        }
      });
    } else {
      setColumns(['(Excel file - columns detected on server)']);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      processFile(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      processFile(e.target.files[0]);
    }
  };

  const onButtonClick = () => {
    inputRef.current.click();
  };

  const handleRemoveFile = () => {
    updateUploadState({
      file: null,
      parsedData: null,
      columns: [],
      error: null,
      uploadStatus: null,
      mapping: {}
    });
    localStorage.removeItem('last_uploaded_file');
    if (inputRef.current) {
      inputRef.current.value = '';
    }
  };

  /* New Effect for Polling */
  React.useEffect(() => {
    let interval;
    if (uploadStatus === 'processing') {
      interval = setInterval(async () => {
        try {
          const status = await apiService.products.getSyncStatus();
          // If status is 'completed' OR 'idle' (meaning it finished), we consider it done
          if (status.status === 'completed' || status.status === 'idle') {
            setUploadStatus('success');
            // Save to localStorage for persistence
            if (file) {
              const storageData = {
                file: { name: file.name, size: file.size },
                parsedData: parsedData,
                columns: columns,
                mapping: mapping
              };
              localStorage.setItem('last_uploaded_file', JSON.stringify(storageData));
            }
            clearInterval(interval);
          }
        } catch (e) {
          console.error("Polling error", e);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [uploadStatus, setUploadStatus]);

  const handleUpload = async () => {
    if (!file) {
      setError('No file selected.');
      return;
    }

    setUploadStatus('uploading');
    try {
      // Pass mapping to upload service
      await apiService.products.upload(file, mapping);

      // Optionally save mapping for future if successful
      try {
        await apiService.products.saveMapping(mapping);
      } catch (e) {
        console.warn("Failed to save mapping preference", e);
      }

      // Switch to processing/polling state instead of immediate success
      setUploadStatus('processing');

    } catch (err) {
      setError(err.message || 'Upload failed');
      setUploadStatus(null);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="space-y-6">
      {/* File Upload Area */}
      <div
        className={`relative border-2 border-dashed rounded-xl p-8 transition-all duration-200 text-center ${dragActive
          ? 'border-blue-500 bg-blue-50'
          : file
            ? 'border-green-500 bg-green-50/30'
            : 'border-slate-300 hover:border-slate-400 hover:bg-slate-50'
          }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          accept=".csv,.xlsx,.xls"
          onChange={handleChange}
        />

        {!file ? (
          <div className="space-y-4">
            <div className="w-16 h-16 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center mx-auto mb-4">
              <Upload className="w-8 h-8" />
            </div>
            <div>
              <p className="text-lg font-semibold text-slate-700">
                Drag & Drop your product file here
              </p>
              <p className="text-slate-500 mt-1">
                Supports CSV and Excel files up to 50MB
              </p>
            </div>
            <button
              onClick={onButtonClick}
              className="px-6 py-2 bg-white border border-slate-300 rounded-lg font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
            >
              Browse Files
            </button>
          </div>
        ) : (
          <div className="flex items-center justify-between max-w-2xl mx-auto bg-white p-4 rounded-xl shadow-sm border border-green-100">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 bg-green-100 text-green-600 rounded-lg flex items-center justify-center">
                <CheckCircle className="w-6 h-6" />
              </div>
              <div className="text-left">
                <p className="font-semibold text-slate-900 truncate max-w-[200px] sm:max-w-md">
                  {file.name}
                </p>
                <p className="text-sm text-slate-500">
                  {formatFileSize(file.size)}
                </p>
              </div>
            </div>
            <button
              onClick={handleRemoveFile}
              className="p-2 hover:bg-slate-100 rounded-lg text-slate-400 hover:text-red-500 transition-colors"
              title="Remove file"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        )}
      </div>

      {/* Error Message */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg flex items-center gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <p>{error}</p>
        </div>
      )}

      {/* Status Indicators */}
      {uploadStatus && (
        <div className={`p-4 rounded-xl border flex items-center justify-between gap-4 ${uploadStatus === 'success' ? 'bg-green-50 text-green-700 border-green-100' :
          uploadStatus === 'processing' ? 'bg-purple-50 text-purple-700 border-purple-100' :
            'bg-blue-50 text-blue-700 border-blue-100'
          }`}>
          <div className="flex items-center gap-3">
            {uploadStatus === 'uploading' && <Loader2 className="w-6 h-6 animate-spin" />}
            {uploadStatus === 'processing' && <Loader2 className="w-6 h-6 animate-spin" />}
            {uploadStatus === 'success' && <CheckCircle className="w-6 h-6" />}

            <div>
              <h4 className="font-bold text-md">
                {uploadStatus === 'uploading' && 'Uploading File...'}
                {uploadStatus === 'processing' && 'Processing & Generating AI Tags...'}
                {uploadStatus === 'success' && 'Upload Complete!'}
              </h4>
              {uploadStatus === 'success' && <p className="text-sm">Your file is uploaded and visible below.</p>}
            </div>
          </div>

          {uploadStatus === 'success' && (
            <div className="flex gap-2">
              <button onClick={onViewGallery} className="px-4 py-2 bg-green-600 text-white border border-green-600 rounded-lg text-sm font-semibold hover:bg-green-700 shadow-sm">
                View Gallery
              </button>
              <button onClick={handleRemoveFile} className="px-4 py-2 bg-white border border-green-200 text-green-700 rounded-lg text-sm font-semibold hover:bg-green-100">
                Upload New File
              </button>
            </div>
          )}
        </div>
      )}

      {/* Preview and Mapping - ALWAYS VISIBLE if parsedData exists */}
      {parsedData && parsedData.length > 0 && (
        <div className={`bg-white rounded-xl border border-slate-200 p-6 shadow-sm transition-opacity ${uploadStatus === 'uploading' || uploadStatus === 'processing' ? 'opacity-50 pointer-events-none' : ''}`}>
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <Eye className="w-5 h-5 text-blue-600" />
              Data Preview & Mapping
            </h3>
            <div className="flex gap-3">
              <button
                onClick={onViewGallery}
                className="px-4 py-2 text-slate-600 hover:text-blue-600 font-medium transition-colors"
              >
                View Gallery
              </button>

              {!uploadStatus || uploadStatus === 'error' ? (
                <button
                  onClick={handleUpload}
                  className="px-6 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 shadow-md hover:shadow-lg transition-all"
                >
                  Confirm & Upload
                </button>
              ) : (
                <button disabled className="px-6 py-2 bg-slate-100 text-slate-400 border border-slate-200 rounded-lg font-semibold cursor-not-allowed">
                  {uploadStatus === 'success' ? 'Uploaded' : 'Processing...'}
                </button>
              )}
            </div>
          </div>

          <div className="overflow-x-auto mb-8 border rounded-lg">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-slate-500 uppercase bg-slate-50 border-b">
                <tr>
                  {columns.slice(0, 6).map((col) => (
                    <th key={col} className="px-6 py-3 font-semibold whitespace-nowrap">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {parsedData.map((row, index) => (
                  <tr key={index} className="bg-white border-b hover:bg-slate-50">
                    {columns.slice(0, 6).map((col) => (
                      <td key={`${index}-${col}`} className="px-6 py-4 truncate max-w-[200px]">
                        {row[col]}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-8 border-t border-slate-100 pt-6">
            <MappingTab
              columns={columns}
              mapping={mapping}
              onMappingChange={setMapping}
            />
          </div>
        </div>
      )}

      {/* Cleanup / Reset Option */}
      <div className="border-t pt-6 mt-8">
        <h4 className="text-sm font-semibold text-slate-900 mb-2">Danger Zone</h4>
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-center justify-between">
          <div>
            <h5 className="font-semibold text-red-900">Reset All Data</h5>
            <p className="text-sm text-red-700">Delete all uploaded products and vector embeddings. This cannot be undone.</p>
          </div>
          <button
            onClick={async () => {
              if (confirm("Are you sure you want to delete ALL data? This action is irreversible.")) {
                try {
                  const res = await apiService.products.reset();
                  alert("Data reset successfully: " + res.message);
                  handleRemoveFile();
                } catch (e) {
                  alert("Failed to reset data: " + e.message);
                }
              }
            }}
            className="px-4 py-2 bg-white border border-red-300 text-red-700 font-semibold rounded-lg hover:bg-red-50 transition-colors shadow-sm"
          >
            Reset Data
          </button>
        </div>
      </div>
    </div>
  );
};

export default UploadTab;