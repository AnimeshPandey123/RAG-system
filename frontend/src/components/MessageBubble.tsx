import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { ChevronDown, ChevronUp } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import type { Message } from '@/types';
import { cn } from '@/lib/utils';

interface MessageBubbleProps {
  message: Message;
  isUser?: boolean;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message, isUser = false }) => {
  const [showCitations, setShowCitations] = useState(false);
  const [showSubQuestions, setShowSubQuestions] = useState(false);
  const [showExecutionTrace, setShowExecutionTrace] = useState(false);
  
  // Debug logging
  React.useEffect(() => {
    if (message.sub_question_details) {
      console.log('MessageBubble: sub_question_details found:', message.sub_question_details);
    } else if (message.sub_questions) {
      console.log('MessageBubble: Only sub_questions (no details):', message.sub_questions);
    }
  }, [message]);

  if (isUser) {
    return (
      <div className="flex justify-end mb-4">
        <Card className="bg-primary text-primary-foreground max-w-[80%]">
          <CardContent className="p-4">
            <p className="text-sm">{message.question}</p>
            <p className="text-xs mt-2 opacity-70">{message.timestamp}</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex justify-start mb-4">
      <Card className="bg-card max-w-[80%]">
        <CardContent className="p-4">
          {/* Show the question being answered */}
          <div className="mb-4 pb-3 border-b">
            <p className="text-xs font-semibold text-muted-foreground mb-1">Answering:</p>
            <p className="text-sm font-medium">{message.question}</p>
          </div>
          
          <div className="prose prose-sm max-w-none dark:prose-invert">
            <ReactMarkdown>{message.answer}</ReactMarkdown>
          </div>

          {message.citations && message.citations.length > 0 && (
            <div className="mt-4 border-t pt-3">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowCitations(!showCitations)}
                className="text-xs"
              >
                {showCitations ? <ChevronUp className="h-4 w-4 mr-1" /> : <ChevronDown className="h-4 w-4 mr-1" />}
                Citations ({message.citations.length})
              </Button>
              {showCitations && (
                <div className="mt-2 space-y-1">
                  {message.citations.map((citation, idx) => (
                    <div key={idx} className="text-xs text-muted-foreground pl-4">
                      • {citation.text}
                      {citation.page && ` (Page ${citation.page})`}
                      {citation.section && ` - ${citation.section}`}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {message.sub_question_details && message.sub_question_details.length > 0 && (
            <div className="mt-3 border-t pt-3">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowSubQuestions(!showSubQuestions)}
                className="text-xs"
              >
                {showSubQuestions ? <ChevronUp className="h-4 w-4 mr-1" /> : <ChevronDown className="h-4 w-4 mr-1" />}
                Sub-Questions with Answers ({message.sub_question_details.length})
              </Button>
              {showSubQuestions && (
                <div className="mt-3 space-y-4">
                  {message.sub_question_details.map((sqDetail, idx) => (
                    <div key={idx} className="border-l-2 border-primary/30 pl-4 py-2">
                      <div className="flex items-start gap-2 mb-2">
                        <span className="text-xs font-semibold text-primary bg-primary/10 px-2 py-0.5 rounded">
                          {sqDetail.dimension}
                        </span>
                        <span className="text-xs text-muted-foreground">Q{idx + 1}</span>
                      </div>
                      <p className="text-sm font-medium mb-2">{sqDetail.sub_question}</p>
                      <div className="text-sm text-foreground bg-muted/50 p-3 rounded-md">
                        <div className="prose prose-sm max-w-none dark:prose-invert">
                          <ReactMarkdown>{sqDetail.answer || 'No answer provided'}</ReactMarkdown>
                        </div>
                      </div>
                      {sqDetail.sources !== undefined && sqDetail.sources > 0 && (
                        <p className="text-xs text-muted-foreground mt-2">
                          📚 {sqDetail.sources} source{sqDetail.sources !== 1 ? 's' : ''} retrieved
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
          {!message.sub_question_details && message.sub_questions && message.sub_questions.length > 0 && (
            <div className="mt-3 border-t pt-3">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowSubQuestions(!showSubQuestions)}
                className="text-xs"
              >
                {showSubQuestions ? <ChevronUp className="h-4 w-4 mr-1" /> : <ChevronDown className="h-4 w-4 mr-1" />}
                Sub-Questions ({message.sub_questions.length})
              </Button>
              {showSubQuestions && (
                <div className="mt-2 space-y-1">
                  {message.sub_questions.map((sq, idx) => (
                    <div key={idx} className="text-xs text-muted-foreground pl-4">
                      {idx + 1}. {sq}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Execution Trace for B2 methods */}
          {message.execution_trace && message.execution_trace.length > 0 && (
            <div className="mt-3 border-t pt-3">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowExecutionTrace(!showExecutionTrace)}
                className="text-xs"
              >
                {showExecutionTrace ? <ChevronUp className="h-4 w-4 mr-1" /> : <ChevronDown className="h-4 w-4 mr-1" />}
                Execution Trace ({message.execution_trace.length} steps)
              </Button>
              {showExecutionTrace && (
                <div className="mt-3 space-y-4">
                  {message.execution_trace.map((step: any, idx: number) => (
                    <div key={idx} className="border-l-2 border-blue-500/30 pl-4 py-2">
                      <div className="flex items-start gap-2 mb-2">
                        <span className="text-xs font-semibold text-blue-600 dark:text-blue-400 bg-blue-100 dark:bg-blue-900/30 px-2 py-0.5 rounded">
                          Step {step.order !== undefined ? step.order : idx + 1}
                        </span>
                        {step.dimension && (
                          <span className="text-xs font-semibold text-primary bg-primary/10 px-2 py-0.5 rounded">
                            {step.dimension}
                          </span>
                        )}
                      </div>
                      <p className="text-sm font-medium mb-2">{step.sub_question}</p>
                      <div className="text-sm text-foreground bg-muted/50 p-3 rounded-md">
                        <div className="prose prose-sm max-w-none dark:prose-invert">
                          <ReactMarkdown>{step.answer || 'No answer provided'}</ReactMarkdown>
                        </div>
                      </div>
                      {step.sources && Array.isArray(step.sources) && step.sources.length > 0 && (
                        <p className="text-xs text-muted-foreground mt-2">
                          📚 {step.sources.length} source{step.sources.length !== 1 ? 's' : ''} retrieved
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          <p className="text-xs text-muted-foreground mt-3">{message.timestamp}</p>
        </CardContent>
      </Card>
    </div>
  );
};

