export interface FilterCondition {
  field: string;
  operator: 'gt' | 'gte' | 'lt' | 'lte' | 'eq' | 'contains' | 'in';
  value: string | number | string[];
}

export interface DecisionNode {
  question: string;
  user_response: string;
  filters_applied: FilterCondition[];
  reasoning: string;
  data_before: number;
  data_after: number;
  timestamp: string;
}

export interface ScoreDistribution {
  criterion_id: string;
  mean: number;
  median: number;
  min: number;
  max: number;
}

export interface SampleApplication {
  id: string;
  display_name: string;
  total_score: number;
  key_fields: Record<string, string>;
}

export interface DatasetStats {
  total_count: number;
  current_count: number;
  score_distributions: ScoreDistribution[];
  sample_applications: SampleApplication[];
  active_filters_count: number;
}

export interface ConversationState {
  conversation_id: string;
  config_name: string;
  dataset_stats: DatasetStats;
  decision_history: DecisionNode[];
  active_filters: FilterCondition[];
  goal_reached: boolean;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  reasoning?: string;
  stats?: DatasetStats;
  filters_applied?: FilterCondition[];
  tools_used?: any[];
  timestamp: Date;
}

export interface InitializeRequest {
  config_path: string;
  dataset_path: string;
}

export interface InitializeResponse {
  conversation_id: string;
  first_question: {
    question: string;
    reasoning: string;
    current_stats: DatasetStats;
  };
}

export interface ChatRequest {
  conversation_id: string;
  user_message: string;
}

export interface ChatResponse {
  question?: string;
  reasoning: string;
  current_stats: DatasetStats;
  filters_applied: FilterCondition[];
  goal_reached: boolean;
  final_applications?: SampleApplication[];
}
