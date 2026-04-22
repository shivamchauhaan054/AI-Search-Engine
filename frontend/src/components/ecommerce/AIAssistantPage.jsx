import React, { useState, useEffect, useContext, useRef, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { useSearchParams, useNavigate, Link } from 'react-router-dom';
import {
    ChevronDown, ChevronUp, ChevronLeft, ChevronRight, Sparkles, TrendingUp,
    Search, ShoppingCart, Heart, Star, ShoppingBag, Loader2, Send
} from 'lucide-react';
import aiService from '../../services/ai.service';
import { apiService } from '../../services/api.service';
import productService from '../../services/productService';
import { CartContext } from '../../context/CartContext';
import { useWishlist } from '../../context/WishlistContext';
import { getImageUrl } from '../../utils/imageUtils';
import toast from 'react-hot-toast';
import { useProductTranslation } from '../../hooks/useProductTranslation';

const AIAssistantPage = () => {
    const { t, i18n } = useTranslation();
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const initialQuery = searchParams.get('q') || '';

    // Existing State Logic
    const [query, setQuery] = useState(initialQuery);
    const [loading, setLoading] = useState(false);
    const [results, setResults] = useState([]);
    const [headline, setHeadline] = useState('');
    const [personalizedMessage, setPersonalizedMessage] = useState('');
    const [intent, setIntent] = useState(null);
    const [popularRaw, setPopularRaw] = useState([]);

    // New UI State
    const [expandedRecommendations, setExpandedRecommendations] = useState(false);
    const [expandedTrending, setExpandedTrending] = useState(false);
    const [showAllResults, setShowAllResults] = useState(false);

    // Refs for scrolling
    const recommendationsRef = useRef(null);
    const trendingRef = useRef(null);

    const { addToCart } = useContext(CartContext);
    const { toggleWishlist, isInWishlist } = useWishlist();

    const suggestions = i18n.language === 'ja' ? [
        "夏の結婚式のゲスト",
        "ミニマルなホームオフィス",
        "初心者向けハイキングギア",
        "デートナイトの服装"
    ] : [
        "Summer wedding guest",
        "Minimalist home office",
        "Hiking gear for beginners",
        "Date night outfit"
    ];

    useEffect(() => {
        if (initialQuery) {
            handleSearch(initialQuery);
        } else {
            fetchInitialData();
        }
    }, []);

    const fetchInitialData = async () => {
        // Fetch popular products for the "Most Bought" section even before search
        try {
            const globalResponse = await productService.getProducts({ sort: 'popular', limit: 24 });
            if (globalResponse.products) {
                setPopularRaw(globalResponse.products);
            }
        } catch (err) {
            console.error('Failed to fetch initial popular products:', err);
        }
    };

    const handleSearch = async (searchQuery) => {
        if (!searchQuery.trim()) return;

        setLoading(true);
        setQuery(searchQuery);

        try {
            const sessionID = aiService.getOrInitSessionId();

            let queryLanguage = i18n.language;
            const hasJapanese = /[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]/.test(searchQuery);
            if (hasJapanese) {
                queryLanguage = 'ja';
            }

            // Use authenticated API service so backend can log analytics per user.
            const data = await apiService.search.query(searchQuery, queryLanguage, { sessionId: sessionID });

            setHeadline(data.headline || `Results for "${searchQuery}"`);
            setPersonalizedMessage(data.personalized_message || '');
            // Backend doesn't return "intent" today; approximate from facets/categories.
            const topCategory = Object.keys(data.facets?.categories || {})[0];
            setIntent(topCategory ? { categories: [topCategory] } : null);

            // Map results
            let mappedResults = (data.results || []).map((product, index) => ({
                id: product.product_id || product.id,
                name: product.title || product.name,
                brand: product.category || 'CLOTHING',
                price: typeof product.price === 'string' ? parseFloat(product.price.replace('$', '')) : (product.price || 0),
                rating: product.rating || 4.5,
                reviews: product.reviews || Math.floor(Math.random() * 500) + 50,
                image_url: product.image_url,
                description: product.description,
                category: product.category,
                in_stock: product.in_stock !== false,
                tag: index < 24 ? 'ai_picked' : null, // Extended range for recommendations
                _originalName: product.title || product.name,
                _originalDescription: product.description
            }));

            setResults(mappedResults);

            // Notify Dashboard to refresh immediately (same tab and other tabs)
            try {
                const bc = new BroadcastChannel('analytics');
                bc.postMessage({ type: 'search', ts: Date.now(), query: searchQuery });
                bc.close();
            } catch {
                // ignore
            }

            // Fetch Popular Products based on intent
            let popProducts = [];
            try {
                if (data.intent?.categories && data.intent.categories.length > 0) {
                    const category = data.intent.categories[0];
                    try {
                        const popResponse = await productService.getProductsByCategory(category, { sort: 'popular', limit: 24 });
                        if (popResponse.products?.length > 0) {
                            popProducts = popResponse.products;
                        }
                    } catch (e) {
                        // Fallback
                    }
                }

                if (popProducts.length === 0) {
                    const globalResponse = await productService.getProducts({ sort: 'popular', limit: 24 });
                    if (globalResponse.products) {
                        popProducts = globalResponse.products;
                    }
                }
                setPopularRaw(popProducts);
            } catch (err) {
                console.error('Failed to fetch popular products:', err);
                if (popularRaw.length === 0) setPopularRaw([]);
            }

        } catch (error) {
            console.error("Search failed:", error);
            toast.error("Search failed. Please try again.");
        } finally {
            setLoading(false);
        }
    };

    const scroll = (ref, direction) => {
        if (ref.current) {
            const scrollAmount = 300;
            ref.current.scrollBy({
                left: direction === 'left' ? -scrollAmount : scrollAmount,
                behavior: 'smooth'
            });
        }
    };

    // --- Translation Logic ---
    const productsWithOriginals = useMemo(() => {
        return results.map(product => ({
            ...product,
            originalName: product._originalName || product.name || product.title,
            originalTitle: product._originalTitle || product.title || product.name,
            originalDescription: product._originalDescription || product.description,
            name: product.name || product.title,
            title: product.title || product.name
        }));
    }, [results]);

    const translatedResults = useProductTranslation(productsWithOriginals);

    const popularWithOriginals = useMemo(() => {
        return popularRaw.map(product => ({
            ...product,
            id: product.id || product._id,
            originalName: product.name || product.title,
            originalDescription: product.description,
            tag: 'trending'
        }));
    }, [popularRaw]);

    const translatedPopular = useProductTranslation(popularWithOriginals);

    // Grouping
    // Grouping
    const aiRecommended = translatedResults.filter(p => p.tag === 'ai_picked');
    const mostBought = translatedPopular.length > 0 ? translatedPopular : [];

    const displayedSearchResults = showAllResults ? translatedResults : translatedResults.slice(0, 12);


    // --- Components ---

    const ProductCard = ({ product, showSales = false }) => {
        const [imageError, setImageError] = useState(false);

        const handleProductClick = () => {
            // Best-effort analytics (CTR / funnel)
            apiService.analytics.trackEvent({
                event_type: 'click',
                query,
                product_id: product.id || null
            }).catch(() => {});
            navigate(`/product/${product.id}`);
        };

        const handleAddToCartClick = (e) => {
            e.preventDefault();
            e.stopPropagation();
            const cartProduct = {
                _id: product.id,
                name: product.name,
                price: product.price,
                images: product.image_url ? [{ url: product.image_url }] : [],
                stock: 10 // Mock stock
            };
            addToCart(cartProduct, 1);
            // Best-effort analytics
            apiService.analytics.trackEvent({
                event_type: 'add_to_cart',
                query,
                product_id: product.id || null
            }).catch(() => {});
            toast.success(`${product.name} added to cart!`);
        };

        const handleWishlistClick = async (e) => {
            e.preventDefault();
            e.stopPropagation();
            await toggleWishlist(product.id);
        };

        const imageUrl = useMemo(() => {
            // Logic from original file to clean URL
            if (product.images && product.images.length > 0) {
                const img = product.images[0];
                let url = typeof img === 'string' ? img : (img?.url || img);
                if (url) url = url.replace(/["']/g, "").trim();
                if (url && url !== 'null' && url !== '') return getImageUrl(url);
            }
            if (product.image_url && product.image_url !== 'null' && product.image_url !== '') {
                let url = product.image_url;
                if (url) url = url.replace(/["']/g, "").trim();
                return getImageUrl(url);
            }
            return '/placeholder-product.jpg';
        }, [product.images, product.image_url]);

        const fallbackImage = '/placeholder-product.jpg';

        return (
            <div
                className="bg-white rounded-2xl p-4 shadow-sm hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1 border border-gray-100 relative overflow-hidden group flex-shrink-0 w-64 cursor-pointer"
                onClick={handleProductClick}
            >
                <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-purple-500 via-pink-500 to-blue-500 opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>

                <div className="flex flex-col h-full">
                    {/* Image Area */}
                    <div className="h-40 mb-3 flex items-center justify-center overflow-hidden rounded-lg bg-gray-50 relative">
                        <img
                            src={imageError ? fallbackImage : imageUrl}
                            alt={product.name}
                            onError={(e) => {
                                if (!imageError) {
                                    setImageError(true);
                                    e.target.src = fallbackImage;
                                }
                            }}
                            className="object-contain h-full w-full transform group-hover:scale-110 transition-transform duration-300"
                            loading="lazy"
                        />
                    </div>

                    <div className="flex-grow">
                        <h3 className="font-semibold text-gray-800 mb-1 text-sm line-clamp-2" title={product.name}>{product.name}</h3>
                        {product.category && (
                            <span className="text-xs text-purple-600 bg-purple-50 px-2 py-1 rounded-full inline-block mb-2 line-clamp-1">
                                {product.category}
                            </span>
                        )}
                    </div>

                    <div className="flex items-center gap-1 mb-2">
                        <Star className="w-4 h-4 fill-yellow-400 text-yellow-400" />
                        <span className="text-sm font-medium text-gray-700">{product.rating?.toFixed(1) || '4.5'}</span>
                        {showSales && (
                            <span className="text-xs text-gray-500 ml-auto">{product.sales || product.reviews || 100} sold</span>
                        )}
                    </div>

                    <div className="flex items-center justify-between mt-auto">
                        <span className="text-xl font-bold text-gray-900">¥{product.price?.toLocaleString()}</span>
                        <div className="flex gap-2">
                            <button
                                onClick={handleWishlistClick}
                                className={`p-2 rounded-full bg-gray-100 hover:bg-pink-100 transition-colors duration-200 ${isInWishlist(product.id) ? 'text-red-500' : 'text-gray-600 hover:text-pink-500'}`}
                            >
                                <Heart className={`w-4 h-4 ${isInWishlist(product.id) ? 'fill-current' : ''}`} />
                            </button>
                            <button
                                onClick={handleAddToCartClick}
                                className="p-2 rounded-full bg-purple-600 hover:bg-purple-700 transition-colors duration-200"
                            >
                                <ShoppingCart className="w-4 h-4 text-white" />
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        );
    };

    const SectionHeader = ({ icon: Icon, title, subtitle, gradient }) => (
        <div className="mb-6">
            <div className="flex items-center gap-3 mb-2">
                <div className={`p-3 rounded-xl bg-gradient-to-br ${gradient} shadow-lg`}>
                    <Icon className="w-6 h-6 text-white" />
                </div>
                <div>
                    <h2 className="text-2xl font-bold text-gray-900">{title}</h2>
                    <p className="text-sm text-gray-500">{subtitle}</p>
                </div>
            </div>
        </div>
    );

    const handleSubmit = (e) => {
        e.preventDefault();
        handleSearch(query);
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-purple-50 via-pink-50 to-blue-50">
            {/* Legacy Hero Section with AI Assistant */}
            <div className="bg-gradient-to-r from-purple-600 via-purple-500 to-indigo-600 text-white">
                <div className="max-w-6xl mx-auto px-4 py-12">
                    <div className="text-center mb-8">
                        <div className="flex items-center justify-center gap-2 mb-4">
                            <Sparkles className="w-8 h-8" />
                            <h1 className="text-4xl font-bold">{t('ai.assistant_title') || "AI Shopping Assistant"}</h1>
                        </div>
                        <p className="text-lg text-purple-100">
                            {t('ai.assistant_description') || "Your personal stylist and shopping expert. Tell me the occasion, mood, or style, and I'll curate the perfect collection for you."}
                        </p>
                    </div>

                    {/* AI Chat Input - Legacy Style */}
                    <div className="max-w-3xl mx-auto">
                        <form onSubmit={handleSubmit} className="bg-white rounded-2xl shadow-2xl p-2 relative">
                            <div className="flex items-center gap-3">
                                <input
                                    type="text"
                                    placeholder={t('ai.input_placeholder') || "Try asking: Summer wedding guest or Minimalist home office"}
                                    value={query}
                                    onChange={(e) => setQuery(e.target.value)}
                                    className="flex-1 px-4 py-4 text-gray-800 outline-none rounded-xl text-lg"
                                />
                                <button
                                    type="submit"
                                    disabled={loading}
                                    className="bg-purple-600 hover:bg-purple-700 text-white p-4 rounded-xl transition-colors disabled:opacity-50"
                                >
                                    {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
                                </button>
                            </div>
                        </form>

                        {/* Quick Suggestions - Legacy Style */}
                        <div className="mt-6 flex flex-wrap gap-2 justify-center">
                            <span className="text-purple-200 text-sm py-2 mr-2">{t('ai.try_asking') || "Try asking:"}</span>
                            {suggestions.map((sug, idx) => (
                                <button
                                    key={idx}
                                    onClick={() => { setQuery(sug); handleSearch(sug); }}
                                    className="bg-white/20 hover:bg-white/30 backdrop-blur-sm text-white text-sm px-4 py-2 rounded-full transition-colors border border-white/10"
                                >
                                    {sug}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>
            </div>

            <div className="max-w-7xl mx-auto px-6 py-8">

                {/* Initial Welcome Message if no results/query */}
                {!loading && !headline && results.length === 0 && (
                    <div className="text-center py-20 hidden"> {/* Hidden because Hero already welcomes */}
                        <div className="inline-flex p-4 bg-white rounded-full shadow-lg mb-6">
                            <Sparkles className="w-12 h-12 text-purple-600 animate-pulse" />
                        </div>
                        <h2 className="text-3xl font-bold text-gray-900 mb-4">{t('ai.start_experience') || "How can I help you shop today?"}</h2>
                        <p className="text-gray-600 max-w-lg mx-auto text-lg">{t('ai.describe_need') || "Describe what you're looking for, and I'll find the perfect match."}</p>
                    </div>
                )}

                {loading && (
                    <div className="flex flex-col items-center justify-center py-20">
                        <Loader2 className="w-12 h-12 text-purple-600 animate-spin mb-4" />
                        <p className="text-lg text-gray-600 font-medium">Curating the best products for you...</p>
                    </div>
                )}

                {!loading && (headline || results.length > 0) && (
                    <>
                        {/* AI Generated Message */}
                        <div className="mb-8 relative">
                            <div className="bg-gradient-to-r from-purple-600 via-pink-600 to-blue-600 rounded-3xl p-8 shadow-2xl overflow-hidden relative">
                                <div className="absolute top-0 right-0 w-64 h-64 bg-white opacity-10 rounded-full -mr-32 -mt-32"></div>
                                <div className="absolute bottom-0 left-0 w-48 h-48 bg-white opacity-10 rounded-full -ml-24 -mb-24"></div>

                                <div className="relative z-10">
                                    <div className="flex items-start gap-4">
                                        <div className="p-3 bg-white bg-opacity-20 rounded-2xl backdrop-blur-sm flex-shrink-0">
                                            <Sparkles className="w-8 h-8 text-white animate-pulse" />
                                        </div>
                                        <div className="flex-grow">
                                            <h2 className="text-2xl font-bold text-white mb-3 flex items-center gap-2">
                                                {headline || "Recommendations For You"}
                                            </h2>
                                            <p className="text-white text-opacity-95 leading-relaxed text-lg mb-4">
                                                {personalizedMessage || "Based on your search, I've curated these personalized recommendations."}
                                            </p>

                                            {intent?.semantic_terms && (
                                                <div className="flex flex-wrap gap-3">
                                                    {intent.semantic_terms.slice(0, 3).map((term, i) => (
                                                        <div key={i} className="bg-white bg-opacity-20 backdrop-blur-sm rounded-full px-4 py-2 text-white text-sm font-medium flex items-center gap-2">
                                                            <Sparkles className="w-4 h-4" />
                                                            {term}
                                                        </div>
                                                    ))}
                                                    <div className="bg-white bg-opacity-20 backdrop-blur-sm rounded-full px-4 py-2 text-white text-sm font-medium flex items-center gap-2">
                                                        <Star className="w-4 h-4 fill-white" />
                                                        Top Rated
                                                    </div>
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* AI Recommendations Section */}
                        {aiRecommended.length > 0 && (
                            <div className="mb-12">
                                <SectionHeader
                                    icon={Sparkles}
                                    title="AI Recommendations"
                                    subtitle="Personalized picks just for you"
                                    gradient="from-purple-500 to-purple-700"
                                />

                                {!expandedRecommendations ? (
                                    <div className="relative group">
                                        <button
                                            onClick={() => scroll(recommendationsRef, 'left')}
                                            className="absolute left-0 top-1/2 -translate-y-1/2 z-10 bg-white shadow-lg rounded-full p-3 opacity-0 group-hover:opacity-100 transition-opacity duration-300 hover:bg-gray-50 invisible md:visible"
                                        >
                                            <ChevronLeft className="w-6 h-6 text-gray-700" />
                                        </button>

                                        <div
                                            ref={recommendationsRef}
                                            className="flex flex-nowrap gap-6 overflow-x-auto scrollbar-hide scroll-smooth pb-4 px-2"
                                            style={{ scrollbarWidth: 'none', msOverflowStyle: 'none', WebkitOverflowScrolling: 'touch' }}
                                        >
                                            {aiRecommended.map(product => (
                                                <ProductCard key={product.id} product={product} />
                                            ))}
                                        </div>

                                        <button
                                            onClick={() => scroll(recommendationsRef, 'right')}
                                            className="absolute right-0 top-1/2 -translate-y-1/2 z-10 bg-white shadow-lg rounded-full p-3 opacity-0 group-hover:opacity-100 transition-opacity duration-300 hover:bg-gray-50 invisible md:visible"
                                        >
                                            <ChevronRight className="w-6 h-6 text-gray-700" />
                                        </button>
                                    </div>
                                ) : (
                                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                                        {aiRecommended.map(product => (
                                            <ProductCard key={product.id} product={product} />
                                        ))}
                                    </div>
                                )}

                                {aiRecommended.length > 4 && (
                                    <div className="text-center mt-6">
                                        <button
                                            onClick={() => setExpandedRecommendations(!expandedRecommendations)}
                                            className="inline-flex items-center gap-2 px-6 py-3 bg-white text-purple-600 rounded-full font-semibold hover:bg-purple-50 transition-all duration-200 shadow-md hover:shadow-lg"
                                        >
                                            {expandedRecommendations ? (
                                                <>
                                                    <ChevronUp className="w-5 h-5" />
                                                    Show Less
                                                </>
                                            ) : (
                                                <>
                                                    <ChevronDown className="w-5 h-5" />
                                                    See More Recommendations
                                                </>
                                            )}
                                        </button>
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Most Bought This Week Section */}
                        {mostBought.length > 0 && (
                            <div className="mb-12">
                                <SectionHeader
                                    icon={TrendingUp}
                                    title="Most Bought This Week"
                                    subtitle="Trending products everyone loves"
                                    gradient="from-pink-500 to-rose-700"
                                />

                                {!expandedTrending ? (
                                    <div className="relative group">
                                        <button
                                            onClick={() => scroll(trendingRef, 'left')}
                                            className="absolute left-0 top-1/2 -translate-y-1/2 z-10 bg-white shadow-lg rounded-full p-3 opacity-0 group-hover:opacity-100 transition-opacity duration-300 hover:bg-gray-50 invisible md:visible"
                                        >
                                            <ChevronLeft className="w-6 h-6 text-gray-700" />
                                        </button>

                                        <div
                                            ref={trendingRef}
                                            className="flex flex-nowrap gap-6 overflow-x-auto scrollbar-hide scroll-smooth pb-4 px-2"
                                            style={{ scrollbarWidth: 'none', msOverflowStyle: 'none', WebkitOverflowScrolling: 'touch' }}
                                        >
                                            {mostBought.map(product => (
                                                <ProductCard key={product.id} product={product} showSales={true} />
                                            ))}
                                        </div>

                                        <button
                                            onClick={() => scroll(trendingRef, 'right')}
                                            className="absolute right-0 top-1/2 -translate-y-1/2 z-10 bg-white shadow-lg rounded-full p-3 opacity-0 group-hover:opacity-100 transition-opacity duration-300 hover:bg-gray-50 invisible md:visible"
                                        >
                                            <ChevronRight className="w-6 h-6 text-gray-700" />
                                        </button>
                                    </div>
                                ) : (
                                    // Grid view for expanded trending
                                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                                        {mostBought.map(product => (
                                            <ProductCard key={product.id} product={product} showSales={true} />
                                        ))}
                                    </div>
                                )}

                                {mostBought.length > 4 && (
                                    <div className="text-center mt-6">
                                        <button
                                            onClick={() => setExpandedTrending(!expandedTrending)}
                                            className="inline-flex items-center gap-2 px-6 py-3 bg-white text-pink-600 rounded-full font-semibold hover:bg-pink-50 transition-all duration-200 shadow-md hover:shadow-lg"
                                        >
                                            {expandedTrending ? (
                                                <>
                                                    <ChevronUp className="w-5 h-5" />
                                                    Show Less
                                                </>
                                            ) : (
                                                <>
                                                    <ChevronDown className="w-5 h-5" />
                                                    See More Trending
                                                </>
                                            )}
                                        </button>
                                    </div>
                                )}
                            </div>
                        )}

                        {/* All Search Results Section */}
                        {translatedResults.length > 0 && (
                            <div className="mb-12">
                                <SectionHeader
                                    icon={Search}
                                    title="All Search Results"
                                    subtitle={`Showing ${displayedSearchResults.length} of ${translatedResults.length} products`}
                                    gradient="from-blue-500 to-indigo-700"
                                />

                                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                                    {displayedSearchResults.map(product => (
                                        <ProductCard key={product.id} product={product} />
                                    ))}
                                </div>

                                {!showAllResults && translatedResults.length > 12 && (
                                    <div className="text-center mt-6">
                                        <button
                                            onClick={() => setShowAllResults(true)}
                                            className="inline-flex items-center gap-2 px-8 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-full font-semibold hover:from-blue-700 hover:to-indigo-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
                                        >
                                            <Search className="w-5 h-5" />
                                            See All {translatedResults.length} Products
                                        </button>
                                    </div>
                                )}
                            </div>
                        )}
                    </>
                )}
            </div>
        </div>
    );
};

export default AIAssistantPage;
