import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { queryAPI, feedbackAPI, escalationAPI } from '../services/api';
import { Send, ThumbsUp, ThumbsDown, AlertTriangle, Loader2, LogOut, User, Settings, AlertCircle, CheckCircle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export default function Chat() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [escalationModal, setEscalationModal] = useState(null);
  const [escalationSubmitting, setEscalationSubmitting] = useState(false);
  const [escalationPriority, setEscalationPriority] = useState('medium');
  const [escalationNotes, setEscalationNotes] = useState('');
  const [notification, setNotification] = useState(null);
  const [helpfulDialog, setHelpfulDialog] = useState(null);
  const [notHelpfulDialog, setNotHelpfulDialog] = useState(null);
  const [feedbackSubmitting, setFeedbackSubmitting] = useState(false);
  const [escalationNotifications, setEscalationNotifications] = useState([]);
  const [conversationId] = useState(() => {
    // Generate a unique conversation ID on component mount
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
      var r = Math.random() * 16 | 0, v = c === 'x' ? r : (r & 0x3 | 0x8);
      return v.toString(16);
    });
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!query.trim() || loading) return;

    const userMessage = {
      role: 'user',
      content: query,
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setQuery('');
    setLoading(true);

    try {
      const response = await queryAPI.ask(query, 3);
      
      const assistantMessage = {
        messageId: generateUUID(),
        role: 'assistant',
        content: response.data.answer,
        cases: response.data.retrieved_cases,
        strategy: response.data.strategy,
        relatedQuery: userMessage.content,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      const errorMessage = {
        role: 'error',
        content: error.response?.data?.detail || 'Failed to get response',
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const openHelpfulDialog = (messageIdx, caseData) => {
    const message = messages[messageIdx];
    setHelpfulDialog({
      messageIdx,
      caseData,
      form: {
        date_logged: new Date().toISOString(),
        observation: caseData.observation || message.relatedQuery || '',
        actual_bug: caseData.actual_bug || '',
        solution: caseData.solution || message.content || '',
        bug_type: caseData.problem_type || '',
        bug_subtype: caseData.problem_subtype || '',
        rig_id: '',
        environment: caseData.setup_environment || '',
        reported_by: user?.username || '',
        status: caseData.status || 'active',
        priority_level: 'medium',
        additional_notes: '',
        is_admin_reviewed: user?.role === 'admin' || user?.role === 'super_admin',
      },
    });
  };

  const openNotHelpfulDialog = (messageIdx, caseData) => {
    setNotHelpfulDialog({
      messageIdx,
      caseData,
      why_not_helpful: '',
      what_would_help: '',
    });
  };

  const submitHelpfulLog = async () => {
    if (!helpfulDialog || feedbackSubmitting) return;
    const targetMessage = messages[helpfulDialog.messageIdx];
    if (!targetMessage) return;

    setFeedbackSubmitting(true);
    try {
      await feedbackAPI.logCase({
        conversation_id: conversationId,
        message_id: targetMessage.messageId || generateUUID(),
        case_id: helpfulDialog.caseData.case_id,
        ...helpfulDialog.form,
      });
      setHelpfulDialog(null);
      setNotification({
        type: 'success',
        message: 'Case logged successfully and added to relearning pipeline.',
        dismissible: true,
      });
      setTimeout(() => setNotification(null), 5000);
    } catch (error) {
      setNotification({
        type: 'error',
        message: error.response?.data?.detail || 'Failed to log helpful case.',
        dismissible: true,
      });
    } finally {
      setFeedbackSubmitting(false);
    }
  };

  const submitNotHelpfulDetails = async () => {
    if (!notHelpfulDialog || feedbackSubmitting) return;
    const targetMessage = messages[notHelpfulDialog.messageIdx];
    if (!targetMessage) return;

    setFeedbackSubmitting(true);
    try {
      await feedbackAPI.submitNotHelpful({
        conversation_id: conversationId,
        message_id: targetMessage.messageId || generateUUID(),
        case_id: notHelpfulDialog.caseData.case_id,
        why_not_helpful: notHelpfulDialog.why_not_helpful,
        what_would_help: notHelpfulDialog.what_would_help,
      });
      setNotHelpfulDialog(null);
      setNotification({
        type: 'success',
        message: 'Not-helpful feedback recorded.',
        dismissible: true,
      });
      setTimeout(() => setNotification(null), 5000);
    } catch (error) {
      setNotification({
        type: 'error',
        message: error.response?.data?.detail || 'Failed to submit not-helpful feedback.',
        dismissible: true,
      });
    } finally {
      setFeedbackSubmitting(false);
    }
  };

  const openEscalationModal = (messageIdx) => {
    const msg = messages[messageIdx];
    const nearestUserQuery = [...messages.slice(0, messageIdx)]
      .reverse()
      .find((m) => m.role === 'user')?.content || '';

    setEscalationModal({
      messageIdx,
      messageContent: msg.content,
      cases: msg.cases || [],
      originalQuery: msg.relatedQuery || nearestUserQuery
    });
    setEscalationNotes('');
    setEscalationPriority('medium');
  };

  const generateUUID = () => {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
      var r = Math.random() * 16 | 0, v = c === 'x' ? r : (r & 0x3 | 0x8);
      return v.toString(16);
    });
  };

  const extractErrorMessage = (error) => {
    // Handle Pydantic validation errors (422)
    if (error.response?.status === 422) {
      const data = error.response?.data;
      
      // If it's an array of validation errors
      if (Array.isArray(data?.detail)) {
        const messages = data.detail
          .map(err => {
            // Pydantic error has 'msg' and 'loc' fields
            if (err.msg) {
              const field = Array.isArray(err.loc) ? err.loc.join('.') : 'field';
              return `${field}: ${err.msg}`;
            }
            return 'Validation error';
          })
          .filter(m => m);
        return messages.length > 0 ? messages.join('; ') : 'Validation error occurred';
      }
      
      // If detail is a string
      if (typeof data?.detail === 'string') {
        return data.detail;
      }
    }
    
    // Handle other error formats
    if (typeof error.response?.data?.detail === 'string') {
      return error.response.data.detail;
    }
    
    if (error.message) {
      return error.message;
    }
    
    return 'Failed to escalate case';
  };

  const handleEscalate = async () => {
    if (!escalationNotes.trim() || escalationSubmitting) return;

    setEscalationSubmitting(true);
    try {
      // Generate valid UUIDs for the request
      const messageId = generateUUID();
      
      const payload = {
        conversation_id: conversationId,
        message_id: messageId,
        problem_description: escalationNotes,
        priority: escalationPriority,
        original_query: escalationModal?.originalQuery || '',
      };
      
      console.log('Sending escalation payload:', payload);
      
      await escalationAPI.create(payload);

      setNotification({
        type: 'success',
        message: 'Case escalated to administrators. They will review your issue shortly.',
        dismissible: true
      });
      
      setEscalationModal(null);
      setEscalationNotes('');
      setEscalationPriority('medium');

      // Auto-dismiss notification after 5 seconds
      setTimeout(() => setNotification(null), 5000);
    } catch (error) {
      console.error('Escalation error:', error.response?.status, error.response?.data);
      const errorMessage = extractErrorMessage(error);
      console.error('Extracted error message:', errorMessage);
      setNotification({
        type: 'error',
        message: errorMessage,
        dismissible: true
      });
    } finally {
      setEscalationSubmitting(false);
    }
  };

  useEffect(() => {
    let isMounted = true;

    const fetchEscalationNotifications = async () => {
      try {
        const response = await escalationAPI.getNotifications();
        const notifications = response?.data?.notifications || [];

        if (!isMounted) return;
        setEscalationNotifications(notifications);

        setMessages((prev) => {
          let updated = [...prev];
          notifications.forEach((item) => {
            if (item.conversation_id !== conversationId) return;
            const alreadyPresent = updated.some(
              (msg) => msg.adminResponseEscalationId === item.escalation_id
            );
            if (alreadyPresent) return;

            updated = [
              ...updated,
              {
                role: 'assistant',
                content: `[ADMIN RESPONSE]\n\n${item.admin_solution || item.message}`,
                timestamp: new Date(item.resolved_at || new Date().toISOString()),
                strategy: 'ADMIN_RESPONSE',
                adminResponseEscalationId: item.escalation_id,
              },
            ];
          });
          return updated;
        });
      } catch (error) {
        // Keep this silent to avoid noisy UX if polling fails temporarily
      }
    };

    fetchEscalationNotifications();
    const interval = setInterval(fetchEscalationNotifications, 30000);

    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, [conversationId]);

  const dismissEscalationNotification = async (escalationId) => {
    try {
      await escalationAPI.acknowledgeNotification(escalationId);
    } catch (error) {
      // Keep UI responsive even if ack call fails; polling will retry visibility.
    } finally {
      setEscalationNotifications((prev) =>
        prev.filter((n) => n.escalation_id !== escalationId)
      );
    }
  };

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div>
            <h1 className="text-lg font-semibold text-gray-900">ARIA v2</h1>
            <p className="text-sm text-gray-500">Ask about troubleshooting issues</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          {(user?.role === 'admin' || user?.role === 'super_admin') && (
            <button
              onClick={() => navigate('/admin')}
              className="flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <Settings className="w-4 h-4" />
              Admin
            </button>
          )}

          <div className="flex items-center gap-2 text-sm text-gray-600">
            <User className="w-4 h-4" />
            <span>{user?.username}</span>
            <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs font-medium">
              {user?.role}
            </span>
          </div>

          <button
            onClick={logout}
            className="flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </div>

      {/* Notification */}
      {notification && (
        <div className={`px-6 py-3 flex items-center justify-between ${
          notification.type === 'success' ? 'bg-green-50 border-b border-green-200' : 'bg-red-50 border-b border-red-200'
        }`}>
          <div className="flex items-center gap-3">
            {notification.type === 'success' ? (
              <CheckCircle className="w-5 h-5 text-green-600" />
            ) : (
              <AlertCircle className="w-5 h-5 text-red-600" />
            )}
            <span className={notification.type === 'success' ? 'text-green-800' : 'text-red-800'}>
              {notification.message}
            </span>
          </div>
          {notification.dismissible && (
            <button
              onClick={() => setNotification(null)}
              className="text-gray-400 hover:text-gray-600"
            >
              ✕
            </button>
          )}
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
        {escalationNotifications.map((n) => (
          <div
            key={n.escalation_id}
            className="bg-emerald-50 border border-emerald-200 rounded-lg px-4 py-3 flex items-start justify-between gap-3"
          >
            <div>
              <p className="text-sm font-semibold text-emerald-900">{n.title}</p>
              <p className="text-sm text-emerald-800 mt-1">{n.message}</p>
            </div>
            <button
              onClick={() => dismissEscalationNotification(n.escalation_id)}
              className="text-emerald-700 hover:text-emerald-900 text-sm font-medium"
            >
              Dismiss
            </button>
          </div>
        ))}

        {messages.length === 0 && (
          <div className="text-center py-12">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-100 rounded-full mb-4">
              <span className="text-3xl">💬</span>
            </div>
            <h2 className="text-xl font-semibold text-gray-900 mb-2">Welcome to ARIA v2</h2>
            <p className="text-gray-600 max-w-md mx-auto">
              Ask any troubleshooting question. I'll search the knowledge base and provide expert guidance.
            </p>
            <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-3 max-w-2xl mx-auto">
              <button
                onClick={() => setQuery('ARINC 429 bus flickering')}
                className="p-3 text-left bg-white border border-gray-200 rounded-lg hover:border-blue-500 hover:bg-blue-50 transition-colors"
              >
                <div className="font-medium text-gray-900 text-sm">ARINC 429 issue</div>
                <div className="text-xs text-gray-500 mt-1">Bus signal flickering intermittently</div>
              </button>
              <button
                onClick={() => setQuery('MIL-STD-1553 errors')}
                className="p-3 text-left bg-white border border-gray-200 rounded-lg hover:border-blue-500 hover:bg-blue-50 transition-colors"
              >
                <div className="font-medium text-gray-900 text-sm">MIL-STD-1553 errors</div>
                <div className="text-xs text-gray-500 mt-1">Bus showing parity errors</div>
              </button>
            </div>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-3xl ${msg.role === 'user' ? 'bg-blue-600 text-white' : msg.role === 'error' ? 'bg-red-50 border border-red-200' : 'bg-white border border-gray-200'} rounded-lg p-4 shadow-sm`}>
              {msg.role === 'user' ? (
                <p className="whitespace-pre-wrap">{msg.content}</p>
              ) : msg.role === 'error' ? (
                <div className="flex items-start gap-2">
                  <AlertTriangle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
                  <span className="text-red-800">{msg.content}</span>
                </div>
              ) : (
                <div>
                  <div className="prose prose-sm max-w-none text-gray-800 whitespace-pre-wrap mb-4">
                    {msg.content}
                  </div>

                  {msg.cases && msg.cases.length > 0 && (
                    <div className="mt-4 pt-4 border-t border-gray-200">
                      <p className="text-xs font-medium text-gray-600 mb-2">Referenced Cases:</p>
                      <div className="space-y-2">
                        {msg.cases.map((c, i) => (
                          <div key={i} className="flex items-center justify-between text-xs bg-gray-50 p-2 rounded">
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-blue-600">{c.case_id}</span>
                              <span className="text-gray-500">•</span>
                              <span className="text-gray-600">{(c.similarity * 100).toFixed(0)}% match</span>
                            </div>
                            <div className="flex gap-1">
                              <button
                                onClick={() => openHelpfulDialog(idx, c)}
                                className="p-1 hover:bg-green-100 rounded transition-colors"
                                title="Helpful"
                              >
                                <ThumbsUp className="w-3 h-3 text-green-600" />
                              </button>
                              <button
                                onClick={() => openNotHelpfulDialog(idx, c)}
                                className="p-1 hover:bg-red-100 rounded transition-colors"
                                title="Not helpful"
                              >
                                <ThumbsDown className="w-3 h-3 text-red-600" />
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="mt-4 pt-4 border-t border-gray-200 flex gap-2">
                    <button
                      onClick={() => openEscalationModal(idx)}
                      className="px-3 py-1 text-xs bg-orange-100 text-orange-700 hover:bg-orange-200 rounded transition-colors flex items-center gap-1"
                    >
                      <AlertTriangle className="w-3 h-3" />
                      Escalate to Admin
                    </button>
                  </div>
                </div>
              )}
              <div className="text-xs opacity-70 mt-2">
                {msg.timestamp.toLocaleTimeString()}
              </div>
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-white border border-gray-200 rounded-lg p-4 shadow-sm">
              <div className="flex items-center gap-2 text-gray-600">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span className="text-sm">Searching knowledge base...</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Input */}
      <div className="bg-white border-t border-gray-200 px-6 py-4">
        <form onSubmit={handleSubmit} className="flex gap-2 max-w-4xl mx-auto">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Describe your issue..."
            className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
          >
            <Send className="w-4 h-4" />
            Send
          </button>
        </form>
      </div>

      {/* Helpful Log Modal */}
      {helpfulDialog && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-3 overflow-y-auto">
          <div className="bg-white rounded-lg w-full max-w-3xl max-h-[92vh] overflow-hidden flex flex-col shadow-lg">
            <div className="px-6 py-4 border-b border-gray-200">
              <h2 className="text-lg font-semibold text-gray-900">Log This Case</h2>
              <p className="text-sm text-gray-600 mt-1">
                {user?.role === 'admin' || user?.role === 'super_admin'
                  ? 'All fields are editable for admins.'
                  : 'Prefilled fields are locked for regular users.'}
              </p>
            </div>
            <div className="px-6 py-4 space-y-4 overflow-y-auto">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Date</label>
                  <input
                    type="text"
                    value={new Date(helpfulDialog.form.date_logged).toLocaleDateString()}
                    disabled
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg bg-gray-100"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Reported By</label>
                  <input
                    type="text"
                    value={helpfulDialog.form.reported_by}
                    onChange={(e) =>
                      setHelpfulDialog((prev) => ({
                        ...prev,
                        form: { ...prev.form, reported_by: e.target.value },
                      }))
                    }
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Observation</label>
                <textarea
                  value={helpfulDialog.form.observation}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, observation: e.target.value },
                    }))
                  }
                  readOnly={!(user?.role === 'admin' || user?.role === 'super_admin')}
                  rows="3"
                  className={`w-full px-3 py-2 border border-gray-300 rounded-lg ${!(user?.role === 'admin' || user?.role === 'super_admin') ? 'bg-gray-100' : ''}`}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Actual Bug</label>
                <textarea
                  value={helpfulDialog.form.actual_bug}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, actual_bug: e.target.value },
                    }))
                  }
                  readOnly={!(user?.role === 'admin' || user?.role === 'super_admin')}
                  rows="3"
                  className={`w-full px-3 py-2 border border-gray-300 rounded-lg ${!(user?.role === 'admin' || user?.role === 'super_admin') ? 'bg-gray-100' : ''}`}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Solution</label>
                <textarea
                  value={helpfulDialog.form.solution}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, solution: e.target.value },
                    }))
                  }
                  readOnly={!(user?.role === 'admin' || user?.role === 'super_admin')}
                  rows="4"
                  className={`w-full px-3 py-2 border border-gray-300 rounded-lg ${!(user?.role === 'admin' || user?.role === 'super_admin') ? 'bg-gray-100' : ''}`}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <input
                  type="text"
                  value={helpfulDialog.form.bug_type}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, bug_type: e.target.value },
                    }))
                  }
                  placeholder="Bug Type"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                />
                <input
                  type="text"
                  value={helpfulDialog.form.bug_subtype}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, bug_subtype: e.target.value },
                    }))
                  }
                  placeholder="Bug Subtype"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                />
                <input
                  type="text"
                  value={helpfulDialog.form.rig_id}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, rig_id: e.target.value },
                    }))
                  }
                  placeholder="RIG ID"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                />
                <input
                  type="text"
                  value={helpfulDialog.form.environment}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, environment: e.target.value },
                    }))
                  }
                  placeholder="Environment"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <select
                  value={helpfulDialog.form.status}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, status: e.target.value },
                    }))
                  }
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                >
                  <option value="active">Active</option>
                  <option value="resolved">Resolved</option>
                  <option value="in_progress">In Progress</option>
                </select>
                <select
                  value={helpfulDialog.form.priority_level}
                  onChange={(e) =>
                    setHelpfulDialog((prev) => ({
                      ...prev,
                      form: { ...prev.form, priority_level: e.target.value },
                    }))
                  }
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </select>
              </div>

              <textarea
                value={helpfulDialog.form.additional_notes}
                onChange={(e) =>
                  setHelpfulDialog((prev) => ({
                    ...prev,
                    form: { ...prev.form, additional_notes: e.target.value },
                  }))
                }
                placeholder="Additional Notes"
                rows="3"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg"
              />
            </div>
            <div className="px-6 py-4 border-t border-gray-200 flex gap-2">
              <button
                onClick={() => setHelpfulDialog(null)}
                className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
                disabled={feedbackSubmitting}
              >
                Cancel
              </button>
              <button
                onClick={submitHelpfulLog}
                className="flex-1 px-4 py-2 text-white bg-green-600 rounded-lg hover:bg-green-700 disabled:bg-gray-400"
                disabled={feedbackSubmitting}
              >
                {feedbackSubmitting ? 'Submitting...' : 'Submit Log'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Not Helpful Modal */}
      {notHelpfulDialog && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg p-6 max-w-lg w-full shadow-lg">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Not Helpful Feedback</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Why wasn't this helpful? (optional)
                </label>
                <textarea
                  value={notHelpfulDialog.why_not_helpful}
                  onChange={(e) =>
                    setNotHelpfulDialog((prev) => ({ ...prev, why_not_helpful: e.target.value }))
                  }
                  rows="3"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  What would have been more helpful? (optional)
                </label>
                <textarea
                  value={notHelpfulDialog.what_would_help}
                  onChange={(e) =>
                    setNotHelpfulDialog((prev) => ({ ...prev, what_would_help: e.target.value }))
                  }
                  rows="3"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                />
              </div>
            </div>
            <div className="flex gap-2 mt-6">
              <button
                onClick={() => setNotHelpfulDialog(null)}
                className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
                disabled={feedbackSubmitting}
              >
                Cancel
              </button>
              <button
                onClick={submitNotHelpfulDetails}
                className="flex-1 px-4 py-2 text-white bg-red-600 rounded-lg hover:bg-red-700 disabled:bg-gray-400"
                disabled={feedbackSubmitting}
              >
                {feedbackSubmitting ? 'Submitting...' : 'Submit'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Escalation Modal */}
      {escalationModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4 shadow-lg">
            <h2 className="text-lg font-semibold text-gray-900 mb-2">Escalate to Administrator</h2>
            <p className="text-sm text-gray-600 mb-4">
              Your full conversation context will be shared with our team. They will review and provide expert assistance.
            </p>

            <div className="space-y-4 mb-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Priority Level
                </label>
                <select
                  value={escalationPriority}
                  onChange={(e) => setEscalationPriority(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Additional Notes (required)
                </label>
                <textarea
                  value={escalationNotes}
                  onChange={(e) => setEscalationNotes(e.target.value)}
                  placeholder="Describe why you're escalating this case and what you've already tried..."
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  rows="4"
                />
              </div>
            </div>

            <div className="flex gap-2">
              <button
                onClick={() => setEscalationModal(null)}
                className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
                disabled={escalationSubmitting}
              >
                Cancel
              </button>
              <button
                onClick={handleEscalate}
                disabled={escalationSubmitting || !escalationNotes.trim()}
                className="flex-1 px-4 py-2 text-white bg-orange-600 hover:bg-orange-700 disabled:bg-gray-400 disabled:cursor-not-allowed rounded-lg transition-colors flex items-center justify-center gap-2"
              >
                {escalationSubmitting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Escalating...
                  </>
                ) : (
                  <>
                    <AlertTriangle className="w-4 h-4" />
                    Escalate Now
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
