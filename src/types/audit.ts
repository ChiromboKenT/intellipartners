// src/types/audit.ts
export interface RoiSnapshot {
  caseRoute?: string;
  workflowType: string;
  monthlyTransactions: number;
  minutesPerTask: number;
  hourlyCostZar: number;
  annualHoursReclaimed: number;
  annualSavingsZar: number;
  paybackWeeks: number | null;
  pilotMinutes: number;
  cashShare: number;
  annualRunCost: number;
  setupCost: number;
}

export interface AuditSubmissionPayload {
  fullName: string;
  workEmail: string;
  company: string;
  roleTitle?: string;
  workflowType: string;
  monthlyVolume?: string;
  message: string;
  roiSnapshot?: RoiSnapshot | null;
  websiteUrl?: string; // Honeypot field
}

export interface AuditSubmissionResponse {
  ok: boolean;
  referenceCode?: string;
  error?: string;
}
