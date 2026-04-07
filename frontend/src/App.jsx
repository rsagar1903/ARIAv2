import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Login from './pages/Login';
import Chat from './pages/Chat';
import Admin from './pages/Admin';
import ChangePassword from './pages/ChangePassword';

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading, mustChangePassword } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }
  
  if (!isAuthenticated) return <Navigate to="/login" />;
  if (mustChangePassword) return <Navigate to="/change-password" />;
  return children;
}

function PasswordChangeRoute({ children }) {
  const { isAuthenticated, loading, mustChangePassword } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) return <Navigate to="/login" />;
  if (!mustChangePassword) return <Navigate to="/" />;
  return children;
}

function AppRoutes() {
  const { isAuthenticated, isAdmin, mustChangePassword } = useAuth();
  
  return (
    <Routes>
      <Route 
        path="/login" 
        element={
          isAuthenticated
            ? <Navigate to={mustChangePassword ? '/change-password' : '/'} />
            : <Login />
        }
      />
      <Route
        path="/change-password"
        element={
          <PasswordChangeRoute>
            <ChangePassword />
          </PasswordChangeRoute>
        }
      />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Chat />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin"
        element={
          <ProtectedRoute>
            {isAdmin ? <Admin /> : <Navigate to="/" />}
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to={mustChangePassword ? '/change-password' : '/'} />} />
    </Routes>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
