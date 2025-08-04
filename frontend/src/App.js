import React, { useState, useEffect, createContext, useContext } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// European/Turkish Number Formatting Utility
const formatNumber = (value, options = {}) => {
  const {
    decimals = 0, // Number of decimal places
    showDecimals = false, // Whether to show decimals even if they're zero
    currency = '', // Currency symbol to append
    isAmount = false // Whether this is an amount (use dots for thousands)
  } = options;

  if (value === null || value === undefined || isNaN(parseFloat(value))) {
    return '0';
  }

  const numValue = parseFloat(value);
  
  // For integers and amounts, use European format with dots for thousands
  if (isAmount || (decimals === 0 && !showDecimals)) {
    // Convert to integer and format with dots for thousands
    const intValue = Math.round(numValue);
    const formatted = intValue.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    return currency ? `${formatted} ${currency}` : formatted;
  }
  
  // For decimals, use comma as decimal separator
  const fixedValue = numValue.toFixed(decimals);
  const [intPart, decPart] = fixedValue.split('.');
  
  // Format integer part with dots for thousands
  const formattedIntPart = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  
  // Combine with comma as decimal separator
  const result = decPart ? `${formattedIntPart},${decPart}` : formattedIntPart;
  return currency ? `${result} ${currency}` : result;
};

// Color helper function for department pie chart
const getDepartmentColor = (index) => {
  const colors = [
    '#8B5CF6', // Purple
    '#3B82F6', // Blue  
    '#10B981', // Green
    '#F59E0B', // Yellow
    '#EF4444', // Red
    '#6B7280', // Gray
    '#EC4899', // Pink
    '#14B8A6', // Teal
    '#F97316', // Orange
    '#84CC16', // Lime
  ];
  return colors[index % colors.length];
};

// Enhanced Pie Chart Component with better scaling for mixed value ranges
const PieChart = ({ departments, total }) => {
  const size = 200;
  const center = size / 2;
  const radius = 80;
  
  if (!departments || departments.length === 0 || !total || total <= 0) {
    return (
      <div className="relative">
        <svg width={size} height={size} className="transform -rotate-90">
          <circle
            cx={center}
            cy={center}
            r={radius}
            fill="#E5E7EB"
            stroke="#D1D5DB"
            strokeWidth="2"
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-center">
            <div className="text-lg font-bold text-gray-400">No Data</div>
            <div className="text-xs text-gray-400">No risks found</div>
          </div>
        </div>
      </div>
    );
  }

  // Check if we have extreme scale differences (one value is >1000x larger than another)
  const scores = departments.map(d => d.aggregate_score || 0).filter(s => s > 0);
  const maxScore = Math.max(...scores);
  const minScore = Math.min(...scores);
  const hasExtremeScale = maxScore / minScore > 1000;

  let currentAngle = 0;
  
  // If extreme scale differences, use a hybrid visualization approach
  const paths = departments.map((dept, index) => {
    let percentage, displayPercentage;
    
    if (hasExtremeScale) {
      // For extreme scales, ensure minimum visibility (at least 5% for any non-zero value)
      const actualPercentage = (dept.aggregate_score || 0) / total;
      const minVisiblePercentage = 0.05; // 5% minimum visibility
      
      if (actualPercentage > 0 && actualPercentage < minVisiblePercentage) {
        percentage = minVisiblePercentage;
        displayPercentage = actualPercentage * 100; // Keep real percentage for display
      } else {
        percentage = actualPercentage;
        displayPercentage = actualPercentage * 100;
      }
    } else {
      percentage = (dept.aggregate_score || 0) / total;
      displayPercentage = percentage * 100;
    }
    
    const angle = percentage * 2 * Math.PI;
    
    if (angle === 0) return null;

    const startAngle = currentAngle;
    const endAngle = currentAngle + angle;
    currentAngle += angle;

    const x1 = center + radius * Math.cos(startAngle);
    const y1 = center + radius * Math.sin(startAngle);
    const x2 = center + radius * Math.cos(endAngle);
    const y2 = center + radius * Math.sin(endAngle);

    const largeArcFlag = angle > Math.PI ? 1 : 0;

    const pathData = [
      `M ${center} ${center}`,
      `L ${x1} ${y1}`,
      `A ${radius} ${radius} 0 ${largeArcFlag} 1 ${x2} ${y2}`,
      'Z'
    ].join(' ');

    return {
      pathData,
      department: dept.department,
      score: dept.aggregate_score,
      percentage: formatNumber(displayPercentage, { decimals: 1, showDecimals: true }),
      isAdjustedForVisibility: hasExtremeScale && ((dept.aggregate_score || 0) / total) < 0.05
    };
  }).filter(Boolean);

  return (
    <div className="relative">
      <svg width={size} height={size} className="transform -rotate-90">
        {paths.map((path, index) => (
          <path
            key={index}
            d={path.pathData}
            fill={getDepartmentColor(index)}
            stroke="white"
            strokeWidth="2"
            className="hover:opacity-80 transition-opacity"
          />
        ))}
      </svg>
      
      {/* Center label */}
      <div className="absolute inset-0 flex items-center justify-center">
        <div className="text-center">
          <div className="text-xs font-bold text-gray-600">{departments.length}</div>
          <div className="text-xs text-gray-500">Depts</div>
        </div>
      </div>
      
      {/* Scale adjustment notice */}
      {hasExtremeScale && (
        <div className="absolute -bottom-6 left-0 right-0 text-center">
          <div className="text-xs text-orange-600 bg-orange-50 px-2 py-1 rounded">
            ⚠️ Adjusted for visibility
          </div>
        </div>
      )}
    </div>
  );
};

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
      
      // Debug: Log token status
      console.log('Token set in axios defaults:', token.substring(0, 20) + '...');
      
      // Debug: Test token validity
      const testToken = async () => {
        try {
          const response = await axios.get(`${API}/auth/me`);
          console.log('Token validation successful:', response.data);
        } catch (error) {
          console.error('Token validation failed:', error.response?.status, error.response?.data);
          if (error.response?.status === 401) {
            console.log('Token is expired or invalid, clearing...');
            setToken(null);
            setUser(null);
            localStorage.removeItem('token');
            delete axios.defaults.headers.common['Authorization'];
          }
        }
      };
      
      testToken();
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
    <AuthContext.Provider value={{ user, token, login, register, logout }}>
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
  const { login } = useAuth();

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

// Enhanced Risk Form Component with KRI Integration
const RiskForm = ({ risk, onSave, onCancel }) => {
  const { user } = useAuth();
  
  // Early return if user is not available
  if (!user) {
    return (
      <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
        <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 text-center">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Authentication Required</h2>
          <p className="text-gray-600 mb-4">Please log in to create or edit risks.</p>
          <button
            onClick={onCancel}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            Close
          </button>
        </div>
      </div>
    );
  }
  
  const [formData, setFormData] = useState({
    title: risk?.title || '',
    description: risk?.description || '',
    category: risk?.category || 'operational',
    likelihood: risk?.likelihood !== undefined && risk?.likelihood !== null ? risk.likelihood : 50.0,
    impact: risk?.impact !== undefined && risk?.impact !== null ? risk.impact : 1.0,
    impact_unit: risk?.impact_unit || 'score',
    residual_likelihood: risk?.residual_likelihood || '',
    residual_impact: risk?.residual_impact || '',
    status: risk?.status || 'active',
    tags: risk?.tags?.join(', ') || '',
    owner_email: risk?.owner_email || user?.email || '',
    owner_name: risk?.owner_name || user?.full_name || '',
    related_department: risk?.related_department || '',
    // Required enhanced fields
    strategic_goals: risk?.strategic_goals || '',
    control_description: risk?.control_description || '',
    opportunity_description: risk?.opportunity_description || '',
    opportunity_impact: risk?.opportunity_impact !== undefined && risk?.opportunity_impact !== null ? risk.opportunity_impact : '',
    opportunity_likelihood: risk?.opportunity_likelihood !== undefined && risk?.opportunity_likelihood !== null ? risk.opportunity_likelihood : '',
    // KRI Integration
    kri_id: risk?.kri_id || ''
  });

  const [categoryUnits, setCategoryUnits] = useState({});
  const [availableKRIs, setAvailableKRIs] = useState([]);

  useEffect(() => {
    fetchCategoryUnits();
  }, []);
  
  // Fetch KRIs when category changes or on initial load
  useEffect(() => {
    if (formData.category && user) {
      // Small delay to ensure token is set
      const timer = setTimeout(() => {
        fetchKRIsByCategory(formData.category);
      }, 500);
      return () => clearTimeout(timer);
    }
  }, [formData.category, user]);
  
  // Also fetch KRIs on initial load and when risk prop changes
  useEffect(() => {
    if (formData.category && user) {
      const timer = setTimeout(() => {
        fetchKRIsByCategory(formData.category);
      }, 500);
      return () => clearTimeout(timer);
    }
  }, [user]);

  // Fetch KRIs when risk prop changes (for editing existing risks)
  useEffect(() => {
    if (risk && risk.category && user) {
      const timer = setTimeout(() => {
        fetchKRIsByCategory(risk.category);
      }, 500);
      return () => clearTimeout(timer);
    }
  }, [risk, user]);

  const fetchKRIsByCategory = async (category) => {
    try {
      console.log(`Fetching KRIs for category: ${category}`);
      // Get token from localStorage to ensure we have it
      const token = localStorage.getItem('token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      
      const response = await axios.get(`${API}/kris/by-category/${category}`, { headers });
      console.log(`KRI response:`, response.data);
      setAvailableKRIs(response.data.kris || []);
      
      if (response.data.kris && response.data.kris.length > 0) {
        console.log(`Found ${response.data.kris.length} KRIs for category ${category}`);
      } else {
        console.log(`No KRIs found for category ${category}`);
      }
    } catch (error) {
      console.error('Error fetching KRIs by category:', error);
      console.error('Error details:', error.response?.data);
      setAvailableKRIs([]);
    }
  };

  useEffect(() => {
    const categoryConfig = categoryUnits[formData.category];
    if (categoryConfig) {
      // Set default unit for category if not already set
      if (!risk && categoryConfig.default_unit !== formData.impact_unit) {
        setFormData(prev => ({
          ...prev,
          impact_unit: categoryConfig.default_unit,
          impact: 0
        }));
      }
    }
  }, [formData.category, categoryUnits]);

  const fetchCategoryUnits = async () => {
    try {
      const response = await axios.get(`${API}/categories/impact-units`);
      setCategoryUnits(response.data.category_impact_units);
    } catch (error) {
      console.error('Error fetching category units:', error);
    }
  };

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
    
    // Validate user is available
    if (!user || !user.id || !user.full_name) {
      alert('User session expired. Please log in again.');
      return;
    }
    
    // Enhanced validation including required fields
    if (!formData.title.trim()) {
      alert('Please enter a risk title.');
      return;
    }
    
    if (!formData.description.trim()) {
      alert('Please enter a risk description.');
      return;
    }
    
    if (!formData.strategic_goals.trim()) {
      alert('Please enter strategic goals information.');
      return;
    }
    
    if (!formData.control_description.trim()) {
      alert('Please enter control description.');
      return;
    }
    
    if (!formData.opportunity_description.trim()) {
      alert('Please enter opportunity description.');
      return;
    }
    
    if (!formData.opportunity_impact || isNaN(parseFloat(formData.opportunity_impact))) {
      alert('Please enter a valid opportunity impact value.');
      return;
    }
    
    if (!formData.opportunity_likelihood || isNaN(parseFloat(formData.opportunity_likelihood))) {
      alert('Please enter a valid opportunity likelihood percentage.');
      return;
    }
    
    if (!formData.owner_name.trim()) {
      alert('Please enter risk owner name.');
      return;
    }
    
    if (!formData.owner_email.trim()) {
      alert('Please enter risk owner email.');
      return;
    }
    
    // Validate required numeric fields
    if (!formData.likelihood || isNaN(parseFloat(formData.likelihood))) {
      alert('Please enter a valid likelihood percentage.');
      return;
    }
    
    if (!formData.impact || isNaN(parseFloat(formData.impact))) {
      alert('Please enter a valid impact value.');
      return;
    }
    
    // Validate residual fields if provided
    if (formData.residual_likelihood && isNaN(parseFloat(formData.residual_likelihood))) {
      alert('Please enter a valid residual likelihood percentage.');
      return;
    }
    
    if (formData.residual_impact && isNaN(parseFloat(formData.residual_impact))) {
      alert('Please enter a valid residual impact value.');
      return;
    }
    
    try {
      const riskData = {
        title: formData.title,
        description: formData.description,
        category: formData.category,
        owner_id: user?.id || "default-user-id", // Add the missing owner_id
        likelihood: parseFloat(formData.likelihood),
        impact: parseFloat(formData.impact),
        impact_unit: formData.impact_unit,
        residual_likelihood: formData.residual_likelihood ? parseFloat(formData.residual_likelihood) : null,
        residual_impact: formData.residual_impact ? parseFloat(formData.residual_impact) : null,
        status: formData.status,
        owner_email: formData.owner_email,
        owner_name: formData.owner_name,
        tags: formData.tags ? formData.tags.split(',').map(tag => tag.trim()) : [],
        related_department: formData.related_department || null,
        // Enhanced fields
        strategic_goals: formData.strategic_goals || null,
        control_description: formData.control_description || null,
        opportunity_description: formData.opportunity_description || null,
        opportunity_impact: formData.opportunity_impact ? parseFloat(formData.opportunity_impact) : null,
        opportunity_likelihood: formData.opportunity_likelihood ? parseFloat(formData.opportunity_likelihood) : null,
        // KRI Integration
        kri_id: formData.kri_id || null
      };

      await onSave(riskData);
    } catch (error) {
      console.error('Error submitting risk form:', error);
      
      // Better error handling to show specific validation errors
      if (error.response) {
        const status = error.response.status;
        const errorData = error.response.data;
        
        if (status === 422 && errorData.detail) {
          // Validation error - show specific field errors
          if (Array.isArray(errorData.detail)) {
            const errorMessages = errorData.detail.map(err => `${err.loc?.join(' → ') || 'Field'}: ${err.msg}`).join('\n');
            alert(`Validation Error:\n\n${errorMessages}`);
          } else {
            alert(`Validation Error: ${errorData.detail}`);
          }
        } else if (status === 400) {
          alert(`Bad Request: ${errorData.detail || 'Invalid data provided'}`);
        } else {
          alert(`Server Error (${status}): ${errorData.detail || errorData.message || 'Unknown error'}`);
        }
      } else if (error.request) {
        alert('Network error. Please check your connection and try again.');
      } else {
        alert(`Error: ${error.message || 'Unknown error occurred'}`);
      }
    }
  };



  const getSafeNumber = (value, defaultValue = 0) => {
    const parsed = parseFloat(value);
    return isNaN(parsed) ? defaultValue : parsed;
  };

  const inherentScore = (getSafeNumber(formData.likelihood) / 100) * getSafeNumber(formData.impact);
  const residualScore = formData.residual_likelihood && formData.residual_impact 
    ? (getSafeNumber(formData.residual_likelihood) / 100) * getSafeNumber(formData.residual_impact)
    : null;

  const getRiskLevel = (score) => {
    // Use the same thresholds as the backend and register for consistency
    // This matches the backend's 6-level system and the register's fallback logic
    if (score >= 20) return { level: 'Critical', color: 'text-white bg-black' };
    if (score >= 15) return { level: 'Very High', color: 'text-white bg-red-800' };
    if (score >= 9) return { level: 'High', color: 'text-white bg-red-600' };
    if (score >= 6) return { level: 'Medium', color: 'text-white bg-orange-500' };
    if (score >= 3) return { level: 'Low', color: 'text-black bg-yellow-400' };
    return { level: 'Very Low', color: 'text-white bg-green-500' };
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
            
            {/* KRI Selection Field */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                📊 Key Risk Indicator (KRI)
                <span className="text-xs text-gray-500 ml-1">(Optional - for accurate risk status calculation)</span>
              </label>
              <select
                value={formData.kri_id}
                onChange={(e) => setFormData({...formData, kri_id: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="">No KRI Selected (Score-based calculation)</option>
                {availableKRIs.map(kri => (
                  <option key={kri.id} value={String(kri.id)}>
                    {kri.name} - {kri.unit} ({kri.logic === 'ascending' ? 'Higher = More Risk' : 'Lower = More Risk'})
                  </option>
                ))}
              </select>
              {formData.kri_id && availableKRIs.length > 0 && (
                <div className="mt-2 p-2 bg-blue-50 rounded-lg">
                  {(() => {
                    const selectedKRI = availableKRIs.find(kri => String(kri.id) === formData.kri_id);
                    return selectedKRI ? (
                      <div>
                        <p className="text-xs text-blue-700 font-medium">Selected KRI: {selectedKRI.name}</p>
                        <p className="text-xs text-blue-600">
                          Description: {selectedKRI.description || 'No description'}
                        </p>
                        <div className="flex space-x-4 mt-1 text-xs">
                          <span className="text-green-700">📍 Reference: {formatNumber(selectedKRI.reference)} {selectedKRI.unit}</span>
                          <span className="text-yellow-700">⚠️ In-Tolerance: {formatNumber(selectedKRI.in_tolerance)} {selectedKRI.unit}</span>
                          <span className="text-red-700">🚨 Out-of-Tolerance: {formatNumber(selectedKRI.out_of_tolerance)} {selectedKRI.unit}</span>
                        </div>
                      </div>
                    ) : null;
                  })()}
                </div>
              )}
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
                Likelihood (%) 
                <span className="text-xs text-gray-500 ml-1">0.1% to 100%</span>
              </label>
              <input
                type="number"
                min="0.1"
                max="100"
                step="0.1"
                value={formData.likelihood}
                onChange={(e) => setFormData({...formData, likelihood: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="e.g. 15,5"
              />
            </div>
            
            {/* Dynamic Impact Input with KRI Units */}
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Impact Value 
                <span className="text-xs text-gray-500 ml-1">
                  (Enter the financial or quantitative impact)
                </span>
              </label>
              
              {/* Impact Unit Selector */}
              <div className="flex space-x-2 mb-2">
                <select
                  value={formData.impact_unit}
                  onChange={(e) => setFormData({...formData, impact_unit: e.target.value, impact: 0})}
                  className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="%">Percentage (%)</option>
                  <option value="amount">Amount</option>
                  <option value="amount_usd">US Dollar ($)</option>
                  <option value="amount_eur">Euro (€)</option>
                  <option value="amount_tl">Turkish Lira (₺)</option>
                  <option value="amount_rub">Russian Ruble (₽)</option>
                  <option value="count">Count</option>
                  <option value="days">Days</option>
                  <option value="basis points">Basis Points</option>
                  <option value="score">Score</option>
                  <option value="per 1000">Per 1000</option>
                  <option value="% of revenue">% of Revenue</option>
                  <option value="days per year">Days per Year</option>
                </select>
              </div>
              
              {/* Dynamic Impact Input */}
              <div className="space-y-2">
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={formData.impact}
                  onChange={(e) => setFormData({...formData, impact: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder={(() => {
                    const allUnits = {
                      "%": "15,5",
                      "amount": "100.000",
                      "amount_usd": "500.000",
                      "amount_eur": "450.000", 
                      "amount_tl": "15.000.000",
                      "amount_rub": "45.000.000",
                      "count": "12",
                      "days": "3,5",
                      "basis points": "75",
                      "score": "78",
                      "per 1000": "4,5",
                      "% of revenue": "12",
                      "days per year": "4"
                    };
                    return allUnits[formData.impact_unit] || "0";
                  })()}
                />
                
                {/* KRI Context Information */}
                {(() => {
                  const allUnits = {
                    "%": { example: "15,5", description: "Percentage values for ratios, efficiency, success rates" },
                    "amount": { example: "100.000", description: "Generic monetary amounts" },
                    "amount_usd": { example: "500.000", description: "US Dollar amounts for revenue loss, cost impact" },
                    "amount_eur": { example: "450.000", description: "Euro amounts for revenue loss, cost impact" },
                    "amount_tl": { example: "15.000.000", description: "Turkish Lira amounts for revenue loss, cost impact" },
                    "amount_rub": { example: "45.000.000", description: "Russian Ruble amounts for revenue loss, cost impact" },
                    "count": { example: "12", description: "Countable items like violations, incidents, errors" },
                    "days": { example: "3,5", description: "Time periods for downtime, recovery, delays" },
                    "basis points": { example: "75", description: "Financial measurements, margin impact, cost of risk" },
                    "score": { example: "78", description: "Rating scales, reputation scores, performance indices" },
                    "per 1000": { example: "4,5", description: "Rate measurements per 1000 units (customers, transactions)" },
                    "% of revenue": { example: "12", description: "Percentage of total revenue for investment impact" },
                    "days per year": { example: "4", description: "Annual frequency measurements for disruptions" }
                  };
                  
                  const unitInfo = allUnits[formData.impact_unit];
                  return unitInfo ? (
                    <div className="text-xs text-gray-500 bg-blue-50 p-2 rounded">
                      <strong>Example:</strong> {unitInfo.example} {formData.impact_unit}
                      <br />
                      <strong>Use for:</strong> {unitInfo.description}
                    </div>
                  ) : null;
                })()}
              </div>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Residual Likelihood (%) (Optional)
              </label>
              <input
                type="number"
                min="0.1"
                max="100"
                step="0.1"
                value={formData.residual_likelihood}
                onChange={(e) => setFormData({...formData, residual_likelihood: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="e.g. 8,5"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Residual Impact (Optional)
                <span className="text-xs text-gray-500 ml-1">
                  Same unit as impact: {formData.impact_unit}
                </span>
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={formData.residual_impact}
                onChange={(e) => setFormData({...formData, residual_impact: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder={(() => {
                  const allUnits = {
                    "%": "15,5",
                    "amount": "100.000",
                    "amount_usd": "500.000",
                    "amount_eur": "450.000", 
                    "amount_tl": "15.000.000",
                    "amount_rub": "45.000.000",
                    "count": "12",
                    "days": "3,5",
                    "basis points": "75",
                    "score": "78",
                    "per 1000": "4,5",
                    "% of revenue": "12",
                    "days per year": "4"
                  };
                  return allUnits[formData.impact_unit] || "0";
                })()}
              />
            </div>
            
            {/* Related Department */}
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Related Department
                <span className="text-xs text-gray-500 ml-1">(Optional)</span>
              </label>
              <input
                type="text"
                value={formData.related_department}
                onChange={(e) => setFormData({...formData, related_department: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="e.g. IT, Finance, Operations, Marketing..."
              />
            </div>
            
            {/* Risk Owner Section */}
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Risk Owner Information
              </label>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-gray-600 mb-1">Owner Name</label>
                  <input
                    type="text"
                    value={formData.owner_name}
                    onChange={(e) => setFormData({...formData, owner_name: e.target.value})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                    placeholder="Risk owner full name"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-600 mb-1">Owner Email</label>
                  <input
                    type="email"
                    value={formData.owner_email}
                    onChange={(e) => setFormData({...formData, owner_email: e.target.value})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                    placeholder="owner@company.com"
                  />
                </div>
              </div>
            </div>

            {/* Strategic Goals */}
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Strategic Goals
                <span className="text-xs text-gray-500 ml-1">(Required)</span>
              </label>
              <textarea
                value={formData.strategic_goals}
                onChange={(e) => setFormData({...formData, strategic_goals: e.target.value})}
                rows="3"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Describe how this risk relates to strategic organizational goals and objectives..."
                required
              />
            </div>
            
            {/* Control Description */}
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Control Description
                <span className="text-xs text-gray-500 ml-1">(Required)</span>
              </label>
              <textarea
                value={formData.control_description}
                onChange={(e) => setFormData({...formData, control_description: e.target.value})}
                rows="3"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Describe existing controls, mitigation measures, and risk management practices in place..."
                required
              />
            </div>
            
            {/* Opportunity Description */}
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Opportunity Description
                <span className="text-xs text-gray-500 ml-1">(Required)</span>
              </label>
              <textarea
                value={formData.opportunity_description}
                onChange={(e) => setFormData({...formData, opportunity_description: e.target.value})}
                rows="3"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Describe potential opportunities that may arise from this risk scenario..."
                required
              />
            </div>
            
            {/* Opportunity Impact and Likelihood */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Opportunity Impact
                <span className="text-xs text-gray-500 ml-1">(Required - same unit as risk impact)</span>
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={formData.opportunity_impact}
                onChange={(e) => setFormData({...formData, opportunity_impact: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder={(() => {
                  const allUnits = {
                    "%": "10,5",
                    "amount": "50.000",
                    "amount_usd": "250.000",
                    "amount_eur": "200.000", 
                    "amount_tl": "7.500.000",
                    "amount_rub": "20.000.000",
                    "count": "5",
                    "days": "1,5",
                    "basis points": "25",
                    "score": "40",
                    "per 1000": "2,5",
                    "% of revenue": "5",
                    "days per year": "2"
                  };
                  return allUnits[formData.impact_unit] || "0";
                })()}
                required
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Opportunity Likelihood (%)
                <span className="text-xs text-gray-500 ml-1">(Required - 0,1% to 100%)</span>
              </label>
              <input
                type="number"
                min="0.1"
                max="100"
                step="0.1"
                value={formData.opportunity_likelihood}
                onChange={(e) => setFormData({...formData, opportunity_likelihood: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="e.g. 20,5"
                required
              />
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
                  ({formatNumber(formData.likelihood, { decimals: 1, showDecimals: true })}% ÷ 100) × {formatNumber(formData.impact, { decimals: 2, showDecimals: true })} {formData.impact_unit} = {formatNumber(inherentScore, { decimals: 2, showDecimals: true })}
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
                    ({formatNumber(formData.residual_likelihood, { decimals: 1, showDecimals: true })}% ÷ 100) × {formatNumber(formData.residual_impact, { decimals: 2, showDecimals: true })} {formData.impact_unit} = {formatNumber(residualScore, { decimals: 2, showDecimals: true })}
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

// Risk Appetite Page
const RiskRegister = () => {
  // State management for multi-enterprise support
  const [enterprises, setEnterprises] = useState([
    { id: 'default', name: 'Default Enterprise', description: 'Default enterprise configuration' },
    { id: 'subsidiary1', name: 'European Subsidiary', description: 'European operations subsidiary' },
    { id: 'subsidiary2', name: 'Asian Operations', description: 'Asian market operations' }
  ]);
  const [selectedEnterprise, setSelectedEnterprise] = useState('default');
  const [showAddEnterprise, setShowAddEnterprise] = useState(false);
  const [newEnterpriseName, setNewEnterpriseName] = useState('');

  // Core risk management state
  const [risks, setRisks] = useState([]);
  const [filteredRisks, setFilteredRisks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editingRisk, setEditingRisk] = useState(null);
  const [exporting, setExporting] = useState(null);

  // Enhanced filtering with 6-level appetite status
  const [filters, setFilters] = useState({
    category: '',
    status: '',
    search: '',
    appetiteLevel: '', // New: Filter by 6-level appetite status
    enterprise: 'default' // New: Enterprise filter
  });

  // Risk appetite data for KRI integration
  const [riskAppetites, setRiskAppetites] = useState({});

  // Version management state
  const [showVersionHistory, setShowVersionHistory] = useState(false);
  const [selectedRiskForHistory, setSelectedRiskForHistory] = useState(null);
  const [riskVersions, setRiskVersions] = useState([]);
  const [showVersionComparison, setShowVersionComparison] = useState(false);
  const [comparisonVersions, setComparisonVersions] = useState({ version1: null, version2: null });
  const [comparisonResult, setComparisonResult] = useState(null);
  const [versionAuditLog, setVersionAuditLog] = useState([]);
  const [loadingVersions, setLoadingVersions] = useState(false);

  useEffect(() => {
    fetchRisks();
    fetchRiskAppetites();
  }, [selectedEnterprise]);

  useEffect(() => {
    setFilters(prev => ({ ...prev, enterprise: selectedEnterprise }));
  }, [selectedEnterprise]);

  useEffect(() => {
    applyFilters();
  }, [risks, filters]);

  const fetchRisks = async () => {
    try {
      const response = await axios.get(`${API}/risks-with-appetite-status`);
      // Filter risks by enterprise (in a real system, this would be done on backend)
      const enterpriseRisks = response.data.risks.filter(risk => 
        risk.enterprise_id === selectedEnterprise || !risk.enterprise_id
      );
      setRisks(enterpriseRisks);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching risks:', error);
      setLoading(false);
    }
  };

  const fetchRiskAppetites = async () => {
    try {
      const response = await axios.get(`${API}/risk-appetite/kri-thresholds`);
      setRiskAppetites(response.data.kri_thresholds);
    } catch (error) {
      console.error('Error fetching risk appetites:', error);
    }
  };

  // Version management functions
  const fetchRiskVersions = async (riskId) => {
    try {
      setLoadingVersions(true);
      const response = await axios.get(`${API}/risks/${riskId}/versions`);
      setRiskVersions(response.data.versions || []);
      setVersionAuditLog([]);
      
      // Also fetch audit log
      const auditResponse = await axios.get(`${API}/risks/${riskId}/versions/audit`);
      setVersionAuditLog(auditResponse.data.audit_records || []);
      
    } catch (error) {
      console.error('Error fetching risk versions:', error);
      setRiskVersions([]);
      setVersionAuditLog([]);
    } finally {
      setLoadingVersions(false);
    }
  };

  const handleViewHistory = (risk) => {
    setSelectedRiskForHistory(risk);
    setShowVersionHistory(true);
    fetchRiskVersions(risk.id);
  };

  const handleCompareVersions = async (riskId, version1, version2) => {
    try {
      const response = await axios.post(`${API}/risks/${riskId}/versions/compare`, {
        risk_id: riskId,
        version1: version1,
        version2: version2
      });
      
      setComparisonResult(response.data);
      setShowVersionComparison(true);
    } catch (error) {
      console.error('Error comparing versions:', error);
      alert('Error comparing versions. Please try again.');
    }
  };

  const handleRollbackVersion = async (riskId, targetVersion, reason) => {
    if (!window.confirm(`Are you sure you want to rollback to version ${targetVersion}? This will create a new version with the restored data.`)) {
      return;
    }

    try {
      const response = await axios.post(`${API}/risks/${riskId}/versions/rollback`, {
        risk_id: riskId,
        target_version: targetVersion,
        reason: reason || `Rollback to version ${targetVersion}`
      });

      alert(`Successfully rolled back to version ${targetVersion}`);
      
      // Refresh risks and version history
      fetchRisks();
      fetchRiskVersions(riskId);
      
    } catch (error) {
      console.error('Error rolling back version:', error);
      alert('Error rolling back version. Please try again.');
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

    if (filters.appetiteLevel) {
      filtered = filtered.filter(risk => {
        const appetiteStatus = risk.priority_appetite_status || risk.inherent_appetite_status;
        return appetiteStatus && appetiteStatus.level === filters.appetiteLevel;
      });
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

  // Add new enterprise
  const handleAddEnterprise = () => {
    if (newEnterpriseName.trim()) {
      const newId = `enterprise_${Date.now()}`;
      const newEnterprise = {
        id: newId,
        name: newEnterpriseName.trim(),
        description: `${newEnterpriseName.trim()} configuration`
      };
      
      setEnterprises(prev => [...prev, newEnterprise]);
      setNewEnterpriseName('');
      setShowAddEnterprise(false);
      setSelectedEnterprise(newId);
    }
  };

  // Get 6-level appetite status color styling
  const getAppetiteStatusStyle = (appetiteStatus) => {
    if (!appetiteStatus) return { backgroundColor: '#f3f4f6', color: '#6b7280' };
    
    const colorMap = {
      'very_low': { backgroundColor: 'rgb(34, 197, 94)', color: 'white' },
      'low': { backgroundColor: 'rgb(250, 180, 20)', color: 'black' },
      'medium': { backgroundColor: 'rgb(255, 100, 0)', color: 'white' },
      'high': { backgroundColor: 'rgb(170, 30, 0)', color: 'white' },
      'very_high': { backgroundColor: 'rgb(100, 0, 0)', color: 'white' },
      'critical': { backgroundColor: 'rgb(0, 0, 0)', color: 'white' }
    };
    
    return colorMap[appetiteStatus.level] || { backgroundColor: '#f3f4f6', color: '#6b7280' };
  };

  // Get KRI display information with ascending/descending logic
  const getKRIInfo = (risk) => {
    if (!risk.kri_id || !riskAppetites) return null;
    
    // Find KRI configuration from appetite data
    for (const [categoryKey, categoryData] of Object.entries(riskAppetites)) {
      const kri = categoryData.kris?.find(k => k.id === risk.kri_id);
      if (kri) {
        return {
          ...kri,
          currentValue: risk.kri_current_value,
          thresholdValue: risk.kri_threshold_value
        };
      }
    }
    return null;
  };

  const handleSaveRisk = async (riskData) => {
    try {
      let response;
      if (editingRisk) {
        response = await axios.put(`${API}/risks/${editingRisk.id}`, riskData);
      } else {
        response = await axios.post(`${API}/risks`, riskData);
      }
      setShowForm(false);
      setEditingRisk(null);
      fetchRisks();
    } catch (error) {
      console.error('Error saving risk:', error);
      
      // More specific error handling
      if (error.response) {
        // Server responded with error status
        const status = error.response.status;
        const message = error.response.data?.detail || error.response.data?.message || 'Unknown server error';
        
        if (status === 401) {
          alert('Authentication failed. Please log in again.');
        } else if (status === 403) {
          alert('You do not have permission to perform this action.');
        } else if (status === 422) {
          alert(`Validation error: ${message}`);
        } else {
          alert(`Server error (${status}): ${message}`);
        }
      } else if (error.request) {
        // Network error
        alert('Network error. Please check your connection and try again.');
      } else {
        // Other error
        alert('Error saving risk. Please try again.');
      }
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

  // Updated to use 6-level appetite status instead of simple score-based levels
  const getRiskLevel = (risk) => {
    const appetiteStatus = risk.priority_appetite_status || risk.inherent_appetite_status;
    
    if (!appetiteStatus) {
      // Fallback to score-based calculation if appetite status not available
      const score = risk.residual_score || risk.inherent_score || 0;
      if (score >= 20) return { level: 'Critical', color: 'text-white bg-black', bgColor: 'bg-black' };
      if (score >= 15) return { level: 'Very High', color: 'text-white', bgColor: 'rgb(100, 0, 0)', backgroundColor: 'rgb(100, 0, 0)' };
      if (score >= 9) return { level: 'High', color: 'text-white', bgColor: 'rgb(170, 30, 0)', backgroundColor: 'rgb(170, 30, 0)' };
      if (score >= 6) return { level: 'Medium', color: 'text-white', bgColor: 'rgb(255, 100, 0)', backgroundColor: 'rgb(255, 100, 0)' };
      if (score >= 3) return { level: 'Low', color: 'text-black', bgColor: 'rgb(250, 180, 20)', backgroundColor: 'rgb(250, 180, 20)' };
      return { level: 'Very Low', color: 'text-white bg-green-500', bgColor: 'bg-green-500' };
    }

    // Use 6-level appetite status
    const levelMap = {
      'very_low': { level: 'Very Low', color: 'text-white', bgColor: 'rgb(34, 197, 94)', backgroundColor: 'rgb(34, 197, 94)' },
      'low': { level: 'Low', color: 'text-black', bgColor: 'rgb(250, 180, 20)', backgroundColor: 'rgb(250, 180, 20)' },
      'medium': { level: 'Medium', color: 'text-white', bgColor: 'rgb(255, 100, 0)', backgroundColor: 'rgb(255, 100, 0)' },
      'high': { level: 'High', color: 'text-white', bgColor: 'rgb(170, 30, 0)', backgroundColor: 'rgb(170, 30, 0)' },
      'very_high': { level: 'Very High', color: 'text-white', bgColor: 'rgb(100, 0, 0)', backgroundColor: 'rgb(100, 0, 0)' },
      'critical': { level: 'Critical', color: 'text-white', bgColor: 'rgb(0, 0, 0)', backgroundColor: 'rgb(0, 0, 0)' }
    };

    return levelMap[appetiteStatus.level] || { level: 'Unknown', color: 'text-gray-600 bg-gray-100', bgColor: 'bg-gray-500' };
  };

  // Export handlers
  const handleExportPDF = async () => {
    setExporting('pdf');
    try {
      // Build query parameters based on current filters
      const params = new URLSearchParams();
      if (filters.category) params.append('category', filters.category);
      if (filters.status) params.append('status', filters.status);
      
      const response = await axios.get(`${API}/reports/pdf?${params}`, {
        responseType: 'blob',
      });
      
      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'risk_register_report.pdf');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      
    } catch (error) {
      console.error('Error generating PDF report:', error);
      alert('Error generating PDF report. Please try again.');
    } finally {
      setExporting(null);
    }
  };

  const handleExportExcel = async () => {
    setExporting('excel');
    try {
      // Build query parameters based on current filters
      const params = new URLSearchParams();
      if (filters.category) params.append('category', filters.category);
      if (filters.status) params.append('status', filters.status);
      
      const response = await axios.get(`${API}/reports/excel?${params}`, {
        responseType: 'blob',
      });
      
      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'risk_register_report.xlsx');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      
    } catch (error) {
      console.error('Error generating Excel report:', error);
      alert('Error generating Excel report. Please try again.');
    } finally {
      setExporting(null);
    }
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
        {/* Enhanced Header with Enterprise Selection */}
        <div className="mb-8">
          <div className="flex justify-between items-start">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Risk Register</h1>
              <p className="text-gray-600 mt-1">Manage organizational risks with 6-level appetite classification and KRI integration</p>
            </div>
            
            {/* Enterprise Selection and Controls */}
            <div className="flex flex-col items-end space-y-4">
              {/* Enterprise Selection */}
              <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-200">
                <label className="block text-sm font-medium text-gray-700 mb-2">Enterprise</label>
                <div className="flex space-x-2">
                  <select
                    value={selectedEnterprise}
                    onChange={(e) => setSelectedEnterprise(e.target.value)}
                    className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm min-w-48"
                  >
                    {enterprises.map(enterprise => (
                      <option key={enterprise.id} value={enterprise.id}>
                        {enterprise.name}
                      </option>
                    ))}
                  </select>
                  <button
                    onClick={() => setShowAddEnterprise(true)}
                    className="px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm whitespace-nowrap"
                  >
                    + Add
                  </button>
                </div>
                {selectedEnterprise && enterprises.find(e => e.id === selectedEnterprise) && (
                  <p className="text-xs text-gray-500 mt-1">
                    {enterprises.find(e => e.id === selectedEnterprise).description}
                  </p>
                )}
              </div>

              {/* Action Buttons */}
              <div className="flex space-x-3">
                {/* Export Buttons */}
                <div className="flex space-x-2">
                  <button
                    onClick={handleExportPDF}
                    disabled={exporting === 'pdf'}
                    className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 flex items-center disabled:opacity-50 disabled:cursor-not-allowed text-sm"
                  >
                    {exporting === 'pdf' ? (
                      <>
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                        Generating...
                      </>
                    ) : (
                      <>📄 Export PDF</>
                    )}
                  </button>
                  
                  <button
                    onClick={handleExportExcel}
                    disabled={exporting === 'excel'}  
                    className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 flex items-center disabled:opacity-50 disabled:cursor-not-allowed text-sm"
                  >
                    {exporting === 'excel' ? (
                      <>
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                        Generating...
                      </>
                    ) : (
                      <>📊 Export Excel</>
                    )}
                  </button>
                </div>

                <button
                  onClick={() => setShowForm(true)}
                  className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 text-sm"
                >
                  + Add Risk
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Add Enterprise Modal */}
        {showAddEnterprise && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Add New Enterprise</h2>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Enterprise Name</label>
                  <input
                    type="text"
                    value={newEnterpriseName}
                    onChange={(e) => setNewEnterpriseName(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="e.g., European Subsidiary"
                  />
                </div>
                <div className="flex justify-end space-x-2">
                  <button
                    onClick={() => {
                      setShowAddEnterprise(false);
                      setNewEnterpriseName('');
                    }}
                    className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleAddEnterprise}
                    disabled={!newEnterpriseName.trim()}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
                  >
                    Add Enterprise
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Enhanced Filters with 6-Level Appetite Status */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Filter & Search</h3>
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Search</label>
              <input
                type="text"
                value={filters.search}
                onChange={(e) => setFilters({...filters, search: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                placeholder="Search risks..."
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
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
              <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
              <select
                value={filters.status}
                onChange={(e) => setFilters({...filters, status: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
              >
                <option value="">All Statuses</option>
                <option value="active">Active</option>
                <option value="monitoring">Monitoring</option>
                <option value="closed">Closed</option>
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Appetite Level</label>
              <select
                value={filters.appetiteLevel}
                onChange={(e) => setFilters({...filters, appetiteLevel: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
              >
                <option value="">All Levels</option>
                <option value="very_low">🟢 Very Low</option>
                <option value="low">🟡 Low</option>
                <option value="medium">🟠 Medium</option>
                <option value="high">🔴 High</option>
                <option value="very_high">🟤 Very High</option>
                <option value="critical">⚫ Critical</option>
              </select>
            </div>

            <div className="flex items-end">
              <button
                onClick={() => setFilters({ category: '', status: '', search: '', appetiteLevel: '', enterprise: selectedEnterprise })}
                className="w-full px-3 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 text-sm"
              >
                Clear Filters
              </button>
            </div>
          </div>
        </div>

        {/* Current Enterprise Info */}
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold text-blue-900">
                📊 {enterprises.find(e => e.id === selectedEnterprise)?.name} - Risk Register
              </h2>
              <p className="text-blue-700 text-sm mt-1">
                {filteredRisks.length} risks • 6-level appetite classification • KRI integration
              </p>
            </div>
            <div className="text-sm text-blue-600">
              Total: {risks.length} risks | Filtered: {filteredRisks.length} risks
            </div>
          </div>
        </div>

        {/* Enhanced Risk Cards with 6-Level Classification */}
        {filteredRisks.length === 0 ? (
          <div className="text-center py-12">
            <div className="text-gray-400 text-6xl mb-4">⚠️</div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">No Risks Found</h3>
            <p className="text-gray-600">
              {risks.length === 0 
                ? "Get started by adding your first risk to the register."
                : "Try adjusting your filters to see more risks."
              }
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredRisks.map((risk) => {
              const riskLevel = getRiskLevel(risk);
              const appetiteStatus = risk.priority_appetite_status || risk.inherent_appetite_status;
              const kriInfo = getKRIInfo(risk);
              
              return (
                <div key={risk.id} className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
                  {/* Risk Header with 6-Level Status */}
                  <div className="px-6 py-4 border-b border-gray-200">
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <div className="flex items-center space-x-3 mb-2">
                          <h3 className="text-lg font-semibold text-gray-900">{risk.title}</h3>
                          
                          {/* 6-Level Appetite Status Badge */}
                          {appetiteStatus && (
                            <span 
                              className="px-3 py-1 rounded-full text-sm font-medium"
                              style={getAppetiteStatusStyle(appetiteStatus)}
                            >
                              {appetiteStatus.label}
                            </span>
                          )}
                          
                          {/* Category Badge */}
                          <span className="px-2 py-1 bg-gray-100 text-gray-700 rounded-full text-xs font-medium">
                            {risk.category?.replace('_', ' ') || 'Uncategorized'}
                          </span>
                        </div>
                        
                        <p className="text-gray-600 text-sm">{risk.description}</p>
                        
                        {/* Risk Scores with European Formatting */}
                        <div className="mt-3 flex items-center space-x-6 text-sm">
                          <div>
                            <span className="text-gray-500">Inherent Score:</span>
                            <span className="ml-1 font-medium">
                              {formatNumber(risk.inherent_score, { decimals: 2, showDecimals: true })} 
                              <span className="text-gray-400 ml-1">
                                (L{formatNumber(risk.likelihood, { decimals: 1, showDecimals: true })}% × I{formatNumber(risk.impact, { decimals: 2, showDecimals: true })} {risk.impact_unit})
                              </span>
                            </span>
                          </div>
                          
                          {risk.residual_score && (
                            <div>
                              <span className="text-gray-500">Residual Score:</span>
                              <span className="ml-1 font-medium">
                                {formatNumber(risk.residual_score, { decimals: 2, showDecimals: true })}
                                <span className="text-gray-400 ml-1">
                                  (L{formatNumber(risk.residual_likelihood, { decimals: 1, showDecimals: true })}% × I{formatNumber(risk.residual_impact, { decimals: 2, showDecimals: true })})
                                </span>
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                      
                      {/* Action Buttons */}
                      <div className="flex space-x-2">
                        <button
                          onClick={() => handleViewHistory(risk)}
                          className="px-3 py-1 bg-purple-100 text-purple-700 rounded hover:bg-purple-200 text-sm"
                          title="View version history"
                        >
                          📋 History
                        </button>
                        <button
                          onClick={() => {
                            setEditingRisk(risk);
                            setShowForm(true);
                          }}
                          className="px-3 py-1 bg-blue-100 text-blue-700 rounded hover:bg-blue-200 text-sm"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => handleDeleteRisk(risk.id)}
                          className="px-3 py-1 bg-red-100 text-red-700 rounded hover:bg-red-200 text-sm"
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  </div>
                  
                  {/* KRI Information with Ascending/Descending Logic */}
                  {kriInfo && (
                    <div className="px-6 py-3 bg-gray-50 border-b border-gray-200">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                          <div>
                            <span className="text-sm font-medium text-gray-700">KRI: {kriInfo.name}</span>
                            <span className="ml-2 inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                              {kriInfo.logic === 'ascending' ? '📈 Higher = More Risk' : '📉 Lower = More Risk'}
                            </span>
                          </div>
                          
                          {kriInfo.currentValue !== undefined && (
                            <div className="text-sm">
                              <span className="text-gray-500">Current:</span>
                              <span className="ml-1 font-medium">
                                {formatNumber(kriInfo.currentValue, { decimals: 2, showDecimals: true })} {kriInfo.unit}
                              </span>
                            </div>
                          )}
                        </div>
                        
                        {/* KRI Thresholds */}
                        <div className="flex items-center space-x-4 text-xs">
                          <div className="text-center">
                            <div className="text-green-700 font-medium">Reference</div>
                            <div>{formatNumber(kriInfo.reference, { decimals: 2, showDecimals: true })} {kriInfo.unit}</div>
                          </div>
                          <div className="text-center">
                            <div className="text-yellow-700 font-medium">In-Tolerance</div>
                            <div>{formatNumber(kriInfo.in_tolerance, { decimals: 2, showDecimals: true })} {kriInfo.unit}</div>
                          </div>
                          <div className="text-center">
                            <div className="text-red-700 font-medium">Out-of-Tolerance</div>
                            <div>{formatNumber(kriInfo.out_of_tolerance, { decimals: 2, showDecimals: true })} {kriInfo.unit}</div>
                          </div>
                        </div>
                      </div>

                      {/* KRI Appetite Status */}
                      {risk.kri_appetite_status && (
                        <div className="mt-2">
                          <span className="text-sm text-gray-600">KRI Status: </span>
                          <span 
                            className="px-2 py-1 rounded-full text-xs font-medium"
                            style={{
                              backgroundColor: risk.kri_appetite_status.color_rgb,
                              color: ['very_low', 'low'].includes(risk.kri_appetite_status.level) ? 'black' : 'white'
                            }}
                          >
                            {risk.kri_appetite_status.label}
                          </span>
                          <span className="ml-2 text-xs text-gray-500">
                            {risk.kri_appetite_status.description}
                          </span>
                        </div>
                      )}
                    </div>
                  )}
                  
                  {/* Risk Details */}
                  <div className="px-6 py-4">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                      <div>
                        <div className="text-gray-500 mb-1">Owner</div>
                        <div className="font-medium">{risk.owner_name}</div>
                        <div className="text-gray-400">{risk.owner_email}</div>
                      </div>
                      
                      <div>
                        <div className="text-gray-500 mb-1">Status & Department</div>
                        <div className="flex items-center space-x-2">
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                            risk.status === 'active' ? 'bg-green-100 text-green-800' :
                            risk.status === 'monitoring' ? 'bg-yellow-100 text-yellow-800' :
                            'bg-gray-100 text-gray-800'
                          }`}>
                            {risk.status || 'Unknown'}
                          </span>
                          <span className="text-gray-600">{risk.department || 'N/A'}</span>
                        </div>
                      </div>
                      
                      <div>
                        <div className="text-gray-500 mb-1">Last Updated</div>
                        <div className="font-medium">
                          {risk.updated_at ? new Date(risk.updated_at).toLocaleDateString() : 'N/A'}
                        </div>
                      </div>
                    </div>
                    
                    {/* Tags */}
                    {risk.tags && risk.tags.length > 0 && (
                      <div className="mt-4">
                        <div className="text-gray-500 text-sm mb-2">Tags</div>
                        <div className="flex flex-wrap gap-2">
                          {risk.tags.map((tag, index) => (
                            <span key={index} className="px-2 py-1 bg-blue-100 text-blue-800 rounded-full text-xs">
                              {tag}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
        
        {/* Risk Form Modal */}
        {(showForm || editingRisk) && (
          <RiskForm
            risk={editingRisk}
            onCancel={() => {
              setShowForm(false);
              setEditingRisk(null);
            }}
            onSave={handleSaveRisk}
            selectedEnterprise={selectedEnterprise}
            enterprises={enterprises}
          />
        )}

        {/* Version History Modal */}
        {showVersionHistory && selectedRiskForHistory && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white rounded-xl shadow-xl max-w-6xl w-full max-h-[90vh] overflow-hidden">
              <div className="p-6 border-b border-gray-200 flex justify-between items-center">
                <div>
                  <h2 className="text-2xl font-bold text-gray-900">Version History</h2>
                  <p className="text-gray-600 mt-1">
                    {selectedRiskForHistory.title} - {riskVersions.length} versions
                  </p>
                </div>
                <button
                  onClick={() => {
                    setShowVersionHistory(false);
                    setSelectedRiskForHistory(null);
                    setRiskVersions([]);
                    setVersionAuditLog([]);
                  }}
                  className="text-gray-400 hover:text-gray-600"
                >
                  ✕
                </button>
              </div>
              
              <div className="flex h-[600px]">
                {/* Version List */}
                <div className="w-1/2 border-r border-gray-200 overflow-y-auto">
                  <div className="p-4">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">Version Timeline</h3>
                    
                    {loadingVersions ? (
                      <div className="flex justify-center py-8">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                      </div>
                    ) : riskVersions.length === 0 ? (
                      <div className="text-center py-8 text-gray-500">
                        <p>No version history available</p>
                        <p className="text-sm mt-2">Versions are created when risks are updated</p>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {/* Current Version */}
                        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                          <div className="flex justify-between items-start">
                            <div>
                              <div className="flex items-center space-x-2">
                                <span className="font-medium text-green-800">Current Version</span>
                                <span className="px-2 py-1 bg-green-100 text-green-800 rounded-full text-xs">
                                  Active
                                </span>
                              </div>
                              <p className="text-sm text-gray-600 mt-1">
                                Last updated: {new Date(selectedRiskForHistory.updated_at).toLocaleString()}
                              </p>
                              <div className="text-sm text-gray-800 mt-2">
                                <div>Title: {selectedRiskForHistory.title}</div>
                                <div>Score: {selectedRiskForHistory.inherent_score}</div>
                                <div>Status: {selectedRiskForHistory.status}</div>
                              </div>
                            </div>
                          </div>
                        </div>

                        {/* Historical Versions */}
                        {riskVersions.map((version) => (
                          <div key={version.version_number} className="bg-white border border-gray-200 rounded-lg p-4 hover:bg-gray-50">
                            <div className="flex justify-between items-start">
                              <div className="flex-1">
                                <div className="flex items-center space-x-2">
                                  <span className="font-medium text-gray-900">Version {version.version_number}</span>
                                  <span className="text-xs text-gray-500">
                                    {new Date(version.updated_at).toLocaleString()}
                                  </span>
                                </div>
                                <p className="text-sm text-gray-600">
                                  Updated by: {version.updated_by_name}
                                </p>
                                <div className="text-sm text-gray-700 mt-2">
                                  <div className="truncate">Title: {version.title}</div>
                                  <div>Score: {version.inherent_score}</div>
                                  <div>Status: {version.status}</div>
                                </div>
                              </div>
                              
                              <div className="flex space-x-2 ml-4">
                                <button
                                  onClick={() => handleCompareVersions(selectedRiskForHistory.id, version.version_number, 'current')}
                                  className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs hover:bg-blue-200"
                                >
                                  Compare
                                </button>
                                <button
                                  onClick={() => handleRollbackVersion(selectedRiskForHistory.id, version.version_number)}
                                  className="px-2 py-1 bg-orange-100 text-orange-700 rounded text-xs hover:bg-orange-200"
                                >
                                  Rollback
                                </button>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* Audit Log */}
                <div className="w-1/2 overflow-y-auto">
                  <div className="p-4">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">Audit Trail</h3>
                    
                    {versionAuditLog.length === 0 ? (
                      <div className="text-center py-8 text-gray-500">
                        <p>No audit records available</p>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {versionAuditLog.map((audit, index) => (
                          <div key={index} className="bg-gray-50 rounded-lg p-3">
                            <div className="flex items-center space-x-2 mb-2">
                              <span className="text-sm font-medium text-gray-900">
                                {audit.action.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                              </span>
                              <span className="px-2 py-1 bg-gray-200 text-gray-700 rounded-full text-xs">
                                {new Date(audit.timestamp).toLocaleString()}
                              </span>
                            </div>
                            <p className="text-sm text-gray-600">
                              By: {audit.user_name}
                            </p>
                            {audit.details && (
                              <div className="text-xs text-gray-500 mt-1">
                                {JSON.stringify(audit.details, null, 2)}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Version Comparison Modal */}
        {showVersionComparison && comparisonResult && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white rounded-xl shadow-xl max-w-7xl w-full max-h-[90vh] overflow-hidden">
              <div className="p-6 border-b border-gray-200 flex justify-between items-center">
                <div>
                  <h2 className="text-2xl font-bold text-gray-900">Version Comparison</h2>
                  <p className="text-gray-600 mt-1">
                    Comparing Version {comparisonResult.version1?.version_number} vs {comparisonResult.version2?.version_number || 'Current'}
                    - {comparisonResult.differences_count} differences found
                  </p>
                </div>
                <button
                  onClick={() => {
                    setShowVersionComparison(false);
                    setComparisonResult(null);
                  }}
                  className="text-gray-400 hover:text-gray-600"
                >
                  ✕
                </button>
              </div>
              
              <div className="overflow-y-auto max-h-[600px]">
                {comparisonResult.differences_count === 0 ? (
                  <div className="p-8 text-center">
                    <div className="text-green-600 text-4xl mb-4">✓</div>
                    <h3 className="text-lg font-medium text-gray-900 mb-2">No Differences Found</h3>
                    <p className="text-gray-600">Both versions have identical content.</p>
                  </div>
                ) : (
                  <div className="p-6">
                    <div className="mb-6">
                      <h3 className="text-lg font-semibold text-gray-900 mb-4">
                        Field Differences ({comparisonResult.differences_count})
                      </h3>
                      
                      <div className="space-y-4">
                        {comparisonResult.differences.map((diff, index) => (
                          <div key={index} className="bg-gray-50 rounded-lg p-4 border">
                            <div className="font-medium text-gray-900 mb-2 capitalize">
                              {diff.field.replace('_', ' ')}
                            </div>
                            
                            <div className="grid grid-cols-2 gap-4">
                              <div className="bg-red-50 border border-red-200 rounded p-3">
                                <div className="text-sm font-medium text-red-800 mb-1">
                                  Version {comparisonResult.version1?.version_number} (Old)
                                </div>
                                <div className="text-sm text-gray-700 break-words">
                                  {diff.version1_value !== null ? String(diff.version1_value) : 'null'}
                                </div>
                              </div>
                              
                              <div className="bg-green-50 border border-green-200 rounded p-3">
                                <div className="text-sm font-medium text-green-800 mb-1">
                                  Version {comparisonResult.version2?.version_number || 'Current'} (New)
                                </div>
                                <div className="text-sm text-gray-700 break-words">
                                  {diff.version2_value !== null ? String(diff.version2_value) : 'null'}
                                </div>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

// Enhanced Risk Appetite Page with Multi-Enterprise Support
const RiskAppetite = () => {
  const { user } = useAuth();
  const [enterprises, setEnterprises] = useState([]);
  const [selectedEnterprise, setSelectedEnterprise] = useState('default');
  const [appetites, setAppetites] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editing, setEditing] = useState(null);
  const [editingStatement, setEditingStatement] = useState(null);
  const [editingKRI, setEditingKRI] = useState(null);
  const [showAddEnterprise, setShowAddEnterprise] = useState(false);
  const [newEnterpriseName, setNewEnterpriseName] = useState('');
  
  // Category management state
  const [categories, setCategories] = useState([]);
  const [showAddCategory, setShowAddCategory] = useState(false);
  const [categoryUsage, setCategoryUsage] = useState({});
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(null);
  const [newCategoryData, setNewCategoryData] = useState({
    key: '',
    name: '',
    description: '',
    statement: '',
    score_thresholds: { low: 8, medium: 15, high: 25 }
  });

  // Initialize enterprises and load risk appetite data from backend
  useEffect(() => {
    const initializeData = async () => {
      try {
        setLoading(true);
        setError(null);
        
        // Initialize with default enterprise if none exist
        const defaultEnterprises = [
          { id: 'default', name: 'Default Enterprise', description: 'Default enterprise configuration' },
          { id: 'subsidiary1', name: 'European Subsidiary', description: 'European operations subsidiary' },
          { id: 'subsidiary2', name: 'Asian Operations', description: 'Asian market operations' }
        ];
        
        setEnterprises(defaultEnterprises);
        
        // Load risk appetite data from backend
        await fetchRiskAppetiteData();
        
        // Load category usage if admin
        if (user?.role === 'admin') {
          await fetchCategoryUsage();
        }
        
      } catch (error) {
        console.error('Error initializing risk appetite data:', error);
        setError('Failed to load risk appetite data');
      } finally {
        setLoading(false);
      }
    };

    initializeData();
  }, [user]);

  // Fetch risk appetite data from backend
  const fetchRiskAppetiteData = async () => {
    try {
      const response = await axios.get(`${API}/risk-appetite/kri-thresholds`);
      const data = response.data.kri_thresholds;
      
      // Transform backend data to match frontend structure
      const transformedData = {};
      const dynamicCategories = [];
      
      Object.keys(data).forEach(categoryKey => {
        const category = data[categoryKey];
        transformedData[categoryKey] = {
          low: category.score_thresholds?.low || 8,
          medium: category.score_thresholds?.medium || 15, 
          high: category.score_thresholds?.high || 25,
          statement: category.statement || '',
          kris: category.kris || []
        };
        
        // Build categories array from backend data
        const categoryNames = {
          'financial': 'Financial',
          'operational': 'Operational', 
          'market': 'Market',
          'compliance_reputational': 'Compliance/Reputational',
          'strategic': 'Strategic',
          'external': 'External'
        };
        
        const categoryDescriptions = {
          'financial': 'Financial and budget-related risks',
          'operational': 'Day-to-day operational risks and processes',
          'market': 'Market conditions and competitive risks',
          'compliance_reputational': 'Regulatory compliance and reputation risks',
          'strategic': 'Risks affecting long-term strategy and objectives',
          'external': 'External environmental and systemic risks'
        };
        
        dynamicCategories.push({
          key: categoryKey,
          name: categoryNames[categoryKey] || categoryKey.charAt(0).toUpperCase() + categoryKey.slice(1).replace('_', '/'),
          description: categoryDescriptions[categoryKey] || `${categoryKey} related risks`
        });
      });
      
      // Set categories from backend data
      setCategories(dynamicCategories);
      
      // Set the transformed data for all enterprises (in real app, this would be per enterprise)
      setAppetites({
        'default': transformedData,
        'subsidiary1': transformedData,
        'subsidiary2': transformedData
      });
      
    } catch (error) {
      console.error('Error fetching risk appetite data:', error);
      // If fetch fails, initialize with default data
      const defaultAppetites = getDefaultAppetites();
      const defaultCategories = [
        { key: 'financial', name: 'Financial', description: 'Financial and budget-related risks' },
        { key: 'operational', name: 'Operational', description: 'Day-to-day operational risks and processes' },
        { key: 'market', name: 'Market', description: 'Market conditions and competitive risks' },
        { key: 'compliance_reputational', name: 'Compliance/Reputational', description: 'Regulatory compliance and reputation risks' },
        { key: 'strategic', name: 'Strategic', description: 'Risks affecting long-term strategy and objectives' },
        { key: 'external', name: 'External', description: 'External environmental and systemic risks' }
      ];
      
      setCategories(defaultCategories);
      setAppetites({ 
        'default': defaultAppetites,
        'subsidiary1': getDefaultAppetites(),
        'subsidiary2': getDefaultAppetites()
      });
    }
  };

  // Enhanced default appetites with new KRI structure
  const getDefaultAppetites = () => ({
    financial: { 
      low: 8, medium: 15, high: 25,
      statement: "We have a moderate appetite for financial risks that support strategic growth while maintaining financial stability and regulatory capital requirements.",
      kris: [
        { 
          id: 1, 
          name: "EBITDA", 
          unit: "TL", 
          logic: "ascending", // Higher values = increasing risk
          reference: 100000, 
          in_tolerance: 200000, 
          out_of_tolerance: 300000,
          description: "Earnings before interest, taxes, depreciation, and amortization"
        },
        { 
          id: 2, 
          name: "Return on Equity (ROE)", 
          unit: "%", 
          logic: "descending", // Lower values = increasing risk
          reference: 15, 
          in_tolerance: 12, 
          out_of_tolerance: 8,
          description: "Return on equity ratio"
        }
      ]
    },
    operational: { 
      low: 6, medium: 10, high: 16,
      statement: "We maintain a low appetite for operational risks that could impact service delivery, data security, or regulatory compliance.",
      kris: [
        { 
          id: 1, 
          name: "System Uptime", 
          unit: "%", 
          logic: "descending",
          reference: 99.9, 
          in_tolerance: 99.5, 
          out_of_tolerance: 98.0,
          description: "System availability percentage"
        },
        { 
          id: 2, 
          name: "Process Error Rate", 
          unit: "%", 
          logic: "ascending",
          reference: 0.1, 
          in_tolerance: 0.2, 
          out_of_tolerance: 0.5,
          description: "Percentage of process errors"
        }
      ]
    },
    market: { 
      low: 8, medium: 14, high: 22,
      statement: "We accept moderate market risk exposure in line with our diversification strategy and market position.",
      kris: [
        { 
          id: 1, 
          name: "Market Share", 
          unit: "%", 
          logic: "descending",
          reference: 15, 
          in_tolerance: 13, 
          out_of_tolerance: 11,
          description: "Company market share percentage"
        },
        { 
          id: 2, 
          name: "Revenue Volatility", 
          unit: "%", 
          logic: "ascending",
          reference: 10, 
          in_tolerance: 15, 
          out_of_tolerance: 20,
          description: "Revenue volatility percentage"
        }
      ]
    },
    compliance_reputational: { 
      low: 4, medium: 8, high: 12,
      statement: "We have zero tolerance for compliance breaches and maintain strict controls to protect our reputation and regulatory standing.",
      kris: [
        { 
          id: 1, 
          name: "Regulatory Violations", 
          unit: "count", 
          logic: "ascending",
          reference: 0, 
          in_tolerance: 1, 
          out_of_tolerance: 2,
          description: "Number of regulatory violations"
        },
        { 
          id: 2, 
          name: "Customer Complaints", 
          unit: "per 1000", 
          logic: "ascending",
          reference: 2, 
          in_tolerance: 5, 
          out_of_tolerance: 10,
          description: "Customer complaints per 1000 customers"
        }
      ]
    },
    strategic: { 
      low: 8, medium: 12, high: 20,
      statement: "We accept strategic risks that align with our long-term objectives and provide sustainable competitive advantage.",
      kris: [
        { 
          id: 1, 
          name: "Strategic Initiative Success Rate", 
          unit: "%", 
          logic: "descending",
          reference: 80, 
          in_tolerance: 70, 
          out_of_tolerance: 60,
          description: "Success rate of strategic initiatives"
        },
        { 
          id: 2, 
          name: "Innovation Investment", 
          unit: "% of revenue", 
          logic: "descending",
          reference: 15, 
          in_tolerance: 10, 
          out_of_tolerance: 5,
          description: "Innovation investment as percentage of revenue"
        }
      ]
    },
    external: { 
      low: 10, medium: 16, high: 25,
      statement: "We monitor and prepare for external risks while accepting that some environmental and systemic risks are beyond our direct control.",
      kris: [
        { 
          id: 1, 
          name: "Supply Chain Disruption", 
          unit: "days per year", 
          logic: "ascending",
          reference: 2, 
          in_tolerance: 5, 
          out_of_tolerance: 10,
          description: "Days of supply chain disruption per year"
        },
        { 
          id: 2, 
          name: "ESG Score", 
          unit: "score", 
          logic: "descending",
          reference: 85, 
          in_tolerance: 75, 
          out_of_tolerance: 65,
          description: "Environmental, Social, Governance score"
        }
      ]
    }
  });

  // Get current enterprise's appetites
  const currentAppetites = appetites[selectedEnterprise] || {};

  // Admin-only functions for category management
  const fetchCategoryUsage = async () => {
    try {
      const response = await axios.get(`${API}/risk-appetite/categories/usage`);
      setCategoryUsage(response.data.categories);
    } catch (error) {
      console.error('Error fetching category usage:', error);
    }
  };

  const handleCreateCategory = async () => {
    try {
      if (!newCategoryData.key || !newCategoryData.name || !newCategoryData.statement) {
        alert('Please fill in all required fields');
        return;
      }

      await axios.post(`${API}/risk-appetite/categories`, newCategoryData);
      
      // Refresh data
      await fetchRiskAppetiteData();
      await fetchCategoryUsage();
      
      // Reset form and close modal
      setNewCategoryData({
        key: '',
        name: '',
        description: '',
        statement: '',
        score_thresholds: { low: 8, medium: 15, high: 25 }
      });
      setShowAddCategory(false);
      
      alert('Category created successfully!');
    } catch (error) {
      console.error('Error creating category:', error);
      alert(error.response?.data?.detail || 'Error creating category');
    }
  };

  const handleDeleteCategory = async (categoryKey) => {
    try {
      await axios.delete(`${API}/risk-appetite/categories/${categoryKey}`);
      
      // Refresh data
      await fetchRiskAppetiteData();
      await fetchCategoryUsage();
      
      setShowDeleteConfirm(null);
      alert('Category deleted successfully!');
    } catch (error) {
      console.error('Error deleting category:', error);
      alert(error.response?.data?.detail || 'Error deleting category');
    }
  };

  // Add new enterprise
  const handleAddEnterprise = () => {
    if (newEnterpriseName.trim()) {
      const newId = `enterprise_${Date.now()}`;
      const newEnterprise = {
        id: newId,
        name: newEnterpriseName.trim(),
        description: `${newEnterpriseName.trim()} configuration`
      };
      
      setEnterprises(prev => [...prev, newEnterprise]);
      setAppetites(prev => ({
        ...prev,
        [newId]: getDefaultAppetites()
      }));
      
      setNewEnterpriseName('');
      setShowAddEnterprise(false);
      setSelectedEnterprise(newId);
    }
  };

  // Save risk appetite statement for current enterprise
  const handleStatementSave = async (category) => {
    try {
      // Transform current appetites back to backend format
      const currentAppetiteData = appetites[selectedEnterprise];
      const backendData = {};
      
      Object.keys(currentAppetiteData).forEach(categoryKey => {
        const appetite = currentAppetiteData[categoryKey];
        backendData[categoryKey] = {
          statement: appetite.statement,
          score_thresholds: {
            low: appetite.low,
            medium: appetite.medium,
            high: appetite.high
          },
          kris: appetite.kris
        };
      });
      
      // Send the updated appetites to the backend
      const response = await axios.put(`${API}/risk-appetite/kri-thresholds`, backendData);
      
      setEditingStatement(null);
      
      // Show success message
      const successMessage = document.createElement('div');
      successMessage.className = 'fixed top-4 right-4 bg-green-500 text-white px-4 py-2 rounded-lg shadow-lg z-50';
      successMessage.textContent = `${enterprises.find(e => e.id === selectedEnterprise)?.name} risk appetite statement saved successfully`;
      document.body.appendChild(successMessage);
      
      setTimeout(() => {
        if (document.body.contains(successMessage)) {
          document.body.removeChild(successMessage);
        }
      }, 3000);
      
    } catch (error) {
      console.error('Error saving statement:', error);
      
      // Show error message
      const errorMessage = document.createElement('div');
      errorMessage.className = 'fixed top-4 right-4 bg-red-500 text-white px-4 py-2 rounded-lg shadow-lg z-50';
      errorMessage.textContent = 'Error saving risk appetite statement. Please try again.';
      document.body.appendChild(errorMessage);
      
      setTimeout(() => {
        if (document.body.contains(errorMessage)) {
          document.body.removeChild(errorMessage);
        }
      }, 3000);
    }
  };

  // Save KRI configuration for current enterprise
  const handleKRISave = async (category) => {
    try {
      // Transform current appetites back to backend format
      const currentAppetiteData = appetites[selectedEnterprise];
      const backendData = {};
      
      Object.keys(currentAppetiteData).forEach(categoryKey => {
        const appetite = currentAppetiteData[categoryKey];
        backendData[categoryKey] = {
          statement: appetite.statement,
          score_thresholds: {
            low: appetite.low,
            medium: appetite.medium,
            high: appetite.high
          },
          kris: appetite.kris
        };
      });
      
      // Send the updated appetites to the backend
      const response = await axios.put(`${API}/risk-appetite/kri-thresholds`, backendData);
      
      setEditingKRI(null);
      
      // Show success message
      const successMessage = document.createElement('div');
      successMessage.className = 'fixed top-4 right-4 bg-green-500 text-white px-4 py-2 rounded-lg shadow-lg z-50';
      successMessage.textContent = `${enterprises.find(e => e.id === selectedEnterprise)?.name} KRI configuration saved successfully`;
      document.body.appendChild(successMessage);
      
      setTimeout(() => {
        if (document.body.contains(successMessage)) {
          document.body.removeChild(successMessage);
        }
      }, 3000);
      
    } catch (error) {
      console.error('Error saving KRIs:', error);
      
      // Show error message
      const errorMessage = document.createElement('div');
      errorMessage.className = 'fixed top-4 right-4 bg-red-500 text-white px-4 py-2 rounded-lg shadow-lg z-50';
      errorMessage.textContent = 'Error saving KRI configuration. Please try again.';
      document.body.appendChild(errorMessage);
      
      setTimeout(() => {
        if (document.body.contains(errorMessage)) {
          document.body.removeChild(errorMessage);
        }
      }, 3000);
    }
  };

  // Update risk appetite levels for current enterprise
  const handleChange = (category, level, value) => {
    setAppetites(prev => ({
      ...prev,
      [selectedEnterprise]: {
        ...prev[selectedEnterprise],
        [category]: {
          ...prev[selectedEnterprise][category],
          [level]: parseInt(value)
        }
      }
    }));
  };

  // Save appetite levels to backend
  const handleSave = async (category) => {
    try {
      // Transform current appetites back to backend format
      const currentAppetiteData = appetites[selectedEnterprise];
      const backendData = {};
      
      Object.keys(currentAppetiteData).forEach(categoryKey => {
        const appetite = currentAppetiteData[categoryKey];
        backendData[categoryKey] = {
          statement: appetite.statement,
          score_thresholds: {
            low: appetite.low,
            medium: appetite.medium,
            high: appetite.high
          },
          kris: appetite.kris
        };
      });
      
      // Send the updated appetites to the backend
      const response = await axios.put(`${API}/risk-appetite/kri-thresholds`, backendData);
      
      setEditing(null);
      
      // Show success message
      const successMessage = document.createElement('div');
      successMessage.className = 'fixed top-4 right-4 bg-green-500 text-white px-4 py-2 rounded-lg shadow-lg z-50';
      successMessage.textContent = `${enterprises.find(e => e.id === selectedEnterprise)?.name} risk appetite levels saved successfully`;
      document.body.appendChild(successMessage);
      
      setTimeout(() => {
        if (document.body.contains(successMessage)) {
          document.body.removeChild(successMessage);
        }
      }, 3000);
      
    } catch (error) {
      console.error('Error saving appetite levels:', error);
      
      // Show error message
      const errorMessage = document.createElement('div');
      errorMessage.className = 'fixed top-4 right-4 bg-red-500 text-white px-4 py-2 rounded-lg shadow-lg z-50';
      errorMessage.textContent = 'Error saving risk appetite levels. Please try again.';
      document.body.appendChild(errorMessage);
      
      setTimeout(() => {
        if (document.body.contains(errorMessage)) {
          document.body.removeChild(errorMessage);
        }
      }, 3000);
    }
  };

  // Update risk appetite statement for current enterprise
  const handleStatementChange = (category, value) => {
    setAppetites(prev => ({
      ...prev,
      [selectedEnterprise]: {
        ...prev[selectedEnterprise],
        [category]: {
          ...prev[selectedEnterprise][category],
          statement: value
        }
      }
    }));
  };

  // Update KRI configuration for current enterprise
  const handleKRIChange = (category, kriIndex, field, value) => {
    setAppetites(prev => ({
      ...prev,
      [selectedEnterprise]: {
        ...prev[selectedEnterprise],
        [category]: {
          ...prev[selectedEnterprise][category],
          kris: prev[selectedEnterprise][category].kris.map((kri, index) => 
            index === kriIndex ? { ...kri, [field]: value } : kri
          )
        }
      }
    }));
  };

  // Add new KRI to current enterprise category
  const addNewKRI = (category) => {
    const newKRI = {
      id: Date.now(),
      name: "New KRI",
      unit: "%",
      logic: "ascending",
      reference: 0,
      in_tolerance: 0,
      out_of_tolerance: 0,
      description: "Description for new KRI"
    };
    
    setAppetites(prev => ({
      ...prev,
      [selectedEnterprise]: {
        ...prev[selectedEnterprise],
        [category]: {
          ...prev[selectedEnterprise][category],
          kris: [...(prev[selectedEnterprise][category].kris || []), newKRI]
        }
      }
    }));
  };

  // Remove KRI from current enterprise category
  const removeKRI = (category, kriIndex) => {
    setAppetites(prev => ({
      ...prev,
      [selectedEnterprise]: {
        ...prev[selectedEnterprise],
        [category]: {
          ...prev[selectedEnterprise][category],
          kris: prev[selectedEnterprise][category].kris.filter((_, index) => index !== kriIndex)
        }
      }
    }));
  };

  // Get KRI risk status based on logic type
  const getKRIRiskStatus = (kri, currentValue = null) => {
    if (currentValue === null) {
      return { status: 'unknown', label: 'No Data', color: 'gray' };
    }

    const { logic, reference, in_tolerance, out_of_tolerance } = kri;
    
    if (logic === 'ascending') {
      // Higher values = increasing risk
      if (currentValue <= reference) {
        return { status: 'low', label: 'On Target', color: 'green' };
      } else if (currentValue <= in_tolerance) {
        return { status: 'medium', label: 'In Tolerance', color: 'yellow' };
      } else {
        return { status: 'high', label: 'Out of Tolerance', color: 'red' };
      }
    } else {
      // Descending logic - Lower values = increasing risk  
      if (currentValue >= reference) {
        return { status: 'low', label: 'On Target', color: 'green' };
      } else if (currentValue >= in_tolerance) {
        return { status: 'medium', label: 'In Tolerance', color: 'yellow' };
      } else {
        return { status: 'high', label: 'Out of Tolerance', color: 'red' };
      }
    }
  };

  const getStatusColor = (color) => {
    switch (color) {
      case 'green': return 'bg-green-100 text-green-800 border-green-200';
      case 'yellow': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'red': return 'bg-red-100 text-red-800 border-red-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header with Enterprise Selection */}
        <div className="mb-8">
          <div className="flex justify-between items-start">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Risk Appetite Framework</h1>
              <p className="text-gray-600 mt-1">Configure risk appetite statements and KRI thresholds for multiple enterprises</p>
            </div>
            
            {/* Enterprise Selection */}
            <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-200">
              <label className="block text-sm font-medium text-gray-700 mb-2">Select Enterprise</label>
              <div className="flex space-x-2">
                <select
                  value={selectedEnterprise}
                  onChange={(e) => setSelectedEnterprise(e.target.value)}
                  className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm min-w-48"
                >
                  {enterprises.map(enterprise => (
                    <option key={enterprise.id} value={enterprise.id}>
                      {enterprise.name}
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => setShowAddEnterprise(true)}
                  className="px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm whitespace-nowrap"
                >
                  + Add Enterprise
                </button>
              </div>
              {selectedEnterprise && enterprises.find(e => e.id === selectedEnterprise) && (
                <p className="text-xs text-gray-500 mt-1">
                  {enterprises.find(e => e.id === selectedEnterprise).description}
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Add Enterprise Modal */}
        {showAddEnterprise && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Add New Enterprise</h2>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Enterprise Name</label>
                  <input
                    type="text"
                    value={newEnterpriseName}
                    onChange={(e) => setNewEnterpriseName(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="e.g., European Subsidiary"
                  />
                </div>
                <div className="flex justify-end space-x-2">
                  <button
                    onClick={() => {
                      setShowAddEnterprise(false);
                      setNewEnterpriseName('');
                    }}
                    className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleAddEnterprise}
                    disabled={!newEnterpriseName.trim()}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
                  >
                    Add Enterprise
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Loading State */}
        {loading && (
          <div className="flex justify-center items-center py-12">
            <div className="text-center">
              <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
              <p className="mt-2 text-gray-600">Loading risk appetite data...</p>
            </div>
          </div>
        )}

        {/* Error State */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
            <div className="flex">
              <div className="flex-shrink-0">
                <span className="text-red-400">⚠️</span>
              </div>
              <div className="ml-3">
                <h3 className="text-sm font-medium text-red-800">Error Loading Risk Appetite</h3>
                <div className="mt-2 text-sm text-red-700">
                  <p>{error}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Main Content */}
        {!loading && selectedEnterprise && currentAppetites && Object.keys(currentAppetites).length > 0 && (
          <div className="space-y-8">
            {/* Current Enterprise Info */}
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
              <div className="flex justify-between items-center">
                <div>
                  <h2 className="text-lg font-semibold text-blue-900">
                    📊 {enterprises.find(e => e.id === selectedEnterprise)?.name} - Risk Appetite Configuration
                  </h2>
                  <p className="text-blue-700 text-sm mt-1">
                    Configure risk appetite statements and KRI thresholds specific to this enterprise
                  </p>
                </div>
                
                {/* Admin Controls */}
                {user?.role === 'admin' && (
                  <div className="flex space-x-2">
                    <button
                      onClick={() => setShowAddCategory(true)}
                      className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm font-medium"
                    >
                      + Add Category
                    </button>
                  </div>
                )}
              </div>
            </div>

            {categories.map((category) => {
              const categoryData = currentAppetites[category.key];
              if (!categoryData) return null;

              return (
                <div key={category.key} className="bg-white rounded-lg shadow-sm overflow-hidden">
                  {/* Category Header */}
                  <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
                    <div className="flex justify-between items-center">
                      <div>
                        <h2 className="text-xl font-semibold text-gray-900">{category.name} Risk</h2>
                        <p className="text-sm text-gray-600 mt-1">{category.description}</p>
                      </div>
                      <div className="flex space-x-2">
                        <button
                          onClick={() => setEditingStatement(editingStatement === category.key ? null : category.key)}
                          className="px-3 py-1 text-sm text-blue-600 hover:bg-blue-50 rounded"
                        >
                          {editingStatement === category.key ? 'Cancel' : 'Edit Statement'}
                        </button>
                        
                        {/* Admin Delete Button */}
                        {user?.role === 'admin' && categoryUsage[category.key]?.can_delete && (
                          <button
                            onClick={() => setShowDeleteConfirm(category.key)}
                            className="px-3 py-1 text-sm text-red-600 hover:bg-red-50 rounded"
                            title={`Delete ${category.name} category`}
                          >
                            🗑️ Delete
                          </button>
                        )}
                        
                        {/* Show usage info for admin */}
                        {user?.role === 'admin' && categoryUsage[category.key] && (
                          <span className="px-2 py-1 text-xs bg-gray-100 text-gray-600 rounded">
                            {categoryUsage[category.key].risk_count} risks
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="p-6 space-y-6">
                    {/* Risk Appetite Statement */}
                    <div>
                      <div className="flex justify-between items-center mb-3">
                        <h3 className="text-lg font-medium text-gray-900">Risk Appetite Statement</h3>
                      </div>
                      
                      {editingStatement === category.key ? (
                        <div>
                          <textarea
                            value={categoryData.statement}
                            onChange={(e) => handleStatementChange(category.key, e.target.value)}
                            rows="4"
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="Enter risk appetite statement..."
                          />
                          <div className="flex justify-end mt-3 space-x-2">
                            <button
                              onClick={() => setEditingStatement(null)}
                              className="px-3 py-1 text-gray-600 hover:bg-gray-100 rounded text-sm"
                            >
                              Cancel
                            </button>
                            <button
                              onClick={() => handleStatementSave(category.key)}
                              className="px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm"
                            >
                              Save Statement
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                          <p className="text-blue-900 leading-relaxed">
                            {categoryData.statement}
                          </p>
                        </div>
                      )}
                    </div>

                    {/* Key Risk Indicators */}
                    <div>
                      <div className="flex justify-between items-center mb-4">
                        <h3 className="text-lg font-medium text-gray-900">Key Risk Indicators (KRIs)</h3>
                        <div className="flex space-x-2">
                          <button
                            onClick={() => addNewKRI(category.key)}
                            className="px-3 py-1 text-sm bg-green-600 text-white rounded hover:bg-green-700"
                          >
                            + Add KRI
                          </button>
                          <button
                            onClick={() => setEditingKRI(editingKRI === category.key ? null : category.key)}
                            className="px-3 py-1 text-sm text-blue-600 hover:bg-blue-50 rounded"
                          >
                            {editingKRI === category.key ? 'Finish Editing' : 'Edit KRIs'}
                          </button>
                        </div>
                      </div>

                      <div className="space-y-4">
                        {categoryData.kris && categoryData.kris.map((kri, kriIndex) => {
                          
                          return (
                            <div key={kri.id} className="border border-gray-200 rounded-lg p-4">
                              {editingKRI === category.key ? (
                                <div className="space-y-4">
                                  <div className="flex justify-between items-start">
                                    <div className="flex-1 grid grid-cols-1 md:grid-cols-3 gap-4">
                                      <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-1">KRI Name</label>
                                        <input
                                          type="text"
                                          value={kri.name}
                                          onChange={(e) => handleKRIChange(category.key, kriIndex, 'name', e.target.value)}
                                          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                                        />
                                      </div>
                                      <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-1">Unit</label>
                                        <select
                                          value={kri.unit}
                                          onChange={(e) => handleKRIChange(category.key, kriIndex, 'unit', e.target.value)}
                                          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                                        >
                                          <option value="%">Percentage (%)</option>
                                          <option value="TL">Turkish Lira (TL)</option>
                                          <option value="€">Euro (€)</option>
                                          <option value="$">US Dollar ($)</option>
                                          <option value="₽">Russian Ruble (₽)</option>
                                          <option value="count">Count</option>
                                          <option value="days">Days</option>
                                          <option value="basis points">Basis Points</option>
                                          <option value="score">Score</option>
                                          <option value="per 1000">Per 1000</option>
                                          <option value="% of revenue">% of Revenue</option>
                                          <option value="days per year">Days per Year</option>
                                        </select>
                                      </div>
                                      <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-1">Risk Logic</label>
                                        <select
                                          value={kri.logic}
                                          onChange={(e) => handleKRIChange(category.key, kriIndex, 'logic', e.target.value)}
                                          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                                        >
                                          <option value="ascending">Ascending (Higher = More Risk)</option>
                                          <option value="descending">Descending (Lower = More Risk)</option>
                                        </select>
                                      </div>
                                    </div>
                                    <button
                                      onClick={() => removeKRI(category.key, kriIndex)}
                                      className="ml-4 px-2 py-1 text-red-600 hover:bg-red-50 rounded text-sm"
                                    >
                                      Remove
                                    </button>
                                  </div>
                                  
                                  <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                                    <input
                                      type="text"
                                      value={kri.description || ''}
                                      onChange={(e) => handleKRIChange(category.key, kriIndex, 'description', e.target.value)}
                                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                                      placeholder="Brief description of this KRI"
                                    />
                                  </div>
                                  
                                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                    <div>
                                      <label className="block text-sm font-medium text-green-700 mb-1">
                                        📍 Reference Value
                                      </label>
                                      <input
                                        type="number"
                                        step="0.01"
                                        value={kri.reference}
                                        onChange={(e) => handleKRIChange(category.key, kriIndex, 'reference', parseFloat(e.target.value))}
                                        className="w-full px-3 py-2 border border-green-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent text-sm"
                                        placeholder="Target value"
                                      />
                                      <p className="text-xs text-green-600 mt-1">Optimal target value</p>
                                    </div>
                                    <div>
                                      <label className="block text-sm font-medium text-yellow-700 mb-1">
                                        ⚠️ In Tolerance
                                      </label>
                                      <input
                                        type="number"
                                        step="0.01"
                                        value={kri.in_tolerance}
                                        onChange={(e) => handleKRIChange(category.key, kriIndex, 'in_tolerance', parseFloat(e.target.value))}
                                        className="w-full px-3 py-2 border border-yellow-300 rounded-lg focus:ring-2 focus:ring-yellow-500 focus:border-transparent text-sm"
                                        placeholder="Acceptable threshold"
                                      />
                                      <p className="text-xs text-yellow-600 mt-1">Within tolerance limit</p>
                                    </div>
                                    <div>
                                      <label className="block text-sm font-medium text-red-700 mb-1">
                                        🚨 Out of Tolerance
                                      </label>
                                      <input
                                        type="number"
                                        step="0.01"
                                        value={kri.out_of_tolerance}
                                        onChange={(e) => handleKRIChange(category.key, kriIndex, 'out_of_tolerance', parseFloat(e.target.value))}
                                        className="w-full px-3 py-2 border border-red-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-transparent text-sm"
                                        placeholder="Critical threshold"
                                      />
                                      <p className="text-xs text-red-600 mt-1">Unacceptable risk level</p>
                                    </div>
                                  </div>
                                </div>
                              ) : (
                                <div>
                                  <div className="flex justify-between items-start mb-3">
                                    <div>
                                      <h4 className="font-semibold text-gray-900">{kri.name}</h4>
                                      <p className="text-sm text-gray-600">{kri.description}</p>
                                      <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-purple-100 text-purple-800 mt-1">
                                        {kri.logic === 'ascending' ? '📈 Higher = More Risk' : '📉 Lower = More Risk'}
                                      </span>
                                    </div>
                                  </div>
                                  
                                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                    <div className="bg-green-50 border border-green-200 rounded-lg p-3">
                                      <div className="text-sm font-medium text-green-800">📍 Reference</div>
                                      <div className="text-lg font-semibold text-green-900">
                                        {formatNumber(kri.reference, { decimals: 2, showDecimals: true, currency: kri.unit })}
                                      </div>
                                    </div>
                                    <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
                                      <div className="text-sm font-medium text-yellow-800">⚠️ In Tolerance</div>
                                      <div className="text-lg font-semibold text-yellow-900">
                                        {formatNumber(kri.in_tolerance, { decimals: 2, showDecimals: true, currency: kri.unit })}
                                      </div>
                                    </div>
                                    <div className="bg-red-50 border border-red-200 rounded-lg p-3">
                                      <div className="text-sm font-medium text-red-800">🚨 Out of Tolerance</div>
                                      <div className="text-lg font-semibold text-red-900">
                                        {formatNumber(kri.out_of_tolerance, { decimals: 2, showDecimals: true, currency: kri.unit })}
                                      </div>
                                    </div>
                                  </div>
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>

                      {editingKRI === category.key && (
                        <div className="flex justify-end mt-4">
                          <button
                            onClick={() => handleKRISave(category.key)}
                            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                          >
                            Save KRI Configuration
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Empty State */}
        {!loading && (!selectedEnterprise || !currentAppetites || Object.keys(currentAppetites).length === 0) && (
          <div className="text-center py-12">
            <div className="text-gray-400 text-6xl mb-4">📊</div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">No Risk Appetite Data</h3>
            <p className="text-gray-600">Select an enterprise to configure risk appetite statements and KRI thresholds.</p>
          </div>
        )}
        
        {/* Add Category Modal */}
        {showAddCategory && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
              <div className="p-6 border-b border-gray-200">
                <h2 className="text-2xl font-bold text-gray-900">Add New Risk Category</h2>
                <p className="text-gray-600 mt-1">Create a new risk category with KRI thresholds</p>
              </div>
              
              <div className="p-6 space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Category Key</label>
                  <input
                    type="text"
                    value={newCategoryData.key}
                    onChange={(e) => setNewCategoryData({...newCategoryData, key: e.target.value.toLowerCase().replace(/\s+/g, '_')})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                    placeholder="e.g. technology, regulatory, etc."
                    pattern="[a-z_]+"
                    title="Only lowercase letters and underscores allowed"
                  />
                  <p className="text-xs text-gray-500 mt-1">Only lowercase letters and underscores allowed</p>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Category Name</label>
                  <input
                    type="text"
                    value={newCategoryData.name}
                    onChange={(e) => setNewCategoryData({...newCategoryData, name: e.target.value})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                    placeholder="e.g. Technology, Regulatory, etc."
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                  <input
                    type="text"
                    value={newCategoryData.description}
                    onChange={(e) => setNewCategoryData({...newCategoryData, description: e.target.value})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                    placeholder="Brief description of this risk category"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Risk Appetite Statement</label>
                  <textarea
                    value={newCategoryData.statement}
                    onChange={(e) => setNewCategoryData({...newCategoryData, statement: e.target.value})}
                    rows="4"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                    placeholder="Enter the risk appetite statement for this category..."
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Score Thresholds</label>
                  <div className="grid grid-cols-3 gap-4">
                    <div>
                      <label className="block text-xs text-gray-600 mb-1">Low Risk</label>
                      <input
                        type="number"
                        min="1"
                        value={newCategoryData.score_thresholds.low}
                        onChange={(e) => setNewCategoryData({
                          ...newCategoryData, 
                          score_thresholds: {...newCategoryData.score_thresholds, low: parseInt(e.target.value)}
                        })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-600 mb-1">Medium Risk</label>
                      <input
                        type="number"
                        min="1"
                        value={newCategoryData.score_thresholds.medium}
                        onChange={(e) => setNewCategoryData({
                          ...newCategoryData, 
                          score_thresholds: {...newCategoryData.score_thresholds, medium: parseInt(e.target.value)}
                        })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-600 mb-1">High Risk</label>
                      <input
                        type="number"
                        min="1"
                        value={newCategoryData.score_thresholds.high}
                        onChange={(e) => setNewCategoryData({
                          ...newCategoryData, 
                          score_thresholds: {...newCategoryData.score_thresholds, high: parseInt(e.target.value)}
                        })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                  </div>
                </div>
              </div>
              
              <div className="flex justify-end space-x-3 p-6 border-t border-gray-200">
                <button
                  onClick={() => {
                    setShowAddCategory(false);
                    setNewCategoryData({
                      key: '',
                      name: '',
                      description: '',
                      statement: '',
                      score_thresholds: { low: 8, medium: 15, high: 25 }
                    });
                  }}
                  className="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
                >
                  Cancel
                </button>
                <button
                  onClick={handleCreateCategory}
                  className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700"
                >
                  Create Category
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Delete Confirmation Modal */}
        {showDeleteConfirm && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white rounded-xl shadow-xl max-w-md w-full">
              <div className="p-6">
                <div className="flex items-center mb-4">
                  <div className="flex-shrink-0">
                    <span className="text-red-400 text-2xl">⚠️</span>
                  </div>
                  <div className="ml-3">
                    <h3 className="text-lg font-medium text-gray-900">Delete Category</h3>
                  </div>
                </div>
                
                <p className="text-gray-600 mb-6">
                  Are you sure you want to delete the category "{categories.find(c => c.key === showDeleteConfirm)?.name}"? 
                  This action cannot be undone.
                </p>
                
                <div className="flex justify-end space-x-3">
                  <button
                    onClick={() => setShowDeleteConfirm(null)}
                    className="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={() => handleDeleteCategory(showDeleteConfirm)}
                    className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
                  >
                    Delete Category
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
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
      let response;
      if (editingAction) {
        response = await axios.put(`${API}/actions/${editingAction.id}`, actionData);
      } else {
        response = await axios.post(`${API}/actions`, actionData);
      }
      setShowForm(false);
      setEditingAction(null);
      fetchData();
    } catch (error) {
      console.error('Error saving action:', error);
      
      // More specific error handling
      if (error.response) {
        // Server responded with error status
        const status = error.response.status;
        const message = error.response.data?.detail || error.response.data?.message || 'Unknown server error';
        
        if (status === 401) {
          alert('Authentication failed. Please log in again.');
        } else if (status === 403) {
          alert('You do not have permission to perform this action.');
        } else if (status === 422) {
          alert(`Validation error: ${message}`);
        } else {
          alert(`Server error (${status}): ${message}`);
        }
      } else if (error.request) {
        // Network error
        alert('Network error. Please check your connection and try again.');
      } else {
        // Other error
        alert('Error saving action. Please try again.');
      }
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
  
  // Early return if user is not available
  if (!user) {
    return (
      <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
        <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 text-center">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Authentication Required</h2>
          <p className="text-gray-600 mb-4">Please log in to create or edit actions.</p>
          <button
            onClick={onCancel}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            Close
          </button>
        </div>
      </div>
    );
  }
  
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
    
    // Validate user is available
    if (!user || !user.id || !user.full_name) {
      alert('User session expired. Please log in again.');
      return;
    }
    
    try {
      const actionData = {
        ...formData,
        owner_id: user.id,
        owner_name: user.full_name,
        due_date: new Date(formData.due_date).toISOString(),
        progress_percentage: parseInt(formData.progress_percentage) || 0
      };

      // Validate due date
      if (!formData.due_date || isNaN(new Date(formData.due_date))) {
        alert('Please select a valid due date.');
        return;
      }

      await onSave(actionData);
    } catch (error) {
      console.error('Error submitting action form:', error);
      alert('Error saving action. Please try again.');
    }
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

// SMTP Configuration Component
const SMTPSettings = () => {
  const [config, setConfig] = useState({
    enabled: false,
    server: '',
    port: 587,
    username: '',
    password: '',
    from_email: '',
    from_name: 'ERM System',
    use_tls: true,
    use_ssl: false,
    timeout: 30
  });
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [testEmail, setTestEmail] = useState({
    recipient_email: '',
    subject: 'SMTP Test Email',
    message: 'This is a test email from your ERM system SMTP configuration. If you receive this email, your SMTP server is working correctly.'
  });
  const [sendingTest, setSendingTest] = useState(false);

  useEffect(() => {
    fetchConfig();
    fetchStatus();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await axios.get(`${API}/smtp/config`);
      setConfig({ ...config, ...response.data });
    } catch (error) {
      console.error('Error fetching SMTP config:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchStatus = async () => {
    try {
      const response = await axios.get(`${API}/smtp/status`);
      setStatus(response.data);
    } catch (error) {
      console.error('Error fetching SMTP status:', error);
    }
  };

  const saveConfig = async () => {
    setSaving(true);
    try {
      const response = await axios.put(`${API}/smtp/config`, config);
      alert('SMTP configuration saved successfully');
      setStatus({ ...status, enabled: config.enabled, configured: true });
    } catch (error) {
      console.error('Error saving SMTP config:', error);
      alert('Failed to save SMTP configuration');
    } finally {
      setSaving(false);
    }
  };

  const testConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const response = await axios.post(`${API}/smtp/test-connection`);
      setTestResult(response.data);
    } catch (error) {
      console.error('Error testing SMTP connection:', error);
      setTestResult({ success: false, message: 'Connection test failed' });
    } finally {
      setTesting(false);
    }
  };

  const sendTestEmail = async () => {
    if (!testEmail.recipient_email) {
      alert('Please enter a recipient email address');
      return;
    }

    setSendingTest(true);
    try {
      const response = await axios.post(`${API}/smtp/test-email`, testEmail);
      setTestResult(response.data);
    } catch (error) {
      console.error('Error sending test email:', error);
      setTestResult({ success: false, message: 'Failed to send test email' });
    } finally {
      setSendingTest(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white shadow rounded-lg p-6">
        <div className="animate-pulse">
          <div className="h-6 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="space-y-3">
            <div className="h-4 bg-gray-200 rounded w-full"></div>
            <div className="h-4 bg-gray-200 rounded w-3/4"></div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-medium text-gray-900 flex items-center">
            📧 Enterprise SMTP Configuration
            {status && (
              <span className={`ml-2 px-2 py-1 text-xs rounded ${
                status.enabled && status.configured 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-yellow-100 text-yellow-800'
              }`}>
                {status.enabled && status.configured ? 'Active' : status.configured ? 'Configured' : 'Not Configured'}
              </span>
            )}
          </h3>
          <p className="text-sm text-gray-500">Configure enterprise SMTP server for email notifications</p>
        </div>
        <button
          onClick={testConnection}
          disabled={testing || !config.server || !config.from_email}
          className={`px-4 py-2 rounded-md text-sm font-medium ${
            testing || !config.server || !config.from_email
              ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
              : 'bg-blue-600 text-white hover:bg-blue-700'
          }`}
        >
          {testing ? 'Testing...' : 'Test Connection'}
        </button>
      </div>

      {/* Test Results */}
      {testResult && (
        <div className={`mb-6 p-4 rounded-md ${
          testResult.success ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'
        }`}>
          <div className="flex">
            <div className={`${testResult.success ? 'text-green-400' : 'text-red-400'} mr-3`}>
              {testResult.success ? '✅' : '❌'}
            </div>
            <div>
              <h4 className={`text-sm font-medium ${testResult.success ? 'text-green-800' : 'text-red-800'}`}>
                {testResult.success ? 'Success' : 'Failed'}
              </h4>
              <p className={`text-sm ${testResult.success ? 'text-green-700' : 'text-red-700'}`}>
                {testResult.message}
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="space-y-6">
        {/* Basic Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Basic Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={config.enabled}
                  onChange={(e) => setConfig({ ...config, enabled: e.target.checked })}
                  className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                />
                <span className="ml-2 text-sm text-gray-700">Enable SMTP Email Notifications</span>
              </label>
            </div>
          </div>
        </div>

        {/* Server Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Server Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                SMTP Server
                <span className="text-red-500 ml-1">*</span>
              </label>
              <input
                type="text"
                value={config.server}
                onChange={(e) => setConfig({ ...config, server: e.target.value })}
                placeholder="smtp.company.com"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Port
              </label>
              <input
                type="number"
                value={config.port}
                onChange={(e) => setConfig({ ...config, port: parseInt(e.target.value) || 587 })}
                placeholder="587"
                min="1"
                max="65535"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
              <p className="text-sm text-gray-500 mt-1">
                Common ports: 587 (TLS), 465 (SSL), 25 (Plain)
              </p>
            </div>
          </div>
        </div>

        {/* Authentication Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Authentication</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Username
              </label>
              <input
                type="text"
                value={config.username}
                onChange={(e) => setConfig({ ...config, username: e.target.value })}
                placeholder="smtp_username or email@company.com"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Password
              </label>
              <input
                type="password"
                value={config.password}
                onChange={(e) => setConfig({ ...config, password: e.target.value })}
                placeholder="Enter SMTP password"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>
          <p className="text-sm text-gray-500 mt-2">
            Leave username and password empty if your SMTP server doesn't require authentication
          </p>
        </div>

        {/* Email Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Email Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                From Email Address
                <span className="text-red-500 ml-1">*</span>
              </label>
              <input
                type="email"
                value={config.from_email}
                onChange={(e) => setConfig({ ...config, from_email: e.target.value })}
                placeholder="noreply@company.com"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                From Name
              </label>
              <input
                type="text"
                value={config.from_name}
                onChange={(e) => setConfig({ ...config, from_name: e.target.value })}
                placeholder="ERM System"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>
        </div>

        {/* Security Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Security Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={config.use_tls}
                  onChange={(e) => setConfig({ ...config, use_tls: e.target.checked, use_ssl: e.target.checked ? false : config.use_ssl })}
                  className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                />
                <span className="ml-2 text-sm text-gray-700">Use TLS (Recommended)</span>
              </label>
            </div>
            <div>
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={config.use_ssl}
                  onChange={(e) => setConfig({ ...config, use_ssl: e.target.checked, use_tls: e.target.checked ? false : config.use_tls })}
                  className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                />
                <span className="ml-2 text-sm text-gray-700">Use SSL/TLS</span>
              </label>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Timeout (seconds)
              </label>
              <input
                type="number"
                value={config.timeout}
                onChange={(e) => setConfig({ ...config, timeout: parseInt(e.target.value) || 30 })}
                min="5"
                max="120"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>
          <p className="text-sm text-gray-500 mt-2">
            TLS is recommended for port 587, SSL/TLS for port 465
          </p>
        </div>

        {/* Test Email */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Test Email</h4>
          <div className="bg-gray-50 p-4 rounded-md">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Recipient Email</label>
                <input
                  type="email"
                  value={testEmail.recipient_email}
                  onChange={(e) => setTestEmail({ ...testEmail, recipient_email: e.target.value })}
                  placeholder="test@company.com"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Subject</label>
                <input
                  type="text"
                  value={testEmail.subject}
                  onChange={(e) => setTestEmail({ ...testEmail, subject: e.target.value })}
                  placeholder="SMTP Test Email"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
            </div>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Message</label>
              <textarea
                value={testEmail.message}
                onChange={(e) => setTestEmail({ ...testEmail, message: e.target.value })}
                rows="3"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                placeholder="Enter test email message..."
              />
            </div>
            <button
              onClick={sendTestEmail}
              disabled={sendingTest || !testEmail.recipient_email || !config.server || !config.from_email}
              className={`px-4 py-2 rounded-md text-sm font-medium ${
                sendingTest || !testEmail.recipient_email || !config.server || !config.from_email
                  ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                  : 'bg-green-600 text-white hover:bg-green-700'
              }`}
            >
              {sendingTest ? 'Sending Test Email...' : 'Send Test Email'}
            </button>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex justify-end space-x-4 pt-4 border-t">
          <button
            onClick={fetchConfig}
            disabled={loading}
            className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Reset
          </button>
          <button
            onClick={saveConfig}
            disabled={saving}
            className="px-4 py-2 bg-blue-600 border border-transparent rounded-md text-sm font-medium text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            {saving ? 'Saving...' : 'Save Configuration'}
          </button>
        </div>
      </div>
    </div>
  );
};

// SSL Certificate Management Component
const SSLCertificateManager = () => {
  const [certificates, setCertificates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [sslStatus, setSSLStatus] = useState(null);
  const [uploadData, setUploadData] = useState({
    name: '',
    certificate_type: 'pfx',
    password: ''
  });
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [actionResult, setActionResult] = useState(null);

  useEffect(() => {
    fetchCertificates();
    fetchSSLStatus();
  }, []);

  const fetchCertificates = async () => {
    try {
      const response = await axios.get(`${API}/ssl/certificates`);
      if (response.data.success) {
        setCertificates(response.data.certificates || []);
      }
    } catch (error) {
      console.error('Error fetching SSL certificates:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchSSLStatus = async () => {
    try {
      const response = await axios.get(`${API}/ssl/status`);
      setSSLStatus(response.data);
    } catch (error) {
      console.error('Error fetching SSL status:', error);
    }
  };

  const handleFileSelect = (file) => {
    if (file && (file.name.endsWith('.pfx') || file.name.endsWith('.cer'))) {
      setSelectedFile(file);
      const fileExtension = file.name.split('.').pop().toLowerCase();
      setUploadData({ ...uploadData, certificate_type: fileExtension });
    } else {
      alert('Please select a valid .pfx or .cer certificate file');
    }
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  };

  const convertFileToBase64 = (file) => {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.readAsDataURL(file);
      reader.onload = () => {
        const base64 = reader.result.split(',')[1];
        resolve(base64);
      };
      reader.onerror = (error) => reject(error);
    });
  };

  const uploadCertificate = async () => {
    if (!selectedFile || !uploadData.name) {
      alert('Please select a certificate file and enter a name');
      return;
    }

    if (uploadData.certificate_type === 'pfx' && !uploadData.password) {
      const confirmUpload = confirm('PFX file uploaded without password. Continue?');
      if (!confirmUpload) return;
    }

    setUploading(true);
    setActionResult(null);

    try {
      const base64File = await convertFileToBase64(selectedFile);
      
      const uploadPayload = {
        name: uploadData.name,
        certificate_file: base64File,
        certificate_type: uploadData.certificate_type,
        password: uploadData.password || null
      };

      const response = await axios.post(`${API}/ssl/upload-certificate`, uploadPayload);
      
      if (response.data.success) {
        setActionResult({ success: true, message: 'Certificate uploaded successfully' });
        setUploadData({ name: '', certificate_type: 'pfx', password: '' });
        setSelectedFile(null);
        fetchCertificates();
        fetchSSLStatus();
      }
    } catch (error) {
      console.error('Certificate upload error:', error);
      setActionResult({ 
        success: false, 
        message: error.response?.data?.detail || 'Failed to upload certificate' 
      });
    } finally {
      setUploading(false);
    }
  };

  const activateCertificate = async (certificateId) => {
    try {
      const response = await axios.post(`${API}/ssl/activate/${certificateId}`);
      if (response.data.success) {
        setActionResult({ success: true, message: 'Certificate activated successfully' });
        fetchCertificates();
        fetchSSLStatus();
      }
    } catch (error) {
      console.error('Certificate activation error:', error);
      setActionResult({ 
        success: false, 
        message: error.response?.data?.detail || 'Failed to activate certificate' 
      });
    }
  };

  const deployCertificate = async (certificateId) => {
    try {
      const response = await axios.post(`${API}/ssl/deploy/${certificateId}`);
      if (response.data.success) {
        setActionResult({ 
          success: true, 
          message: response.data.message + ' Please restart your nginx service to apply changes.' 
        });
        fetchCertificates();
        fetchSSLStatus();
      }
    } catch (error) {
      console.error('Certificate deployment error:', error);
      setActionResult({ 
        success: false, 
        message: error.response?.data?.detail || 'Failed to deploy certificate' 
      });
    }
  };

  const deleteCertificate = async (certificateId) => {
    if (confirm('Are you sure you want to delete this certificate?')) {
      try {
        const response = await axios.delete(`${API}/ssl/certificates/${certificateId}`);
        if (response.data.success) {
          setActionResult({ success: true, message: 'Certificate deleted successfully' });
          fetchCertificates();
          fetchSSLStatus();
        }
      } catch (error) {
        console.error('Certificate deletion error:', error);
        setActionResult({ 
          success: false, 
          message: error.response?.data?.detail || 'Failed to delete certificate' 
        });
      }
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  const getExpiryStatus = (daysUntilExpiry) => {
    if (daysUntilExpiry < 0) return { color: 'text-red-600', bg: 'bg-red-100', text: 'Expired' };
    if (daysUntilExpiry <= 7) return { color: 'text-red-600', bg: 'bg-red-100', text: 'Critical' };
    if (daysUntilExpiry <= 30) return { color: 'text-yellow-600', bg: 'bg-yellow-100', text: 'Warning' };
    return { color: 'text-green-600', bg: 'bg-green-100', text: 'Valid' };
  };

  if (loading) {
    return (
      <div className="bg-white shadow rounded-lg p-6">
        <div className="animate-pulse">
          <div className="h-6 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="space-y-3">
            <div className="h-4 bg-gray-200 rounded w-full"></div>
            <div className="h-4 bg-gray-200 rounded w-3/4"></div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-medium text-gray-900 flex items-center">
            🔐 SSL Certificate Manager
            {sslStatus && (
              <span className={`ml-2 px-2 py-1 text-xs rounded ${
                sslStatus.ssl_enabled 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-yellow-100 text-yellow-800'
              }`}>
                {sslStatus.ssl_enabled ? 'SSL Active' : 'SSL Not Configured'}
              </span>
            )}
          </h3>
          <p className="text-sm text-gray-500">Upload and manage SSL certificates for HTTPS access</p>
        </div>
      </div>

      {/* Action Results */}
      {actionResult && (
        <div className={`mb-6 p-4 rounded-md ${
          actionResult.success ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'
        }`}>
          <div className="flex">
            <div className={`${actionResult.success ? 'text-green-400' : 'text-red-400'} mr-3`}>
              {actionResult.success ? '✅' : '❌'}
            </div>
            <div>
              <h4 className={`text-sm font-medium ${actionResult.success ? 'text-green-800' : 'text-red-800'}`}>
                {actionResult.success ? 'Success' : 'Error'}
              </h4>
              <p className={`text-sm ${actionResult.success ? 'text-green-700' : 'text-red-700'}`}>
                {actionResult.message}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* SSL Status Overview */}
      {sslStatus && sslStatus.ssl_enabled && (
        <div className="bg-blue-50 p-4 rounded-md mb-6">
          <h4 className="text-sm font-medium text-blue-900 mb-2">Current SSL Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            <div>
              <span className="font-medium text-blue-800">Certificate: </span>
              <span className="text-blue-700">{sslStatus.certificate_name}</span>
            </div>
            <div>
              <span className="font-medium text-blue-800">Domains: </span>
              <span className="text-blue-700">{sslStatus.certificate_domains.join(', ') || 'None'}</span>
            </div>
            <div>
              <span className="font-medium text-blue-800">Expires: </span>
              <span className="text-blue-700">{formatDate(sslStatus.certificate_expires)}</span>
            </div>
            <div>
              <span className="font-medium text-blue-800">Days Until Expiry: </span>
              <span className={`${getExpiryStatus(sslStatus.days_until_expiry).color}`}>
                {sslStatus.days_until_expiry} days
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Certificate Upload */}
      <div className="mb-8">
        <h4 className="text-sm font-medium text-gray-900 mb-3">Upload New Certificate</h4>
        <div className="space-y-4">
          {/* File Upload Area */}
          <div 
            className={`border-2 border-dashed rounded-lg p-6 text-center ${
              dragActive ? 'border-blue-400 bg-blue-50' : 'border-gray-300'
            }`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
          >
            {selectedFile ? (
              <div className="space-y-2">
                <div className="text-green-600 text-4xl">📄</div>
                <p className="text-sm font-medium text-gray-900">{selectedFile.name}</p>
                <p className="text-xs text-gray-500">{formatNumber(selectedFile.size / 1024, { decimals: 1, showDecimals: true })} KB</p>
                <button
                  onClick={() => setSelectedFile(null)}
                  className="text-sm text-red-600 hover:text-red-800"
                >
                  Remove file
                </button>
              </div>
            ) : (
              <div className="space-y-2">
                <div className="text-gray-400 text-4xl">📄</div>
                <p className="text-sm text-gray-600">
                  Drag and drop your certificate file here, or{' '}
                  <label className="text-blue-600 hover:text-blue-800 cursor-pointer">
                    browse
                    <input
                      type="file"
                      className="hidden"
                      accept=".pfx,.cer,.crt,.pem"
                      onChange={(e) => e.target.files[0] && handleFileSelect(e.target.files[0])}
                    />
                  </label>
                </p>
                <p className="text-xs text-gray-500">Supports .pfx and .cer formats</p>
              </div>
            )}
          </div>

          {/* Certificate Details */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Certificate Name
                <span className="text-red-500 ml-1">*</span>
              </label>
              <input
                type="text"
                value={uploadData.name}
                onChange={(e) => setUploadData({ ...uploadData, name: e.target.value })}
                placeholder="Enterprise Wildcard Certificate"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Certificate Type
              </label>
              <select
                value={uploadData.certificate_type}
                onChange={(e) => setUploadData({ ...uploadData, certificate_type: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="pfx">PFX (PKCS#12) - Includes private key</option>
                <option value="cer">CER (X.509) - Certificate only</option>
              </select>
            </div>
          </div>

          {/* Password field for PFX */}
          {uploadData.certificate_type === 'pfx' && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                PFX Password (if protected)
              </label>
              <input
                type="password"
                value={uploadData.password}
                onChange={(e) => setUploadData({ ...uploadData, password: e.target.value })}
                placeholder="Enter certificate password"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          )}

          {/* Upload Button */}
          <div>
            <button
              onClick={uploadCertificate}
              disabled={uploading || !selectedFile || !uploadData.name}
              className={`px-6 py-2 rounded-md text-sm font-medium ${
                uploading || !selectedFile || !uploadData.name
                  ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                  : 'bg-blue-600 text-white hover:bg-blue-700'
              }`}
            >
              {uploading ? 'Uploading...' : 'Upload Certificate'}
            </button>
          </div>
        </div>
      </div>

      {/* Certificate List */}
      <div>
        <h4 className="text-sm font-medium text-gray-900 mb-3">Uploaded Certificates</h4>
        {certificates.length === 0 ? (
          <div className="text-center py-8">
            <div className="text-gray-400 text-4xl mb-4">🔐</div>
            <p className="text-gray-600">No SSL certificates uploaded</p>
            <p className="text-sm text-gray-500 mt-1">Upload your first certificate to enable HTTPS</p>
          </div>
        ) : (
          <div className="space-y-4">
            {certificates.map((cert) => {
              const expiryStatus = getExpiryStatus(cert.days_until_expiry);
              return (
                <div key={cert.id} className={`border rounded-lg p-4 ${cert.is_active ? 'border-green-500 bg-green-50' : 'border-gray-200'}`}>
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="flex items-center">
                        <h5 className="font-medium text-gray-900">{cert.name}</h5>
                        {cert.is_active && (
                          <span className="ml-2 px-2 py-1 text-xs bg-green-100 text-green-800 rounded">
                            Active
                          </span>
                        )}
                        <span className={`ml-2 px-2 py-1 text-xs rounded ${expiryStatus.bg} ${expiryStatus.color}`}>
                          {expiryStatus.text}
                        </span>
                      </div>
                      <div className="mt-2 grid grid-cols-1 md:grid-cols-2 gap-2 text-sm text-gray-600">
                        <div>
                          <span className="font-medium">Type:</span> {cert.certificate_type.toUpperCase()}
                        </div>
                        <div>
                          <span className="font-medium">Valid Until:</span> {formatDate(cert.valid_until)}
                        </div>
                        <div className="col-span-2">
                          <span className="font-medium">Domains:</span> {cert.domains.length > 0 ? cert.domains.join(', ') : 'No domains found'}
                        </div>
                        <div className="col-span-2">
                          <span className="font-medium">Subject:</span> {cert.subject}
                        </div>
                        <div className="col-span-2">
                          <span className="font-medium">Uploaded:</span> {formatDate(cert.uploaded_at)}
                        </div>
                      </div>
                    </div>
                    <div className="flex flex-col space-y-2 ml-4">
                      {!cert.is_active && (
                        <button
                          onClick={() => activateCertificate(cert.id)}
                          className="px-3 py-1 bg-green-600 text-white text-sm rounded hover:bg-green-700"
                        >
                          Activate
                        </button>
                      )}
                      {cert.is_active && (
                        <button
                          onClick={() => deployCertificate(cert.id)}
                          className="px-3 py-1 bg-blue-600 text-white text-sm rounded hover:bg-blue-700"
                        >
                          Deploy
                        </button>
                      )}
                      {!cert.is_active && (
                        <button
                          onClick={() => deleteCertificate(cert.id)}
                          className="px-3 py-1 bg-red-600 text-white text-sm rounded hover:bg-red-700"
                        >
                          Delete
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Nginx Configuration Instructions */}
      {sslStatus && sslStatus.ssl_enabled && (
        <div className="mt-8 bg-yellow-50 p-4 rounded-md">
          <h4 className="text-sm font-medium text-yellow-900 mb-2">Deployment Instructions</h4>
          <div className="text-sm text-yellow-800">
            <p className="mb-2">After deploying a certificate, restart nginx to apply the changes:</p>
            <code className="bg-yellow-100 px-2 py-1 rounded text-xs">
              sudo nginx -t && sudo systemctl restart nginx
            </code>
          </div>
        </div>
      )}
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
          <SMTPSettings />
          <SSLCertificateManager />
          <LDAPSSettings />
        </div>
      </div>
    </div>
  );
};

// LDAPS Configuration Component
const LDAPSSettings = () => {
  const [config, setConfig] = useState({
    enabled: false,
    server: '',
    port: 636,
    domain: '',
    service_account: '',
    service_password: '',
    base_dn: '',
    user_dn: '',
    groups_dn: '',
    authorized_groups: [],
    use_ssl: true,
    validate_certificate: false,
    connection_timeout: 10,
    search_timeout: 30
  });
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [testCredentials, setTestCredentials] = useState({ username: '', password: '' });
  const [searchResults, setSearchResults] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [searching, setSearching] = useState(false);
  
  // New states for AD group management
  const [groups, setGroups] = useState([]);
  const [groupSearchTerm, setGroupSearchTerm] = useState('');
  const [searchingGroups, setSearchingGroups] = useState(false);
  const [selectedGroup, setSelectedGroup] = useState(null);
  const [groupMembers, setGroupMembers] = useState([]);
  const [loadingMembers, setLoadingMembers] = useState(false);
  const [importingUsers, setImportingUsers] = useState(false);
  const [selectedRole, setSelectedRole] = useState('read_only');
  const [importResult, setImportResult] = useState(null);
  const [importedUsers, setImportedUsers] = useState([]);
  const [loadingImportedUsers, setLoadingImportedUsers] = useState(false);

  const roles = [
    { value: 'admin', label: 'Administrator', description: 'Full system access' },
    { value: 'risk_owner', label: 'Risk Manager', description: 'Can create and manage risks' },
    { value: 'reviewer', label: 'Risk Owner', description: 'Can review and update risks' },
    { value: 'read_only', label: 'Read Only', description: 'Can only view risks' }
  ];

  useEffect(() => {
    fetchConfig();
    fetchStatus();
    fetchImportedUsers();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await axios.get(`${API}/ldaps/config`);
      setConfig({ ...config, ...response.data });
    } catch (error) {
      console.error('Error fetching LDAPS config:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchStatus = async () => {
    try {
      const response = await axios.get(`${API}/ldaps/status`);
      setStatus(response.data);
    } catch (error) {
      console.error('Error fetching LDAPS status:', error);
    }
  };

  const fetchImportedUsers = async () => {
    try {
      setLoadingImportedUsers(true);
      const response = await axios.get(`${API}/ldaps/imported-users`);
      if (response.data.success) {
        setImportedUsers(response.data.users || []);
      }
    } catch (error) {
      console.error('Error fetching imported users:', error);
    } finally {
      setLoadingImportedUsers(false);
    }
  };

  const saveConfig = async () => {
    setSaving(true);
    try {
      const response = await axios.put(`${API}/ldaps/config`, config);
      alert('LDAPS configuration saved successfully');
      setStatus({ ...status, enabled: config.enabled, configured: true });
    } catch (error) {
      console.error('Error saving LDAPS config:', error);
      alert('Failed to save LDAPS configuration');
    } finally {
      setSaving(false);
    }
  };

  const testConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const response = await axios.post(`${API}/ldaps/test-connection`);
      setTestResult(response.data);
    } catch (error) {
      console.error('Error testing LDAPS connection:', error);
      setTestResult({ success: false, message: 'Connection test failed' });
    } finally {
      setTesting(false);
    }
  };

  const testAuthentication = async () => {
    if (!testCredentials.username || !testCredentials.password) {
      alert('Please enter both username and password for testing');
      return;
    }

    setTesting(true);
    try {
      const response = await axios.post(`${API}/ldaps/test-auth`, testCredentials);
      setTestResult(response.data);
      if (response.data.success && response.data.user) {
        setTestResult({
          ...response.data,
          message: `Authentication successful for ${response.data.user.full_name} (${response.data.user.email})`
        });
      }
    } catch (error) {
      console.error('Error testing LDAPS authentication:', error);
      setTestResult({ success: false, message: 'Authentication test failed' });
    } finally {
      setTesting(false);
      setTestCredentials({ username: '', password: '' });
    }
  };

  const searchUsers = async () => {
    setSearching(true);
    try {
      const response = await axios.get(`${API}/ldaps/search-users?search=${searchTerm}&limit=20`);
      setSearchResults(response.data);
    } catch (error) {
      console.error('Error searching LDAPS users:', error);
      setSearchResults({ success: false, message: 'User search failed' });
    } finally {
      setSearching(false);
    }
  };

  // New functions for AD group management
  const searchGroups = async () => {
    setSearchingGroups(true);
    try {
      const response = await axios.get(`${API}/ldaps/groups?search=${groupSearchTerm}&limit=20`);
      if (response.data.success) {
        setGroups(response.data.groups || []);
      } else {
        setGroups([]);
        alert(response.data.message || 'Failed to search groups');
      }
    } catch (error) {
      console.error('Error searching groups:', error);
      setGroups([]);
      alert('Failed to search groups');
    } finally {
      setSearchingGroups(false);
    }
  };

  const loadGroupMembers = async (groupName) => {
    setLoadingMembers(true);
    setSelectedGroup(groupName);
    try {
      const response = await axios.get(`${API}/ldaps/groups/${encodeURIComponent(groupName)}/members`);
      if (response.data.success) {
        setGroupMembers(response.data.members || []);
      } else {
        setGroupMembers([]);
        alert(response.data.message || 'Failed to load group members');
      }
    } catch (error) {
      console.error('Error loading group members:', error);
      setGroupMembers([]);
      alert('Failed to load group members');
    } finally {
      setLoadingMembers(false);
    }
  };

  const importGroupUsers = async () => {
    if (!selectedGroup) {
      alert('Please select a group first');
      return;
    }

    setImportingUsers(true);
    try {
      const response = await axios.post(`${API}/ldaps/import-group?group_name=${encodeURIComponent(selectedGroup)}&role=${selectedRole}`);
      setImportResult(response.data);
      if (response.data.success) {
        alert(`Successfully imported ${response.data.imported} users and updated ${response.data.updated} users`);
        fetchImportedUsers(); // Refresh the imported users list
      } else {
        alert(response.data.message || 'Failed to import users');
      }
    } catch (error) {
      console.error('Error importing users:', error);
      alert('Failed to import users');
    } finally {
      setImportingUsers(false);
    }
  };

  const updateUserRole = async (userId, newRole) => {
    try {
      await axios.put(`${API}/ldaps/users/${userId}/role?role=${newRole}`);
      alert('User role updated successfully');
      fetchImportedUsers(); // Refresh the list
    } catch (error) {
      console.error('Error updating user role:', error);
      alert('Failed to update user role');
    }
  };

  const deleteUser = async (userId) => {
    if (confirm('Are you sure you want to delete this user?')) {
      try {
        await axios.delete(`${API}/ldaps/users/${userId}`);
        alert('User deleted successfully');
        fetchImportedUsers(); // Refresh the list
      } catch (error) {
        console.error('Error deleting user:', error);
        alert('Failed to delete user');
      }
    }
  };

  if (loading) {
    return (
      <div className="bg-white shadow rounded-lg p-6">
        <div className="animate-pulse">
          <div className="h-6 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="space-y-3">
            <div className="h-4 bg-gray-200 rounded w-full"></div>
            <div className="h-4 bg-gray-200 rounded w-3/4"></div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-medium text-gray-900 flex items-center">
            🔐 LDAPS Configuration
            {status && (
              <span className={`ml-2 px-2 py-1 text-xs rounded ${
                status.enabled && status.configured 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-yellow-100 text-yellow-800'
              }`}>
                {status.enabled && status.configured ? 'Active' : status.configured ? 'Configured' : 'Not Configured'}
              </span>
            )}
          </h3>
          <p className="text-sm text-gray-500">Configure LDAPS authentication for enterprise directory integration</p>
        </div>
        <button
          onClick={testConnection}
          disabled={testing || !config.server || !config.domain}
          className={`px-4 py-2 rounded-md text-sm font-medium ${
            testing || !config.server || !config.domain
              ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
              : 'bg-blue-600 text-white hover:bg-blue-700'
          }`}
        >
          {testing ? 'Testing...' : 'Test Connection'}
        </button>
      </div>

      {/* Test Results */}
      {testResult && (
        <div className={`mb-6 p-4 rounded-md ${
          testResult.success ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'
        }`}>
          <div className="flex">
            <div className={`${testResult.success ? 'text-green-400' : 'text-red-400'} mr-3`}>
              {testResult.success ? '✅' : '❌'}
            </div>
            <div>
              <h4 className={`text-sm font-medium ${testResult.success ? 'text-green-800' : 'text-red-800'}`}>
                {testResult.success ? 'Test Successful' : 'Test Failed'}
              </h4>
              <p className={`text-sm ${testResult.success ? 'text-green-700' : 'text-red-700'}`}>
                {testResult.message}
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="space-y-6">
        {/* Basic Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Basic Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={config.enabled}
                  onChange={(e) => setConfig({ ...config, enabled: e.target.checked })}
                  className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                />
                <span className="ml-2 text-sm text-gray-700">Enable LDAPS Authentication</span>
              </label>
            </div>
            <div>
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={config.use_ssl}
                  onChange={(e) => setConfig({ ...config, use_ssl: e.target.checked })}
                  className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                />
                <span className="ml-2 text-sm text-gray-700">Use SSL/TLS (Port 636)</span>
              </label>
            </div>
            <div>
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={config.validate_certificate}
                  onChange={(e) => setConfig({ ...config, validate_certificate: e.target.checked })}
                  className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                />
                <span className="ml-2 text-sm text-gray-700">Validate SSL Certificate</span>
              </label>
            </div>
          </div>
        </div>

        {/* Server Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Server Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                LDAPS Server
                <span className="text-red-500 ml-1">*</span>
              </label>
              <input
                type="text"
                value={config.server}
                onChange={(e) => setConfig({ ...config, server: e.target.value })}
                placeholder="ldap.company.com"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Port
              </label>
              <input
                type="number"
                value={config.port}
                onChange={(e) => setConfig({ ...config, port: parseInt(e.target.value) || 636 })}
                placeholder="636"
                min="1"
                max="65535"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Domain
                <span className="text-red-500 ml-1">*</span>
              </label>
              <input
                type="text"
                value={config.domain}
                onChange={(e) => setConfig({ ...config, domain: e.target.value })}
                placeholder="company.com"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                required
              />
            </div>
          </div>
        </div>

        {/* Service Account Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Service Account Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Service Account Username
                <span className="text-red-500 ml-1">*</span>
              </label>
              <input
                type="text"
                value={config.service_account}
                onChange={(e) => setConfig({ ...config, service_account: e.target.value })}
                placeholder="svc_ldap_bind"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Service Account Password
                <span className="text-red-500 ml-1">*</span>
              </label>
              <input
                type="password"
                value={config.service_password}
                onChange={(e) => setConfig({ ...config, service_password: e.target.value })}
                placeholder="Enter service account password"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                required
              />
            </div>
          </div>
        </div>

        {/* Directory Structure Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Directory Structure Configuration</h4>
          <div className="grid grid-cols-1 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Base DN
                <span className="text-red-500 ml-1">*</span>
              </label>
              <input
                type="text"
                value={config.base_dn}
                onChange={(e) => setConfig({ ...config, base_dn: e.target.value })}
                placeholder="dc=company,dc=com"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Groups DN Area
                <span className="text-gray-500 ml-1">(Optional - defaults to Base DN)</span>
              </label>
              <input
                type="text"
                value={config.groups_dn}
                onChange={(e) => setConfig({ ...config, groups_dn: e.target.value })}
                placeholder="ou=groups,dc=company,dc=com"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
              <p className="text-sm text-gray-500 mt-1">
                Specify the organizational unit where groups are located
              </p>
            </div>
          </div>
        </div>

        {/* Active Directory Group Management */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Active Directory Group Management</h4>
          
          {/* Group Search */}
          <div className="bg-blue-50 p-4 rounded-md mb-4">
            <h5 className="text-sm font-medium text-gray-900 mb-2">Search AD Groups</h5>
            <div className="flex gap-2 mb-3">
              <input
                type="text"
                value={groupSearchTerm}
                onChange={(e) => setGroupSearchTerm(e.target.value)}
                placeholder="Search groups by name"
                className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
              <button
                onClick={searchGroups}
                disabled={searchingGroups || !config.enabled}
                className={`px-4 py-2 rounded-md text-sm font-medium ${
                  searchingGroups || !config.enabled
                    ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                    : 'bg-blue-600 text-white hover:bg-blue-700'
                }`}
              >
                {searchingGroups ? 'Searching...' : 'Search Groups'}
              </button>
            </div>

            {groups.length > 0 && (
              <div className="max-h-40 overflow-y-auto border rounded bg-white">
                {groups.map((group, index) => (
                  <div key={index} className="p-3 border-b last:border-b-0 hover:bg-gray-50">
                    <div className="flex justify-between items-center">
                      <div>
                        <p className="font-medium text-gray-900">{group.name}</p>
                        <p className="text-sm text-gray-600">{group.description}</p>
                        <p className="text-xs text-gray-500">Members: {group.member_count}</p>
                      </div>
                      <button
                        onClick={() => loadGroupMembers(group.name)}
                        disabled={loadingMembers}
                        className="px-3 py-1 bg-green-600 text-white text-sm rounded hover:bg-green-700 disabled:opacity-50"
                      >
                        {loadingMembers && selectedGroup === group.name ? 'Loading...' : 'View Members'}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Group Members and Import */}
          {selectedGroup && (
            <div className="bg-green-50 p-4 rounded-md mb-4">
              <h5 className="text-sm font-medium text-gray-900 mb-2">
                Group Members: {selectedGroup} ({groupMembers.length} users)
              </h5>
              
              {/* Role Selection */}
              <div className="mb-3">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Assign Role to Imported Users
                </label>
                <select
                  value={selectedRole}
                  onChange={(e) => setSelectedRole(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                >
                  {roles.map(role => (
                    <option key={role.value} value={role.value}>
                      {role.label} - {role.description}
                    </option>
                  ))}
                </select>
              </div>

              {/* Import Button */}
              <div className="mb-3">
                <button
                  onClick={importGroupUsers}
                  disabled={importingUsers || groupMembers.length === 0}
                  className={`px-4 py-2 rounded-md text-sm font-medium ${
                    importingUsers || groupMembers.length === 0
                      ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                      : 'bg-green-600 text-white hover:bg-green-700'
                  }`}
                >
                  {importingUsers ? 'Importing Users...' : `Import ${groupMembers.length} Users as ${roles.find(r => r.value === selectedRole)?.label}`}
                </button>
              </div>

              {/* Group Members List */}
              {groupMembers.length > 0 && (
                <div className="max-h-48 overflow-y-auto border rounded bg-white">
                  {groupMembers.map((member, index) => (
                    <div key={index} className="p-2 border-b last:border-b-0">
                      <div className="flex justify-between">
                        <div>
                          <p className="font-medium text-gray-900">{member.full_name || member.username}</p>
                          <p className="text-sm text-gray-600">{member.email}</p>
                        </div>
                        <div className="text-sm text-gray-500">
                          {member.department && <p>{member.department}</p>}
                          {member.title && <p>{member.title}</p>}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Import Result */}
          {importResult && (
            <div className={`p-4 rounded-md mb-4 ${
              importResult.success ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'
            }`}>
              <h5 className={`text-sm font-medium mb-2 ${
                importResult.success ? 'text-green-800' : 'text-red-800'
              }`}>
                Import Result
              </h5>
              {importResult.success ? (
                <div className="text-sm text-green-700">
                  <p>✅ {importResult.imported} users imported</p>
                  <p>🔄 {importResult.updated} users updated</p>
                  {importResult.errors > 0 && (
                    <p>⚠️ {importResult.errors} errors occurred</p>
                  )}
                </div>
              ) : (
                <p className="text-sm text-red-700">{importResult.message}</p>
              )}
            </div>
          )}
        </div>

        {/* Imported Users Management */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Imported Users Management</h4>
          <div className="bg-gray-50 p-4 rounded-md">
            {loadingImportedUsers ? (
              <div className="text-center py-4">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600 mx-auto"></div>
                <p className="mt-2 text-sm text-gray-600">Loading imported users...</p>
              </div>
            ) : importedUsers.length === 0 ? (
              <div className="text-center py-8">
                <div className="text-gray-400 text-4xl mb-4">👥</div>
                <p className="text-gray-600">No users imported from Active Directory</p>
                <p className="text-sm text-gray-500 mt-1">Import users from AD groups to manage them here</p>
              </div>
            ) : (
              <div>
                <div className="flex justify-between items-center mb-4">
                  <h5 className="text-sm font-medium text-gray-900">
                    Imported Users ({importedUsers.length})
                  </h5>
                  <button
                    onClick={fetchImportedUsers}
                    className="px-3 py-1 bg-blue-600 text-white text-sm rounded hover:bg-blue-700"
                  >
                    Refresh
                  </button>
                </div>
                <div className="max-h-64 overflow-y-auto border rounded bg-white">
                  {importedUsers.map((user, index) => (
                    <div key={index} className="p-3 border-b last:border-b-0">
                      <div className="flex justify-between items-center">
                        <div className="flex-1">
                          <div className="flex items-center">
                            <p className="font-medium text-gray-900">{user.full_name}</p>
                            <span className={`ml-2 px-2 py-1 text-xs rounded ${
                              user.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                            }`}>
                              {user.is_active ? 'Active' : 'Inactive'}
                            </span>
                          </div>
                          <p className="text-sm text-gray-600">{user.email}</p>
                          <p className="text-xs text-gray-500">
                            AD Group: {user.ad_group} | Username: {user.ldaps_username}
                          </p>
                        </div>
                        <div className="flex items-center space-x-2">
                          <select
                            value={user.role}
                            onChange={(e) => updateUserRole(user.id, e.target.value)}
                            className="text-sm border border-gray-300 rounded px-2 py-1"
                          >
                            {roles.map(role => (
                              <option key={role.value} value={role.value}>
                                {role.label}
                              </option>
                            ))}
                          </select>
                          <button
                            onClick={() => deleteUser(user.id)}
                            className="px-2 py-1 bg-red-600 text-white text-xs rounded hover:bg-red-700"
                          >
                            Delete
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Advanced Configuration */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Advanced Configuration</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Connection Timeout (seconds)
              </label>
              <input
                type="number"
                value={config.connection_timeout}
                onChange={(e) => setConfig({ ...config, connection_timeout: parseInt(e.target.value) || 10 })}
                min="5"
                max="60"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Search Timeout (seconds)
              </label>
              <input
                type="number"
                value={config.search_timeout}
                onChange={(e) => setConfig({ ...config, search_timeout: parseInt(e.target.value) || 30 })}
                min="10"
                max="120"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>
        </div>

        {/* Test Authentication */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Test Authentication</h4>
          <div className="bg-gray-50 p-4 rounded-md">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Test Username</label>
                <input
                  type="text"
                  value={testCredentials.username}
                  onChange={(e) => setTestCredentials({ ...testCredentials, username: e.target.value })}
                  placeholder="test.user"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Test Password</label>
                <input
                  type="password"
                  value={testCredentials.password}
                  onChange={(e) => setTestCredentials({ ...testCredentials, password: e.target.value })}
                  placeholder="Enter test password"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
            </div>
            <button
              onClick={testAuthentication}
              disabled={testing || !testCredentials.username || !testCredentials.password}
              className={`px-4 py-2 rounded-md text-sm font-medium ${
                testing || !testCredentials.username || !testCredentials.password
                  ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                  : 'bg-green-600 text-white hover:bg-green-700'
              }`}
            >
              {testing ? 'Testing Authentication...' : 'Test User Authentication'}
            </button>
          </div>
        </div>

        {/* User Search */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Directory Search</h4>
          <div className="bg-gray-50 p-4 rounded-md">
            <div className="flex gap-2 mb-4">
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search users by name, email, or username"
                className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
              />
              <button
                onClick={searchUsers}
                disabled={searching || !config.enabled}
                className={`px-4 py-2 rounded-md text-sm font-medium ${
                  searching || !config.enabled
                    ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                    : 'bg-blue-600 text-white hover:bg-blue-700'
                }`}
              >
                {searching ? 'Searching...' : 'Search Users'}
              </button>
            </div>

            {searchResults && (
              <div className="mt-4">
                {searchResults.success ? (
                  <div>
                    <p className="text-sm text-gray-600 mb-2">Found {searchResults.count} users:</p>
                    <div className="max-h-64 overflow-y-auto border rounded">
                      {searchResults.users?.map((user, index) => (
                        <div key={index} className="p-3 border-b last:border-b-0 bg-white">
                          <div className="flex justify-between">
                            <div>
                              <p className="font-medium text-gray-900">{user.full_name || user.username}</p>
                              <p className="text-sm text-gray-600">{user.email}</p>
                            </div>
                            <div className="text-sm text-gray-500">
                              {user.department && <p>Dept: {user.department}</p>}
                              {user.title && <p>Title: {user.title}</p>}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-red-600">{searchResults.message}</p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex justify-end space-x-4 pt-4 border-t">
          <button
            onClick={fetchConfig}
            disabled={loading}
            className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Reset
          </button>
          <button
            onClick={saveConfig}
            disabled={saving}
            className="px-4 py-2 bg-blue-600 border border-transparent rounded-md text-sm font-medium text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            {saving ? 'Saving...' : 'Save Configuration'}
          </button>
        </div>
      </div>
    </div>
  );
};

// Strategic Goals Breakdown Component
const StrategicGoalsBreakdown = ({ data }) => {
  const [expandedGoal, setExpandedGoal] = useState(null);

  if (!data || !data.strategic_goals) {
    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        <h3 className="text-lg font-semibold mb-4">Amount-Based Risk Breakdown by Strategic Goals</h3>
        <div className="text-center py-8 text-gray-500">
          <div className="text-4xl mb-2">🎯</div>
          <p>No strategic goals data available</p>
          <p className="text-sm">Add strategic goals to your amount-based risks to see breakdown</p>
        </div>
      </div>
    );
  }

  const getCurrencySymbol = (unit) => {
    const symbols = {
      'amount_usd': '$',
      'amount_eur': '€', 
      'amount_tl': '₺',
      'amount_rub': '₽',
      'amount': ''
    };
    return symbols[unit] || '';
  };

  const getRiskScoreColor = (score) => {
    if (score >= 15) return 'text-red-600 bg-red-100';
    if (score >= 9) return 'text-yellow-600 bg-yellow-100';
    return 'text-green-600 bg-green-100';
  };

  const getProgressBarColor = (score) => {
    if (score >= 15) return 'bg-red-500';
    if (score >= 9) return 'bg-yellow-500';
    return 'bg-green-500';
  };

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">Amount-Based Risk Breakdown by Strategic Goals</h3>
          <p className="text-sm text-gray-600">
            Showing top {data.showing_top} of {data.total_goals_count} strategic goals | 
            Total Aggregate Risk Score: <span className="font-semibold">{formatNumber(data.total_aggregate_score, { decimals: 1, showDecimals: true })}</span> | 
            {data.total_amount_risks} amount-based risks
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <div className="w-4 h-4 bg-purple-500 rounded-full"></div>
          <span className="text-sm text-gray-600">Strategic Goals Focus</span>
        </div>
      </div>

      {/* Strategic Goals Cards */}
      <div className="space-y-4">
        {data.strategic_goals.map((goal, index) => {
          const isExpanded = expandedGoal === index;
          const progressPercentage = data.total_aggregate_score > 0 ? (goal.total_score / data.total_aggregate_score) * 100 : 0;
          
          return (
            <div key={index} className="border border-gray-200 rounded-lg overflow-hidden">
              {/* Goal Header */}
              <div 
                className="p-4 bg-gray-50 hover:bg-gray-100 cursor-pointer transition-colors"
                onClick={() => setExpandedGoal(isExpanded ? null : index)}
              >
                <div className="flex items-center justify-between">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      <div className="flex-shrink-0 h-8 w-8 bg-purple-500 rounded-full flex items-center justify-center text-white text-sm font-medium">
                        {index + 1}
                      </div>
                      <div className="flex-1 min-w-0">
                        <h4 className="text-sm font-medium text-gray-900 truncate">
                          {goal.goal}
                        </h4>
                        <div className="flex items-center space-x-4 mt-1">
                          <span className="text-xs text-gray-500">
                            {goal.risk_count} risk{goal.risk_count !== 1 ? 's' : ''}
                          </span>
                          <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getRiskScoreColor(goal.total_score)}`}>
                            Total: {formatNumber(goal.total_score, { decimals: 1, showDecimals: true })}
                          </span>
                          <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getRiskScoreColor(goal.average_score)}`}>
                            Avg: {formatNumber(goal.average_score, { decimals: 1, showDecimals: true })}
                          </span>
                        </div>
                      </div>
                    </div>
                    
                    {/* Progress Bar */}
                    <div className="mt-3">
                      <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                        <span>Share of Total Risk</span>
                        <span>{progressPercentage.toFixed(1)}%</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className={`h-2 rounded-full ${getProgressBarColor(goal.total_score)}`}
                          style={{ width: `${Math.max(progressPercentage, 2)}%` }}
                        ></div>
                      </div>
                    </div>
                  </div>
                  
                  <div className="ml-4 flex items-center">
                    <span className="text-gray-400">
                      {isExpanded ? '▼' : '▶'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Expanded Content */}
              {isExpanded && (
                <div className="p-4 border-t border-gray-200 bg-white">
                  {/* Full Strategic Goal Text */}
                  <div className="mb-4">
                    <h5 className="text-xs font-medium text-gray-700 mb-2">Strategic Goal (Full Text):</h5>
                    <p className="text-sm text-gray-900 bg-gray-50 p-3 rounded border">
                      {goal.full_goal}
                    </p>
                  </div>

                  {/* Currency Breakdown */}
                  <div className="mb-4">
                    <h5 className="text-xs font-medium text-gray-700 mb-2">Currency Distribution:</h5>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                      {Object.entries(goal.currency_breakdown).map(([currency, data]) => (
                        <div key={currency} className="bg-blue-50 p-2 rounded text-center">
                          <div className="text-xs font-medium text-blue-900">
                            {getCurrencySymbol(currency)}{currency.replace('amount_', '').toUpperCase()}
                          </div>
                          <div className="text-sm font-bold text-blue-700">
                            {data.count} risk{data.count !== 1 ? 's' : ''}
                          </div>
                          <div className="text-xs text-blue-600">
                            Score: {formatNumber(data.total_score, { decimals: 1, showDecimals: true })}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Individual Risks */}
                  <div>
                    <h5 className="text-xs font-medium text-gray-700 mb-2">Individual Risks:</h5>
                    <div className="space-y-2">
                      {goal.risks.map((risk) => (
                        <div key={risk.id} className="flex items-center justify-between p-2 bg-gray-50 rounded text-sm">
                          <div className="flex-1 min-w-0">
                            <div className="font-medium text-gray-900 truncate">{risk.title}</div>
                            <div className="text-xs text-gray-500">
                              {risk.department} • ID: {risk.id}
                            </div>
                          </div>
                          <div className="flex items-center space-x-2">
                            <span className="text-xs text-gray-600">
                              {getCurrencySymbol(risk.impact_unit)}{risk.impact_unit.replace('amount_', '').toUpperCase()}
                            </span>
                            <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getRiskScoreColor(risk.score)}`}>
                              {formatNumber(risk.score, { decimals: 1, showDecimals: true })}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {data.strategic_goals.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          <div className="text-4xl mb-2">🎯</div>
          <p>No strategic goals found</p>
          <p className="text-sm">Add strategic goals to your amount-based risks to see breakdown</p>
        </div>
      )}
    </div>
  );
};

// Top Amount-Based Risks Interactive Table Component
const TopAmountRisksTable = ({ data }) => {
  const [sortColumn, setSortColumn] = useState('effective_score');
  const [sortDirection, setSortDirection] = useState('desc');
  const [filterTag, setFilterTag] = useState('');
  const [filterDepartment, setFilterDepartment] = useState('');

  if (!data || !data.risks) {
    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        <h3 className="text-lg font-semibold mb-4">Top 10 Amount-Based Risks</h3>
        <div className="text-center py-8 text-gray-500">
          <div className="text-4xl mb-2">📊</div>
          <p>No amount-based risks data available</p>
        </div>
      </div>
    );
  }

  const handleSort = (column) => {
    if (sortColumn === column) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortColumn(column);
      setSortDirection('desc');
    }
  };

  // Get all unique tags and departments for filtering
  const allTags = [...new Set(data.risks.flatMap(risk => risk.tags || []))].filter(Boolean);
  const allDepartments = [...new Set(data.risks.map(risk => risk.related_department))].filter(Boolean);

  // Filter and sort the data
  let filteredRisks = data.risks.filter(risk => {
    const matchesTag = !filterTag || (risk.tags && risk.tags.includes(filterTag));
    const matchesDepartment = !filterDepartment || risk.related_department === filterDepartment;
    return matchesTag && matchesDepartment;
  });

  // Sort the filtered data
  filteredRisks.sort((a, b) => {
    let aValue = a[sortColumn];
    let bValue = b[sortColumn];
    
    // Handle different data types
    if (typeof aValue === 'string') {
      aValue = aValue.toLowerCase();
      bValue = bValue.toLowerCase();
    }
    
    if (sortDirection === 'asc') {
      return aValue > bValue ? 1 : -1;
    } else {
      return aValue < bValue ? 1 : -1;
    }
  });

  const getCurrencySymbol = (unit) => {
    const symbols = {
      'amount_usd': '$',
      'amount_eur': '€', 
      'amount_tl': '₺',
      'amount_rub': '₽',
      'amount': ''
    };
    return symbols[unit] || '';
  };

  const getRiskScoreColor = (score) => {
    if (score >= 15) return 'text-red-600 bg-red-100';
    if (score >= 9) return 'text-yellow-600 bg-yellow-100';
    return 'text-green-600 bg-green-100';
  };

  const SortIcon = ({ column }) => {
    if (sortColumn !== column) {
      return <span className="text-gray-400">↕️</span>;
    }
    return sortDirection === 'asc' ? <span className="text-blue-600">↑</span> : <span className="text-blue-600">↓</span>;
  };

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">Top 10 Amount-Based Risks</h3>
          <p className="text-sm text-gray-600">
            Showing {filteredRisks.length} of {data.total_amount_risks} amount-based risks (sorted by residual score)
          </p>
        </div>
        
        {/* Filters */}
        <div className="flex space-x-4">
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Filter by Tag</label>
            <select
              value={filterTag}
              onChange={(e) => setFilterTag(e.target.value)}
              className="text-sm border border-gray-300 rounded px-2 py-1 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="">All Tags</option>
              {allTags.map(tag => (
                <option key={tag} value={tag}>{tag}</option>
              ))}
            </select>
          </div>
          
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Filter by Department</label>
            <select
              value={filterDepartment}
              onChange={(e) => setFilterDepartment(e.target.value)}
              className="text-sm border border-gray-300 rounded px-2 py-1 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="">All Departments</option>
              {allDepartments.map(dept => (
                <option key={dept} value={dept}>{dept}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Interactive Table */}
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th 
                className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('title')}
              >
                <div className="flex items-center space-x-1">
                  <span>Risk Title</span>
                  <SortIcon column="title" />
                </div>
              </th>
              <th 
                className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('category')}
              >
                <div className="flex items-center space-x-1">
                  <span>Category</span>
                  <SortIcon column="category" />
                </div>
              </th>
              <th 
                className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('related_department')}
              >
                <div className="flex items-center space-x-1">
                  <span>Department</span>
                  <SortIcon column="related_department" />
                </div>
              </th>
              <th 
                className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('effective_score')}
              >
                <div className="flex items-center space-x-1">
                  <span>Residual Score</span>
                  <SortIcon column="effective_score" />
                </div>
              </th>
              <th 
                className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('impact')}
              >
                <div className="flex items-center space-x-1">
                  <span>Impact</span>
                  <SortIcon column="impact" />
                </div>
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Tags
              </th>
              <th 
                className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('owner_name')}
              >
                <div className="flex items-center space-x-1">
                  <span>Owner</span>
                  <SortIcon column="owner_name" />
                </div>
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {filteredRisks.slice(0, 10).map((risk, index) => (
              <tr key={risk.id} className="hover:bg-gray-50">
                <td className="px-4 py-4 whitespace-nowrap">
                  <div className="flex items-center">
                    <div className="flex-shrink-0 h-8 w-8 bg-blue-500 rounded-full flex items-center justify-center text-white text-sm font-medium">
                      {index + 1}
                    </div>
                    <div className="ml-3">
                      <div className="text-sm font-medium text-gray-900">{risk.title}</div>
                      <div className="text-sm text-gray-500">ID: {risk.id}</div>
                    </div>
                  </div>
                </td>
                <td className="px-4 py-4 whitespace-nowrap">
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                    {risk.category}
                  </span>
                </td>
                <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-900">
                  {risk.related_department}
                </td>
                <td className="px-4 py-4 whitespace-nowrap">
                  <div className="flex flex-col space-y-1">
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getRiskScoreColor(risk.effective_score)}`}>
                      {formatNumber(risk.effective_score, { decimals: 1, showDecimals: true })}
                    </span>
                    {risk.residual_score !== null ? (
                      <span className="text-xs text-green-600">Residual</span>
                    ) : (
                      <span className="text-xs text-gray-500">Inherent</span>
                    )}
                  </div>
                </td>
                <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-900">
                  <div className="flex items-center space-x-1">
                    <span>{getCurrencySymbol(risk.impact_unit)}</span>
                    <span>{formatNumber(risk.residual_impact !== null ? risk.residual_impact : risk.impact, { decimals: 0, isAmount: true })}</span>
                    <span className="text-xs text-gray-500">{risk.impact_unit.replace('amount_', '').toUpperCase()}</span>
                  </div>
                </td>
                <td className="px-4 py-4">
                  <div className="flex flex-wrap gap-1">
                    {risk.tags && risk.tags.length > 0 ? (
                      risk.tags.slice(0, 3).map((tag, tagIndex) => (
                        <span key={tagIndex} className="inline-flex items-center px-2 py-1 rounded-md text-xs font-medium bg-gray-100 text-gray-800">
                          {tag}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-gray-400">No tags</span>
                    )}
                    {risk.tags && risk.tags.length > 3 && (
                      <span className="text-xs text-gray-500">+{risk.tags.length - 3} more</span>
                    )}
                  </div>
                </td>
                <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-900">
                  <div>
                    <div className="font-medium">{risk.owner_name}</div>
                    <div className="text-gray-500 text-xs">{risk.owner_email}</div>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {filteredRisks.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          <div className="text-4xl mb-2">🔍</div>
          <p>No risks match the current filters</p>
          <p className="text-sm">Try adjusting your filter criteria</p>
        </div>
      )}
    </div>
  );
};

// Dashboard Component (Updated with navigation)
const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [heatmapData, setHeatmapData] = useState([]);
  const [departmentBreakdown, setDepartmentBreakdown] = useState(null);
  const [topAmountRisks, setTopAmountRisks] = useState(null);
  const [strategicGoalsBreakdown, setStrategicGoalsBreakdown] = useState(null);
  const [criticalRisks, setCriticalRisks] = useState(null);
  const [currentPage, setCurrentPage] = useState('dashboard');

  useEffect(() => {
    if (currentPage === 'dashboard') {
      fetchDashboardData();
    }
  }, [currentPage]);

  const fetchDashboardData = async () => {
    try {
      const [statsResponse, heatmapResponse, departmentResponse, topRisksResponse, strategicGoalsResponse, criticalRisksResponse] = await Promise.all([
        axios.get(`${API}/dashboard/stats`),
        axios.get(`${API}/dashboard/heatmap`),
        axios.get(`${API}/dashboard/department-breakdown`),
        axios.get(`${API}/dashboard/top-amount-risks`),
        axios.get(`${API}/dashboard/strategic-goals-breakdown`),
        axios.get(`${API}/dashboard/critical-risks`)
      ]);
      setStats(statsResponse.data);
      setHeatmapData(heatmapResponse.data.risks);
      setDepartmentBreakdown(departmentResponse.data);
      setTopAmountRisks(topRisksResponse.data);
      setStrategicGoalsBreakdown(strategicGoalsResponse.data);
      setCriticalRisks(criticalRisksResponse.data);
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
        return <DashboardContent stats={stats} heatmapData={heatmapData} departmentBreakdown={departmentBreakdown} topAmountRisks={topAmountRisks} strategicGoalsBreakdown={strategicGoalsBreakdown} criticalRisks={criticalRisks} />;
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
const DashboardContent = ({ stats, heatmapData, departmentBreakdown, topAmountRisks, strategicGoalsBreakdown, criticalRisks }) => {
  const getRiskLevelColor = (level) => {
    switch (level) {
      case 'high': return 'bg-red-500';
      case 'medium': return 'bg-yellow-500';
      case 'low': return 'bg-green-500';
      default: return 'bg-gray-500';
    }
  };

  const HeatMap = ({ heatmapData = [] }) => {
    const [viewMode, setViewMode] = useState('inherent'); // 'inherent', 'residual', 'both'
    const [showAppetiteOverlay, setShowAppetiteOverlay] = useState(false);
    const [selectedAppetiteCategory, setSelectedAppetiteCategory] = useState('financial');
    const [appetiteThresholds, setAppetiteThresholds] = useState(null);
    
    // Enterprise Support State
    const [enterprises, setEnterprises] = useState([
      { id: 'default', name: 'Default Enterprise', description: 'Default enterprise configuration' },
      { id: 'subsidiary1', name: 'European Subsidiary', description: 'European operations subsidiary' },
      { id: 'subsidiary2', name: 'Asian Operations', description: 'Asian market operations' }
    ]);
    const [selectedEnterprise, setSelectedEnterprise] = useState('default');
    
    // Risk Detail Modal State
    const [selectedRisk, setSelectedRisk] = useState(null);
    const [showRiskDetail, setShowRiskDetail] = useState(false);
    
    // Debug: Log heatmap data
    console.log('HeatMap received data:', heatmapData.length, 'risks');
    
    // Fetch appetite thresholds
    useEffect(() => {
      const fetchAppetiteThresholds = async () => {
        try {
          const response = await axios.get(`${API}/risk-appetite/kri-thresholds`);
          setAppetiteThresholds(response.data.kri_thresholds);
        } catch (error) {
          console.error('Error fetching appetite thresholds:', error);
        }
      };
      fetchAppetiteThresholds();
    }, []);
    
    // Fetch KRI options
    // Helper function to get 6-level risk color styling
    const getRisk6LevelColor = (risk) => {
      const appetiteStatus = risk.priority_appetite_status || risk.inherent_appetite_status;
      
      if (!appetiteStatus) {
        // Fallback to gray if no appetite status
        return { backgroundColor: '#f3f4f6', color: '#6b7280' };
      }
      
      const colorMap = {
        'very_low': { backgroundColor: 'rgb(34, 197, 94)', color: 'white' },
        'low': { backgroundColor: 'rgb(250, 180, 20)', color: 'black' },
        'medium': { backgroundColor: 'rgb(255, 100, 0)', color: 'white' },
        'high': { backgroundColor: 'rgb(170, 30, 0)', color: 'white' },
        'very_high': { backgroundColor: 'rgb(100, 0, 0)', color: 'white' },
        'critical': { backgroundColor: 'rgb(0, 0, 0)', color: 'white' }
      };
      
      return colorMap[appetiteStatus.level] || { backgroundColor: '#f3f4f6', color: '#6b7280' };
    };

    // Handle risk cell click
    const handleRiskCellClick = (cellRisks) => {
      if (cellRisks && cellRisks.length > 0) {
        // Show the first risk or allow user to select if multiple
        setSelectedRisk(cellRisks[0]);
        setShowRiskDetail(true);
      }
    };
    
    // Process heat map data based on view mode and enterprise filter
    const getProcessedHeatmapData = () => {
      // Apply enterprise filtering
      let sourceData = heatmapData.filter(risk => 
        risk.enterprise_id === selectedEnterprise || (!risk.enterprise_id && selectedEnterprise === 'default')
      );
      
      let filteredData;
      if (viewMode === 'inherent') {
        filteredData = sourceData.filter(risk => risk.type === 'inherent');
      } else if (viewMode === 'residual') {
        filteredData = sourceData.filter(risk => risk.type === 'residual');
      } else if (viewMode === 'both') {
        filteredData = sourceData; // Show all inherent and residual
      } else {
        filteredData = sourceData;
      }
      
      return filteredData;
    };
    
    const filteredHeatmapData = getProcessedHeatmapData();
    
    // Debug: Log filtered data
    console.log('Filtered heatmap data for view mode', viewMode, ':', filteredHeatmapData.length, 'risks');
    if (filteredHeatmapData.length > 0) {
      console.log('First 3 risks:', filteredHeatmapData.slice(0, 3).map(r => ({
        id: r.id,
        title: r.title,
        likelihood: r.likelihood,
        impact: r.impact,
        type: r.type
      })));
    }
    
    // Get appetite zone for a given risk score and category
    const getAppetiteZone = (score, riskCategory) => {
      if (!appetiteThresholds || !showAppetiteOverlay) return null;
      
      const categoryData = appetiteThresholds[riskCategory || selectedAppetiteCategory];
      if (!categoryData) return null;
      
      // Use the score_thresholds from the category (these are calculated from KRI thresholds)
      const thresholds = categoryData.score_thresholds;
      if (!thresholds) return null;
      
      if (score <= thresholds.low) return 'on_target';
      if (score <= thresholds.medium) return 'within_tolerance'; 
      if (score <= thresholds.high) return 'out_of_tolerance';
      return 'critical';
    };
    
    // Get appetite zone styling
    const getAppetiteZoneStyle = (zone) => {
      switch (zone) {
        case 'on_target': return 'border-2 border-green-500 bg-green-100 bg-opacity-20';
        case 'within_tolerance': return 'border-2 border-yellow-500 bg-yellow-100 bg-opacity-20';
        case 'out_of_tolerance': return 'border-2 border-orange-500 bg-orange-100 bg-opacity-20';
        case 'critical': return 'border-2 border-red-500 bg-red-100 bg-opacity-20';
        default: return '';
      }
    };
    
    // Create 5x5 grid for heat map with 6-level classification and clickable cells
    const grid = [];
    for (let impact = 5; impact >= 1; impact--) {
      for (let likelihood = 1; likelihood <= 5; likelihood++) {
        // Convert grid position to likelihood ranges (percentage values)
        const likelihoodMin = (likelihood - 1) * 20;
        const likelihoodMax = likelihood * 20;
        
        const cellRisks = filteredHeatmapData.filter(r => {
          const riskLikelihood = r.likelihood;
          const riskImpact = r.impact;
          
          // Check if risk falls in this cell based on impact scale (1-5)
          const isInImpactRange = Math.round(riskImpact) === impact || 
                                  (impact === 1 && riskImpact >= 0.1 && riskImpact <= 1) ||
                                  (impact === 2 && riskImpact > 1 && riskImpact <= 2) ||
                                  (impact === 3 && riskImpact > 2 && riskImpact <= 3) ||
                                  (impact === 4 && riskImpact > 3 && riskImpact <= 4) ||
                                  (impact === 5 && riskImpact > 4 && riskImpact <= 5);
          
          // Check if risk falls in this cell based on likelihood percentage (0.1%-100%)
          const isInLikelihoodRange = likelihood === 1 ? 
            (riskLikelihood >= 0.1 && riskLikelihood <= likelihoodMax) :
            (riskLikelihood > likelihoodMin && riskLikelihood <= likelihoodMax);
          
          return isInImpactRange && isInLikelihoodRange;
        });
        
        const score = (likelihoodMax * impact) / 20; // Use max likelihood for scoring
        
        // Get the most critical 6-level classification in this cell
        let cellLevel = 'low'; // default fallback
        let cellClassification = null;
        if (cellRisks.length > 0) {
          const riskLevels = ['very_low', 'low', 'medium', 'high', 'very_high', 'critical'];
          let highestLevelIndex = 0;
          
          cellRisks.forEach(risk => {
            const appetiteStatus = risk.priority_appetite_status || risk.inherent_appetite_status;
            if (appetiteStatus) {
              const levelIndex = riskLevels.indexOf(appetiteStatus.level);
              if (levelIndex > highestLevelIndex) {
                highestLevelIndex = levelIndex;
                cellLevel = appetiteStatus.level;
                cellClassification = appetiteStatus;
              }
            }
          });
          
          // Map 6-level to legacy 3-level for backward compatibility
          if (['very_low', 'low'].includes(cellLevel)) {
            cellLevel = 'low';
          } else if (['medium', 'high'].includes(cellLevel)) {
            cellLevel = 'medium';
          } else if (['very_high', 'critical'].includes(cellLevel)) {
            cellLevel = 'high';
          }
        }
        
        // Determine appetite zone based on the most common category in the cell
        let appetiteZone = null;
        if (cellRisks.length > 0) {
          const categoryCount = {};
          cellRisks.forEach(risk => {
            categoryCount[risk.category] = (categoryCount[risk.category] || 0) + 1;
          });
          
          const mostCommonCategory = Object.keys(categoryCount).reduce((a, b) => 
            categoryCount[a] > categoryCount[b] ? a : b
          );
          
          appetiteZone = getAppetiteZone(score, mostCommonCategory);
        } else {
          appetiteZone = getAppetiteZone(score, selectedAppetiteCategory);
        }
        
        grid.push({
          likelihood,
          likelihoodRange: `${formatNumber(likelihoodMin + 0.1, { decimals: 1, showDecimals: true })}%-${formatNumber(likelihoodMax, { decimals: 0 })}%`,
          impact,
          score,
          level: cellLevel,
          classification: cellClassification,
          risks: cellRisks,
          count: cellRisks.length,
          appetiteZone
        });
      }
    }

    const getViewModeLabel = () => {
      switch (viewMode) {
        case 'inherent': return 'Inherent Risk Heat Map';
        case 'residual': return 'Residual Risk Heat Map';
        case 'both': return 'Combined Risk Heat Map (Inherent + Residual)';
        default: return 'Risk Heat Map';
      }
    };

    const getViewModeDescription = () => {
      switch (viewMode) {
        case 'inherent': return 'Showing risks before mitigation controls';
        case 'residual': return 'Showing risks after mitigation controls';
        case 'both': return 'Showing both inherent and residual risks';
        default: return '';
      }
    };

    // Risk Detail Modal Component
    const RiskDetailModal = ({ risk, onClose }) => {
      if (!risk) return null;

      const appetiteStatus = risk.priority_appetite_status || risk.inherent_appetite_status;
      const residualScore = risk.residual_score || null;
      
      return (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200">
              <div className="flex justify-between items-start">
                <div>
                  <h2 className="text-2xl font-bold text-gray-900">{risk.title}</h2>
                  <p className="text-sm text-gray-600 mt-1">{risk.category?.replace('_', '/')}</p>
                </div>
                <button
                  onClick={onClose}
                  className="text-gray-400 hover:text-gray-600 text-2xl"
                >
                  ×
                </button>
              </div>
            </div>
            
            <div className="p-6 space-y-6">
              {/* Risk Classification */}
              {appetiteStatus && (
                <div className="bg-gray-50 p-4 rounded-lg">
                  <h3 className="text-lg font-semibold mb-3">Risk Classification</h3>
                  <div className="flex items-center space-x-3">
                    <div 
                      className="px-3 py-1 rounded-full text-sm font-medium"
                      style={getRisk6LevelColor(risk)}
                    >
                      {appetiteStatus.label}
                    </div>
                    <span className="text-gray-600 text-sm">{appetiteStatus.description}</span>
                  </div>
                </div>
              )}
              
              {/* Risk Details */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h4 className="font-semibold text-gray-900 mb-2">Risk Information</h4>
                  <div className="space-y-2 text-sm">
                    <div><span className="font-medium">Owner:</span> {risk.owner_name || 'Not assigned'}</div>
                    <div><span className="font-medium">Email:</span> {risk.owner_email || 'Not provided'}</div>
                    <div><span className="font-medium">Department:</span> {risk.related_department || 'Unassigned'}</div>
                    <div><span className="font-medium">Status:</span> <span className="capitalize">{risk.status}</span></div>
                  </div>
                </div>
                
                <div>
                  <h4 className="font-semibold text-gray-900 mb-2">Risk Scores</h4>
                  <div className="space-y-2 text-sm">
                    <div>
                      <span className="font-medium">Inherent Score:</span> 
                      <span className="ml-2">{formatNumber(risk.inherent_score || 0, { decimals: 2, showDecimals: true })}</span>
                    </div>
                    {residualScore && (
                      <div>
                        <span className="font-medium">Residual Score:</span> 
                        <span className="ml-2">{formatNumber(residualScore, { decimals: 2, showDecimals: true })}</span>
                      </div>
                    )}
                    <div>
                      <span className="font-medium">Likelihood:</span> 
                      <span className="ml-2">{formatNumber(risk.likelihood || 0, { decimals: 1, showDecimals: true })}%</span>
                    </div>
                    <div>
                      <span className="font-medium">Impact:</span> 
                      <span className="ml-2">{formatNumber(risk.impact || 0, { decimals: 2, showDecimals: true })} {risk.impact_unit || ''}</span>
                    </div>
                  </div>
                </div>
              </div>
              
              {/* Description */}
              <div>
                <h4 className="font-semibold text-gray-900 mb-2">Description</h4>
                <p className="text-gray-700 text-sm">{risk.description || 'No description provided'}</p>
              </div>
              
              {/* Enhanced Fields */}
              {(risk.strategic_goals || risk.control_description || risk.opportunity_description) && (
                <div className="space-y-4">
                  {risk.strategic_goals && (
                    <div>
                      <h4 className="font-semibold text-gray-900 mb-2">Strategic Goals</h4>
                      <p className="text-gray-700 text-sm">{risk.strategic_goals}</p>
                    </div>
                  )}
                  
                  {risk.control_description && (
                    <div>
                      <h4 className="font-semibold text-gray-900 mb-2">Control Description</h4>
                      <p className="text-gray-700 text-sm">{risk.control_description}</p>
                    </div>
                  )}
                  
                  {risk.opportunity_description && (
                    <div>
                      <h4 className="font-semibold text-gray-900 mb-2">Opportunity Description</h4>
                      <p className="text-gray-700 text-sm">{risk.opportunity_description}</p>
                      {(risk.opportunity_impact || risk.opportunity_likelihood) && (
                        <div className="mt-2 text-sm text-gray-600">
                          Impact: {formatNumber(risk.opportunity_impact || 0, { decimals: 2, showDecimals: true })} {risk.impact_unit || ''} | 
                          Likelihood: {formatNumber(risk.opportunity_likelihood || 0, { decimals: 1, showDecimals: true })}%
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
              
              {/* Residual Impact Details */}
              {(risk.residual_likelihood || risk.residual_impact) && (
                <div className="bg-blue-50 p-4 rounded-lg">
                  <h4 className="font-semibold text-gray-900 mb-2">Residual Risk Details</h4>
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    {risk.residual_likelihood && (
                      <div>
                        <span className="font-medium">Residual Likelihood:</span>
                        <span className="ml-2">{formatNumber(risk.residual_likelihood, { decimals: 1, showDecimals: true })}%</span>
                      </div>
                    )}
                    {risk.residual_impact && (
                      <div>
                        <span className="font-medium">Residual Impact:</span>
                        <span className="ml-2">{formatNumber(risk.residual_impact, { decimals: 2, showDecimals: true })} {risk.impact_unit || ''}</span>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
            
            <div className="border-t border-gray-200 p-4">
              <button
                onClick={onClose}
                className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      );
    };

    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        {/* Header with Toggle */}
        <div className="flex justify-between items-center mb-4">
          <div>
            <h3 className="text-lg font-semibold">{getViewModeLabel()}</h3>
            <p className="text-sm text-gray-600">{getViewModeDescription()}</p>
          </div>
        </div>
        
        {/* Enterprise Selector */}
        <div className="mb-4 bg-purple-50 p-3 rounded-lg">
          <div className="flex items-center space-x-4">
            <label className="text-sm font-medium text-gray-700">Enterprise:</label>
            <select
              value={selectedEnterprise}
              onChange={(e) => setSelectedEnterprise(e.target.value)}
              className="px-3 py-1 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-purple-500 focus:border-transparent"
            >
              {enterprises.map(enterprise => (
                <option key={enterprise.id} value={enterprise.id}>
                  {enterprise.name}
                </option>
              ))}
            </select>
            <span className="text-xs text-gray-500">
              Showing heat map for selected enterprise
            </span>
          </div>
        </div>
        {/* Risk Appetite Overlay Controls */}
        <div className="flex justify-between items-center mb-4 bg-gray-50 p-3 rounded-lg">
          <div className="flex items-center space-x-4">
            <label className="flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={showAppetiteOverlay}
                onChange={(e) => setShowAppetiteOverlay(e.target.checked)}
                className="sr-only"
              />
              <div className={`relative inline-flex items-center h-6 rounded-full w-11 transition-colors focus:outline-none ${
                showAppetiteOverlay ? 'bg-blue-600' : 'bg-gray-200'
              }`}>
                <span className={`inline-block w-4 h-4 rounded-full bg-white shadow transform transition-transform ${
                  showAppetiteOverlay ? 'translate-x-6' : 'translate-x-1'
                }`} />
              </div>
              <span className="ml-3 text-sm font-medium text-gray-700">Show Risk Appetite Zones</span>
            </label>
            
            {showAppetiteOverlay && (
              <div className="flex items-center space-x-2">
                <span className="text-sm text-gray-600">Category:</span>
                <select
                  value={selectedAppetiteCategory}
                  onChange={(e) => setSelectedAppetiteCategory(e.target.value)}
                  className="px-2 py-1 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="financial">Financial</option>
                  <option value="operational">Operational</option>
                  <option value="market">Market</option>
                  <option value="compliance_reputational">Compliance/Reputational</option>
                  <option value="strategic">Strategic</option>
                  <option value="external">External</option>
                </select>
              </div>
            )}
          </div>
          
          {showAppetiteOverlay && appetiteThresholds && (
            <div className="text-xs text-gray-600">
              <span className="font-medium">Thresholds:</span>
              <span className="ml-2 text-green-600">≤{appetiteThresholds[selectedAppetiteCategory]?.score_thresholds?.low}</span>
              <span className="ml-1 text-yellow-600">≤{appetiteThresholds[selectedAppetiteCategory]?.score_thresholds?.medium}</span>
              <span className="ml-1 text-orange-600">≤{appetiteThresholds[selectedAppetiteCategory]?.score_thresholds?.high}</span>
              <span className="ml-1 text-red-600">&gt;{appetiteThresholds[selectedAppetiteCategory]?.score_thresholds?.high}</span>
            </div>
          )}
        </div>
        
        {/* Heat Map Grid */}
          
        {/* View Mode Controls */}
        <div className="mb-4">
          {/* View Mode Toggle */}
          <div className="flex bg-gray-100 rounded-lg p-1">
            <button
              onClick={() => setViewMode('inherent')}
              className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${
                viewMode === 'inherent' 
                  ? 'bg-blue-600 text-white' 
                  : 'text-gray-700 hover:bg-gray-200'
              }`}
            >
              Inherent
            </button>
            <button
              onClick={() => setViewMode('residual')}
              className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${
                viewMode === 'residual' 
                  ? 'bg-green-600 text-white' 
                  : 'text-gray-700 hover:bg-gray-200'
              }`}
            >
              Residual
            </button>
            <button
              onClick={() => setViewMode('both')}
              className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${
                viewMode === 'both' 
                  ? 'bg-orange-600 text-white' 
                  : 'text-gray-700 hover:bg-gray-200'
              }`}
            >
              Both
            </button>
          </div>
        </div>
        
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
                  className={`${getRiskLevelColor(cell.level || 'low')} ${cell.level === 'high' ? 'bg-opacity-80' : cell.level === 'medium' ? 'bg-opacity-60' : 'bg-opacity-40'} 
                            ${cell.appetiteZone ? getAppetiteZoneStyle(cell.appetiteZone) : 'border border-gray-300'}
                            flex items-center justify-center text-white font-bold text-sm relative group cursor-pointer`}
                  title={`${cell.likelihoodRange} x I${cell.impact} (${cell.count} risks)${cell.appetiteZone && showAppetiteOverlay ? ` - ${cell.appetiteZone.replace('_', ' ')}` : ''}`}
                  onClick={() => handleRiskCellClick(cell.risks)}
                >
                  {cell.count > 0 && (
                    <span className="bg-black bg-opacity-50 rounded-full w-6 h-6 flex items-center justify-center text-xs">
                      {formatNumber(cell.count)}
                    </span>
                  )}
                  
                  {/* Enhanced Tooltip with Risk Type Info */}
                  <div className="absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-3 py-2 bg-black text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity z-10 pointer-events-none">
                    <div className="whitespace-nowrap">
                      <strong>{cell.likelihoodRange} × I{cell.impact}</strong>
                      <br />
                      {formatNumber(cell.count)} risk{cell.count !== 1 ? 's' : ''}
                      {cell.classification && (
                        <div className="mt-1 text-blue-300">
                          <span className="text-xs">🎯 </span>
                          <span>{cell.classification.label}</span>
                        </div>
                      )}
                      {showAppetiteOverlay && cell.appetiteZone && (
                        <div className="mt-1 text-blue-300">
                          <span className="text-xs">🎯 </span>
                          {cell.appetiteZone === 'on_target' && <span className="text-green-300">On Target</span>}
                          {cell.appetiteZone === 'within_tolerance' && <span className="text-yellow-300">Within Tolerance</span>}
                          {cell.appetiteZone === 'out_of_tolerance' && <span className="text-orange-300">Out of Tolerance</span>}
                          {cell.appetiteZone === 'critical' && <span className="text-red-300">Critical</span>}
                          <span className="text-gray-400"> ({selectedAppetiteCategory})</span>
                        </div>
                      )}
                      {viewMode === 'both' && cell.risks.length > 0 && (
                        <div className="mt-1 text-gray-300">
                          {formatNumber(cell.risks.filter(r => r.type === 'inherent').length)} inherent, {formatNumber(cell.risks.filter(r => r.type === 'residual').length)} residual
                        </div>
                      )}
                      {viewMode === 'residual_priority' && cell.risks.length > 0 && (
                        <div className="mt-1 text-gray-300">
                          {formatNumber(cell.risks.filter(r => r.type === 'residual').length)} residual, {formatNumber(cell.risks.filter(r => r.type === 'inherent').length)} inherent
                        </div>
                      )}
                      {cell.risks.length > 0 && (
                        <div className="mt-1 border-t border-gray-600 pt-1">
                          {cell.risks.slice(0, 3).map(risk => (
                            <div key={risk.id} className="truncate max-w-48">
                              {viewMode === 'residual_priority' ? 
                                (risk.type === 'residual' ? '🎯 ' : '⚠️ ') : 
                                (risk.type === 'residual' ? '🔄 ' : '⚠️ ')
                              }
                              {risk.title}
                              {viewMode === 'residual_priority' && risk.type === 'residual' && (
                                <span className="text-green-300 ml-1">(Controlled)</span>
                              )}
                              {/* Department Info */}
                              {risk.related_department && (
                                <span className="text-gray-400 ml-1">({risk.related_department})</span>
                              )}
                              {/* KRI Indicators */}
                              {risk.has_kri && (
                                <span className="text-purple-300 ml-1">📊</span>
                              )}
                              {risk.threshold_breach && (
                                <span className="text-red-300 ml-1 font-bold">⚠️</span>
                              )}
                            </div>
                          ))}
                          {cell.risks.length > 3 && (
                            <div className="text-gray-400">... and {formatNumber(cell.risks.length - 3)} more</div>
                          )}
                          <div className="mt-1 text-xs text-gray-400">
                            Click cell to view details
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <div className="text-center mt-4 text-sm font-medium text-gray-700">
              Likelihood (%) →
            </div>
            <div className="flex justify-between text-xs text-gray-500 mt-1 w-80 mx-auto">
              <span>0.1-20%</span><span>20.1-40%</span><span>40.1-60%</span><span>60.1-80%</span><span>80.1-100%</span>
            </div>
          </div>
        </div>
        
        {/* Enhanced Legend with View Mode Info */}
        <div className="flex justify-between items-center mt-4">
          {/* Risk Appetite Zone Indicators */}
          {showAppetiteOverlay && (
            <div className="flex items-center space-x-4 text-xs">
              <div className="flex items-center">
                <div className="w-4 h-4 border-2 border-green-500 bg-green-100 bg-opacity-20 mr-1"></div>
                <span className="text-gray-600">On Target</span>
              </div>
              <div className="flex items-center">
                <div className="w-4 h-4 border-2 border-yellow-500 bg-yellow-100 bg-opacity-20 mr-1"></div>
                <span className="text-gray-600">Within Tolerance</span>
              </div>
              <div className="flex items-center">
                <div className="w-4 h-4 border-2 border-orange-500 bg-orange-100 bg-opacity-20 mr-1"></div>
                <span className="text-gray-600">Out of Tolerance</span>
              </div>
              <div className="flex items-center">
                <div className="w-4 h-4 border-2 border-red-500 bg-red-100 bg-opacity-20 mr-1"></div>
                <span className="text-gray-600">Critical</span>
              </div>
            </div>
          )}
          
          {/* Risk Type Indicators */}
          {viewMode === 'both' && !showAppetiteOverlay && (
            <div className="flex items-center space-x-4 text-sm">
              <div className="flex items-center">
                <span className="mr-1">⚠️</span>
                <span className="text-gray-600">Inherent</span>
              </div>
              <div className="flex items-center">
                <span className="mr-1">🔄</span>
                <span className="text-gray-600">Residual</span>
              </div>
            </div>
          )}
          {viewMode === 'residual_priority' && !showAppetiteOverlay && (
            <div className="flex items-center space-x-4 text-sm">
              <div className="flex items-center">
                <span className="mr-1">🎯</span>
                <span className="text-gray-600">Controlled (Residual)</span>
              </div>
              <div className="flex items-center">
                <span className="mr-1">⚠️</span>
                <span className="text-gray-600">Uncontrolled (Inherent)</span>
              </div>
            </div>
          )}
        </div>
        
        {/* Risk Detail Modal */}
        {showRiskDetail && selectedRisk && (
          <RiskDetailModal 
            risk={selectedRisk} 
            onClose={() => {
              setShowRiskDetail(false);
              setSelectedRisk(null);
            }} 
          />
        )}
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
              <p className="text-2xl font-bold text-gray-900">{stats?.total_risks || 0}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-red-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">C</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Critical Risks</p>
              <div className="flex items-center space-x-2">
                <p className="text-2xl font-bold text-gray-900">{criticalRisks?.total_critical_count || 0}</p>
                {criticalRisks?.total_critical_count > 0 && (
                  <span className="text-xs bg-red-100 text-red-800 px-2 py-1 rounded-full font-medium">
                    Avg: {criticalRisks.average_critical_score.toFixed(1)}
                  </span>
                )}
              </div>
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
              <p className="text-2xl font-bold text-gray-900">{stats?.overdue_actions || 0}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-purple-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">Σ</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Aggregate Risk Score by Currency</p>
              <div className="space-y-1">
                {stats?.aggregate_by_currency && Object.entries(stats.aggregate_by_currency).map(([currency, amount]) => {
                  if (amount > 0) {
                    const currencySymbols = {
                      'amount_usd': '$',
                      'amount_eur': '€',
                      'amount_tl': '₺',
                      'amount_rub': '₽',
                      'amount': ''
                    };
                    const currencyNames = {
                      'amount_usd': '$',
                      'amount_eur': '€', 
                      'amount_tl': 'TL',
                      'amount_rub': '₽',
                      'amount': ''
                    };
                    return (
                      <div key={currency} className="flex items-center space-x-1">
                        <span className="text-lg font-bold text-gray-900">
                          {formatNumber(amount, { decimals: 0, isAmount: true, currency: currencyNames[currency] })}
                        </span>
                      </div>
                    );
                  }
                  return null;
                }).filter(Boolean)}
                {(!stats?.aggregate_by_currency || Object.values(stats.aggregate_by_currency).every(amount => amount === 0)) && (
                  <p className="text-lg font-bold text-gray-900">No amount-based risks</p>
                )}
              </div>
              <p className="text-xs text-gray-400 mt-1">Amount unit risk scores by currency</p>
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
            {stats?.risks_by_category && Object.entries(stats.risks_by_category).map(([category, count]) => (
              <div key={category} className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700 capitalize">
                  {category.replace('_', ' ')}
                </span>
                <div className="flex items-center">
                  <div className="w-32 bg-gray-200 rounded-full h-2 mr-3">
                    <div 
                      className="bg-blue-600 h-2 rounded-full" 
                      style={{ width: `${(stats?.total_risks || 0) > 0 ? (count / stats.total_risks) * 100 : 0}%` }}
                    ></div>
                  </div>
                  <span className="text-sm font-bold text-gray-900 w-8">{formatNumber(count)}</span>
                </div>
              </div>
            ))}
            {(!stats?.risks_by_category || Object.keys(stats.risks_by_category).length === 0) && (
              <div className="text-center text-gray-500 py-4">
                <span>No risk category data available</span>
              </div>
            )}
          </div>
        </div>

        {/* Risk by Status */}
        <div className="bg-white p-6 rounded-lg shadow-md">
          <h3 className="text-lg font-semibold mb-4">Risks by Status</h3>
          <div className="space-y-3">
            {stats?.risks_by_status && Object.entries(stats.risks_by_status).map(([status, count]) => (
              <div key={status} className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700 capitalize">
                  {status.replace('_', ' ')}
                </span>
                <div className="flex items-center">
                  <div className="w-32 bg-gray-200 rounded-full h-2 mr-3">
                    <div 
                      className="bg-green-600 h-2 rounded-full" 
                      style={{ width: `${(stats?.total_risks || 0) > 0 ? (count / stats.total_risks) * 100 : 0}%` }}
                    ></div>
                  </div>
                  <span className="text-sm font-bold text-gray-900 w-8">{formatNumber(count)}</span>
                </div>
              </div>
            ))}
            {(!stats?.risks_by_status || Object.keys(stats.risks_by_status).length === 0) && (
              <div className="text-center text-gray-500 py-4">
                <span>No risk status data available</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Strategic Goals Breakdown */}
      {strategicGoalsBreakdown && (
        <div className="mb-8">
          <StrategicGoalsBreakdown data={strategicGoalsBreakdown} />
        </div>
      )}

      {/* Top 10 Amount-Based Risks Interactive Table */}
      {topAmountRisks && (
        <div className="mb-8">
          <TopAmountRisksTable data={topAmountRisks} />
        </div>
      )}

      {/* Heat Map */}
      <HeatMap heatmapData={heatmapData} />

      {/* Department Risk Pie Chart - Moved to bottom */}
      {departmentBreakdown && (
        <div className="mb-8 mt-8">
          <div className="bg-white p-6 rounded-lg shadow-md">
            <h3 className="text-lg font-semibold mb-2">Aggregate Risk Breakdown by Department</h3>
            <p className="text-xs text-gray-500 mb-4">
              Data sourced from Risk Register using "Related Department" field
            </p>
            <p className="text-sm text-gray-600 mb-6">
              Total Aggregate Score: <span className="font-bold text-purple-600">{formatNumber(departmentBreakdown.total_aggregate_score, { decimals: 1, showDecimals: true })}</span> 
              {" "}({departmentBreakdown.department_count} departments)
            </p>
            
            {departmentBreakdown.departments.length > 0 ? (
              <div className="flex flex-col lg:flex-row items-center gap-8">
                {/* Pie Chart */}
                <div className="flex-shrink-0">
                  <PieChart 
                    departments={departmentBreakdown.departments} 
                    total={departmentBreakdown.total_aggregate_score}
                  />
                </div>
                
                {/* Legend */}
                <div className="flex-1 min-w-0">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {departmentBreakdown.departments.map((dept, index) => (
                      <div key={dept.department || `dept-${index}`} className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
                        <div 
                          className="w-4 h-4 rounded-full flex-shrink-0"
                          style={{ backgroundColor: getDepartmentColor(index) }}
                        ></div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between">
                            <h4 className="font-medium text-gray-900 truncate">{dept.department || 'Unknown Department'}</h4>
                            <div className="flex items-center gap-2 text-sm text-gray-500">
                              <span className="bg-purple-100 text-purple-800 px-2 py-1 rounded text-xs">
                                {dept.risk_count || 0} risks
                              </span>
                            </div>
                          </div>
                          <div className="flex items-center justify-between mt-1">
                            <span className="text-lg font-bold text-gray-900">{formatNumber(dept.aggregate_score || 0, { decimals: 1, showDecimals: true })}</span>
                            <span className="text-sm text-gray-500">{formatNumber(dept.percentage || 0, { decimals: 1, showDecimals: true })}%</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                <div className="text-4xl mb-2">📊</div>
                <p>No amount-based risks with departments found</p>
                <p className="text-sm">Add risks with amount impact units and assign departments to see breakdown</p>
              </div>
            )}
          </div>
        </div>
      )}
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