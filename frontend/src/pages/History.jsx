import React, { useState, useEffect } from 'react';
import { contentService } from '../services/api';
import { FileText, Trash2, Clock, Search, RefreshCw } from 'lucide-react';

const History = () => {
  const [history, setHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  const fetchHistory = async () => {
    try {
      const data = await contentService.getHistory();
      setHistory(data);
    } catch (err) {
      setError('Failed to load history.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this item?')) return;
    
    try {
      await contentService.deleteHistory(id);
      setHistory(history.filter(item => item.id !== id));
    } catch (err) {
      setError('Failed to delete item.');
    }
  };

  const formatDate = (dateString) => {
    const options = { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' };
    return new Date(dateString).toLocaleDateString(undefined, options);
  };

  const filteredHistory = history.filter(item => 
    item.prompt.toLowerCase().includes(searchTerm.toLowerCase()) ||
    item.content_type.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Generation History</h1>
          <p className="text-gray-400">View and manage your previously generated content.</p>
        </div>
        
        <div className="relative w-full sm:w-64">
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <Search className="h-4 w-4 text-gray-500" />
          </div>
          <input
            type="text"
            className="w-full bg-gray-900/50 border border-gray-700 rounded-lg pl-10 pr-4 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-violet-500 focus:border-transparent transition-all"
            placeholder="Search history..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
          {error}
        </div>
      )}

      {isLoading ? (
        <div className="flex justify-center items-center h-64">
          <RefreshCw className="w-8 h-8 animate-spin text-violet-500" />
        </div>
      ) : filteredHistory.length === 0 ? (
        <div className="glass-card rounded-2xl p-12 text-center border border-gray-800">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gray-900 mb-4">
            <FileText className="w-8 h-8 text-gray-600" />
          </div>
          <h3 className="text-lg font-medium text-white mb-2">No history found</h3>
          <p className="text-gray-400 max-w-sm mx-auto">
            {searchTerm ? "No items match your search." : "You haven't generated any content yet. Go to the Dashboard to get started."}
          </p>
        </div>
      ) : (
        <div className="grid gap-4">
          {filteredHistory.map((item) => (
            <div key={item.id} className="glass-card rounded-xl p-5 border border-gray-800 hover:border-gray-700 transition-colors group">
              <div className="flex justify-between items-start mb-4">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="px-3 py-1 rounded-full bg-violet-500/20 text-violet-300 text-xs font-medium border border-violet-500/30 capitalize">
                    {item.content_type.replace('_', ' ')}
                  </span>
                  <span className="px-3 py-1 rounded-full bg-gray-800 text-gray-300 text-xs font-medium border border-gray-700 capitalize">
                    Tone: {item.tone}
                  </span>
                  <div className="flex items-center text-xs text-gray-500 gap-1">
                    <Clock className="w-3 h-3" />
                    {formatDate(item.created_at)}
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(item.id)}
                  className="p-1.5 rounded-md text-gray-500 hover:text-red-400 hover:bg-red-400/10 transition-colors opacity-0 group-hover:opacity-100 focus:opacity-100"
                  title="Delete"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              
              <div className="mb-4">
                <h4 className="text-sm font-medium text-gray-400 mb-1">Prompt:</h4>
                <p className="text-white text-sm line-clamp-2">{item.prompt}</p>
              </div>
              
              <div className="bg-gray-900/50 rounded-lg p-4 border border-gray-800/50">
                <p className="text-gray-300 text-sm whitespace-pre-wrap line-clamp-4">
                  {item.generated_text}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default History;
