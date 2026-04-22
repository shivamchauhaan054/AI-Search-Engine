import React, { useState, useEffect } from 'react';
import { ArrowLeft, Search, Grid, List as ListIcon, Loader2 } from 'lucide-react';
import { apiService } from '../../services/api.service';

const UploadedDataGallery = ({ data, onBack }) => {
    const [viewMode, setViewMode] = useState('grid');
    const [searchTerm, setSearchTerm] = useState('');
    const [products, setProducts] = useState(data || []);
    const [loading, setLoading] = useState(!data || data.length === 0);

    useEffect(() => {
        // If initial data is provided, use it
        if (data && data.length > 0) {
            setProducts(data);
            setLoading(false);
            return;
        }

        // Otherwise fetch from API
        const fetchProducts = async () => {
            setLoading(true);
            try {
                const result = await apiService.products.list({ limit: 100 });
                if (result && result.products) {
                    setProducts(result.products);
                }
            } catch (err) {
                console.error("Failed to fetch gallery products", err);
            } finally {
                setLoading(false);
            }
        };

        fetchProducts();
    }, [data]);

    if (loading) {
        return (
            <div className="flex flex-col items-center justify-center p-20">
                <Loader2 className="w-10 h-10 animate-spin text-blue-500 mb-4" />
                <p className="text-slate-500">Loading your data...</p>
            </div>
        );
    }

    if (!products || products.length === 0) {
        return (
            <div className="p-8 text-center">
                <p className="text-slate-500">No data available to display.</p>
                <button
                    onClick={onBack}
                    className="mt-4 text-blue-600 hover:text-blue-800 font-medium flex items-center gap-2 mx-auto"
                >
                    <ArrowLeft className="w-4 h-4" /> Back to Upload
                </button>
            </div>
        );
    }

    const columns = products.length > 0 ? Object.keys(products[0]) : [];

    // Try to intelligently identify image columns
    const imageColumn = columns.find(col =>
        col.toLowerCase().includes('image') ||
        col.toLowerCase().includes('photo') ||
        col.toLowerCase().includes('url') ||
        col.toLowerCase().includes('pic')
    );

    // Try to identify a title/name column
    const titleColumn = columns.find(col =>
        col.toLowerCase().includes('name') ||
        col.toLowerCase().includes('title') ||
        col.toLowerCase().includes('product')
    ) || columns[0];

    // Try to identify a price column
    const priceColumn = columns.find(col =>
        col.toLowerCase().includes('price') ||
        col.toLowerCase().includes('cost')
    );

    const filteredData = products.filter(item =>
        Object.values(item).some(val =>
            String(val).toLowerCase().includes(searchTerm.toLowerCase())
        )
    );

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <button
                    onClick={onBack}
                    className="flex items-center gap-2 text-slate-600 hover:text-slate-900 font-medium transition-colors"
                >
                    <ArrowLeft className="w-5 h-5" />
                    Back to Data Sources
                </button>

                <div className="flex items-center gap-4">
                    <div className="relative">
                        <Search className="w-5 h-5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                        <input
                            type="text"
                            placeholder="Search records..."
                            value={searchTerm}
                            onChange={(e) => setSearchTerm(e.target.value)}
                            className="pl-10 pr-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none w-64"
                        />
                    </div>
                    <div className="flex bg-slate-100 p-1 rounded-lg">
                        <button
                            onClick={() => setViewMode('grid')}
                            className={`p-2 rounded-md transition-all ${viewMode === 'grid' ? 'bg-white shadow-sm text-blue-600' : 'text-slate-500 hover:text-slate-700'}`}
                        >
                            <Grid className="w-5 h-5" />
                        </button>
                        <button
                            onClick={() => setViewMode('list')}
                            className={`p-2 rounded-md transition-all ${viewMode === 'list' ? 'bg-white shadow-sm text-blue-600' : 'text-slate-500 hover:text-slate-700'}`}
                        >
                            <ListIcon className="w-5 h-5" />
                        </button>
                    </div>
                </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-6 min-h-[500px]">
                <div className="mb-4">
                    <h2 className="text-2xl font-bold text-slate-900">Uploaded Data Preview</h2>
                    <p className="text-slate-600">{filteredData.length} records found</p>
                </div>

                {viewMode === 'grid' ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
                        {filteredData.map((item, idx) => (
                            <div key={idx} className="group border border-slate-200 rounded-xl overflow-hidden hover:shadow-lg transition-all duration-300 bg-white">
                                <div className="aspect-[4/3] bg-slate-100 relative overflow-hidden">
                                    {imageColumn && item[imageColumn] ? (
                                        <img
                                            src={item[imageColumn]}
                                            alt={item[titleColumn]}
                                            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                                            onError={(e) => {
                                                e.target.onerror = null;
                                                e.target.src = 'https://via.placeholder.com/300?text=No+Image';
                                            }}
                                        />
                                    ) : (
                                        <div className="w-full h-full flex items-center justify-center text-slate-400">
                                            <Grid className="w-12 h-12 opacity-20" />
                                        </div>
                                    )}
                                    {priceColumn && (
                                        <div className="absolute top-3 right-3 bg-white/90 backdrop-blur-sm px-2 py-1 rounded-lg text-sm font-bold shadow-sm text-slate-900">
                                            {item[priceColumn]}
                                        </div>
                                    )}
                                </div>
                                <div className="p-4">
                                    <h3 className="font-bold text-slate-900 mb-1 line-clamp-1" title={item[titleColumn]}>
                                        {item[titleColumn] || 'Untitled Record'}
                                    </h3>
                                    <div className="space-y-1 mt-3">
                                        {columns.slice(0, 4).map(col => (
                                            col !== imageColumn && col !== titleColumn && (
                                                <div key={col} className="flex justify-between text-xs">
                                                    <span className="text-slate-500 capitalize">{col.replace(/_/g, ' ')}:</span>
                                                    <span className="text-slate-700 font-medium truncate max-w-[50%]">{item[col]}</span>
                                                </div>
                                            )
                                        ))}
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full">
                            <thead className="bg-slate-50">
                                <tr>
                                    {columns.map((col, i) => (
                                        <th key={i} className="px-4 py-3 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider whitespace-nowrap">
                                            {col}
                                        </th>
                                    ))}
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                                {filteredData.map((row, i) => (
                                    <tr key={i} className="hover:bg-slate-50 transition-colors">
                                        {columns.map((col, j) => (
                                            <td key={j} className="px-4 py-3 text-sm text-slate-900 whitespace-nowrap max-w-xs truncate">
                                                {col === imageColumn ? (
                                                    <div className="w-10 h-10 rounded-md overflow-hidden bg-slate-100">
                                                        <img src={row[col]} alt="" className="w-full h-full object-cover" />
                                                    </div>
                                                ) : (
                                                    row[col]
                                                )}
                                            </td>
                                        ))}
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
};

export default UploadedDataGallery;
