import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import './App.css';

// Import UI components
import { Button } from './components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Progress } from './components/ui/progress';
import { Badge } from './components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Avatar, AvatarFallback, AvatarImage } from './components/ui/avatar';
import { AlertCircle, Brain, Users, Award, BookOpen, TrendingUp, LogOut, User, Building, Upload, X, GraduationCap, MapPin, Heart } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth context
const AuthContext = React.createContext();

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    checkAuthStatus();
    handleAuthCallback();
  }, []);

  const checkAuthStatus = async () => {
    try {
      const response = await axios.get(`${API}/auth/me`, { withCredentials: true });
      setUser(response.data);
    } catch (error) {
      setUser(null);
    }
    setLoading(false);
  };

  const handleAuthCallback = async () => {
    const urlFragment = window.location.hash;
    const sessionIdMatch = urlFragment.match(/session_id=([^&]+)/);
    
    if (sessionIdMatch) {
      const sessionId = sessionIdMatch[1];
      try {
        const response = await axios.get(`${API}/auth/session-data`, {
          headers: { 'X-Session-ID': sessionId }
        });
        
        setUser(response.data.user);
        
        // Set cookie manually if needed
        document.cookie = `session_token=${response.data.session_token}; path=/; secure; samesite=none; max-age=${7 * 24 * 60 * 60}`;
        
        // Clean URL
        window.history.replaceState({}, document.title, window.location.pathname);
        
      } catch (error) {
        console.error('Auth callback error:', error);
      }
    }
  };

  const login = () => {
    const redirectUrl = `${window.location.origin}/dashboard`;
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  const logout = async () => {
    try {
      await axios.post(`${API}/auth/logout`, {}, { withCredentials: true });
      setUser(null);
    } catch (error) {
      console.error('Logout error:', error);
    }
  };

  const updateRole = async (role) => {
    try {
      await axios.put(`${API}/profile/role`, { role }, { withCredentials: true });
      setUser({ ...user, role });
    } catch (error) {
      console.error('Role update error:', error);
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, updateRole }}>
      {children}
    </AuthContext.Provider>
  );
};

const useAuth = () => {
  const context = React.useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

// Landing Page Component
const LandingPage = () => {
  const { login } = useAuth();

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-cyan-50">
      {/* Navigation */}
      <nav className="flex justify-between items-center p-6 lg:px-12">
        <div className="flex items-center space-x-2">
          <Brain className="w-8 h-8 text-indigo-600" />
          <span className="text-2xl font-bold text-gray-900">CareerMatch</span>
        </div>
        <Button onClick={login} className="bg-indigo-600 hover:bg-indigo-700 text-white">
          Get Started
        </Button>
      </nav>

      {/* Hero Section */}
      <div className="max-w-7xl mx-auto px-6 lg:px-12 py-20">
        <div className="text-center">
          <h1 className="text-5xl lg:text-7xl font-bold text-gray-900 mb-6 leading-tight">
            Discover Your
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 to-cyan-600 block">
              Perfect Career
            </span>
          </h1>
          <p className="text-xl text-gray-600 mb-8 max-w-3xl mx-auto leading-relaxed">
            Take our AI-powered career assessment to uncover personalized career recommendations, 
            identify skill gaps, and connect with opportunities that match your unique profile.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Button 
              onClick={login} 
              size="lg"
              className="bg-indigo-600 hover:bg-indigo-700 text-white px-8 py-4 text-lg rounded-xl"
            >
              Start Career Quiz
            </Button>
            <Button 
              variant="outline" 
              size="lg"
              className="border-indigo-200 text-indigo-600 hover:bg-indigo-50 px-8 py-4 text-lg rounded-xl"
            >
              Learn More
            </Button>
          </div>
        </div>

        {/* Features Grid */}
        <div className="grid md:grid-cols-3 gap-8 mt-20">
          <Card className="border-0 shadow-lg bg-white/50 backdrop-blur">
            <CardHeader className="text-center pb-4">
              <div className="w-16 h-16 bg-indigo-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <Brain className="w-8 h-8 text-indigo-600" />
              </div>
              <CardTitle className="text-xl">AI-Powered Assessment</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-gray-600 text-center">
                Our intelligent quiz analyzes your interests, skills, and personality to provide 
                personalized career recommendations.
              </p>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-lg bg-white/50 backdrop-blur">
            <CardHeader className="text-center pb-4">
              <div className="w-16 h-16 bg-cyan-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <TrendingUp className="w-8 h-8 text-cyan-600" />
              </div>
              <CardTitle className="text-xl">Skill Gap Analysis</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-gray-600 text-center">
                Identify missing skills for your dream career and get personalized course 
                recommendations to bridge the gap.
              </p>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-lg bg-white/50 backdrop-blur">
            <CardHeader className="text-center pb-4">
              <div className="w-16 h-16 bg-emerald-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <Users className="w-8 h-8 text-emerald-600" />
              </div>
              <CardTitle className="text-xl">Employer Matching</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-gray-600 text-center">
                Connect with employers looking for candidates with your specific skills 
                and career interests.
              </p>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

// Profile Setup Component  
const ProfileSetup = ({ onComplete, existingProfile = null }) => {
  const [formData, setFormData] = useState({
    college_name: existingProfile?.user?.college_name || '',
    degree: existingProfile?.user?.degree || '',
    graduation_year: existingProfile?.user?.graduation_year || new Date().getFullYear(),
    location: existingProfile?.user?.location || '',
    phone: existingProfile?.user?.phone || '',
    favorite_subjects: existingProfile?.user?.favorite_subjects || [],
    bio: existingProfile?.user?.bio || '',
    linkedin_url: existingProfile?.user?.linkedin_url || '',
    github_url: existingProfile?.user?.github_url || '',
    portfolio_url: existingProfile?.user?.portfolio_url || '',
    current_status: existingProfile?.user?.current_status || 'student',
    experience_years: existingProfile?.user?.experience_years || 0
  });
  const [currentStep, setCurrentStep] = useState(1);
  const [subjectInput, setSubjectInput] = useState('');
  const [uploadedFiles, setUploadedFiles] = useState({
    resume: null,
    portfolio: [],
    project: []
  });
  const [uploading, setUploading] = useState(false);

  const handleInputChange = (field, value) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const addSubject = () => {
    if (subjectInput.trim() && !formData.favorite_subjects.includes(subjectInput.trim())) {
      setFormData(prev => ({
        ...prev,
        favorite_subjects: [...prev.favorite_subjects, subjectInput.trim()]
      }));
      setSubjectInput('');
    }
  };

  const removeSubject = (subject) => {
    setFormData(prev => ({
      ...prev,
      favorite_subjects: prev.favorite_subjects.filter(s => s !== subject)
    }));
  };

  const handleFileUpload = async (file, fileType) => {
    if (!file) return;

    setUploading(true);
    const formDataUpload = new FormData();
    formDataUpload.append('file', file);
    formDataUpload.append('file_type', fileType);

    try {
      const response = await axios.post(`${API}/profile/upload-file`, formDataUpload, {
        headers: { 'Content-Type': 'multipart/form-data' },
        withCredentials: true
      });

      setUploadedFiles(prev => ({
        ...prev,
        [fileType]: fileType === 'resume' ? response.data.file_url : [...(prev[fileType] || []), response.data.file_url]
      }));

      alert('File uploaded successfully!');
    } catch (error) {
      console.error('File upload error:', error);
      alert('File upload failed. Please try again.');
    }
    setUploading(false);
  };

  const submitProfile = async () => {
    try {
      await axios.post(`${API}/profile/setup`, formData, { withCredentials: true });
      onComplete();
    } catch (error) {
      console.error('Profile setup error:', error);
      alert('Profile setup failed. Please try again.');
    }
  };

  const getNextButtonDisabled = () => {
    switch (currentStep) {
      case 1:
        // Step 1: Only require college name and degree
        return !formData.college_name || !formData.degree;
      case 2:
        // Step 2: Require location
        return !formData.location;
      case 3:
        // Step 3: No validation required for file uploads
        return false;
      default:
        return false;
    }
  };

  const nextStep = () => {
    console.log('Next step clicked, current step:', currentStep);
    console.log('Form data:', formData);
    
    if (currentStep < 3) {
      setCurrentStep(currentStep + 1);
      console.log('Moving to step:', currentStep + 1);
    } else {
      console.log('Submitting profile...');
      submitProfile();
    }
  };

  const prevStep = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 to-cyan-50 p-6">
      <div className="max-w-2xl mx-auto">
        <Card className="shadow-xl border-0">
          <CardHeader>
            <div className="text-center mb-6">
              <h2 className="text-3xl font-bold text-gray-900 mb-2">
                {existingProfile?.user?.college_name ? 'Edit Your Profile' : 'Complete Your Profile'}
              </h2>
              <p className="text-gray-600">
                {existingProfile?.user?.college_name ? 'Update your information to keep employers informed' : 'Help employers learn more about you'}
              </p>
              <div className="flex justify-center mt-6">
                {[1, 2, 3].map((step) => (
                  <div key={step} className="flex items-center">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
                      step <= currentStep ? 'bg-indigo-600 text-white' : 'bg-gray-200 text-gray-600'
                    }`}>
                      {step}
                    </div>
                    {step < 3 && <div className={`w-12 h-1 ${step < currentStep ? 'bg-indigo-600' : 'bg-gray-200'}`} />}
                  </div>
                ))}
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-6">
            
            {/* Step 1: Basic Information */}
            {currentStep === 1 && (
              <div className="space-y-4">
                <h3 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                  <GraduationCap className="w-5 h-5 mr-2" />
                  Educational Background
                </h3>
                
                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">College/University Name *</label>
                    <input
                      type="text"
                      value={formData.college_name}
                      onChange={(e) => handleInputChange('college_name', e.target.value)}
                      className={`w-full p-3 border rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 ${
                        formData.college_name ? 'border-green-300 bg-green-50' : 'border-gray-300'
                      }`}
                      placeholder="e.g., Stanford University"
                      required
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Degree/Program *</label>
                    <input
                      type="text"
                      value={formData.degree}
                      onChange={(e) => handleInputChange('degree', e.target.value)}
                      className={`w-full p-3 border rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 ${
                        formData.degree ? 'border-green-300 bg-green-50' : 'border-gray-300'
                      }`}
                      placeholder="e.g., Computer Science, MBA"
                      required
                    />
                  </div>
                </div>
                
                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Graduation Year</label>
                    <input
                      type="number"
                      value={formData.graduation_year}
                      onChange={(e) => handleInputChange('graduation_year', parseInt(e.target.value))}
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                      min="2020"
                      max="2030"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Current Status</label>
                    <select
                      value={formData.current_status}
                      onChange={(e) => handleInputChange('current_status', e.target.value)}
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                    >
                      <option value="student">Student</option>
                      <option value="recent_graduate">Recent Graduate</option>
                      <option value="working">Currently Working</option>
                      <option value="looking_for_job">Looking for Job</option>
                      <option value="internship">Seeking Internship</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Favorite Subjects/Areas of Interest</label>
                  <div className="space-y-2">
                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={subjectInput}
                        onChange={(e) => setSubjectInput(e.target.value)}
                        onKeyPress={(e) => e.key === 'Enter' && (e.preventDefault(), addSubject())}
                        className="flex-1 p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                        placeholder="e.g., Machine Learning, Digital Marketing"
                      />
                      <Button onClick={addSubject} type="button" className="px-4">Add</Button>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {formData.favorite_subjects.map((subject, index) => (
                        <Badge key={index} className="bg-indigo-100 text-indigo-700 flex items-center gap-1">
                          {subject}
                          <X className="w-3 h-3 cursor-pointer" onClick={() => removeSubject(subject)} />
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Step 2: Contact & Professional Links */}
            {currentStep === 2 && (
              <div className="space-y-4">
                <h3 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                  <MapPin className="w-5 h-5 mr-2" />
                  Contact & Professional Information
                </h3>
                
                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Location *</label>
                    <input
                      type="text"
                      value={formData.location}
                      onChange={(e) => handleInputChange('location', e.target.value)}
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                      placeholder="e.g., San Francisco, CA"
                      required
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Phone Number</label>
                    <input
                      type="tel"
                      value={formData.phone}
                      onChange={(e) => handleInputChange('phone', e.target.value)}
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                      placeholder="+1 (555) 123-4567"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">LinkedIn Profile</label>
                  <input
                    type="url"
                    value={formData.linkedin_url}
                    onChange={(e) => handleInputChange('linkedin_url', e.target.value)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                    placeholder="https://linkedin.com/in/yourprofile"
                  />
                </div>

                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">GitHub Profile</label>
                    <input
                      type="url"
                      value={formData.github_url}
                      onChange={(e) => handleInputChange('github_url', e.target.value)}
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                      placeholder="https://github.com/yourusername"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Portfolio Website</label>
                    <input
                      type="url"
                      value={formData.portfolio_url}
                      onChange={(e) => handleInputChange('portfolio_url', e.target.value)}
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                      placeholder="https://yourportfolio.com"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Brief Bio</label>
                  <textarea
                    value={formData.bio}
                    onChange={(e) => handleInputChange('bio', e.target.value)}
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                    rows="3"
                    placeholder="Tell employers about yourself, your interests, and career goals..."
                  />
                </div>
              </div>
            )}

            {/* Step 3: File Uploads */}
            {currentStep === 3 && (
              <div className="space-y-6">
                <h3 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                  <Upload className="w-5 h-5 mr-2" />
                  Upload Documents (Optional but Recommended)
                </h3>
                
                {/* Resume Upload */}
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-indigo-400 transition-colors">
                  <div className="space-y-2">
                    <Upload className="w-8 h-8 text-gray-400 mx-auto" />
                    <h4 className="font-medium text-gray-900">Upload Resume/CV</h4>
                    <p className="text-sm text-gray-600">PDF, DOC, or DOCX (max 10MB)</p>
                    <input
                      type="file"
                      accept=".pdf,.doc,.docx"
                      onChange={(e) => handleFileUpload(e.target.files[0], 'resume')}
                      className="hidden"
                      id="resume-upload"
                    />
                    <label htmlFor="resume-upload" className="inline-block">
                      <Button type="button" disabled={uploading} className="cursor-pointer">
                        {uploading ? 'Uploading...' : 'Choose Resume'}
                      </Button>
                    </label>
                    {uploadedFiles.resume && (
                      <p className="text-green-600 text-sm">✅ Resume uploaded successfully!</p>
                    )}
                  </div>
                </div>

                {/* Portfolio Upload */}
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-indigo-400 transition-colors">
                  <div className="space-y-2">
                    <Upload className="w-8 h-8 text-gray-400 mx-auto" />
                    <h4 className="font-medium text-gray-900">Upload Portfolio Files</h4>
                    <p className="text-sm text-gray-600">Images, PDFs, or design files (max 10MB each)</p>
                    <input
                      type="file"
                      accept=".pdf,.jpg,.jpeg,.png,.gif,.psd,.ai"
                      multiple
                      onChange={(e) => Array.from(e.target.files).forEach(file => handleFileUpload(file, 'portfolio'))}
                      className="hidden"
                      id="portfolio-upload"
                    />
                    <label htmlFor="portfolio-upload" className="inline-block">
                      <Button type="button" disabled={uploading} className="cursor-pointer">
                        {uploading ? 'Uploading...' : 'Choose Portfolio Files'}
                      </Button>
                    </label>
                    {uploadedFiles.portfolio.length > 0 && (
                      <p className="text-green-600 text-sm">✅ {uploadedFiles.portfolio.length} portfolio files uploaded!</p>
                    )}
                  </div>
                </div>

                {/* Project Files Upload */}
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-indigo-400 transition-colors">
                  <div className="space-y-2">
                    <Upload className="w-8 h-8 text-gray-400 mx-auto" />
                    <h4 className="font-medium text-gray-900">Upload Project Files</h4>
                    <p className="text-sm text-gray-600">Code samples, project documentation (max 10MB each)</p>
                    <input
                      type="file"
                      accept=".zip,.rar,.pdf,.txt,.md,.js,.py,.html,.css"
                      multiple
                      onChange={(e) => Array.from(e.target.files).forEach(file => handleFileUpload(file, 'project'))}
                      className="hidden"
                      id="project-upload"
                    />
                    <label htmlFor="project-upload" className="inline-block">
                      <Button type="button" disabled={uploading} className="cursor-pointer">
                        {uploading ? 'Uploading...' : 'Choose Project Files'}
                      </Button>
                    </label>
                    {uploadedFiles.project.length > 0 && (
                      <p className="text-green-600 text-sm">✅ {uploadedFiles.project.length} project files uploaded!</p>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Navigation Buttons */}
            <div className="flex justify-between pt-6">
              <Button 
                onClick={prevStep}
                variant="outline"
                disabled={currentStep === 1}
              >
                Previous
              </Button>
              
              <Button 
                onClick={nextStep}
                disabled={getNextButtonDisabled()}
                className={`${getNextButtonDisabled() ? 'bg-gray-400 cursor-not-allowed' : 'bg-indigo-600 hover:bg-indigo-700'}`}
              >
                {currentStep === 3 ? 'Complete Profile' : 'Next'}
              </Button>
              
              {/* Debug info */}
              {getNextButtonDisabled() && currentStep === 1 && (
                <p className="text-xs text-red-500 mt-1">
                  Please fill in: {!formData.college_name && 'College Name'} {!formData.college_name && !formData.degree && ', '} {!formData.degree && 'Degree'}
                </p>
              )}
              {getNextButtonDisabled() && currentStep === 2 && (
                <p className="text-xs text-red-500 mt-1">
                  Please fill in your location
                </p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// Dynamic Quiz Component
const DynamicQuiz = ({ onComplete }) => {
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [progress, setProgress] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(true);
  const [answering, setAnswering] = useState(false);

  useEffect(() => {
    fetchNextQuestion();
  }, []);

  const fetchNextQuestion = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/quiz/next-question`, { withCredentials: true });
      
      if (response.data.has_more) {
        setCurrentQuestion(response.data.question);
        setProgress(response.data.progress);
        setHasMore(true);
      } else {
        setHasMore(false);
        // Quiz completed, generate career suggestions
        await completeQuiz();
      }
    } catch (error) {
      console.error('Error fetching next question:', error);
    }
    setLoading(false);
  };

  const handleAnswer = async (answer) => {
    if (!currentQuestion || answering) return;
    
    setAnswering(true);
    try {
      const response = await axios.post(`${API}/quiz/answer`, {
        question_id: currentQuestion.id,
        answer: answer
      }, { withCredentials: true });
      
      setProgress(response.data.progress);
      
      if (response.data.has_more) {
        setCurrentQuestion(response.data.question);
        setHasMore(true);
      } else {
        setHasMore(false);
        // Quiz completed, generate career suggestions
        await completeQuiz();
      }
    } catch (error) {
      console.error('Error submitting answer:', error);
    }
    setAnswering(false);
  };

  const completeQuiz = async () => {
    try {
      const response = await axios.post(`${API}/quiz/submit`, {}, { withCredentials: true });
      onComplete(response.data.career_suggestions);
    } catch (error) {
      console.error('Error completing quiz:', error);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">
            {hasMore ? "Loading your personalized question..." : "Generating your career recommendations..."}
          </p>
        </div>
      </div>
    );
  }

  if (!hasMore) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-green-200 border-t-green-600 rounded-full animate-spin mx-auto mb-4"></div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Quiz Completed!</h2>
          <p className="text-gray-600">Analyzing your responses and generating personalized career suggestions...</p>
        </div>
      </div>
    );
  }

  if (!currentQuestion) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <p className="text-gray-600">Unable to load question. Please try again.</p>
      </div>
    );
  }

  // Estimate progress (since it's dynamic, we'll use a rough estimate)
  const estimatedTotal = Math.max(10, progress + 5); // Estimate total questions
  const progressPercentage = (progress / estimatedTotal) * 100;

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 to-cyan-50 p-6">
      <div className="max-w-2xl mx-auto">
        <Card className="shadow-xl border-0">
          <CardHeader>
            <div className="text-center mb-6">
              <h2 className="text-2xl font-bold text-gray-900 mb-2">🧠 Dynamic Career Assessment</h2>
              <Progress value={progressPercentage} className="w-full h-3" />
              <p className="text-sm text-gray-600 mt-2">
                Question {progress + 1} • Personalized for you
              </p>
              {currentQuestion.industry_context && (
                <Badge variant="secondary" className="mt-2">
                  {currentQuestion.industry_context.replace('_', ' ').toUpperCase()}
                </Badge>
              )}
            </div>
          </CardHeader>
          <CardContent className="space-y-6">
            <div>
              <Badge variant="outline" className="mb-4 capitalize">
                {currentQuestion.category.replace('_', ' ')}
                {currentQuestion.importance_weight > 1 && <span className="ml-1">⭐</span>}
              </Badge>
              <h3 className="text-xl font-semibold text-gray-900 mb-6 leading-relaxed">
                {currentQuestion.question}
              </h3>
            </div>
            
            <div className="space-y-3">
              {currentQuestion.options.map((option, index) => (
                <Button
                  key={index}
                  variant="outline"
                  className="w-full text-left justify-start p-4 h-auto hover:bg-indigo-50 hover:border-indigo-300 transition-all duration-200 disabled:opacity-50"
                  onClick={() => handleAnswer(option)}
                  disabled={answering}
                >
                  <span className="text-base">{option}</span>
                </Button>
              ))}
            </div>
            
            {answering && (
              <div className="text-center">
                <div className="inline-flex items-center text-indigo-600">
                  <div className="w-4 h-4 border-2 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mr-2"></div>
                  Processing your answer...
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// Career Roadmap Component
const CareerRoadmap = ({ roadmap, careerTitle, onBack, onBookExpert }) => {
  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 to-cyan-50 p-6">
      <div className="max-w-4xl mx-auto">
        <div className="mb-8">
          <Button onClick={onBack} variant="outline" className="mb-4">
            ← Back to Career Suggestions
          </Button>
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            Career Roadmap: {careerTitle}
          </h1>
          <p className="text-xl text-gray-600">Your personalized path to success</p>
        </div>

        <div className="space-y-6">
          {/* Detailed Analysis */}
          <Card className="shadow-xl border-0">
            <CardHeader>
              <CardTitle className="text-2xl text-indigo-700">Detailed Analysis</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-gray-700 leading-relaxed">{roadmap.detailed_analysis}</p>
            </CardContent>
          </Card>

          <div className="grid md:grid-cols-2 gap-6">
            {/* Strengths */}
            <Card className="shadow-xl border-0">
              <CardHeader>
                <CardTitle className="text-xl text-green-700 flex items-center">
                  <Award className="w-5 h-5 mr-2" />
                  Your Strengths
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {(roadmap.strengths || []).map((strength, index) => (
                    <Badge key={index} className="bg-green-100 text-green-700 mr-2 mb-2">
                      {strength}
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Areas for Improvement */}
            <Card className="shadow-xl border-0">
              <CardHeader>
                <CardTitle className="text-xl text-orange-700 flex items-center">
                  <TrendingUp className="w-5 h-5 mr-2" />
                  Areas for Growth
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {(roadmap.areas_for_improvement || []).map((area, index) => (
                    <Badge key={index} variant="outline" className="border-orange-200 text-orange-700 mr-2 mb-2">
                      {area}
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Career Milestones */}
          <Card className="shadow-xl border-0">
            <CardHeader>
              <CardTitle className="text-2xl text-blue-700 flex items-center">
                <TrendingUp className="w-6 h-6 mr-2" />
                Career Milestones
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {(roadmap.career_milestones || []).map((milestone, index) => (
                  <div key={index} className="border-l-4 border-blue-500 pl-4 py-2">
                    <h4 className="font-semibold text-gray-900">{milestone.milestone}</h4>
                    <p className="text-sm text-blue-600 font-medium">{milestone.timeframe}</p>
                    <p className="text-gray-600 text-sm">{milestone.description}</p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <div className="grid md:grid-cols-2 gap-6">
            {/* Industry Insights */}
            <Card className="shadow-xl border-0">
              <CardHeader>
                <CardTitle className="text-xl text-purple-700">Industry Insights</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-gray-700">{roadmap.industry_insights}</p>
              </CardContent>
            </Card>

            {/* Networking Suggestions */}
            <Card className="shadow-xl border-0">
              <CardHeader>
                <CardTitle className="text-xl text-cyan-700 flex items-center">
                  <Users className="w-5 h-5 mr-2" />
                  Networking Strategy
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {(roadmap.networking_suggestions || []).map((suggestion, index) => (
                    <li key={index} className="flex items-start">
                      <span className="w-2 h-2 bg-cyan-500 rounded-full mt-2 mr-3 flex-shrink-0"></span>
                      <span className="text-gray-700">{suggestion}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </div>

          {/* Expert Consultation */}
          <Card className="shadow-xl border-0 bg-gradient-to-r from-indigo-50 to-purple-50">
            <CardHeader>
              <CardTitle className="text-2xl text-indigo-700">🎯 Expert Consultation Available</CardTitle>
              <CardDescription>Get personalized guidance from industry experts</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex flex-col md:flex-row items-center justify-between">
                <div className="mb-4 md:mb-0">
                  <h4 className="font-semibold text-gray-900">One-on-One Career Consultation</h4>
                  <p className="text-gray-600">60-minute session with a {careerTitle} expert</p>
                  <p className="text-lg font-bold text-green-600 mt-2">$99 per session</p>
                </div>
                <Button 
                  onClick={onBookExpert}
                  className="bg-indigo-600 hover:bg-indigo-700 text-white px-8 py-3"
                >
                  Book Expert Session
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Timeline Summary */}
          <Card className="shadow-xl border-0">
            <CardHeader>
              <CardTitle className="text-xl text-gray-700">Recommended Timeline</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-gray-700 text-lg">{roadmap.recommended_timeline}</p>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

// Career Suggestions Component
const CareerSuggestions = ({ suggestions, onGenerateRoadmap }) => {
  const [selectedCareer, setSelectedCareer] = useState(null);
  const [skillGap, setSkillGap] = useState(null);
  const [loadingSkillGap, setLoadingSkillGap] = useState(false);

  const handleSkillGapAnalysis = async (careerTitle) => {
    setLoadingSkillGap(true);
    try {
      const response = await axios.get(`${API}/career/skill-gap/${encodeURIComponent(careerTitle)}`, { 
        withCredentials: true 
      });
      setSkillGap(response.data);
      setSelectedCareer(careerTitle);
    } catch (error) {
      console.error('Error fetching skill gap analysis:', error);
    }
    setLoadingSkillGap(false);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 to-cyan-50 p-6">
      <div className="max-w-6xl mx-auto">
        <div className="text-center mb-12">
          <h2 className="text-4xl font-bold text-gray-900 mb-4">Your Career Matches</h2>
          <p className="text-xl text-gray-600">Based on your assessment, here are your top career recommendations</p>
        </div>

        <div className="grid lg:grid-cols-3 gap-8 mb-12">
          {(suggestions || []).map((suggestion, index) => (
            <Card key={index} className="shadow-xl border-0 hover:shadow-2xl transition-shadow">
              <CardHeader>
                <div className="flex items-center justify-between mb-2">
                  <Badge variant="secondary" className="bg-indigo-100 text-indigo-700">
                    {Math.round(suggestion.match_percentage)}% Match
                  </Badge>
                  <Award className="w-5 h-5 text-yellow-500" />
                </div>
                <CardTitle className="text-xl">{suggestion.career_title}</CardTitle>
                <CardDescription>{suggestion.description}</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div>
                    <h4 className="font-semibold text-gray-900 mb-2">Required Skills:</h4>
                    <div className="flex flex-wrap gap-2">
                      {(suggestion.required_skills || []).map((skill, idx) => (
                        <Badge key={idx} variant="outline" className="text-xs">
                          {skill}
                        </Badge>
                      ))}
                    </div>
                  </div>
                  
                  <div>
                    <h4 className="font-semibold text-gray-900 mb-1">Growth Potential:</h4>
                    <p className="text-sm text-gray-600">{suggestion.growth_potential}</p>
                  </div>
                  
                  <div>
                    <h4 className="font-semibold text-gray-900 mb-1">Average Salary:</h4>
                    <p className="text-sm text-green-600 font-medium">{suggestion.average_salary}</p>
                  </div>
                  
                  <div className="space-y-2">
                    <Button 
                      onClick={() => handleSkillGapAnalysis(suggestion.career_title)}
                      className="w-full bg-indigo-600 hover:bg-indigo-700"
                      disabled={loadingSkillGap}
                    >
                      {loadingSkillGap && selectedCareer === suggestion.career_title 
                        ? "Analyzing..." 
                        : "View Skill Gap Analysis"
                      }
                    </Button>
                    <Button 
                      onClick={() => onGenerateRoadmap && onGenerateRoadmap(suggestion.career_title)}
                      variant="outline"
                      className="w-full border-indigo-200 text-indigo-600 hover:bg-indigo-50"
                    >
                      🚀 Get Career Roadmap (Premium)
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Skill Gap Analysis */}
        {skillGap && (
          <Card className="shadow-xl border-0">
            <CardHeader>
              <CardTitle className="text-2xl">Skill Gap Analysis - {skillGap.career_title}</CardTitle>
              <CardDescription>See what skills you have and what you need to develop</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid md:grid-cols-2 gap-8">
                <div>
                  <h3 className="text-lg font-semibold text-green-700 mb-4 flex items-center">
                    <Award className="w-5 h-5 mr-2" />
                    Your Existing Skills
                  </h3>
                  <div className="space-y-2">
                    {(skillGap.existing_skills || []).map((skill, index) => (
                      <Badge key={index} className="bg-green-100 text-green-700 mr-2 mb-2">
                        {skill}
                      </Badge>
                    ))}
                    {(!skillGap.existing_skills || skillGap.existing_skills.length === 0) && (
                      <p className="text-gray-500">Complete the quiz to identify your skills</p>
                    )}
                  </div>
                </div>
                
                <div>
                  <h3 className="text-lg font-semibold text-orange-700 mb-4 flex items-center">
                    <AlertCircle className="w-5 h-5 mr-2" />
                    Skills to Develop
                  </h3>
                  <div className="space-y-2">
                    {(skillGap.missing_skills || []).map((skill, index) => (
                      <Badge key={index} variant="outline" className="border-orange-200 text-orange-700 mr-2 mb-2">
                        {skill}
                      </Badge>
                    ))}
                  </div>
                </div>
              </div>
              
              {skillGap.recommended_courses && skillGap.recommended_courses.length > 0 && (
                <div className="mt-8">
                  <h3 className="text-lg font-semibold text-blue-700 mb-4 flex items-center">
                    <BookOpen className="w-5 h-5 mr-2" />
                    Recommended Courses
                  </h3>
                  <div className="grid md:grid-cols-2 gap-4">
                    {(skillGap.recommended_courses || []).map((course, index) => (
                      <Card key={index} className="border border-blue-200">
                        <CardContent className="p-4">
                          <h4 className="font-semibold">{course.title}</h4>
                          <p className="text-sm text-gray-600">{course.provider} • {course.duration}</p>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
};

// Dashboard Component
const Dashboard = () => {
  const { user, logout, updateRole } = useAuth();
  const [activeTab, setActiveTab] = useState("overview");
  const [profile, setProfile] = useState(null);
  const [candidates, setCandidates] = useState([]);
  const [careerSuggestions, setCareerSuggestions] = useState([]);
  const [showQuiz, setShowQuiz] = useState(false);
  const [showRoadmap, setShowRoadmap] = useState(false);
  const [roadmapData, setRoadmapData] = useState(null);
  const [selectedCareerForRoadmap, setSelectedCareerForRoadmap] = useState("");
  const [loading, setLoading] = useState(true);
  const [profileStatus, setProfileStatus] = useState({
    profile_completed: false,
    quiz_completed: false,
    next_step: 'complete_profile'
  });
  const [showProfileSetup, setShowProfileSetup] = useState(false);

  useEffect(() => {
    if (user) {
      setLoading(true);
      checkProfileStatus();
      fetchProfile();
      if (user.role === 'employer') {
        fetchCandidates();
      }
      fetchCareerSuggestions();
    }
  }, [user]);

  const checkProfileStatus = async () => {
    try {
      const response = await axios.get(`${API}/profile/check-status`, { withCredentials: true });
      setProfileStatus(response.data);
    } catch (error) {
      console.error('Error checking profile status:', error);
    }
  };

  const fetchProfile = async () => {
    try {
      const response = await axios.get(`${API}/profile`, { withCredentials: true });
      setProfile(response.data);
    } catch (error) {
      console.error('Error fetching profile:', error);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  };

  const fetchCandidates = async () => {
    try {
      const response = await axios.get(`${API}/employer/candidates`, { withCredentials: true });
      setCandidates(response.data || []);
    } catch (error) {
      console.error('Error fetching candidates:', error);
      setCandidates([]);
    }
  };

  const fetchCareerSuggestions = async () => {
    try {
      const response = await axios.get(`${API}/career/suggestions`, { withCredentials: true });
      setCareerSuggestions(response.data || []);
    } catch (error) {
      console.error('Error fetching career suggestions:', error);
      setCareerSuggestions([]);
    }
  };

  const handleQuizComplete = (suggestions) => {
    setCareerSuggestions(suggestions);
    setShowQuiz(false);
    fetchProfile();
    fetchCareerSuggestions(); // Refresh career suggestions
    checkProfileStatus();
  };

  const handleProfileSetupComplete = () => {
    setShowProfileSetup(false);
    checkProfileStatus();
    fetchProfile();
  };

  const generateCareerRoadmap = async (careerTitle) => {
    try {
      const response = await axios.post(
        `${API}/career/roadmap/generate`, 
        { career_title: careerTitle },
        { withCredentials: true }
      );
      setRoadmapData(response.data);
      setSelectedCareerForRoadmap(careerTitle);
      setShowRoadmap(true);
    } catch (error) {
      console.error('Error generating roadmap:', error);
      console.error('Error generating career roadmap. Please try again.');
    }
  };

  const bookExpertConsultation = async () => {
    try {
      const response = await axios.post(
        `${API}/career/roadmap/book-expert`,
        { career_title: selectedCareerForRoadmap },
        { withCredentials: true }
      );
      console.log(`Expert consultation booked! ${response.data.message}. Booking ID: ${response.data.booking_id}`);
    } catch (error) {
      console.error('Error booking consultation:', error);
    }
  };

  const resetQuiz = async () => {
    try {
      await axios.post(`${API}/quiz/reset`, {}, { withCredentials: true });
      setCareerSuggestions([]);
      fetchProfile();
      console.log('Quiz reset successfully! You can now take a fresh assessment.');
    } catch (error) {
      console.error('Error resetting quiz:', error);
    }
  };

  // Show profile setup if explicitly requested OR if user is a student and hasn't completed profile
  if (user?.role === 'student' && (showProfileSetup || (!profileStatus.profile_completed && profileStatus.next_step === 'complete_profile'))) {
    return <ProfileSetup onComplete={handleProfileSetupComplete} existingProfile={profile} />;
  }

  if (showQuiz) {
    return <DynamicQuiz onComplete={handleQuizComplete} />;
  }

  if (showRoadmap && roadmapData) {
    return <CareerRoadmap roadmap={roadmapData} careerTitle={selectedCareerForRoadmap} onBack={() => setShowRoadmap(false)} onBookExpert={bookExpertConsultation} />;
  }

  if (careerSuggestions.length > 0 && !profile?.quiz_completed) {
    return <CareerSuggestions suggestions={careerSuggestions} onGenerateRoadmap={generateCareerRoadmap} />;
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navigation */}
      <nav className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-6">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-4">
              <Brain className="w-8 h-8 text-indigo-600" />
              <span className="text-xl font-bold text-gray-900">CareerMatch</span>
            </div>
            
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <Button
                  variant={user?.role === 'student' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => updateRole('student')}
                  className="flex items-center space-x-1"
                >
                  <User className="w-4 h-4" />
                  <span>Student</span>
                </Button>
                <Button
                  variant={user?.role === 'employer' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => updateRole('employer')}
                  className="flex items-center space-x-1"
                >
                  <Building className="w-4 h-4" />
                  <span>Employer</span>
                </Button>
              </div>
              
              <Avatar>
                <AvatarImage src={user?.picture} />
                <AvatarFallback>{user?.name?.charAt(0)}</AvatarFallback>
              </Avatar>
              
              <Button variant="ghost" size="sm" onClick={logout}>
                <LogOut className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </div>
      </nav>

      <div className="max-w-7xl mx-auto p-6">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">
            Welcome back, {user?.name}!
          </h1>
          <p className="text-gray-600 mt-2">
            {user?.role === 'employer' 
              ? 'Find the perfect candidates for your organization' 
              : 'Continue your career journey'}
          </p>
          
          {user?.role === 'student' && (
            <div className="mt-4 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border border-blue-200">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-blue-900">Profile Credibility</h3>
                  <p className="text-blue-700 text-sm">Stand out to employers with a complete profile</p>
                  {profile?.user?.college_name && (
                    <p className="text-xs text-blue-600 mt-1">
                      🎓 {profile.user.college_name} • 📍 {profile.user.location}
                    </p>
                  )}
                </div>
                <div className="text-right">
                  <div className="text-2xl font-bold text-blue-600">
                    {profileStatus.profile_completed ? '95%' : '65%'}
                  </div>
                  <p className="text-xs text-blue-600">Credibility Score</p>
                  <Button 
                    size="sm" 
                    variant="outline" 
                    className="mt-2 text-xs" 
                    onClick={() => setShowProfileSetup(true)}
                  >
                    {profileStatus.profile_completed ? 'Edit Profile' : 'Complete Profile'}
                  </Button>
                </div>
              </div>
              <div className="mt-3">
                <div className="bg-blue-200 rounded-full h-2">
                  <div 
                    className="bg-blue-600 h-2 rounded-full transition-all duration-500" 
                    style={{width: profileStatus.profile_completed ? '95%' : '65%'}}
                  ></div>
                </div>
                <p className="text-xs text-blue-600 mt-1">
                  {profileStatus.profile_completed 
                    ? '💡 Upload portfolio files to reach 100%' 
                    : '⚠️ Complete your profile to increase credibility'
                  }
                </p>
              </div>
            </div>
          )}
        </div>

        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="career">
              {user?.role === 'employer' ? 'Candidates' : 'Career Path'}
            </TabsTrigger>
            <TabsTrigger value="profile">Profile</TabsTrigger>
            <TabsTrigger value="progress">Progress</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-6">
            <div className="grid md:grid-cols-3 gap-6">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Quiz Status</CardTitle>
                  <Brain className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {profile?.quiz_completed ? 'Completed' : 'Not Started'}
                  </div>
                  <div className="space-y-2 mt-4">
                    <Button 
                      onClick={() => setShowQuiz(true)}
                      className="w-full"
                    >
                      {profile?.quiz_completed ? 'Retake Dynamic Quiz' : 'Take Dynamic Quiz'}
                    </Button>
                    {profile?.quiz_completed && (
                      <Button 
                        onClick={resetQuiz}
                        variant="outline"
                        className="w-full text-sm"
                      >
                        🔄 Reset & Start Fresh
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">
                    {user?.role === 'employer' ? 'Total Candidates' : 'Career Matches'}
                  </CardTitle>
                  <Users className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {user?.role === 'employer' ? candidates.length : careerSuggestions.length}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Your Skills</CardTitle>
                  <Award className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {profile?.skills?.length || 0}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="career" className="space-y-6">
            {user?.role === 'employer' ? (
              <Card>
                <CardHeader>
                  <CardTitle>Available Candidates</CardTitle>
                  <CardDescription>Students who have completed their career assessments</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {(candidates || []).map((candidate, index) => (
                      <div key={index} className="border rounded-lg p-4">
                        <div className="flex items-start justify-between">
                          <div className="flex items-center space-x-4">
                            <Avatar>
                              <AvatarImage src={candidate.user.picture} />
                              <AvatarFallback>{candidate.user.name.charAt(0)}</AvatarFallback>
                            </Avatar>
                            <div>
                              <h3 className="font-semibold">{candidate.user.name}</h3>
                              <p className="text-sm text-gray-600">{candidate.user.email}</p>
                              {candidate.user.college_name && (
                                <p className="text-xs text-gray-500">
                                  🎓 {candidate.user.college_name} • {candidate.user.degree}
                                </p>
                              )}
                              {candidate.user.favorite_subjects && candidate.user.favorite_subjects.length > 0 && (
                                <div className="flex flex-wrap gap-1 mt-1">
                                  <span className="text-xs text-gray-500">❤️ Interests:</span>
                                  {candidate.user.favorite_subjects.slice(0, 2).map((subject, idx) => (
                                    <Badge key={idx} variant="outline" className="text-xs px-1 py-0">
                                      {subject}
                                    </Badge>
                                  ))}
                                  {candidate.user.favorite_subjects.length > 2 && (
                                    <span className="text-xs text-gray-400">+{candidate.user.favorite_subjects.length - 2} more</span>
                                  )}
                                </div>
                              )}
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="flex items-center justify-end mb-2">
                              <div className="bg-green-100 text-green-800 px-2 py-1 rounded-full text-xs font-medium mr-2">
                                ✓ 92% Credibility
                              </div>
                              <div className="bg-blue-100 text-blue-800 px-2 py-1 rounded-full text-xs font-medium">
                                🎯 95% Match
                              </div>
                            </div>
                            <div className="flex flex-wrap gap-1 mb-2">
                              {(candidate.skills || []).map((skill, idx) => (
                                <Badge key={idx} variant="secondary" className="text-xs">
                                  {skill}
                                </Badge>
                              ))}
                              <Badge variant="outline" className="text-xs bg-yellow-50">
                                ⭐ 3 Verified
                              </Badge>
                            </div>
                            <div className="text-sm text-gray-600">
                              Interested in: {(candidate.career_interests || []).join(', ')}
                            </div>
                            <div className="text-xs text-gray-500 mt-1 space-x-2">
                              {candidate.user.location && <span>📍 {candidate.user.location}</span>}
                              {candidate.user.current_status && <span>💼 {candidate.user.current_status.replace('_', ' ')}</span>}
                              {candidate.user.resume_url && <span>📄 Resume</span>}
                              {candidate.user.portfolio_files && candidate.user.portfolio_files.length > 0 && <span>🎨 Portfolio ({candidate.user.portfolio_files.length})</span>}
                              <span>📞 Available</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                    {(!candidates || candidates.length === 0) && !loading && (
                      <p className="text-center text-gray-500 py-8">No candidates available</p>
                    )}
                    {loading && (
                      <div className="text-center py-8">
                        <div className="w-8 h-8 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto mb-2"></div>
                        <p className="text-gray-500">Loading...</p>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            ) : (
              <div>
                {loading ? (
                  <div className="text-center py-8">
                    <div className="w-8 h-8 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto mb-2"></div>
                    <p className="text-gray-500">Loading career recommendations...</p>
                  </div>
                ) : careerSuggestions && careerSuggestions.length > 0 ? (
                  <CareerSuggestions suggestions={careerSuggestions} onGenerateRoadmap={generateCareerRoadmap} />
                ) : (
                  <Card>
                    <CardHeader>
                      <CardTitle>Career Recommendations</CardTitle>
                      <CardDescription>Complete the career quiz to get personalized recommendations</CardDescription>
                    </CardHeader>
                    <CardContent>
                      <Button onClick={() => setShowQuiz(true)}>
                        Start Career Assessment
                      </Button>
                    </CardContent>
                  </Card>
                )}
              </div>
            )}
          </TabsContent>

          <TabsContent value="profile" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span>My Profile</span>
                  <Button 
                    onClick={() => setShowProfileSetup(true)}
                    variant="outline"
                    className="flex items-center gap-2"
                  >
                    <User className="w-4 h-4" />
                    Edit Profile
                  </Button>
                </CardTitle>
                <CardDescription>Your complete profile information</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-6">
                  {/* Profile Overview */}
                  <div className="grid md:grid-cols-2 gap-6">
                    <div>
                      <h4 className="font-semibold text-gray-900 mb-3">Personal Information</h4>
                      <div className="space-y-2 text-sm">
                        <div><strong>Name:</strong> {user?.name}</div>
                        <div><strong>Email:</strong> {user?.email}</div>
                        <div><strong>Location:</strong> {profile?.user?.location || 'Not specified'}</div>
                        <div><strong>Phone:</strong> {profile?.user?.phone || 'Not specified'}</div>
                        <div><strong>Status:</strong> {profile?.user?.current_status?.replace('_', ' ') || 'Student'}</div>
                      </div>
                    </div>
                    
                    <div>
                      <h4 className="font-semibold text-gray-900 mb-3">Education</h4>
                      <div className="space-y-2 text-sm">
                        <div><strong>College:</strong> {profile?.user?.college_name || 'Not specified'}</div>
                        <div><strong>Degree:</strong> {profile?.user?.degree || 'Not specified'}</div>
                        <div><strong>Graduation Year:</strong> {profile?.user?.graduation_year || 'Not specified'}</div>
                      </div>
                    </div>
                  </div>

                  {/* Professional Links */}
                  <div>
                    <h4 className="font-semibold text-gray-900 mb-3">Professional Links</h4>
                    <div className="grid md:grid-cols-3 gap-4">
                      {profile?.user?.linkedin_url && (
                        <a href={profile.user.linkedin_url} target="_blank" rel="noopener noreferrer" 
                           className="flex items-center gap-2 p-3 border rounded-lg hover:bg-gray-50">
                          <div className="w-8 h-8 bg-blue-100 rounded flex items-center justify-center">
                            🔗
                          </div>
                          <span className="text-sm">LinkedIn Profile</span>
                        </a>
                      )}
                      {profile?.user?.github_url && (
                        <a href={profile.user.github_url} target="_blank" rel="noopener noreferrer"
                           className="flex items-center gap-2 p-3 border rounded-lg hover:bg-gray-50">
                          <div className="w-8 h-8 bg-gray-100 rounded flex items-center justify-center">
                            💻
                          </div>
                          <span className="text-sm">GitHub Profile</span>
                        </a>
                      )}
                      {profile?.user?.portfolio_url && (
                        <a href={profile.user.portfolio_url} target="_blank" rel="noopener noreferrer"
                           className="flex items-center gap-2 p-3 border rounded-lg hover:bg-gray-50">
                          <div className="w-8 h-8 bg-purple-100 rounded flex items-center justify-center">
                            🎨
                          </div>
                          <span className="text-sm">Portfolio Website</span>
                        </a>
                      )}
                    </div>
                    {!profile?.user?.linkedin_url && !profile?.user?.github_url && !profile?.user?.portfolio_url && (
                      <p className="text-gray-500 text-sm">No professional links added yet. Click Edit Profile to add them.</p>
                    )}
                  </div>

                  {/* Favorite Subjects */}
                  {profile?.user?.favorite_subjects && profile.user.favorite_subjects.length > 0 && (
                    <div>
                      <h4 className="font-semibold text-gray-900 mb-3">Favorite Subjects & Interests</h4>
                      <div className="flex flex-wrap gap-2">
                        {profile.user.favorite_subjects.map((subject, index) => (
                          <Badge key={index} variant="secondary" className="bg-indigo-100 text-indigo-700">
                            <Heart className="w-3 h-3 mr-1" />
                            {subject}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Bio */}
                  {profile?.user?.bio && (
                    <div>
                      <h4 className="font-semibold text-gray-900 mb-3">About Me</h4>
                      <p className="text-gray-700 bg-gray-50 p-4 rounded-lg">{profile.user.bio}</p>
                    </div>
                  )}

                  {/* Files */}
                  <div>
                    <h4 className="font-semibold text-gray-900 mb-3">Uploaded Files</h4>
                    <div className="grid md:grid-cols-3 gap-4">
                      {/* Resume */}
                      <div className="border rounded-lg p-4">
                        <h5 className="font-medium text-gray-900 mb-2">Resume/CV</h5>
                        {profile?.user?.resume_url ? (
                          <a href={profile.user.resume_url} target="_blank" rel="noopener noreferrer"
                             className="text-sm text-blue-600 hover:underline flex items-center gap-1">
                            📄 View Resume
                          </a>
                        ) : (
                          <p className="text-sm text-gray-500">No resume uploaded</p>
                        )}
                      </div>
                      
                      {/* Portfolio Files */}
                      <div className="border rounded-lg p-4">
                        <h5 className="font-medium text-gray-900 mb-2">Portfolio Files</h5>
                        {profile?.user?.portfolio_files && profile.user.portfolio_files.length > 0 ? (
                          <p className="text-sm text-green-600">{profile.user.portfolio_files.length} files uploaded</p>
                        ) : (
                          <p className="text-sm text-gray-500">No portfolio files</p>
                        )}
                      </div>
                      
                      {/* Project Files */}
                      <div className="border rounded-lg p-4">
                        <h5 className="font-medium text-gray-900 mb-2">Project Files</h5>
                        {profile?.user?.project_files && profile.user.project_files.length > 0 ? (
                          <p className="text-sm text-green-600">{profile.user.project_files.length} files uploaded</p>
                        ) : (
                          <p className="text-sm text-gray-500">No project files</p>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Credibility Score */}
                  <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg p-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <h4 className="font-semibold text-blue-900">Profile Credibility Score</h4>
                        <p className="text-blue-700 text-sm">Based on profile completeness and verifications</p>
                      </div>
                      <div className="text-right">
                        <div className="text-3xl font-bold text-blue-600">
                          {profileStatus.profile_completed ? '95%' : '65%'}
                        </div>
                        <p className="text-xs text-blue-600">Credibility Score</p>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="progress" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Your Progress</CardTitle>
                <CardDescription>Track your career development journey</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span>Career Assessment</span>
                    <Badge variant={profile?.quiz_completed ? "default" : "secondary"}>
                      {profile?.quiz_completed ? "Completed" : "Pending"}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Career Matches Found</span>
                    <Badge variant={careerSuggestions.length > 0 ? "default" : "secondary"}>
                      {careerSuggestions.length} matches
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Skills Identified</span>
                    <Badge variant={profile?.skills?.length > 0 ? "default" : "secondary"}>
                      {profile?.skills?.length || 0} skills
                    </Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

// Main App Component
const App = () => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route 
            path="/" 
            element={user ? <Navigate to="/dashboard" /> : <LandingPage />} 
          />
          <Route 
            path="/dashboard" 
            element={user ? <Dashboard /> : <Navigate to="/" />} 
          />
        </Routes>
      </BrowserRouter>
    </div>
  );
};

// Wrap App with AuthProvider
const AppWithAuth = () => (
  <AuthProvider>
    <App />
  </AuthProvider>
);

export default AppWithAuth;