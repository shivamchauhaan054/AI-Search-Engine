import React, { useState, useEffect, useRef } from 'react';
import { useLocation } from 'react-router-dom';
import { Send, Sparkles, Star, Heart, ShoppingBag, Loader2, ChevronLeft, ChevronRight, ChevronDown, ChevronUp } from 'lucide-react';
import { apiService } from '../../services/api.service';

// Reusable Product Card Component
const ProductCard = ({ product, badge, onClick, onAddToCart }) => (
    <div
        className="min-w-[260px] max-w-[260px] bg-white rounded-2xl shadow-sm hover:shadow-xl transition-all duration-300 group border border-slate-100 flex flex-col h-full snap-start cursor-pointer"
        onClick={onClick}
    >
        <div className="relative aspect-square overflow-hidden rounded-t-2xl bg-gradient-to-br from-slate-50 to-slate-100">
            {product.image_url ? (
                <img
                    src={product.image_url}
                    alt={product.title}
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                    onError={(e) => {
                        e.target.onerror = null;
                        e.target.style.display = 'none';
                        e.target.parentNode.innerHTML = '<div class="w-full h-full flex items-center justify-center text-5xl bg-gradient-to-br from-purple-50 to-indigo-50">📚</div>';
                    }}
                />
            ) : (
                <div className="w-full h-full flex items-center justify-center text-5xl bg-gradient-to-br from-purple-50 to-indigo-50">📚</div>
            )}

            <div className="absolute top-3 right-3 opacity-0 group-hover:opacity-100 transition-opacity">
                <button className="bg-white/90 backdrop-blur-sm p-2 rounded-full shadow-sm hover:text-red-500 transition-colors">
                    <Heart className="w-4 h-4" />
                </button>
            </div>

            {badge && (
                <div className="absolute top-3 left-3">
                    <span className="bg-gradient-to-r from-purple-600 to-indigo-600 text-white text-[10px] font-bold px-3 py-1 rounded-full shadow-sm uppercase tracking-wide">
                        {badge}
                    </span>
                </div>
            )}
        </div>

        <div className="p-4 flex flex-col flex-1">
            <div className="mb-2">
                <span className="text-[10px] uppercase tracking-wider font-bold text-indigo-600 bg-indigo-50 px-2 py-1 rounded-md">
                    {product.category || 'Product'}
                </span>
            </div>

            <h3 className="font-semibold text-slate-800 mb-2 leading-tight line-clamp-2 text-sm" title={product.title}>
                {product.title}
            </h3>

            <div className="flex items-center gap-1 mb-3">
                <div className="flex text-yellow-400">
                    {[...Array(5)].map((_, i) => (
                        <Star key={i} className={`w-3 h-3 ${i < Math.floor(product.rating || 4.5) ? 'fill-current' : 'text-gray-300'}`} />
                    ))}
                </div>
                <span className="text-xs text-slate-400 font-medium ml-1">({product.reviews_count || 120})</span>
            </div>

            <div className="mt-auto flex items-center justify-between">
                <div>
                    <span className="text-lg font-bold text-slate-900">₹{product.price}</span>
                </div>
                <button
                    onClick={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        onAddToCart?.();
                    }}
                    className="bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white p-2.5 rounded-full shadow-lg shadow-purple-200 transition-all active:scale-95"
                >
                    <ShoppingBag className="w-4 h-4" />
                </button>
            </div>
        </div>
    </div>
);

// Horizontal Scroll Row Component with See More/Less
const HorizontalProductRow = ({ title, subtitle, icon: Icon, iconBg, products, badge, initialVisibleCount = 4 }) => {
    const scrollRef = useRef(null);
    const [showAll, setShowAll] = useState(false);
    const [canScrollLeft, setCanScrollLeft] = useState(false);
    const [canScrollRight, setCanScrollRight] = useState(false);

    const toggleView = () => setShowAll(!showAll);
    const displayProducts = showAll ? products : products.slice(0, Math.min(products.length, initialVisibleCount * 2));

    const checkScroll = () => {
        if (scrollRef.current) {
            const { scrollLeft, scrollWidth, clientWidth } = scrollRef.current;
            setCanScrollLeft(scrollLeft > 10);
            setCanScrollRight(scrollLeft < scrollWidth - clientWidth - 10);
        }
    };

    useEffect(() => {
        checkScroll();
        const el = scrollRef.current;
        if (el) {
            el.addEventListener('scroll', checkScroll);
            return () => el.removeEventListener('scroll', checkScroll);
        }
    }, [products, showAll]);

    const scroll = (direction) => {
        if (scrollRef.current) {
            const scrollAmount = 280 * 3;
            scrollRef.current.scrollBy({
                left: direction === 'left' ? -scrollAmount : scrollAmount,
                behavior: 'smooth'
            });
        }
    };

    if (!products || products.length === 0) return null;

    return (
        <section className="mb-10">
            {/* Header */}
            <div className="flex items-center justify-between mb-5">
                <div className="flex items-center gap-3">
                    <div className={`${iconBg} p-2.5 rounded-xl`}>
                        <Icon className="w-6 h-6 text-white" />
                    </div>
                    <div>
                        <h3 className="text-xl font-bold text-slate-900">{title}</h3>
                        <p className="text-slate-500 text-sm">{subtitle}</p>
                    </div>
                </div>
                {products.length > initialVisibleCount * 2 && (
                    <button
                        onClick={toggleView}
                        className="flex items-center gap-1 text-sm font-semibold text-purple-600 hover:text-purple-700 transition-colors"
                    >
                        {showAll ? 'Collapse' : 'See All'}
                        {showAll ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                    </button>
                )}
            </div>

            {/* Content: Scroll (Row) or Grid (Expanded) */}
            {showAll ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6 animate-in fade-in zoom-in-95 duration-300">
                    {products.map((product, index) => (
                        <div key={product.id || product.product_id || index} className="min-w-0">
                            <ProductCard
                                product={product}
                                badge={badge}
                                onClick={product.__onClick}
                                onAddToCart={product.__onAddToCart}
                            />
                        </div>
                    ))}
                </div>
            ) : (
                <div className="relative group">
                    {/* Left Scroll Button */}
                    {canScrollLeft && (
                        <button
                            onClick={() => scroll('left')}
                            className="absolute left-0 top-1/2 -translate-y-1/2 z-10 bg-white/95 backdrop-blur-sm p-3 rounded-full shadow-xl border border-slate-100 opacity-0 group-hover:opacity-100 transition-all hover:bg-purple-50 -ml-4"
                        >
                            <ChevronLeft className="w-5 h-5 text-slate-700" />
                        </button>
                    )}

                    {/* Products Row */}
                    <div
                        ref={scrollRef}
                        className="flex gap-5 overflow-x-auto pb-4 scroll-smooth snap-x snap-mandatory hide-scrollbar"
                        style={{ scrollbarWidth: 'none', msOverflowStyle: 'none' }}
                    >
                        {displayProducts.map((product, index) => (
                            <ProductCard
                                key={product.id || product.product_id || index}
                                product={product}
                                badge={badge}
                                onClick={product.__onClick}
                                onAddToCart={product.__onAddToCart}
                            />
                        ))}
                    </div>

                    {/* Right Scroll Button */}
                    {canScrollRight && (
                        <button
                            onClick={() => scroll('right')}
                            className="absolute right-0 top-1/2 -translate-y-1/2 z-10 bg-white/95 backdrop-blur-sm p-3 rounded-full shadow-xl border border-slate-100 opacity-0 group-hover:opacity-100 transition-all hover:bg-purple-50 -mr-4"
                        >
                            <ChevronRight className="w-5 h-5 text-slate-700" />
                        </button>
                    )}
                </div>
            )}
        </section>
    );
};



// Suggestion Pill
const SuggestionPill = ({ text, onClick }) => (
    <button
        onClick={onClick}
        className="px-4 py-2 bg-white/10 hover:bg-white/20 border border-white/20 rounded-full text-white text-sm backdrop-blur-sm transition-all hover:scale-105"
    >
        {text}
    </button>
);

// Main Component
export default function AIShoppingAssistant() {
    const [query, setQuery] = useState('');
    const [loading, setLoading] = useState(false);
    const [aiState, setAiState] = useState({
        headline: '',
        message: '',
        products: [],
        tags: []
    });
    // NOTE: Do not pass a client-provided user_id to /ai/search.
    // We rely on the Clerk JWT (Authorization header) so backend logs analytics
    // consistently against the authenticated user.
    useLocation();

    const suggestions = [
        "Summer wedding guest",
        "Minimalist home office",
        "Hiking gear for beginners",
        "Date night outfit"
    ];

    const [error, setError] = useState(null);

    const handleSearch = async (searchQuery) => {
        if (!searchQuery.trim()) return;
        setQuery(searchQuery);
        setLoading(true);
        setError(null);

        try {
            const result = await apiService.search.query(searchQuery, 'en');
            const tags = result.refinement_suggestions?.slice(0, 4).map(r => r.text) || ['Trending', 'Top Rated', 'Best Value'];

            setAiState({
                headline: result.headline,
                message: result.personalized_message || result.headline,
                products: result.results || result.products || [],
                tags: tags
            });

            // Notify other pages/tabs (Dashboard) to refresh analytics immediately.
            try {
                const bc = new BroadcastChannel('analytics');
                bc.postMessage({ type: 'search', ts: Date.now(), query: searchQuery });
                bc.close();
            } catch {
                // ignore
            }
        } catch (e) {
            console.error("Search error:", e);
            setError("Unable to complete search. Please try again later.");
        } finally {
            setLoading(false);
        }
    };

    const trackClick = async (product) => {
        try {
            await apiService.analytics.trackEvent({
                event_type: 'click',
                query,
                product_id: product.product_id || product.id || null,
            });
        } catch {
            // best-effort
        }
    };

    const trackAddToCart = async (product) => {
        try {
            await apiService.analytics.trackEvent({
                event_type: 'add_to_cart',
                query,
                product_id: product.product_id || product.id || null,
            });
        } catch {
            // best-effort
        }
    };

    return (
        <div className="min-h-screen bg-slate-50 font-sans pb-24">
            {/* Header Section */}
            <div className="bg-gradient-to-r from-purple-600 via-indigo-600 to-purple-700 pt-12 pb-24 px-4 text-center relative overflow-hidden">
                <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-20"></div>
                <div className="absolute top-0 right-0 w-96 h-96 bg-white/10 rounded-full blur-3xl -mr-48 -mt-48"></div>
                <div className="absolute bottom-0 left-0 w-64 h-64 bg-indigo-400/20 rounded-full blur-3xl -ml-32 mb-12"></div>

                <div className="relative z-10 max-w-4xl mx-auto">
                    <div className="flex items-center justify-center gap-2 mb-4 text-white/90">
                        <Sparkles className="w-6 h-6" />
                        <h1 className="text-3xl font-bold tracking-tight">AI Shopping Assistant</h1>
                    </div>
                    <p className="text-indigo-100 mb-8 max-w-2xl mx-auto text-lg font-light">
                        Your personal stylist and shopping expert. Tell me the occasion, mood, or style, and I'll curate the perfect collection.
                    </p>

                    {/* Search Input */}
                    <div className="bg-white p-2 rounded-2xl shadow-2xl shadow-purple-900/30 max-w-2xl mx-auto flex gap-2 relative z-20">
                        <input
                            type="text"
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleSearch(query)}
                            placeholder="Tell me what you're looking for..."
                            className="flex-1 px-6 py-4 text-slate-700 outline-none text-lg bg-transparent placeholder:text-slate-400"
                        />
                        <button
                            onClick={() => handleSearch(query)}
                            disabled={loading}
                            className="bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white px-6 rounded-xl transition-all disabled:opacity-70 flex items-center gap-2"
                        >
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
                        </button>
                    </div>

                    {/* Suggestions */}
                    <div className="mt-6 flex flex-wrap items-center justify-center gap-2 text-sm">
                        <span className="text-indigo-200 mr-2">Try asking:</span>
                        {suggestions.map((s, i) => (
                            <SuggestionPill key={i} text={s} onClick={() => handleSearch(s)} />
                        ))}
                    </div>
                </div>
            </div>

            <div className="max-w-7xl mx-auto px-4 -mt-12 relative z-20 space-y-8">

                {/* AI Results Banner */}
                {aiState.products.length > 0 && (
                    <div className="animate-in fade-in slide-in-from-bottom-4 duration-700">
                        <div className="bg-gradient-to-r from-purple-500 via-indigo-600 to-purple-600 rounded-3xl p-8 shadow-2xl text-white relative overflow-hidden mb-8">
                            <div className="absolute top-0 right-0 w-64 h-64 bg-white/10 rounded-full blur-3xl -mr-16 -mt-16"></div>
                            <div className="relative z-10 flex flex-col md:flex-row items-start gap-6">
                                <div className="p-3 bg-white/20 rounded-2xl backdrop-blur-sm">
                                    <Sparkles className="w-8 h-8 text-yellow-300" />
                                </div>
                                <div className="flex-1">
                                    <h2 className="text-2xl md:text-3xl font-bold mb-3 leading-tight">
                                        {aiState.headline}
                                    </h2>
                                    <p className="text-indigo-100 text-lg leading-relaxed max-w-3xl mb-4">
                                        {aiState.message}
                                    </p>
                                    <div className="flex flex-wrap gap-2">
                                        {aiState.tags.map((tag, i) => (
                                            <span key={i} className="bg-white/20 hover:bg-white/30 px-4 py-1.5 rounded-full text-xs font-semibold backdrop-blur-md transition-colors cursor-default">
                                                ★ {tag}
                                            </span>
                                        ))}
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* AI Recommendations Row */}
                        <HorizontalProductRow
                            title="AI Recommendations"
                            subtitle={`${aiState.products.length} personalized picks just for you`}
                            icon={Sparkles}
                            iconBg="bg-gradient-to-r from-purple-500 to-indigo-600"
                            products={aiState.products.map((p) => ({
                                ...p,
                                __onClick: () => trackClick(p),
                                __onAddToCart: () => trackAddToCart(p),
                            }))}
                            badge="AI Match"
                        />
                    </div>
                )}


            </div>

            {/* Custom CSS for hiding scrollbar */}
            <style jsx global>{`
                .hide-scrollbar::-webkit-scrollbar {
                    display: none;
                }
                .hide-scrollbar {
                    -ms-overflow-style: none;
                    scrollbar-width: none;
                }
            `}</style>
        </div>
    );
}
