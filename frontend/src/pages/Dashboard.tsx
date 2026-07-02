import { useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Building2, CalendarClock, Loader2, XCircle, Percent, Globe, type LucideIcon } from "lucide-react";
import { api } from "@/lib/api";
import type { Stats } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle, Spinner } from "@/components/ui";
import PageHeader from "@/components/layout/PageHeader";
import { fmtNumber } from "@/lib/utils";

function StatCard({ title, value, icon: Icon }: { title: string; value: string; icon: LucideIcon }) {
  return (
    <Card>
      <CardContent className="flex items-center justify-between pt-5">
        <div>
          <p className="text-xs text-muted-foreground">{title}</p>
          <p className="mt-1 text-2xl font-bold">{value}</p>
        </div>
        <Icon size={28} className="text-primary/60" />
      </CardContent>
    </Card>
  );
}

function ChartCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            {children as React.ReactElement}
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}

export default function Dashboard() {
  const { data, isLoading } = useQuery({
    queryKey: ["stats"],
    queryFn: () => api.get<Stats>("/api/stats"),
    refetchInterval: 15000,
  });

  if (isLoading || !data)
    return (
      <div className="flex h-64 items-center justify-center">
        <Spinner />
      </div>
    );

  const c = data.cards;
  return (
    <>
      <PageHeader title="Dashboard" subtitle="Overview of scraping activity" />

      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        <StatCard title="Total Companies" value={fmtNumber(c.total_companies)} icon={Building2} />
        <StatCard title="Today's Scrapes" value={fmtNumber(c.today_scrapes)} icon={CalendarClock} />
        <StatCard title="Running Jobs" value={fmtNumber(c.running_jobs)} icon={Loader2} />
        <StatCard title="Failed Jobs" value={fmtNumber(c.failed_jobs)} icon={XCircle} />
        <StatCard title="Success Rate" value={`${c.success_rate}%`} icon={Percent} />
        <StatCard title="Proxy Status" value={c.proxy_status} icon={Globe} />
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <ChartCard title="Companies per day">
          <AreaChart data={data.companies_per_day}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eef" />
            <XAxis dataKey="date" fontSize={11} />
            <YAxis fontSize={11} />
            <Tooltip />
            <Area type="monotone" dataKey="value" stroke="#2563eb" fill="#93c5fd" />
          </AreaChart>
        </ChartCard>
        <ChartCard title="Jobs per day">
          <BarChart data={data.jobs_per_day}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eef" />
            <XAxis dataKey="date" fontSize={11} />
            <YAxis fontSize={11} />
            <Tooltip />
            <Bar dataKey="value" fill="#2563eb" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ChartCard>
        <ChartCard title="Success rate (%)">
          <LineChart data={data.success_rate_per_day}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eef" />
            <XAxis dataKey="date" fontSize={11} />
            <YAxis fontSize={11} domain={[0, 100]} />
            <Tooltip />
            <Line type="monotone" dataKey="value" stroke="#16a34a" strokeWidth={2} dot={false} />
          </LineChart>
        </ChartCard>
        <ChartCard title="Avg response time (s)">
          <LineChart data={data.response_time_per_day}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eef" />
            <XAxis dataKey="date" fontSize={11} />
            <YAxis fontSize={11} />
            <Tooltip />
            <Line type="monotone" dataKey="value" stroke="#f59e0b" strokeWidth={2} dot={false} />
          </LineChart>
        </ChartCard>
      </div>
    </>
  );
}
