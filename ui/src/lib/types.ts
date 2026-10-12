// src/lib/types.ts
export type ChatRole = "user" | "assistant" | "system";

export interface ChatMessage {
  schemaMemoryUse?: SchemaMemoryUse;
  role: ChatRole;
  content: string;
  thoughts?: string[];
  // Field name matches the backend's wire format (LLMMessage's is_plan_proposal
  // key) directly — ChatMessage is used both for live-streamed messages and for
  // API history responses with no transformation layer in between.
  is_plan_proposal?: boolean;
}

export interface ChatRuntime {
  schemaMemoryUse?: SchemaMemoryUse;
  messages: ChatMessage[];
  dataset: string | null;
  isStreaming: boolean;
  status: string;
  sidebar: ChatStateResponse | null;
  sidebarStatus: string;
  tableIndex: number;
  provIndex: number;
  executionResult: TableRow[];
  queryInput: string;
  queryResult: TableRow[];
  isHistoryLoading: boolean;
};

export interface ChatSession {
  id: string;
  title: string;
  lastActive: string;
}

export interface ChatListResponse {
  chats: ChatSession[];
  has_more: boolean;
  next_offset: number | null;
}

export interface User {
  user_id: string;
  email: string;
  username: string;
  group_id: string | null;
  group_name: string | null;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_at: string;
}

export interface Group {
  group_id: string;
  name: string;
  parent_group_id: string | null;
}

export interface RegisterRequest {
  email: string;
  password: string;
  group_id?: string | null;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface GroupCreateRequest {
  name: string;
  parent_group_id?: string | null;
}

export interface UpdateUserRequest {
  username?: string;
  is_active?: boolean;
  group_id?: string | null;
}

export interface UpdateMeRequest {
  username?: string;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface UpdateGroupRequest {
  name?: string;
  parent_group_id?: string | null;
}

export interface SetPermissionRequest {
  permission_key: string;
  permission_value: string;
  group_id?: string | null;
  group_name?: string | null;
}

export interface UpdateUserGroupRequest {
  user_id: string;
  group_id: string;
}

export interface TableRow {
  [key: string]: string | number | boolean | null;
}

export interface ConductorState {
  T?: Record<string, TableRow[]>;
  S?: string | null;
  s_description?: string;
  is_T_materialized?: boolean;
  is_S_executed?: boolean;
  column_descriptions?: Record<string, Record<string, string>>;
  [key: string]: unknown;
}

export interface UsedMemoryEntry {
  memory_id: string;
  memory_type: string;
  content: string;
}

export interface ChatStateResponse {
  state: ConductorState;
  prov_steps: string[];
  retrieved_tables: Record<string, TableRow[]>;
  dataset_name?: string | null;
  used_memory_entries?: UsedMemoryEntry[];
}

export interface ChatStreamEvent {
  sender: "log" | "assistant" | "plan" | "done" | "schema_memory";
  enabled?: boolean;
  entries?: SchemaMemoryUse["entries"];
  text: string;
  time_stamp: number;
}

export interface ChatRequest {
  use_schema_memory?: boolean;
  chat_id?: string;
  message: string;
  data_source?: string | null;
  files?: unknown[];
  dataset_name?: string | null;
  plan_mode?: boolean;
  use_memory?: boolean;
}

export interface SchemaMemoryUse {
  pending?: boolean;
  enabled: boolean;
  entries: { memory_id: string; session_id: string; intent_summary: string }[];
}

export interface AccessibleDatasetResponse {
  datasets: string[];
}

export interface DatasetTablesResponse {
  tables: string[];
}

export interface ChatHistoryResponse {
  user_id: string;
  chat_id: string;
  messages: ChatMessage[];
  dataset_name?: string | null;
}

export interface TableQueryResponse {
  rows: TableRow[];
  total_count: number;
  columns: string[];
}

export interface ProvenanceNode {
  id: string;
  source_retriever: string;
  python_code: string;
  description: string;
  parents: string[];
  children: string[];
}

export interface ProvenanceNodesResponse {
  user_id: string;
  chat_id: string;
  node_count: number;
  nodes: ProvenanceNode[];
}

/* -------------------------------------------------------------------------- */
/* Memory layer                                                                */
/* -------------------------------------------------------------------------- */

export type MemoryType =
  | "tribal_knowledge"
  | "user_preference"
  | "agent_learning"
  | "table_metadata"
  | "column_metadata";

export interface MemoryEntry {
  memory_id: string;
  memory_type: MemoryType;
  content: string;
  source: string;
  group_id?: string | null;
  user_id?: string | null;
  dataset_name?: string | null;
  key_text?: string | null;
  source_user_id?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface MemoryEntryListResponse {
  items: MemoryEntry[];
  has_more: boolean;
  next_offset: number | null;
}

export interface CreateMemoryEntryRequest {
  memory_type: MemoryType;
  content: string;
  dataset_name?: string | null;
  key_text?: string | null;
}

export interface MemoryMetadataUploadResponse {
  dataset_name: string;
  memory_type: MemoryType;
  rows_stored: number;
}
