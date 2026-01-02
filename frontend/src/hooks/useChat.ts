import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { 
  listChats, 
  getChat, 
  createChat, 
  deleteChat, 
  uploadPDF, 
  askQuestion 
} from '@/services/api';
import type { ChatCreate, QuestionRequest } from '@/types';

export const useChats = () => {
  return useQuery({
    queryKey: ['chats'],
    queryFn: listChats,
  });
};

export const useChatById = (chatId: string | null) => {
  return useQuery({
    queryKey: ['chat', chatId],
    queryFn: () => chatId ? getChat(chatId) : null,
    enabled: !!chatId,
  });
};

export const useCreateChat = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: ChatCreate) => createChat(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chats'] });
    },
  });
};

export const useDeleteChat = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (chatId: string) => deleteChat(chatId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chats'] });
    },
  });
};

export const useUploadPDF = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ file, chatId, method }: { file: File; chatId: string; method: string }) =>
      uploadPDF(file, chatId, method),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['chat', variables.chatId] });
    },
  });
};

export const useAskQuestion = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ chatId, request }: { chatId: string; request: QuestionRequest }) =>
      askQuestion(chatId, request),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['chat', variables.chatId] });
    },
  });
};

