// GeoJSON-ответы бэкенда описаны в схеме как произвольный объект, поэтому типы здесь.

export type Role = "citizen" | "agency" | "admin";

export interface IncidentProperties {
  category: string;
  category_label: string;
  title: string;
  description: string;
  status: string;
  status_label: string;
  severity: number;
  visibility: string;
  report_count: number;
  confidence: number;
  public_radius_m: number;
  occurred_at: string;
  updated_at: string;
}

export interface IncidentFeature {
  type: "Feature";
  id: string;
  geometry: { type: "Point"; coordinates: [number, number] }; // [lon, lat]
  properties: IncidentProperties;
}

export interface FeatureCollection {
  type: "FeatureCollection";
  features: IncidentFeature[];
}

export interface AgencyStats {
  new: number;
  in_progress: number;
  resolved: number;
  total: number;
  overdue: number;
}
