import React, { useState, useRef, useEffect } from 'react';
import { Send, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Textarea } from '@/components/ui/Textarea';
import { Card, CardContent } from '@/components/ui/Card';
import { MessageBubble } from '@/components/MessageBubble';
import { useChat } from '@/contexts/ChatContext';
import { askQuestion } from '@/services/api';

export const ChatInterface: React.FC = () => {
  const { currentChat, updateCurrentChat } = useChat();
  const [question, setQuestion] = useState('');
  const [isAsking, setIsAsking] = useState(false);
  const [currentQuestion, setCurrentQuestion] = useState<string>('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [currentChat?.messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !currentChat || isAsking) return;

    const questionText = question.trim();
    setCurrentQuestion(questionText);
    setIsAsking(true);
    setQuestion(''); // Clear input immediately
    
    try {
      await askQuestion(currentChat.id, {
        question: questionText,
        method: currentChat.method,
      });
      await updateCurrentChat();
      setCurrentQuestion(''); // Clear after successful answer
    } catch (error) {
      console.error('Failed to ask question:', error);
      alert('Failed to get answer. Please try again.');
      setQuestion(questionText); // Restore question on error
      setCurrentQuestion('');
    } finally {
      setIsAsking(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e as any);
    }
  };

  if (!currentChat) {
    return (
      <div className="flex-1 flex items-center justify-center text-muted-foreground">
        <div className="text-center">
          <h2 className="text-2xl font-semibold mb-2">Welcome to AI Researcher</h2>
          <p>Select a chat from the sidebar or create a new one to get started</p>
        </div>
      </div>
    );
  }

  if (!currentChat.collection_name) {
    return (
      <div className="flex-1 flex items-center justify-center text-muted-foreground">
        <div className="text-center">
          <h2 className="text-xl font-semibold mb-2">No PDF Uploaded</h2>
          <p>Upload a PDF to start asking questions</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col h-screen">
      {/* Header */}
      <div className="border-b p-4 bg-background">
        <h2 className="text-lg font-semibold">
          {currentChat.messages.length > 0 
            ? currentChat.messages[0].question.slice(0, 60) + (currentChat.messages[0].question.length > 60 ? '...' : '')
            : currentChat.title
          }
        </h2>
        <div className="flex items-center gap-4 mt-2 text-sm text-muted-foreground">
          <span>Method: {currentChat.method}</span>
          {currentChat.pdf_name && <span>📄 {currentChat.pdf_name}</span>}
          <span>{currentChat.messages.length} message{currentChat.messages.length !== 1 ? 's' : ''}</span>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {currentChat.messages.length === 0 ? (
          <div className="flex items-center justify-center h-full text-muted-foreground">
            <div className="text-center">
              <p className="text-lg mb-2">Ask your first question!</p>
              <p className="text-sm">Try asking about the paper's contributions, methodology, or results.</p>
            </div>
          </div>
        ) : (
          currentChat.messages.map((message, index) => (
            <React.Fragment key={index}>
              <MessageBubble message={{ ...message, question: message.question }} isUser />
              <MessageBubble message={message} />
            </React.Fragment>
          ))
        )}
        {isAsking && (
          <div className="space-y-3">
            {/* Show the question being answered */}
            <div className="flex justify-end mb-2">
              <Card className="bg-primary text-primary-foreground max-w-[80%]">
                <CardContent className="p-4">
                  <p className="text-sm font-medium">Question:</p>
                  <p className="text-sm mt-1">{currentQuestion}</p>
                </CardContent>
              </Card>
            </div>
            {/* Loading indicator */}
            <div className="flex justify-start">
              <Card className="bg-muted/50 border-dashed">
                <CardContent className="p-4">
                  <div className="flex items-center gap-3">
                    <Loader2 className="h-5 w-5 animate-spin text-primary" />
                    <div>
                      <p className="text-sm font-medium">Generating answer...</p>
                      <p className="text-xs text-muted-foreground mt-1">
                        Analyzing the paper and preparing a comprehensive response
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t p-4 bg-background">
        <form onSubmit={handleSubmit} className="flex gap-2">
          <Textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question about the paper..."
            className="flex-1 min-h-[60px] max-h-[200px]"
            disabled={isAsking}
          />
          <Button
            type="submit"
            disabled={!question.trim() || isAsking}
            className="self-end"
          >
            {isAsking ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </form>
        <p className="text-xs text-muted-foreground mt-2">
          Press Enter to send, Shift+Enter for new line
        </p>
      </div>
    </div>
  );
};

