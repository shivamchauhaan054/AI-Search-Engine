import React, { useState, useEffect } from 'react';
import { Search, Download, Sparkles, ArrowLeft, Moon, Sun } from 'lucide-react';
import Papa from 'papaparse';

const EcommercePage = ({ onBack }) => {
  const [products, setProducts] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [language, setLanguage] = useState('ja'); // 'ja' for Japanese, 'en' for English
  const [darkMode, setDarkMode] = useState(false);

  // Translations object
  const translations = {
    ja: {
      title: 'AI検索エンジン',
      subtitle: 'スマート製品発見 ✨',
      exportBtn: 'ページをエクスポート',
      aiPowered: '✨ AI搭載ディスカバリー',
      findProduct: 'あなたにぴったりの製品を見つけよう',
      searchDesc: 'AIを活用した検索で、あなたにぴったりの素晴らしい製品を発見',
      searchPlaceholder: 'お探しのものを説明してください...（例：「女性用の赤いランニングシューズ」）',
      aiSearch: 'AI検索',
      allProducts: 'すべての製品',
      curatedFor: 'あなただけのために厳選',
      productsFound: '件の製品が見つかりました',
      price: '価格',
      stock: '在庫',
      brand: 'ブランド',
      viewDetails: '詳細を見る',
      units: '個',
      aiMatch: 'AIマッチ',
      noProducts: '製品が見つかりません',
      adjustFilters: '検索条件を調整してください',
      categories: {
        All: 'すべて',
        Electronics: '電子機器',
        Footwear: '履物',
        Cameras: 'カメラ',
        Wearables: 'ウェアラブル',
        Accessories: 'アクセサリー',
        Beauty: '美容',
        Gaming: 'ゲーミング',
        Furniture: '家具'
      }
    },
    en: {
      title: 'AI Search Engine',
      subtitle: 'Smart product discovery ✨',
      exportBtn: 'Export Page',
      aiPowered: '✨ AI-Powered Discovery',
      findProduct: 'Find Your Perfect Product',
      searchDesc: 'Use AI-powered search to discover amazing products tailored just for you',
      searchPlaceholder: "Describe what you're looking for... (e.g., 'red running shoes for women')",
      aiSearch: 'AI Search',
      allProducts: 'All Products',
      curatedFor: 'Curated just for you',
      productsFound: 'products found',
      price: 'Price',
      stock: 'Stock',
      brand: 'Brand',
      viewDetails: 'View Details',
      noProducts: 'No products found',
      adjustFilters: 'Try adjusting your search or filters',
      units: 'units',
      aiMatch: 'AI Match',
      categories: {
        All: 'All',
        Electronics: 'Electronics',
        Footwear: 'Footwear',
        Cameras: 'Cameras',
        Wearables: 'Wearables',
        Accessories: 'Accessories',
        Beauty: 'Beauty',
        Gaming: 'Gaming',
        Furniture: 'Furniture'
      }
    }
  };

  const t = translations[language];
  const categories = ['All', 'Electronics', 'Footwear', 'Cameras', 'Wearables', 'Accessories', 'Beauty', 'Gaming'];

  const toggleLanguage = () => {
    setLanguage(language === 'ja' ? 'en' : 'ja');
  };

  const toggleDarkMode = () => {
    setDarkMode(!darkMode);
  };

  // Product translations
  const productTranslations = {
    'Wireless Headphones': {
      ja: { title: 'ワイヤレスヘッドフォン', description: 'ノイズキャンセリング機能付き高品質ワイヤレスヘッドフォン' },
      en: { title: 'Wireless Headphones', description: 'High-quality wireless headphones with noise cancellation' }
    },
    'Gaming Mouse': {
      ja: { title: 'ゲーミングマウス', description: 'RGBライティング搭載の精密ゲーミングマウス' },
      en: { title: 'Gaming Mouse', description: 'Precision gaming mouse with RGB lighting' }
    },
    'Mechanical Keyboard': {
      ja: { title: 'メカニカルキーボード', description: 'チェリースイッチ搭載のRGBメカニカルキーボード' },
      en: { title: 'Mechanical Keyboard', description: 'RGB mechanical keyboard with cherry switches' }
    },
    '4K Monitor': {
      ja: { title: '4Kモニター', description: 'HDR対応27インチ4K UHDモニター' },
      en: { title: '4K Monitor', description: '27-inch 4K UHD monitor with HDR' }
    },
    'Laptop Stand': {
      ja: { title: 'ラップトップスタンド', description: '調整可能なアルミニウム製ラップトップスタンド' },
      en: { title: 'Laptop Stand', description: 'Adjustable aluminum laptop stand' }
    },
    'USB-C Hub': {
      ja: { title: 'USB-Cハブ', description: 'HDMI・SDカードリーダー搭載7-in-1 USB-Cハブ' },
      en: { title: 'USB-C Hub', description: '7-in-1 USB-C hub with HDMI and SD card reader' }
    },
    'Webcam HD': {
      ja: { title: 'HDウェブカメラ', description: 'マイク内蔵1080p HDウェブカメラ' },
      en: { title: 'Webcam HD', description: '1080p HD webcam with microphone' }
    },
    'Desk Lamp LED': {
      ja: { title: 'LEDデスクランプ', description: 'タッチコントロール付き調整可能LEDデスクランプ' },
      en: { title: 'Desk Lamp LED', description: 'Adjustable LED desk lamp with touch control' }
    },
    'Monitor Arm': {
      ja: { title: 'モニターアーム', description: 'ガススプリング式デュアルモニターアーム' },
      en: { title: 'Monitor Arm', description: 'Dual monitor arm with gas spring' }
    },
    'Cable Management': {
      ja: { title: 'ケーブル整理', description: 'ケーブルオーガナイザー・クリップセット' },
      en: { title: 'Cable Management', description: 'Cable organizer and clips set' }
    }
  };

  // Brand translations
  const brandTranslations = {
    'SoundMax': { ja: 'サウンドマックス', en: 'SoundMax' },
    'TechGear': { ja: 'テックギア', en: 'TechGear' },
    'KeyTech': { ja: 'キーテック', en: 'KeyTech' },
    'ScreenPro': { ja: 'スクリーンプロ', en: 'ScreenPro' },
    'DeskSet': { ja: 'デスクセット', en: 'DeskSet' },
    'ConnectPro': { ja: 'コネクトプロ', en: 'ConnectPro' },
    'CamTech': { ja: 'カムテック', en: 'CamTech' },
    'LightHome': { ja: 'ライトホーム', en: 'LightHome' },
    'ErgoMount': { ja: 'エルゴマウント', en: 'ErgoMount' },
    'OrganizePro': { ja: 'オーガナイズプロ', en: 'OrganizePro' }
  };

  // Get translated product
  const getTranslatedProduct = (product) => {
    const translation = productTranslations[product.title];
    const brandTranslation = brandTranslations[product.brand];
    
    if (translation && translation[language]) {
      return {
        ...product,
        title: translation[language].title,
        description: translation[language].description,
        brand: brandTranslation ? brandTranslation[language] : product.brand
      };
    }
    return product;
  };

  // Load CSV data on mount
  useEffect(() => {
    loadProducts();
  }, []);

  const loadProducts = async () => {
    try {
      const response = await fetch('/sample-products.csv');
      const csvText = await response.text();
      
      Papa.parse(csvText, {
        header: true,
        skipEmptyLines: true,
        complete: (results) => {
          setProducts(results.data);
        }
      });
    } catch (error) {
      console.error('Error loading products:', error);
    }
  };

  const filteredProducts = products
    .map(product => getTranslatedProduct(product))
    .filter(product => {
      const matchesCategory = selectedCategory === 'All' || product.category === selectedCategory;
      const matchesSearch = !searchQuery || 
        product.title?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        product.description?.toLowerCase().includes(searchQuery.toLowerCase());
      return matchesCategory && matchesSearch;
    });

  // Generate real product images based on product category/title
  const getProductImage = (product) => {
    // Map product categories/titles to relevant Unsplash search terms
    const imageMapping = {
      'Wireless Headphones': 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500&h=500&fit=crop',
      'Gaming Mouse': 'https://images.unsplash.com/photo-1527814050087-3793815479db?w=500&h=500&fit=crop',
      'Mechanical Keyboard': 'https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=500&h=500&fit=crop',
      '4K Monitor': 'https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?w=500&h=500&fit=crop',
      'Laptop Stand': 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=500&h=500&fit=crop',
      'USB-C Hub': 'https://images.unsplash.com/photo-1625948515291-69613efd103f?w=500&h=500&fit=crop',
      'Webcam HD': 'https://images.unsplash.com/photo-1614624532983-4ce03382d63d?w=500&h=500&fit=crop',
      'Desk Lamp LED': 'https://images.unsplash.com/photo-1507473885765-e6ed057f782c?w=500&h=500&fit=crop',
      'Monitor Arm': 'https://images.unsplash.com/photo-1593640495253-23196b27a87f?w=500&h=500&fit=crop',
      'Cable Management': 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=500&h=500&fit=crop'
    };

    // Return mapped image or category-based Unsplash image
    if (imageMapping[product.title]) {
      return imageMapping[product.title];
    }

    // Fallback: Use category-based images
    const categoryImages = {
      'Electronics': 'https://images.unsplash.com/photo-1498049794561-7780e7231661?w=500&h=500&fit=crop',
      'Accessories': 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=500&h=500&fit=crop',
      'Furniture': 'https://images.unsplash.com/photo-1538688525198-9b88f6f53126?w=500&h=500&fit=crop'
    };

    return categoryImages[product.category] || 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500&h=500&fit=crop';
  };

  return (
    <div className={`min-h-screen relative overflow-hidden transition-colors duration-500 ${
      darkMode 
        ? 'bg-gradient-to-br from-slate-950 via-purple-950 to-slate-900' 
        : 'bg-gradient-to-br from-indigo-50 via-purple-50 to-pink-50'
    }`}>
      {/* Decorative Background Elements */}
      <div className="absolute top-0 left-0 w-full h-full overflow-hidden pointer-events-none">
        {darkMode ? (
          <>
            <div className="absolute top-[-10%] right-[-5%] w-96 h-96 bg-purple-600 rounded-full mix-blend-screen filter blur-3xl opacity-20 animate-blob"></div>
            <div className="absolute top-[20%] left-[-5%] w-96 h-96 bg-cyan-500 rounded-full mix-blend-screen filter blur-3xl opacity-20 animate-blob animation-delay-2000"></div>
            <div className="absolute bottom-[-10%] left-[30%] w-96 h-96 bg-pink-500 rounded-full mix-blend-screen filter blur-3xl opacity-20 animate-blob animation-delay-4000"></div>
          </>
        ) : (
          <>
            <div className="absolute top-[-10%] right-[-5%] w-96 h-96 bg-purple-300 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob"></div>
            <div className="absolute top-[20%] left-[-5%] w-96 h-96 bg-indigo-300 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob animation-delay-2000"></div>
            <div className="absolute bottom-[-10%] left-[30%] w-96 h-96 bg-pink-300 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob animation-delay-4000"></div>
          </>
        )}
      </div>

      {/* Header */}
      <header className={`backdrop-blur-xl border-b sticky top-0 z-50 shadow-lg transition-colors duration-500 ${
        darkMode
          ? 'bg-slate-900/90 border-slate-700/50 shadow-purple-500/10'
          : 'bg-white/80 border-white/20 shadow-purple-500/5'
      }`}>
        <div className="max-w-7xl mx-auto px-6 py-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              {onBack && (
                <button
                  onClick={onBack}
                  className={`p-3 rounded-xl transition-all duration-300 group ${
                    darkMode
                      ? 'hover:bg-gradient-to-br hover:from-purple-900 hover:to-cyan-900'
                      : 'hover:bg-gradient-to-br hover:from-indigo-50 hover:to-purple-50'
                  }`}
                >
                  <ArrowLeft className={`w-5 h-5 transition-colors ${
                    darkMode ? 'text-slate-300 group-hover:text-cyan-400' : 'text-slate-600 group-hover:text-indigo-600'
                  }`} />
                </button>
              )}
              <div className="flex items-center gap-4">
                <div className="relative">
                  <div className="w-14 h-14 bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 rounded-2xl flex items-center justify-center shadow-xl shadow-purple-500/30 relative overflow-hidden group cursor-pointer">
                    <Sparkles className="w-7 h-7 text-white relative z-10 group-hover:scale-110 transition-transform duration-300" />
                    <div className="absolute inset-0 bg-gradient-to-br from-indigo-600 to-purple-600 opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
                  </div>
                  <div className="absolute -bottom-1 -right-1 w-6 h-6 bg-green-500 rounded-full border-2 border-white animate-pulse"></div>
                </div>
                <div>
                  <h1 className={`text-2xl font-bold bg-clip-text text-transparent transition-all ${
                    darkMode
                      ? 'bg-gradient-to-r from-cyan-400 via-purple-400 to-pink-400'
                      : 'bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600'
                  }`}>
                    {t.title}
                  </h1>
                  <p className={`text-sm font-medium ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>{t.subtitle}</p>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-4">
              {/* Dark Mode Toggle Button */}
              <button 
                onClick={toggleDarkMode}
                className={`p-3 rounded-xl font-bold transition-all shadow-lg hover:shadow-xl hover:scale-110 transform duration-300 group ${
                  darkMode
                    ? 'bg-gradient-to-br from-slate-800 to-purple-900 border-2 border-purple-500/30 hover:border-purple-400'
                    : 'bg-white/90 backdrop-blur-sm border-2 border-slate-200 hover:border-yellow-300'
                }`}
              >
                {darkMode ? (
                  <Sun className="w-6 h-6 text-yellow-400 group-hover:rotate-180 transition-transform duration-500" />
                ) : (
                  <Moon className="w-6 h-6 text-indigo-600 group-hover:rotate-12 transition-transform duration-300" />
                )}
              </button>

              {/* Language Toggle Button */}
              <button 
                onClick={toggleLanguage}
                className={`px-6 py-3 backdrop-blur-sm border-2 rounded-xl font-bold transition-all shadow-lg hover:shadow-xl flex items-center gap-3 hover:scale-105 transform duration-300 group ${
                  darkMode
                    ? 'bg-slate-800/90 border-slate-700 hover:border-cyan-500 text-slate-300 hover:text-cyan-400'
                    : 'bg-white/90 border-slate-200 hover:border-indigo-300 text-slate-700 hover:text-indigo-600'
                }`}
              >
                <div className={`relative w-12 h-6 rounded-full transition-all duration-300 ${
                  darkMode
                    ? 'bg-gradient-to-r from-slate-700 to-slate-800 group-hover:from-cyan-900 group-hover:to-purple-900'
                    : 'bg-gradient-to-r from-slate-200 to-slate-300 group-hover:from-indigo-200 group-hover:to-purple-200'
                }`}>
                  <div className={`absolute top-0.5 left-0.5 w-5 h-5 rounded-full shadow-md transition-all duration-300 flex items-center justify-center text-white text-xs font-bold ${
                    language === 'en' ? 'translate-x-6' : 'translate-x-0'
                  } ${
                    darkMode
                      ? 'bg-gradient-to-r from-cyan-500 to-purple-500'
                      : 'bg-gradient-to-r from-indigo-500 to-purple-500'
                  }`}>
                    {language === 'ja' ? '🇯🇵' : '🇺🇸'}
                  </div>
                </div>
                <span className="text-sm font-bold">
                  {language === 'ja' ? '日本語' : 'English'}
                </span>
              </button>
              
              <button className={`px-8 py-3 text-white rounded-xl font-bold transition-all shadow-xl flex items-center gap-2 hover:scale-105 transform duration-300 ${
                darkMode
                  ? 'bg-gradient-to-r from-emerald-600 via-teal-600 to-cyan-600 hover:from-emerald-700 hover:via-teal-700 hover:to-cyan-700 shadow-emerald-500/30 hover:shadow-2xl hover:shadow-emerald-500/40'
                  : 'bg-gradient-to-r from-green-500 via-emerald-500 to-teal-500 hover:from-green-600 hover:via-emerald-600 hover:to-teal-600 shadow-green-500/30 hover:shadow-2xl hover:shadow-green-500/40'
              }`}>
                <Download className="w-5 h-5" />
                {t.exportBtn}
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-10 relative z-10">
        {/* Search Section */}
        <div className={`backdrop-blur-xl rounded-3xl shadow-2xl p-10 mb-10 border relative overflow-hidden group transition-all duration-500 ${
          darkMode
            ? 'bg-slate-900/90 border-slate-700/50 shadow-purple-500/20 hover:shadow-cyan-500/30'
            : 'bg-white/90 border-white/50 shadow-purple-500/10 hover:shadow-purple-500/20'
        }`}>
          {/* Decorative gradient overlay */}
          <div className={`absolute top-0 left-0 w-full h-1 ${
            darkMode
              ? 'bg-gradient-to-r from-cyan-500 via-purple-500 to-pink-500'
              : 'bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500'
          }`}></div>
          
          <div className="text-center mb-8 relative">
            <div className="inline-block mb-4">
              <div className={`px-4 py-2 rounded-full ${
                darkMode
                  ? 'bg-gradient-to-r from-cyan-900 to-purple-900'
                  : 'bg-gradient-to-r from-indigo-100 to-purple-100'
              }`}>
                <span className={`text-sm font-bold bg-clip-text text-transparent ${
                  darkMode
                    ? 'bg-gradient-to-r from-cyan-400 to-purple-400'
                    : 'bg-gradient-to-r from-indigo-600 to-purple-600'
                }`}>
                  {t.aiPowered}
                </span>
              </div>
            </div>
            <h2 className={`text-4xl font-extrabold bg-clip-text text-transparent mb-3 ${
              darkMode
                ? 'bg-gradient-to-r from-slate-100 via-purple-200 to-cyan-200'
                : 'bg-gradient-to-r from-slate-900 via-purple-900 to-indigo-900'
            }`}>
              {t.findProduct}
            </h2>
            <p className={`text-lg max-w-2xl mx-auto ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
              {t.searchDesc}
            </p>
          </div>

          {/* Search Bar */}
          <div className="flex gap-4 mb-8">
            <div className="flex-1 relative group">
              <Search className={`absolute left-5 top-1/2 -translate-y-1/2 w-6 h-6 transition-colors ${
                darkMode
                  ? 'text-slate-500 group-hover:text-cyan-400'
                  : 'text-slate-400 group-hover:text-indigo-500'
              }`} />
              <input
                type="text"
                placeholder={t.searchPlaceholder}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className={`w-full pl-14 pr-6 py-5 border-2 rounded-2xl focus:ring-4 text-base shadow-lg hover:shadow-xl transition-all duration-300 ${
                  darkMode
                    ? 'bg-slate-800 border-slate-700 focus:ring-cyan-500/20 focus:border-cyan-500 text-slate-100 placeholder:text-slate-500'
                    : 'bg-white border-slate-200 focus:ring-indigo-500/20 focus:border-indigo-500 text-slate-900 placeholder:text-slate-400'
                }`}
              />
            </div>
            <button className={`px-10 py-5 text-white rounded-2xl font-bold transition-all shadow-xl flex items-center gap-3 hover:scale-105 transform duration-300 whitespace-nowrap ${
              darkMode
                ? 'bg-gradient-to-r from-cyan-600 via-purple-600 to-pink-600 hover:from-cyan-700 hover:via-purple-700 hover:to-pink-700 shadow-cyan-500/30 hover:shadow-2xl hover:shadow-cyan-500/40'
                : 'bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 hover:from-indigo-700 hover:via-purple-700 hover:to-pink-700 shadow-indigo-500/30 hover:shadow-2xl hover:shadow-indigo-500/40'
            }`}>
              <Sparkles className="w-6 h-6 animate-pulse" />
              {t.aiSearch}
            </button>
          </div>

          {/* Category Filters */}
          <div className="flex flex-wrap gap-3 justify-center">
            {categories.map((category) => (
              <button
                key={category}
                onClick={() => setSelectedCategory(category)}
                className={`px-6 py-3 rounded-xl font-bold transition-all duration-300 transform hover:scale-105 ${
                  selectedCategory === category
                    ? darkMode
                      ? 'bg-gradient-to-r from-cyan-600 via-purple-600 to-pink-600 text-white shadow-xl shadow-cyan-500/30'
                      : 'bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 text-white shadow-xl shadow-indigo-500/30'
                    : darkMode
                      ? 'bg-slate-800 text-slate-300 hover:bg-gradient-to-r hover:from-cyan-900 hover:to-purple-900 shadow-md hover:shadow-lg border-2 border-slate-700'
                      : 'bg-white text-slate-700 hover:bg-gradient-to-r hover:from-indigo-50 hover:to-purple-50 shadow-md hover:shadow-lg border-2 border-slate-200'
                }`}
              >
                {t.categories[category]}
              </button>
            ))}
          </div>
        </div>

        {/* Products Section */}
        <div className={`mb-8 flex items-center justify-between backdrop-blur-lg rounded-2xl p-6 border shadow-lg transition-colors ${
          darkMode
            ? 'bg-slate-900/70 border-slate-700/50'
            : 'bg-white/70 border-white/50'
        }`}>
          <div>
            <h3 className={`text-3xl font-bold bg-clip-text text-transparent ${
              darkMode
                ? 'bg-gradient-to-r from-slate-100 to-purple-200'
                : 'bg-gradient-to-r from-slate-900 to-purple-900'
            }`}>
              {t.allProducts}
            </h3>
            <p className={`mt-1 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>{t.curatedFor}</p>
          </div>
          <div className="flex items-center gap-3">
            <div className={`px-5 py-2.5 rounded-xl ${
              darkMode
                ? 'bg-gradient-to-r from-cyan-900 to-purple-900'
                : 'bg-gradient-to-r from-indigo-100 to-purple-100'
            }`}>
              <span className={`font-bold ${darkMode ? 'text-cyan-400' : 'text-indigo-700'}`}>{filteredProducts.length}</span>
              <span className={`text-sm ml-2 ${darkMode ? 'text-cyan-500' : 'text-indigo-600'}`}>{t.productsFound}</span>
            </div>
          </div>
        </div>

        {/* Products Grid */}
        {filteredProducts.length === 0 ? (
          <div className="text-center py-20">
            <div className="w-20 h-20 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Search className="w-10 h-10 text-slate-400" />
            </div>
            <h3 className="text-xl font-semibold text-slate-900 mb-2">{t.noProducts}</h3>
            <p className="text-slate-600">{t.adjustFilters}</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {filteredProducts.map((product, index) => (
              <ProductCard key={index} product={product} image={getProductImage(product)} language={language} translations={t} darkMode={darkMode} />
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

// Product Card Component
const ProductCard = ({ product, image, language, translations, darkMode }) => {
  return (
    <div className={`backdrop-blur-sm rounded-2xl shadow-xl hover:shadow-2xl transition-all duration-500 overflow-hidden group border-2 relative transform hover:-translate-y-2 hover:scale-105 ${
      darkMode
        ? 'bg-slate-800/90 border-slate-700/50 hover:border-cyan-500 hover:shadow-cyan-500/20'
        : 'bg-white/90 border-white/50 hover:border-indigo-300'
    }`}>
      {/* AI Match Badge */}
      <div className="absolute top-4 left-4 z-10 animate-bounce">
        <span className="px-4 py-1.5 bg-gradient-to-r from-green-400 via-emerald-400 to-teal-400 text-white text-xs font-black rounded-full shadow-xl shadow-green-500/40 flex items-center gap-1.5">
          <Sparkles className="w-3 h-3" />
          {translations.aiMatch}
        </span>
      </div>

      {/* Favorite Icon */}
      <div className="absolute top-4 right-4 z-10 opacity-0 group-hover:opacity-100 transition-all duration-300">
        <button className="p-2.5 bg-white/90 backdrop-blur-sm rounded-full shadow-lg hover:bg-gradient-to-r hover:from-pink-500 hover:to-red-500 hover:text-white transition-all duration-300 hover:scale-110 transform">
          <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M3.172 5.172a4 4 0 015.656 0L10 6.343l1.172-1.171a4 4 0 115.656 5.656L10 17.657l-6.828-6.829a4 4 0 010-5.656z" clipRule="evenodd" />
          </svg>
        </button>
      </div>

      {/* Product Image */}
      <div className={`relative aspect-square overflow-hidden ${
        darkMode
          ? 'bg-gradient-to-br from-slate-900 via-purple-900 to-slate-800'
          : 'bg-gradient-to-br from-indigo-100 via-purple-100 to-pink-100'
      }`}>
        <div className={`absolute inset-0 transition-all duration-500 ${
          darkMode
            ? 'bg-gradient-to-br from-cyan-500/10 to-purple-500/10 group-hover:from-cyan-500/20 group-hover:to-purple-500/20'
            : 'bg-gradient-to-br from-indigo-500/10 to-purple-500/10 group-hover:from-indigo-500/20 group-hover:to-purple-500/20'
        }`}></div>
        <img
          src={image}
          alt={product.title}
          className="w-full h-full object-cover group-hover:scale-125 group-hover:rotate-3 transition-all duration-700 ease-out"
        />
      </div>

      {/* Product Info */}
      <div className="p-6 relative">
        {/* Decorative top line */}
        <div className={`absolute top-0 left-6 right-6 h-1 rounded-full transform scale-x-0 group-hover:scale-x-100 transition-transform duration-500 ${
          darkMode
            ? 'bg-gradient-to-r from-cyan-500 via-purple-500 to-pink-500'
            : 'bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500'
        }`}></div>
        
        <h4 className={`font-bold text-xl mb-3 line-clamp-2 min-h-[3.5rem] transition-colors ${
          darkMode
            ? 'text-slate-100 group-hover:text-cyan-400'
            : 'text-slate-900 group-hover:text-indigo-600'
        }`}>
          {product.title || 'Product Name'}
        </h4>
        
        {product.description && (
          <p className={`text-sm mb-4 line-clamp-2 min-h-[2.5rem] leading-relaxed ${
            darkMode ? 'text-slate-400' : 'text-slate-600'
          }`}>
            {product.description}
          </p>
        )}

        <div className={`flex items-center justify-between py-4 px-4 rounded-xl mb-4 ${
          darkMode
            ? 'bg-gradient-to-r from-slate-900 via-purple-900 to-slate-900'
            : 'bg-gradient-to-r from-indigo-50 via-purple-50 to-pink-50'
        }`}>
          <div className="flex flex-col">
            <span className={`text-xs font-semibold uppercase tracking-wider ${
              darkMode ? 'text-slate-500' : 'text-slate-500'
            }`}>{translations.price}</span>
            <span className={`text-3xl font-black bg-clip-text text-transparent ${
              darkMode
                ? 'bg-gradient-to-r from-cyan-400 via-purple-400 to-pink-400'
                : 'bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600'
            }`}>
              {language === 'ja' ? '¥' : '$'}{product.price ? (language === 'ja' ? Math.round(parseFloat(product.price) * 150) : parseFloat(product.price).toFixed(2)) : '0'}
            </span>
          </div>
          
          {product.inventory && (
            <div className={`text-right px-4 py-2 rounded-lg shadow-md ${
              darkMode ? 'bg-slate-700' : 'bg-white'
            }`}>
              <span className={`text-xs font-semibold uppercase tracking-wider block ${
                darkMode ? 'text-slate-400' : 'text-slate-500'
              }`}>{translations.stock}</span>
              <div className={`text-sm font-black ${darkMode ? 'text-slate-100' : 'text-slate-900'}`}>
                {product.inventory} {translations.units}
              </div>
            </div>
          )}
        </div>

        {product.brand && (
          <div className={`mb-4 p-3 rounded-xl border-2 ${
            darkMode
              ? 'bg-slate-700 border-slate-600'
              : 'bg-white border-slate-100'
          }`}>
            <span className={`text-xs font-semibold uppercase tracking-wider ${
              darkMode ? 'text-slate-400' : 'text-slate-500'
            }`}>{translations.brand}: </span>
            <span className={`text-sm font-bold ${darkMode ? 'text-slate-100' : 'text-slate-900'}`}>{product.brand}</span>
          </div>
        )}

        <button className={`w-full px-6 py-4 text-white rounded-xl font-bold transition-all shadow-xl flex items-center justify-center gap-2 group-hover:scale-105 transform duration-300 ${
          darkMode
            ? 'bg-gradient-to-r from-cyan-600 via-purple-600 to-pink-600 hover:from-cyan-700 hover:via-purple-700 hover:to-pink-700 shadow-cyan-500/30 hover:shadow-2xl hover:shadow-cyan-500/50'
            : 'bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 hover:from-indigo-700 hover:via-purple-700 hover:to-pink-700 shadow-indigo-500/30 hover:shadow-2xl hover:shadow-indigo-500/50'
        }`}>
          <span>{translations.viewDetails}</span>
          <svg className="w-5 h-5 group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" />
          </svg>
        </button>
      </div>
    </div>
  );
};

export default EcommercePage;

