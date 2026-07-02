import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { LogEntry, Page } from "@/lib/types";
import { Badge, Card, CardContent, Select, Spinner } from "@/components/ui";
import PageHeader from "@/components/layout/PageHeader";
import { fmtDate } from "@/lib/utils";

export default function Logs() {
  const [level, setLevel] = useState("");
  const [source, setSource] = useState("");
  const { data, isLoading } = useQuery({
    queryKey: ["logs", level, source],
    queryFn: () => {
      const p = new URLSearchParams({ page_size: "200" });
      if (level) p.set("level", level);
      if (source) p.set("source", source);
      return api.get<Page<LogEntry>>(`/api/logs?${p.toString()}`);
    },
    refetchInterval: 8000,
  });

  return (
    <>
      <PageHeader title="Logs" subtitle="Backend and scraper events" />
      <div className="mb-3 flex gap-2">
        <Select className="w-40" value={level} onChange={(e) => setLevel(e.target.value)}>
          <option value="">All levels</option>
          <option value="info">Info</option>
          <option value="warning">Warning</option>
          <option value="error">Error</option>
          <option value="debug">Debug</option>
        </Select>
        <Select className="w-40" value={source} onChange={(e) => setSource(e.target.value)}>
          <option value="">All sources</option>
          <option value="backend">Backend</option>
          <option value="scraper">Scraper</option>
        </Select>
      </div>
      <Card>
        <CardContent className="pt-4">
          {isLoading ? <div className="flex justify-center py-8"><Spinner /></div> : (
            <div className="max-h-[70vh] overflow-auto font-mono text-xs">
              {data?.items.map((l) => (
                <div key={l.id} className="flex gap-3 border-b border-border/50 py-1.5">
                  <span className="w-40 shrink-0 text-muted-foreground">{fmtDate(l.created_at)}</span>
                  <Badge value={l.level} className="h-5 shrink-0" />
                  <span className="w-16 shrink-0 text-muted-foreground">{l.source}</span>
                  <span className="whitespace-pre-wrap">{l.message}</span>
                </div>
              ))}
              {data?.items.length === 0 && <p className="py-8 text-center text-muted-foreground">No logs.</p>}
            </div>
          )}
        </CardContent>
      </Card>
    </>
  );
}
