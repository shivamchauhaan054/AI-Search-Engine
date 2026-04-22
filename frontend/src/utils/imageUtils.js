export const getImageUrl = (url) => {
    if (!url) return '/placeholder-product.jpg';
    if (url.startsWith('http')) return url;
    return url;
};
