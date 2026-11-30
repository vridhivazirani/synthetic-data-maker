"use client";

import React, { useState } from "react";
import Sidebar, { NavSection } from "@/components/Sidebar";
import OverviewView from "@/components/views/OverviewView";
import GenerationStudioView from "@/components/views/GenerationStudioView";
import RelationalArchitectView from "@/components/views/RelationalArchitectView";
import ScenarioSimulatorView from "@/components/views/ScenarioSimulatorView";
import QualityDoctorView from "@/components/views/QualityDoctorView";
import MLReadinessView from "@/components/views/MLReadinessView";
import EvaluationLabView from "@/components/views/EvaluationLabView";
import SchemaDesignerView from "@/components/views/SchemaDesignerView";
import DataExplorerView from "@/components/views/DataExplorerView";
import ValidationCenterView from "@/components/views/ValidationCenterView";
import DatasetLibraryView from "@/components/views/DatasetLibraryView";
import AssistantView from "@/components/views/AssistantView";
import ComparisonView from "@/components/views/ComparisonView";
import SettingsView from "@/components/views/SettingsView";
import { UniversalSchema, getDataset } from "@/lib/api";

export default function Home() {
  const [currentSection, setCurrentSection] = useState<NavSection>("overview");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  // Global active session state
  const [activeSchema, setActiveSchema] = useState<UniversalSchema | null>(null);
  const [activeDataset, setActiveDataset] = useState<any | null>(null);
  const [activeReport, setActiveReport] = useState<any | null>(null);

  // Handlers for cross-module workflows
  const handleDatasetGenerated = (result: any) => {
    setActiveDataset({
      dataset_id: result.dataset_id,
      dataset_name: result.dataset_name,
      record_count: result.record_count,
      column_count: result.column_count,
      records: result.records,
    });
    setActiveReport(result.validation_report);
    setCurrentSection("explorer");
  };

  const handleOpenDataset = async (datasetId: string) => {
    try {
      const ds = await getDataset(datasetId);
      setActiveDataset(ds);
      if (ds.schema_spec) {
        setActiveSchema(ds.schema_spec as UniversalSchema);
      }
      if (ds.latest_validation_report) {
        setActiveReport(ds.latest_validation_report);
      }
      setCurrentSection("explorer");
    } catch (err) {
      console.error(err);
    }
  };

  const handleOpenValidation = async (datasetId: string) => {
    try {
      const ds = await getDataset(datasetId);
      setActiveDataset(ds);
      if (ds.latest_validation_report) {
        setActiveReport(ds.latest_validation_report);
      }
      setCurrentSection("validation");
    } catch (err) {
      console.error(err);
    }
  };

  const handleApplySchemaPatch = (newSchema: UniversalSchema) => {
    setActiveSchema(newSchema);
    setCurrentSection("schema");
  };

  return (
    <div className="flex min-h-screen bg-black text-white selection:bg-white selection:text-black">
      {/* Sidebar Navigation */}
      <Sidebar
        currentSection={currentSection}
        onSelectSection={(sec) => setCurrentSection(sec)}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
      />

      {/* Main Work Area */}
      <main className="flex-1 overflow-y-auto p-6 md:p-8 min-h-screen">
        {currentSection === "overview" && (
          <OverviewView
            onQuickGenerate={() => setCurrentSection("generate")}
            onOpenDataset={handleOpenDataset}
          />
        )}

        {currentSection === "generate" && (
          <GenerationStudioView
            onDatasetGenerated={handleDatasetGenerated}
            onNavigateToSchema={(schema) => {
              setActiveSchema(schema);
              setCurrentSection("schema");
            }}
          />
        )}

        {currentSection === "relational" && (
          <RelationalArchitectView />
        )}

        {currentSection === "scenarios" && (
          <ScenarioSimulatorView currentDataset={activeDataset} />
        )}

        {currentSection === "doctor" && (
          <QualityDoctorView
            currentDataset={activeDataset}
            onDatasetRepaired={(repaired) => {
              if (activeDataset) {
                setActiveDataset({ ...activeDataset, records: repaired });
              }
            }}
          />
        )}

        {currentSection === "ml_lab" && (
          <MLReadinessView currentDataset={activeDataset} />
        )}

        {currentSection === "evaluation" && (
          <EvaluationLabView currentDataset={activeDataset} />
        )}

        {currentSection === "schema" && (
          <SchemaDesignerView
            schema={activeSchema}
            onDatasetGenerated={handleDatasetGenerated}
          />
        )}

        {currentSection === "explorer" && (
          <DataExplorerView
            dataset={activeDataset}
            onNavigateToValidation={() => setCurrentSection("validation")}
          />
        )}

        {currentSection === "validation" && (
          <ValidationCenterView report={activeReport} />
        )}

        {currentSection === "library" && (
          <DatasetLibraryView
            onOpenDataset={handleOpenDataset}
            onOpenValidation={handleOpenValidation}
          />
        )}

        {currentSection === "assistant" && (
          <AssistantView
            activeDatasetId={activeDataset?.id || activeDataset?.dataset_id}
            activeSchema={activeSchema}
            onApplySchemaPatch={handleApplySchemaPatch}
          />
        )}

        {currentSection === "comparison" && <ComparisonView />}

        {currentSection === "settings" && <SettingsView />}
      </main>
    </div>
  );
}
