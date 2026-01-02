import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import type { Chat } from '@/types';
import { listChats, getChat } from '@/services/api';

interface ChatContextType {
  chats: Chat[];
  currentChat: Chat | null;
  isLoading: boolean;
  error: string | null;
  setCurrentChatId: (chatId: string | null) => void;
  refreshChats: () => Promise<void>;
  addChat: (chat: Chat) => void;
  removeChat: (chatId: string) => void;
  updateCurrentChat: () => Promise<void>;
}

const ChatContext = createContext<ChatContextType | undefined>(undefined);

export const ChatProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [chats, setChats] = useState<Chat[]>([]);
  const [currentChat, setCurrentChat] = useState<Chat | null>(null);
  const [currentChatId, setCurrentChatId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load chats on mount
  useEffect(() => {
    refreshChats();
  }, []);

  // Load current chat when ID changes
  useEffect(() => {
    if (currentChatId) {
      loadCurrentChat(currentChatId);
    } else {
      setCurrentChat(null);
    }
  }, [currentChatId]);

  const refreshChats = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await listChats();
      setChats(data.chats);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load chats');
      console.error('Error loading chats:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const loadCurrentChat = async (chatId: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const chat = await getChat(chatId);
      setCurrentChat(chat);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load chat');
      console.error('Error loading chat:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const updateCurrentChat = async () => {
    if (currentChatId) {
      await loadCurrentChat(currentChatId);
    }
  };

  const addChat = (chat: Chat) => {
    setChats(prev => [chat, ...prev]);
    setCurrentChatId(chat.id);
  };

  const removeChat = (chatId: string) => {
    setChats(prev => prev.filter(c => c.id !== chatId));
    if (currentChatId === chatId) {
      setCurrentChatId(null);
    }
  };

  return (
    <ChatContext.Provider
      value={{
        chats,
        currentChat,
        isLoading,
        error,
        setCurrentChatId,
        refreshChats,
        addChat,
        removeChat,
        updateCurrentChat,
      }}
    >
      {children}
    </ChatContext.Provider>
  );
};

export const useChat = () => {
  const context = useContext(ChatContext);
  if (context === undefined) {
    throw new Error('useChat must be used within a ChatProvider');
  }
  return context;
};

