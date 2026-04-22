import React from 'react';
import { Store, Copy, Download, Trash2, Plus, Check, Eye } from 'lucide-react';
import { useDarkMode } from '../../context/DarkModeContext';

const AccountSettings = () => {
  const { darkMode } = useDarkMode();
  const teamMembers = [
    { name: 'John Doe', email: 'john@store.com', role: 'Owner', avatar: 'JD' },
    { name: 'Jane Smith', email: 'jane@store.com', role: 'Admin', avatar: 'JS' },
    { name: 'Mike Johnson', email: 'mike@store.com', role: 'Viewer', avatar: 'MJ' }
  ];

  return (
    <div className={`p-8 min-h-screen transition-colors duration-500 ${darkMode ? 'bg-[#0B1020]' : ''}`}>
      <div className="mb-6">
        <h1 className={`text-3xl font-bold mb-2 ${darkMode ? 'text-white' : 'text-slate-900'}`}>Account Settings</h1>
        <p className={`${darkMode ? 'text-slate-300' : 'text-slate-600'}`}>Manage your account and preferences</p>
      </div>

      <div className="grid gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h3 className="font-bold text-lg mb-4 text-slate-900">Store Information</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Store Name
              </label>
              <input
                defaultValue="My Awesome Store"
                className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Store URL
              </label>
              <input
                defaultValue="https://mystore.com"
                className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Store Logo
              </label>
              <div className="flex items-center gap-4">
                <div className="w-20 h-20 rounded-xl bg-slate-100 flex items-center justify-center border-2 border-slate-200">
                  <Store className="w-10 h-10 text-slate-400" />
                </div>
                <div>
                  <button className="px-4 py-2 border border-slate-300 rounded-lg font-semibold hover:bg-slate-50 transition-colors mb-2">
                    Change Logo
                  </button>
                  <p className="text-xs text-slate-500">PNG, JPG up to 2MB</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h3 className="font-bold text-lg mb-4 text-slate-900">Account Details</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Email
              </label>
              <input
                defaultValue="john@store.com"
                className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Phone
              </label>
              <input
                defaultValue="+1 (555) 000-0000"
                className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Password
              </label>
              <button className="px-4 py-2 border border-slate-300 rounded-lg text-sm font-semibold hover:bg-slate-50 transition-colors">
                Change Password
              </button>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h3 className="font-bold text-lg mb-4 text-slate-900">Team Members</h3>
          <div className="space-y-3 mb-4">
            {teamMembers.map((member, i) => (
              <div key={i} className="flex items-center justify-between p-4 border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center font-bold text-white text-sm shadow-md">
                    {member.avatar}
                  </div>
                  <div>
                    <p className="font-semibold text-sm text-slate-900">{member.name}</p>
                    <p className="text-xs text-slate-600">{member.email}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="px-3 py-1 bg-slate-100 text-slate-700 rounded-full text-xs font-semibold">
                    {member.role}
                  </span>
                  {i > 0 && (
                    <button className="p-2 hover:bg-slate-100 rounded-lg transition-colors text-red-600 hover:text-red-700">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
          <button className="px-4 py-2 border-2 border-blue-600 text-blue-600 rounded-lg font-semibold hover:bg-blue-50 transition-colors flex items-center gap-2">
            <Plus className="w-4 h-4" />
            Invite Team Member
          </button>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h3 className="font-bold text-lg mb-4 text-slate-900">Plan & Billing</h3>
          <div className="flex items-center justify-between p-4 bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200 rounded-lg mb-4">
            <div>
              <p className="font-bold text-lg text-slate-900">Premium Plan</p>
              <p className="text-sm text-slate-600">$99/month • Unlimited searches • Priority support</p>
            </div>
            <button className="px-6 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition-colors shadow-md hover:shadow-lg">
              Manage
            </button>
          </div>
          <div className="space-y-3 mb-4">
            <div className="flex justify-between text-sm p-3 bg-slate-50 rounded-lg">
              <span className="text-slate-600">Next billing date</span>
              <span className="font-semibold text-slate-900">February 8, 2026</span>
            </div>
            <div className="flex justify-between text-sm p-3 bg-slate-50 rounded-lg">
              <span className="text-slate-600">Payment method</span>
              <div className="flex items-center gap-2">
                <span className="font-semibold text-slate-900">Visa •••• 4242</span>
                <button className="text-blue-600 text-xs font-semibold hover:text-blue-700">Update</button>
              </div>
            </div>
            <div className="flex justify-between text-sm p-3 bg-slate-50 rounded-lg">
              <span className="text-slate-600">Billing history</span>
              <button className="text-blue-600 text-xs font-semibold hover:text-blue-700 flex items-center gap-1">
                <Download className="w-3 h-3" />
                View Invoices
              </button>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <h3 className="font-bold text-lg mb-4 text-slate-900">API Access</h3>
          <p className="text-sm text-slate-600 mb-4">Use these credentials to integrate with your backend</p>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                API Key
              </label>
              <div className="flex gap-2">
                <input
                  readOnly
                  value="sk_live_***********************************"
                  className="flex-1 px-4 py-3 border border-slate-300 rounded-lg bg-slate-50 font-mono text-sm"
                />
                <button className="px-4 py-3 border border-slate-300 rounded-lg hover:bg-slate-50 transition-colors flex items-center gap-2">
                  <Copy className="w-4 h-4" />
                  Copy
                </button>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Webhook URL
              </label>
              <input
                placeholder="https://your-domain.com/webhook"
                className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
              />
              <p className="text-xs text-slate-500 mt-1">Receive real-time updates for search events</p>
            </div>
            <div className="flex gap-3">
              <button className="text-sm text-red-600 font-semibold hover:text-red-700 transition-colors">
                Regenerate API Key
              </button>
              <button className="text-sm text-blue-600 font-semibold hover:text-blue-700 transition-colors">
                View Documentation
              </button>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-red-200 p-6 shadow-sm">
          <h3 className="font-bold text-lg mb-4 text-red-600">Danger Zone</h3>
          <div className="space-y-3">
            <div className="flex items-center justify-between p-4 border-2 border-red-200 rounded-lg bg-red-50">
              <div>
                <p className="font-semibold text-sm text-slate-900">Export Your Data</p>
                <p className="text-xs text-slate-600 mt-0.5">Download all your search logs and analytics</p>
              </div>
              <button className="px-4 py-2 border border-red-300 text-red-700 rounded-lg font-semibold hover:bg-red-100 transition-colors flex items-center gap-2">
                <Download className="w-4 h-4" />
                Export Data
              </button>
            </div>
            <div className="flex items-center justify-between p-4 border-2 border-red-200 rounded-lg bg-red-50">
              <div>
                <p className="font-semibold text-sm text-slate-900">Delete Account</p>
                <p className="text-xs text-slate-600 mt-0.5">Permanently delete your account and all data</p>
              </div>
              <button className="px-4 py-2 bg-red-600 text-white rounded-lg font-semibold hover:bg-red-700 transition-colors shadow-md hover:shadow-lg">
                Delete Account
              </button>
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-3 pt-4">
          <button className="px-6 py-3 border border-slate-300 text-slate-700 rounded-lg font-semibold hover:bg-slate-50 transition-colors">
            Cancel
          </button>
          <button className="px-6 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition-colors shadow-md hover:shadow-lg flex items-center gap-2">
            <Check className="w-4 h-4" />
            Save Changes
          </button>
        </div>
      </div>
    </div>
  );
};

export default AccountSettings;
