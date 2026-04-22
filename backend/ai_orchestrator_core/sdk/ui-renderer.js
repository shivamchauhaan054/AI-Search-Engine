/**
 * AI Shopping Engine - UI Renderer
 *
 * Provides UI components for rendering search results, loading states,
 * and refinement suggestions. Works with the Shopping Engine SDK.
 *
 * @version 1.0.0
 * @license MIT
 */

(function (global, factory) {
    typeof exports === 'object' && typeof module !== 'undefined'
        ? module.exports = factory()
        : typeof define === 'function' && define.amd
            ? define(factory)
            : (global = global || self, global.ShoppingEngineUI = factory());
})(this, function () {
    'use strict';

    // ==========================================================================
    // Default Styles
    // ==========================================================================

    const DEFAULT_STYLES = `
    .ai-search-container {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
    }

    .ai-search-headline {
      font-size: 1.5rem;
      font-weight: 600;
      margin-bottom: 1rem;
      color: #1a1a2e;
    }

    .ai-search-progress {
      padding: 1rem;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      border-radius: 8px;
      color: white;
      margin-bottom: 1rem;
    }

    .ai-search-progress-step {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      margin-bottom: 0.5rem;
    }

    .ai-search-progress-step.active {
      font-weight: 600;
    }

    .ai-search-progress-step.completed::before {
      content: '✓';
      color: #4ade80;
    }

    .ai-search-progress-step.active::before {
      content: '⟳';
      animation: spin 1s linear infinite;
    }

    @keyframes spin {
      from { transform: rotate(0deg); }
      to { transform: rotate(360deg); }
    }

    .ai-product-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
      gap: 1.5rem;
    }

    .ai-product-card {
      background: white;
      border-radius: 12px;
      overflow: hidden;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
      transition: transform 0.2s, box-shadow 0.2s;
    }

    .ai-product-card:hover {
      transform: translateY(-4px);
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
    }

    .ai-product-image {
      width: 100%;
      height: 200px;
      object-fit: cover;
      background: #f3f4f6;
    }

    .ai-product-content {
      padding: 1rem;
    }

    .ai-product-title {
      font-weight: 600;
      font-size: 1rem;
      color: #1a1a2e;
      margin-bottom: 0.5rem;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .ai-product-price {
      font-size: 1.25rem;
      font-weight: 700;
      color: #667eea;
    }

    .ai-product-meta {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 0.5rem;
    }

    .ai-product-category {
      font-size: 0.75rem;
      text-transform: uppercase;
      color: #6b7280;
      letter-spacing: 0.05em;
    }

    .ai-product-stock {
      font-size: 0.75rem;
      padding: 0.25rem 0.5rem;
      border-radius: 9999px;
    }

    .ai-product-stock.in-stock {
      background: #d1fae5;
      color: #065f46;
    }

    .ai-product-stock.low-stock {
      background: #fef3c7;
      color: #92400e;
    }

    .ai-product-stock.out-of-stock {
      background: #fee2e2;
      color: #991b1b;
    }

    .ai-product-score {
      position: absolute;
      top: 0.5rem;
      right: 0.5rem;
      background: rgba(0, 0, 0, 0.7);
      color: white;
      font-size: 0.75rem;
      padding: 0.25rem 0.5rem;
      border-radius: 4px;
    }

    .ai-refinement-container {
      margin-top: 1.5rem;
      padding: 1rem;
      background: #f8fafc;
      border-radius: 8px;
    }

    .ai-refinement-title {
      font-weight: 600;
      color: #475569;
      margin-bottom: 0.75rem;
    }

    .ai-refinement-suggestions {
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
    }

    .ai-refinement-btn {
      padding: 0.5rem 1rem;
      background: white;
      border: 1px solid #e2e8f0;
      border-radius: 9999px;
      cursor: pointer;
      font-size: 0.875rem;
      transition: all 0.2s;
    }

    .ai-refinement-btn:hover {
      background: #667eea;
      color: white;
      border-color: #667eea;
    }

    .ai-loading-skeleton {
      background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
      background-size: 200% 100%;
      animation: shimmer 1.5s infinite;
      border-radius: 8px;
    }

    @keyframes shimmer {
      0% { background-position: -200% 0; }
      100% { background-position: 200% 0; }
    }

    .ai-no-results {
      text-align: center;
      padding: 3rem;
      color: #6b7280;
    }

    .ai-no-results-icon {
      font-size: 3rem;
      margin-bottom: 1rem;
    }
  `;

    // ==========================================================================
    // UI Renderer Class
    // ==========================================================================

    class ShoppingEngineUI {
        constructor(engine, options = {}) {
            this.engine = engine;
            this.container = null;
            this.options = {
                containerId: 'ai-search-results',
                showScores: false,
                showProgress: true,
                currency: 'USD',
                ...options,
            };

            this.injectStyles();
            this.bindEvents();
        }

        /**
         * Inject default styles into the page
         */
        injectStyles() {
            if (document.getElementById('ai-shopping-engine-styles')) return;

            const style = document.createElement('style');
            style.id = 'ai-shopping-engine-styles';
            style.textContent = DEFAULT_STYLES;
            document.head.appendChild(style);
        }

        /**
         * Bind to engine events
         */
        bindEvents() {
            this.engine.on('search:start', (data) => this.renderLoading(data));
            this.engine.on('search:progress', (data) => this.updateProgress(data));
            this.engine.on('search:complete', (data) => this.renderResults(data));
            this.engine.on('search:error', (data) => this.renderError(data));
        }

        /**
         * Get or create the results container
         */
        getContainer() {
            if (!this.container) {
                this.container = document.getElementById(this.options.containerId);
                if (!this.container) {
                    this.container = document.createElement('div');
                    this.container.id = this.options.containerId;
                    this.container.className = 'ai-search-container';
                }
            }
            return this.container;
        }

        /**
         * Render loading state
         */
        renderLoading(data) {
            const container = this.getContainer();

            container.innerHTML = `
        <div class="ai-search-progress">
          <div class="ai-search-progress-step active" id="progress-interpret">
            Understanding your search...
          </div>
          <div class="ai-search-progress-step" id="progress-search">
            Finding matching products
          </div>
          <div class="ai-search-progress-step" id="progress-validate">
            Checking availability
          </div>
        </div>
        <div class="ai-product-grid">
          ${this.renderSkeletons(6)}
        </div>
      `;
        }

        /**
         * Render loading skeletons
         */
        renderSkeletons(count) {
            return Array(count)
                .fill(0)
                .map(
                    () => `
          <div class="ai-product-card">
            <div class="ai-loading-skeleton" style="height: 200px;"></div>
            <div class="ai-product-content">
              <div class="ai-loading-skeleton" style="height: 20px; margin-bottom: 8px;"></div>
              <div class="ai-loading-skeleton" style="height: 16px; width: 60%;"></div>
            </div>
          </div>
        `
                )
                .join('');
        }

        /**
         * Update progress indicator
         */
        updateProgress(data) {
            const stepMap = {
                intent_interpreter: 'progress-interpret',
                retriever: 'progress-search',
                inventory_validator: 'progress-validate',
            };

            const elementId = stepMap[data.node];
            if (!elementId) return;

            const element = document.getElementById(elementId);
            if (!element) return;

            if (data.status === 'completed') {
                element.classList.remove('active');
                element.classList.add('completed');
                if (data.message) {
                    element.textContent = data.message;
                }
            }

            // Activate next step
            const steps = ['progress-interpret', 'progress-search', 'progress-validate'];
            const currentIndex = steps.indexOf(elementId);
            if (currentIndex < steps.length - 1 && data.status === 'completed') {
                const nextElement = document.getElementById(steps[currentIndex + 1]);
                if (nextElement) {
                    nextElement.classList.add('active');
                }
            }
        }

        /**
         * Render search results
         */
        renderResults(data) {
            const container = this.getContainer();

            if (!data.results || data.results.length === 0) {
                container.innerHTML = this.renderNoResults(data);
                return;
            }

            const headline = data.headline || `Found ${data.result_count} results`;
            const products = data.results.map((r) => this.renderProductCard(r)).join('');
            const refinements = this.renderRefinements(data.refinement_suggestions);

            container.innerHTML = `
        <h2 class="ai-search-headline">${this.escapeHtml(headline)}</h2>
        <div class="ai-product-grid">
          ${products}
        </div>
        ${refinements}
      `;

            // Bind refinement clicks
            this.bindRefinementClicks(data.query);
        }

        /**
         * Render individual product card
         */
        renderProductCard(result) {
            const stockClass = result.in_stock
                ? result.quantity < 10
                    ? 'low-stock'
                    : 'in-stock'
                : 'out-of-stock';

            const stockText = result.in_stock
                ? result.quantity < 10
                    ? `Only ${result.quantity} left`
                    : 'In Stock'
                : 'Out of Stock';

            const price = new Intl.NumberFormat('en-US', {
                style: 'currency',
                currency: result.currency || this.options.currency,
            }).format(result.price);

            return `
        <div class="ai-product-card" data-product-id="${result.product_id}">
          <div style="position: relative;">
            ${result.image_url
                    ? `<img class="ai-product-image" src="${result.image_url}" alt="${this.escapeHtml(result.title)}" loading="lazy" />`
                    : `<div class="ai-product-image"></div>`
                }
            ${this.options.showScores
                    ? `<span class="ai-product-score">${Math.round(result.relevance_score * 100)}%</span>`
                    : ''
                }
          </div>
          <div class="ai-product-content">
            <h3 class="ai-product-title">${this.escapeHtml(result.title)}</h3>
            <p class="ai-product-price">${price}</p>
            <div class="ai-product-meta">
              <span class="ai-product-category">${this.escapeHtml(result.category)}</span>
              <span class="ai-product-stock ${stockClass}">${stockText}</span>
            </div>
          </div>
        </div>
      `;
        }

        /**
         * Render refinement suggestions
         */
        renderRefinements(suggestions) {
            if (!suggestions || suggestions.length === 0) return '';

            const buttons = suggestions
                .map(
                    (s) => `
          <button class="ai-refinement-btn" data-action="${s.action}" data-params='${JSON.stringify(s.parameters || {})}'>
            ${this.escapeHtml(s.text)}
          </button>
        `
                )
                .join('');

            return `
        <div class="ai-refinement-container">
          <div class="ai-refinement-title">Try these suggestions:</div>
          <div class="ai-refinement-suggestions">
            ${buttons}
          </div>
        </div>
      `;
        }

        /**
         * Bind refinement button clicks
         */
        bindRefinementClicks(originalQuery) {
            const buttons = this.getContainer().querySelectorAll('.ai-refinement-btn');
            buttons.forEach((btn) => {
                btn.addEventListener('click', () => {
                    const action = btn.dataset.action;
                    const params = JSON.parse(btn.dataset.params || '{}');
                    this.engine.refine(originalQuery, action, params);
                });
            });
        }

        /**
         * Render no results state
         */
        renderNoResults(data) {
            return `
        <div class="ai-no-results">
          <div class="ai-no-results-icon">🔍</div>
          <h3>No products found</h3>
          <p>We couldn't find any products matching "${this.escapeHtml(data.query)}".</p>
          <p>Try adjusting your search or browse our categories.</p>
        </div>
        ${this.renderRefinements(data.refinement_suggestions)}
      `;
        }

        /**
         * Render error state
         */
        renderError(data) {
            const container = this.getContainer();
            container.innerHTML = `
        <div class="ai-no-results">
          <div class="ai-no-results-icon">⚠️</div>
          <h3>Something went wrong</h3>
          <p>${this.escapeHtml(data.error)}</p>
          <p>Please try again.</p>
        </div>
      `;
        }

        /**
         * Escape HTML to prevent XSS
         */
        escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text || '';
            return div.innerHTML;
        }

        /**
         * Mount the UI to a specific element
         */
        mount(selector) {
            const target = document.querySelector(selector);
            if (target) {
                this.container = document.createElement('div');
                this.container.id = this.options.containerId;
                this.container.className = 'ai-search-container';
                target.appendChild(this.container);
            }
            return this;
        }
    }

    return ShoppingEngineUI;
});
