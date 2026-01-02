import { useState } from 'react';
import { ChatProvider } from '@/contexts/ChatContext';
import { ChatSidebar } from '@/components/ChatSidebar';
import { ChatInterface } from '@/components/ChatInterface';
import { NewChatDialog } from '@/components/NewChatDialog';

function App() {
  const [showNewChatDialog, setShowNewChatDialog] = useState(false);

  return (
    <ChatProvider>
      <div className="flex h-screen bg-background">
        <ChatSidebar onNewChat={() => setShowNewChatDialog(true)} />
        <ChatInterface />
        {showNewChatDialog && (
          <NewChatDialog onClose={() => setShowNewChatDialog(false)} />
        )}
      </div>
    </ChatProvider>
  );
}

export default App;

