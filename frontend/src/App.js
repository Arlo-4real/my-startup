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
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { MapPin, Clock, DollarSign, User, Briefcase, Search, Filter, Star, MessageCircle } from 'lucide-react';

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
      setCurrentUser(JSON.parse(userData));
    }
  }, []);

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
          alert('Please select your role (Post Jobs or Find Work)');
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
        setCurrentUser(data.user);
        setCurrentView('jobs');
        // Reset form state
        setUserType('');
      } else {
        alert(data.detail || 'Authentication failed');
      }
    } catch (error) {
      console.error('Auth error:', error);
      alert('Authentication failed. Please try again.');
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

  if (!currentUser) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
        <div className="container mx-auto px-4 py-8">
          <div className="text-center mb-8">
            <h1 className="text-4xl font-bold text-gray-900 mb-2">Jumush-ker</h1>
            <p className="text-lg text-gray-600">Kyrgyzstan's Ultimate Job & Gig Platform</p>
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
                        <Input id="phone" name="phone" type="tel" required />
                      </div>
                      <div className="mb-4">
                        <Label htmlFor="user_type">I want to</Label>
                        <Select value={userType} onValueChange={setUserType} required>
                          <SelectTrigger>
                            <SelectValue placeholder="Choose your role" />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="poster">Post Jobs (Заказчик)</SelectItem>
                            <SelectItem value="doer">Find Work (Исполнитель)</SelectItem>
                          </SelectContent>
                        </Select>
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
                  <AvatarFallback>{currentUser.name[0]}</AvatarFallback>
                </Avatar>
                <span className="text-sm font-medium">{currentUser.name}</span>
                <Badge variant={currentUser.user_type === 'poster' ? 'default' : 'secondary'}>
                  {currentUser.user_type === 'poster' ? 'Poster' : 'Doer'}
                </Badge>
              </div>
              <Button variant="outline" size="sm" onClick={logout}>
                Logout
              </Button>
            </div>
          </div>
        </div>
      </header>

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
                                <Select 
                                  value={newBid.delivery_time}
                                  onValueChange={(value) => setNewBid({...newBid, delivery_time: value})}
                                >
                                  <SelectTrigger>
                                    <SelectValue placeholder="Select delivery time" />
                                  </SelectTrigger>
                                  <SelectContent>
                                    <SelectItem value="same-day">Same Day</SelectItem>
                                    <SelectItem value="1-day">1 Day</SelectItem>
                                    <SelectItem value="2-3-days">2-3 Days</SelectItem>
                                    <SelectItem value="1-week">1 Week</SelectItem>
                                    <SelectItem value="2-weeks">2 Weeks</SelectItem>
                                  </SelectContent>
                                </Select>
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
                      <Select 
                        value={newJob.category}
                        onValueChange={(value) => setNewJob({...newJob, category: value})}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select a category" />
                        </SelectTrigger>
                        <SelectContent>
                          {categories.map((category) => (
                            <SelectItem key={category.id} value={category.id}>
                              {category.icon} {category.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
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
                        <Select 
                          value={newJob.budget_type}
                          onValueChange={(value) => setNewJob({...newJob, budget_type: value})}
                        >
                          <SelectTrigger>
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="fixed">Fixed Price</SelectItem>
                            <SelectItem value="negotiable">Negotiable</SelectItem>
                          </SelectContent>
                        </Select>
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

                    <Button type="submit" className="w-full" disabled={loading}>
                      {loading ? 'Creating Job...' : 'Post Job'}
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;