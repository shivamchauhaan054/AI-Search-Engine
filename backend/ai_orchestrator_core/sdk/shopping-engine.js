/**
 * AI Shopping Engine - Client-Side Interceptor & SDK
 *
 * Lightweight JavaScript SDK for integrating the AI-Driven Shopping Engine
 * into any e-commerce storefront. Provides:
 * - Search bar interception
 * - API client with streaming support
 * - Event-based result handling
 * - Cookie-less session management
 *
 * @version 1.0.0
 * @license MIT
 */

(function (global, factory) {
  typeof exports === 'object' && typeof module !== 'undefined'
    ? module.exports = factory()
    : typeof define === 'function' && define.amd
    ? define(factory)
    : (global = global || self, global.ShoppingEngine = factory());
})(this, function () {
  'use strict';

  // ==========================================================================
  // Configuration
  // ==========================================================================

  const DEFAULT_CONFIG = {
    apiBaseUrl: '/api',
    searchEndpoint: '/search',
    streamEndpoint: '/search/stream',
    debounceMs: 300,
    minQueryLength: 2,
    maxResults: 20,
    enableStreaming: true,
    sessionStorageKey: 'ai_shopping_session',
  };

  // ==========================================================================
  // Utility Functions
  // ==========================================================================

  /**
   * Generate a unique session ID
   */
  function generateSessionId() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
      const r = (Math.random() * 16) | 0;
      const v = c === 'x' ? r : (r & 0x3) | 0x8;
      return v.toString(16);
    });
  }

  /**
   * Debounce function calls
   */
  function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }

  /**
   * Custom event emitter
   */
  class EventEmitter {
    constructor() {
      this.events = {};
    }

    on(event, callback) {
      if (!this.events[event]) {
        this.events[event] = [];
      }
      this.events[event].push(callback);
      return this;
    }

    off(event, callback) {
      if (!this.events[event]) return this;
      this.events[event] = this.events[event].filter((cb) => cb !== callback);
      return this;
    }

    emit(event, data) {
      if (!this.events[event]) return;
      this.events[event].forEach((callback) => callback(data));
    }
  }

  // ==========================================================================
  // API Client
  // ==========================================================================

  class APIClient {
    constructor(config) {
      this.config = config;
      this.sessionId = this.getOrCreateSessionId();
    }

    getOrCreateSessionId() {
      try {
        let sessionId = sessionStorage.getItem(this.config.sessionStorageKey);
        if (!sessionId) {
          sessionId = generateSessionId();
          sessionStorage.setItem(this.config.sessionStorageKey, sessionId);
        }
        return sessionId;
      } catch (e) {
        // Fallback for environments without sessionStorage
        return generateSessionId();
      }
    }

    async search(query, options = {}) {
      const url = `${this.config.apiBaseUrl}${this.config.searchEndpoint}`;

      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query,
          session_id: this.sessionId,
          ...options,
        }),
      });

      if (!response.ok) {
        throw new Error(`Search failed: ${response.statusText}`);
      }

      return response.json();
    }

    searchStream(query, onEvent) {
      const url = `${this.config.apiBaseUrl}${this.config.streamEndpoint}?query=${encodeURIComponent(query)}&session_id=${this.sessionId}`;

      const eventSource = new EventSource(url);

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          onEvent('message', data);
        } catch (e) {
          onEvent('error', { error: 'Failed to parse event data' });
        }
      };

      eventSource.addEventListener('node_start', (event) => {
        onEvent('node_start', JSON.parse(event.data));
      });

      eventSource.addEventListener('node_end', (event) => {
        onEvent('node_end', JSON.parse(event.data));
      });

      eventSource.addEventListener('error', (event) => {
        onEvent('error', { error: 'Stream error' });
        eventSource.close();
      });

      // Return close function
      return () => eventSource.close();
    }

    async getSuggestions(query) {
      const url = `${this.config.apiBaseUrl}${this.config.searchEndpoint}/suggestions?query=${encodeURIComponent(query)}`;

      const response = await fetch(url);

      if (!response.ok) {
        return { suggestions: [] };
      }

      return response.json();
    }
  }

  // ==========================================================================
  // Search Interceptor
  // ==========================================================================

  class SearchInterceptor {
    constructor(engine, selector) {
      this.engine = engine;
      this.selector = selector;
      this.searchInputs = [];
      this.debouncedSearch = debounce(
        this.handleSearch.bind(this),
        engine.config.debounceMs
      );

      this.init();
    }

    init() {
      // Find and attach to search inputs
      const inputs = document.querySelectorAll(this.selector);
      inputs.forEach((input) => this.attachToInput(input));

      // Observe for dynamically added inputs
      this.observeDOM();
    }

    attachToInput(input) {
      if (this.searchInputs.includes(input)) return;

      this.searchInputs.push(input);

      // Override form submission
      const form = input.closest('form');
      if (form) {
        form.addEventListener('submit', (e) => {
          e.preventDefault();
          this.handleSearch(input.value);
        });
      }

      // Listen for input changes
      input.addEventListener('input', (e) => {
        this.debouncedSearch(e.target.value);
      });

      // Listen for Enter key
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          this.handleSearch(input.value);
        }
      });
    }

    observeDOM() {
      const observer = new MutationObserver((mutations) => {
        mutations.forEach((mutation) => {
          mutation.addedNodes.forEach((node) => {
            if (node.nodeType === 1) {
              // Element node
              if (node.matches && node.matches(this.selector)) {
                this.attachToInput(node);
              }
              const inputs = node.querySelectorAll?.(this.selector);
              inputs?.forEach((input) => this.attachToInput(input));
            }
          });
        });
      });

      observer.observe(document.body, {
        childList: true,
        subtree: true,
      });
    }

    async handleSearch(query) {
      if (!query || query.length < this.engine.config.minQueryLength) {
        return;
      }

      this.engine.emit('search:start', { query });

      try {
        if (this.engine.config.enableStreaming) {
          await this.streamSearch(query);
        } else {
          const results = await this.engine.api.search(query);
          this.engine.emit('search:complete', results);
        }
      } catch (error) {
        this.engine.emit('search:error', { query, error: error.message });
      }
    }

    async streamSearch(query) {
      const closeStream = this.engine.api.searchStream(query, (eventType, data) => {
        switch (eventType) {
          case 'node_start':
            this.engine.emit('search:progress', {
              node: data.node,
              status: 'started',
            });
            break;

          case 'node_end':
            this.engine.emit('search:progress', {
              node: data.node,
              status: 'completed',
              message: data.progress_message,
            });
            break;

          case 'message':
            if (data.type === 'results') {
              this.engine.emit('search:complete', data);
            }
            break;

          case 'error':
            this.engine.emit('search:error', data);
            break;
        }
      });

      // Store close function for cleanup
      this._closeStream = closeStream;
    }

    destroy() {
      if (this._closeStream) {
        this._closeStream();
      }
    }
  }

  // ==========================================================================
  // Main Shopping Engine Class
  // ==========================================================================

  class ShoppingEngine extends EventEmitter {
    constructor(options = {}) {
      super();

      this.config = { ...DEFAULT_CONFIG, ...options };
      this.api = new APIClient(this.config);
      this.interceptor = null;
      this.isInitialized = false;
    }

    /**
     * Initialize the shopping engine with a search input selector
     * @param {string} searchSelector - CSS selector for search input(s)
     */
    init(searchSelector = 'input[type="search"], .search-input') {
      if (this.isInitialized) {
        console.warn('ShoppingEngine is already initialized');
        return this;
      }

      this.interceptor = new SearchInterceptor(this, searchSelector);
      this.isInitialized = true;

      this.emit('engine:ready', { sessionId: this.api.sessionId });

      return this;
    }

    /**
     * Perform a manual search
     * @param {string} query - Search query
     * @param {object} options - Additional options
     */
    async search(query, options = {}) {
      this.emit('search:start', { query });

      try {
        const results = await this.api.search(query, options);
        this.emit('search:complete', results);
        return results;
      } catch (error) {
        this.emit('search:error', { query, error: error.message });
        throw error;
      }
    }

    /**
     * Get search suggestions for autocomplete
     * @param {string} query - Partial query
     */
    async getSuggestions(query) {
      return this.api.getSuggestions(query);
    }

    /**
     * Apply a refinement action
     * @param {string} action - Refinement action
     * @param {object} parameters - Action parameters
     */
    async refine(originalQuery, action, parameters = {}) {
      const url = `${this.config.apiBaseUrl}${this.config.searchEndpoint}/refine`;

      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          original_query: originalQuery,
          refinement_action: action,
          parameters,
          session_id: this.api.sessionId,
        }),
      });

      if (!response.ok) {
        throw new Error(`Refinement failed: ${response.statusText}`);
      }

      const results = await response.json();
      this.emit('search:complete', results);
      return results;
    }

    /**
     * Clean up and destroy the engine
     */
    destroy() {
      if (this.interceptor) {
        this.interceptor.destroy();
      }
      this.events = {};
      this.isInitialized = false;
    }
  }

  // ==========================================================================
  // Export
  // ==========================================================================

  return ShoppingEngine;
});
