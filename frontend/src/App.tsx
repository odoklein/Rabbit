import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "@/lib/auth";
import { Spinner } from "@/components/ui";
import Layout from "@/components/layout/Layout";
import Login from "@/pages/Login";
import Dashboard from "@/pages/Dashboard";
import Jobs from "@/pages/Jobs";
import Results from "@/pages/Results";
import Search from "@/pages/Search";
import CompanyDetail from "@/pages/CompanyDetail";
import Statistics from "@/pages/Statistics";
import SettingsPage from "@/pages/SettingsPage";
import Users from "@/pages/Users";
import Logs from "@/pages/Logs";
import type { Role } from "@/lib/types";

function Protected({ children, min }: { children: React.ReactNode; min?: Role }) {
  const { me, loading } = useAuth();
  const rank: Record<Role, number> = { viewer: 0, operator: 1, admin: 2 };
  if (loading) return <div className="flex h-full items-center justify-center"><Spinner /></div>;
  if (!me) return <Navigate to="/login" replace />;
  if (min && rank[me.role] < rank[min]) return <Navigate to="/" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route path="/" element={<Dashboard />} />
        <Route path="/jobs" element={<Protected min="operator"><Jobs /></Protected>} />
        <Route path="/results" element={<Results />} />
        <Route path="/search" element={<Search />} />
        <Route path="/companies/:id" element={<CompanyDetail />} />
        <Route path="/stats" element={<Statistics />} />
        <Route path="/logs" element={<Logs />} />
        <Route path="/settings" element={<Protected min="admin"><SettingsPage /></Protected>} />
        <Route path="/users" element={<Protected min="admin"><Users /></Protected>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
