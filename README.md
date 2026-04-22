# 🛍️ AI-Driven Shopping Engine - Complete Setup & Running Guide

A multi-tenant SaaS platform for AI-powered shopping assistants with semantic search, natural language processing, and real-time analytics.

## 📋 Table of Contents

- [Overview](#-overview)
- [Prerequisites](#-prerequisites)
- [Project Structure](#-project-structure)
- [Backend Setup (FastAPI)](#-backend-setup-fastapi)
- [Frontend Setup (React + Vite)](#-frontend-setup-react--vite)
- [Running the Project](#-running-the-project)
- [Configuration Guide](#-configuration-guide)
- [Troubleshooting](#-troubleshooting)
- [API Documentation](#-api-documentation)

---

## 🎯 Overview

This AI-Driven Shopping Engine is a complete SaaS platform that provides:

- **AI-Powered Search**: Semantic search using OpenAI embeddings and Pinecone vector database
- **Multi-Tenant Architecture**: Complete data isolation per user/merchant
- **Natural Language Processing**: Understanding customer queries using LangGraph and OpenAI
- **Real-Time Analytics**: Track searches, clicks, conversions, and user behavior
- **Widget Integration**: Embeddable shopping assistant for e-commerce websites
- **Hybrid Recommendations**: Combining collaborative and content-based filtering

### Technology Stack

**Backend:**
- Python 3.10+
- FastAPI (REST API framework)
- LangGraph (AI workflow orchestration)
- OpenAI (LLM and embeddings)
- Pinecone (Vector database)
- SQLite + MongoDB (Data persistence)
- Redis (Caching)

**Frontend:**
- React 18
- Vite (Build tool)
- TailwindCSS (Styling)
- Clerk (Authentication)
- Recharts (Analytics visualization)
- Axios (HTTP client)

---

## 📋 Prerequisites

Before you begin, ensure you have the following installed and accounts created:

### Required Software

1. **Python 3.10 or higher**
   - Download: https://www.python.org/downloads/
   - Verify: `python --version` or `python3 --version`

2. **Node.js 18 or higher**
   - Download: https://nodejs.org/
   - Verify: `node --version` (should show v18.x or higher)

3. **npm or yarn**
   - Comes with Node.js
   - Verify: `npm --version`

4. **Git** (Optional but recommended)
   - Download: https://git-scm.com/downloads

### Required API Keys & Accounts

You'll need to create accounts and obtain API keys from:

1. **OpenAI** (Required)
   - Sign up: https://platform.openai.com/
   - Get API key: https://platform.openai.com/api-keys
   - Add payment method (API usage requires billing)

2. **Pinecone** (Required)
   - Sign up: https://www.pinecone.io/
   - Free tier available
   - Create an index (instructions below)

3. **Clerk** (Required for authentication)
   - Sign up: https://clerk.com/
   - Free tier available
   - Get publishable key

4. **MongoDB Atlas** (Optional - uses SQLite by default)
   - Sign up: https://www.mongodb.com/cloud/atlas
   - Free tier available

---

## 📁 Project Structure

```
NewAIEngine/
├── backend/                      # FastAPI Backend
│   ├── ai_orchestrator_core/     # Core application code
│   │   ├── api/                  # API routes
│   │   ├── services/             # Business logic
│   │   ├── models/               # Data models
│   │   ├── agents/               # AI agents (LangGraph)
│   │   └── config/               # Configuration
│   ├── requirements.txt          # Python dependencies
│   └── products.db              # SQLite database (created on first run)
│
├── frontend/                     # React Frontend
│   ├── src/                      # Source code
│   │   ├── components/           # React components
│   │   ├── pages/                # Page components
│   │   └── services/             # API services
│   ├── package.json              # Node dependencies
│   └── .env.example              # Environment template
│
└── README.md                     # This file
```

---

## 🔧 Backend Setup (FastAPI)

### Step 1: Navigate to Backend Directory

```bash
cd backend
```

### Step 2: Create Python Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

### Step 3: Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Dependencies being installed:**
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `langgraph` - AI workflow orchestration
- `langchain` - LLM framework
- `openai` - OpenAI API client
- `pinecone` - Vector database client
- `sqlalchemy` - Database ORM
- `motor` - MongoDB async driver
- `redis` - Caching
- `pyjwt` - JWT authentication
- `pandas` - Data processing
- `sentence-transformers` - Text embeddings
- And more (see requirements.txt)

### Step 4: Configure Backend Environment

Create a `.env` file in the `backend` directory:

```bash
# In backend directory
# Windows
type nul > .env

# macOS/Linux
touch .env
```

Edit the `.env` file with the following configuration:

```env
# =============================================================================
# REQUIRED CONFIGURATION
# =============================================================================

# OpenAI API Configuration (REQUIRED)
OPENAI_API_KEY=sk-your-openai-api-key-here

# Pinecone Configuration (REQUIRED)
PINECONE_API_KEY=your-pinecone-api-key-here
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=products

# =============================================================================
# DATABASE CONFIGURATION
# =============================================================================

# SQLite (Default - no configuration needed)
# Database file will be created automatically at backend/products.db

# MongoDB (Optional - uncomment if you want to use MongoDB)
# MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/ecommerce?retryWrites=true&w=majority
# MONGODB_DATABASE=ecommerce

# =============================================================================
# SERVER CONFIGURATION
# =============================================================================

# Application Environment
APP_ENV=development
APP_DEBUG=true

# CORS Configuration (Frontend URL)
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# =============================================================================
# OPTIONAL CONFIGURATION
# =============================================================================

# Redis Cache (Optional - disables if not configured)
# REDIS_URL=redis://localhost:6379/0

# Logging
LOG_LEVEL=INFO
```

### Step 5: Create Pinecone Index

1. Go to [Pinecone Console](https://app.pinecone.io/)
2. Click **"Create Index"**
3. Configure:
   - **Index Name**: `products` (must match PINECONE_INDEX_NAME in .env)
   - **Dimensions**: `1536` (required for OpenAI text-embedding-ada-002)
   - **Metric**: `cosine`
   - **Cloud Provider**: AWS
   - **Region**: `us-east-1` (or your preferred region)
4. Click **"Create Index"**
5. Wait for index to be ready (usually 1-2 minutes)

### Step 6: Verify Backend Setup

Test the installation:

```bash
python -c "import fastapi; import openai; import pinecone; print('All imports successful!')"
```

---

## 🎨 Frontend Setup (React + Vite)

### Step 1: Navigate to Frontend Directory

Open a **NEW terminal window** (keep backend terminal open):

```bash
cd frontend
```

### Step 2: Install Node Dependencies

```bash
npm install
```

**Dependencies being installed:**
- `react` & `react-dom` - React framework
- `@clerk/clerk-react` - Authentication
- `axios` - HTTP client
- `react-router-dom` - Routing
- `recharts` - Charts for analytics
- `lucide-react` - Icons
- `tailwindcss` - CSS framework
- And more (see package.json)

### Step 3: Configure Frontend Environment

1. Copy the example environment file:

```bash
# Windows
copy .env.example .env

# macOS/Linux
cp .env.example .env
```

2. Edit `.env` file:

```env
# Backend API URL
VITE_API_BASE_URL=http://127.0.0.1:8000

# Clerk Authentication
VITE_CLERK_PUBLISHABLE_KEY=pk_test_your_clerk_publishable_key_here

# Optional: Analytics
# VITE_GA_TRACKING_ID=
```

### Step 4: Get Clerk Publishable Key

1. Go to [Clerk Dashboard](https://dashboard.clerk.com/)
2. Sign in or create a new account
3. Create a new application or select existing one
4. Go to **API Keys** section
5. Copy the **Publishable Key** (starts with `pk_test_`)
6. Paste it into your frontend `.env` file

### Step 5: Configure Clerk Authentication

1. In Clerk Dashboard, go to **User & Authentication → Social Connections**
2. Enable **Google OAuth**:
   - Click on **Google**
   - Toggle **Enable Google**
   - Use Clerk's default credentials or configure your own
3. Configure redirect URLs:
   - Add: `http://localhost:5173`
   - Add: `http://localhost:5173/*` (wildcard for all routes)

---

## 🚀 Running the Project

### Starting the Backend Server

1. **Activate virtual environment** (if not already activated):

```bash
# Windows PowerShell
.\venv\Scripts\Activate.ps1

# Windows CMD
venv\Scripts\activate.bat

# macOS/Linux
source venv/bin/activate
```

2. **Start the FastAPI server**:

```bash
uvicorn ai_orchestrator_core.api.main:app --reload --port 8000
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

3. **Verify backend is running**:
   - Open browser: http://localhost:8000
   - API docs: http://localhost:8000/docs
   - Health check: http://localhost:8000/health

### Starting the Frontend Server

1. **In a new terminal**, navigate to frontend directory:

```bash
cd frontend
```

2. **Start the development server**:

```bash
npm run dev
```

**Expected output:**
```
VITE v5.0.8  ready in 500 ms

➜  Local:   http://localhost:5173/
➜  Network: use --host to expose
➜  press h to show help
```

3. **Open the application**:
   - Visit: http://localhost:5173
   - You should see the Clerk login page

### First Time Setup Flow

1. **Sign Up/Login**:
   - Click "Sign up with Google" or create an account
   - Complete authentication

2. **Upload Products**:
   - Navigate to **Data Sources** or **Upload Dataset**
   - Upload a CSV file with your products
   - Required columns: `title` (or `name`), `price`
   - Optional: `description`, `category`, `image_url`, etc.

3. **Test AI Search**:
   - Go to **AI Assistant** page
   - Try queries like:
     - "red summer dress"
     - "running shoes under $100"
     - "wireless headphones"

4. **View Analytics**:
   - Navigate to **Dashboard** to see analytics
   - Track searches, clicks, and conversions

---

## ⚙️ Configuration Guide

### Backend Configuration Details

#### Database Options

**SQLite (Default)**:
- No configuration needed
- Database created automatically at `backend/products.db`
- Perfect for development and testing

**MongoDB (Optional)**:
1. Create MongoDB Atlas cluster
2. Get connection string
3. Add to `.env`:
```env
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/ecommerce
MONGODB_DATABASE=ecommerce
```

#### OpenAI Configuration

```env
OPENAI_API_KEY=sk-...           # Your API key
OPENAI_MODEL=gpt-4              # Model to use (optional)
OPENAI_EMBEDDING_MODEL=text-embedding-ada-002  # Embedding model (optional)
```

#### Pinecone Configuration

```env
PINECONE_API_KEY=...            # Your API key
PINECONE_ENVIRONMENT=us-east-1  # Your region
PINECONE_INDEX_NAME=products    # Index name (must match created index)
```

### Frontend Configuration Details

```env
# Must match backend URL
VITE_API_BASE_URL=http://127.0.0.1:8000

# From Clerk dashboard
VITE_CLERK_PUBLISHABLE_KEY=pk_test_...
```

---

## 🐛 Troubleshooting

### Backend Issues

#### 1. Port Already in Use

**Error**: `Address already in use`

**Solution**:
```bash
# Use a different port
uvicorn ai_orchestrator_core.api.main:app --reload --port 8001

# Update frontend .env:
VITE_API_BASE_URL=http://127.0.0.1:8001
```

#### 2. Module Not Found Errors

**Error**: `ModuleNotFoundError: No module named 'fastapi'`

**Solution**:
```bash
# Ensure virtual environment is activated
# Windows
.\venv\Scripts\Activate.ps1

# Reinstall dependencies
pip install -r requirements.txt
```

#### 3. OpenAI API Errors

**Error**: `AuthenticationError` or `RateLimitError`

**Solution**:
- Verify API key in `.env`
- Check OpenAI account has billing configured
- Verify API key permissions

#### 4. Pinecone Connection Errors

**Error**: `PineconeException` or `Index not found`

**Solution**:
- Verify API key is correct
- Check index name matches `.env` configuration
- Ensure index dimensions are `1536`
- Verify index is in "Ready" state

#### 5. Database Errors

**Error**: `Could not connect to MongoDB`

**Solution**:
- If using MongoDB, verify connection string
- Check IP whitelist in MongoDB Atlas
- For development, use SQLite (default)

### Frontend Issues

#### 1. Clerk Not Loading

**Error**: Blank page or authentication error

**Solution**:
- Verify `VITE_CLERK_PUBLISHABLE_KEY` in `.env`
- Restart dev server after changing `.env`
- Clear browser cache
- Check Clerk dashboard for application status

#### 2. API Connection Errors

**Error**: `Network Error` or `CORS error`

**Solution**:
- Verify backend is running on port 8000
- Check `VITE_API_BASE_URL` in `.env`
- Ensure CORS origins in backend `.env` include frontend URL
- Check browser console for detailed errors

#### 3. npm Install Failures

**Error**: Dependency resolution errors

**Solution**:
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm cache clean --force
npm install
```

#### 4. Build Errors

**Error**: Vite build failures

**Solution**:
- Check Node.js version (must be 18+)
- Update npm: `npm install -g npm@latest`
- Delete node_modules and reinstall

### Common Issues

#### Virtual Environment Not Activating

**Windows PowerShell Execution Policy Error**:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\venv\Scripts\Activate.ps1
```

#### Environment Variables Not Loading

- Ensure `.env` file is in the correct directory
- No spaces around `=` in `.env` files
- Restart servers after changing `.env`
- Check `.env` file encoding (should be UTF-8)

---

## 📚 API Documentation

Once the backend is running, access interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
  - Interactive API testing
  - Request/response schemas
  - Try out endpoints

- **ReDoc**: http://localhost:8000/redoc
  - Clean, readable documentation
  - Search functionality

### Key Endpoints

```
GET    /health                    - Health check
POST   /products/upload           - Upload product CSV/Excel
GET    /products                  - List products
POST   /ai/search                 - AI-powered product search
GET    /metrics/analytics         - Get analytics data
POST   /cart                      - Cart operations
GET    /orders                    - Order management
```

---

## 🔐 Security Notes

- **Never commit** `.env` files to version control
- Keep API keys secure and private
- Use environment variables for all secrets
- Clerk publishable key is safe for frontend (public)
- In production, use proper secret management (AWS Secrets Manager, etc.)

---

## 🚀 Next Steps

After successful setup:

1. **Customize the UI**: Modify frontend components in `frontend/src/components/`
2. **Add more products**: Upload larger datasets
3. **Configure analytics**: Set up Google Analytics (optional)
4. **Deploy to production**: See deployment guides for your platform
5. **Integrate widget**: Embed AI assistant in your e-commerce site

---

## 📞 Need Help?

If you encounter issues:

1. ✅ Check this README's troubleshooting section
2. ✅ Review API documentation at `/docs`
3. ✅ Check application logs in terminal
4. ✅ Verify all environment variables are set correctly
5. ✅ Ensure all API keys are valid and have proper permissions

---

## 📝 Development Tips

### Backend Development

```bash
# Run with auto-reload (for development)
uvicorn ai_orchestrator_core.api.main:app --reload

# Run with specific port
uvicorn ai_orchestrator_core.api.main:app --port 8001

# Run with host binding (for network access)
uvicorn ai_orchestrator_core.api.main:app --host 0.0.0.0
```

### Frontend Development

```bash
# Development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint code
npm run lint
```

---

**Happy Building! 🎉**

---

*Last Updated: January 2026*
