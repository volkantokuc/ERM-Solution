import React, { useState, useEffect, createContext, useContext } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext();

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));

  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
    }
  }, [token]);

  const login = async (email, password) => {
    try {
      const response = await axios.post(`${API}/auth/login`, { email, password });
      const { access_token, user: userData } = response.data;
      setToken(access_token);
      setUser(userData);
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      return true;
    } catch (error) {
      console.error('Login failed:', error);
      return false;
    }
  };

  const azureLogin = async (azureToken) => {
    try {
      const response = await axios.post(`${API}/auth/azure-login`, { azure_token: azureToken });
      const { access_token, user: userData } = response.data;
      setToken(access_token);
      setUser(userData);
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      return true;
    } catch (error) {
      console.error('Azure login failed:', error);
      return false;
    }
  };

  const register = async (email, password, full_name, role = 'read_only') => {
    try {
      await axios.post(`${API}/auth/register`, { email, password, full_name, role });
      return await login(email, password);
    } catch (error) {
      console.error('Registration failed:', error);
      return false;
    }
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
  };

  return (
    <AuthContext.Provider value={{ user, token, login, azureLogin, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

// Login Component
const Login = ({ onToggle }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [systemStatus, setSystemStatus] = useState(null);
  const { login, azureLogin } = useAuth();

  useEffect(() => {
    // Get system status to show available features
    const fetchSystemStatus = async () => {
      try {
        const response = await axios.get(`${API}/system/status`);
        setSystemStatus(response.data);
      } catch (error) {
        console.error('Failed to fetch system status:', error);
      }
    };
    fetchSystemStatus();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    const success = await login(email, password);
    if (!success) {
      alert('Login failed. Please check your credentials.');
    }
    setLoading(false);
  };

  const handleAzureLogin = async () => {
    setLoading(true);
    // Mock Azure AD login - in production, use MSAL
    const mockAzureToken = "mock-azure-token-replace-with-real-msal-token";
    const success = await azureLogin(mockAzureToken);
    if (!success) {
      alert('Azure login failed. Please try again.');
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center px-4">
      <div className="max-w-md w-full bg-white rounded-xl shadow-lg p-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">ERM System</h1>
          <p className="text-gray-600">Enterprise Risk Management</p>
          {systemStatus && (
            <div className="mt-3 text-xs">
              <span className="text-green-600">v{systemStatus.version}</span>
              {systemStatus.features.email_notifications && (
                <span className="ml-2 bg-blue-100 text-blue-800 px-2 py-1 rounded">📧 Email</span>
              )}
              {systemStatus.features.azure_ad_integration && (
                <span className="ml-1 bg-purple-100 text-purple-800 px-2 py-1 rounded">🔐 Azure AD</span>
              )}
            </div>
          )}
        </div>
        
        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
          
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        {/* Azure AD Login Option */}
        {systemStatus?.features.azure_ad_integration && (
          <div className="mt-4">
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-gray-300" />
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-2 bg-white text-gray-500">Or</span>
              </div>
            </div>
            
            <button
              onClick={handleAzureLogin}
              disabled={loading}
              className="mt-4 w-full bg-purple-600 text-white py-2 px-4 rounded-lg hover:bg-purple-700 focus:ring-2 focus:ring-purple-500 focus:ring-offset-2 disabled:opacity-50 flex items-center justify-center"
            >
              <span className="mr-2">🔐</span>
              {loading ? 'Connecting...' : 'Sign in with Azure AD'}
            </button>
          </div>
        )}
        
        <div className="mt-6 text-center">
          <button
            onClick={onToggle}
            className="text-blue-600 hover:text-blue-800 text-sm"
          >
            Don't have an account? Register here
          </button>
        </div>
      </div>
    </div>
  );
};

// Register Component
const Register = ({ onToggle }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [role, setRole] = useState('read_only');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    const success = await register(email, password, fullName, role);
    if (!success) {
      alert('Registration failed. Please try again.');
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center px-4">
      <div className="max-w-md w-full bg-white rounded-xl shadow-lg p-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Register</h1>
          <p className="text-gray-600">Create your ERM account</p>
        </div>
        
        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Role</label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="read_only">Read Only</option>
              <option value="risk_owner">Risk Owner</option>
              <option value="reviewer">Reviewer</option>
              <option value="admin">Admin</option>
            </select>
          </div>
          
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50"
          >
            {loading ? 'Creating account...' : 'Register'}
          </button>
        </form>
        
        <div className="mt-6 text-center">
          <button
            onClick={onToggle}
            className="text-blue-600 hover:text-blue-800 text-sm"
          >
            Already have an account? Sign in here
          </button>
        </div>
      </div>
    </div>
  );
};

// Navigation Component
const Navigation = ({ currentPage, setCurrentPage }) => {
  const { logout, user } = useAuth();

  const navItems = [
    { id: 'dashboard', name: 'Dashboard', icon: '📊' },
    { id: 'risks', name: 'Risk Register', icon: '⚠️' },
    { id: 'appetite', name: 'Risk Appetite', icon: '🎯' },
    { id: 'actions', name: 'Actions', icon: '✅' },
    { id: 'notifications', name: 'Notifications', icon: '🔔' },
    { id: 'settings', name: 'Settings', icon: '⚙️' }
  ];

  return (
    <header className="bg-white shadow-sm border-b border-gray-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-8">
            <h1 className="text-2xl font-bold text-gray-900">ERM System</h1>
            <nav className="flex space-x-4">
              {navItems.map((item) => (
                <button
                  key={item.id}
                  onClick={() => setCurrentPage(item.id)}
                  className={`px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    currentPage === item.id
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                  }`}
                >
                  <span className="mr-2">{item.icon}</span>
                  {item.name}
                </button>
              ))}
            </nav>
          </div>
          <div className="flex items-center space-x-4">
            <span className="text-sm text-gray-600">Welcome, {user?.full_name}</span>
            <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded-full">
              {user?.role?.replace('_', ' ')}
            </span>
            {user?.azure_id && (
              <span className="text-xs bg-purple-100 text-purple-800 px-2 py-1 rounded-full">
                Azure AD
              </span>
            )}
            <button
              onClick={logout}
              className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 text-sm"
            >
              Logout
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};

// Email Notification Test Component
const NotificationTest = () => {
  const [email, setEmail] = useState('');
  const [notificationType, setNotificationType] = useState('risk_created');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');

  const handleSendTest = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage('');

    try {
      const response = await axios.post(`${API}/notifications/test-email`, {
        recipient_email: email,
        notification_type: notificationType
      });
      
      setMessage({
        type: 'success',
        text: response.data.message
      });
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.detail || 'Failed to send test email'
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <h3 className="text-lg font-semibold mb-4">📧 Test Email Notifications</h3>
      
      <form onSubmit={handleSendTest} className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Recipient Email
          </label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            placeholder="test@example.com"
            required
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Notification Type
          </label>
          <select
            value={notificationType}
            onChange={(e) => setNotificationType(e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="risk_created">🚨 Risk Created</option>
            <option value="action_due">⏰ Action Due Soon</option>
            <option value="action_overdue">🚨 Action Overdue</option>
            <option value="action_completed">✅ Action Completed</option>
          </select>
        </div>
        
        <button
          type="submit"
          disabled={loading}
          className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 disabled:opacity-50"
        >
          {loading ? 'Sending...' : 'Send Test Email'}
        </button>
      </form>
      
      {message && (
        <div className={`mt-4 p-3 rounded-lg ${
          message.type === 'success' 
            ? 'bg-green-100 text-green-800 border border-green-200' 
            : 'bg-red-100 text-red-800 border border-red-200'
        }`}>
          {message.text}
        </div>
      )}
    </div>
  );
};

// Notification Settings Component
const NotificationSettings = () => {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    try {
      const response = await axios.get(`${API}/notifications/settings`);
      setSettings(response.data);
    } catch (error) {
      console.error('Error fetching notification settings:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await axios.put(`${API}/notifications/settings`, settings);
      alert('Settings saved successfully!');
    } catch (error) {
      alert('Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="space-y-2">
            <div className="h-4 bg-gray-200 rounded w-3/4"></div>
            <div className="h-4 bg-gray-200 rounded w-1/2"></div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <h3 className="text-lg font-semibold mb-4">🔔 Notification Preferences</h3>
      
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h4 className="font-medium">Email Notifications</h4>
            <p className="text-sm text-gray-600">Receive notifications via email</p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={settings?.email_notifications || false}
              onChange={(e) => setSettings({...settings, email_notifications: e.target.checked})}
              className="sr-only peer"
            />
            <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
          </label>
        </div>
        
        <div className="flex items-center justify-between">
          <div>
            <h4 className="font-medium">Risk Alerts</h4>
            <p className="text-sm text-gray-600">Get notified when risks are created or updated</p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={settings?.risk_alerts || false}
              onChange={(e) => setSettings({...settings, risk_alerts: e.target.checked})}
              className="sr-only peer"
            />
            <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
          </label>
        </div>
        
        <div className="flex items-center justify-between">
          <div>
            <h4 className="font-medium">Action Reminders</h4>
            <p className="text-sm text-gray-600">Reminders for due and overdue actions</p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={settings?.action_reminders || false}
              onChange={(e) => setSettings({...settings, action_reminders: e.target.checked})}
              className="sr-only peer"
            />
            <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
          </label>
        </div>
        
        <div className="flex items-center justify-between">
          <div>
            <h4 className="font-medium">Weekly Summary</h4>
            <p className="text-sm text-gray-600">Weekly risk management summary emails</p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={settings?.weekly_summary || false}
              onChange={(e) => setSettings({...settings, weekly_summary: e.target.checked})}
              className="sr-only peer"
            />
            <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
          </label>
        </div>
      </div>
      
      <div className="mt-6 pt-4 border-t border-gray-200">
        <button
          onClick={handleSave}
          disabled={saving}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50"
        >
          {saving ? 'Saving...' : 'Save Settings'}
        </button>
      </div>
    </div>
  );
};

// Azure AD Users Component
const AzureADUsers = () => {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    fetchAzureUsers();
  }, []);

  const fetchAzureUsers = async () => {
    try {
      const response = await axios.get(`${API}/azure/users`);
      setUsers(response.data.users || []);
    } catch (error) {
      console.error('Error fetching Azure users:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSync = async () => {
    setSyncing(true);
    try {
      await axios.post(`${API}/azure/sync`);
      alert('Azure AD sync triggered successfully!');
      setTimeout(fetchAzureUsers, 2000); // Refresh after 2 seconds
    } catch (error) {
      alert('Failed to trigger Azure AD sync');
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-semibold">🔐 Azure AD Users</h3>
        <button
          onClick={handleSync}
          disabled={syncing}
          className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 disabled:opacity-50"
        >
          {syncing ? 'Syncing...' : 'Sync Users'}
        </button>
      </div>
      
      {loading ? (
        <div className="text-center py-4">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600 mx-auto"></div>
          <p className="mt-2 text-gray-600">Loading Azure AD users...</p>
        </div>
      ) : users.length === 0 ? (
        <div className="text-center py-8">
          <div className="text-gray-400 text-4xl mb-4">👥</div>
          <p className="text-gray-600">No Azure AD users found</p>
          <p className="text-sm text-gray-500 mt-1">Click "Sync Users" to synchronize from Azure AD</p>
        </div>
      ) : (
        <div className="space-y-3">
          {users.map((user, index) => (
            <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <div>
                <h4 className="font-medium">{user.display_name || user.name}</h4>
                <p className="text-sm text-gray-600">{user.email}</p>
              </div>
              <div className="flex space-x-2">
                {user.roles?.map((role, roleIndex) => (
                  <span key={roleIndex} className="px-2 py-1 bg-purple-100 text-purple-800 rounded text-xs">
                    {role}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

// Enhanced Risk Form with Email Field
const RiskForm = ({ risk, onSave, onCancel }) => {
  const { user } = useAuth();
  const [formData, setFormData] = useState({
    title: risk?.title || '',
    description: risk?.description || '',
    category: risk?.category || 'operational',
    likelihood: risk?.likelihood || 1,
    impact: risk?.impact || 1,
    residual_likelihood: risk?.residual_likelihood || '',
    residual_impact: risk?.residual_impact || '',
    status: risk?.status || 'active',
    tags: risk?.tags?.join(', ') || '',
    owner_email: risk?.owner_email || user?.email || ''
  });

  const categories = [
    { value: 'financial', label: 'Financial' },
    { value: 'operational', label: 'Operational' },
    { value: 'market', label: 'Market' },
    { value: 'compliance_reputational', label: 'Compliance/Reputational' },
    { value: 'strategic', label: 'Strategic' },
    { value: 'external', label: 'External' }
  ];

  const statuses = [
    { value: 'active', label: 'Active' },
    { value: 'mitigated', label: 'Mitigated' },
    { value: 'closed', label: 'Closed' },
    { value: 'monitoring', label: 'Monitoring' }
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    const riskData = {
      ...formData,
      owner_id: user.id,
      owner_name: user.full_name,
      likelihood: parseInt(formData.likelihood),
      impact: parseInt(formData.impact),
      residual_likelihood: formData.residual_likelihood ? parseInt(formData.residual_likelihood) : null,
      residual_impact: formData.residual_impact ? parseInt(formData.residual_impact) : null,
      tags: formData.tags ? formData.tags.split(',').map(tag => tag.trim()) : []
    };

    await onSave(riskData);
  };

  const inherentScore = formData.likelihood * formData.impact;
  const residualScore = formData.residual_likelihood && formData.residual_impact 
    ? formData.residual_likelihood * formData.residual_impact 
    : null;

  const getRiskLevel = (score) => {
    if (score >= 15) return { level: 'High', color: 'text-red-600 bg-red-100' };
    if (score >= 9) return { level: 'Medium', color: 'text-yellow-600 bg-yellow-100' };
    return { level: 'Low', color: 'text-green-600 bg-green-100' };
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-xl shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6 border-b border-gray-200">
          <h2 className="text-2xl font-bold text-gray-900">
            {risk ? 'Edit Risk' : 'Add New Risk'}
          </h2>
        </div>
        
        <form onSubmit={handleSubmit} className="p-6 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">Risk Title</label>
              <input
                type="text"
                value={formData.title}
                onChange={(e) => setFormData({...formData, title: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                required
              />
            </div>
            
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
              <textarea
                value={formData.description}
                onChange={(e) => setFormData({...formData, description: e.target.value})}
                rows="3"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                required
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
              <select
                value={formData.category}
                onChange={(e) => setFormData({...formData, category: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                {categories.map(cat => (
                  <option key={cat.value} value={cat.value}>{cat.label}</option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
              <select
                value={formData.status}
                onChange={(e) => setFormData({...formData, status: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                {statuses.map(status => (
                  <option key={status.value} value={status.value}>{status.label}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Risk Owner Email 📧
                <span className="text-xs text-gray-500 ml-1">(for notifications)</span>
              </label>
              <input
                type="email"
                value={formData.owner_email}
                onChange={(e) => setFormData({...formData, owner_email: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                required
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Likelihood (1-5) 
                <span className="text-xs text-gray-500 ml-1">1=Very Low, 5=Very High</span>
              </label>
              <select
                value={formData.likelihood}
                onChange={(e) => setFormData({...formData, likelihood: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                {[1,2,3,4,5].map(num => (
                  <option key={num} value={num}>{num}</option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Impact (1-5)
                <span className="text-xs text-gray-500 ml-1">1=Very Low, 5=Very High</span>
              </label>
              <select
                value={formData.impact}
                onChange={(e) => setFormData({...formData, impact: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                {[1,2,3,4,5].map(num => (
                  <option key={num} value={num}>{num}</option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Residual Likelihood (Optional)
              </label>
              <select
                value={formData.residual_likelihood}
                onChange={(e) => setFormData({...formData, residual_likelihood: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="">Not Set</option>
                {[1,2,3,4,5].map(num => (
                  <option key={num} value={num}>{num}</option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Residual Impact (Optional)
              </label>
              <select
                value={formData.residual_impact}
                onChange={(e) => setFormData({...formData, residual_impact: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="">Not Set</option>
                {[1,2,3,4,5].map(num => (
                  <option key={num} value={num}>{num}</option>
                ))}
              </select>
            </div>
            
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Tags (comma-separated)
              </label>
              <input
                type="text"
                value={formData.tags}
                onChange={(e) => setFormData({...formData, tags: e.target.value})}
                placeholder="e.g. security, data, compliance"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>
          
          {/* Risk Score Display */}
          <div className="bg-gray-50 p-4 rounded-lg">
            <h3 className="text-sm font-medium text-gray-700 mb-3">Risk Score Calculation</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <div className="text-sm text-gray-600">Inherent Risk Score</div>
                <div className="flex items-center space-x-2">
                  <span className="text-lg font-bold">{inherentScore}</span>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${getRiskLevel(inherentScore).color}`}>
                    {getRiskLevel(inherentScore).level}
                  </span>
                </div>
                <div className="text-xs text-gray-500">
                  {formData.likelihood} × {formData.impact} = {inherentScore}
                </div>
              </div>
              
              {residualScore && (
                <div>
                  <div className="text-sm text-gray-600">Residual Risk Score</div>
                  <div className="flex items-center space-x-2">
                    <span className="text-lg font-bold">{residualScore}</span>
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${getRiskLevel(residualScore).color}`}>
                      {getRiskLevel(residualScore).level}
                    </span>
                  </div>
                  <div className="text-xs text-gray-500">
                    {formData.residual_likelihood} × {formData.residual_impact} = {residualScore}
                  </div>
                </div>
              )}
            </div>
          </div>
          
          {/* Email Notification Info */}
          <div className="bg-blue-50 p-4 rounded-lg border border-blue-200">
            <div className="flex items-center">
              <span className="text-blue-600 mr-2">📧</span>
              <div>
                <h4 className="text-sm font-medium text-blue-900">Email Notification</h4>
                <p className="text-sm text-blue-700">
                  {risk ? 'Risk update notification' : 'Risk creation notification'} will be sent to: 
                  <span className="font-medium ml-1">{formData.owner_email}</span>
                </p>
              </div>
            </div>
          </div>
          
          <div className="flex justify-end space-x-3 pt-4 border-t border-gray-200">
            <button
              type="button"
              onClick={onCancel}
              className="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              {risk ? 'Update Risk' : 'Create Risk'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Risk Register Page
const RiskRegister = () => {
  const [risks, setRisks] = useState([]);
  const [filteredRisks, setFilteredRisks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editingRisk, setEditingRisk] = useState(null);
  const [filters, setFilters] = useState({
    category: '',
    status: '',
    search: ''
  });

  useEffect(() => {
    fetchRisks();
  }, []);

  useEffect(() => {
    applyFilters();
  }, [risks, filters]);

  const fetchRisks = async () => {
    try {
      const response = await axios.get(`${API}/risks`);
      setRisks(response.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching risks:', error);
      setLoading(false);
    }
  };

  const applyFilters = () => {
    let filtered = risks;

    if (filters.category) {
      filtered = filtered.filter(risk => risk.category === filters.category);
    }

    if (filters.status) {
      filtered = filtered.filter(risk => risk.status === filters.status);
    }

    if (filters.search) {
      const searchLower = filters.search.toLowerCase();
      filtered = filtered.filter(risk => 
        risk.title.toLowerCase().includes(searchLower) ||
        risk.description.toLowerCase().includes(searchLower) ||
        risk.owner_name.toLowerCase().includes(searchLower)
      );
    }

    setFilteredRisks(filtered);
  };

  const handleSaveRisk = async (riskData) => {
    try {
      if (editingRisk) {
        await axios.put(`${API}/risks/${editingRisk.id}`, riskData);
      } else {
        await axios.post(`${API}/risks`, riskData);
      }
      setShowForm(false);
      setEditingRisk(null);
      fetchRisks();
    } catch (error) {
      console.error('Error saving risk:', error);
      alert('Error saving risk. Please try again.');
    }
  };

  const handleDeleteRisk = async (riskId) => {
    if (window.confirm('Are you sure you want to delete this risk?')) {
      try {
        await axios.delete(`${API}/risks/${riskId}`);
        fetchRisks();
      } catch (error) {
        console.error('Error deleting risk:', error);
        alert('Error deleting risk. Please try again.');
      }
    }
  };

  const getRiskLevel = (score) => {
    if (score >= 15) return { level: 'High', color: 'text-red-600 bg-red-100', bgColor: 'bg-red-500' };
    if (score >= 9) return { level: 'Medium', color: 'text-yellow-600 bg-yellow-100', bgColor: 'bg-yellow-500' };
    return { level: 'Low', color: 'text-green-600 bg-green-100', bgColor: 'bg-green-500' };
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading risks...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Risk Register</h1>
              <p className="text-gray-600 mt-1">Manage and track organizational risks with email notifications</p>
            </div>
            <button
              onClick={() => setShowForm(true)}
              className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center"
            >
              <span className="mr-2">+</span>
              Add New Risk
            </button>
          </div>

          {/* Filters */}
          <div className="bg-white p-4 rounded-lg shadow-sm mb-6">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Search</label>
                <input
                  type="text"
                  placeholder="Search risks..."
                  value={filters.search}
                  onChange={(e) => setFilters({...filters, search: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Category</label>
                <select
                  value={filters.category}
                  onChange={(e) => setFilters({...filters, category: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                >
                  <option value="">All Categories</option>
                  <option value="financial">Financial</option>
                  <option value="operational">Operational</option>
                  <option value="market">Market</option>
                  <option value="compliance_reputational">Compliance/Reputational</option>
                  <option value="strategic">Strategic</option>
                  <option value="external">External</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Status</label>
                <select
                  value={filters.status}
                  onChange={(e) => setFilters({...filters, status: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                >
                  <option value="">All Statuses</option>
                  <option value="active">Active</option>
                  <option value="mitigated">Mitigated</option>
                  <option value="closed">Closed</option>
                  <option value="monitoring">Monitoring</option>
                </select>
              </div>
              <div className="flex items-end">
                <button
                  onClick={() => setFilters({ category: '', status: '', search: '' })}
                  className="w-full px-3 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 text-sm"
                >
                  Clear Filters
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Risk List */}
        <div className="space-y-4">
          {filteredRisks.length === 0 ? (
            <div className="bg-white p-8 rounded-lg shadow-sm text-center">
              <div className="text-gray-400 text-4xl mb-4">⚠️</div>
              <h3 className="text-lg font-medium text-gray-900 mb-2">No risks found</h3>
              <p className="text-gray-600 mb-4">
                {risks.length === 0 
                  ? "Get started by adding your first risk to the register."
                  : "Try adjusting your filters or search terms."
                }
              </p>
              {risks.length === 0 && (
                <button
                  onClick={() => setShowForm(true)}
                  className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
                >
                  Add First Risk
                </button>
              )}
            </div>
          ) : (
            filteredRisks.map((risk) => {
              const inherentRisk = getRiskLevel(risk.inherent_score);
              const residualRisk = risk.residual_score ? getRiskLevel(risk.residual_score) : null;
              
              return (
                <div key={risk.id} className="bg-white p-6 rounded-lg shadow-sm hover:shadow-md transition-shadow">
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="flex items-center space-x-3 mb-2">
                        <h3 className="text-lg font-semibold text-gray-900">{risk.title}</h3>
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${inherentRisk.color}`}>
                          {inherentRisk.level} Risk
                        </span>
                        <span className="px-2 py-1 bg-gray-100 text-gray-700 rounded-full text-xs font-medium capitalize">
                          {risk.status.replace('_', ' ')}
                        </span>
                        {risk.owner_email && (
                          <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded-full text-xs font-medium">
                            📧 Notifications
                          </span>
                        )}
                      </div>
                      
                      <p className="text-gray-600 mb-3">{risk.description}</p>
                      
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                        <div>
                          <span className="text-gray-500">Category:</span>
                          <p className="font-medium capitalize">{risk.category.replace('_', ' ')}</p>
                        </div>
                        <div>
                          <span className="text-gray-500">Owner:</span>
                          <p className="font-medium">{risk.owner_name}</p>
                          {risk.owner_email && (
                            <p className="text-xs text-gray-500">{risk.owner_email}</p>
                          )}
                        </div>
                        <div>
                          <span className="text-gray-500">Inherent Score:</span>
                          <p className="font-medium">
                            {risk.inherent_score} (L{risk.likelihood} × I{risk.impact})
                          </p>
                        </div>
                        {risk.residual_score && (
                          <div>
                            <span className="text-gray-500">Residual Score:</span>
                            <p className="font-medium">
                              {risk.residual_score} (L{risk.residual_likelihood} × I{risk.residual_impact})
                            </p>
                          </div>
                        )}
                      </div>
                      
                      {risk.tags && risk.tags.length > 0 && (
                        <div className="mt-3">
                          <div className="flex flex-wrap gap-1">
                            {risk.tags.map((tag, index) => (
                              <span key={index} className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs">
                                {tag}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                    
                    <div className="flex space-x-2 ml-4">
                      <button
                        onClick={() => {
                          setEditingRisk(risk);
                          setShowForm(true);
                        }}
                        className="px-3 py-1 text-blue-600 hover:bg-blue-50 rounded text-sm"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => handleDeleteRisk(risk.id)}
                        className="px-3 py-1 text-red-600 hover:bg-red-50 rounded text-sm"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Risk Form Modal */}
      {showForm && (
        <RiskForm
          risk={editingRisk}
          onSave={handleSaveRisk}
          onCancel={() => {
            setShowForm(false);
            setEditingRisk(null);
          }}
        />
      )}
    </div>
  );
};

// Risk Appetite Page
const RiskAppetite = () => {
  const [appetites, setAppetites] = useState({
    financial: { low: 9, medium: 15, high: 25 },
    operational: { low: 6, medium: 10, high: 16 },
    market: { low: 8, medium: 14, high: 22 },
    compliance_reputational: { low: 4, medium: 8, high: 12 },
    strategic: { low: 8, medium: 12, high: 20 },
    external: { low: 10, medium: 16, high: 25 }
  });
  const [editing, setEditing] = useState(null);

  const categories = [
    { key: 'financial', name: 'Financial', description: 'Financial and budget-related risks' },
    { key: 'operational', name: 'Operational', description: 'Day-to-day operational risks and processes' },
    { key: 'market', name: 'Market', description: 'Market conditions and competitive risks' },
    { key: 'compliance_reputational', name: 'Compliance/Reputational', description: 'Regulatory compliance and reputation risks' },
    { key: 'strategic', name: 'Strategic', description: 'Risks affecting long-term strategy and objectives' },
    { key: 'external', name: 'External', description: 'External environmental and systemic risks' }
  ];

  const handleSave = (category) => {
    setEditing(null);
    // In a real app, this would save to backend
    console.log('Saved appetite for', category, appetites[category]);
  };

  const handleChange = (category, level, value) => {
    setAppetites(prev => ({
      ...prev,
      [category]: {
        ...prev[category],
        [level]: parseInt(value)
      }
    }));
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Risk Appetite</h1>
          <p className="text-gray-600 mt-1">Define acceptable risk levels for each category</p>
        </div>

        <div className="bg-white rounded-lg shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
            <h2 className="text-lg font-semibold text-gray-900">Risk Appetite Thresholds</h2>
            <p className="text-sm text-gray-600 mt-1">
              Set maximum acceptable risk scores for each risk category and level
            </p>
          </div>

          <div className="p-6">
            <div className="space-y-6">
              {categories.map((category) => (
                <div key={category.key} className="border border-gray-200 rounded-lg p-4">
                  <div className="flex justify-between items-start mb-4">
                    <div>
                      <h3 className="text-lg font-medium text-gray-900">{category.name}</h3>
                      <p className="text-sm text-gray-600">{category.description}</p>
                    </div>
                    <button
                      onClick={() => setEditing(editing === category.key ? null : category.key)}
                      className="px-3 py-1 text-blue-600 hover:bg-blue-50 rounded text-sm"
                    >
                      {editing === category.key ? 'Cancel' : 'Edit'}
                    </button>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="text-center">
                      <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                        <div className="text-green-600 font-medium mb-2">Low Risk Threshold</div>
                        {editing === category.key ? (
                          <input
                            type="number"
                            min="1"
                            max="25"
                            value={appetites[category.key].low}
                            onChange={(e) => handleChange(category.key, 'low', e.target.value)}
                            className="w-20 px-2 py-1 text-center border border-gray-300 rounded"
                          />
                        ) : (
                          <div className="text-2xl font-bold text-green-600">
                            ≤ {appetites[category.key].low}
                          </div>
                        )}
                        <div className="text-xs text-gray-500 mt-1">Maximum acceptable</div>
                      </div>
                    </div>

                    <div className="text-center">
                      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                        <div className="text-yellow-600 font-medium mb-2">Medium Risk Threshold</div>
                        {editing === category.key ? (
                          <input
                            type="number"
                            min="1"
                            max="25"
                            value={appetites[category.key].medium}
                            onChange={(e) => handleChange(category.key, 'medium', e.target.value)}
                            className="w-20 px-2 py-1 text-center border border-gray-300 rounded"
                          />
                        ) : (
                          <div className="text-2xl font-bold text-yellow-600">
                            ≤ {appetites[category.key].medium}
                          </div>
                        )}
                        <div className="text-xs text-gray-500 mt-1">Requires attention</div>
                      </div>
                    </div>

                    <div className="text-center">
                      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                        <div className="text-red-600 font-medium mb-2">High Risk Threshold</div>
                        {editing === category.key ? (
                          <input
                            type="number"
                            min="1"
                            max="25"
                            value={appetites[category.key].high}
                            onChange={(e) => handleChange(category.key, 'high', e.target.value)}
                            className="w-20 px-2 py-1 text-center border border-gray-300 rounded"
                          />
                        ) : (
                          <div className="text-2xl font-bold text-red-600">
                            ≤ {appetites[category.key].high}
                          </div>
                        )}
                        <div className="text-xs text-gray-500 mt-1">Immediate action</div>
                      </div>
                    </div>
                  </div>

                  {editing === category.key && (
                    <div className="flex justify-end mt-4 space-x-2">
                      <button
                        onClick={() => setEditing(null)}
                        className="px-3 py-1 text-gray-600 hover:bg-gray-100 rounded text-sm"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => handleSave(category.key)}
                        className="px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm"
                      >
                        Save Changes
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Risk Appetite Summary */}
        <div className="mt-8 bg-white rounded-lg shadow-sm p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Risk Appetite Summary</h3>
          <div className="text-sm text-gray-600 space-y-2">
            <p>• <strong>Low Risk:</strong> Acceptable risk levels that require routine monitoring</p>
            <p>• <strong>Medium Risk:</strong> Risk levels that require enhanced attention and regular review</p>
            <p>• <strong>High Risk:</strong> Risk levels that require immediate action and senior management oversight</p>
          </div>
        </div>
      </div>
    </div>
  );
};

// Action Management Page (Enhanced with email notifications)
const ActionManagement = () => {
  const [actions, setActions] = useState([]);
  const [risks, setRisks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editingAction, setEditingAction] = useState(null);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [actionsResponse, risksResponse] = await Promise.all([
        axios.get(`${API}/actions`),
        axios.get(`${API}/risks`)
      ]);
      setActions(actionsResponse.data);
      setRisks(risksResponse.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching data:', error);
      setLoading(false);
    }
  };

  const handleSaveAction = async (actionData) => {
    try {
      if (editingAction) {
        await axios.put(`${API}/actions/${editingAction.id}`, actionData);
      } else {
        await axios.post(`${API}/actions`, actionData);
      }
      setShowForm(false);
      setEditingAction(null);
      fetchData();
    } catch (error) {
      console.error('Error saving action:', error);
      alert('Error saving action. Please try again.');
    }
  };

  const handleAddComment = async (actionId, comment) => {
    try {
      await axios.post(`${API}/actions/${actionId}/comments`, { comment });
      fetchData();
    } catch (error) {
      console.error('Error adding comment:', error);
      alert('Error adding comment. Please try again.');
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'not_started': return 'bg-gray-100 text-gray-800';
      case 'in_progress': return 'bg-blue-100 text-blue-800';
      case 'completed': return 'bg-green-100 text-green-800';
      case 'overdue': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const isOverdue = (dueDate, status) => {
    return new Date(dueDate) < new Date() && status !== 'completed';
  };

  const filteredActions = actions.filter(action => {
    if (filter === 'all') return true;
    if (filter === 'overdue') return isOverdue(action.due_date, action.status);
    return action.status === filter;
  });

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading actions...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Action Management</h1>
              <p className="text-gray-600 mt-1">Track risk mitigation actions with email notifications</p>
            </div>
            <button
              onClick={() => setShowForm(true)}
              className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center"
            >
              <span className="mr-2">+</span>
              Add New Action
            </button>
          </div>

          {/* Filters */}
          <div className="flex space-x-2 mb-6">
            {[
              { key: 'all', label: 'All Actions' },
              { key: 'not_started', label: 'Not Started' },
              { key: 'in_progress', label: 'In Progress' },
              { key: 'completed', label: 'Completed' },
              { key: 'overdue', label: 'Overdue' }
            ].map(filterOption => (
              <button
                key={filterOption.key}
                onClick={() => setFilter(filterOption.key)}
                className={`px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  filter === filterOption.key
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`}
              >
                {filterOption.label}
              </button>
            ))}
          </div>
        </div>

        {/* Actions List */}
        <div className="space-y-4">
          {filteredActions.length === 0 ? (
            <div className="bg-white p-8 rounded-lg shadow-sm text-center">
              <div className="text-gray-400 text-4xl mb-4">✅</div>
              <h3 className="text-lg font-medium text-gray-900 mb-2">No actions found</h3>
              <p className="text-gray-600 mb-4">
                {actions.length === 0 
                  ? "Start by creating your first mitigation action."
                  : "No actions match the current filter."
                }
              </p>
              {actions.length === 0 && (
                <button
                  onClick={() => setShowForm(true)}
                  className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
                >
                  Create First Action
                </button>
              )}
            </div>
          ) : (
            filteredActions.map((action) => {
              const risk = risks.find(r => r.id === action.risk_id);
              const overdue = isOverdue(action.due_date, action.status);
              
              return (
                <div key={action.id} className="bg-white p-6 rounded-lg shadow-sm hover:shadow-md transition-shadow">
                  <div className="flex justify-between items-start mb-4">
                    <div className="flex-1">
                      <div className="flex items-center space-x-3 mb-2">
                        <h3 className="text-lg font-semibold text-gray-900">{action.title}</h3>
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(overdue ? 'overdue' : action.status)}`}>
                          {overdue ? 'Overdue' : action.status.replace('_', ' ')}
                        </span>
                        {action.owner_email && (
                          <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded-full text-xs font-medium">
                            📧 Notifications
                          </span>
                        )}
                      </div>
                      
                      <p className="text-gray-600 mb-3">{action.description}</p>
                      
                      {risk && (
                        <div className="mb-3">
                          <span className="text-sm text-gray-500">Related Risk: </span>
                          <span className="text-sm font-medium text-blue-600">{risk.title}</span>
                        </div>
                      )}
                      
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm mb-4">
                        <div>
                          <span className="text-gray-500">Owner:</span>
                          <p className="font-medium">{action.owner_name}</p>
                          {action.owner_email && (
                            <p className="text-xs text-gray-500">{action.owner_email}</p>
                          )}
                        </div>
                        <div>
                          <span className="text-gray-500">Due Date:</span>
                          <p className={`font-medium ${overdue ? 'text-red-600' : ''}`}>
                            {new Date(action.due_date).toLocaleDateString()}
                          </p>
                        </div>
                        <div>
                          <span className="text-gray-500">Progress:</span>
                          <p className="font-medium">{action.progress_percentage}%</p>
                        </div>
                        <div>
                          <span className="text-gray-500">Status:</span>
                          <p className="font-medium capitalize">{action.status.replace('_', ' ')}</p>
                        </div>
                      </div>
                      
                      {/* Progress Bar */}
                      <div className="mb-4">
                        <div className="flex justify-between text-sm text-gray-600 mb-1">
                          <span>Progress</span>
                          <span>{action.progress_percentage}%</span>
                        </div>
                        <div className="w-full bg-gray-200 rounded-full h-2">
                          <div 
                            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                            style={{ width: `${action.progress_percentage}%` }}
                          ></div>
                        </div>
                      </div>
                      
                      {/* Comments */}
                      {action.comments && action.comments.length > 0 && (
                        <div className="border-t border-gray-200 pt-3">
                          <div className="text-sm font-medium text-gray-700 mb-2">Recent Comments:</div>
                          <div className="space-y-1">
                            {action.comments.slice(-2).map((comment, index) => (
                              <div key={index} className="text-sm text-gray-600 bg-gray-50 p-2 rounded">
                                {comment}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                    
                    <div className="flex space-x-2 ml-4">
                      <button
                        onClick={() => {
                          setEditingAction(action);
                          setShowForm(true);
                        }}
                        className="px-3 py-1 text-blue-600 hover:bg-blue-50 rounded text-sm"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => {
                          const comment = prompt('Add a comment:');
                          if (comment) {
                            handleAddComment(action.id, comment);
                          }
                        }}
                        className="px-3 py-1 text-green-600 hover:bg-green-50 rounded text-sm"
                      >
                        Comment
                      </button>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Action Form Modal */}
      {showForm && (
        <ActionForm
          action={editingAction}
          risks={risks}
          onSave={handleSaveAction}
          onCancel={() => {
            setShowForm(false);
            setEditingAction(null);
          }}
        />
      )}
    </div>
  );
};

// Enhanced Action Form Component with Email
const ActionForm = ({ action, risks, onSave, onCancel }) => {
  const { user } = useAuth();
  const [formData, setFormData] = useState({
    risk_id: action?.risk_id || '',
    title: action?.title || '',
    description: action?.description || '',
    due_date: action?.due_date ? new Date(action.due_date).toISOString().split('T')[0] : '',
    status: action?.status || 'not_started',
    progress_percentage: action?.progress_percentage || 0,
    owner_email: action?.owner_email || user?.email || ''
  });

  const statuses = [
    { value: 'not_started', label: 'Not Started' },
    { value: 'in_progress', label: 'In Progress' },
    { value: 'completed', label: 'Completed' }
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    const actionData = {
      ...formData,
      owner_id: user.id,
      owner_name: user.full_name,
      due_date: new Date(formData.due_date).toISOString(),
      progress_percentage: parseInt(formData.progress_percentage)
    };

    await onSave(actionData);
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6 border-b border-gray-200">
          <h2 className="text-2xl font-bold text-gray-900">
            {action ? 'Edit Action' : 'Add New Action'}
          </h2>
        </div>
        
        <form onSubmit={handleSubmit} className="p-6 space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Related Risk</label>
            <select
              value={formData.risk_id}
              onChange={(e) => setFormData({...formData, risk_id: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            >
              <option value="">Select a risk</option>
              {risks.map(risk => (
                <option key={risk.id} value={risk.id}>{risk.title}</option>
              ))}
            </select>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Action Title</label>
            <input
              type="text"
              value={formData.title}
              onChange={(e) => setFormData({...formData, title: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData({...formData, description: e.target.value})}
              rows="3"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Action Owner Email 📧
              <span className="text-xs text-gray-500 ml-1">(for notifications)</span>
            </label>
            <input
              type="email"
              value={formData.owner_email}
              onChange={(e) => setFormData({...formData, owner_email: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Due Date</label>
              <input
                type="date"
                value={formData.due_date}
                onChange={(e) => setFormData({...formData, due_date: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                required
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
              <select
                value={formData.status}
                onChange={(e) => setFormData({...formData, status: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                {statuses.map(status => (
                  <option key={status.value} value={status.value}>{status.label}</option>
                ))}
              </select>
            </div>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Progress Percentage ({formData.progress_percentage}%)
            </label>
            <input
              type="range"
              min="0"
              max="100"
              step="5"
              value={formData.progress_percentage}
              onChange={(e) => setFormData({...formData, progress_percentage: e.target.value})}
              className="w-full"
            />
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span>
            </div>
          </div>

          {/* Email Notification Info */}
          <div className="bg-blue-50 p-4 rounded-lg border border-blue-200">
            <div className="flex items-center">
              <span className="text-blue-600 mr-2">📧</span>
              <div>
                <h4 className="text-sm font-medium text-blue-900">Email Notifications</h4>
                <p className="text-sm text-blue-700">
                  Notifications will be sent to <span className="font-medium">{formData.owner_email}</span> for:
                  <br />• Due date reminders • Overdue alerts • Action updates
                </p>
              </div>
            </div>
          </div>
          
          <div className="flex justify-end space-x-3 pt-4 border-t border-gray-200">
            <button
              type="button"
              onClick={onCancel}
              className="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              {action ? 'Update Action' : 'Create Action'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Notifications Page
const NotificationsPage = () => {
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Notifications & Testing</h1>
          <p className="text-gray-600 mt-1">Configure and test email notification system</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <NotificationSettings />
          <NotificationTest />
        </div>
      </div>
    </div>
  );
};

// Settings Page
const SettingsPage = () => {
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">System Settings</h1>
          <p className="text-gray-600 mt-1">Configure system preferences and integrations</p>
        </div>

        <div className="space-y-8">
          <NotificationSettings />
          <AzureADUsers />
        </div>
      </div>
    </div>
  );
};

// Dashboard Component (Updated with navigation)
const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [heatmapData, setHeatmapData] = useState([]);
  const [currentPage, setCurrentPage] = useState('dashboard');

  useEffect(() => {
    if (currentPage === 'dashboard') {
      fetchDashboardData();
    }
  }, [currentPage]);

  const fetchDashboardData = async () => {
    try {
      const [statsResponse, heatmapResponse] = await Promise.all([
        axios.get(`${API}/dashboard/stats`),
        axios.get(`${API}/dashboard/heatmap`)
      ]);
      setStats(statsResponse.data);
      setHeatmapData(heatmapResponse.data.risks);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    }
  };

  const renderCurrentPage = () => {
    switch (currentPage) {
      case 'risks':
        return <RiskRegister />;
      case 'appetite':
        return <RiskAppetite />;
      case 'actions':
        return <ActionManagement />;
      case 'notifications':
        return <NotificationsPage />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <DashboardContent stats={stats} heatmapData={heatmapData} />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navigation currentPage={currentPage} setCurrentPage={setCurrentPage} />
      {renderCurrentPage()}
    </div>
  );
};

// Dashboard Content Component
const DashboardContent = ({ stats, heatmapData }) => {
  const getRiskLevelColor = (level) => {
    switch (level) {
      case 'high': return 'bg-red-500';
      case 'medium': return 'bg-yellow-500';
      case 'low': return 'bg-green-500';
      default: return 'bg-gray-500';
    }
  };

  const HeatMap = () => {
    // Create 5x5 grid for heat map
    const grid = [];
    for (let impact = 5; impact >= 1; impact--) {
      for (let likelihood = 1; likelihood <= 5; likelihood++) {
        const cellRisks = heatmapData.filter(r => r.likelihood === likelihood && r.impact === impact);
        const score = likelihood * impact;
        const level = score >= 15 ? 'high' : score >= 9 ? 'medium' : 'low';
        
        grid.push({
          likelihood,
          impact,
          score,
          level,
          risks: cellRisks,
          count: cellRisks.length
        });
      }
    }

    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        <h3 className="text-lg font-semibold mb-4">Risk Heat Map</h3>
        <div className="flex items-center mb-4">
          <div className="mr-8">
            <div className="text-sm font-medium text-gray-700 mb-2 transform -rotate-90 origin-center absolute -ml-6 mt-12">
              Impact
            </div>
          </div>
          <div className="flex-1">
            <div className="grid grid-cols-5 gap-1 w-80 h-80 mx-auto">
              {grid.map((cell, index) => (
                <div
                  key={index}
                  className={`${getRiskLevelColor(cell.level)} ${cell.level === 'high' ? 'bg-opacity-80' : cell.level === 'medium' ? 'bg-opacity-60' : 'bg-opacity-40'} 
                            border border-gray-300 flex items-center justify-center text-white font-bold text-sm relative group cursor-pointer`}
                  title={`L${cell.likelihood} x I${cell.impact} = ${cell.score} (${cell.count} risks)`}
                >
                  {cell.count > 0 && (
                    <span className="bg-black bg-opacity-50 rounded-full w-6 h-6 flex items-center justify-center text-xs">
                      {cell.count}
                    </span>
                  )}
                  
                  {/* Tooltip */}
                  <div className="absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-2 py-1 bg-black text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity z-10 pointer-events-none">
                    <div className="whitespace-nowrap">
                      L{cell.likelihood} × I{cell.impact} = {cell.score}
                      <br />
                      {cell.count} risk{cell.count !== 1 ? 's' : ''}
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <div className="text-center mt-4 text-sm font-medium text-gray-700">
              Likelihood →
            </div>
            <div className="flex justify-between text-xs text-gray-500 mt-1 w-80 mx-auto">
              <span>1</span><span>2</span><span>3</span><span>4</span><span>5</span>
            </div>
          </div>
        </div>
        
        {/* Legend */}
        <div className="flex justify-center items-center space-x-6 mt-4">
          <div className="flex items-center">
            <div className="w-4 h-4 bg-green-500 bg-opacity-40 mr-2"></div>
            <span className="text-sm">Low (1-8)</span>
          </div>
          <div className="flex items-center">
            <div className="w-4 h-4 bg-yellow-500 bg-opacity-60 mr-2"></div>
            <span className="text-sm">Medium (9-14)</span>
          </div>
          <div className="flex items-center">
            <div className="w-4 h-4 bg-red-500 bg-opacity-80 mr-2"></div>
            <span className="text-sm">High (15-25)</span>
          </div>
        </div>
      </div>
    );
  };

  if (!stats) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">R</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Total Risks</p>
              <p className="text-2xl font-bold text-gray-900">{stats.total_risks}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-red-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">H</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">High Risks</p>
              <p className="text-2xl font-bold text-gray-900">{stats.high_risks}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-yellow-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">M</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Medium Risks</p>
              <p className="text-2xl font-bold text-gray-900">{stats.medium_risks}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-orange-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">A</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Overdue Actions</p>
              <p className="text-2xl font-bold text-gray-900">{stats.overdue_actions}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Enhanced Features Banner */}
      <div className="bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg p-6 mb-8 text-white">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold">Enhanced ERM System v2.0</h2>
            <p className="text-blue-100">Now with Email Notifications & Azure AD Integration</p>
          </div>
          <div className="flex space-x-4">
            <div className="bg-white bg-opacity-20 rounded-lg p-3 text-center">
              <div className="text-2xl mb-1">📧</div>
              <div className="text-sm">Email Alerts</div>
            </div>
            <div className="bg-white bg-opacity-20 rounded-lg p-3 text-center">
              <div className="text-2xl mb-1">🔐</div>
              <div className="text-sm">Azure AD</div>
            </div>
            <div className="bg-white bg-opacity-20 rounded-lg p-3 text-center">
              <div className="text-2xl mb-1">📊</div>
              <div className="text-sm">Real-time</div>
            </div>
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
        {/* Risk by Category */}
        <div className="bg-white p-6 rounded-lg shadow-md">
          <h3 className="text-lg font-semibold mb-4">Risks by Category</h3>
          <div className="space-y-3">
            {Object.entries(stats.risks_by_category).map(([category, count]) => (
              <div key={category} className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700 capitalize">
                  {category.replace('_', ' ')}
                </span>
                <div className="flex items-center">
                  <div className="w-32 bg-gray-200 rounded-full h-2 mr-3">
                    <div 
                      className="bg-blue-600 h-2 rounded-full" 
                      style={{ width: `${stats.total_risks > 0 ? (count / stats.total_risks) * 100 : 0}%` }}
                    ></div>
                  </div>
                  <span className="text-sm font-bold text-gray-900 w-8">{count}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Risk by Status */}
        <div className="bg-white p-6 rounded-lg shadow-md">
          <h3 className="text-lg font-semibold mb-4">Risks by Status</h3>
          <div className="space-y-3">
            {Object.entries(stats.risks_by_status).map(([status, count]) => (
              <div key={status} className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700 capitalize">
                  {status.replace('_', ' ')}
                </span>
                <div className="flex items-center">
                  <div className="w-32 bg-gray-200 rounded-full h-2 mr-3">
                    <div 
                      className="bg-green-600 h-2 rounded-full" 
                      style={{ width: `${stats.total_risks > 0 ? (count / stats.total_risks) * 100 : 0}%` }}
                    ></div>
                  </div>
                  <span className="text-sm font-bold text-gray-900 w-8">{count}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Heat Map */}
      <HeatMap />
    </main>
  );
};

// Main App Component
function App() {
  const [isLogin, setIsLogin] = useState(true);
  const { token } = useAuth();

  if (token) {
    return <Dashboard />;
  }

  return isLogin ? 
    <Login onToggle={() => setIsLogin(false)} /> : 
    <Register onToggle={() => setIsLogin(true)} />;
}

// App with Provider
function AppWithProvider() {
  return (
    <AuthProvider>
      <App />
    </AuthProvider>
  );
}

export default AppWithProvider;