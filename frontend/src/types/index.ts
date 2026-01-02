export interface Citation {
  text: string;
  page?: number;
  section?: string;
}

export interface SubQuestionDetail {
  dimension: string;
  sub_question: string;
  answer: string;
  structured?: any[];
  sources?: number;
}

export interface Message {
  question: string;
  answer: string;
  timestamp: string;
  method: string;
  citations?: Citation[];
  sub_questions?: string[];
  sub_question_details?: SubQuestionDetail[];
  execution_trace?: any[];
}

export interface Chat {
  id: string;
  title: string;
  method: string;
  pdf_name?: string;
  collection_name?: string;
  created_at: string;
  last_updated: string;
  messages: Message[];
}

export interface QuestionRequest {
  question: string;
  method?: string;
}

export interface QuestionResponse {
  answer: string;
  citations?: Citation[];
  sub_questions?: string[];
  sub_question_details?: SubQuestionDetail[];
  execution_trace?: any[];
  method: string;
  timestamp: string;
}

export interface ChatCreate {
  method?: string;
  pdf_name?: string;
  collection_name?: string;
}

export interface UploadResponse {
  status: string;
  message: string;
  collection_name: string;
  paper_id: string;
  filename: string;
}

