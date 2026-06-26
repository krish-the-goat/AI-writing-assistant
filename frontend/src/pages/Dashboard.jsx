import React, { useState, useEffect } from 'react';
import { contentService, authService } from '../services/api';
import { Sparkles, Copy, CheckCircle2, RefreshCw, AlignLeft } from 'lucide-react';

const contentTypes = [
  { id: 'blog_post', name: 'Blog Post', icon: '📝' },
  { id: 'social_media', name: 'Social Media', icon: '📱' },
  { id: 'email', name: 'Email', icon: '✉️' },
  { id: 'product_description', name: 'Product Description', icon: '🛍️' },
  { id: 'ad_copy', name: 'Ad Copy', icon: '🎯' },
];

const tones = [
  'Professional', 'Casual', 'Enthusiastic', 'Informative', 'Persuasive', 'Humorous'
];

const Dashboard = () => {
  const [prompt, setPrompt] = useState('');
  const [contentType, setContentType] = useState('blog_post');
  const [tone, setTone] = useState('Professional');
  const [wordCount, setWordCount] = useState(300);
  
  const [generatedContent, setGeneratedContent] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);
  const [user, setUser] = useState(null);

  useEffect(() => {
    const fetchUser = async () => {
      try {
        const userData = await authService.getCurrentUser();
        setUser(userData);
      } catch (err) {
        console.error("Failed to fetch user data", err);
      }
    };
    fetchUser();
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    
    setIsLoading(true);
    setError('');
    
    try {
      setGeneratedContent('');
      await contentService.generate(
        prompt, 
        contentType, 
        tone, 
        parseInt(wordCount),
        (text) => setGeneratedContent(text)
      );
      setCopied(false);
      setUser(prev => prev ? { ...prev, words_remaining: Math.max(0, prev.words_remaining - parseInt(wordCount)) } : prev);
    } catch (err) {
      setError(err.message || err.response?.data?.detail || 'Failed to generate content. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(generatedContent);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex flex-col lg:flex-row gap-8 max-w-7xl mx-auto">
      {/* Configuration Panel */}
      <div className="w-full lg:w-1/3 space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-white mb-2">Create Content</h2>
          <div className="flex justify-between items-center">
            <p className="text-gray-400 text-sm">Fill in the details below to generate AI content.</p>
            {user && (
              <span className={`text-xs px-2.5 py-1 rounded-full border ${user.words_remaining < parseInt(wordCount) ? 'bg-red-500/20 border-red-500 text-red-400' : 'bg-violet-500/20 border-violet-500 text-violet-300'}`}>
                {user.words_remaining.toLocaleString()} words remaining
              </span>
            )}
          </div>
        </div>

        <form onSubmit={handleGenerate} className="glass-card rounded-2xl p-6 space-y-6">
          {error && (
            <div className="p-4 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
              {error}
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Content Type</label>
            <div className="grid grid-cols-2 gap-3">
              {contentTypes.map((type) => (
                <button
                  key={type.id}
                  type="button"
                  onClick={() => setContentType(type.id)}
                  className={`flex flex-col items-center p-3 rounded-xl border transition-all ${
                    contentType === type.id 
                      ? 'bg-violet-500/20 border-violet-500 text-white' 
                      : 'bg-gray-900/50 border-gray-700 text-gray-400 hover:bg-gray-800'
                  }`}
                >
                  <span className="text-2xl mb-1">{type.icon}</span>
                  <span className="text-xs font-medium text-center">{type.name}</span>
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Topic or Prompt</label>
            <textarea
              required
              rows={4}
              className="w-full bg-gray-900/50 border border-gray-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-violet-500 focus:border-transparent transition-all resize-none"
              placeholder="What do you want to write about?"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Tone of Voice</label>
              <select
                className="w-full bg-gray-900/50 border border-gray-700 rounded-xl px-4 py-3 text-white focus:outline-none focus:ring-2 focus:ring-violet-500 appearance-none"
                value={tone}
                onChange={(e) => setTone(e.target.value)}
              >
                {tones.map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Word Count</label>
              <input
                type="number"
                min="50"
                max="2000"
                step="50"
                className="w-full bg-gray-900/50 border border-gray-700 rounded-xl px-4 py-3 text-white focus:outline-none focus:ring-2 focus:ring-violet-500"
                value={wordCount}
                onChange={(e) => setWordCount(e.target.value)}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading || !prompt.trim()}
            className="w-full bg-gradient-primary hover:bg-gradient-primary-hover text-white rounded-xl px-4 py-4 font-medium flex items-center justify-center gap-2 transition-all disabled:opacity-70 disabled:cursor-not-allowed shadow-lg shadow-violet-500/25"
          >
            {isLoading ? (
              <RefreshCw className="w-5 h-5 animate-spin" />
            ) : (
              <>
                <Sparkles className="w-5 h-5" />
                Generate Content
              </>
            )}
          </button>
        </form>
      </div>

      {/* Results Panel */}
      <div className="w-full lg:w-2/3 h-full min-h-[600px] flex flex-col">
        <div className="glass-card rounded-2xl border border-gray-800 flex-1 flex flex-col overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-800 flex items-center justify-between bg-gray-900/30">
            <div className="flex items-center gap-2 text-gray-300">
              <AlignLeft className="w-5 h-5" />
              <h3 className="font-medium">Generated Output</h3>
            </div>
            {generatedContent && (
              <button
                onClick={handleCopy}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gray-800 hover:bg-gray-700 text-sm font-medium text-white transition-colors"
              >
                {copied ? <CheckCircle2 className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4" />}
                {copied ? 'Copied!' : 'Copy text'}
              </button>
            )}
          </div>
          
          <div className="flex-1 p-6 overflow-y-auto bg-gray-900/10">
            {isLoading && !generatedContent ? (
              <div className="h-full flex flex-col items-center justify-center text-gray-500 space-y-4">
                <RefreshCw className="w-10 h-10 animate-spin text-violet-500" />
                <p>Crafting your perfect content...</p>
              </div>
            ) : generatedContent ? (
              <div className="prose prose-invert max-w-none">
                <p className="text-gray-300 leading-relaxed whitespace-pre-wrap">{generatedContent}</p>
                {isLoading && (
                  <span className="inline-block w-2 h-5 bg-violet-500 animate-pulse ml-1 align-text-bottom rounded-sm" />
                )}
              </div>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-gray-500 space-y-4">
                <div className="w-16 h-16 rounded-2xl bg-gray-800 flex items-center justify-center">
                  <Sparkles className="w-8 h-8 text-gray-600" />
                </div>
                <p>Your generated content will appear here.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
