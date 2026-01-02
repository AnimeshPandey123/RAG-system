import React from 'react';
import { Plus, Trash2, MessageSquare, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { useChat } from '@/contexts/ChatContext';
import { cn } from '@/lib/utils';

interface ChatSidebarProps {
  onNewChat: () => void;
}

export const ChatSidebar: React.FC<ChatSidebarProps> = ({ onNewChat }) => {
  const { chats, currentChat, setCurrentChatId, refreshChats, removeChat, isLoading } = useChat();

  const handleDeleteChat = async (chatId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (window.confirm('Are you sure you want to delete this chat?')) {
      try {
        await import('@/services/api').then(m => m.deleteChat(chatId));
        removeChat(chatId);
      } catch (error) {
        console.error('Failed to delete chat:', error);
      }
    }
  };

  const getChatTitle = (chat: typeof chats[0]) => {
    if (chat.messages.length > 0) {
      const firstQuestion = chat.messages[0].question;
      return firstQuestion.length > 40 ? firstQuestion.slice(0, 40) + '...' : firstQuestion;
    }
    return chat.title;
  };

  return (
    <div className="w-80 border-r bg-muted/10 flex flex-col h-screen">
      <div className="p-4 border-b">
        <h1 className="text-xl font-bold mb-4">📄 AI Researcher</h1>
        <div className="flex gap-2">
          <Button onClick={onNewChat} className="flex-1" size="sm">
            <Plus className="h-4 w-4 mr-2" />
            New Chat
          </Button>
          <Button onClick={refreshChats} variant="outline" size="sm">
            <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")} />
          </Button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-2">
        {chats.length === 0 ? (
          <div className="text-center text-muted-foreground text-sm mt-8">
            <MessageSquare className="h-12 w-12 mx-auto mb-2 opacity-50" />
            <p>No chats yet</p>
            <p>Click "New Chat" to start</p>
          </div>
        ) : (
          chats.map((chat) => (
            <Card
              key={chat.id}
              className={cn(
                "p-3 cursor-pointer hover:bg-accent transition-colors",
                currentChat?.id === chat.id && "bg-accent border-primary"
              )}
              onClick={() => setCurrentChatId(chat.id)}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">
                    {getChatTitle(chat)}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    {chat.method.split(' - ')[0]}
                  </p>
                  {chat.pdf_name && (
                    <p className="text-xs text-muted-foreground truncate mt-1">
                      📄 {chat.pdf_name}
                    </p>
                  )}
                  <p className="text-xs text-muted-foreground mt-1">
                    {chat.messages.length} message{chat.messages.length !== 1 ? 's' : ''}
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-6 w-6 shrink-0"
                  onClick={(e) => handleDeleteChat(chat.id, e)}
                >
                  <Trash2 className="h-3 w-3" />
                </Button>
              </div>
            </Card>
          ))
        )}
      </div>

      {chats.length > 0 && (
        <div className="p-4 border-t text-xs text-muted-foreground text-center">
          {chats.length} chat{chats.length !== 1 ? 's' : ''} total
        </div>
      )}
    </div>
  );
};

