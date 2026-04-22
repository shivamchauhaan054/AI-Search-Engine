# Complete Setup Guide - AI-Driven Shopping Engine SaaS Platform

This guide will help you set up the complete multi-tenant SaaS platform for AI-powered shopping assistants.

## 📋 Prerequisites

Before starting, ensure you have:

- **Node.js** (v18 or higher) - [Download](https://nodejs.org/)
- **Python** (v3.10 or higher) - [Download](https://www.python.org/downloads/)
- **MongoDB Atlas Account** (free tier works) - [Sign up](https://www.mongodb.com/cloud/atlas)
- **Pinecone Account** (free tier works) - [Sign up](https://www.pinecone.io/)
- **OpenAI API Key** - [Get API Key](https://platform.openai.com/api-keys)
- **Clerk Account** (for authentication) - [Sign up](https://clerk.com/)
- **Git** (optional, for version control)

## 🚀 Step-by-Step Setup

### Step 1: Clone/Download the Project

```bash
# If using git
git clone <repository-url>
cd gusto-dash

# Or extract the project folder
```

### Step 2: Backend Setup (AI-Driven-Shopping-Engine)

#### 2.1 Navigate to Backend Directory

```bash
cd AI-Driven-Shopping-Engine
```

#### 2.2 Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

#### 2.3 Install Dependencies

```bash
pip install -e .
# Or if that doesn't work:
pip install -r requirements.txt
```

#### 2.4 Configure Environment Variables

1. Copy the example environment file:
   ```bash
   copy .env.example .env
   # Or on macOS/Linux:
   cp .env.example .env
   ```

2. Edit `.env` file with your credentials:

   **Required Variables:**

   ```env
   # MongoDB Atlas Connection
   MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/ecommerce?retryWrites=true&w=majority
   MONGODB_DATABASE=ecommerce

   # OpenAI API Key
   OPENAI_API_KEY=sk-your-openai-api-key-here

   # Pinecone API Key
   PINECONE_API_KEY=your-pinecone-api-key-here
   PINECONE_ENVIRONMENT=us-east-1
   PINECONE_INDEX_NAME=products

   # Clerk Domain (Update in code)
   # Also update: ai_orchestrator_core/auth/security.py
   # Change CLERK_DOMAIN = "your-clerk-domain.clerk.accounts.dev"
   ```

3. **Important:** Update Clerk domain in code:
   - Open `ai_orchestrator_core/auth/security.py`
   - Change `CLERK_DOMAIN = "just-python-72.clerk.accounts.dev"` to your Clerk domain
   - Format: `your-app-name.clerk.accounts.dev`

#### 2.5 Create Pinecone Index

1. Go to [Pinecone Dashboard](https://app.pinecone.io/)
2. Create a new index with these settings:
   - **Index Name:** `products` (or match your `.env` file)
   - **Dimensions:** `1536` (for OpenAI embeddings)
   - **Metric:** `cosine`
   - **Cloud:** Choose your preferred region (e.g., `us-east-1`)

#### 2.6 Start the Backend Server

```bash
uvicorn ai_orchestrator_core.api.main:app --reload --port 8000
```

The backend API will be available at: `http://localhost:8000`

Verify it's working:
- Open browser: `http://localhost:8000/health`
- API docs: `http://localhost:8000/docs`

### Step 3: Frontend Setup (ai-engine-dashboard)

#### 3.1 Navigate to Frontend Directory

Open a **new terminal** window:

```bash
cd ai-engine-dashboard
```

#### 3.2 Install Dependencies

```bash
npm install
```

#### 3.3 Configure Environment Variables

1. Copy the example environment file:
   ```bash
   copy .env.example .env
   # Or on macOS/Linux:
   cp .env.example .env
   ```

2. Edit `.env` file:

   ```env
   VITE_API_BASE_URL=http://127.0.0.1:8000
   VITE_CLERK_PUBLISHABLE_KEY=pk_test_your_clerk_publishable_key_here
   ```

3. Get Clerk Publishable Key:
   - Go to [Clerk Dashboard](https://dashboard.clerk.com/)
   - Select your application
   - Go to **API Keys** section
   - Copy the **Publishable Key** (starts with `pk_test_` or `pk_live_`)

#### 3.4 Configure Clerk Authentication

1. In Clerk Dashboard, go to **User & Authentication → Social Connections**
2. Enable **Google OAuth**:
   - Click on **Google**
   - Toggle **Enable Google**
   - Use Clerk's default credentials or add your own Google OAuth credentials

3. Configure Redirect URLs:
   - Add: `http://localhost:5173` (or your frontend URL)
   - Add: `http://localhost:5173/sso-callback` (for OAuth callback)

#### 3.5 Start the Frontend Server

```bash
npm run dev
```

The frontend will be available at: `http://localhost:5173` (or the port shown in terminal)

### Step 4: Verify Setup

1. **Backend Health Check:**
   - Visit: `http://localhost:8000/health`
   - Should return: `{"status": "healthy"}`

2. **Frontend Load:**
   - Visit: `http://localhost:5173`
   - Should show Clerk login page

3. **Test Authentication:**
   - Sign up/Sign in with Google
   - Should redirect to dashboard

## 📝 Usage Workflow

### For End Users (E-commerce Store Owners)

1. **Sign Up/Login:**
   - Visit the frontend URL
   - Sign up using Google OAuth
   - You'll be redirected to the dashboard

2. **Upload Product Dataset:**
   - Navigate to **Data Sources** or **Upload Dataset** page
   - Upload a CSV or Excel file with your products
   - Required columns: `title` (or `name`), `price`
   - Optional columns: `description`, `category`, `image_url`, `vendor`, etc.
   - The system will:
     - Validate and process your data
     - Save products to your personal database (isolated by user ID)
     - Generate vector embeddings
     - Store embeddings in Pinecone with your user namespace

3. **Use AI Shopping Assistant:**
   - Go to **AI Assistant** page
   - Type natural language queries (e.g., "red summer dress", "running shoes under $100")
   - Get AI-powered product recommendations from YOUR dataset only

4. **Embed in Your Website:**
   - Get widget code from **Widget Customization** page
   - Embed the AI shopping assistant in your e-commerce site
   - Your customers can search your products using natural language

## 🔧 Configuration Details

### MongoDB Setup

**For MongoDB Atlas (Recommended):**
1. Create account at [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Create a new cluster (free tier works)
3. Create a database user
4. Whitelist your IP address (or use `0.0.0.0/0` for development)
5. Get connection string:
   - Click **Connect** → **Connect your application**
   - Copy connection string
   - Replace `<password>` with your password
   - Update `MONGODB_URI` in `.env`

**For Local MongoDB:**
```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=ecommerce
```

### Pinecone Setup

1. Sign up at [Pinecone](https://www.pinecone.io/)
2. Create a new project
3. Create an index:
   - Name: `products` (or match your config)
   - Dimensions: `1536` (OpenAI embeddings)
   - Metric: `cosine`
4. Get API key from dashboard
5. Update `.env` with API key and environment

### Clerk Setup

1. Sign up at [Clerk](https://clerk.com/)
2. Create a new application
3. Enable Google OAuth:
   - Go to **User & Authentication → Social Connections**
   - Enable **Google**
4. Get API keys:
   - **Publishable Key:** For frontend (starts with `pk_test_`)
   - **Secret Key:** Not needed for this setup (backend uses JWT verification)
5. Update:
   - Frontend `.env`: Add `VITE_CLERK_PUBLISHABLE_KEY`
   - Backend `auth/security.py`: Update `CLERK_DOMAIN`

### OpenAI Setup

1. Create account at [OpenAI](https://platform.openai.com/)
2. Get API key from [API Keys page](https://platform.openai.com/api-keys)
3. Add billing method (required for API usage)
4. Update `OPENAI_API_KEY` in backend `.env`

## 🏗️ Architecture Overview

### Multi-Tenant Isolation

- **User Authentication:** Clerk JWT tokens
- **Database Isolation:** MongoDB with `merchant_id` = `user_id` filtering
- **Vector DB Isolation:** Pinecone namespaces (one namespace per user)
- **Data Flow:**
  ```
  User Uploads CSV
    → Products saved to MongoDB with merchant_id = user.id
    → Embeddings generated using OpenAI
    → Embeddings stored in Pinecone namespace = user.id
    → Search queries use namespace = user.id (only searches user's products)
  ```

### Key Components

1. **Backend (FastAPI):**
   - `/products/upload` - Upload and process CSV/Excel files
   - `/ai/search` - Semantic product search (uses LangGraph)
   - `/products` - Product management endpoints
   - Authentication middleware (Clerk JWT verification)

2. **Frontend (React + Vite):**
   - Clerk authentication integration
   - Dashboard for managing products
   - AI Assistant interface
   - Widget customization for embedding

3. **AI/ML Stack:**
   - **LangGraph:** Workflow orchestration for search
   - **OpenAI:** LLM for intent interpretation and embeddings
   - **Pinecone:** Vector database for semantic search
   - **MongoDB:** Product storage with multi-tenant isolation

## 🐛 Troubleshooting

### Backend Issues

**Port already in use:**
```bash
# Change port in command:
uvicorn ai_orchestrator_core.api.main:app --reload --port 8001
```

**MongoDB connection failed:**
- Check connection string format
- Verify IP whitelist in MongoDB Atlas
- Check username/password

**Pinecone connection failed:**
- Verify API key
- Check index name matches
- Verify index dimensions (1536)

**Clerk token verification failed:**
- Update `CLERK_DOMAIN` in `auth/security.py`
- Verify JWT token format

### Frontend Issues

**Clerk not loading:**
- Check `VITE_CLERK_PUBLISHABLE_KEY` in `.env`
- Restart dev server after changing `.env`
- Clear browser cache

**API requests failing:**
- Verify backend is running on port 8000
- Check `VITE_API_BASE_URL` in `.env`
- Check browser console for CORS errors
- Verify authentication token is being sent

**Upload fails:**
- Check file format (CSV or Excel)
- Verify file has required columns (`title` or `name`)
- Check backend logs for error details

## 📚 API Documentation

Once backend is running, visit:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

## 🔒 Security Notes

- Never commit `.env` files to version control
- Use environment variables for all secrets
- Clerk publishable key is safe for frontend (public)
- MongoDB and Pinecone credentials are sensitive
- In production, use secure secret management

## 🚀 Production Deployment

For production deployment:

1. **Backend:**
   - Use production-grade ASGI server (Gunicorn + Uvicorn)
   - Set `APP_ENV=production`
   - Use production MongoDB and Pinecone
   - Configure proper CORS origins
   - Use environment variable management (AWS Secrets Manager, etc.)

2. **Frontend:**
   - Build: `npm run build`
   - Serve with Nginx or similar
   - Update `VITE_CLERK_PUBLISHABLE_KEY` to production key
   - Update `VITE_API_BASE_URL` to production API URL

3. **Database:**
   - Use MongoDB Atlas production cluster
   - Configure backups
   - Set up monitoring

4. **Vector DB:**
   - Use Pinecone production environment
   - Monitor index size and performance

## 📞 Support

For issues or questions:
1. Check troubleshooting section
2. Review API documentation at `/docs`
3. Check application logs
4. Verify all environment variables are set correctly

---

**Happy Building! 🎉**
