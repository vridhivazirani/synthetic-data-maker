const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface ColumnSpec {
  name: string;
  data_type: string;
  description?: string;
  unit?: string | null;
  min_value?: number | null;
  max_value?: number | null;
  mean?: number | null;
  std_dev?: number | null;
  categories?: string[] | null;
  category_weights?: number[] | null;
  distribution: string;
  is_nullable: boolean;
  null_ratio: number;
  is_unique: boolean;
  formula?: string | null;
  faker_provider?: string | null;
  regex_pattern?: string | null;
}

export interface DomainConstraint {
  name: string;
  description: string;
  formula: string;
  primary_column: string;
  dependent_columns: string[];
  tolerance: number;
  physical_law: string;
}

export interface UniversalSchema {
  schema_id: string;
  domain: string;
  subdomain: string;
  dataset_name: string;
  description: string;
  target_row_count: number;
  columns: ColumnSpec[];
  constraints: DomainConstraint[];
  generation_mode: string;
  seed?: number | null;
}

export interface DatasetCategory {
  id: string;
  name: string;
  description: string;
  target_entity: string;
  suggested_columns: string[];
}

export interface DomainIntelligence {
  domain: string;
  subdomains: string[];
  detected_intent: string;
  entities: string[];
  suggested_categories: DatasetCategory[];
  confidence_score: number;
  assumptions: string[];
}

export interface OverviewMetrics {
  total_datasets: number;
  total_records: number;
  successful_validations: number;
  failed_validations: number;
  overall_health_avg: number;
  domain_distribution: Record<string, number>;
  recent_activity: Array<{
    id: number;
    timestamp: string;
    action: string;
    domain: string;
    details: string;
    status: string;
  }>;
  generation_history: Array<{
    id: string;
    name: string;
    domain: string;
    records: number;
    columns: number;
    created_at: string;
  }>;
}

export async function fetchOverview(): Promise<OverviewMetrics> {
  const res = await fetch(`${API_BASE}/api/overview`);
  if (!res.ok) throw new Error("Failed to fetch overview metrics");
  return res.json();
}

export async function understandDomain(prompt: string, apiKey?: string): Promise<DomainIntelligence> {
  const res = await fetch(`${API_BASE}/api/understand`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt, api_key: apiKey }),
  });
  if (!res.ok) throw new Error("Failed to detect domain");
  return res.json();
}

export async function planSchema(params: {
  domain: string;
  subdomain?: string;
  category_id?: string;
  prompt?: string;
  target_rows?: number;
  generation_mode?: string;
  seed?: number;
  api_key?: string;
}): Promise<UniversalSchema> {
  const res = await fetch(`${API_BASE}/api/schema/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error("Failed to plan schema");
  return res.json();
}

export async function generateDataset(payload: {
  schema_spec: UniversalSchema;
  target_rows?: number;
  seed?: number;
  generation_mode?: string;
}) {
  const res = await fetch(`${API_BASE}/api/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Generation failed");
  }
  return res.json();
}

export async function listDatasets(domain?: string) {
  const url = domain
    ? `${API_BASE}/api/datasets?domain=${encodeURIComponent(domain)}`
    : `${API_BASE}/api/datasets`;
  const res = await fetch(url);
  if (!res.ok) throw new Error("Failed to list datasets");
  return res.json();
}

export async function getDataset(id: string) {
  const res = await fetch(`${API_BASE}/api/datasets/${id}`);
  if (!res.ok) throw new Error("Failed to get dataset");
  return res.json();
}

export async function deleteDataset(id: string) {
  const res = await fetch(`${API_BASE}/api/datasets/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Failed to delete dataset");
  return res.json();
}

export async function compareDatasets(datasetIdA: string, datasetIdB: string) {
  const res = await fetch(`${API_BASE}/api/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id_a: datasetIdA, dataset_id_b: datasetIdB }),
  });
  if (!res.ok) throw new Error("Failed to compare datasets");
  return res.json();
}

export async function askAssistant(message: string, datasetId?: string, currentSchema?: UniversalSchema) {
  const res = await fetch(`${API_BASE}/api/assistant`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      dataset_id: datasetId,
      current_schema: currentSchema,
    }),
  });
  if (!res.ok) throw new Error("Assistant request failed");
  return res.json();
}

export async function fetchSettings() {
  const res = await fetch(`${API_BASE}/api/settings`);
  if (!res.ok) throw new Error("Failed to fetch settings");
  return res.json();
}

export async function updateSettings(settings: Record<string, any>) {
  const res = await fetch(`${API_BASE}/api/settings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  if (!res.ok) throw new Error("Failed to update settings");
  return res.json();
}

export function getExportUrl(datasetId: string, format: string) {
  return `${API_BASE}/api/datasets/${datasetId}/export?format=${format}`;
}

// Relational Multi-Table
export async function getRelationalDomains() {
  const res = await fetch(`${API_BASE}/api/v1/relational/domains`);
  if (!res.ok) throw new Error("Failed to fetch relational domains");
  return res.json();
}

export async function generateRelationalNetwork(domain: string, baseSize: number = 50) {
  const res = await fetch(`${API_BASE}/api/v1/relational/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ domain, base_size: baseSize }),
  });
  if (!res.ok) throw new Error("Failed to generate relational network");
  return res.json();
}

// Scenario Simulator
export async function getScenarioPresets() {
  const res = await fetch(`${API_BASE}/api/v1/scenarios/presets`);
  if (!res.ok) throw new Error("Failed to fetch scenario presets");
  return res.json();
}

export async function simulateScenario(data: {
  dataset_id?: string;
  records?: any[];
  scenario_name: string;
  scenario_description?: string;
  rules: Array<{ column: string; operation: string; value: number; min_val?: number; max_val?: number }>;
}) {
  const res = await fetch(`${API_BASE}/api/v1/scenarios/simulate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to simulate scenario");
  return res.json();
}

// Data Quality Doctor
export async function diagnoseDataset(datasetId?: string, records?: any[]) {
  const res = await fetch(`${API_BASE}/api/v1/doctor/diagnose`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id: datasetId, records }),
  });
  if (!res.ok) throw new Error("Failed to diagnose dataset");
  return res.json();
}

export async function repairDataset(datasetId?: string, records?: any[]) {
  const res = await fetch(`${API_BASE}/api/v1/doctor/repair`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id: datasetId, records }),
  });
  if (!res.ok) throw new Error("Failed to repair dataset");
  return res.json();
}

// ML Readiness Lab
export async function trainMLModel(data: {
  dataset_id?: string;
  records?: any[];
  target_column: string;
  model_name?: string;
  task_type?: string;
}) {
  const res = await fetch(`${API_BASE}/api/v1/ml-lab/train`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to train ML model");
  return res.json();
}

export async function evaluateFidelity(data: {
  synthetic_dataset_id?: string;
  real_records: any[];
  synthetic_records?: any[];
}) {
  const res = await fetch(`${API_BASE}/api/v1/ml-lab/evaluate-fidelity`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to evaluate fidelity");
  return res.json();
}

// Documentation
export async function fetchDatasetDocs(datasetId: string) {
  const res = await fetch(`${API_BASE}/api/v1/docs/generate/${datasetId}`);
  if (!res.ok) throw new Error("Failed to fetch dataset docs");
  return res.json();
}

// Master Data Ingestion & Autonomous Profiling
export async function uploadDatasetFile(formData: FormData) {
  const res = await fetch(`${API_BASE}/api/datasets/upload`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Upload failed" }));
    throw new Error(err.detail || "Failed to upload dataset file");
  }
  return res.json();
}

export async function profileDataset(datasetId: string) {
  const res = await fetch(`${API_BASE}/api/datasets/${datasetId}/profile`);
  if (!res.ok) throw new Error("Failed to profile dataset");
  return res.json();
}

// Reference Copula Generation & 6-Layer Independent Validation
export async function referenceGenerate(data: {
  reference_dataset_id: string;
  target_rows: number;
  method?: string;
  enforce_physics?: boolean;
  domain?: string;
  target_col?: string;
  dataset_name?: string;
}) {
  const res = await fetch(`${API_BASE}/api/generation/reference-generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Reference generation failed" }));
    throw new Error(err.detail || "Failed to execute reference-based generation");
  }
  return res.json();
}

export async function independentValidate(data: {
  synthetic_dataset_id: string;
  reference_dataset_id?: string;
  domain?: string;
  target_col?: string;
}) {
  const res = await fetch(`${API_BASE}/api/validation/independent-validate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to execute 6-layer independent validation");
  return res.json();
}

export async function feedbackImprove(data: {
  reference_dataset_id: string;
  target_rows: number;
  domain?: string;
  target_col?: string;
  max_iterations?: number;
}) {
  const res = await fetch(`${API_BASE}/api/feedback/improve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to execute feedback improvement loop");
  return res.json();
}
