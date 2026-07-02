import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  flexRender,
  getCoreRowModel,
  useReactTable,
  type ColumnDef,
  type RowSelectionState,
  type VisibilityState,
} from "@tanstack/react-table";
import { ChevronDown, Download, Trash2, ExternalLink, Columns3, Search as SearchIcon } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "@/lib/api";
import type { Company, Page } from "@/lib/types";
import { Badge, Button, Card, CardContent, Checkbox, Input, Select, Spinner } from "@/components/ui";
import { fmtDate } from "@/lib/utils";

export interface Filters {
  search?: string;
  country?: string;
  city?: string;
  keyword?: string;
  category?: string;
  has_phone?: boolean;
  has_website?: boolean;
  has_email?: boolean;
  rating_min?: string;
  reviews_min?: string;
  date_from?: string;
  date_to?: string;
  sort?: string;
  order?: "asc" | "desc";
}

function toQuery(f: Filters, page: number, pageSize: number): string {
  const p = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
  Object.entries(f).forEach(([k, v]) => {
    if (v !== undefined && v !== "" && v !== false) p.set(k, String(v));
  });
  return p.toString();
}

export default function CompaniesExplorer({ advanced = false }: { advanced?: boolean }) {
  const qc = useQueryClient();
  const [filters, setFilters] = useState<Filters>({ order: "desc", sort: "last_seen" });
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [rowSelection, setRowSelection] = useState<RowSelectionState>({});
  const [visibility, setVisibility] = useState<VisibilityState>({ latitude: false, longitude: false });
  const [showCols, setShowCols] = useState(false);

  const query = useQuery({
    queryKey: ["companies", filters, page, pageSize],
    queryFn: () => api.get<Page<Company>>(`/api/results?${toQuery(filters, page, pageSize)}`),
  });

  const del = useMutation({
    mutationFn: (ids: number[]) => api.post("/api/results/bulk-delete", ids),
    onSuccess: () => {
      setRowSelection({});
      qc.invalidateQueries({ queryKey: ["companies"] });
    },
  });

  const columns = useMemo<ColumnDef<Company>[]>(
    () => [
      {
        id: "select",
        header: ({ table }) => (
          <Checkbox
            checked={table.getIsAllRowsSelected()}
            onChange={table.getToggleAllRowsSelectedHandler()}
          />
        ),
        cell: ({ row }) => (
          <Checkbox checked={row.getIsSelected()} onChange={row.getToggleSelectedHandler()} />
        ),
      },
      { accessorKey: "name", header: "Business Name", cell: (c) => <span className="font-medium">{c.getValue() as string}</span> },
      { accessorKey: "category", header: "Category" },
      {
        accessorKey: "website",
        header: "Website",
        cell: (c) => {
          const w = c.getValue() as string | null;
          return w ? (
            <a href={w} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-primary">
              link <ExternalLink size={12} />
            </a>
          ) : "—";
        },
      },
      { id: "phone", header: "Phone", accessorFn: (r) => r.phones?.[0] ?? "—" },
      { id: "email", header: "Email", accessorFn: (r) => r.emails?.[0] ?? "—" },
      { accessorKey: "address", header: "Address" },
      { accessorKey: "city", header: "City" },
      { accessorKey: "country", header: "Country" },
      { accessorKey: "rating", header: "Rating", cell: (c) => (c.getValue() as number) ?? "—" },
      { accessorKey: "reviews", header: "Reviews", cell: (c) => (c.getValue() as number) ?? "—" },
      { accessorKey: "latitude", header: "Latitude" },
      { accessorKey: "longitude", header: "Longitude" },
      { accessorKey: "source", header: "Source", cell: (c) => <Badge value={c.getValue() as string} /> },
      { accessorKey: "last_seen", header: "Date", cell: (c) => <span className="text-xs">{fmtDate(c.getValue() as string)}</span> },
      {
        id: "open",
        header: "",
        cell: ({ row }) => (
          <Link to={`/companies/${row.original.id}`} className="text-primary">
            <ExternalLink size={15} />
          </Link>
        ),
      },
    ],
    [],
  );

  const table = useReactTable({
    data: query.data?.items ?? [],
    columns,
    state: { columnVisibility: visibility, rowSelection },
    onColumnVisibilityChange: setVisibility,
    onRowSelectionChange: setRowSelection,
    getRowId: (r) => String(r.id),
    enableRowSelection: true,
    getCoreRowModel: getCoreRowModel(),
    manualPagination: true,
  });

  // sync tanstack selection into our id map
  const selectedIds = table.getSelectedRowModel().rows.map((r) => r.original.id);

  async function exportAs(format: "csv" | "xlsx" | "json") {
    const blob = await api.download("/api/export", { format, filters });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `rabbit-companies.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function update<K extends keyof Filters>(key: K, value: Filters[K]) {
    setPage(1);
    setFilters((f) => ({ ...f, [key]: value }));
  }

  return (
    <Card>
      <CardContent className="pt-4">
        {/* Filter bar */}
        <div className="mb-3 flex flex-wrap items-end gap-2">
          <div className="relative">
            <SearchIcon size={14} className="absolute left-2 top-2.5 text-muted-foreground" />
            <Input
              className="w-64 pl-7"
              placeholder="Global search…"
              value={filters.search ?? ""}
              onChange={(e) => update("search", e.target.value)}
            />
          </div>
          {advanced && (
            <>
              <Input className="w-32" placeholder="Country" value={filters.country ?? ""} onChange={(e) => update("country", e.target.value)} />
              <Input className="w-32" placeholder="City" value={filters.city ?? ""} onChange={(e) => update("city", e.target.value)} />
              <Input className="w-32" placeholder="Keyword" value={filters.keyword ?? ""} onChange={(e) => update("keyword", e.target.value)} />
              <Input className="w-32" placeholder="Category" value={filters.category ?? ""} onChange={(e) => update("category", e.target.value)} />
              <Input className="w-24" type="number" placeholder="Min ★" value={filters.rating_min ?? ""} onChange={(e) => update("rating_min", e.target.value)} />
              <Input className="w-28" type="number" placeholder="Min reviews" value={filters.reviews_min ?? ""} onChange={(e) => update("reviews_min", e.target.value)} />
            </>
          )}
          <label className="flex items-center gap-1 text-xs">
            <Checkbox checked={!!filters.has_phone} onChange={(e) => update("has_phone", e.target.checked)} /> Phone
          </label>
          <label className="flex items-center gap-1 text-xs">
            <Checkbox checked={!!filters.has_website} onChange={(e) => update("has_website", e.target.checked)} /> Website
          </label>
          <label className="flex items-center gap-1 text-xs">
            <Checkbox checked={!!filters.has_email} onChange={(e) => update("has_email", e.target.checked)} /> Email
          </label>

          <div className="ml-auto flex items-center gap-2">
            <div className="relative">
              <Button size="sm" variant="outline" onClick={() => setShowCols((s) => !s)}>
                <Columns3 size={14} /> Columns <ChevronDown size={14} />
              </Button>
              {showCols && (
                <div className="absolute right-0 z-10 mt-1 w-48 rounded-md border border-border bg-white p-2 shadow-lg">
                  {table.getAllLeafColumns().filter((c) => c.id !== "select" && c.id !== "open").map((col) => (
                    <label key={col.id} className="flex items-center gap-2 px-1 py-1 text-xs">
                      <Checkbox checked={col.getIsVisible()} onChange={col.getToggleVisibilityHandler()} />
                      {col.id}
                    </label>
                  ))}
                </div>
              )}
            </div>
            <Button size="sm" variant="outline" onClick={() => exportAs("csv")}><Download size={14} /> CSV</Button>
            <Button size="sm" variant="outline" onClick={() => exportAs("xlsx")}><Download size={14} /> Excel</Button>
            <Button size="sm" variant="outline" onClick={() => exportAs("json")}><Download size={14} /> JSON</Button>
            {selectedIds.length > 0 && (
              <Button size="sm" variant="destructive" onClick={() => del.mutate(selectedIds)}>
                <Trash2 size={14} /> Delete ({selectedIds.length})
              </Button>
            )}
          </div>
        </div>

        {/* Table */}
        {query.isLoading ? (
          <div className="flex justify-center py-10"><Spinner /></div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-muted-foreground">
                {table.getHeaderGroups().map((hg) => (
                  <tr key={hg.id} className="border-b border-border">
                    {hg.headers.map((h) => {
                      const canSort = ["name", "rating", "reviews", "city", "country", "category", "last_seen"].includes(h.column.id);
                      return (
                        <th
                          key={h.id}
                          className={`py-2 pr-3 ${canSort ? "cursor-pointer select-none" : ""}`}
                          onClick={canSort ? () => {
                            const asc = filters.sort === h.column.id && filters.order === "asc";
                            setFilters((f) => ({ ...f, sort: h.column.id, order: asc ? "desc" : "asc" }));
                          } : undefined}
                        >
                          {flexRender(h.column.columnDef.header, h.getContext())}
                          {filters.sort === h.column.id ? (filters.order === "asc" ? " ▲" : " ▼") : ""}
                        </th>
                      );
                    })}
                  </tr>
                ))}
              </thead>
              <tbody>
                {table.getRowModel().rows.map((row) => (
                  <tr key={row.id} className="border-b border-border/60 hover:bg-muted/40">
                    {row.getVisibleCells().map((cell) => (
                      <td key={cell.id} className="py-2 pr-3">
                        {flexRender(cell.column.columnDef.cell, cell.getContext())}
                      </td>
                    ))}
                  </tr>
                ))}
                {table.getRowModel().rows.length === 0 && (
                  <tr>
                    <td colSpan={columns.length} className="py-10 text-center text-muted-foreground">
                      No companies match these filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        <div className="mt-3 flex items-center justify-between text-xs text-muted-foreground">
          <div>
            {query.data ? `${query.data.total.toLocaleString()} companies` : ""}
            <Select
              className="ml-3 inline-block w-20"
              value={pageSize}
              onChange={(e) => { setPageSize(Number(e.target.value)); setPage(1); }}
            >
              {[25, 50, 100, 200].map((n) => <option key={n} value={n}>{n}</option>)}
            </Select>
          </div>
          <div className="flex items-center gap-2">
            <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Prev</Button>
            <span>Page {page} / {query.data?.pages ?? 1}</span>
            <Button size="sm" variant="outline" disabled={page >= (query.data?.pages ?? 1)} onClick={() => setPage((p) => p + 1)}>Next</Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
