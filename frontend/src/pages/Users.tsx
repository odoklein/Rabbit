import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { UserPlus, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import type { Role, User } from "@/lib/types";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Label, Select, Spinner } from "@/components/ui";
import PageHeader from "@/components/layout/PageHeader";
import { fmtDate } from "@/lib/utils";

interface NewUser { email: string; password: string; role: Role }

export default function Users() {
  const qc = useQueryClient();
  const { register, handleSubmit, reset } = useForm<NewUser>({ defaultValues: { role: "viewer" } });
  const users = useQuery({ queryKey: ["users"], queryFn: () => api.get<User[]>("/api/users") });

  const create = useMutation({
    mutationFn: (v: NewUser) => api.post<User>("/api/users", v),
    onSuccess: () => { reset(); qc.invalidateQueries({ queryKey: ["users"] }); },
  });
  const changeRole = useMutation({
    mutationFn: ({ id, role }: { id: number; role: Role }) => api.put(`/api/users/${id}`, { role }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["users"] }),
  });
  const remove = useMutation({
    mutationFn: (id: number) => api.del(`/api/users/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["users"] }),
  });

  return (
    <>
      <PageHeader title="Users" subtitle="Manage access and roles" />
      <Card className="mb-6 max-w-2xl">
        <CardHeader><CardTitle>Add user</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit((v) => create.mutate(v))} className="grid grid-cols-4 gap-3">
            <div className="col-span-2"><Label>Email</Label><Input type="email" {...register("email", { required: true })} /></div>
            <div><Label>Password</Label><Input type="password" {...register("password", { required: true })} /></div>
            <div>
              <Label>Role</Label>
              <Select {...register("role")}>
                <option value="viewer">Viewer</option>
                <option value="operator">Operator</option>
                <option value="admin">Admin</option>
              </Select>
            </div>
            <div className="col-span-4">
              <Button type="submit" disabled={create.isPending}><UserPlus size={15} /> Add user</Button>
              {create.isError && <span className="ml-3 text-xs text-destructive">{(create.error as Error).message}</span>}
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="pt-4">
          {users.isLoading ? <div className="flex justify-center py-8"><Spinner /></div> : (
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-muted-foreground">
                <tr className="border-b border-border">
                  <th className="py-2 pr-3">Email</th><th className="py-2 pr-3">Role</th>
                  <th className="py-2 pr-3">Active</th><th className="py-2 pr-3">Last login</th><th></th>
                </tr>
              </thead>
              <tbody>
                {users.data?.map((u) => (
                  <tr key={u.id} className="border-b border-border/60">
                    <td className="py-2 pr-3 font-medium">{u.email}</td>
                    <td className="py-2 pr-3">
                      <Select className="w-32" value={u.role} onChange={(e) => changeRole.mutate({ id: u.id, role: e.target.value as Role })}>
                        <option value="viewer">Viewer</option>
                        <option value="operator">Operator</option>
                        <option value="admin">Admin</option>
                      </Select>
                    </td>
                    <td className="py-2 pr-3"><Badge value={u.is_active ? "done" : "failed"} /></td>
                    <td className="py-2 pr-3 text-xs text-muted-foreground">{fmtDate(u.last_login)}</td>
                    <td className="py-2 pr-3">
                      <Button size="icon" variant="ghost" onClick={() => remove.mutate(u.id)}>
                        <Trash2 size={15} className="text-destructive" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </>
  );
}
