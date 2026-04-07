import React, { useEffect, useMemo, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { escalationAPI, adminAPI } from '../services/api';
import { ArrowLeft, AlertCircle, Users, Clock, AlertTriangle, CheckCircle, X } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const emptyCreate = { username: '', email: '', password: '', full_name: '', role: 'user', team: '', location: '', force_password_change: true };
const emptyEdit = { email: '', full_name: '', role: 'user', team: '', location: '', is_active: true };
const emptyReset = { new_password: '', force_password_change: true };
const emptyResolve = {
  admin_solution: '',
  create_kb_entry: true,
  observation: '',
  actual_bug: '',
  problem_type: 'escalation',
  problem_subtype: '',
  rig_id: '',
  setup_environment: '',
  reported_by: '',
  reporting_team: '',
  record_status: 'resolved',
  priority_level: 'medium',
  time_to_resolve_hours: '',
  additional_notes: '',
  verified_by_admin: true,
};
const emptyKnowledge = {
  observation: '',
  actual_bug: '',
  solution: '',
  bug_type: 'admin_manual',
  bug_subtype: '',
  rig_id: '',
  environment: '',
  reported_by: '',
  reporting_team: '',
  status: 'active',
  priority_level: 'medium',
  additional_notes: '',
};

const parseApiError = (error, fallback) => {
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const joined = detail
      .map((item) => {
        if (typeof item === 'string') return item;
        if (item && typeof item === 'object') {
          const loc = Array.isArray(item.loc) ? item.loc.join('.') : 'field';
          const msg = item.msg || 'Invalid value';
          return `${loc}: ${msg}`;
        }
        return '';
      })
      .filter(Boolean)
      .join('; ');
    if (joined) return joined;
  }
  if (detail && typeof detail === 'object') return JSON.stringify(detail);
  return fallback;
};

const buildResolvePrefill = (esc) => {
  const queryText = esc?.original_query?.trim() || esc?.problem_description?.trim() || '';
  const priority = (esc?.priority || 'medium').toString().toLowerCase();

  return {
    ...emptyResolve,
    observation: queryText,
    actual_bug: esc?.problem_description || '',
    reported_by: esc?.created_by_username || '',
    priority_level: ['low', 'medium', 'high', 'critical'].includes(priority) ? priority : 'medium',
  };
};

export default function Admin() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('escalations');
  const [loading, setLoading] = useState(true);
  const [notification, setNotification] = useState(null);

  const [escalations, setEscalations] = useState([]);
  const [stats, setStats] = useState(null);
  const [selectedEscalation, setSelectedEscalation] = useState(null);
  const [resolutionDialog, setResolutionDialog] = useState(null);
  const [resolveForm, setResolveForm] = useState(emptyResolve);
  const [resolving, setResolving] = useState(false);

  const [users, setUsers] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [role, setRole] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState(emptyCreate);
  const [knowledgeOpen, setKnowledgeOpen] = useState(false);
  const [knowledgeForm, setKnowledgeForm] = useState(emptyKnowledge);
  const [creatingKnowledge, setCreatingKnowledge] = useState(false);
  const [editOpen, setEditOpen] = useState(null);
  const [editForm, setEditForm] = useState(emptyEdit);
  const [resetOpen, setResetOpen] = useState(null);
  const [resetForm, setResetForm] = useState(emptyReset);

  const pages = useMemo(() => Math.max(1, Math.ceil(total / 20)), [total]);

  useEffect(() => { load(); }, [activeTab, page, search, role, statusFilter]);

  const load = async () => {
    setLoading(true);
    try {
      if (activeTab === 'escalations') {
        const [l, s] = await Promise.all([escalationAPI.list({ page: 1, page_size: 50 }), escalationAPI.getStats()]);
        setEscalations(l.data.escalations || []);
        setStats(s.data || null);
      } else {
        const params = { page, page_size: 20 };
        if (search) params.search = search;
        if (role) params.role = role;
        if (statusFilter === 'active') params.is_active = true;
        if (statusFilter === 'inactive') params.is_active = false;
        const r = await adminAPI.listUsers(params);
        setUsers(r.data.users || []);
        setTotal(r.data.total || 0);
      }
    } catch (e) {
      setNotification({ type: 'error', message: 'Failed to load admin data.' });
    } finally {
      setLoading(false);
    }
  };

  const resolveEscalation = async () => {
    if (!resolutionDialog?.id || !resolveForm.admin_solution.trim()) return;
    setResolving(true);
    try {
      const payload = {
        ...resolveForm,
        observation: resolveForm.observation?.trim() || null,
        actual_bug: resolveForm.actual_bug?.trim() || null,
        problem_type: resolveForm.problem_type?.trim() || 'escalation',
        problem_subtype: resolveForm.problem_subtype?.trim() || null,
        rig_id: resolveForm.rig_id?.trim() || null,
        setup_environment: resolveForm.setup_environment?.trim() || null,
        reported_by: resolveForm.reported_by?.trim() || null,
        reporting_team: resolveForm.reporting_team?.trim() || null,
        record_status: resolveForm.record_status?.trim() || 'resolved',
        priority_level: resolveForm.priority_level?.trim() || null,
        time_to_resolve_hours: resolveForm.time_to_resolve_hours === '' ? null : Number(resolveForm.time_to_resolve_hours),
        additional_notes: resolveForm.additional_notes?.trim() || null,
      };
      await escalationAPI.resolve(resolutionDialog.id, payload);
      setResolutionDialog(null);
      setSelectedEscalation(null);
      setResolveForm(emptyResolve);
      setNotification({ type: 'success', message: 'Escalation resolved successfully.' });
      await load();
    } catch (e) {
      setNotification({ type: 'error', message: parseApiError(e, 'Failed to resolve escalation.') });
    } finally { setResolving(false); }
  };

  const createUser = async () => {
    try {
      const res = await adminAPI.createUser(createForm);
      setCreateOpen(false);
      setCreateForm(emptyCreate);
      setNotification({ type: 'success', message: `User created. Temp password: ${res.data.temporary_password || '(hidden)'}` });
      await load();
    } catch (e) {
      setNotification({ type: 'error', message: parseApiError(e, 'Failed to create user.') });
    }
  };

  const createKnowledgeRecord = async () => {
    if (!knowledgeForm.observation.trim() || !knowledgeForm.actual_bug.trim() || !knowledgeForm.solution.trim()) {
      setNotification({ type: 'error', message: 'Observation, actual bug, and solution are required.' });
      return;
    }

    setCreatingKnowledge(true);
    try {
      const payload = {
        ...knowledgeForm,
        bug_type: knowledgeForm.bug_type?.trim() || 'admin_manual',
        bug_subtype: knowledgeForm.bug_subtype?.trim() || null,
        rig_id: knowledgeForm.rig_id?.trim() || null,
        environment: knowledgeForm.environment?.trim() || null,
        reported_by: knowledgeForm.reported_by?.trim() || null,
        reporting_team: knowledgeForm.reporting_team?.trim() || null,
        status: knowledgeForm.status?.trim() || 'active',
        priority_level: knowledgeForm.priority_level?.trim() || null,
        additional_notes: knowledgeForm.additional_notes?.trim() || null,
      };
      const res = await adminAPI.createKnowledgeRecord(payload);
      setKnowledgeOpen(false);
      setKnowledgeForm(emptyKnowledge);
      setNotification({
        type: 'success',
        message: `Knowledge record created: ${res.data.case_id}`,
      });
    } catch (e) {
      setNotification({ type: 'error', message: parseApiError(e, 'Failed to create knowledge record.') });
    } finally {
      setCreatingKnowledge(false);
    }
  };

  const saveUser = async () => {
    if (!editOpen?.id) return;
    try {
      await adminAPI.updateUser(editOpen.id, editForm);
      setEditOpen(null);
      setNotification({ type: 'success', message: 'User updated successfully.' });
      await load();
    } catch (e) {
      setNotification({ type: 'error', message: parseApiError(e, 'Failed to update user.') });
    }
  };

  const deactivateUser = async (u) => {
    if (!window.confirm(`Deactivate ${u.username}?`)) return;
    try {
      await adminAPI.deactivateUser(u.id);
      setNotification({ type: 'success', message: `User ${u.username} deactivated.` });
      await load();
    } catch (e) {
      setNotification({ type: 'error', message: parseApiError(e, 'Failed to deactivate user.') });
    }
  };

  const resetPassword = async () => {
    if (!resetOpen?.id) return;
    try {
      await adminAPI.resetUserPassword(resetOpen.id, resetForm);
      setResetOpen(null);
      setResetForm(emptyReset);
      setNotification({ type: 'success', message: `Password reset for ${resetOpen.username}.` });
    } catch (e) {
      setNotification({ type: 'error', message: parseApiError(e, 'Failed to reset password.') });
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button onClick={() => navigate('/')} className="p-2 hover:bg-gray-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-gray-600" /></button>
            <div><h1 className="text-xl font-bold text-gray-900">Admin Dashboard</h1><p className="text-sm text-gray-500">Manage escalations and users</p></div>
          </div>
          <div className="text-sm text-gray-700">{user?.username}</div>
        </div>
        <div className="mt-4 flex gap-2">
          <button onClick={() => setActiveTab('escalations')} className={`px-4 py-2 rounded-lg text-sm ${activeTab === 'escalations' ? 'bg-blue-600 text-white' : 'bg-gray-100'}`}>Escalations</button>
          <button onClick={() => setActiveTab('users')} className={`px-4 py-2 rounded-lg text-sm ${activeTab === 'users' ? 'bg-blue-600 text-white' : 'bg-gray-100'}`}>Users</button>
        </div>
      </div>

      {notification && <div className={`fixed bottom-4 right-4 px-4 py-3 rounded-lg text-sm z-50 ${notification.type === 'success' ? 'bg-green-600 text-white' : 'bg-red-600 text-white'}`}>{notification.message}</div>}

      {activeTab === 'escalations' && (
        <>
          {stats && <div className="px-6 py-6 grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-white p-4 border rounded-lg"><p className="text-sm text-gray-600">Total</p><p className="text-2xl font-bold">{stats.total_escalations}</p></div>
            <div className="bg-white p-4 border rounded-lg"><p className="text-sm text-gray-600">Pending</p><p className="text-2xl font-bold text-yellow-600">{stats.pending}</p></div>
            <div className="bg-white p-4 border rounded-lg"><p className="text-sm text-gray-600">In Progress</p><p className="text-2xl font-bold text-blue-600">{stats.in_progress}</p></div>
            <div className="bg-white p-4 border rounded-lg"><p className="text-sm text-gray-600">Resolved</p><p className="text-2xl font-bold text-green-600">{stats.resolved}</p></div>
          </div>}
          <div className="px-6 pb-6">
            <div className="bg-white border rounded-lg">
              <div className="px-6 py-4 border-b flex items-center justify-between">
                <h2 className="text-lg font-semibold">Escalations</h2>
                <button onClick={() => setKnowledgeOpen(true)} className="px-4 py-2 rounded bg-indigo-600 text-white text-sm">Add New Bug Record</button>
              </div>
              {loading ? <div className="p-8 text-center">Loading...</div> : <div className="overflow-x-auto"><table className="w-full"><thead className="bg-gray-50"><tr><th className="px-6 py-3 text-left text-xs">User</th><th className="px-6 py-3 text-left text-xs">Problem</th><th className="px-6 py-3 text-left text-xs">Priority</th><th className="px-6 py-3 text-left text-xs">Status</th></tr></thead><tbody>{escalations.map((e) => <tr key={e.id} className="hover:bg-gray-50 cursor-pointer" onClick={() => setSelectedEscalation(e)}><td className="px-6 py-4 text-sm">{e.created_by_username}</td><td className="px-6 py-4 text-sm max-w-md truncate">{e.problem_description}</td><td className="px-6 py-4 text-sm uppercase">{e.priority}</td><td className="px-6 py-4 text-sm">{e.status}</td></tr>)}</tbody></table></div>}
            </div>
          </div>
        </>
      )}

      {activeTab === 'users' && (
        <div className="px-6 py-6">
          <div className="bg-white border rounded-lg">
            <div className="px-6 py-4 border-b flex justify-between items-center"><h2 className="text-lg font-semibold">User Management</h2><button onClick={() => setCreateOpen(true)} className="px-4 py-2 rounded bg-blue-600 text-white text-sm">Create User</button></div>
            <div className="px-6 py-4 border-b grid grid-cols-1 md:grid-cols-4 gap-3">
              <input className="px-3 py-2 border rounded" placeholder="Search" value={searchInput} onChange={(e) => setSearchInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && (setPage(1), setSearch(searchInput.trim()))} />
              <select className="px-3 py-2 border rounded" value={role} onChange={(e) => { setPage(1); setRole(e.target.value); }}><option value="">All Roles</option><option value="user">User</option><option value="admin">Admin</option><option value="super_admin">Super Admin</option></select>
              <select className="px-3 py-2 border rounded" value={statusFilter} onChange={(e) => { setPage(1); setStatusFilter(e.target.value); }}><option value="all">All Status</option><option value="active">Active</option><option value="inactive">Inactive</option></select>
              <button className="px-3 py-2 bg-gray-100 rounded" onClick={() => { setPage(1); setSearch(searchInput.trim()); }}>Apply Filters</button>
            </div>
            {loading ? <div className="p-8 text-center">Loading...</div> : <div className="overflow-x-auto"><table className="w-full"><thead className="bg-gray-50"><tr><th className="px-6 py-3 text-left text-xs">Username</th><th className="px-6 py-3 text-left text-xs">Name</th><th className="px-6 py-3 text-left text-xs">Email</th><th className="px-6 py-3 text-left text-xs">Role</th><th className="px-6 py-3 text-left text-xs">Status</th><th className="px-6 py-3 text-left text-xs">Actions</th></tr></thead><tbody>{users.map((u) => <tr key={u.id}><td className="px-6 py-4 text-sm">{u.username}</td><td className="px-6 py-4 text-sm">{u.full_name}</td><td className="px-6 py-4 text-sm">{u.email}</td><td className="px-6 py-4 text-sm uppercase">{u.role}</td><td className="px-6 py-4 text-sm">{u.is_active ? 'Active' : 'Inactive'}</td><td className="px-6 py-4 text-sm"><div className="flex gap-2"><button className="px-2 py-1 bg-blue-50 rounded" onClick={() => { setEditOpen(u); setEditForm({ email: u.email, full_name: u.full_name, role: u.role, team: u.team || '', location: u.location || '', is_active: !!u.is_active }); }}>Edit</button><button className="px-2 py-1 bg-amber-50 rounded" onClick={() => { setResetOpen(u); setResetForm(emptyReset); }}>Reset</button><button className="px-2 py-1 bg-red-50 rounded" onClick={() => deactivateUser(u)}>Deactivate</button></div></td></tr>)}</tbody></table></div>}
            <div className="px-6 py-4 border-t flex items-center justify-between"><p className="text-sm text-gray-600">Page {page} of {pages} ({total} users)</p><div className="flex gap-2"><button className="px-3 py-2 bg-gray-100 rounded disabled:opacity-50" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page <= 1}>Previous</button><button className="px-3 py-2 bg-gray-100 rounded disabled:opacity-50" onClick={() => setPage((p) => Math.min(pages, p + 1))} disabled={page >= pages}>Next</button></div></div>
          </div>
        </div>
      )}

      {selectedEscalation && <div className="fixed inset-0 bg-black/50 z-40 flex items-center justify-center p-4"><div className="bg-white rounded-lg max-w-2xl w-full max-h-96 overflow-y-auto"><div className="sticky top-0 bg-white border-b px-6 py-4 flex justify-between"><h2 className="text-lg font-semibold">Escalation Details</h2><button onClick={() => setSelectedEscalation(null)}><X className="w-5 h-5" /></button></div><div className="p-6 space-y-3"><p><b>User:</b> {selectedEscalation.created_by_username}</p><p><b>Query:</b> {selectedEscalation.original_query}</p><p><b>Problem:</b> {selectedEscalation.problem_description}</p><div className="flex gap-2">{selectedEscalation.status !== 'resolved' && <button className="flex-1 px-4 py-2 bg-green-600 text-white rounded" onClick={() => { setResolutionDialog(selectedEscalation); setResolveForm(buildResolvePrefill(selectedEscalation)); }}>Provide Solution</button>}<button className="flex-1 px-4 py-2 bg-gray-100 rounded" onClick={() => setSelectedEscalation(null)}>Close</button></div></div></div></div>}

      {resolutionDialog && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-white rounded-lg max-w-3xl w-full max-h-[90vh] overflow-y-auto">
            <div className="sticky top-0 bg-white px-6 py-4 border-b flex justify-between">
              <h2 className="text-lg font-semibold">Provide Solution</h2>
              <button onClick={() => setResolutionDialog(null)}><X className="w-5 h-5" /></button>
            </div>
            <div className="p-6 space-y-3">
              <textarea rows="5" className="w-full px-3 py-2 border rounded" placeholder="Expert solution *" value={resolveForm.admin_solution} onChange={(e) => setResolveForm((p) => ({ ...p, admin_solution: e.target.value }))} />
              <textarea rows="4" className="w-full px-3 py-2 border rounded" placeholder="Observation" value={resolveForm.observation} onChange={(e) => setResolveForm((p) => ({ ...p, observation: e.target.value }))} />
              <textarea rows="4" className="w-full px-3 py-2 border rounded" placeholder="Actual bug" value={resolveForm.actual_bug} onChange={(e) => setResolveForm((p) => ({ ...p, actual_bug: e.target.value }))} />
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <input className="px-3 py-2 border rounded" placeholder="Bug type" value={resolveForm.problem_type} onChange={(e) => setResolveForm((p) => ({ ...p, problem_type: e.target.value }))} />
                <input className="px-3 py-2 border rounded" placeholder="Bug subtype" value={resolveForm.problem_subtype} onChange={(e) => setResolveForm((p) => ({ ...p, problem_subtype: e.target.value }))} />
                <input className="px-3 py-2 border rounded" placeholder="RIG ID" value={resolveForm.rig_id} onChange={(e) => setResolveForm((p) => ({ ...p, rig_id: e.target.value }))} />
                <input className="px-3 py-2 border rounded" placeholder="Setup environment" value={resolveForm.setup_environment} onChange={(e) => setResolveForm((p) => ({ ...p, setup_environment: e.target.value }))} />
                <input className="px-3 py-2 border rounded" placeholder="Reported by" value={resolveForm.reported_by} onChange={(e) => setResolveForm((p) => ({ ...p, reported_by: e.target.value }))} />
                <input className="px-3 py-2 border rounded" placeholder="Reporting team" value={resolveForm.reporting_team} onChange={(e) => setResolveForm((p) => ({ ...p, reporting_team: e.target.value }))} />
                <select className="px-3 py-2 border rounded" value={resolveForm.record_status} onChange={(e) => setResolveForm((p) => ({ ...p, record_status: e.target.value }))}>
                  <option value="resolved">Resolved</option>
                  <option value="active">Active</option>
                  <option value="known_issue">Known Issue</option>
                </select>
                <select className="px-3 py-2 border rounded" value={resolveForm.priority_level} onChange={(e) => setResolveForm((p) => ({ ...p, priority_level: e.target.value }))}>
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </select>
                <input type="number" min="0" step="0.1" className="px-3 py-2 border rounded" placeholder="Time to resolve (hours)" value={resolveForm.time_to_resolve_hours} onChange={(e) => setResolveForm((p) => ({ ...p, time_to_resolve_hours: e.target.value }))} />
              </div>
              <textarea rows="3" className="w-full px-3 py-2 border rounded" placeholder="Additional notes" value={resolveForm.additional_notes} onChange={(e) => setResolveForm((p) => ({ ...p, additional_notes: e.target.value }))} />
              <div className="flex flex-wrap items-center gap-4">
                <label className="flex items-center gap-2"><input type="checkbox" checked={resolveForm.create_kb_entry} onChange={(e) => setResolveForm((p) => ({ ...p, create_kb_entry: e.target.checked }))} /><span className="text-sm">Create KB entry</span></label>
                <label className="flex items-center gap-2"><input type="checkbox" checked={resolveForm.verified_by_admin} onChange={(e) => setResolveForm((p) => ({ ...p, verified_by_admin: e.target.checked }))} /><span className="text-sm">Verified by admin</span></label>
              </div>
            </div>
            <div className="px-6 py-4 border-t flex gap-2 sticky bottom-0 bg-white">
              <button className="flex-1 px-4 py-2 bg-gray-100 rounded" onClick={() => setResolutionDialog(null)}>Cancel</button>
              <button className="flex-1 px-4 py-2 bg-green-600 text-white rounded disabled:bg-gray-400" disabled={resolving || !resolveForm.admin_solution.trim()} onClick={resolveEscalation}>{resolving ? 'Submitting...' : 'Submit'}</button>
            </div>
          </div>
        </div>
      )}

      {knowledgeOpen && <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 overflow-y-auto"><div className="bg-white rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto"><div className="sticky top-0 bg-white px-6 py-4 border-b flex justify-between"><h2 className="text-lg font-semibold">Add New Bug Record</h2><button onClick={() => setKnowledgeOpen(false)}><X className="w-5 h-5" /></button></div><div className="p-6 space-y-3"><textarea rows="4" className="w-full px-3 py-2 border rounded" placeholder="Observation *" value={knowledgeForm.observation} onChange={(e) => setKnowledgeForm((p) => ({ ...p, observation: e.target.value }))} /><textarea rows="4" className="w-full px-3 py-2 border rounded" placeholder="Actual bug *" value={knowledgeForm.actual_bug} onChange={(e) => setKnowledgeForm((p) => ({ ...p, actual_bug: e.target.value }))} /><textarea rows="5" className="w-full px-3 py-2 border rounded" placeholder="Solution *" value={knowledgeForm.solution} onChange={(e) => setKnowledgeForm((p) => ({ ...p, solution: e.target.value }))} /><div className="grid grid-cols-1 md:grid-cols-2 gap-3"><input className="px-3 py-2 border rounded" placeholder="Bug type" value={knowledgeForm.bug_type} onChange={(e) => setKnowledgeForm((p) => ({ ...p, bug_type: e.target.value }))} /><input className="px-3 py-2 border rounded" placeholder="Bug subtype" value={knowledgeForm.bug_subtype} onChange={(e) => setKnowledgeForm((p) => ({ ...p, bug_subtype: e.target.value }))} /><input className="px-3 py-2 border rounded" placeholder="RIG ID" value={knowledgeForm.rig_id} onChange={(e) => setKnowledgeForm((p) => ({ ...p, rig_id: e.target.value }))} /><input className="px-3 py-2 border rounded" placeholder="Environment" value={knowledgeForm.environment} onChange={(e) => setKnowledgeForm((p) => ({ ...p, environment: e.target.value }))} /><input className="px-3 py-2 border rounded" placeholder="Reported by" value={knowledgeForm.reported_by} onChange={(e) => setKnowledgeForm((p) => ({ ...p, reported_by: e.target.value }))} /><input className="px-3 py-2 border rounded" placeholder="Reporting team" value={knowledgeForm.reporting_team} onChange={(e) => setKnowledgeForm((p) => ({ ...p, reporting_team: e.target.value }))} /><select className="px-3 py-2 border rounded" value={knowledgeForm.status} onChange={(e) => setKnowledgeForm((p) => ({ ...p, status: e.target.value }))}><option value="active">Active</option><option value="resolved">Resolved</option><option value="known_issue">Known Issue</option></select><select className="px-3 py-2 border rounded" value={knowledgeForm.priority_level} onChange={(e) => setKnowledgeForm((p) => ({ ...p, priority_level: e.target.value }))}><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select></div><textarea rows="3" className="w-full px-3 py-2 border rounded" placeholder="Additional notes" value={knowledgeForm.additional_notes} onChange={(e) => setKnowledgeForm((p) => ({ ...p, additional_notes: e.target.value }))} /></div><div className="px-6 py-4 border-t flex gap-2 sticky bottom-0 bg-white"><button className="flex-1 px-4 py-2 bg-gray-100 rounded" onClick={() => setKnowledgeOpen(false)}>Cancel</button><button className="flex-1 px-4 py-2 bg-indigo-600 text-white rounded disabled:bg-gray-400" disabled={creatingKnowledge} onClick={createKnowledgeRecord}>{creatingKnowledge ? 'Creating...' : 'Create Record'}</button></div></div></div>}

      {createOpen && <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4"><div className="bg-white rounded-lg max-w-xl w-full"><div className="px-6 py-4 border-b flex justify-between"><h2 className="text-lg font-semibold">Create User</h2><button onClick={() => setCreateOpen(false)}><X className="w-5 h-5" /></button></div><div className="p-6 space-y-3"><input className="w-full px-3 py-2 border rounded" placeholder="Username" value={createForm.username} onChange={(e) => setCreateForm((p) => ({ ...p, username: e.target.value }))} /><input className="w-full px-3 py-2 border rounded" placeholder="Email" value={createForm.email} onChange={(e) => setCreateForm((p) => ({ ...p, email: e.target.value }))} /><input className="w-full px-3 py-2 border rounded" placeholder="Full name" value={createForm.full_name} onChange={(e) => setCreateForm((p) => ({ ...p, full_name: e.target.value }))} /><input type="password" className="w-full px-3 py-2 border rounded" placeholder="Temporary password" value={createForm.password} onChange={(e) => setCreateForm((p) => ({ ...p, password: e.target.value }))} /><select className="w-full px-3 py-2 border rounded" value={createForm.role} onChange={(e) => setCreateForm((p) => ({ ...p, role: e.target.value }))}><option value="user">User</option><option value="admin">Admin</option><option value="super_admin">Super Admin</option></select><input className="w-full px-3 py-2 border rounded" placeholder="Team" value={createForm.team} onChange={(e) => setCreateForm((p) => ({ ...p, team: e.target.value }))} /><input className="w-full px-3 py-2 border rounded" placeholder="Location" value={createForm.location} onChange={(e) => setCreateForm((p) => ({ ...p, location: e.target.value }))} /><label className="flex items-center gap-2"><input type="checkbox" checked={createForm.force_password_change} onChange={(e) => setCreateForm((p) => ({ ...p, force_password_change: e.target.checked }))} /><span className="text-sm">Force password change</span></label></div><div className="px-6 py-4 border-t flex gap-2"><button className="flex-1 px-4 py-2 bg-gray-100 rounded" onClick={() => setCreateOpen(false)}>Cancel</button><button className="flex-1 px-4 py-2 bg-blue-600 text-white rounded" onClick={createUser}>Create</button></div></div></div>}

      {editOpen && <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4"><div className="bg-white rounded-lg max-w-xl w-full"><div className="px-6 py-4 border-b flex justify-between"><h2 className="text-lg font-semibold">Edit User</h2><button onClick={() => setEditOpen(null)}><X className="w-5 h-5" /></button></div><div className="p-6 space-y-3"><p className="text-sm text-gray-500">Username: {editOpen.username}</p><input className="w-full px-3 py-2 border rounded" placeholder="Email" value={editForm.email} onChange={(e) => setEditForm((p) => ({ ...p, email: e.target.value }))} /><input className="w-full px-3 py-2 border rounded" placeholder="Full name" value={editForm.full_name} onChange={(e) => setEditForm((p) => ({ ...p, full_name: e.target.value }))} /><select className="w-full px-3 py-2 border rounded" value={editForm.role} onChange={(e) => setEditForm((p) => ({ ...p, role: e.target.value }))}><option value="user">User</option><option value="admin">Admin</option><option value="super_admin">Super Admin</option></select><input className="w-full px-3 py-2 border rounded" placeholder="Team" value={editForm.team} onChange={(e) => setEditForm((p) => ({ ...p, team: e.target.value }))} /><input className="w-full px-3 py-2 border rounded" placeholder="Location" value={editForm.location} onChange={(e) => setEditForm((p) => ({ ...p, location: e.target.value }))} /><label className="flex items-center gap-2"><input type="checkbox" checked={editForm.is_active} onChange={(e) => setEditForm((p) => ({ ...p, is_active: e.target.checked }))} /><span className="text-sm">Active</span></label></div><div className="px-6 py-4 border-t flex gap-2"><button className="flex-1 px-4 py-2 bg-gray-100 rounded" onClick={() => setEditOpen(null)}>Cancel</button><button className="flex-1 px-4 py-2 bg-blue-600 text-white rounded" onClick={saveUser}>Save</button></div></div></div>}

      {resetOpen && <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4"><div className="bg-white rounded-lg max-w-md w-full"><div className="px-6 py-4 border-b flex justify-between"><h2 className="text-lg font-semibold">Reset Password</h2><button onClick={() => setResetOpen(null)}><X className="w-5 h-5" /></button></div><div className="p-6 space-y-3"><p className="text-sm text-gray-600">User: {resetOpen.username}</p><input type="password" className="w-full px-3 py-2 border rounded" placeholder="New password" value={resetForm.new_password} onChange={(e) => setResetForm((p) => ({ ...p, new_password: e.target.value }))} /><label className="flex items-center gap-2"><input type="checkbox" checked={resetForm.force_password_change} onChange={(e) => setResetForm((p) => ({ ...p, force_password_change: e.target.checked }))} /><span className="text-sm">Force password change</span></label></div><div className="px-6 py-4 border-t flex gap-2"><button className="flex-1 px-4 py-2 bg-gray-100 rounded" onClick={() => setResetOpen(null)}>Cancel</button><button className="flex-1 px-4 py-2 bg-amber-600 text-white rounded" onClick={resetPassword}>Reset</button></div></div></div>}
    </div>
  );
}
