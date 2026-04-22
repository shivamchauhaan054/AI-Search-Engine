import React, { useState, useEffect } from 'react';
import Layout from './components/common/Layout';
import DashboardHome from './components/dashboard/DashboardHome';
import DataSources from './components/data-sources/DataSources';
import SearchConfig from './components/search-config/SearchConfig';

import AccountSettings from './components/settings/AccountSettings';
import WidgetCustomization from './components/widget-customization/WidgetCustomization';
import AIShoppingAssistant from './components/assistant/AIShoppingAssistant';
import UploadDataset from './components/dashboard/UploadDataset';
import { LanguageProvider } from './context/LanguageContext';
import { DarkModeProvider } from './context/DarkModeContext';
import { CartProvider } from './context/CartContext';
import { WishlistProvider } from './context/WishlistContext';
import { GlobalStateProvider } from './context/GlobalStateContext';
import { Toaster } from 'react-hot-toast';
import { SignedIn, SignedOut, SignIn, useAuth, useUser } from '@clerk/clerk-react';
import { apiService, setTokenProvider } from './services/api.service';
import AuthFlow from './components/auth/AuthFlow';

const AppContent = () => {
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [isFullScreen, setIsFullScreen] = useState(false);
  /* const { getToken, signOut } = useAuth();
  const { user } = useUser(); */
  // const getToken = async () => 'mock-token';
  // const signOut = () => window.location.reload();
  // const user = { id: 'mock-merchant-id', primaryEmailAddress: { emailAddress: 'mock@example.com' } };

  const { getToken, signOut } = useAuth();
  const { user } = useUser();

  // If the backend rejects our token (401), sign out cleanly instead of letting
  // low-level API code hard-reload the browser (which can cause infinite loops).
  useEffect(() => {
    const onUnauthorized = () => {
      try {
        localStorage.removeItem('authToken');
        localStorage.removeItem('merchantId');
        localStorage.removeItem('userEmail');
      } catch {
        // ignore
      }
      signOut();
    };
    window.addEventListener('api:unauthorized', onUnauthorized);
    return () => window.removeEventListener('api:unauthorized', onUnauthorized);
  }, [signOut]);

  // Inject token provider immediately during render to avoid race conditions with child components
  setTokenProvider(async () => {
    return await getToken();
  });

  // Sync Token for existing API service
  useEffect(() => {

    const syncToken = async () => {
      try {
        const token = await getToken();
        if (token) {
          localStorage.setItem('authToken', token);
        }
        if (user) {
          localStorage.setItem('merchantId', user.id);
          localStorage.setItem('userEmail', user.primaryEmailAddress?.emailAddress);
        }
      } catch (e) {
        console.error("Failed to sync token", e);
      }
    };
    syncToken();
  }, [getToken, user]);

  if (isFullScreen) {
    return (
      <DarkModeProvider>
        <LanguageProvider>
          <CartProvider>
            <WishlistProvider>
              <Toaster position="top-right" />
              {currentPage === 'widget' && <WidgetCustomization setIsFullScreen={setIsFullScreen} isFullScreen={isFullScreen} />}
            </WishlistProvider>
          </CartProvider>
        </LanguageProvider>
      </DarkModeProvider>
    );
  }

  return (
    <DarkModeProvider>
      <LanguageProvider>
        <GlobalStateProvider>
          <CartProvider>
            <WishlistProvider>
              <Toaster position="top-right" />
              <Layout
                currentPage={currentPage}
                setCurrentPage={setCurrentPage}
                onLogout={() => {
                  localStorage.removeItem('authToken');
                  localStorage.removeItem('merchantId');
                  localStorage.removeItem('userEmail');
                  signOut();
                }}
              >
                {currentPage === 'dashboard' && <DashboardHome setCurrentPage={setCurrentPage} />}
                {currentPage === 'data' && <DataSources setCurrentPage={setCurrentPage} />}
                {currentPage === 'search' && <SearchConfig setCurrentPage={setCurrentPage} />}
                {currentPage === 'assistant' && <AIShoppingAssistant />}
                {currentPage === 'upload' && <UploadDataset setCurrentPage={setCurrentPage} />}
                {currentPage === 'widget' && <WidgetCustomization setIsFullScreen={setIsFullScreen} isFullScreen={isFullScreen} />}

                {currentPage === 'settings' && <AccountSettings />}
              </Layout>
            </WishlistProvider>
          </CartProvider>
        </GlobalStateProvider>
      </LanguageProvider>
    </DarkModeProvider>
  );
};



const App = () => {
  const { isSignedIn, isLoaded, getToken } = useAuth();
  const { user } = useUser();

  // Inject token provider immediately
  setTokenProvider(async () => {
    return await getToken();
  });

  // Sync user data with MongoDB when user signs in
  useEffect(() => {
    if (isSignedIn && user) {
      (async () => {
        try {
          // Avoid calling protected backend endpoints until we actually have a token.
          // In dev/StrictMode, effects can run twice and token availability can be momentary.
          const token = await getToken();
          if (!token) return;

          await apiService.auth.syncUser(user.id, {
            email: user.primaryEmailAddress?.emailAddress,
            phoneNumber: user.primaryPhoneNumber?.phoneNumber,
            firstName: user.firstName,
            lastName: user.lastName,
            imageUrl: user.imageUrl
          });
        } catch (error) {
          // Best-effort: don't break the signed-in UX if user sync fails.
          console.error('Failed to sync user:', error);
        }
      })();
    }
  }, [isSignedIn, user]);

  if (!isLoaded) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900 flex items-center justify-center">
        <div className="text-white text-xl">Loading...</div>
      </div>
    );
  }

  if (!isSignedIn) {
    return <AuthFlow />;
  }

  return <AppContent />;
};

export default App;
