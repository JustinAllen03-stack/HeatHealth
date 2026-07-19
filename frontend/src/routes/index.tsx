import { createFileRoute } from "@tanstack/react-router";
import { SideNav } from "@/components/heatcycle/SideNav";
import { Hero } from "@/components/heatcycle/Hero";
import { ProvingGround } from "@/components/heatcycle/ProvingGround";
import { ExploreData } from "@/components/heatcycle/ExploreData";
import { ModelSection } from "@/components/heatcycle/ModelSection";
import { SensorsDetail } from "@/components/heatcycle/SensorsDetail";
import { LimitationsSection } from "@/components/heatcycle/LimitationsSection";
import { GetTheData } from "@/components/heatcycle/GetTheData";

export const Route = createFileRoute("/")({
  component: Index,
});

function Index() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <SideNav />
      <main className="md:pl-64">
        <Hero />
        <ProvingGround />
        <ExploreData />
        <ModelSection />
        <SensorsDetail />
        <LimitationsSection />
        <GetTheData />
      </main>
    </div>
  );
}
