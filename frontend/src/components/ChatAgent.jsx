import React, { useState, useRef, useEffect, useCallback } from 'react';
import { MessageSquare, X, Send, Loader2, Bot, AlertTriangle } from 'lucide-react';
import { agentAPI } from '../services/api';

const MAX_HISTORY_MESSAGES = 20;

const ChatAgent = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hi! I am your AI assistant. You can ask me questions about your ecommerce data, like "How many customers do we have?" or "What is our total revenue?"' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [agentStatus, setAgentStatus] = useState(null);
  const [statusChecked, setStatusChecked] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isOpen]);

  useEffect(() => {
    if (!isOpen || statusChecked) return;
    let active = true;
    agentAPI.getStatus()
      .then((status) => {
        if (active) {
          setAgentStatus(status);
          setStatusChecked(true);
        }
      })
      .catch(() => {
        if (active) setStatusChecked(true);
      });
    return () => {
      active = false;
    };
  }, [isOpen, statusChecked]);

  const handleSubmit = useCallback(async (e) => {
    e.preventDefault();
    const userMessage = input.trim();
    if (!userMessage || isLoading) return;

    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);

    try {
      const history = messages
        .filter((msg) => !msg.isError)
        .slice(1)
        .slice(-MAX_HISTORY_MESSAGES)
        .map((msg) => ({ role: msg.role, content: msg.content }));

      const response = await agentAPI.chat({
        message: userMessage,
        history,
      });

      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: response.response },
      ]);
      if (response.mode) {
        setAgentStatus((prev) => ({
          ...(prev || {}),
          available: true,
          mode: response.mode,
          reason: response.warning || prev?.reason || null,
        }));
      }
    } catch (error) {
      console.error('Chat error:', error);
      const status = error.response?.status;
      const detail = error.response?.data?.detail;
      let errorMsg = detail || 'Sorry, I encountered an error. Please try again.';
      if (error.code === 'ECONNABORTED') {
        errorMsg = 'The AI request timed out. Please try a shorter question.';
      } else if (status === 429) {
        errorMsg = "I'm receiving too many requests right now. Please wait a moment and try again.";
      } else if (status === 504) {
        errorMsg = 'The AI assistant took too long to respond. Please try again.';
      } else if (!error.response) {
        errorMsg = 'Could not reach the backend API server. Please verify the API service is running.';
      }
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: errorMsg, isError: true },
      ]);
    } finally {
      setIsLoading(false);
    }
  }, [input, isLoading, messages]);

  const showModeBanner = agentStatus && (agentStatus.mode === 'gemini_rest' || agentStatus.mode === 'unavailable');

  return (
    <>
      {/* Floating Action Button */}
      <button
        onClick={() => setIsOpen(true)}
        aria-label="Open AI Data Assistant"
        className={`fixed bottom-6 right-6 p-4 bg-blue-600 text-white rounded-full shadow-lg hover:bg-blue-700 hover:scale-105 transition-all z-50 ${isOpen ? 'hidden' : 'flex'}`}
      >
        <MessageSquare className="w-6 h-6" />
      </button>

      {/* Chat Window */}
      {isOpen && (
        <div className="fixed bottom-6 right-6 w-96 max-w-[calc(100vw-3rem)] bg-white rounded-2xl shadow-2xl border border-gray-100 flex flex-col z-50 overflow-hidden animate-in fade-in slide-in-from-bottom-5 duration-300 h-[500px] max-h-[calc(100vh-6rem)]">
          {/* Header */}
          <div className="bg-blue-600 text-white p-4 flex justify-between items-center">
            <div className="flex items-center space-x-2">
              <Bot className="w-5 h-5" />
              <h3 className="font-semibold">AI Data Assistant</h3>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              aria-label="Close AI Data Assistant"
              className="text-white/80 hover:text-white p-1 rounded-md hover:bg-white/10 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {showModeBanner && (
            <div
              className={`px-3 py-2 text-xs flex items-start gap-2 border-b ${
                agentStatus.mode === 'unavailable'
                  ? 'bg-red-50 text-red-700 border-red-100'
                  : 'bg-amber-50 text-amber-800 border-amber-100'
              }`}
            >
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>
                {agentStatus.mode === 'gemini_rest'
                  ? `Running via Gemini HTTPS REST API (Windows policy blocked ${agentStatus.blocked_component || 'cygrpc'}).`
                  : agentStatus.reason || 'AI agent is currently unavailable.'}
              </span>
            </div>
          )}

          {/* Messages Area */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gray-50/50">
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-2 ${
                    msg.role === 'user'
                      ? 'bg-blue-600 text-white rounded-br-none'
                      : msg.isError
                        ? 'bg-red-50 text-red-600 border border-red-100 rounded-bl-none'
                        : 'bg-white border border-gray-100 text-gray-800 shadow-sm rounded-bl-none'
                  }`}
                >
                  <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-white border border-gray-100 text-gray-800 shadow-sm rounded-2xl rounded-bl-none px-4 py-3 flex items-center space-x-2">
                  <Loader2 className="w-4 h-4 animate-spin text-blue-600" />
                  <span className="text-xs text-gray-500 font-medium">Querying AI &amp; database...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <form onSubmit={handleSubmit} className="p-4 bg-white border-t border-gray-100">
            <div className="flex items-center space-x-2 relative">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask a question..."
                disabled={isLoading}
                className="flex-1 bg-gray-100 border-transparent focus:bg-white focus:border-blue-500 focus:ring-2 focus:ring-blue-200 rounded-full px-4 py-2.5 text-sm transition-all disabled:opacity-50"
              />
              <button
                type="submit"
                disabled={!input.trim() || isLoading}
                aria-label="Send message"
                className="p-2.5 bg-blue-600 text-white rounded-full hover:bg-blue-700 disabled:opacity-50 disabled:hover:bg-blue-600 transition-colors shrink-0"
              >
                <Send className="w-4 h-4 ml-0.5" />
              </button>
            </div>
            <div className="text-center mt-2">
              <span className="text-[10px] text-gray-400">AI can make mistakes. Verify important info.</span>
            </div>
          </form>
        </div>
      )}
    </>
  );
};

export default ChatAgent;
