export type Classification = {
  category: string;
  confidence: number;
  needs_human_review: boolean;
  rationale?: string;
  evidence?: string[];
};

export type Issue = {
  issue_id: string;
  description: string;
  status: string;
  created_at: string;
  updated_at: string;
  is_complete: boolean;
  analysis_confidence: number;
  classification: Classification | null;
};

export type IssueDetail = Issue & {
  messages: Array<{ role: "user" | "assistant"; content: string }>;
  requirements: Record<string, unknown>;
  missing_information: string[];
  next_question: string | null;
  next_question_field: string | null;
  is_complete: boolean;
  analysis_summary: string;
  classification: (Classification & { duplicate_of?: string | null }) | null;
  investigation_report: Record<string, any> | null;
  knowledge_context: Array<Record<string, any>>;
  timeline: Array<{ event_type: string; timestamp: string; message: string }>;
};

export type IssueListResponse = { items: Issue[]; total: number; limit: number; offset: number };
export type ApiConfig = { baseUrl: string; apiKey: string; accessToken: string };

export type AuthUser = {
  user_id: string;
  email: string;
  full_name: string;
  role: "admin" | "requester" | "engineer" | "product_manager" | "stakeholder";
  is_active: boolean;
  created_at: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: "bearer";
  user: AuthUser;
};

export type WorkspaceUserCreate = {
  email: string;
  full_name: string;
  password: string;
  role: AuthUser["role"];
};
