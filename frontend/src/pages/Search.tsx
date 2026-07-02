import CompaniesExplorer from "@/components/CompaniesExplorer";
import PageHeader from "@/components/layout/PageHeader";

export default function Search() {
  return (
    <>
      <PageHeader title="Search" subtitle="Faceted search across every company field" />
      <CompaniesExplorer advanced />
    </>
  );
}
