import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import type { Stats } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle, Spinner } from "@/components/ui";
import PageHeader from "@/components/layout/PageHeader";
import { fmtNumber } from "@/lib/utils";

const COLORS = ["#2563eb", "#16a34a", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4"];

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <Card>
      <CardContent className="pt-5">
        <p className="text-xs text-muted-foreground">{label}</p>
        <p className="mt-1 text-2xl font-bold">{value}</p>
      </CardContent>
    </Card>
  );
}

export default function Statistics() {
  const { data, isLoading } = useQuery({ queryKey: ["stats"], queryFn: () => api.get<Stats>("/api/stats") });
  if (isLoading || !data) return <div className="flex h-64 items-center justify-center"><Spinner /></div>;

  return (
    <>
      <PageHeader title="Statistics" subtitle="Aggregate performance and usage" />
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4 xl:grid-cols-6">
        <Metric label="Jobs today" value={fmtNumber(data.jobs_daily)} />
        <Metric label="Jobs this week" value={fmtNumber(data.jobs_weekly)} />
        <Metric label="Jobs this month" value={fmtNumber(data.jobs_monthly)} />
        <Metric label="Companies" value={fmtNumber(data.cards.total_companies)} />
        <Metric label="Success rate" value={`${data.cards.success_rate}%`} />
        <Metric label="Avg duration" value={`${data.avg_duration_seconds}s`} />
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Most searched keywords</CardTitle></CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.top_keywords} layout="vertical" margin={{ left: 40 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#eef" />
                  <XAxis type="number" fontSize={11} />
                  <YAxis type="category" dataKey="keyword" fontSize={11} width={90} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#2563eb" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Proxy usage</CardTitle></CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={[
                      { name: "Proxied", value: data.proxy_usage },
                      { name: "Direct", value: Math.max(0, 100 - data.proxy_usage) },
                    ]}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={55}
                    outerRadius={90}
                    label
                  >
                    {COLORS.slice(0, 2).map((c, i) => <Cell key={i} fill={c} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
