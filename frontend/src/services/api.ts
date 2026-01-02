import axios from 'axios';
import type { 
  Chat, 
  ChatCreate, 
  QuestionRequest, 
  QuestionResponse, 
  UploadResponse 
} from '@/types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Health check
export const healthCheck = async () => {
  const response = await api.get('/api/health');
  return response.data;
};

// Chat endpoints
export const createChat = async (data: ChatCreate): Promise<Chat> => {
  const response = await api.post('/api/chat/new', data);
  return response.data;
};

export const listChats = async (): Promise<{ chats: Chat[]; total: number }> => {
  const response = await api.get('/api/chat/list');
  return response.data;
};

export const getChat = async (chatId: string): Promise<Chat> => {
  const response = await api.get(`/api/chat/${chatId}`);
  return response.data;
};

export const deleteChat = async (chatId: string): Promise<void> => {
  await api.delete(`/api/chat/${chatId}`);
};

// PDF endpoints
export const uploadPDF = async (
  file: File,
  chatId: string,
  method: string
): Promise<UploadResponse> => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('chat_id', chatId);
  formData.append('method', method);

  const response = await api.post('/api/pdf/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const askQuestion = async (
  chatId: string,
  request: QuestionRequest
): Promise<QuestionResponse> => {
  const response = await api.post(`/api/pdf/${chatId}/ask`, request);
  return response.data;
};

export default api;

