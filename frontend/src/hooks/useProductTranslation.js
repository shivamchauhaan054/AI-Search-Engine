import { useMemo } from 'react';

// Mock translation hook that returns products as-is
export const useProductTranslation = (products) => {
    return useMemo(() => products, [products]);
};
