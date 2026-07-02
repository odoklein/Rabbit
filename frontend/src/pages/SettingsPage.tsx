import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { Save } from "lucide-react";
import { api } from "@/lib/api";
import type { Settings } from "@/lib/types";
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Label, Select, Spinner, Checkbox } from "@/components/ui";
import PageHeader from "@/components/layout/PageHeader";

export default function SettingsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["settings"], queryFn: () => api.get<Settings>("/api/settings") });
  const { register, handleSubmit, reset } = useForm<Settings>();

  useEffect(() => { if (data) reset(data); }, [data, reset]);

  const save = useMutation({
    mutationFn: (v: Settings) => api.put<Settings>("/api/settings", v),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["settings"] }),
  });

  if (isLoading || !data) return <div className="flex h-64 items-center justify-center"><Spinner /></div>;

  return (
    <>
      <PageHeader title="Settings" subtitle="Scraper defaults applied to new jobs" />
      <Card className="max-w-3xl">
        <CardHeader><CardTitle>Scraper configuration</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit((v) => save.mutate({ ...v, concurrency: Number(v.concurrency), timeout: Number(v.timeout), retries: Number(v.retries), google_delay: Number(v.google_delay), workers: Number(v.workers) }))} className="grid grid-cols-2 gap-4">
            <div><Label>Concurrency</Label><Input type="number" {...register("concurrency")} /></div>
            <div><Label>Timeout (s)</Label><Input type="number" {...register("timeout")} /></div>
            <div><Label>Retries</Label><Input type="number" {...register("retries")} /></div>
            <div><Label>Google delay (s)</Label><Input type="number" step="0.1" {...register("google_delay")} /></div>
            <div><Label>Workers</Label><Input type="number" {...register("workers")} /></div>
            <div>
              <Label>Export format</Label>
              <Select {...register("export_format")}>
                <option value="csv">CSV</option>
                <option value="xlsx">Excel</option>
                <option value="json">JSON</option>
              </Select>
            </div>
            <div className="col-span-2"><Label>Proxy URL (comma-separated for rotation pool)</Label><Input placeholder="http://user:pass@host:port" {...register("proxy_url")} /></div>
            <div className="col-span-2"><Label>User agent</Label><Input {...register("user_agent")} /></div>
            <label className="flex items-center gap-2 text-sm"><Checkbox {...register("proxy_rotation")} /> Proxy rotation</label>
            <label className="flex items-center gap-2 text-sm"><Checkbox {...register("playwright_headless")} /> Playwright headless</label>
            <div className="col-span-2">
              <Button type="submit" disabled={save.isPending}><Save size={15} /> {save.isPending ? "Saving…" : "Save settings"}</Button>
              {save.isSuccess && <span className="ml-3 text-xs text-success">Saved</span>}
            </div>
          </form>
        </CardContent>
      </Card>
    </>
  );
}
