import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { Play, Pause, RotateCw, Square, Copy, Trash2, Plus } from "lucide-react";
import { api } from "@/lib/api";
import type { Job, Page } from "@/lib/types";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Select,
  Spinner,
} from "@/components/ui";
import PageHeader from "@/components/layout/PageHeader";
import { fmtDate } from "@/lib/utils";

interface JobForm {
  keyword: string;
  location: string;
  language: string;
  country: string;
  max_results: number;
  proxy: string;
  concurrency: number;
  timeout: number;
}

export default function Jobs() {
  const qc = useQueryClient();
  const { register, handleSubmit, reset } = useForm<JobForm>({
    defaultValues: {
      language: "en",
      country: "us",
      max_results: 100,
      concurrency: 4,
      timeout: 60,
      proxy: "",
    },
  });

  const jobs = useQuery({
    queryKey: ["jobs"],
    queryFn: () => api.get<Page<Job>>("/api/jobs?page_size=100"),
    refetchInterval: 5000,
  });

  const create = useMutation({
    mutationFn: (body: JobForm) =>
      api.post<Job>("/api/jobs", { ...body, proxy: body.proxy || null }),
    onSuccess: () => {
      reset();
      qc.invalidateQueries({ queryKey: ["jobs"] });
    },
  });

  const action = useMutation({
    mutationFn: ({ id, verb }: { id: number; verb: string }) =>
      verb === "delete"
        ? api.del(`/api/jobs/${id}`)
        : api.post(`/api/jobs/${id}/${verb}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["jobs"] }),
  });

  return (
    <>
      <PageHeader title="Jobs" subtitle="Launch and manage scraping jobs" />

      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Create job</CardTitle>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={handleSubmit((v) => create.mutate(v))}
            className="grid grid-cols-2 gap-3 md:grid-cols-4"
          >
            <div className="col-span-2">
              <Label>Keyword</Label>
              <Input placeholder="coffee shops" {...register("keyword", { required: true })} />
            </div>
            <div className="col-span-2">
              <Label>Location</Label>
              <Input placeholder="Berlin" {...register("location", { required: true })} />
            </div>
            <div>
              <Label>Language</Label>
              <Input {...register("language")} />
            </div>
            <div>
              <Label>Country</Label>
              <Input {...register("country")} />
            </div>
            <div>
              <Label>Max results</Label>
              <Input type="number" {...register("max_results", { valueAsNumber: true })} />
            </div>
            <div>
              <Label>Concurrency</Label>
              <Input type="number" {...register("concurrency", { valueAsNumber: true })} />
            </div>
            <div>
              <Label>Timeout (s)</Label>
              <Input type="number" {...register("timeout", { valueAsNumber: true })} />
            </div>
            <div className="col-span-3">
              <Label>Proxy (optional, overrides global)</Label>
              <Input placeholder="http://user:pass@host:port" {...register("proxy")} />
            </div>
            <div className="flex items-end">
              <Button type="submit" className="w-full" disabled={create.isPending}>
                <Plus size={16} /> {create.isPending ? "Starting…" : "Start job"}
              </Button>
            </div>
          </form>
          {create.isError && (
            <p className="mt-2 text-xs text-destructive">
              {(create.error as Error).message}
            </p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardContent className="pt-4">
          {jobs.isLoading ? (
            <div className="flex justify-center py-8">
              <Spinner />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-muted-foreground">
                  <tr className="border-b border-border">
                    <th className="py-2 pr-3">#</th>
                    <th className="py-2 pr-3">Keyword</th>
                    <th className="py-2 pr-3">Location</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2 pr-3">Scraped</th>
                    <th className="py-2 pr-3">New</th>
                    <th className="py-2 pr-3">Created</th>
                    <th className="py-2 pr-3">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {jobs.data?.items.map((j) => (
                    <tr key={j.id} className="border-b border-border/60 hover:bg-muted/40">
                      <td className="py-2 pr-3 text-muted-foreground">{j.id}</td>
                      <td className="py-2 pr-3 font-medium">{j.keyword}</td>
                      <td className="py-2 pr-3">{j.location}</td>
                      <td className="py-2 pr-3">
                        <Badge value={j.status} />
                      </td>
                      <td className="py-2 pr-3">{j.items_scraped}</td>
                      <td className="py-2 pr-3">{j.items_new}</td>
                      <td className="py-2 pr-3 text-xs text-muted-foreground">{fmtDate(j.created_at)}</td>
                      <td className="py-2 pr-3">
                        <div className="flex gap-1">
                          <Button size="icon" variant="ghost" title="Start/Resume"
                            onClick={() => action.mutate({ id: j.id, verb: j.status === "paused" ? "resume" : "start" })}>
                            <Play size={15} />
                          </Button>
                          <Button size="icon" variant="ghost" title="Pause"
                            onClick={() => action.mutate({ id: j.id, verb: "pause" })}>
                            <Pause size={15} />
                          </Button>
                          <Button size="icon" variant="ghost" title="Cancel"
                            onClick={() => action.mutate({ id: j.id, verb: "cancel" })}>
                            <Square size={15} />
                          </Button>
                          <Button size="icon" variant="ghost" title="Duplicate"
                            onClick={() => action.mutate({ id: j.id, verb: "duplicate" })}>
                            <Copy size={15} />
                          </Button>
                          <Button size="icon" variant="ghost" title="Retry"
                            onClick={() => action.mutate({ id: j.id, verb: "start" })}>
                            <RotateCw size={15} />
                          </Button>
                          <Button size="icon" variant="ghost" title="Delete"
                            onClick={() => action.mutate({ id: j.id, verb: "delete" })}>
                            <Trash2 size={15} className="text-destructive" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                  {jobs.data?.items.length === 0 && (
                    <tr>
                      <td colSpan={8} className="py-8 text-center text-muted-foreground">
                        No jobs yet — create one above.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </>
  );
}
