import CompaniesExplorer from "@/components/CompaniesExplorer";
import PageHeader from "@/components/layout/PageHeader";

export default function Results() {
  return (
    <>
      <PageHeader title="Results" subtitle="Browse and export collected business listings" />
      <CompaniesExplorer />
    </>
  );
}
