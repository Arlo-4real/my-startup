import React, { useState, useEffect } from 'react';
import './App.css';
import { Button } from './components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Textarea } from './components/ui/textarea';
import { Badge } from './components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from './components/ui/avatar';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Alert, AlertDescription } from './components/ui/alert';
import { MapPin, Clock, DollarSign, User, Briefcase, Search, Filter, Star, MessageCircle, Phone, Shield, CheckCircle, AlertCircle } from 'lucide-react';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [currentView, setCurrentView] = useState('home');
  const [jobs, setJobs] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(false);

  // Auth state
  const [authMode, setAuthMode] = useState('login');
  const [userType, setUserType] = useState('');

  // SMS Verification state
  const [showSMSVerification, setShowSMSVerification] = useState(false);
  const [smsPhone, setSmsPhone] = useState('');
  const [smsCode, setSmsCode] = useState('');
  const [smsTransactionId, setSmsTransactionId] = useState('');
  const [smsStep, setSmsStep] = useState('phone'); // 'phone', 'code', 'success'
  const [smsCodeExpiry, setSmsCodeExpiry] = useState(null);
  const [smsResendCooldown, setSmsResendCooldown] = useState(0);
  const [phoneVerificationNeeded, setPhoneVerificationNeeded] = useState(false);
  
  // Notification state for better UX
  const [notification, setNotification] = useState({ show: false, message: '', type: 'info' });

  const showNotification = (message, type = 'info') => {
    setNotification({ show: true, message, type });
    setTimeout(() => setNotification({ show: false, message: '', type: 'info' }), 5000);
  };

  // Job creation state
  const [newJob, setNewJob] = useState({
    title: '',
    description: '',
    category: '',
    location: '',
    budget: '',
    budget_type: 'fixed',
    deadline: '',
    urgent: false
  });

  // Bid state
  const [selectedJob, setSelectedJob] = useState(null);
  const [newBid, setNewBid] = useState({
    amount: '',
    message: '',
    delivery_time: ''
  });

  useEffect(() => {
    fetchCategories();
    fetchJobs();
    
    // Check for stored auth token
    const token = localStorage.getItem('auth_token');
    const userData = localStorage.getItem('user_data');
    if (token && userData) {
      try {
        const user = JSON.parse(userData);
        // Ensure user object has all required fields
        const safeUser = {
          id: user.id,
          email: user.email,
          name: user.name || 'User',
          user_type: user.user_type,
          phone: user.phone,
          phone_verified: user.phone_verified || false
        };
        setCurrentUser(safeUser);
        
        // Check if phone verification is needed
        if (!safeUser.phone_verified) {
          setPhoneVerificationNeeded(true);
        }
      } catch (error) {
        console.error('Error parsing user data:', error);
        // Clear corrupted data
        localStorage.removeItem('auth_token');
        localStorage.removeItem('user_data');
      }
    }
  }, []);

  useEffect(() => {
    // Countdown for resend cooldown
    if (smsResendCooldown > 0) {
      const timer = setTimeout(() => setSmsResendCooldown(smsResendCooldown - 1), 1000);
      return () => clearTimeout(timer);
    }
  }, [smsResendCooldown]);

  const fetchCategories = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/categories`);
      const data = await response.json();
      setCategories(data.categories);
    } catch (error) {
      console.error('Error fetching categories:', error);
    }
  };

  const fetchJobs = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/jobs`);
      const data = await response.json();
      setJobs(data.jobs);
    } catch (error) {
      console.error('Error fetching jobs:', error);
    }
  };

  const handleAuth = async (formData) => {
    setLoading(true);
    try {
      const endpoint = authMode === 'login' ? '/api/auth/login' : '/api/auth/register';
      
      let requestData;
      if (authMode === 'login') {
        requestData = {
          email: formData.get('email'),
          password: formData.get('password')
        };
      } else {
        // For registration, we need to validate user type is selected
        if (!userType) {
          showNotification('Please select your role (Post Jobs or Find Work)', 'error');
          setLoading(false);
          return;
        }
        
        requestData = {
          email: formData.get('email'),
          password: formData.get('password'),
          phone: formData.get('phone'),
          name: formData.get('name'),
          user_type: userType,
          location: formData.get('location') || ''
        };
      }

      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestData),
      });

      const data = await response.json();

      if (response.ok) {
        localStorage.setItem('auth_token', data.access_token);
        localStorage.setItem('user_data', JSON.stringify(data.user));
        
        // Ensure user object is properly structured
        const user = {
          id: data.user.id,
          email: data.user.email,
          name: data.user.name,
          user_type: data.user.user_type,
          phone: data.user.phone,
          phone_verified: data.user.phone_verified || false
        };
        
        setCurrentUser(user);
        
        // Reset form state
        setUserType('');
        
        // If user just registered, show phone verification
        if (authMode === 'register') {
          setSmsPhone(user.phone);
          setPhoneVerificationNeeded(true);
          setShowSMSVerification(true);
          setSmsStep('phone');
        }
        
        setCurrentView('jobs');
      } else {
        // Handle different error response formats
        let errorMessage = 'Authentication failed';
        
        if (data.detail) {
          if (typeof data.detail === 'string') {
            errorMessage = data.detail;
          } else if (Array.isArray(data.detail)) {
            // Handle Pydantic validation errors
            errorMessage = data.detail.map(err => err.msg).join(', ');
          } else if (data.detail.msg) {
            errorMessage = data.detail.msg;
          }
        }
        
        showNotification(errorMessage, 'error');
      }
    } catch (error) {
      console.error('Auth error:', error);
      showNotification('Authentication failed. Please try again.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const initiateSMSVerification = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/sms/initiate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          phone_number: smsPhone
        }),
      });

      const data = await response.json();

      if (response.ok) {
        setSmsTransactionId(data.transaction_id);
        setSmsCodeExpiry(new Date(data.expires_at));
        setSmsStep('code');
        setSmsResendCooldown(120); // 2 minutes cooldown
        showNotification('Verification code sent to your phone!', 'success');
      } else {
        let errorMessage = 'Failed to send verification code';
        
        if (data.detail) {
          if (typeof data.detail === 'string') {
            errorMessage = data.detail;
          } else if (Array.isArray(data.detail)) {
            errorMessage = data.detail.map(err => err.msg).join(', ');
          }
        }
        
        showNotification(errorMessage, 'error');
      }
    } catch (error) {
      console.error('SMS initiation error:', error);
      alert('Failed to send verification code. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const verifySMSCode = async () => {
    if (!smsCode || smsCode.length < 4) {
      alert('Please enter a valid verification code');
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/sms/verify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          phone_number: smsPhone,
          verification_code: smsCode
        }),
      });

      const data = await response.json();

      if (response.ok && data.success) {
        // Update user data in storage
        const updatedUser = { 
          ...currentUser, 
          phone_verified: true 
        };
        setCurrentUser(updatedUser);
        localStorage.setItem('user_data', JSON.stringify(updatedUser));
        
        setSmsStep('success');
        setPhoneVerificationNeeded(false);
        setTimeout(() => {
          setShowSMSVerification(false);
          setSmsCode('');
          setSmsStep('phone');
        }, 2000);
      } else {
        let errorMessage = data.message || 'Invalid verification code';
        showNotification(errorMessage, 'error');
      }
    } catch (error) {
      console.error('SMS verification error:', error);
      alert('Verification failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateJob = async (e) => {
    e.preventDefault();
    if (!currentUser || currentUser.user_type !== 'poster') {
      alert('Only job posters can create jobs');
      return;
    }

    if (!currentUser.phone_verified) {
      alert('Please verify your phone number before posting jobs');
      setShowSMSVerification(true);
      return;
    }

    setLoading(true);
    try {
      const token = localStorage.getItem('auth_token');
      const response = await fetch(`${API_BASE_URL}/api/jobs`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          ...newJob,
          budget: parseFloat(newJob.budget)
        }),
      });

      const data = await response.json();

      if (response.ok) {
        alert('Job created successfully!');
        setNewJob({
          title: '',
          description: '',
          category: '',
          location: '',
          budget: '',
          budget_type: 'fixed',
          deadline: '',
          urgent: false
        });
        fetchJobs();
        setCurrentView('jobs');
      } else if (response.status === 403 && data.detail.includes('phone number verification')) {
        alert('Phone verification required. Please verify your phone number first.');
        setShowSMSVerification(true);
      } else {
        alert(data.detail || 'Failed to create job');
      }
    } catch (error) {
      console.error('Job creation error:', error);
      alert('Failed to create job. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handlePlaceBid = async (e) => {
    e.preventDefault();
    if (!currentUser || currentUser.user_type !== 'doer') {
      alert('Only job doers can place bids');
      return;
    }

    if (!currentUser.phone_verified) {
      alert('Please verify your phone number before placing bids');
      setShowSMSVerification(true);
      return;
    }

    setLoading(true);
    try {
      const token = localStorage.getItem('auth_token');
      const response = await fetch(`${API_BASE_URL}/api/bids`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          job_id: selectedJob.id,
          amount: parseFloat(newBid.amount),
          message: newBid.message,
          delivery_time: newBid.delivery_time
        }),
      });

      const data = await response.json();

      if (response.ok) {
        alert('Bid placed successfully!');
        setNewBid({ amount: '', message: '', delivery_time: '' });
        setSelectedJob(null);
        fetchJobs();
      } else if (response.status === 403 && data.detail.includes('phone number verification')) {
        alert('Phone verification required. Please verify your phone number first.');
        setShowSMSVerification(true);
      } else {
        alert(data.detail || 'Failed to place bid');
      }
    } catch (error) {
      console.error('Bid placement error:', error);
      alert('Failed to place bid. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('user_data');
    setCurrentUser(null);
    setCurrentView('home');
    setPhoneVerificationNeeded(false);
    setShowSMSVerification(false);
  };

  const formatDate = (dateString) => {
    try {
      return new Date(dateString).toLocaleDateString();
    } catch {
      return 'Recently';
    }
  };

  const getCategoryIcon = (categoryId) => {
    const category = categories.find(cat => cat.id === categoryId);
    return category ? category.icon : '⚙️';
  };

  const getCategoryName = (categoryId) => {
    const category = categories.find(cat => cat.id === categoryId);
    return category ? category.name : categoryId;
  };

  // SMS Verification Modal Component
  const SMSVerificationModal = () => (
    <Dialog open={showSMSVerification} onOpenChange={(open) => {
      if (!open) {
        setShowSMSVerification(false);
        // Reset SMS state when closing
        setSmsStep('phone');
        setSmsCode('');
        setSmsResendCooldown(0);
      }
    }}>
      <DialogContent className="max-w-md z-50">
        <DialogHeader>
          <DialogTitle className="flex items-center space-x-2">
            <Shield className="h-5 w-5 text-blue-600" />
            <span>Phone Verification</span>
          </DialogTitle>
          <DialogDescription>
            {smsStep === 'phone' && "We'll send a verification code to your phone number"}
            {smsStep === 'code' && "Enter the verification code sent to your phone"}
            {smsStep === 'success' && "Phone number verified successfully!"}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {smsStep === 'phone' && (
            <div className="space-y-4">
              <div>
                <Label htmlFor="sms-phone">Phone Number</Label>
                <div className="flex space-x-2">
                  <Input
                    id="sms-phone"
                    type="tel"
                    value={smsPhone}
                    onChange={(e) => setSmsPhone(e.target.value)}
                    placeholder="+996 XXX XXX XXX"
                    className="flex-1"
                  />
                  <Button 
                    onClick={initiateSMSVerification}
                    disabled={loading || !smsPhone}
                  >
                    {loading ? 'Sending...' : 'Send Code'}
                  </Button>
                </div>
              </div>
              
              <Alert>
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  Make sure your phone number is in the format +996XXXXXXXXX (Kyrgyzstan numbers only)
                </AlertDescription>
              </Alert>
            </div>
          )}

          {smsStep === 'code' && (
            <div className="space-y-4">
              <div>
                <Label htmlFor="sms-code">Verification Code</Label>
                <Input
                  id="sms-code"
                  type="text"
                  value={smsCode}
                  onChange={(e) => setSmsCode(e.target.value)}
                  placeholder="Enter 6-digit code"
                  maxLength={6}
                  className="text-center text-2xl tracking-widest"
                />
              </div>

              <div className="flex space-x-2">
                <Button 
                  onClick={verifySMSCode}
                  disabled={loading || !smsCode}
                  className="flex-1"
                >
                  {loading ? 'Verifying...' : 'Verify Code'}
                </Button>
                
                <Button 
                  variant="outline"
                  onClick={initiateSMSVerification}
                  disabled={loading || smsResendCooldown > 0}
                >
                  {smsResendCooldown > 0 ? `Resend (${smsResendCooldown}s)` : 'Resend'}
                </Button>
              </div>

              {smsCodeExpiry && (
                <p className="text-sm text-gray-500 text-center">
                  Code expires at {smsCodeExpiry.toLocaleTimeString()}
                </p>
              )}
            </div>
          )}

          {smsStep === 'success' && (
            <div className="text-center space-y-4">
              <CheckCircle className="h-16 w-16 text-green-500 mx-auto" />
              <div>
                <h3 className="text-lg font-semibold text-green-700">Verification Complete!</h3>
                <p className="text-sm text-gray-600">
                  Your phone number has been verified successfully.
                </p>
              </div>
              <Button onClick={() => {
                setShowSMSVerification(false);
                setSmsStep('phone');
                setSmsCode('');
              }}>
                Continue
              </Button>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );

  if (!currentUser) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
        <div className="container mx-auto px-4 py-8">
          <div className="text-center mb-8">
            <h1 className="text-4xl font-bold text-gray-900 mb-2">Jumush-ker</h1>
            <p className="text-lg text-gray-600">Kyrgyzstan's Ultimate Job & Gig Platform</p>
            <p className="text-sm text-blue-600 mt-2">✅ SMS Verification Integrated</p>
          </div>

          <div className="max-w-md mx-auto">
            <Card>
              <CardHeader>
                <CardTitle>{authMode === 'login' ? 'Sign In' : 'Create Account'}</CardTitle>
                <CardDescription>
                  {authMode === 'login' 
                    ? 'Welcome back to Jumush-ker' 
                    : 'Join Kyrgyzstan\'s premier job marketplace'
                  }
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={(e) => {
                  e.preventDefault();
                  const formData = new FormData(e.target);
                  handleAuth(formData);
                }}>
                  {authMode === 'register' && (
                    <>
                      <div className="mb-4">
                        <Label htmlFor="name">Full Name</Label>
                        <Input id="name" name="name" required />
                      </div>
                      <div className="mb-4">
                        <Label htmlFor="phone">Phone Number</Label>
                        <Input 
                          id="phone" 
                          name="phone" 
                          type="tel" 
                          placeholder="+996 XXX XXX XXX"
                          required 
                        />
                        <p className="text-xs text-gray-500 mt-1">
                          Kyrgyzstan phone numbers only (+996)
                        </p>
                      </div>
                      <div className="mb-4">
                        <Label htmlFor="user_type">I want to</Label>
                        <select
                          id="user_type"
                          value={userType}
                          onChange={(e) => setUserType(e.target.value)}
                          required
                          className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          <option value="">Choose your role</option>
                          <option value="poster">Post Jobs (Заказчик)</option>
                          <option value="doer">Find Work (Исполнитель)</option>
                        </select>
                      </div>
                      <div className="mb-4">
                        <Label htmlFor="location">Location (Optional)</Label>
                        <Input id="location" name="location" placeholder="e.g., Bishkek, Osh" />
                      </div>
                    </>
                  )}
                  
                  <div className="mb-4">
                    <Label htmlFor="email">Email</Label>
                    <Input id="email" name="email" type="email" required />
                  </div>
                  
                  <div className="mb-6">
                    <Label htmlFor="password">Password</Label>
                    <Input id="password" name="password" type="password" required />
                  </div>
                  
                  <Button type="submit" className="w-full" disabled={loading}>
                    {loading ? 'Processing...' : (authMode === 'login' ? 'Sign In' : 'Create Account')}
                  </Button>
                </form>
                
                <div className="mt-4 text-center">
                  <button
                    onClick={() => {
                      setAuthMode(authMode === 'login' ? 'register' : 'login');
                      setUserType(''); // Reset user type when switching modes
                    }}
                    className="text-blue-600 hover:underline"
                  >
                    {authMode === 'login' 
                      ? "Don't have an account? Sign up" 
                      : "Already have an account? Sign in"
                    }
                  </button>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        <SMSVerificationModal />
        
        {/* Notification Component */}
        {notification.show && (
          <div className={`fixed top-4 right-4 z-50 max-w-md p-4 rounded-lg shadow-lg transition-all duration-300 ${
            notification.type === 'success' ? 'bg-green-500 text-white' :
            notification.type === 'error' ? 'bg-red-500 text-white' :
            'bg-blue-500 text-white'
          }`}>
            <div className="flex items-center space-x-2">
              {notification.type === 'success' && <CheckCircle className="h-5 w-5" />}
              {notification.type === 'error' && <AlertCircle className="h-5 w-5" />}
              <span className="text-sm font-medium">{notification.message}</span>
              <button 
                onClick={() => setNotification({ show: false, message: '', type: 'info' })}
                className="ml-2 text-white hover:text-gray-200"
              >
                ×
              </button>
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <h1 className="text-2xl font-bold text-gray-900">Jumush-ker</h1>
              <nav className="hidden md:flex space-x-6">
                <button 
                  onClick={() => setCurrentView('jobs')}
                  className={`${currentView === 'jobs' ? 'text-blue-600' : 'text-gray-600'} hover:text-blue-600`}
                >
                  Browse Jobs
                </button>
                {currentUser.user_type === 'poster' && (
                  <button 
                    onClick={() => setCurrentView('create-job')}
                    className={`${currentView === 'create-job' ? 'text-blue-600' : 'text-gray-600'} hover:text-blue-600`}
                  >
                    Post a Job
                  </button>
                )}
                {currentUser.user_type === 'doer' && (
                  <button 
                    onClick={() => setCurrentView('my-bids')}
                    className={`${currentView === 'my-bids' ? 'text-blue-600' : 'text-gray-600'} hover:text-blue-600`}
                  >
                    My Bids
                  </button>
                )}
              </nav>
            </div>
            
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <Avatar className="h-8 w-8">
                  <AvatarFallback>{currentUser?.name?.[0] || 'U'}</AvatarFallback>
                </Avatar>
                <span className="text-sm font-medium">{currentUser?.name || 'User'}</span>
                <Badge variant={currentUser.user_type === 'poster' ? 'default' : 'secondary'}>
                  {currentUser.user_type === 'poster' ? 'Poster' : 'Doer'}
                </Badge>
                {currentUser.phone_verified ? (
                  <Badge variant="outline" className="text-green-600 border-green-600">
                    <CheckCircle className="h-3 w-3 mr-1" />
                    Verified
                  </Badge>
                ) : (
                  <Badge variant="outline" className="text-orange-600 border-orange-600 cursor-pointer"
                        onClick={() => setShowSMSVerification(true)}>
                    <AlertCircle className="h-3 w-3 mr-1" />
                    Verify Phone
                  </Badge>
                )}
              </div>
              <Button variant="outline" size="sm" onClick={logout}>
                Logout
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Phone Verification Alert */}
      {phoneVerificationNeeded && !currentUser.phone_verified && (
        <div className="bg-orange-50 border-l-4 border-orange-400 p-4">
          <div className="container mx-auto px-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center">
                <Phone className="h-5 w-5 text-orange-400 mr-3" />
                <div>
                  <p className="text-sm font-medium text-orange-800">
                    Phone verification required
                  </p>
                  <p className="text-xs text-orange-600">
                    Verify your phone number to post jobs and place bids
                  </p>
                </div>
              </div>
              <Button 
                size="sm" 
                onClick={() => setShowSMSVerification(true)}
                className="bg-orange-600 hover:bg-orange-700"
              >
                Verify Now
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        {currentView === 'jobs' && (
          <div>
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-2xl font-bold text-gray-900">Available Jobs</h2>
              <div className="flex items-center space-x-2">
                <Input placeholder="Search jobs..." className="w-64" />
                <Button variant="outline" size="icon">
                  <Search className="h-4 w-4" />
                </Button>
                <Button variant="outline" size="icon">
                  <Filter className="h-4 w-4" />
                </Button>
              </div>
            </div>

            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
              {jobs.map((job) => (
                <Card key={job.id} className="hover:shadow-lg transition-shadow">
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <div>
                        <CardTitle className="text-lg mb-2">{job.title}</CardTitle>
                        <div className="flex items-center space-x-2 text-sm text-gray-600">
                          <span className="text-lg">{getCategoryIcon(job.category)}</span>
                          <span>{getCategoryName(job.category)}</span>
                        </div>
                      </div>
                      {job.urgent && (
                        <Badge variant="destructive">Urgent</Badge>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent>
                    <p className="text-gray-600 mb-4 line-clamp-3">{job.description}</p>
                    
                    <div className="space-y-2 mb-4">
                      <div className="flex items-center space-x-2 text-sm">
                        <DollarSign className="h-4 w-4 text-green-600" />
                        <span className="font-semibold">
                          ${job.budget} {job.budget_type === 'negotiable' && '(Negotiable)'}
                        </span>
                      </div>
                      <div className="flex items-center space-x-2 text-sm text-gray-600">
                        <MapPin className="h-4 w-4" />
                        <span>{job.location}</span>
                      </div>
                      <div className="flex items-center space-x-2 text-sm text-gray-600">
                        <Clock className="h-4 w-4" />
                        <span>Posted {formatDate(job.created_at)}</span>
                      </div>
                    </div>

                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <User className="h-4 w-4 text-gray-400" />
                        <span className="text-sm text-gray-600">{job.poster_name}</span>
                      </div>
                      <div className="flex items-center space-x-1 text-sm text-gray-600">
                        <MessageCircle className="h-4 w-4" />
                        <span>{job.bids_count} bids</span>
                      </div>
                    </div>

                    {currentUser.user_type === 'doer' && (
                      <Dialog>
                        <DialogTrigger asChild>
                          <Button 
                            className="w-full mt-4" 
                            onClick={() => setSelectedJob(job)}
                          >
                            Place Bid
                          </Button>
                        </DialogTrigger>
                        <DialogContent>
                          <DialogHeader>
                            <DialogTitle>Place Your Bid</DialogTitle>
                            <DialogDescription>
                              Submit your proposal for "{job.title}"
                            </DialogDescription>
                          </DialogHeader>
                          <form onSubmit={handlePlaceBid}>
                            <div className="space-y-4">
                              <div>
                                <Label htmlFor="bid-amount">Your Bid Amount ($)</Label>
                                <Input
                                  id="bid-amount"
                                  type="number"
                                  step="0.01"
                                  value={newBid.amount}
                                  onChange={(e) => setNewBid({...newBid, amount: e.target.value})}
                                  required
                                />
                              </div>
                              <div>
                                <Label htmlFor="delivery-time">Delivery Time</Label>
                                <select
                                  id="delivery-time"
                                  value={newBid.delivery_time}
                                  onChange={(e) => setNewBid({...newBid, delivery_time: e.target.value})}
                                  required
                                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                  <option value="">Select delivery time</option>
                                  <option value="same-day">Same Day</option>
                                  <option value="1-day">1 Day</option>
                                  <option value="2-3-days">2-3 Days</option>
                                  <option value="1-week">1 Week</option>
                                  <option value="2-weeks">2 Weeks</option>
                                </select>
                              </div>
                              <div>
                                <Label htmlFor="bid-message">Proposal Message</Label>
                                <Textarea
                                  id="bid-message"
                                  placeholder="Explain why you're the best fit for this job..."
                                  value={newBid.message}
                                  onChange={(e) => setNewBid({...newBid, message: e.target.value})}
                                  required
                                />
                              </div>
                              <Button type="submit" className="w-full" disabled={loading}>
                                {loading ? 'Submitting...' : 'Submit Bid'}
                              </Button>
                            </div>
                          </form>
                        </DialogContent>
                      </Dialog>
                    )}
                  </CardContent>
                </Card>
              ))}
            </div>

            {jobs.length === 0 && (
              <div className="text-center py-12">
                <Briefcase className="h-16 w-16 text-gray-400 mx-auto mb-4" />
                <h3 className="text-lg font-semibold text-gray-900 mb-2">No jobs available</h3>
                <p className="text-gray-600">Check back later for new opportunities!</p>
              </div>
            )}
          </div>
        )}

        {currentView === 'create-job' && currentUser.user_type === 'poster' && (
          <div className="max-w-2xl mx-auto">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">Post a New Job</h2>
            
            {!currentUser.phone_verified && (
              <Alert className="mb-6 border-orange-200 bg-orange-50">
                <AlertCircle className="h-4 w-4 text-orange-600" />
                <AlertDescription className="text-orange-800">
                  Phone verification is required before posting jobs. 
                  <Button 
                    variant="link" 
                    className="p-0 h-auto ml-2 text-orange-600"
                    onClick={() => setShowSMSVerification(true)}
                  >
                    Verify now
                  </Button>
                </AlertDescription>
              </Alert>
            )}
            
            <Card>
              <CardContent className="p-6">
                <form onSubmit={handleCreateJob}>
                  <div className="space-y-4">
                    <div>
                      <Label htmlFor="job-title">Job Title</Label>
                      <Input
                        id="job-title"
                        placeholder="e.g., Need help with apartment cleaning"
                        value={newJob.title}
                        onChange={(e) => setNewJob({...newJob, title: e.target.value})}
                        required
                      />
                    </div>

                    <div>
                      <Label htmlFor="job-category">Category</Label>
                      <select
                        id="job-category"
                        value={newJob.category}
                        onChange={(e) => setNewJob({...newJob, category: e.target.value})}
                        required
                        className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        <option value="">Select a category</option>
                        {categories.map((category) => (
                          <option key={category.id} value={category.id}>
                            {category.icon} {category.name}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <Label htmlFor="job-description">Job Description</Label>
                      <Textarea
                        id="job-description"
                        placeholder="Describe what you need done, requirements, and any specific details..."
                        value={newJob.description}
                        onChange={(e) => setNewJob({...newJob, description: e.target.value})}
                        rows={4}
                        required
                      />
                    </div>

                    <div>
                      <Label htmlFor="job-location">Location</Label>
                      <Input
                        id="job-location"
                        placeholder="e.g., Bishkek, Mikrorayon 12"
                        value={newJob.location}
                        onChange={(e) => setNewJob({...newJob, location: e.target.value})}
                        required
                      />
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="job-budget">Budget ($)</Label>
                        <Input
                          id="job-budget"
                          type="number"
                          step="0.01"
                          placeholder="0.00"
                          value={newJob.budget}
                          onChange={(e) => setNewJob({...newJob, budget: e.target.value})}
                          required
                        />
                      </div>
                      <div>
                        <Label htmlFor="budget-type">Budget Type</Label>
                        <select
                          id="budget-type"
                          value={newJob.budget_type}
                          onChange={(e) => setNewJob({...newJob, budget_type: e.target.value})}
                          className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          <option value="fixed">Fixed Price</option>
                          <option value="negotiable">Negotiable</option>
                        </select>
                      </div>
                    </div>

                    <div>
                      <Label htmlFor="job-deadline">Deadline (Optional)</Label>
                      <Input
                        id="job-deadline"
                        type="date"
                        value={newJob.deadline}
                        onChange={(e) => setNewJob({...newJob, deadline: e.target.value})}
                      />
                    </div>

                    <div className="flex items-center space-x-2">
                      <input
                        type="checkbox"
                        id="urgent"
                        checked={newJob.urgent}
                        onChange={(e) => setNewJob({...newJob, urgent: e.target.checked})}
                      />
                      <Label htmlFor="urgent">This is an urgent job</Label>
                    </div>

                    <Button type="submit" className="w-full" disabled={loading || !currentUser.phone_verified}>
                      {loading ? 'Creating Job...' : 'Post Job'}
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>
          </div>
        )}
      </main>

      <SMSVerificationModal />
      
      {/* Notification Component for Main View */}
      {notification.show && (
        <div className={`fixed top-4 right-4 z-50 max-w-md p-4 rounded-lg shadow-lg transition-all duration-300 ${
          notification.type === 'success' ? 'bg-green-500 text-white' :
          notification.type === 'error' ? 'bg-red-500 text-white' :
          'bg-blue-500 text-white'
        }`}>
          <div className="flex items-center space-x-2">
            {notification.type === 'success' && <CheckCircle className="h-5 w-5" />}
            {notification.type === 'error' && <AlertCircle className="h-5 w-5" />}
            <span className="text-sm font-medium">{notification.message}</span>
            <button 
              onClick={() => setNotification({ show: false, message: '', type: 'info' })}
              className="ml-2 text-white hover:text-gray-200"
            >
              ×
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;