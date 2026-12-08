import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';

import {
  counselingBookingMessagesQueryOptions,
  useSendCounselingBookingMessageMutation,
} from '@/lib/queries';
import { getApiErrorMessage } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Textarea } from '@/components/ui/textarea';

interface CounselingBookingConversationProps {
  bookingUuid: string;
}

export function CounselingBookingConversation({
  bookingUuid,
}: CounselingBookingConversationProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [body, setBody] = useState('');

  const messagesQuery = useQuery({
    ...counselingBookingMessagesQueryOptions(bookingUuid),
    enabled: isOpen,
  });

  const sendMessage = useSendCounselingBookingMessageMutation();

  const handleSend = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const trimmed = body.trim();
    if (!trimmed) {
      toast.error('Please enter a message.');
      return;
    }

    sendMessage.mutate(
      {
        bookingUuid,
        data: { body: trimmed },
      },
      {
        onSuccess: () => {
          setBody('');
          toast.success('Message sent.');
        },
        onError: (error) => {
          toast.error(getApiErrorMessage(error));
        },
      },
    );
  };

  return (
    <div className="mt-2">
      <Button
        type="button"
        size="sm"
        variant="outline"
        onClick={() => setIsOpen(value => !value)}
      >
        {isOpen ? 'Close Messages' : 'Messages'}
      </Button>

      {isOpen && (
        <Card className="mt-3 border-border">
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Booking Conversation</CardTitle>
          </CardHeader>

          <CardContent className="space-y-4">
            {messagesQuery.isLoading ? (
              <p className="py-4 text-center text-sm text-muted-foreground">
                Loading messages...
              </p>
            ) : messagesQuery.isError ? (
              <div className="space-y-2">
                <p className="text-sm text-destructive">
                  Could not load messages.
                </p>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => messagesQuery.refetch()}
                >
                  Retry
                </Button>
              </div>
            ) : (messagesQuery.data ?? []).length === 0 ? (
              <p className="py-4 text-center text-sm text-muted-foreground">
                No messages yet. Start the conversation.
              </p>
            ) : (
              <div className="max-h-80 space-y-3 overflow-y-auto">
                {(messagesQuery.data ?? []).map(message => (
                  <div
                    key={message.uuid}
                    className="rounded-lg border border-border bg-muted/30 p-3"
                  >
                    <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-semibold capitalize text-foreground">
                        {message.sender_role === 'student' ? 'Student' : 'Staff'}
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {new Date(message.created_at).toLocaleString()}
                      </span>
                    </div>
                    <p className="whitespace-pre-wrap break-words text-sm text-foreground">
                      {message.body}
                    </p>
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={handleSend} className="space-y-2">
              <Textarea
                value={body}
                onChange={event => setBody(event.target.value)}
                placeholder="Write your message..."
                rows={3}
                maxLength={5000}
                disabled={sendMessage.isPending}
              />
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs text-muted-foreground">
                  {body.length}/5000
                </span>
                <Button
                  type="submit"
                  size="sm"
                  disabled={!body.trim() || sendMessage.isPending}
                >
                  {sendMessage.isPending ? 'Sending...' : 'Send Message'}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
