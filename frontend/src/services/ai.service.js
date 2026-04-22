import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

const aiService = {
    getOrInitSessionId: () => {
        let id = localStorage.getItem('session_id');
        if (!id) {
            id = 'sess_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('session_id', id);
        }
        return id;
    },

    searchIntent: async (query, sessionId, language = 'en') => {
        try {
            const response = await axios.post(`${API_BASE_URL}/ai/search`, {
                query,
                session_id: sessionId,
                language
            });
            return response;
        } catch (error) {
            // Fallback for demo if backend endpoint is missing
            console.warn("AI Search failed, using mock response", error);
            return {
                data: {
                    headline: "Results for " + query,
                    personalized_message: "Here are some top picks for you.",
                    intent: { semantic_terms: ["fashion", "style"] },
                    results: []
                }
            };
        }
    }
};

export default aiService;
