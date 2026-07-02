import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, MapPin } from "lucide-react";
import { api } from "@/lib/api";
import type { CompanyDetail as Company } from "@/lib/types";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Spinner } from "@/components/ui";
import { fmtDate } from "@/lib/utils";

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="text-sm">{children ?? "—"}</p>
    </div>
  );
}

export default function CompanyDetail() {
  const { id } = useParams();
  const { data, isLoading } = useQuery({
    queryKey: ["company", id],
    queryFn: () => api.get<Company>(`/api/companies/${id}`),
  });

  if (isLoading || !data)
    return <div className="flex h-64 items-center justify-center"><Spinner /></div>;

  return (
    <>
      <Link to="/results" className="mb-4 inline-flex items-center gap-1 text-sm text-primary">
        <ArrowLeft size={15} /> Back to results
      </Link>
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">{data.name}</h1>
          <p className="text-sm text-muted-foreground">{data.category}</p>
        </div>
        {data.gmaps_url && (
          <a href={data.gmaps_url} target="_blank" rel="noreferrer">
            <Button variant="outline" size="sm"><MapPin size={14} /> Google Maps</Button>
          </a>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader><CardTitle>Details</CardTitle></CardHeader>
          <CardContent className="grid grid-cols-2 gap-4">
            <Field label="Address">{data.address}</Field>
            <Field label="Coordinates">
              {data.latitude && data.longitude ? `${data.latitude}, ${data.longitude}` : "—"}
            </Field>
            <Field label="Website">
              {data.website ? (
                <a href={data.website} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-primary">
                  {data.website} <ExternalLink size={12} />
                </a>
              ) : "—"}
            </Field>
            <Field label="Emails">{data.emails?.join(", ")}</Field>
            <Field label="Phones">{data.phones?.join(", ")}</Field>
            <Field label="Rating">
              {data.rating ? `${data.rating} (${data.reviews ?? 0} reviews)` : "—"}
            </Field>
            <Field label="City / Country">{[data.city, data.country].filter(Boolean).join(", ")}</Field>
            <Field label="Source"><Badge value={data.source} /></Field>
            <Field label="First seen">{fmtDate(data.first_seen)}</Field>
            <Field label="Last seen">{fmtDate(data.last_seen)}</Field>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Opening hours</CardTitle></CardHeader>
          <CardContent>
            {data.opening_hours && Object.keys(data.opening_hours).length ? (
              <table className="w-full text-sm">
                <tbody>
                  {Object.entries(data.opening_hours).map(([day, val]) => (
                    <tr key={day}><td className="py-1 pr-3 text-muted-foreground">{day}</td><td>{val}</td></tr>
                  ))}
                </tbody>
              </table>
            ) : <p className="text-sm text-muted-foreground">Not available</p>}
          </CardContent>
        </Card>
      </div>

      <Card className="mt-4">
        <CardHeader><CardTitle>Raw JSON</CardTitle></CardHeader>
        <CardContent>
          <pre className="max-h-96 overflow-auto rounded-md bg-slate-950 p-4 text-xs text-slate-100">
            {JSON.stringify(data.raw ?? {}, null, 2)}
          </pre>
        </CardContent>
      </Card>
    </>
  );
}
