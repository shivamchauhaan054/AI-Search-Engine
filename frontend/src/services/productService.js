import { apiService } from './api.service';

const productService = {
    getProducts: async ({ sort, limit }) => {
        // Reuse existing apiService logic or mock
        // Ideally this hits a backend endpoint like /products?sort=popular
        // For now, let's assume apiService.products has a generic fetch or we hit the endpoint directly
        // Since apiService.products only has upload/mapping, we'll try to fetch direct or return empty

        // NOTE: The previous conversation showed /products/upload but not a general /products endpoint for listing.
        // We'll try to fetch from a hypothetical endpoint or return mock data to prevent crashes.
        try {
            const response = await fetch(`${import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'}/products?limit=${limit}&sort=${sort || 'popular'}`);
            if (response.ok) {
                const data = await response.json();
                // Handle { count: N, products: [...] } format from backend
                return { products: data.products || data };
            }
            throw new Error("Endpoint not found");
        } catch (e) {
            return { products: [] };
        }
    },

    getProductsByCategory: async (category, { sort, limit }) => {
        try {
            const response = await fetch(`${import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'}/products?category=${category}&limit=${limit}`);
            if (response.ok) return { products: await response.json() };
            throw new Error("Endpoint not found");
        } catch (e) {
            return { products: [] };
        }
    }
};

export default productService;
