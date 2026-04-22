# AI-Driven Shopping Engine

A production-ready, multi-agent e-commerce search system powered by **LangGraph**, **Gemini 1.5 Flash**, and vector databases for semantic product discovery.

## ✨ Features

- 🤖 **Multi-Agent Architecture** - Specialized agents for intent interpretation, retrieval, validation, and refinement
- 🔄 **LangGraph Orchestration** - Stateful workflows with conditional edges and error recovery
- 🧠 **Gemini 1.5 Flash** - Natural language understanding and semantic expansion
- 🔍 **Vector Search** - Pinecone/OpenSearch integration for semantic similarity
- ⚡ **<400ms Latency Target** - Redis caching and optimized pipelines
- 🛒 **E-commerce Adapters** - Shopify GraphQL and custom REST API support
- 📡 **Streaming API** - Server-Sent Events for real-time search progress
- 🍪 **Cookie-less** - Session state without persistent tracking

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    LangGraph Search Flow                     │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────────┐ │
│  │   Intent     │   │   Vector     │   │    Inventory     │ │
│  │ Interpreter  │──▶│   Retriever  │──▶│    Validator     │ │
│  │   (Gemini)   │   │  (Pinecone)  │   │   (Shopify)      │ │
│  └──────────────┘   └──────────────┘   └────────┬─────────┘ │
│                                                  │           │
│                                         sparse?  │           │
│                                            ▼     ▼           │
│                                   ┌──────────────────┐       │
│                                   │    Refinement    │       │
│                                   │ (Anti-Zero-Search)│       │
│                                   └──────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
ai_orchestrator_core/
├── agents/                  # LangGraph node definitions
│   ├── interpreter.py       # Natural language intent parsing
│   ├── retriever.py         # Vector DB semantic search
│   ├── validator.py         # Real-time stock/price check
│   └── refinement.py        # Anti-Zero-Search logic
├── workflows/               # LangGraph orchestration
│   ├── search_graph.py      # Main search state machine
│   └── tagging_graph.py     # Batch AI semantic tagging
├── adapters/                # E-commerce connectors
│   ├── shopify_adapter.py   # Shopify GraphQL API
│   └── unified_adapter.py   # REST API for W2/Custom
├── services/                # Infrastructure services
│   ├── llm_service.py       # Gemini 1.5 Flash client
│   ├── vector_db.py         # Pinecone abstraction
│   └── cache_service.py     # Redis caching layer
├── schemas/                 # Pydantic models
│   └── state_schema.py      # GraphState & data models
├── api/                     # FastAPI endpoints
│   └── routes/              # Search, Products, Health
├── sdk/                     # Frontend integration
│   ├── shopping-engine.js   # Client-side SDK
│   └── ui-renderer.js       # UI components
└── utils/                   # Logging & retry utilities
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Redis (optional, for caching)
- Google Cloud API key (for Gemini)
- Pinecone API key (optional, uses mock by default)

### Installation

```bash
# Clone the repository
cd ECommerceAI

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
```

### Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your API keys
# Required: GOOGLE_API_KEY
# Optional: PINECONE_API_KEY, REDIS_URL, SHOPIFY_*
```

### Run the API Server

```bash
# Development mode
uvicorn ai_orchestrator_core.api.main:app --reload --port 8000

# Production mode
uvicorn ai_orchestrator_core.api.main:app --host 0.0.0.0 --port 8000
```

### Test the API

```bash
# Health check
curl http://localhost:8000/health

# Semantic search
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "outdoor wedding guest dress"}'

# Streaming search (SSE)
curl http://localhost:8000/search/stream?query=summer+shoes
```

## 🔌 Frontend Integration

### Using the SDK

```html
<script src="/sdk/shopping-engine.js"></script>
<script src="/sdk/ui-renderer.js"></script>

<script>
  // Initialize the shopping engine
  const engine = new ShoppingEngine({
    apiBaseUrl: 'http://localhost:8000',
    enableStreaming: true,
  });

  // Attach UI renderer
  const ui = new ShoppingEngineUI(engine);
  ui.mount('#search-results');

  // Initialize with search inputs
  engine.init('input[type="search"]');

  // Or search programmatically
  engine.search('elegant summer dress').then(results => {
    console.log(results);
  });
</script>
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=ai_orchestrator_core --cov-report=html

# Run specific test file
pytest tests/test_search_graph.py -v
```

## 📊 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/ready` | Readiness with dependency checks |
| POST | `/search` | Execute semantic search |
| GET | `/search/stream` | Streaming search (SSE) |
| POST | `/search/refine` | Refine previous search |
| GET | `/products` | List products |
| GET | `/products/{id}` | Get product details |
| POST | `/products/tag` | AI tag single product |
| POST | `/products/tag/batch` | Batch AI tagging |
| POST | `/products/sync` | Sync to vector DB |

## ⚙️ Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Gemini API key | Required |
| `GEMINI_MODEL` | Model name | `gemini-1.5-flash` |
| `PINECONE_API_KEY` | Pinecone API key | Mock mode |
| `REDIS_URL` | Redis connection | Mock mode |
| `SHOPIFY_STORE_DOMAIN` | Shopify store | Mock adapter |
| `SHOPIFY_ADMIN_API_TOKEN` | Shopify token | Mock adapter |
| `CACHE_TTL_SECONDS` | Cache TTL | 3600 |
| `TARGET_LATENCY_MS` | Target latency | 400 |

## 🛠️ Development

### Adding a New Agent

1. Create agent file in `agents/`
2. Define async node function
3. Register in `workflows/search_graph.py`
4. Add tests in `tests/`

### Adding a New Adapter

1. Extend `BaseAdapter` in `adapters/`
2. Implement required methods
3. Update factory in `base_adapter.py`
4. Add configuration in `settings.py`

## 📄 License

MIT License - See LICENSE file for details.
