import React, { useState } from 'react';
import { X } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card';
import { PDFUpload } from '@/components/PDFUpload';
import { createChat } from '@/services/api';
import { useChat } from '@/contexts/ChatContext';

interface NewChatDialogProps {
  onClose: () => void;
}

const RAG_METHODS = [
  'B0 - Standard RAG',
  'B1 - Parallel Decomposition',
  'B2 - Executable Decomposition (with state)',
  'B2-NoState - Sequential (no state)',
];

export const NewChatDialog: React.FC<NewChatDialogProps> = ({ onClose }) => {
  const [method, setMethod] = useState(RAG_METHODS[0]);
  const [step, setStep] = useState<'method' | 'upload'>('method');
  const [chatId, setChatId] = useState<string | null>(null);
  const { addChat, updateCurrentChat } = useChat();

  const handleMethodSelect = async () => {
    try {
      const newChat = await createChat({ method });
      setChatId(newChat.id);
      addChat(newChat);
      setStep('upload');
    } catch (error) {
      console.error('Failed to create chat:', error);
      alert('Failed to create chat. Please try again.');
    }
  };

  const handleUploadComplete = async (filename: string) => {
    await updateCurrentChat();
    onClose();
  };

  return (
    <div className="fixed inset-0 bg-background/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <Card className="max-w-2xl w-full max-h-[90vh] overflow-auto">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>
            {step === 'method' ? 'Choose RAG Method' : 'Upload PDF'}
          </CardTitle>
          <Button variant="ghost" size="icon" onClick={onClose}>
            <X className="h-4 w-4" />
          </Button>
        </CardHeader>
        <CardContent>
          {step === 'method' ? (
            <div className="space-y-4">
              <p className="text-sm text-muted-foreground">
                Select the RAG method you want to use for this chat. You can't change this later.
              </p>
              <div className="space-y-2">
                {RAG_METHODS.map((m) => (
                  <label
                    key={m}
                    className="flex items-center p-4 border rounded-lg cursor-pointer hover:bg-accent transition-colors"
                  >
                    <input
                      type="radio"
                      name="method"
                      value={m}
                      checked={method === m}
                      onChange={(e) => setMethod(e.target.value)}
                      className="mr-3"
                    />
                    <div>
                      <p className="font-medium">{m.split(' - ')[0]}</p>
                      <p className="text-sm text-muted-foreground">
                        {m.split(' - ')[1]}
                      </p>
                    </div>
                  </label>
                ))}
              </div>
              <div className="flex gap-2 pt-4">
                <Button onClick={handleMethodSelect} className="flex-1">
                  Continue to Upload
                </Button>
                <Button variant="outline" onClick={onClose}>
                  Cancel
                </Button>
              </div>
            </div>
          ) : chatId ? (
            <PDFUpload
              chatId={chatId}
              method={method}
              onUploadComplete={handleUploadComplete}
              onCancel={onClose}
            />
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
};

