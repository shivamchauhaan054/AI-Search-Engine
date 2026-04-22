# Complete Copy-Paste Prompt for Cursor

Copy the following prompt into Cursor to generate this complete SaaS platform project from scratch:

---

## Project Requirements: Multi-Tenant AI Shopping Assistant SaaS Platform

Create a fully functional SaaS-based platform with the following complete workflow and architecture:

### Core Workflow

**Step 1 - User Authentication:**
- Implement user authentication using Clerk
- Users authenticate using Google OAuth login
- After login, redirect users to Dashboard page
- From dashboard, users can navigate to Data Source section to upload dataset files in CSV or Excel format

**Step 2 - Personal User Database (Multi-Tenant Isolation):**
- When a user uploads a dataset:
  - System creates/uses unique user ID from Clerk authentication
  - Using this ID, system creates a personal database/collection/namespace for that user
  - All uploaded data is stored only inside that user's section
  - Only that user can access their data files
  - Full multi-tenant data isolation must be enforced

**Step 3 - Dataset Analysis & Product Registration:**
- After upload:
  - System reads and analyzes the dataset
  - Intelligently understands dataset structure with column mapping
  - Each row is treated as a product record
  - System automatically:
    - Validates the data
    - Saves each product into the user's database (MongoDB with merchant_id = user_id)
    - Generates vector embeddings for each product using OpenAI
    - Stores embeddings in Pinecone with user namespace (namespace = user_id)
    - Ready for semantic search

**Step 4 - LangGraph Smart Shopping AI Assistant:**
- Using the uploaded product data:
  - System creates a LangGraph-based AI assistant
  - Assistant works only with that user's data (namespace isolation)
  - Understands complex user queries using OpenAI
  - Acts like a fashion designer and personal product recommendation assistant
  - Returns correct product suggestions based on vector search + reasoning
  - Uses user namespace for all vector database queries

**Step 5 - SaaS Multi-User Behavior:**
- This is a SaaS product, so:
  - 100+ users may use the platform simultaneously
  - Each user gets:
    - Their own database isolation (MongoDB filtering by merchant_id)
    - Their own Pinecone namespace
    - Their own AI assistant (queries scoped to their namespace)
  - No user can access another user's data

### Technical Stack Requirements

**Backend (Python/FastAPI):**
- FastAPI framework
- Clerk JWT token verification for authentication
- MongoDB for product storage with multi-tenant isolation
- Pinecone for vector embeddings (with namespace per user)
- OpenAI API for:
  - Embedding generation
  - Intent interpretation
  - Natural language processing
- LangGraph for workflow orchestration
- Support for CSV/Excel file uploads
- Background tasks for async processing

**Frontend (React):**
- React 18 with Vite
- Clerk React SDK for authentication
- Tailwind CSS for styling
- React Router for navigation
- Axios/fetch for API calls
- Dashboard UI with:
  - Data source upload page
  - AI Assistant interface
  - Product management
  - Widget customization

### Key API Endpoints

1. `POST /products/upload` - Upload CSV/Excel, process and store products with user isolation
2. `POST /ai/search` - Semantic search using LangGraph (scoped to user namespace)
3. `GET /products` - List products (filtered by user)
4. `POST /products/sync` - Sync products to vector DB (with namespace)
5. `GET /health` - Health check

### Multi-Tenant Implementation Details

1. **Authentication:**
   - Clerk JWT tokens in Authorization header
   - Extract user_id from token payload
   - Use user_id as merchant_id throughout

2. **Database Isolation:**
   - MongoDB: Filter all queries by `merchant_id = user_id`
   - Product documents include `merchant_id` field
   - Users can only query/access their own products

3. **Vector DB Isolation:**
   - Pinecone namespaces: `namespace = user_id`
   - All vector operations (upsert, search, delete) use namespace
   - Search queries automatically scoped to user's namespace

4. **File Upload Flow:**
   ```
   User uploads CSV → Validate file → Parse CSV → 
   For each row:
     - Create product object with merchant_id = user_id
     - Save to MongoDB (with merchant_id filter)
   Background task:
     - Generate embeddings using OpenAI
     - Upsert to Pinecone with namespace = user_id
   ```

5. **Search Flow:**
   ```
   User queries → Extract user_id from token →
   LangGraph workflow:
     - Interpret intent (OpenAI)
     - Generate query embedding (OpenAI)
     - Search Pinecone (namespace = user_id)
     - Return only user's products
   ```

### Required Environment Variables

**Backend (.env):**
```
MONGODB_URI=mongodb+srv://...
MONGODB_DATABASE=ecommerce
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=...
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=products
CLERK_DOMAIN=your-app.clerk.accounts.dev
```

**Frontend (.env):**
```
VITE_API_BASE_URL=http://localhost:8000
VITE_CLERK_PUBLISHABLE_KEY=pk_test_...
```

### File Structure

```
project/
├── AI-Driven-Shopping-Engine/          # Backend
│   ├── ai_orchestrator_core/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── products.py        # Upload, list, sync endpoints
│   │   │       ├── search.py          # AI search endpoint
│   │   │       └── auth.py            # Auth endpoints
│   │   ├── auth/
│   │   │   ├── deps.py                # Clerk JWT verification
│   │   │   └── security.py            # Token verification logic
│   │   ├── services/
│   │   │   ├── vector_db.py           # Pinecone service with namespace support
│   │   │   └── llm_service.py         # OpenAI service
│   │   ├── workflows/
│   │   │   └── search_graph.py        # LangGraph workflow
│   │   ├── agents/
│   │   │   └── retriever.py           # Vector search agent (uses namespace)
│   │   └── config/
│   │       └── settings.py            # Environment config
│   ├── requirements.txt
│   └── .env.example
│
└── ai-engine-dashboard/                # Frontend
    ├── src/
    │   ├── components/
    │   │   ├── dashboard/
    │   │   │   └── UploadDataset.jsx  # File upload component
    │   │   └── assistant/
    │   │       └── AIShoppingAssistant.jsx
    │   ├── services/
    │   │   └── api.service.js         # API client
    │   └── App.jsx
    ├── package.json
    └── .env.example
```

### Implementation Requirements

1. **Clerk Integration:**
   - Backend: JWT verification using Clerk's JWKS endpoint
   - Frontend: ClerkProvider with Google OAuth
   - Extract user_id from token for all operations

2. **File Upload:**
   - Accept CSV and Excel files
   - Column mapping/auto-detection
   - Validate required fields (title, price)
   - Store with merchant_id = user_id
   - Trigger background embedding generation

3. **Vector Embeddings:**
   - Generate embeddings using OpenAI (text-embedding-3-small or similar)
   - Store in Pinecone with namespace = user_id
   - Batch processing for large datasets

4. **Search Implementation:**
   - LangGraph workflow with nodes:
     - Intent interpretation (OpenAI)
     - Vector retrieval (Pinecone with namespace)
     - Result ranking
   - All searches scoped to user namespace

5. **Error Handling:**
   - Proper error messages
   - Validation errors for uploads
   - Authentication errors
   - Vector DB errors

6. **Testing:**
   - Multi-user isolation testing
   - Upload and search flow
   - Namespace verification

### Example Use Case

1. User A (e-commerce store owner) signs up with Google
2. Uploads their product dataset (2000 products)
3. System processes and stores in MongoDB with merchant_id = user_A_id
4. System generates embeddings and stores in Pinecone namespace = user_A_id
5. User A can query "red summer dress" and gets results only from their 2000 products
6. User B signs up and uploads different products
7. User B's queries only return their products (namespace isolation)
8. User A and User B's data is completely isolated

### Deliverables

1. Complete backend API with all endpoints
2. Complete frontend dashboard
3. Multi-tenant isolation implementation
4. Environment configuration files
5. Setup documentation
6. README with architecture overview

Generate this complete project with all files, proper error handling, and production-ready code structure.

---

**End of Prompt**

Copy the above prompt into Cursor to generate the complete project from scratch.
