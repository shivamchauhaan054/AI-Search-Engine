# AI Search Pro - Project Structure

## Folder Structure

```
ai-dashboard-folder/
├── src/
│   ├── components/
│   │   ├── analytics/
│   │   │   └── Analytics.jsx
│   │   ├── auth/
│   │   │   └── AuthFlow.jsx
│   │   ├── common/
│   │   │   ├── Header.jsx
│   │   │   ├── Layout.jsx
│   │   │   └── Sidebar.jsx
│   │   ├── dashboard/
│   │   │   └── DashboardHome.jsx
│   │   ├── data-sources/
│   │   │   ├── DataSources.jsx
│   │   │   └── tabs/
│   │   │       ├── IntegrationsTab.jsx
│   │   │       ├── MappingTab.jsx
│   │   │       ├── OverviewTab.jsx
│   │   │       └── UploadTab.jsx
│   │   ├── search-config/
│   │   │   └── SearchConfig.jsx
│   │   └── settings/
│   │       └── AccountSettings.jsx
│   ├── App.jsx
│   ├── main.jsx
│   └── index.css
├── index.html
├── package.json
├── vite.config.js
├── tailwind.config.js
├── postcss.config.js
└── README.md
```

## Component Overview

### 1. **Authentication Flow** (`components/auth/`)
- `AuthFlow.jsx` - Complete signup flow with OTP verification and store setup

### 2. **Common Components** (`components/common/`)
- `Layout.jsx` - Main layout wrapper with sidebar and header
- `Sidebar.jsx` - Navigation sidebar
- `Header.jsx` - Top header with search and actions

### 3. **Dashboard** (`components/dashboard/`)
- `DashboardHome.jsx` - Main dashboard with stats, charts, and recent queries

### 4. **Data Sources** (`components/data-sources/`)
- `DataSources.jsx` - Main container with tabs
- `tabs/OverviewTab.jsx` - Overview of all data sources
- `tabs/UploadTab.jsx` - File upload interface
- `tabs/MappingTab.jsx` - Column mapping configuration
- `tabs/IntegrationsTab.jsx` - E-commerce platform integrations

### 5. **Search Configuration** (`components/search-config/`)
- `SearchConfig.jsx` - Domain, SEO, persona, and behavior settings

### 6. **Analytics** (`components/analytics/`)
- `Analytics.jsx` - Performance metrics, trends, and insights

### 7. **Account Settings** (`components/settings/`)
- `AccountSettings.jsx` - Store info, team, billing, and API access

## Getting Started

1. Install dependencies:
```bash
npm install
```

2. Start development server:
```bash
npm run dev
```

3. Build for production:
```bash
npm run build
```

## Features

✅ Professional UI with Tailwind CSS
✅ Responsive design
✅ Component-based architecture
✅ Smooth transitions and hover effects
✅ Form validation ready
✅ API integration points clearly marked
✅ Clean, maintainable code structure

## Notes

- All components are ready for backend integration
- State management can be enhanced with Context API or Redux as needed
- Form submissions and API calls need to be wired up to your backend
- Authentication state is currently hardcoded - connect to your auth system
