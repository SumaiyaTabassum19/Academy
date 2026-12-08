import { createFileRoute } from '@tanstack/react-router';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { toast } from 'sonner';
import { RiQuestionAnswerLine, RiRefreshLine } from '@remixicon/react';

import { api, getApiErrorMessage } from '@/lib/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

type QuestionStatus = 'new' | 'in_progress' | 'answered';
type EmailStatus = 'pending' | 'sent' | 'failed';

interface CourseQuestion {
  uuid: string;
  course_uuid: string;
  course_name: string;
  name: string;
  email: string;
  message: string;
  status: QuestionStatus;
  created_at: string;
}

interface CourseQuestionReply {
  uuid: string;
  question_uuid: string;
  staff_user_id: number | null;
  staff_name: string;
  message: string;
  email_status: EmailStatus;
  email_error: string | null;
  sent_at: string | null;
  created_at: string;
}

const statusConfig: Record<
  QuestionStatus,
  { label: string; variant: 'default' | 'secondary' | 'outline' }
> = {
  new: { label: 'New', variant: 'secondary' },
  in_progress: { label: 'In Progress', variant: 'outline' },
  answered: { label: 'Answered', variant: 'default' },
};

const emailStatusConfig: Record<
  EmailStatus,
  { label: string; variant: 'default' | 'secondary' | 'outline' }
> = {
  pending: { label: 'Pending', variant: 'outline' },
  sent: { label: 'Email sent', variant: 'default' },
  failed: { label: 'Email failed', variant: 'secondary' },
};

export const Route = createFileRoute('/_authenticated/course-questions')({
  component: CourseQuestionsPage,
});

function formatDate(value: string) {
  return new Date(value).toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

function QuestionReplies({ question }: { question: CourseQuestion }) {
  const queryClient = useQueryClient();
  const [expanded, setExpanded] = useState(false);
  const [message, setMessage] = useState('');

  const repliesQuery = useQuery({
    queryKey: ['course-question-replies', question.uuid],
    queryFn: async () => {
      const response = await api.get<CourseQuestionReply[]>(
        `/course-questions/${question.uuid}/replies`,
      );
      return response.data;
    },
    enabled: expanded,
  });

  const replyMutation = useMutation({
    mutationFn: async (replyMessage: string) => {
      const response = await api.post<CourseQuestionReply>(
        `/course-questions/${question.uuid}/replies`,
        { message: replyMessage },
      );
      return response.data;
    },
    onSuccess: async reply => {
      setMessage('');
      toast.success(
        reply.email_status === 'sent'
          ? 'Reply saved and email sent.'
          : 'Reply saved, but email delivery failed. You can retry it below.',
      );
      await queryClient.invalidateQueries({
        queryKey: ['course-question-replies', question.uuid],
      });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const retryMutation = useMutation({
    mutationFn: async (replyUuid: string) => {
      const response = await api.post<CourseQuestionReply>(
        `/course-questions/replies/${replyUuid}/retry`,
      );
      return response.data;
    },
    onSuccess: async reply => {
      toast.success(
        reply.email_status === 'sent'
          ? 'Reply email sent successfully.'
          : 'Email delivery failed again. Check SMTP configuration and retry.',
      );
      await queryClient.invalidateQueries({
        queryKey: ['course-question-replies', question.uuid],
      });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const replies = repliesQuery.data ?? [];

  return (
    <section className="border-t border-border pt-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold">Reply history</h3>
          <p className="text-xs text-muted-foreground">
            Replies are stored here, including email delivery results.
          </p>
        </div>
        <Button
          type="button"
          size="sm"
          variant="outline"
          onClick={() => setExpanded(value => !value)}
        >
          {expanded ? 'Hide replies' : 'View replies'}
        </Button>
      </div>

      {expanded && (
        <div className="space-y-4">
          {repliesQuery.isLoading ? (
            <p className="text-sm text-muted-foreground">Loading reply history...</p>
          ) : repliesQuery.isError ? (
            <div className="space-y-2">
              <p className="text-sm text-destructive">
                {getApiErrorMessage(repliesQuery.error)}
              </p>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => repliesQuery.refetch()}
              >
                Retry loading
              </Button>
            </div>
          ) : replies.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No replies have been sent for this question yet.
            </p>
          ) : (
            <div className="space-y-3">
              {replies.map(reply => {
                const emailStatus = emailStatusConfig[reply.email_status];
                return (
                  <div
                    key={reply.uuid}
                    className="rounded-md border border-border bg-muted/20 p-4 space-y-3"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-medium">{reply.staff_name}</p>
                        <p className="text-xs text-muted-foreground">
                          {formatDate(reply.created_at)}
                        </p>
                      </div>
                      <Badge variant={emailStatus.variant}>
                        {emailStatus.label}
                      </Badge>
                    </div>

                    <p className="text-sm whitespace-pre-wrap break-words">
                      {reply.message}
                    </p>

                    {reply.sent_at && (
                      <p className="text-xs text-muted-foreground">
                        Email delivered: {formatDate(reply.sent_at)}
                      </p>
                    )}

                    {reply.email_error && (
                      <p className="text-xs text-destructive break-words">
                        Delivery error: {reply.email_error}
                      </p>
                    )}

                    {reply.email_status !== 'sent' && (
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={retryMutation.isPending}
                        onClick={() => retryMutation.mutate(reply.uuid)}
                      >
                        {retryMutation.isPending ? 'Retrying...' : 'Retry email'}
                      </Button>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          <form
            className="space-y-3"
            onSubmit={event => {
              event.preventDefault();
              const trimmed = message.trim();
              if (trimmed.length < 2) {
                toast.error('Please enter a reply (at least 2 characters).');
                return;
              }
              replyMutation.mutate(trimmed);
            }}
          >
            <label className="block text-sm font-medium" htmlFor={`reply-${question.uuid}`}>
              Write a reply to {question.name}
            </label>
            <textarea
              id={`reply-${question.uuid}`}
              value={message}
              onChange={event => setMessage(event.target.value)}
              rows={4}
              maxLength={5000}
              placeholder="Write your response..."
              className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
              disabled={replyMutation.isPending}
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs text-muted-foreground">
                Email will be sent to {question.email}.
              </p>
              <Button
                type="submit"
                size="sm"
                disabled={replyMutation.isPending || message.trim().length < 2}
              >
                {replyMutation.isPending ? 'Sending...' : 'Save reply & email'}
              </Button>
            </div>
          </form>
        </div>
      )}
    </section>
  );
}

function CourseQuestionsPage() {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState<QuestionStatus | 'all'>('all');

  const questionsQuery = useQuery({
    queryKey: ['course-questions', statusFilter],
    queryFn: async () => {
      const response = await api.get<CourseQuestion[]>('/course-questions', {
        params: {
          limit: 200,
          ...(statusFilter !== 'all' ? { status: statusFilter } : {}),
        },
      });
      return response.data;
    },
  });

  const statusMutation = useMutation({
    mutationFn: async ({
      uuid,
      status,
    }: {
      uuid: string;
      status: QuestionStatus;
    }) => {
      await api.patch(`/course-questions/${uuid}/status`, { status });
    },
    onSuccess: async () => {
      toast.success('Question status updated.');
      await queryClient.invalidateQueries({
        queryKey: ['course-questions'],
      });
    },
    onError: error => toast.error(getApiErrorMessage(error)),
  });

  const questions = questionsQuery.data ?? [];

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <RiQuestionAnswerLine className="h-5 w-5 text-primary" />
          <div>
            <h1 className="text-xl font-semibold text-foreground">
              Course Questions
            </h1>
            <p className="text-sm text-muted-foreground">
              Questions submitted by visitors and students
            </p>
          </div>
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={() => questionsQuery.refetch()}
          disabled={questionsQuery.isFetching}
        >
          <RiRefreshLine className="h-4 w-4 mr-1.5" />
          Refresh
        </Button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <Select
          value={statusFilter}
          onValueChange={value =>
            setStatusFilter(value as QuestionStatus | 'all')
          }
        >
          <SelectTrigger className="w-full sm:w-[180px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All questions</SelectItem>
            <SelectItem value="new">New</SelectItem>
            <SelectItem value="in_progress">In Progress</SelectItem>
            <SelectItem value="answered">Answered</SelectItem>
          </SelectContent>
        </Select>

        <p className="text-sm text-muted-foreground">
          {questions.length} {questions.length === 1 ? 'question' : 'questions'}
        </p>
      </div>

      {questionsQuery.isLoading ? (
        <div className="py-16 text-center text-muted-foreground animate-pulse">
          Loading course questions...
        </div>
      ) : questionsQuery.isError ? (
        <div className="rounded-md border border-destructive/30 p-6 text-center space-y-3">
          <p className="text-destructive">
            {getApiErrorMessage(questionsQuery.error)}
          </p>
          <Button variant="outline" onClick={() => questionsQuery.refetch()}>
            Try again
          </Button>
        </div>
      ) : questions.length === 0 ? (
        <div className="py-16 text-center space-y-2">
          <RiQuestionAnswerLine className="h-10 w-10 text-muted-foreground/30 mx-auto" />
          <p className="text-muted-foreground">
            {statusFilter === 'all'
              ? 'No course questions have been submitted yet.'
              : 'No questions found for this status.'}
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {questions.map(question => {
            const status = statusConfig[question.status];

            return (
              <article
                key={question.uuid}
                className="rounded-lg border border-border bg-card p-5 space-y-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 space-y-1">
                    <p className="font-semibold text-foreground">
                      {question.course_name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      Submitted {formatDate(question.created_at)}
                    </p>
                  </div>
                  <Badge variant={status.variant}>{status.label}</Badge>
                </div>

                <div className="grid gap-1 text-sm">
                  <p>
                    <span className="text-muted-foreground">Name: </span>
                    <span className="font-medium">{question.name}</span>
                  </p>
                  <p>
                    <span className="text-muted-foreground">Email: </span>
                    <a
                      href={`mailto:${question.email}`}
                      className="text-primary hover:underline"
                    >
                      {question.email}
                    </a>
                  </p>
                </div>

                <div className="rounded-md bg-muted/40 p-4">
                  <p className="text-sm whitespace-pre-wrap break-words">
                    {question.message}
                  </p>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-3">
                  <span className="text-xs text-muted-foreground">
                    Update question status
                  </span>
                  <Select
                    value={question.status}
                    disabled={statusMutation.isPending}
                    onValueChange={value =>
                      statusMutation.mutate({
                        uuid: question.uuid,
                        status: value as QuestionStatus,
                      })
                    }
                  >
                    <SelectTrigger className="w-full sm:w-[170px]">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="new">New</SelectItem>
                      <SelectItem value="in_progress">In Progress</SelectItem>
                      <SelectItem value="answered">Answered</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <QuestionReplies question={question} />
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}



