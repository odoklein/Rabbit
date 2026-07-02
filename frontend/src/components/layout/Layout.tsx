import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Briefcase,
  Table2,
  Search,
  BarChart3,
  Settings,
  Users,
  ScrollText,
  LogOut,
  Rabbit,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/lib/auth";
import type { Role } from "@/lib/types";
import { cn } from "@/lib/utils";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  min: Role;
}

const NAV: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, min: "viewer" },
  { to: "/jobs", label: "Jobs", icon: Briefcase, min: "operator" },
  { to: "/results", label: "Results", icon: Table2, min: "viewer" },
  { to: "/search", label: "Search", icon: Search, min: "viewer" },
  { to: "/stats", label: "Statistics", icon: BarChart3, min: "viewer" },
  { to: "/logs", label: "Logs", icon: ScrollText, min: "viewer" },
  { to: "/settings", label: "Settings", icon: Settings, min: "admin" },
  { to: "/users", label: "Users", icon: Users, min: "admin" },
];

const RANK: Record<Role, number> = { viewer: 0, operator: 1, admin: 2 };

export default function Layout() {
  const { me, logout } = useAuth();
  const navigate = useNavigate();
  const role = me?.role ?? "viewer";

  return (
    <div className="flex h-full">
      <aside className="flex w-60 shrink-0 flex-col border-r border-border bg-white">
        <div className="flex items-center gap-2 px-5 py-4">
          <Rabbit className="text-primary" />
          <span className="text-lg font-bold">Rabbit</span>
        </div>
        <nav className="flex-1 space-y-1 px-3">
          {NAV.filter((n) => RANK[role] >= RANK[n.min]).map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition",
                  isActive ? "bg-primary text-primary-foreground" : "text-foreground hover:bg-muted",
                )
              }
            >
              <n.icon size={18} />
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-border p-3">
          <div className="mb-2 px-2 text-xs text-muted-foreground">
            {me?.email}
            <div className="capitalize">{role}</div>
          </div>
          <button
            onClick={() => {
              logout();
              navigate("/login");
            }}
            className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm hover:bg-muted"
          >
            <LogOut size={16} /> Sign out
          </button>
        </div>
      </aside>

      <main className="flex-1 overflow-auto">
        <div className="mx-auto max-w-7xl p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
