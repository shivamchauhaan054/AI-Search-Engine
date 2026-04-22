import React, { useState } from 'react';
import { SignIn, SignUp } from '@clerk/clerk-react';
import logo from '../../assets/logo.png';

const AuthFlow = () => {
  const [isSignUp, setIsSignUp] = useState(true);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-8">
        <div className="text-center mb-8">
          <div className="flex justify-center mb-4">
            <img src={logo} alt="Logo" className="w-16 h-16 object-contain" />
          </div>
          <h1 className="text-3xl font-bold text-slate-900">AI Search Engine</h1>
          <p className="text-slate-600 mt-2">
            {isSignUp ? 'Create your merchant account' : 'Sign in to your account'}
          </p>
        </div>

        <div className="flex justify-center mb-6">
          {isSignUp ? (
            <SignUp 
              routing="virtual"
              signInUrl="#sign-in"
              // Enable all authentication methods
              appearance={{
                elements: {
                  rootBox: "mx-auto w-full",
                  card: "shadow-none",
                  headerTitle: "hidden",
                  headerSubtitle: "hidden",
                  // Google OAuth button styling
                  socialButtonsBlockButton: "bg-slate-100 hover:bg-slate-200 text-slate-900 border border-slate-300",
                  socialButtonsBlockButtonText: "font-medium",
                  // Form styling
                  formButtonPrimary: "bg-blue-600 hover:bg-blue-700 text-white",
                  formFieldInput: "border-slate-300 focus:border-blue-500 focus:ring-blue-500",
                  formFieldLabel: "text-slate-700 font-medium",
                  footerActionLink: "text-blue-600 hover:text-blue-700 font-medium",
                  identityPreviewText: "text-slate-700",
                  identityPreviewEditButton: "text-blue-600 hover:text-blue-700",
                  // Password confirmation field
                  formFieldInputShowPasswordButton: "text-slate-600 hover:text-slate-800",
                  formFieldInputShowPasswordIcon: "text-slate-600"
                }
              }}
              // Enable email/password and OTP
              fallbackRedirectUrl="/"
              signInFallbackRedirectUrl="/"
            />
          ) : (
            <SignIn 
              routing="virtual"
              signUpUrl="#sign-up"
              // Force email/password authentication
              forceRedirectUrl="/"
              appearance={{
                elements: {
                  rootBox: "mx-auto w-full",
                  card: "shadow-none",
                  headerTitle: "hidden",
                  headerSubtitle: "hidden",
                  // Google OAuth button styling
                  socialButtonsBlockButton: "bg-slate-100 hover:bg-slate-200 text-slate-900 border border-slate-300",
                  socialButtonsBlockButtonText: "font-medium",
                  // Form styling
                  formButtonPrimary: "bg-blue-600 hover:bg-blue-700 text-white",
                  formFieldInput: "border-slate-300 focus:border-blue-500 focus:ring-blue-500",
                  formFieldLabel: "text-slate-700 font-medium",
                  footerActionLink: "text-blue-600 hover:text-blue-700 font-medium",
                  identityPreviewText: "text-slate-700",
                  identityPreviewEditButton: "text-blue-600 hover:text-blue-700",
                  // OTP input styling
                  otpCodeFieldInput: "border-slate-300 focus:border-blue-500 focus:ring-blue-500",
                  formFieldInputShowPasswordButton: "text-slate-600 hover:text-slate-800",
                  formFieldInputShowPasswordIcon: "text-slate-600",
                  // Error message styling
                  formFieldErrorText: "text-red-600 text-sm",
                  alertText: "text-red-600"
                }
              }}
              // Enable email/password authentication
              // If email/password don't match, Clerk will show error automatically
              fallbackRedirectUrl="/"
              signUpFallbackRedirectUrl="/"
            />
          )}
        </div>

        <div className="text-center mt-4">
          <button
            type="button"
            onClick={() => setIsSignUp(!isSignUp)}
            className="text-blue-600 hover:underline font-medium text-sm"
          >
            {isSignUp ? 'Already have an account? Sign in' : "Don't have an account? Sign up"}
          </button>
        </div>
      </div>
    </div>
  );
};

export default AuthFlow;
