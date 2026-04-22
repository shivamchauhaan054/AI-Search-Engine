import React, { useState, useEffect } from 'react';
import { Search, Filter, ShoppingBag, DollarSign, Package, Tag, ArrowLeft, Grid, List } from 'lucide-react';

const ProductGallery = ({ products, onBack }) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [viewMode, setViewMode] = useState('grid'); // 'grid' or 'list'
  const [filteredProducts, setFilteredProducts] = useState(products || []);

  // Get unique categories
  const categories = ['All', ...new Set(products?.map(p => p.category).filter(Boolean))];

  useEffect(() => {
    if (!products) return;

    let filtered = [...products];

    // Filter by search term
    if (searchTerm) {
      filtered = filtered.filter(product =>
        product.title?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        product.description?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        product.brand?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Filter by category
    if (selectedCategory !== 'All') {
      filtered = filtered.filter(product => product.category === selectedCategory);
    }

    setFilteredProducts(filtered);
  }, [searchTerm, selectedCategory, products]);

  // Generate placeholder image based on product name
  const getPlaceholderImage = (title) => {
    const colors = ['#8b5cf6', '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#ec4899'];
    const colorIndex = title ? title.length % colors.length : 0;
    return `https://ui-avatars.com/api/?name=${encodeURIComponent(title || 'Product')}&background=${colors[colorIndex].slice(1)}&color=fff&size=400&bold=true`;
  };

  if (!products || products.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-96">
        <Package className="w-20 h-20 text-slate-300 mb-4" />
        <h2 className="text-2xl font-bold text-slate-800 mb-2">No Products Found</h2>
        <p className="text-slate-600 mb-6">Upload a CSV file to display products here</p>
        {onBack && (
          <button
            onClick={onBack}
            className="px-6 py-2 bg-indigo-600 text-white rounded-lg font-semibold hover:bg-indigo-700 transition-colors"
          >
            Go Back
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-slate-50">
      {/* Header */}
      <div className="flex-none bg-white border-b border-slate-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-4">
            {onBack && (
              <button
                onClick={onBack}
                className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
              >
                <ArrowLeft className="w-5 h-5 text-slate-600" />
              </button>
            )}
            <div>
              <h1 className="text-3xl font-bold text-slate-900">Product Gallery</h1>
              <p className="text-slate-600 mt-1">
                {filteredProducts.length} {filteredProducts.length === 1 ? 'product' : 'products'} available
              </p>
            </div>
          </div>
          
          <div className="flex items-center gap-2 bg-slate-100 p-1 rounded-lg">
            <button
              onClick={() => setViewMode('grid')}
              className={`p-2 rounded-md transition-all ${
                viewMode === 'grid' 
                  ? 'bg-white text-indigo-600 shadow-sm' 
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Grid className="w-5 h-5" />
            </button>
            <button
              onClick={() => setViewMode('list')}
              className={`p-2 rounded-md transition-all ${
                viewMode === 'list' 
                  ? 'bg-white text-indigo-600 shadow-sm' 
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <List className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Search and Filters */}
        <div className="flex gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search products..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            />
          </div>
          <div className="relative">
            <Filter className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="pl-10 pr-8 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent appearance-none bg-white cursor-pointer min-w-[200px]"
            >
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Products Grid/List */}
      <div className="flex-1 overflow-auto p-6">
        {filteredProducts.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full">
            <Package className="w-16 h-16 text-slate-300 mb-4" />
            <h3 className="text-xl font-semibold text-slate-800 mb-2">No products found</h3>
            <p className="text-slate-600">Try adjusting your search or filters</p>
          </div>
        ) : viewMode === 'grid' ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {filteredProducts.map((product, index) => (
              <ProductCard key={index} product={product} getPlaceholderImage={getPlaceholderImage} />
            ))}
          </div>
        ) : (
          <div className="space-y-4">
            {filteredProducts.map((product, index) => (
              <ProductListItem key={index} product={product} getPlaceholderImage={getPlaceholderImage} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// Product Card Component (Grid View)
const ProductCard = ({ product, getPlaceholderImage }) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden hover:shadow-xl transition-all duration-300 hover:-translate-y-1 group">
      <div className="relative aspect-square bg-slate-100 overflow-hidden">
        <img
          src={product.image || getPlaceholderImage(product.title)}
          alt={product.title}
          className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-300"
        />
        {product.inventory && parseInt(product.inventory) < 10 && (
          <div className="absolute top-3 right-3 px-2 py-1 bg-red-500 text-white text-xs font-bold rounded-full">
            Low Stock
          </div>
        )}
        {product.category && (
          <div className="absolute top-3 left-3 px-3 py-1 bg-white/90 backdrop-blur-sm text-slate-700 text-xs font-semibold rounded-full">
            {product.category}
          </div>
        )}
      </div>
      
      <div className="p-5">
        <h3 className="font-bold text-lg text-slate-900 mb-2 line-clamp-2 min-h-[3.5rem]">
          {product.title || 'Untitled Product'}
        </h3>
        
        {product.description && (
          <p className="text-sm text-slate-600 mb-4 line-clamp-2 min-h-[2.5rem]">
            {product.description}
          </p>
        )}
        
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-1 text-indigo-600">
            <DollarSign className="w-5 h-5" />
            <span className="text-2xl font-bold">
              {product.price ? parseFloat(product.price).toFixed(2) : '0.00'}
            </span>
          </div>
          
          {product.inventory && (
            <div className="flex items-center gap-1 text-slate-500 text-sm">
              <Package className="w-4 h-4" />
              <span>{product.inventory} in stock</span>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between pt-4 border-t border-slate-100">
          {product.brand && (
            <span className="text-xs text-slate-500 font-medium">{product.brand}</span>
          )}
          {product.sku && (
            <span className="text-xs text-slate-400 font-mono">SKU: {product.sku}</span>
          )}
        </div>

        <button className="w-full mt-4 px-4 py-2.5 bg-indigo-600 text-white rounded-lg font-semibold hover:bg-indigo-700 transition-colors flex items-center justify-center gap-2 shadow-md hover:shadow-lg">
          <ShoppingBag className="w-4 h-4" />
          View Details
        </button>
      </div>
    </div>
  );
};

// Product List Item Component (List View)
const ProductListItem = ({ product, getPlaceholderImage }) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6 hover:shadow-lg transition-all duration-300 flex gap-6">
      <div className="w-32 h-32 bg-slate-100 rounded-lg overflow-hidden flex-shrink-0">
        <img
          src={product.image || getPlaceholderImage(product.title)}
          alt={product.title}
          className="w-full h-full object-cover"
        />
      </div>
      
      <div className="flex-1 flex flex-col">
        <div className="flex items-start justify-between mb-2">
          <div>
            <h3 className="font-bold text-xl text-slate-900 mb-1">
              {product.title || 'Untitled Product'}
            </h3>
            {product.category && (
              <span className="inline-flex items-center gap-1 px-2 py-1 bg-indigo-50 text-indigo-600 text-xs font-semibold rounded">
                <Tag className="w-3 h-3" />
                {product.category}
              </span>
            )}
          </div>
          
          <div className="flex items-center gap-1 text-indigo-600">
            <DollarSign className="w-6 h-6" />
            <span className="text-3xl font-bold">
              {product.price ? parseFloat(product.price).toFixed(2) : '0.00'}
            </span>
          </div>
        </div>
        
        {product.description && (
          <p className="text-slate-600 mb-4 flex-1">
            {product.description}
          </p>
        )}
        
        <div className="flex items-center gap-6 text-sm text-slate-600">
          {product.brand && (
            <div className="flex items-center gap-2">
              <span className="font-medium">Brand:</span>
              <span>{product.brand}</span>
            </div>
          )}
          {product.sku && (
            <div className="flex items-center gap-2">
              <span className="font-medium">SKU:</span>
              <span className="font-mono">{product.sku}</span>
            </div>
          )}
          {product.inventory && (
            <div className="flex items-center gap-2">
              <Package className="w-4 h-4" />
              <span>{product.inventory} in stock</span>
            </div>
          )}
        </div>
      </div>
      
      <div className="flex items-center">
        <button className="px-6 py-3 bg-indigo-600 text-white rounded-lg font-semibold hover:bg-indigo-700 transition-colors flex items-center gap-2 shadow-md hover:shadow-lg whitespace-nowrap">
          <ShoppingBag className="w-4 h-4" />
          View Details
        </button>
      </div>
    </div>
  );
};

export default ProductGallery;


